"""Shared Veilfall preview on stateless Vercel Python Functions."""
from contextlib import closing, contextmanager
from http import HTTPStatus
import json
import logging
import os
import sqlite3
import threading
import time
import zlib

import server
import payment_relay
import veil

MAX_BODY = 8192
MAX_DB = 8 * 1024 * 1024
MAX_RESPONSE = 4 * 1024 * 1024


PACKED = b'VZ1'
REFRESH = 3  # Seconds between two looks at the testnet from one function instance.

# One per function instance. Every promise and every opened block is stored in the snapshot,
# so instances may come and go: this only remembers the latest public blocks.
_beacon, _beacon_lock, _looked = None, threading.Lock(), 0


def live_beacon():
    """The testnet, looked at before the shared snapshot is locked. None outside Vercel."""
    global _beacon, _looked
    if os.getenv('VERCEL') != '1':
        return None
    with _beacon_lock:
        if _beacon is None:
            _beacon = veil.Beacon(thread=False, timeout=2.5)
        if not _looked or time.monotonic() - _looked >= REFRESH:
            _beacon.refresh()
            _looked = time.monotonic()
    return _beacon


def pack(blob):
    return PACKED + zlib.compress(blob, 1)


def unpack(data):
    """Snapshots saved before packing are plain SQLite files and stay readable."""
    data = None if data is None else bytes(data)
    if data is None or not data.startswith(PACKED):
        return data
    unpacker = zlib.decompressobj()
    blob = unpacker.decompress(data[len(PACKED):], MAX_DB + 1)
    if len(blob) > MAX_DB or not unpacker.eof:
        raise server.GameError('Превышен лимит хранилища демо', 503)
    return blob


class HostedGame(server.Game):
    def control(self, token, data):
        if data.get('action') in ('openChest', 'openReadyChests'):
            return 200, self.action(token, data)
        # Snapshot uses a single timestamp throughout the request. Process at
        # most one catch-up batch per involved room before accepting controls.
        with self._transaction() as now:
            player = self._auth(token)
            rooms = [self._room(player['room'])]
            if data.get('action') == 'join' and isinstance(data.get('code'), str):
                dest = self._one('SELECT id FROM rooms WHERE code=?', data['code'].strip().upper())
                if dest and dest['id'] != player['room']:
                    rooms.append(self._room(dest['id']))
            for room in rooms:
                self._advance(room, now)
            blocked = any(self._behind(room, now) for room in rooms)
        # Return instead of raising: the processed turns must be committed.
        if blocked:
            return 409, {'error': 'Догоняем пропущенные бои. Повтори действие через несколько секунд.'}
        return 200, self.action(token, data)


class PostgresStore:
    # (row version, snapshot). The row is locked before the version is compared, and Postgres
    # gives every committed update a new version, so a stale copy is never used.
    cache = None

    @contextmanager
    def connection(self):
        url = os.getenv('VEILFALL_DATABASE_URL') or os.getenv('DATABASE_URL') or os.getenv('POSTGRES_URL')
        if not url:
            raise server.GameError('Хранилище демо не настроено', 503)
        from certifi import where
        from psycopg import connect
        # A bundled CA file avoids Lambda/libpq system CA path differences.
        # Keep hostname and certificate verification, even if the URI asks for less.
        with connect(url, connect_timeout=5, sslmode='verify-full', sslrootcert=where()) as db:
            yield db

    @staticmethod
    def pick_row(db, lock, column='image'):
        stmt = f'SELECT {column} FROM veilfall_demo_state WHERE id = 1'
        try:
            with db.transaction():
                row = db.execute(stmt + (' FOR UPDATE' if lock else '')).fetchone()
        except Exception as exc:
            if getattr(exc, 'sqlstate', None) != '42P01':
                raise
            row = None
        if row is not None:
            return row
        if (os.getenv('VERCEL_ENV') != 'preview'
                or os.getenv('VEILFALL_INIT_PREVIEW_DB') != '1'):
            raise server.GameError('Хранилище ещё не инициализировано', 503)
        # Concurrent first invocations serialize creation. Never replace progress.
        db.execute('SELECT pg_advisory_xact_lock(1196821831)')
        db.execute('''CREATE TABLE IF NOT EXISTS veilfall_demo_state (
            id SMALLINT PRIMARY KEY CHECK (id = 1),
            image BYTEA CHECK (octet_length(image) <= 8388608))''')
        db.execute('INSERT INTO veilfall_demo_state (id) VALUES (1) ON CONFLICT (id) DO NOTHING')
        return db.execute(stmt + (' FOR UPDATE' if lock else '')).fetchone()

    def ready(self):
        with self.connection() as db:
            db.execute("SET LOCAL statement_timeout = '8s'")
            self.pick_row(db, False, 'id')

    @contextmanager
    def locked(self):
        with self.connection() as db:
            db.execute("SET LOCAL lock_timeout = '3s'")
            db.execute("SET LOCAL statement_timeout = '8s'")
            db.execute("SET LOCAL idle_in_transaction_session_timeout = '10s'")
            # Lock first and ask only for the version. The whole snapshot crosses the network
            # only when another instance has changed it: the free database has a traffic limit.
            version, saved = self.pick_row(db, True, 'xmin::text')[0], None
            known = self.cache
            if known and known[0] == version:
                blob = known[1]
            else:
                blob = unpack(self.pick_row(db, True)[0])

            def save(new):
                nonlocal saved
                row = db.execute('UPDATE veilfall_demo_state SET image = %s WHERE id = 1 RETURNING xmin::text',
                                 (pack(new),)).fetchone()
                saved = row[0], new

            yield blob, save
        # Only after the commit. A failed request leaves the previous copy in place.
        self.cache = saved or (version, blob)


# One-time hosted demo cleanup. Exact names and a registration cutoff exclude future players.
QA_CLEANUP_NAMES = ('PartyQA968751A', 'PartyQA968751B', 'BalanceQA459965', 'Claude check')
QA_CLEANUP_CUTOFF = 1797780627000


def purge_demo_qa(game):
    params = ','.join('?' for _ in QA_CLEANUP_NAMES)
    with game._transaction(initializing=True):
        candidates = game._all(f"""SELECT p.id,p.room,p.name,p.zats FROM players p
            WHERE p.id<>? AND p.name COLLATE BINARY IN ({params})
            AND (SELECT MIN(at) FROM events WHERE player=p.id)<=?""",
            server.KEEPER_ID, *QA_CLEANUP_NAMES, QA_CLEANUP_CUTOFF)
        if not candidates:
            return 0
        refs = {r['name'] for r in game._all("SELECT name FROM sqlite_master WHERE type='table'")}
        removed = 0
        for room in {p['room'] for p in candidates}:
            rows = [p for p in candidates if p['room'] == room]
            ids = tuple(p['id'] for p in rows)
            marks = ','.join('?' for _ in ids)
            # Never disrupt a mixed party or erase a payment/another hero's item history.
            if (any(p['zats'] for p in rows)
                    or game._one(f'SELECT 1 FROM players WHERE room=? AND id NOT IN ({marks})', room, *ids)
                    or ('receipts' in refs and game._one(f'SELECT 1 FROM receipts WHERE pid IN ({marks})', *ids))
                    or game._one(f"""SELECT 1 FROM proofs q JOIN items i ON i.id=q.item
                        WHERE q.hero IN ({marks}) AND i.owner NOT IN ({marks})""", *ids, *ids)):
                continue
            game.db.execute(f'DELETE FROM lots WHERE seller IN ({marks})', ids)
            game.db.execute(f'DELETE FROM items WHERE owner IN ({marks})', ids)
            game.db.execute(f'DELETE FROM chests WHERE player IN ({marks})', ids)
            game.db.execute(f'DELETE FROM events WHERE player IN ({marks})', ids)
            if 'inbox' in refs:
                game.db.execute(f'DELETE FROM inbox WHERE pid IN ({marks})', ids)
            game.db.executemany('DELETE FROM feed WHERE name=?', ((p['name'],) for p in rows))
            game.db.execute(f'DELETE FROM players WHERE id IN ({marks})', ids)
            game.db.execute('DELETE FROM rooms WHERE id=?', (room,))
            removed += len(ids)
    return removed


def request(store, endpoint, token, data, clock=time.time, *, address=None, beacon=None):
    with store.locked() as (blob, save):
        now = clock()
        if blob is not None and len(blob) > MAX_DB:
            raise server.GameError('Превышен лимит хранилища демо', 503)
        # Deserialize before migrating the season schema and stocking the shop.
        with closing(HostedGame(':memory:', clock=lambda: now, snapshot=blob, beacon=beacon)) as game:
            removed = 0
            if blob is not None and os.getenv('VERCEL_ENV') == 'preview':
                try:
                    removed = purge_demo_qa(game)
                except sqlite3.IntegrityError:
                    logging.warning('QA cleanup rolled back due to a dependent record')
            relay = payment_relay.configured()
            now_ms = round(now * 1000)
            if relay:
                payment_relay.prepare(game, relay, now_ms)
            if endpoint == 'wallet_sync':
                if not payment_relay.authorized(relay, token):
                    raise server.GameError('Не найдено', 404)
                try:
                    notes = payment_relay.validated(data, relay.address)
                except ValueError:
                    raise server.GameError('Некорректный пакет Zcash Testnet', 400) from None
                payment_relay.record(game, relay, now_ms, notes)
                result = 200, {'accepted': True}
            elif endpoint == 'login':
                result = 200, game.login(data.get('name'), address=address)
            elif endpoint == 'state':
                result = 200, game.state(token)
            else:
                result = game.control(token, data)
            status, body = result
            encoded = json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode()
            if len(encoded) > MAX_RESPONSE:
                raise server.GameError('Превышен лимит ответа демо', 503)
            if game.db.total_changes:
                pages = game.db.execute('PRAGMA page_count').fetchone()['page_count']
                size = game.db.execute('PRAGMA page_size').fetchone()['page_size']
                if pages * size > MAX_DB:
                    raise server.GameError('Демо заполнено, сохранение не изменено', 503)
                save(game.db.serialize())
    if removed:
        logging.warning('Removed %d demo QA accounts', removed)
    return status, encoded


def db_failure_hint(exc):
    # Log only predefined classes, never driver text or connection strings.
    known = {
        '28P01': 'authentication', '3D000': 'database_missing',
        '42501': 'database_permissions', '42P01': 'schema_missing',
        '55P03': 'lock_timeout', '57014': 'statement_timeout',
    }
    state = getattr(exc, 'sqlstate', None)
    if state in known:
        return known[state]
    msg = str(exc).lower()
    for markers, label in (
        (('password authentication failed', 'role does not exist'), 'authentication'),
        (('certificate', 'ssl', 'channel binding'), 'tls'),
        (('translate host', 'name or service not known'), 'dns'),
        (('timeout', 'timed out'), 'connect_timeout'),
        (('connection refused', 'network is unreachable', 'connection reset'), 'network'),
        (('endpoint is disabled', 'endpoint is unavailable'), 'endpoint'),
    ):
        if any(marker in msg for marker in markers):
            return label
    return 'unclassified'


def create_app(endpoint, store=None):
    methods = {'login': 'POST', 'state': 'GET', 'action': 'POST', 'ready': 'GET', 'wallet_sync': 'POST'}
    method = methods[endpoint]
    store = store if store is not None else PostgresStore()

    def app(environ, start_response):
        headers = [
            ('Content-Type', 'application/json; charset=utf-8'),
            ('Cache-Control', 'private, no-store'),
            ('X-Content-Type-Options', 'nosniff'),
            ('Referrer-Policy', 'no-referrer'),
        ]
        try:
            if environ.get('REQUEST_METHOD') != method:
                headers.append(('Allow', method))
                raise server.GameError('Метод не поддерживается', 405)
            bearer = environ.get('HTTP_AUTHORIZATION') or ''
            token = bearer[7:] if bearer.startswith('Bearer ') else ''
            if endpoint in ('state', 'action') and (not token or len(token) > 100):
                raise server.GameError('Войдите в игру', 401)
            if endpoint == 'wallet_sync' and not payment_relay.authorized(payment_relay.configured(), token):
                raise server.GameError('Не найдено', 404)
            data = {}
            if method == 'POST':
                length = environ.get('CONTENT_LENGTH') or ''
                if not length.isascii() or not length.isdecimal() or len(length) > 4 or not 0 < int(length) <= MAX_BODY:
                    raise server.GameError('Неверный размер запроса', 400)
                try:
                    data = json.loads(environ['wsgi.input'].read(int(length)))
                except (ValueError, RecursionError):
                    raise server.GameError('Неверный JSON', 400) from None
                if not isinstance(data, dict):
                    raise server.GameError('Неверный формат запроса', 400)
            if endpoint == 'ready':
                store.ready()
                status, body = 200, b'{"ready":true}'
            else:
                address = server.client_address(environ.get('REMOTE_ADDR', ''), environ.get('HTTP_X_FORWARDED_FOR'))
                beacon = None if endpoint == 'wallet_sync' else live_beacon()
                status, body = request(store, endpoint, token, data, address=address, beacon=beacon)
        except server.GameError as exc:
            status, body = exc.status, json.dumps({'error': str(exc)}, ensure_ascii=False).encode()
        except Exception as exc:
            # Don't log DSNs, Authorization headers, or request bodies.
            logging.error('Veilfall preview failure: %s (%s)', type(exc).__name__, db_failure_hint(exc))
            status, body = 503, '{"error":"Демо временно недоступно"}'.encode()
        body = server.response_body(body, environ.get('HTTP_ACCEPT_ENCODING', ''), headers)
        headers.append(('Content-Length', str(len(body))))
        start_response(f'{status} {HTTPStatus(status).phrase}', headers)
        return [body]

    return app
