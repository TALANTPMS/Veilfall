"""Optional UI acceptance tests. Run only on local in-memory servers."""
import threading
import os
import re
import time
from playwright.sync_api import sync_playwright, expect
from server import Game, make_server
from demo import TestGame, ScriptedRolls

def host(game):
    web=make_server('127.0.0.1',0,game)
    threading.Thread(target=web.serve_forever,daemon=True).start()
    address='http://127.0.0.1:'+str(web.server_port)
    return address,web

def press(page,what):
    page.locator(('dialog ' if page.locator('dialog').is_visible() else '')+'[data-click="'+what+'"]').first.click()

def layout(page):
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),page.url

def inspect(browser):
    errors=[]
    def new(context=None):
        pg=(context or browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)).new_page()
        pg.on('pageerror',lambda e:errors.append(str(e)))
        pg.set_default_timeout(5500)
        return pg
    def login(page,base,name):
        page.goto(base)
        page.fill('#login input',name)
        page.click('#login button')
        page.wait_for_selector('#hud')
        layout(page)
    def snap(page,name):
        if os.getenv('SNAPS'):
            page.screenshot(path=os.path.join(os.environ['SNAPS'],name+'.png'),full_page=True)
    clock=[1000]
    prod=Game(':memory:',clock=lambda:clock[0])
    base,http=host(prod)
    a=new()
    login(a,base,'Искатель')
    session=a.context
    # Headless Chromium does not mark background tabs hidden. Exercise the
    # actual visibilitychange handler plus the browser lifecycle freeze.
    a.evaluate("""Object.defineProperty(document,'hidden',{configurable:true,value:true});
                   document.dispatchEvent(new Event('visibilitychange'))""")
    clock[0]+=20
    a.wait_for_timeout(1300)
    assert prod._one("SELECT wins FROM players")['wins']==0
    prod.tick()
    assert prod._one("SELECT wins FROM players")['wins']==1
    a.evaluate("""delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))""")
    expect(a.locator('#summary .stats strong').first).to_have_text('1')
    cdp=session.new_cdp_session(a)
    cdp.send('Page.setWebLifecycleState',{'state':'frozen'})
    clock[0]+=28
    prod.tick()
    cdp.send('Page.setWebLifecycleState',{'state':'active'})
    a.wait_for_timeout(200)
    print('Hidden-state simulation and catchup OK')
    a.reload()
    expect(a.locator('#summary')).to_contain_text('Уровень 2')
    assert prod._one('select wins from players')['wins']==3
    print('Frozen tab OK')
    a.close()
    clock[0]+=120
    a=new(session)
    a.goto(base)
    a.wait_for_selector('#hud')
    wins=prod._one('select wins from players')['wins']
    assert wins>3
    a.reload()
    a.wait_for_selector('#hud')
    assert prod._one('select wins from players')['wins']==wins
    press(a,'farm')
    expect(a.locator('#turn')).to_contain_text('Пауза')
    a.close()
    clock[0]+=3500
    a=new(session)
    a.goto(base)
    expect(a.locator('#turn')).to_contain_text('Пауза')
    assert prod._one('select wins from players')['wins']==wins
    print('Close, re-entry, no duplicate, no paused awards OK')
    press(a,'odds')
    expect(a.locator('dialog')).to_contain_text('99,52%')
    press(a,'zones')
    press(a,'zone:2')
    expect(a.locator('.toolbar')).to_contain_text('Глухая чаща')
    press(a,'settings')
    press(a,'motion')
    press(a,'close')
    expect(a.locator('body')).to_have_class('reduce')
    press(a,'tab:market')
    press(a,'wallet')
    expect(a.locator('dialog')).to_contain_text('без Zallet')
    a.close()
    http.shutdown()
    http.server_close()
    prod.close()
    demo=TestGame(':memory:',clock=lambda:clock[0],rng=ScriptedRolls())
    base,http=host(demo)
    a,b,c=new(),new(),new()
    login(a,base,'Рысь')
    login(b,base,'Метель')
    login(c,base,'Сокол')
    clock[0]+=6
    a.reload()
    a.wait_for_selector('#actors')
    press(a,'tab:bag')
    a.wait_for_selector('.itemRow')
    first=a.locator('.itemRow').first
    first.click()
    a.locator('dialog [data-click^="equip:"]').click()
    expect(a.locator('.equipment b')).to_have_count(1)
    a.locator('.equipment b').click()
    a.locator('dialog [data-click^="upgrade:"]').click()
    expect(a.locator('.equipment b')).to_contain_text('+1')
    a.locator('.equipment b').click()
    a.locator('dialog [data-click^="unequip:"]').click()
    first.click()
    a.locator('dialog [data-click^="sell:"]').click()
    a.click('form#sell button')
    a.wait_for_selector('dialog',state='hidden')
    press(b,'tab:market')
    b.wait_for_selector('.itemRow')
    b.locator('.itemRow').first.click()
    assert 'Рысь' not in b.locator('dialog').inner_text()
    b.locator('dialog [data-click^="buy:"]').click()
    expect(b.locator('dialog')).to_be_hidden()
    press(b,'tab:bag')
    expect(b.locator('.itemRow')).to_contain_text(['+1'])
    press(b,'tab:cup')
    press(b,'rank:spent')
    expect(b.locator('.rank').first).to_contain_text('Метель')
    print('Browser equip, upgrade, sell, buy and ranking OK')
    press(a,'tab:battle')
    press(a,'party')
    press(a,'create')
    code=a.locator('#code').inner_text()
    press(a,'close')
    for pg in (b,c):
        press(pg,'tab:battle')
        press(pg,'party')
        pg.fill('#join input',code)
        pg.click('#join button')
        expect(pg.locator('dialog')).to_be_hidden()
    expect(a.locator('.actor.human')).to_have_count(3)
    press(a,'zones')
    press(a,'zone:7')
    expect(a.locator('.actor')).to_have_count(6)
    for w in (320,390,768,1360):
        a.set_viewport_size({'width':w,'height':844})
        layout(a)
        if w==390:snap(a,'party')
    press(a,'zones')
    press(a,'zone:10')
    a.wait_for_selector('.actor.dragon')
    snap(a,'dragon')
    for zone, arena, foe in [(11,'frost','frostwolf'), (12,'aqueduct','relicguard'),
                              (13,'mire','bogbeast'), (14,'observatory','starwarden'),
                              (15,'veil','veilwyrm')]:
        press(a,'zones')
        press(a,'zone:'+str(zone))
        a.wait_for_selector('#land.'+arena+' .actor.'+foe)
        layout(a)
        expect(a.locator('#land')).to_have_class(re.compile(arena))
        snap(a,arena)
    for pg in (a,b,c):
        for section in ['bag','market','cup','battle']:
            press(pg,'tab:'+section)
            layout(pg)
    print('3-player room, 6 fighters, dragon and responsive layouts OK')
    assert not errors,errors
    http.shutdown()
    http.server_close()
    demo.close()

if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROME'),args=['--disable-gpu','--disable-dev-shm-usage'])
        try:
            inspect(browser)
        finally:
            browser.close()
