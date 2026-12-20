
'use strict';
const $=id=>document.getElementById(id),modal=$('modal'),sessionKey='veilfall1';
const screens={battle:'Бой',bag:'Инвентарь',market:'Рынок',cup:'Рейтинг'};
const skills={cleave:'Круговой удар',shield:'Щит',counter:'Контрудар'};
const details={cleave:'100% урона первой цели и 70% остальным.',shield:'Поглощает до трети максимального здоровья. Остаток щита переносится между боями, заряд возвращается после возрождения.',counter:'После удара врага наносит в ответ 60% атаки, если герой выжил.'}
let S,screen='battle',journal='all',rank='seconds',market='all',slot='',busy=false,polling=false,rev=0,deadline=0,prior='',toastTimer;
const stored=name=>{try{return localStorage.getItem(name)}catch{return null}};
const motion=stored('motion');
let key=stored(sessionKey),sound=false,reduced=motion?motion==='off':matchMedia('(prefers-reduced-motion:reduce)').matches;
document.body.classList.toggle('reduce',reduced);
const fmt=n=>Number(n).toLocaleString(I18n.lang==='en'?'en-US':'ru-RU',{maximumFractionDigits:8});
const money=n=>`${(n/1e8).toFixed(8).replace(/0+$/,'').replace(/\.$/,'')} tZEC`;
const pct=n=>n.toLocaleString(I18n.lang==='en'?'en-US':'ru-RU',{minimumFractionDigits:2,maximumFractionDigits:7})+'%';
const time=n=>[Math.floor(n/3600),Math.floor(n/60)%60,n%60].map(x=>String(x).padStart(2,'0')).join(':');
const coin='<span class="coin"></span>',zec='<span class="zec">Z</span>';
const btn=(k,body,cl='',off=false)=>`<button class="${cl}" data-click="${k}" ${off?'disabled':''}>${body}</button>`;
const iconBtn=(k,icon,title)=>`<button class="icon" aria-label="${title}" title="${title}" data-click="${k}">${I(icon)}</button>`;
const stat=(k,body)=>`<span class="stat">${I(k,17)}${body}</span>`;
const heading=(name,k)=>`<h2>${I(k)}${name}</h2>`;
const replace=(el,html)=>{if(el&&el._html!==html){el.innerHTML=html;el._html=html}};
const put=(id,html)=>replace($(id),html);
const activeZone=()=>S.zones[S.battle.zone-1];
const leader=()=>S.me.id===S.party.leader;
const partyMember=id=>S.party.members.find(x=>'p'+x.id===id);
const equipped=s=>S.items.find(it=>it.slot===s&&it.equipped);
const mine=()=>S.party.members.find(m=>m.id===S.me.id);
const zoneBg=z=>z.arena;
function toast(msg){clearTimeout(toastTimer);$('toast').textContent=msg;$('toast').classList.add('show');toastTimer=setTimeout(()=>$('toast').classList.remove('show'),3600)}
function popup(title,html,wide=false){
 modal.className=wide?'wide':'';
 modal.innerHTML=`<div class="dialogTop"><h2>${title}</h2>${iconBtn('close','close','Закрыть')}</div><div class="inner">${html}<div id="err" role="alert"></div></div>`;
 if(!modal.open)modal.showModal();modal.scrollTop=0
}
function fail(e){let msg=e.message||'Сервер недоступен';if(modal.open&&$('err'))$('err').textContent=msg;else toast(msg)}
async function request(path,data,token=key){
 const r=await fetch('/api/'+path,{method:data?'POST':'GET',headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},body:data?JSON.stringify(data):undefined,signal:AbortSignal.timeout(12000)});
 const result=await r.json();if(!r.ok)throw Object.assign(new Error(result.error),{status:r.status});return result
}
async function poll(){
 if(!key||busy||polling||document.hidden)return;
 polling=true;const r=rev;
 try{
  const data=await request('state');if(rev===r)update(data)
 }catch(e){
  if(e.status===401){key=null;try{localStorage.removeItem(sessionKey)}catch{}S=null;welcome();fail(e)}
  else {$('signal')._html=null;$('signal').innerHTML='<i class="red"></i>Нет связи';deadline=performance.now()+1200}
 }finally{polling=false}
}
async function act(action,fields={},message=''){
 if(busy)return;busy=true;rev++;
 try{const v=await request('action',{action,...fields});modal.close();update(v);if(message)toast(message);if(['equip','unequip','upgrade','buy','sell','salvage'].includes(action))playSfx('confirm');return v}
 catch(e){fail(e);return false}
 finally{busy=false}
}
function tabs(obj,cur,cmd){
 return Object.entries(obj).map(([id,name])=>btn(cmd+':'+id,name,cur===id?'selected':'')).join('')
}
function paintHeader(){
 let demo=S?.wallet.mode==='demo';
 let status=$('testStatus');
 if(demo&&!status){
  status=document.createElement('div');status.id='testStatus';
  status.textContent='ТЕСТ · Условный баланс, без Zcash. Предмет за каждую победу. Данные временные.';
  document.querySelector('.news').after(status)
 }else if(!demo&&status)status.remove();
 put('nav',Object.entries(screens).map(([k,v])=>btn('tab:'+k,I(k)+v,screen===k?'current':'',!S)).join(''));
 put('tools',`${S?`<span class="funds" title="Монеты для улучшений">${coin}${fmt(S.me.coins)}</span>`:''}${iconBtn('sound',sound?'sound':'mute',sound?'Выключить звук':'Включить звук')}${iconBtn('settings','settings','Настройки')}`);
 put('feedLabel',I('radio',17)+'<b>Добыча</b>');
 put('signal',S?'<i></i>В сети':'');
 if(!S?.feed.length)put('feed',`<span class="emptyNews">${S?'Здесь появятся первые находки игроков сервера':'Победи, дождись блока Zcash, открой сундук, проверь результат'}</span>`);
 else {
  let events=S.feed.slice(0,12).map(f=>`<span><b>${f.name}</b> добыл ${rarity(f)} <b style="color:${palette[f.rarity]}">${f.item}</b></span>`).join('');
  put('feed',`<div class="ticker" style="--speed:${Math.max(14,S.feed.length*5)}s">${events}${events}${events}</div>`)
 }
}
const keyWarning='Браузер может забыть вход после очистки данных, в режиме инкогнито или на другом устройстве. Без ключа доступ к герою не восстановить.';
function showAccess(first=false){
 popup(first?'Сохрани ключ входа':'Личный ключ',`<p>${keyWarning}</p><p>Ключ даёт полный доступ к герою. Никому его не передавай.</p><code id="secret">${key}</code>${btn('copy:secret','Копировать')}`)
}
function welcome(){
 paintHeader();put('main',`<section class="start"><div class="scene wood"><div class="cast"><div class="actor human" style="left:28%">${figure()}</div><div class="actor slug" style="left:72%"><img src="slug.webp" alt="Слизень"></div></div><div class="opening"><small>Зона 01</small><h1>Лесная опушка</h1></div></div>
 <div class="join"><div><h2>Создай героя</h2><p class="pitch">Добычу в каждом сундуке решает будущий блок Zcash Testnet, а не наш сервер. Проверить может любой.</p><p>Автобой продолжится, даже когда ты закроешь игру.</p><p>После создания героя скопируй ключ входа и сохрани его отдельно.</p></div>
 <form id="login"><input required minlength="2" maxlength="18" name="nick" placeholder="Имя героя" aria-label="Имя героя" autocomplete="off"><button class="gold">Начать бой ${I('next')}</button></form></div></section>
 <div class="restore">Уже играл на другом устройстве? ${btn('restore','Войти по ключу','link')}</div>`)
}
function openScreen(k){
 screen=k;prior='';$('main').innerHTML='';$('main')._html=null;paintHeader();draw();window.scrollTo(0,0)
}
function update(data){
 const old=S;S=data;deadline=performance.now()+S.battle.remaining;
 if(!old){openScreen('battle');return}
 if(old.party.code!==S.party.code||old.battle.catchingUp)prior='';
 paintHeader();draw();
 if(old.me.maxZone<S.me.maxZone)toast('Открыта зона «'+S.zones[S.me.maxZone-1].name+'»');
 if(old.items.length<S.items.length&&!busy)toast('В рюкзаке новый предмет');
 if(modal.open&&$('partyList'))partyList();
 if(modal.open&&$('payBalance'))$('payBalance').textContent=money(S.me.zats);
 if(modal.open&&$('paySteps'))paySteps();
}
function draw(){
 if(!S)return;
 if(screen==='battle')battle();else if(screen==='bag')bag();else if(screen==='market')shop();else ratings();
}
const foeThreat=h=>S.enemyThreats?.[h.id]||'unknown';
const enemyThreat=h=>({low:'Низкая',even:'Равный',danger:'Опасный'})[foeThreat(h)]||'Неизвестно';
const abilityNames={bleed:'Кровотечение',burn:'Ожог',double:'Двойной удар'};
const enemyMark=h=>[`Ур. ${h.level}`,enemyThreat(h),h.armor>0?`Броня ${h.armor}`:'',abilityNames[h.ability]].filter(Boolean).join(' · ');
const damageSpan=h=>Number.isInteger(h.minDamage)&&h.minDamage!==h.maxDamage?h.minDamage+'–'+h.maxDamage:(h.attack??0);
const enemyDetails=h=>enemyMark(h)+' · Урон '+damageSpan(h);
const afflictionMark=h=>Object.entries(h.afflictions||{}).filter(([key])=>abilityNames[key]).map(([key,v])=>`${abilityNames[key]}: ${v.turns}`).join(' · ');
function combatant(h,i,group){
 const enemy=!!h.type,n=group.length,m=enemy?null:partyMember(h.id),x=n===1?28:n===2?[34,16][i]:[40,25,10][i];
 const name=n===1&&!enemy?'':`<small class="tag">${h.name}</small>`;
 return `<div id="${h.id}" class="actor ${h.type||'human'} ${h.leader?'leader':''} n${n} ${!h.hp?'fallen':''} ${h.id===S.battle.turn?'turn':''}" style="left:${enemy?100-x:x}%;--player:${i};z-index:${4-i}">
 ${name}${enemy?`<img src="${h.type}.webp" alt="${h.name}">`:figure(m.gear)}${enemy?`<small class="enemyMark threat-${foeThreat(h)}" title="${h.name} · ${enemyDetails(h)}" aria-label="${h.name} · ${enemyDetails(h)}">${enemyMark(h)}</small>`:''}${h.shield?'<div class="ward"></div>':''}</div>`
}
function health(h){
 const hero=!h.type,m=hero?partyMember(h.id):null,afflicted=hero?afflictionMark(h):'';
 return `<div class="health ${hero?'ally':'foe'} ${S.battle.turn===h.id?'now':''}"><div class="face">${hero?figure(m.gear,true):`<img src="${h.type}.webp" alt="">`}</div>
 <div class="vital"><div class="name"><b>${h.name}</b>${h.shield?`<span>+${h.shield} щит</span>`:hero?`<span>Ур. ${m.level}</span>`:''}</div><small class="foeLevel ${afflicted?'wounded':''}" ${hero&&!afflicted?'hidden':''} title="${hero?afflicted:enemyDetails(h)}">${hero?afflicted:enemyMark(h)}</small>
 <div class="hp"><i style="width:${100*h.hp/h.maxHp}%"></i><strong>${h.hp} / ${h.maxHp}</strong></div></div></div>`
}
function battle(){
 const b=S.battle,p=S.party,m=S.me,z=activeZone();
 if(!$('arena')){
  $('main').innerHTML=`<div class="toolbar" id="bar"></div>
   <section id="arena"><div id="land" class="scene"><div class="motes"></div><div id="actors" class="cast"></div><div id="turn"></div><div id="meta"></div>${iconBtn('full','expand','Развернуть арену')}<div id="hud"></div></div></section>
   <section id="chests" aria-live="polite"></section>
   <div class="details"><div class="panel journal"><div class="cap">${heading('Журнал боя','log')}<div id="filters" class="seg"></div></div><div id="events"></div></div>
   <div id="summary" class="panel"></div></div>`;
  document.querySelector('.motes').innerHTML=Array.from({length:27},(_,i)=>`<i style="left:${(i*37)%100}%;top:${24+i*53%50}%;animation-delay:-${i*.74}s"></i>`).join('');
 }
 put('bar',`<div class="row"><button class="zoneTitle" data-click="zones"><span class="zoneNum">${String(z.id).padStart(2,'0')}</span><h1>${z.name}</h1>${I('down')}</button>${btn('odds',I('gem',17)+'<span>Шансы добычи</span>','odds')}</div><div class="row">${btn('party',I('group')+'Отряд <em>'+p.members.length+'/3</em>')}${btn('farm',I(b.active?'pause':'play',18)+(leader()?b.active?'Пауза':'Продолжить':b.active?'Автобой':'Пауза'),'gold',!leader())}</div>`);
 $('land').className='scene '+zoneBg(z)+' zone'+z.id+(b.active?'':' paused');
 put('meta',`<span>Бой №${b.number}</span><span>Раунд ${b.round}</span>`);
 const t=[...b.heroes,...b.enemies].find(h=>h.id===b.turn);
 const msg=b.catchingUp?'Расчёт боёв':!b.active?'Пауза':b.outcome==='win'?(b.reviveRemaining>0?'Победа · Возрождение':'Победа!'):b.reviveRemaining>0?(b.outcome==='loss'?'Поражение · Возрождение':'Возрождение отряда'):b.outcome==='loss'?'Поражение':t?.id==='p'+m.id?'Ваш ход':'Ход · '+t?.name;
 put('turn',`<div class="turnBox">${I(b.outcome?'cup':'battle',16)}<strong>${msg}</strong><span id="seconds"></span><div id="timer"></div></div>`);
 tick();
 put('actors',b.heroes.map(combatant).join('')+b.enemies.map(combatant).join(''));
 put('hud',`<div class="team n${b.heroes.length}">${b.heroes.map(health).join('')}</div><div class="vs">VS</div><div class="team n${b.enemies.length}">${b.enemies.map(health).join('')}</div>`);
 Chests.draw();
 latestAttack(b);
 put('filters',tabs({all:'Все',results:'Итоги'},journal,'journal'));
 let lines=journal==='all'?S.log:S.results;
 put('events',lines.map(l=>`<div class="ev ${l.kind}"><time>${new Date(l.at).toLocaleTimeString('ru-RU')}</time>${I(({win:'cup',loss:'skull',hit:'battle',info:'spark',drop:'gem',market:'market'})[l.kind]||'log',16)}<span>${l.text}</span></div>`).join('')||'<p>Здесь появится результат первого боя.</p>');
 put('summary',`<div class="cap">${heading('Прогресс героя','chart')}${btn('tab:bag','Профиль'+I('next',15),'link')}</div>
 <div class="xp"><div><b>Уровень ${m.level}</b><span>${m.xp} / ${m.nextXp} XP</span></div><div class="track"><i style="width:${100*m.xp/m.nextXp}%"></i></div></div>
 <div class="stats"><div>${stat('cup','Победы')}<strong>${fmt(m.wins)}</strong></div><div>${stat('skull','Поражения')}<strong>${fmt(m.losses)}</strong></div><div>${stat('clock','В бою')}<strong>${time(m.seconds)}</strong></div></div>`)
}
function latestAttack(b){
 const last=b.last,stamp=last?.at||0,previous=prior;
 prior=stamp;
 // Animate a fresh turn, not historical turns on login, tab restore or catch-up.
 if(!stamp||previous===''||stamp<=previous||document.hidden||b.catchingUp||!b.active||b.duration-b.remaining>1350)return;
 const impact=strike(last);
 if(reduced||impact==null)return;
 const source=$(last.actor);
 if(!source||swordHero(source))return;
 for(const hit of last.hits){
  const target=$(hit.target);
  if(!target)continue;
  const flash=document.createElement('span');
  flash.className='attackTrace '+(hit.damage?'':'guarded');
  flash.setAttribute('aria-hidden','true');
  const dir=hit.target===last.actor?(source.classList.contains('human')?-1:1):Math.sign(target.offsetLeft-source.offsetLeft);
  flash.style.setProperty('--strike-dir',dir||1);
  flash.style.setProperty('--impact-delay',impact+'ms');
  target.append(flash);
  setTimeout(()=>flash.remove(),impact+490);
 }
}
function tick(){
 if(!S||!$('timer'))return;
 const b=S.battle,left=b.active?Math.max(0,deadline-performance.now()):b.remaining;
  const reviving=b.reviveRemaining>0;
  const shown=reviving?Math.max(0,b.reviveRemaining-(b.remaining-left)):left;
 $('seconds').textContent=b.active?(shown/1000).toFixed(1)+' с':'';
 $('timer').style.width=(shown/(reviving?b.duration*2:b.duration)*100)+'%'
}
setInterval(tick,90);
setInterval(()=>{if(S?.battle.active&&performance.now()>=deadline-5)poll()},105);
setInterval(()=>{if(!document.hidden)poll()},4000);
setInterval(()=>{if(document.hidden)poll()},30000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden){prior='';poll()}});


function rarity(it){
 return `<span class="rarity" style="color:${palette[it.rarity]}">${S.rarities[it.rarity]}</span>`
}
const ITEM_ATLAS_ORDER=['weapon','shield','dagger','head','shoulderL','shoulderR','chest','belt','legs','knees','bootL','bootR','enchant','decor','hawk','hound'];
function atlasIcon(it){
 const tier=it.rarity;
 if(!Number.isInteger(tier)||tier<0||tier>=gearAtlases.length||!gearAtlases[tier])return '';
 const i=ITEM_ATLAS_ORDER.indexOf(it.kind);
 if(i<0)return '';
 const xy=['0%','33.333333%','66.666667%','100%'];
 return `<span class="gearSprite" aria-hidden="true" style="--gear-image:url(${gearAtlases[tier]});--gear-x:${xy[i%4]};--gear-y:${xy[Math.floor(i/4)]}"></span>`
}
function itemIcon(it){
 const icon=atlasIcon(it)||(it.slot==='pet'||it.kind==='shield'?`<img src="${it.kind}.webp" alt="">`:I(it.kind,30));
 return `<div class="itemIcon ${it.rarity>=2||it.upgrade?'shine':''}" style="color:${palette[it.rarity]}">${icon}</div>`
}
function label(it){return it.name+(it.upgrade?' +'+it.upgrade:'')}
function itemRow(it,lot){
 return btn((lot?'lot:'+lot.id:'item:'+it.id),`${itemIcon(it)}<div class="stretch"><b>${label(it)}</b><div>${rarity(it)} · ${slots[it.slot]}</div></div><strong>${lot?money(lot.price):it.listed?'На рынке':it.equipped?'Надето':''}</strong>${I('next',16)}`,'itemRow')
}
function bag(){
 const m=S.me,items=S.items.filter(i=>!i.equipped&&(!slot||slot===i.slot));
 put('main',`<div class="toolbar"><h1>Инвентарь</h1>${stat('power','Сила '+m.power)}${btn('equipBest','Надеть лучшее','gold',!S.items.some(i=>!i.equipped&&!i.listed))}</div>
 <div class="bagGrid"><div class="panel"><div class="cap">${heading(m.name,'head')}<strong>Ур. ${m.level}</strong></div>
 <div class="dress"><div class="doll">${figure(mine().gear)}</div>
 <div class="equipment">${Object.entries(slots).map(([key,v])=>{
  let it=equipped(key);return btn(it?'item:'+it.id:'slot:'+key,`<span class="slotIcon" style="color:${it?palette[it.rarity]:''}">${(it&&atlasIcon(it))||I(it?.kind||key,21)}</span><span>${v}${it?`<b style="color:${palette[it.rarity]}">${label(it)}</b>`:''}</span>`,key===slot?'focus':'')
 }).join('')}</div></div>
 <div class="attributes">${stat('weapon','Урон '+damageSpan(m))}${stat('shield','Броня '+m.armor)}${stat('heart','HP '+m.maxHp)}</div>
 <div class="caps">${[m.skills.includes('cleave')?'Меч':'Кулаки',...m.skills.map(s=>skills[s])].join(' · ')}</div></div>
 <div class="panel"><div class="cap">${heading(slot?slots[slot]:'Рюкзак','bag')}${slot?btn('clear','Все вещи','link'):`<b>${items.length}</b>`}</div>
 ${items.map(i=>itemRow(i)).join('')||`<div class="empty">${I(slot||'bag',45)}<h3>${slot?'Нет подходящих вещей':'Рюкзак пуст'}</h3><p>${slot==='pet'?'Ястреб и пёс встречаются с третьей зоны.':'Побеждай на арене или покупай вещи на рынке. Предметы выпадают редко.'}</p>${btn('odds','Шансы добычи')}</div>`}
 </div></div>`)
}
function itemInfo(it){
 const current=equipped(it.slot);
 return `<div class="row">${itemIcon(it)}<div>${rarity(it)}<div>${slots[it.slot]}</div></div></div>
 ${['attack','armor','hp'].map((k,i)=>{
  const d=it[k]-(current?.[k]||0);
  return `<div class="pair"><span>${['Атака','Броня','Здоровье'][i]}</span><b>+${it[k]} ${it.equipped?'':`<span class="${d>0?'green':d<0?'coral':''}">(${d>0?'+':''}${d})</span>`}</b></div>`
 }).join('')}
 ${!it.equipped?`<p>В скобках указано изменение при замене. Сейчас в слоте ${current?label(current):'ничего нет'}.</p>`:''}
 ${it.proof?btn('proof:'+it.id,'Проверить, какой блок создал предмет','link'):''}
 ${it.skill?`<p><strong>${skills[it.skill]}</strong> · ${details[it.skill]}</p>`:''}
 <p>Базовая цена ${money(it.base)}</p>`
}
function itemDialog(id){
 const it=S.items.find(x=>x.id===id);if(!it)return;
 popup(label(it),itemInfo(it)+(it.listed?btn('cancel:'+S.market.find(l=>l.item.id===id)?.id,'Снять с рынка'):
 `<div class="actions">${btn((it.equipped?'unequip':'equip')+':'+id,it.equipped?'Снять':'Надеть','gold')}${it.cost?btn('upgrade:'+id,`Улучшить ${coin} ${fmt(it.cost)}`,'',it.cost>S.me.coins):'Макс. уровень'}${!it.equipped&&it.sellable?btn('sell:'+id,'Продать'):''}${!it.equipped&&it.salvage?btn('salvage:'+id,'Разобрать '+coin+it.salvage):''}</div>`))
}
function shop(){
 const list=S.market.filter(l=>market==='all'||l.mine);
 put('main',`<div class="toolbar"><h1>Рынок</h1>${btn('wallet',zec+money(S.me.zats)+' '+I('down',16))}</div>
 <div class="panel"><div class="cap"><div class="seg">${tabs({all:'Все лоты',my:'Мои лоты'},market,'market')}</div>${btn('listItem','Продать','gold')}</div>
 ${list.map(l=>itemRow(l.item,l)).join('')||`<div class="empty">${I('market',48)}<h3>Лотов пока нет</h3><p>Выставь добычу из рюкзака по базовой цене или дороже.</p>${btn('tab:bag','В инвентарь')}</div>`}</div>
 <div class="note">${I('lock',17)}<span>Zcash Testnet · ${connection()} Имена сторон скрыты в окне сделки. Монеты за бои тратятся только на улучшения.</span></div>`)
}
function connection(){if(S.wallet.mode==='demo')return 'Демо без сети. Баланс условный.';return S.wallet.mode==='offline'?'Эта копия игры не принимает платежи.':S.wallet.online?'Кошелёк подключён.':'Нет связи с кошельком.'}
function lotDialog(id){
 let l=S.market.find(l=>l.id===id);if(!l)return toast('Лот уже снят');
 popup(label(l.item),itemInfo(l.item)+`<div class="pair"><b>Цена</b><b>${money(l.price)}</b></div>`+(l.mine?
 btn('cancel:'+id,'Снять с рынка'):
 `<p>На балансе ${money(S.me.zats)}</p><div class="actions">${btn('buy:'+id+':'+l.price,'Купить с баланса','gold',S.me.zats<l.price)}${btn('wallet:'+id,S.wallet.mode!=='demo'&&!S.wallet.online?'Как проходит оплата':'Из кошелька')}</div><p>${connection()}</p>`))
}
// Our own purchase on the public testnet, see deploy/TESTNET.md.
const realPurchase='https://testnet.cipherscan.app/tx/7872893ab9e272ea95d1a629b61a343b3d804e35f3226f018fe556350f7566c8';
function wallet(id){
 let w=S.wallet,lot=S.market.find(l=>l.id===id);
 const price=lot?lot.price:100000;
 const memo=w.memo+(lot?'/'+lot.id:'');
 const uri='zcash:'+w.address+'?amount='+(price/1e8).toFixed(8)+'&memo='+btoa(memo).replaceAll('=','').replaceAll('+','-').replaceAll('/','_');
 if(w.mode==='demo')return popup('Тестовый баланс','Эти числа нужны для проверки сделок. Транзакций в сети нет.');
 popup('Zcash Testnet',`<div class="pair">${zec}<strong id="payBalance">${money(S.me.zats)}</strong></div><p>${connection()} Баланс учитывается на сервере. Вывода нет. Только тестовые средства.</p>`+(w.online?
 `<h3>${lot?'Оплата лота №'+lot.id:'Пополнение'} · ${money(price)}</h3><p>Нужно подтверждений в сети — ${w.confirmations}. Сохрани memo без изменений.${lot?' Лот не резервируется. Если его уже купили или сумма отличается, платёж останется на балансе.':''}</p>
 <p id="paySteps" role="status">Ждём платёж</p>
 <a class="gold button" href="${uri}">Открыть кошелёк</a>
 <p>Адрес получателя</p><code>${w.address}</code><p>Memo</p><code>${memo}</code>${btn('copy:uri','Копировать ссылку','link')}<input type="hidden" id="uri" value="${uri}">`:
 `<h3>Как проходит покупка</h3><p>Игрок платит защищённым переводом с номером лота в memo. Сервер видит платёж ключом просмотра и выдаёт предмет. Потратить деньги этим ключом нельзя.</p>
 <a class="gold button" href="${realPurchase}" target="_blank" rel="noopener">Открыть настоящую покупку</a>
 <p>Так она выглядит для всех: комиссия и два защищённых действия. Не видно, кто заплатил, сколько и за что.</p><p>Чтобы принимать платежи, владелец сервера подключает тестовый кошелёк. Шаги описаны в README.</p>`))
}
function paySteps(){
 const seen=S.wallet.incoming?.[0];
 $('paySteps').textContent=seen?`Платёж виден в сети · подтверждений: ${seen.confirmations} из ${S.wallet.confirmations}`:'Ждём платёж'
}
function ratings(){
 const titles={seconds:'Время в бою',opened:'Открыто сундуков',power:'Сила героя'};
 put('main',`<div class="toolbar"><h1>Рейтинг</h1></div><div class="panel"><div class="cap"><div class="seg">${tabs(titles,rank,'rank')}</div></div>
 ${S.ranks[rank].map((r,i)=>`<div class="rank ${r.me?'me':''}"><span>${i+1}</span><b>${r.name}${r.me?' · вы':''}</b><strong>${rank==='seconds'?time(r.value):fmt(r.value)}</strong></div>`).join('')}</div>`)
}
function odds(zone){
 const z=S.zones[zone-1]||activeZone();
 if(S.wallet.mode==='demo')return popup('Тестовый режим','Выпадает один обычный предмет за каждую победу. На основном сервере шансы другие.');
 popup('Шансы за победу',`<div class="pair"><b>${z.name}</b>${btn('zones','Все зоны','link')}</div>`+z.chances.map((n,i)=>`<div class="pair">${rarity({rarity:i})}<b>${n?pct(n):'—'}</b></div>`).join('')+`<div class="pair"><b>Без предмета</b><b>${pct(z.empty)}</b></div><p>Одна независимая попытка для каждого героя. В первом сундуке предмет есть всегда.</p><p>${z.petChance?'Питомец входит в эти шансы. Вероятность за победу '+pct(z.petChance)+'.':'Питомцы встречаются с третьей зоны.'}</p>`)
}
function zones(){
 popup('Выбор локации',`<p>Номер зоны равен минимальному уровню каждого участника. ${leader()?'При переходе начнётся новый бой.':'Зону выбирает лидер.'}</p>`+S.zones.map(z=>{
 const locked=S.party.members.some(m=>m.level<z.level);
 return `<div class="zoneChoice">${btn('zone:'+z.id,`<span class="mini ${zoneBg(z)}">${z.id}</span><b>${z.name}<small>Ур. ${z.level}</small></b>${locked?I('lock',15):z.id===S.battle.zone?'●':''}`,'link',locked||!leader())}${btn('odds:'+z.id,I('gem',16)+' Шансы','link')}</div>`
 }).join(''))
}
function partyList(){
 const p=S.party;
 put('partyList',p.members.map(m=>`<div class="pair"><b>${m.name}${p.leader===m.id?' · лидер':''}</b>Ур. ${m.level}</div>`).join(''))
}
function party(){
 let code=S.party.code;
 popup('Отряд',`<div id="partyList"></div><p>До трёх игроков. Лидер выбирает локацию и управляет паузой. У каждого своя добыча.</p>`+(code?`<div class="pair"><b id="code">${code}</b>${btn('copy:code','Скопировать код')}</div><p>При выходе ты вернёшься в одиночный режим на паузе.</p>${btn('leave','Покинуть отряд')}`:
 `${btn('create','Создать комнату','gold')}<p>Или войди по коду друга на этом сервере</p><form id="join"><input required name="code" placeholder="Код комнаты" maxlength="6" minlength="6"><button>Войти</button></form>`));partyList()
}
function settings(){
 popup('Настройки',`<div class="pair">Уменьшить движение ${btn('motion',reduced?'Вкл.':'Выкл.')}</div><p>Останавливает бегущую строку и эффекты боя. Ленту можно открыть нажатием на «Добыча».</p>
 ${S?`<div class="pair"><b>${S.me.name}</b>${btn('access','Ключ входа')}</div><p>Сохрани ключ перед удалением данных браузера или сменой устройства.</p>`:''}<p>Veilfall · Независимый прототип для Zcash. Игровые монеты не конвертируются в tZEC.</p>`)
}
async function copy(k){
 let text=$(k).value||$(k).textContent;
 try{await navigator.clipboard.writeText(text)}catch{
 const t=document.createElement('textarea');modal.append(t);t.value=text;t.select();let ok=document.execCommand('copy');t.remove();if(!ok){$('err').textContent='Выдели текст вручную';return}
 }
 $('err').textContent='Скопировано'
}
document.addEventListener('click',async e=>{
 const a=e.target.closest('[data-click]');if(!a||busy)return;
 const [what,arg,m]=a.dataset.click.split(':'),id=Number(arg);
 switch(what){
 case 'close':modal.close();break;
 case 'tab':playSfx('menu');modal.close();slot='';openScreen(arg);break;
 case 'sound':sound=!sound;if(sound){soundOn()?.then(()=>playSfx('menu'))}else stopSounds();paintHeader();break;
 case 'motion':reduced=!reduced;try{localStorage.motion=reduced?'off':'on'}catch{}document.body.classList.toggle('reduce',reduced);settings();break;
 case 'settings':playSfx('menu');settings();break;
 case 'feed':popup('Последняя добыча',S?.feed.length?S.feed.map(f=>`<div class="pair"><span>${f.name} · ${f.item}</span>${rarity(f)}</div>`).join(''):'На сервере пока нет находок.');break;
 case 'access':showAccess();break;
 case 'copy':copy(arg);break;
 case 'restore':popup('Войти по ключу','<form id="recover"><input required name="key" type="password" placeholder="Личный ключ"><button>Войти</button></form>');break;
 case 'journal':journal=arg;draw();break;
 case 'rank':rank=arg;draw();break;
 case 'market':market=arg;draw();break;
 case 'clear':slot='';draw();break;
 case 'slot':slot=slot===arg?'':arg;draw();if(innerWidth<850)document.querySelector('.bagGrid .panel:last-child').scrollIntoView({block:'nearest'});break;
 case 'full':$('arena').classList.toggle('big');document.body.classList.toggle('noScroll');break;
 case 'farm':await act('farm',{active:!S.battle.active});break;
 case 'zones':zones();break;
 case 'zone':await act('zone',{zone:id});break;
 case 'odds':odds(id);break;
 case 'party':party();break;
 case 'create':if(await act('create'))party();break;
 case 'leave':await act('leave');break;
 case 'item':itemDialog(id);break;
 case 'openChest':await Chests.claim(id);break;
 case 'chest':Chests.dialog(id);break;
 case 'proof':Chests.item(id);break;
 case 'lot':lotDialog(id);break;
 case 'wallet':wallet(id);break;
 case 'buy':await act('buy',{lot:id,price:Number(m)},'Предмет в рюкзаке');break;
 case 'cancel':await act('cancel',{lot:id},'Лот снят');break;
 case 'equipBest':{
  const result=await act('equipBest');
  if(result){
   const count=result.equippedBestCount;
   toast(count?'Обновлено слотов: '+fmt(count):'Лучшие вещи уже надеты');
   if(count)playSfx('confirm');
  }
  break
 }
 case 'equip':case 'unequip':case 'upgrade':await act(what,{item:id},what==='equip'?'Надето':what==='upgrade'?'Улучшено':'Снято');break;
 case 'salvage':await act('salvage',{item:id},'Разобрано на монеты');break;
 case 'listItem':popup('Выбери вещь',S.items.filter(x=>x.sellable&&!x.listed&&!x.equipped).map(i=>itemRow(i).replace('item:','sell:')).join('')||'<p>В рюкзаке нет редких вещей для продажи. Надетый предмет сначала сними.</p>');break;
 case 'sell':{
  let item=S.items.find(i=>i.id===id);if(!item)return;
  popup('Продать · '+label(item),`<p>Минимум ${money(item.base)}. Укажи целую цену в затоши. 1 tZEC = 100 000 000 затоши.</p><form id="sell"><input type="hidden" name="item" value="${id}"><input aria-label="Цена в затоши" name="price" type="number" required min="${item.base}" value="${item.base}" max="1000000000"><button class="gold">Выставить</button></form><p id="calc">${money(item.base)}</p>`);
  modal.querySelector('[name=price]').oninput=e=>$('calc').textContent=money(+e.target.value);break
 }
 }
});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&!modal.open&&$('arena')?.classList.contains('big')){document.body.classList.remove('noScroll');$('arena').classList.remove('big')}
 if(e.code!=='KeyE'||e.repeat||e.ctrlKey||e.altKey||e.metaKey||modal.open||busy||e.target?.closest('input,textarea,select,[contenteditable]'))return;
 const open=$('chests')?.querySelector('.openChestBtn');
 if(open){e.preventDefault();open.click()}
});
document.addEventListener('submit',async e=>{
 e.preventDefault();if(busy)return;
 const f=new FormData(e.target),kind=e.target.id;
 if(kind==='join')return act('join',{code:f.get('code')});
 if(kind==='sell')return act('sell',{item:+f.get('item'),price:+f.get('price')},'Лот выставлен');
 busy=true;rev++;
 try{
  const data=kind==='login'?await request('login',{name:f.get('nick')}):{token:f.get('key').trim(),state:await request('state',null,f.get('key').trim())};
  key=data.token;try{localStorage.setItem(sessionKey,key)}catch{}modal.close();update(data.state);if(kind==='login')showAccess(true)
 }catch(err){fail(err)}finally{busy=false}
});
if(key){$('main').innerHTML='<p>Загрузка героя…</p>';poll()}else welcome();
