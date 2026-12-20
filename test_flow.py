"""An isolated HTTP acceptance test. No payment credentials or live ZEC."""
import json, tempfile, threading, unittest, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from http.server import HTTPServer, BaseHTTPRequestHandler
from server import Game, make_server
from wallet import Zallet

class Sequence:
    def __init__(self): self.seq = iter([0,0,0,0.1,0,0.17])
    def random(self): return next(self.seq, .9)


def serve(http):
    threading.Thread(target=http.serve_forever, daemon=True).start()
    return 'http://127.0.0.1:' + str(http.server_port)


class Flow(unittest.TestCase):
    def test_zallet_receiver_and_amount(self):
        w = Zallet('http://127.0.0.1:28232','utest1'+'x'*64)
        w.receivers = {'orchard':'utest1receiver','sapling':'ztestsapling1receiver'}
        note = dict(txid='e'*64,outindex=4,address='utest1receiver',pool='orchard',
                    walletInternal=False,confirmations=3,valueZat=1000,
                    memo=('VEIL-'+'1'*32+'/5').encode().hex()+'00'*32)
        self.assertEqual(w.parse(note)[-3:],(1000,'VEIL-'+'1'*32,5))
        for bad in (dict(walletInternal=True),dict(confirmations=2),dict(address='foreign'),
                    dict(address=None),dict(pool='transparent'),dict(valueZat=1.5),
                    dict(memo='00'),dict(valueZat=0),dict(pool='sapling')):
            self.assertIsNone(w.parse({**note,**bad}))
        with self.assertRaises(ValueError):
            Zallet('http://127.0.0.1:28232','u1'+'x'*64)

    def test_play(self):
        notes = []
        class Rpc(BaseHTTPRequestHandler):
            def do_POST(self):
                params = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                assert params['method'] in ('z_listunspent','z_listunifiedreceivers')
                result = notes if params['method']=='z_listunspent' else {'orchard':'utest1receiver'}
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(dict(id=1,result=result)).encode())
        rpc = HTTPServer(('127.0.0.1',0),Rpc)
        self.addCleanup(rpc.server_close)
        self.addCleanup(rpc.shutdown)
        w = Zallet(serve(rpc),'utest1'+'x'*64)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        clock = [1000]
        g = Game(tmp.name+'/game.db',clock=lambda:clock[0],rng=Sequence())
        self.addCleanup(g.close)
        w.attach(g)
        http = make_server('127.0.0.1',0,g)
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        url = serve(http)

        def req(token='', act=None, **fields):
            endpoint = 'state' if not act else 'login' if act=='login' else 'action'
            data = json.dumps(dict(action=act,**fields)).encode() if act else None
            request = urllib.request.Request(url+'/api/'+endpoint,data,{'Authorization':'Bearer '+token})
            try:
                with urllib.request.urlopen(request,timeout=5) as f: return json.load(f)
            except urllib.error.HTTPError as e:
                if e.code not in (400,409): raise
                return json.load(e)
        a = req(act='login',name='Лесник')['token']
        clock[0] += 48
        state = req(a)
        self.assertGreaterEqual(len(state['items']),3)
        self.assertEqual(len(state['feed']),3)
        # The starter zone only drops the two salvage tiers. Make
        # tradeable fixtures without giving the seller a wallet balance.
        with g._transaction():
            g.db.execute("UPDATE items SET rarity=2 WHERE owner=?", (state['me']['id'],))
        state = req(a)
        b,c = [req(act='login',name=n)['token'] for n in ('Странник','Охотник')]
        def pay(person, tx, lot='', value=.001):
            key = req(person)['wallet']['memo']+lot
            notes.append(dict(txid=tx*64,pool='orchard',outindex=0,valueZat=round(value*1e8),walletInternal=False,
                             confirmations=3,address="utest1receiver",memo=key.encode().hex()))
        pay(b,'b')
        notes[-1]['confirmations']=2
        w.sync(g)
        self.assertEqual(req(b)['me']['zats'],0)
        notes[-1]['confirmations']=3
        pay(c,'c')
        w.sync(g)
        w.sync(g)
        self.assertEqual(req(b)['me']['zats'],100000)
        s = state['items'][-1]
        i, p = s['id'], s['base']
        fail = lambda *a,**kw:self.assertIn('error',req(*a,**kw))
        req(a,'equip',item=i)
        fail(a,'sell',item=i,price=p)
        req(a,'unequip',item=i)
        fail(a,'sell',item=i,price=p-1,base=1)
        lot = req(a,'sell',item=i,price=p)['market'][0]['id']
        fail(a,'sell',item=i,price=p)
        fail(a,'buy',lot=lot,price=p)
        fail(b,'buy',lot=lot,price=1)
        self.assertNotIn('Лесник',str(req(b)['market']))
        self.assertNotIn('seller',str(req(b)['market']))
        self.assertNotIn('Странник',str(req(a)['market']))
        gate = threading.Barrier(2)
        def purchase(t):
            gate.wait()
            return req(t,'buy',lot=lot,price=p)
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(purchase,[b,c]))
        self.assertEqual(sum('error' in r for r in results),1)
        winner = [b,c]['error' in results[0]]
        self.assertEqual(req(winner)['me']['zats'],100000-p)
        self.assertEqual(req(a)['me']['zats'],p)
        self.assertTrue(all(l['shop'] for l in req(a)['market']))
        self.assertEqual(req(winner)['items'][0]['id'],i)
        self.assertEqual(set(req(a)['ranks']), {'seconds', 'opened', 'power'})
        self.assertFalse(any('Лесник' in m['text'] for m in req(winner)['log'] if m['kind']=='market'))
        self.assertFalse(any(req(winner)['me']['name'] in m['text'] for m in req(a)['log'] if m['kind']=='market'))
        i = state['items'][0]['id']
        lot = req(a,'sell',item=i,price=75000)['market'][0]['id']
        pay(b,'f','/'+str(lot),.00001)
        w.sync(g)
        self.assertEqual(req(b)['market'][0]['id'],lot)
        pay(b,'a','/'+str(lot),.00075)
        w.sync(g)
        w.sync(g)
        self.assertEqual(req(a)['me']['zats'],p+75000)
        self.assertTrue(any(it['id']==i for it in req(b)['items']))
        pay(c,'d','/'+str(lot),.00075)
        before = req(c)['me']['zats']
        w.sync(g)
        self.assertEqual(req(c)['me']['zats'],before+75000)
        code = req(a,'create')['party']['code']
        for token in (b,c): req(token,'join',code=code)
        clock[0] += 5
        self.assertEqual(len(req(a)['battle']['heroes']),3)
        self.assertEqual(req(a)['battle'],req(c)['battle'])
        fail(c,'farm',active=False)
        pause = req(a,'farm',active=False)
        clock[0] += 7200
        self.assertEqual(req(a)['me'],pause['me'])
        self.assertEqual(req(b)['battle'],pause['battle'])
        req(a,'farm',active=True)
        clock[0] += 3600
        self.assertTrue(req(a)['battle']['catchingUp'])
        for _ in range(4): state = req(a)
        self.assertEqual(state['me'],req(a)['me'])
        self.assertGreater(state['me']['wins'],pause['me']['wins'])
        self.assertEqual(len(req(c,'leave')['party']['members']),1)
        self.assertEqual(len(req(b)['party']['members']),2)
if __name__=='__main__': unittest.main()
