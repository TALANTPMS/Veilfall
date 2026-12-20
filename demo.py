"""Standalone, deliberately labelled local playtest. No RPC and no persistent data."""
import threading
import argparse
import itertools
import server

class ScriptedRolls:
    def __init__(self):
        # Always roll the first tier, cycling through slot samples.
        self.seq = itertools.cycle(v for i in list(range(14))+[14,15]
                                  for v in (0.0,(i+.3)/14 if i<14 else .996+(i-14)*.002))
    def random(self):
        return next(self.seq)

class TestGame(server.Game):
    def login(self, name, *, address=None):
        login = super().login(name, address=address)
        with self._transaction():
            self.db.execute("UPDATE players SET zats=500000,coins=500,level=? WHERE id=?",
                            (len(server.ZONES), login['state']['me']['id']))
            p=self._auth(login['token'])
            self._restart(self._room(p['room']),int(self.clock()*1000),"Тестовый стенд · баланс условный")
        login['state']=self.state(login['token'])
        return login
    def _snapshot(self,*args):
        state=super()._snapshot(*args)
        state['wallet']={'mode':'demo','online':False}
        return state

def make_game(showcase=False):
    if showcase:
        return TestGame(':memory:',rng=ScriptedRolls())
    return server.Game(':memory:')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--host',default='127.0.0.1')
    cli.add_argument('--port',type=int,default=8081)
    cli.add_argument('--showcase', action='store_true', help='opt-in scripted drops and unlocked zones')
    args=cli.parse_args()
    game=make_game(args.showcase)
    with server.make_server(args.host,args.port,game) as http:
        done=threading.Event()
        def play():
            while not done.wait(.4):
                game.tick()
        task=threading.Thread(target=play,daemon=True)
        task.start()
        print(('LOCAL SHOWCASE: scripted drops. ' if args.showcase else 'LOCAL PREVIEW: natural drop rates, wallet disabled. ') + ('http://%s:%d/' % http.server_address), flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            done.set()
            task.join()
            game.close()
