"""Offline tests; optionally exercise real Postgres on a throwaway database."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
import json
import os
import threading
import unittest
from unittest.mock import patch
from wsgiref.validate import validator

from hosted import HostedGame, PostgresStore, create_app, request
import server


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
        self.assertEqual(server.ZONES[0][2][0], 3000)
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

    def test_ready_reports_storage_without_creating_player(self):
        with patch.object(self.store, 'ready', create=True) as probe:
            self.assertEqual(invoke(self.store, 'ready', 'GET')['body'], {'ready': True})
            probe.assert_called_once_with()
            self.assertIsNone(self.store.data)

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


if __name__ == '__main__':
    unittest.main()
