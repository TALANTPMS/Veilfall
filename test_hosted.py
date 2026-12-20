"""Offline tests; optionally exercise real Postgres on a throwaway database."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from io import BytesIO
from pathlib import Path
import json
import os
import threading
import unittest
from unittest.mock import patch
from wsgiref.validate import validator

import hosted
from hosted import HostedGame, PostgresStore, create_app, request
import server
from test_chests import FakeBeacon


class SnapshotStore:
    def __init__(self):
        self.data = None
        self.lock = threading.Lock()

    @contextmanager
    def locked(self):
        with self.lock:
            yield self.data, self.save

    def save(self, data):
        self.data = data


def invoke(store, path, method, payload=None, token=''):
    app = validator(create_app(path, store))
    data = json.dumps(payload).encode() if payload is not None else b''
    result = {}
    environ = {'REQUEST_METHOD': method, 'PATH_INFO': '/api/' + path,
               'SCRIPT_NAME': '', 'QUERY_STRING': '', 'SERVER_NAME': 'localhost',
               'SERVER_PORT': '80', 'SERVER_PROTOCOL': 'HTTP/1.1',
               'CONTENT_TYPE': 'application/json', 'CONTENT_LENGTH': str(len(data)),
               'HTTP_AUTHORIZATION': 'Bearer ' + token if token else '',
               'wsgi.version': (1, 0), 'wsgi.url_scheme': 'http',
               'wsgi.input': BytesIO(data), 'wsgi.errors': BytesIO(),
               'wsgi.multithread': True, 'wsgi.multiprocess': True, 'wsgi.run_once': False}

    def start(status, headers):
        result.update(status=int(status.split()[0]), headers=dict(headers))

    chunks = app(environ, start)
    try:
        result['body'] = json.loads(b''.join(chunks))
    finally:
        chunks.close()
    return result


class Behavior:
    def test_new_instances_share_solo_and_party_state(self):
        first = invoke(self.store, 'login', 'POST', {'name': 'Ника'})['body']
        second = invoke(self.store, 'login', 'POST', {'name': 'Мила'})['body']
        self.assertEqual(first['state']['me']['level'], 1)
        self.assertEqual(first['state']['me']['zats'], 0)
        self.assertEqual(first['state']['items'], [])
        self.assertEqual(first['state']['wallet'], {'mode': 'offline', 'online': False})
        self.assertEqual(len(first['state']['zones']), 15)
        self.assertEqual(server.ZONES[0][2][0], 66000)
        lead = invoke(self.store, 'action', 'POST', {'action': 'create'}, first['token'])
        self.assertEqual(lead['status'], 200, lead['body'])
        joined = invoke(self.store, 'action', 'POST',
                        {'action': 'join', 'code': lead['body']['party']['code']}, second['token'])
        self.assertEqual(joined['status'], 200, joined['body'])
        view = invoke(self.store, 'state', 'GET', token=first['token'])
        self.assertEqual(len(view['body']['party']['members']), 2)
        self.assertEqual(view['headers']['Cache-Control'], 'private, no-store')
        rejected = invoke(self.store, 'action', 'POST', {'action': 'wallet'}, first['token'])
        self.assertEqual(rejected['status'], 400)

    def test_duplicate_name_race(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            both = list(pool.map(lambda _: invoke(self.store, 'login', 'POST', {'name':'Одинаковый'}), range(2)))
        self.assertEqual(sorted(view['status'] for view in both), [200, 409])


class HostedTests(Behavior, unittest.TestCase):
    def setUp(self):
        self.store = SnapshotStore()

    def test_testnet_relay_checks_auth_network_and_confirmed_output(self):
        key = "a" * 64
        address = "utest1" + "x" * 64
        env = {"VERCEL_ENV": "preview", "VEILFALL_TESTNET_ADDRESS": address,
               "VEILFALL_TESTNET_RELAY_TOKEN": key}
        with patch.dict(os.environ, env):
            seller = invoke(self.store, "login", "POST", {"name": "Test seller"})["body"]
            buyer = invoke(self.store, "login", "POST", {"name": "Test buyer"})["body"]
            self.assertFalse(buyer["state"]["wallet"]["online"])
            with closing(HostedGame(":memory:")) as game:
                game.db.deserialize(self.store.data)
                item = game.db.execute("INSERT INTO items(owner,slot,variant,rarity) VALUES (?,?,?,?)",
                                       (seller["state"]["me"]["id"], "decor", 13, 2)).lastrowid
                self.store.data = game.db.serialize()
            sale = invoke(self.store, "action", "POST", {"action": "sell", "item": item, "price": 60000},
                          seller["token"])
            self.assertEqual(sale["status"], 200, sale)
            lot = sale["body"]["market"][0]["id"]
            receipt = {"txid": "c"*64, "pool": "orchard", "index": 0, "amount": 60000,
                       "memo": buyer["state"]["wallet"]["memo"], "lot": lot, "confirmations": 3}
            payload = {"network": "testnet", "address": address, "receipts": [receipt]}
            post = lambda payload, token: invoke(self.store, "wallet_sync", "POST", payload, token)
            self.assertEqual(post(payload, buyer["token"])["status"], 404)
            self.assertEqual(post({**payload, "network": "mainnet"}, key)["status"], 400)
            self.assertEqual(post({**payload, "receipts": [{**receipt, "confirmations": 2}]}, key)["status"], 400)
            self.assertEqual(post(payload, key)["status"], 200)
            self.assertEqual(post(payload, key)["status"], 200)
            bought = invoke(self.store, "state", "GET", token=buyer["token"])["body"]
            sold = invoke(self.store, "state", "GET", token=seller["token"])["body"]
            self.assertTrue(bought["wallet"]["online"])
            self.assertEqual([x["id"] for x in bought["items"]], [item])
            self.assertEqual((sold["me"]["zats"], bought["me"]["zats"]), (60000, 0))
            self.assertEqual(set(bought["ranks"]), {"seconds", "power", "opened"})
            with patch.dict(os.environ, {"VERCEL_ENV": "production"}):
                self.assertEqual(post(payload, key)["status"], 404)

    def test_ready_reports_storage_without_creating_player(self):
        with patch.object(self.store, 'ready', create=True) as probe:
            self.assertEqual(invoke(self.store, 'ready', 'GET')['body'], {'ready': True})
            probe.assert_called_once_with()
            self.assertIsNone(self.store.data)

    def test_registration_limit_and_keeper_survive_snapshot_reloads(self):
        for i in range(5):
            login = invoke(self.store, "login", "POST", {"name": f"Hero{i}"})
            self.assertEqual(login["status"], 200)
            self.assertEqual(len(login["body"]["state"]["market"]), 6)
            self.assertEqual(login["headers"]["Content-Security-Policy"], server.CSP)
        self.assertEqual(invoke(self.store, "login", "POST", {"name": "Hero5"})["status"], 429)

    def test_requires_auth_and_methods_before_opening_storage(self):
        with patch.object(self.store, 'locked', side_effect=AssertionError):
            self.assertEqual(invoke(self.store, 'state', 'GET')['status'], 401)
            self.assertEqual(invoke(self.store, 'action', 'GET')['status'], 405)
            self.assertEqual(invoke(self.store, 'login', 'POST', [])['status'], 400)
            self.assertEqual(invoke(self.store, 'login', 'POST', {'name':'A'*9000})['status'], 400)

    def test_bounded_catchup_persists_once_per_request(self):
        at = 1_000_000
        dep = lambda when, endpoint, token='', data=None: request(
            self.store, endpoint, token, data or {}, lambda: when)
        _, initial = dep(at, 'login', data={'name':'Долгая охота'})
        token = json.loads(initial)['token']
        later = at + (server.BATCH * 3 + 1) * server.TURN_MS / 1000
        with patch.object(HostedGame, 'action', side_effect=AssertionError):
            status, body = dep(later, 'action', token, {'action':'farm', 'active':False})
            self.assertEqual(status, 409, body)
            status, body = dep(later, 'state', token)
            self.assertTrue(json.loads(body)['battle']['catchingUp'])
        status, _ = dep(later, 'action', token, {'action':'farm', 'active':False})
        self.assertEqual(status, 409)
        status, finished = dep(later, 'action', token, {'action':'farm', 'active':False})
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(finished)['battle']['active'])
        self.assertGreater(json.loads(finished)['me']['wins'], 0)

    def test_chests_survive_between_instances(self):
        beacon, now = FakeBeacon(), [1000.0]

        def call(endpoint, token='', data=None):
            status, body = request(self.store, endpoint, token, data or {}, clock=lambda: now[0], beacon=beacon)
            self.assertEqual(status, 200)
            return json.loads(body)
        token = call('login', data={'name': 'Aru'})['token']
        now[0] += 60
        sealed = call('state', token)
        self.assertEqual((sealed['chests'][0]['height'], sealed['items']), (103, []))
        beacon.tip = 104
        ready = call('state', token)
        self.assertTrue(ready['chests'][0]['ready'])
        self.assertEqual((ready['chests'][0]['hash'], ready['items'], ready['me']['opened']), (None, [], 0))
        action = {'action': 'openChest', 'chest': ready['chests'][0]['id']}
        opened = call('action', token, action)
        self.assertEqual(opened['openedChest']['hash'], beacon.of(103))
        self.assertEqual(opened['items'][-1]['proof']['hash'], beacon.of(103))
        beacon.tip += 5
        self.assertEqual(call('state', token)['items'], opened['items'])
        with self.assertRaises(server.GameError) as retry:
            request(self.store, 'action', token, action, clock=lambda: now[0], beacon=beacon)
        self.assertEqual(retry.exception.status, 409)

    def test_bulk_chest_results_persist_through_new_hosted_instances(self):
        beacon, now = FakeBeacon(), [1000.0]

        def call(endpoint, token='', data=None):
            status, body = request(self.store, endpoint, token, data or {}, clock=lambda: now[0], beacon=beacon)
            self.assertEqual(status, 200)
            return json.loads(body)
        token = call('login', data={'name': 'BulkHero'})['token']
        now[0] += 60
        first = call('state', token)['chests'][0]
        beacon.tip = 101
        now[0] += 60
        second = call('state', token)['chests'][1]
        beacon.tip = 105
        now[0] += 60
        waiting = call('state', token)['chests'][2]
        result = call('action', token, {'action':'openReadyChests'})
        self.assertEqual([c['id'] for c in result['openedChests']], [first['id'], second['id']])
        self.assertTrue(any(c['id'] == waiting['id'] and not c['hash'] for c in result['chests']))
        self.assertEqual(result['me']['opened'], second['last'])
        retry = call('action', token, {'action':'openReadyChests'})
        self.assertEqual((retry['openedChests'], retry['items']), ([], result['items']))

    def test_network_is_used_only_on_vercel_and_not_on_every_request(self):
        looks = []
        with patch.object(hosted, '_beacon', None), patch.object(hosted, '_looked', 0), \
                patch.object(hosted.veil.Beacon, 'refresh', lambda beacon: looks.append(beacon)):
            self.assertIsNone(hosted.live_beacon())
            with patch.dict(os.environ, {'VERCEL': '1'}):
                first = hosted.live_beacon()
                self.assertIs(hosted.live_beacon(), first)
            self.assertEqual(len(looks), 1)

    def test_packed_and_older_snapshots_are_readable(self):
        plain = b'SQLite format 3\0' + bytes(50_000)
        self.assertEqual(hosted.unpack(hosted.pack(plain)), plain)
        self.assertLess(len(hosted.pack(plain)), 1000)
        self.assertEqual(hosted.unpack(memoryview(plain)), plain)
        self.assertIsNone(hosted.unpack(None))
        with self.assertRaises(server.GameError):
            hosted.unpack(hosted.pack(bytes(hosted.MAX_DB + 1)))

    def test_failed_save_is_not_reported_as_success(self):
        with patch.object(self.store, 'save', side_effect=RuntimeError('private value')):
            with self.assertLogs(level='ERROR') as logs:
                failure = invoke(self.store, 'login', 'POST', {'name':'Руна'})
            self.assertEqual(failure['status'], 503)
            self.assertNotIn('private value', str(logs.output) + str(failure))


@unittest.skipUnless(os.getenv('VEILFALL_TEST_DATABASE_URL'), 'throwaway Postgres not configured')
class RealPostgresTests(Behavior, unittest.TestCase):
    def setUp(self):
        # Require a test-only migration namespace; never touch a live state row.
        from uuid import uuid4
        from psycopg import connect, sql
        from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
        url = os.environ['VEILFALL_TEST_DATABASE_URL']
        namespace = 'veilfall_test_' + uuid4().hex
        with connect(url, sslmode='verify-full', sslrootcert='system') as conn:
            conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(namespace)))

        def cleanup():
            with connect(url, sslmode='verify-full', sslrootcert='system') as conn:
                conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(namespace)))

        self.addCleanup(cleanup)
        parts = urlsplit(url)
        query = [(key, value) for key, value in parse_qsl(parts.query) if key != 'options']
        query.append(('options', '-csearch_path=' + namespace))
        scoped = urlunsplit(parts._replace(query=urlencode(query)))
        env = patch.dict(os.environ, {'VEILFALL_DATABASE_URL': scoped})
        env.start()
        self.addCleanup(env.stop)
        with connect(scoped, sslmode='verify-full', sslrootcert='system') as conn:
            migration = (Path(__file__).parent / 'deploy/vercel-schema.sql').read_text()
            conn.execute(migration)
        self.store = PostgresStore()

    def test_snapshot_is_downloaded_only_after_another_instance_changed_it(self):
        here, there, read = PostgresStore(), PostgresStore(), []
        original = PostgresStore.pick_row

        def watched(db, lock, column='image'):
            read.append(column)
            return original(db, lock, column)
        with patch.object(PostgresStore, 'pick_row', staticmethod(watched)):
            token = json.loads(request(here, 'login', '', {'name': 'Aru'})[1])['token']
            read.clear()
            for _ in range(3):
                request(here, 'state', token, {})
            self.assertEqual(read, ['xmin::text'] * 3)
            # A plain snapshot from before packing is accepted, then replaced by a packed one.
            request(there, 'login', '', {'name': 'Bolat'})
            read.clear()
            state = json.loads(request(here, 'state', token, {})[1])
            self.assertEqual(read, ['xmin::text', 'image'])
            self.assertEqual(len(state['ranks']['power']), 2)
            # A failed request must not leave a copy that the database never accepted.
            before = here.cache
            with self.assertRaises(server.GameError):
                request(here, 'state', 'wrong token', {})
            self.assertEqual(here.cache, before)


if __name__ == '__main__':
    unittest.main()
