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
        # These steps read the Russian interface. English is checked separately.
        pg.add_init_script("localStorage.setItem('veilfall.lang','ru')")
        pg.on('pageerror',lambda e:errors.append(str(e)))
        pg.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
        pg.set_default_timeout(5500)
        return pg
    def login(page,base,name):
        page.goto(base)
        page.fill('#login input',name)
        page.click('#login button')
        page.wait_for_selector('#hud')
        expect(page.locator('dialog')).to_be_visible()
        expect(page.locator('dialog #secret')).to_be_visible()
        press(page,'close')
        expect(page.locator('dialog')).not_to_be_visible()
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
    def wins_of_first():
        return prod._one("SELECT wins FROM players WHERE id=1")['wins']
    assert wins_of_first()==0
    prod.tick()
    assert wins_of_first()==1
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
    expect(a.locator('#summary')).to_contain_text('Уровень 1')
    assert wins_of_first()==3
    print('Frozen tab OK')
    a.close()
    clock[0]+=120
    a=new(session)
    a.goto(base)
    a.wait_for_selector('#hud')
    wins=wins_of_first()
    assert wins>3
    a.reload()
    a.wait_for_selector('#hud')
    assert wins_of_first()==wins
    press(a,'farm')
    expect(a.locator('#turn')).to_contain_text('Пауза')
    a.close()
    clock[0]+=3500
    a=new(session)
    a.goto(base)
    expect(a.locator('#turn')).to_contain_text('Пауза')
    assert wins_of_first()==wins
    print('Close, re-entry, no duplicate, no paused awards OK')
    press(a,'odds')
    expect(a.locator('dialog')).to_contain_text('91,00%')
    press(a,'zones')
    press(a,'zone:2')
    expect(a.locator('.toolbar')).to_contain_text('Глухая чаща')
    press(a,'settings')
    press(a,'motion')
    press(a,'close')
    expect(a.locator('body')).to_have_class('reduce')
    press(a,'tab:market')
    press(a,'wallet')
    expect(a.locator('dialog')).to_contain_text('не принимает платежи')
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
    # The guaranteed starter item is for salvage. Buy a specific rare
    # weapon from the Keeper to exercise upgrades and a player resale.
    press(a,'tab:market')
    blade=demo._one('SELECT l.id,l.item FROM lots l JOIN items i ON i.id=l.item WHERE i.variant=0')
    press(a,'lot:'+str(blade['id']))
    a.locator('dialog [data-click^="buy:"]').click()
    expect(a.locator('dialog')).to_be_hidden()
    press(a,'tab:bag')
    a.wait_for_selector('.itemRow')
    first=a.locator('[data-click="item:'+str(blade['item'])+'"]')
    press(a,'equipBest')
    expect(a.locator('#toast')).to_contain_text('Обновлено слотов:')
    equipped_blade=a.locator('.equipment [data-click="item:'+str(blade['item'])+'"]')
    expect(equipped_blade).to_be_visible()
    equipped_blade.click()
    a.locator('dialog [data-click^="upgrade:"]').click()
    expect(equipped_blade.locator('b')).to_contain_text('+1')
    equipped_blade.click()
    a.locator('dialog [data-click^="unequip:"]').click()
    first.click()
    a.locator('dialog [data-click^="sell:"]').click()
    expect(a.locator('form#sell [name=price]')).to_have_value('60000')
    a.click('form#sell button')
    a.wait_for_selector('dialog',state='hidden')
    sale=demo._one('SELECT id FROM lots WHERE item=?',blade['item'])
    press(b,'tab:market')
    b.locator('[data-click="lot:'+str(sale['id'])+'"]').click()
    assert 'Рысь' not in b.locator('dialog').inner_text()
    b.locator('dialog [data-click^="buy:"]').click()
    expect(b.locator('dialog')).to_be_hidden()
    for pg, balance in ((a, '0.005 tZEC'), (b, '0.0044 tZEC')):
        pg.reload()
        pg.wait_for_selector('#hud')
        press(pg,'tab:market')
        expect(pg.locator('[data-click="wallet"]')).to_contain_text(balance)
        expect(pg.locator('[data-click="lot:'+str(sale['id'])+'"]')).to_have_count(0)
        press(pg,'tab:bag')
    expect(first).to_have_count(0)
    expect(b.locator('[data-click="item:'+str(blade['item'])+'"]')).to_contain_text('+1')

    press(b,'tab:cup')
    if b.locator('[data-click="rank:opened"]').count():
        press(b,'rank:opened')
    expect(b.locator('.rank.me')).to_contain_text('Метель')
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
