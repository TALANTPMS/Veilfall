"""Shared Veilfall preview on stateless Vercel Python Functions."""
from contextlib import closing, contextmanager
from http import HTTPStatus
import json
import logging
import os
import time

import server

MAX_BODY = 8192
MAX_DB = 8 * 1024 * 1024
MAX_RESPONSE = 4 * 1024 * 1024


class HostedGame(server.Game):
    def control(self, token, data):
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
    @contextmanager
    def locked(self):
        url = os.getenv('VEILFALL_DATABASE_URL') or os.getenv('DATABASE_URL') or os.getenv('POSTGRES_URL')
        if not url:
            raise server.GameError('Хранилище демо не настроено', 503)
        from psycopg import connect
        with connect(url, connect_timeout=5, sslmode='verify-full', sslrootcert='system') as db:
            db.execute("SET LOCAL lock_timeout = '3s'")
            db.execute("SET LOCAL statement_timeout = '8s'")
            db.execute("SET LOCAL idle_in_transaction_session_timeout = '10s'")
            # The migration seeds the singleton; no app-side DDL permissions.
            row = db.execute('SELECT image FROM veilfall_demo_state WHERE id = 1 FOR UPDATE').fetchone()
            if row is None:
                raise server.GameError('Хранилище демо не инициализировано', 503)

            def save(blob):
                db.execute('UPDATE veilfall_demo_state SET image = %s WHERE id = 1', (blob,))

            yield row[0], save


def request(store, endpoint, token, data, clock=time.time):
    with store.locked() as (blob, save):
        now = clock()
        with closing(HostedGame(':memory:', clock=lambda: now)) as game:
            if blob is not None:
                if len(blob) > MAX_DB:
                    raise server.GameError('Превышен лимит хранилища демо', 503)
                game.db.deserialize(blob)
            before = game.db.total_changes
            if endpoint == 'login':
                result = 200, game.login(data.get('name'))
            elif endpoint == 'state':
                result = 200, game.state(token)
            else:
                result = game.control(token, data)
            status, body = result
            encoded = json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode()
            if len(encoded) > MAX_RESPONSE:
                raise server.GameError('Превышен лимит ответа демо', 503)
            if game.db.total_changes != before:
                pages = game.db.execute('PRAGMA page_count').fetchone()['page_count']
                size = game.db.execute('PRAGMA page_size').fetchone()['page_size']
                if pages * size > MAX_DB:
                    raise server.GameError('Демо заполнено, сохранение не изменено', 503)
                save(game.db.serialize())
            return status, encoded


def create_app(endpoint, store=None):
    methods = {'login': 'POST', 'state': 'GET', 'action': 'POST'}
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
            if endpoint != 'login' and (not token or len(token) > 100):
                raise server.GameError('Войдите в игру', 401)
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
            status, body = request(store, endpoint, token, data)
        except server.GameError as exc:
            status, body = exc.status, json.dumps({'error': str(exc)}, ensure_ascii=False).encode()
        except Exception as exc:
            # Don't log DSNs, Authorization headers, or request bodies.
            logging.error('Veilfall preview failure: %s', type(exc).__name__)
            status, body = 503, '{"error":"Демо временно недоступно"}'.encode()
        headers.append(('Content-Length', str(len(body))))
        start_response(f'{status} {HTTPStatus(status).phrase}', headers)
        return [body]

    return app
