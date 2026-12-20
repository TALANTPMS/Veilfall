// The chest panel: which testnet block will decide the loot, and a check that needs no trust in us.
(()=>{
 const en=()=>document.documentElement.lang==='en',L=(ru,e)=>en()?e:ru,num=n=>Number(n).toLocaleString(en()?'en':'ru');
 const memory='veilfall.promises',find=id=>S.chests.find(c=>c.id===id);
 let shown=null,broken=null,seenHero=null,closedBefore=new Set(),openedBefore=new Set();
 const art=(state='sealed')=>`<svg class="chestArt ${state}" viewBox="0 0 96 86" aria-hidden="true">
  <ellipse cx="47" cy="72" rx="36" ry="7" fill="#11101a" opacity=".55"/>
  <g class="chestOpenLid" stroke="#241827" stroke-width="2" stroke-linejoin="round">
   <path d="M14 35 21 10 63 7 83 17 77 38Z" fill="#39263a"/>
   <path d="M21 12 62 9 79 18 74 33 18 31Z" fill="#a97435"/>
   <path d="M26 16 60 13 73 20 69 29 23 28Z" fill="#58313a"/>
   <path d="M27 20 59 17 69 22M24 24l37-3" fill="none" stroke="#81513b"/>
   <path d="M23 11 30 10 24 33 17 32Z M58 9 65 11 60 35 53 34Z" fill="#b48244"/>
   <path d="m21 12 6-1m31 0 6 2" stroke="#edbb63" stroke-width="1.5"/>
  </g>
  <path d="M12 38 30 31 73 31 85 43 75 65 23 70 12 61Z" fill="#3a2434" stroke="#1e1726" stroke-width="3" stroke-linejoin="round"/>
  <path d="M13 39 31 33h41l11 10-13 10-49-2Z" fill="#bf8b45" stroke="#513037" stroke-width="2"/>
  <path d="M20 40 34 36h36l8 7-10 6-44-1Z" fill="#211826"/>
  <path d="m21 49 49 2 12-8-4 18-10 8-47-2Z" fill="#774333" stroke="#392638" stroke-width="2"/>
  <path d="m70 52 12-8-4 17-10 8Z" fill="#513039"/>
  <path d="M22 53 68 55M24 61l39 2" stroke="#a46539" stroke-width="1.4"/>
  <path d="m72 55 8-6m-9 10 7-4" stroke="#8b573e" stroke-width="1.25"/>
  <path d="m20 49 8 1 1 17-8-1Z M62 51l8-1-2 19-8-1Z" fill="#a87742" stroke="#392638" stroke-width="1.5"/>
  <path d="m22 51 4 1m-3 12 4 1m37-11 4-1m-6 13 4-1" stroke="#eed078" stroke-width="1.6"/>
  <g class="chestShutLid" stroke="#241827" stroke-width="2" stroke-linejoin="round">
   <path d="M12 40v-9c1-9 7-15 16-16l41 1c7 1 13 6 15 13v14l-13 9-49-2Z" fill="#9e5d35"/>
   <path d="M13 32c2-8 7-14 16-15l39 1 8 7-9 4-44-1Z" fill="#d98c4c"/>
   <path d="m72 32 11-6 1 17-13 9Z" fill="#66383c"/>
   <path d="M24 33 67 35m-45 4 43 2" fill="none" stroke="#704038" stroke-width="1.3"/>
   <path d="m14 40 9 7 46 1 13-7v4l-11 7-49-2-8-5Z" fill="#d2a057"/>
   <path d="M27 16 34 16 28 30 27 49 20 48 20 31Z M61 17l7 1-4 13-1 19h-8l1-20Z" fill="#b58145" stroke="#62382f" stroke-width="1.4"/>
   <path d="m29 18 3 0m-7 13 1 13m37-25 3 1m-8 13-1 13" fill="none" stroke="#ebbc69" stroke-width="1.7"/>
   <path d="m39 40 14 1-1 11-6 4-7-5Z" fill="#e5b658"/>
   <path d="m44 46 4 0-1 5h-2Z" fill="#593538" stroke="none"/>
  </g>
  ${state==='loot'?`<g class="chestTreasure"><path d="m35 44 10-25 12 3 10 22-16 6Z" fill="#eea64a" opacity=".22"/><path d="m38 44 8-12 7 0 7 12-12 4Z" fill="#f8cb6e"/><path d="m46 32 3 15 6-8Z" fill="#fff1b8"/><path d="m24 32 2-4 2 4 4 2-4 2-2 4-2-4-4-2Z M66 24l2-4 2 4 4 2-4 2-2 4-2-4-4-2Z M47 12l2-4 2 4 4 2-4 2-2 4-2-4-4-2Z" fill="#ffe7a8" class="chestSparks"/></g>`:''}
 </svg>`;
 // The browser keeps every promise. A different block for the same chest later would be visible here.
 function remember(){
  let kept={};try{kept=JSON.parse(localStorage.getItem(memory))||{}}catch{}
  const mine=kept[S.me.id]||{},next={};
  for(const c of S.chests){
   if(!c.height)continue;
   if(mine[c.id]&&mine[c.id]!==c.height)broken={id:c.id,was:mine[c.id],now:c.height};
   next[c.id]=mine[c.id]||c.height
  }
  try{localStorage.setItem(memory,JSON.stringify({[S.me.id]:next}))}catch{}
 }
 const wins=c=>c.first===c.last?L(`Победа №${c.first}`,`Victory ${c.first}`):L(`Победы №${c.first}–${c.last}`,`Victories ${c.first}–${c.last}`);
 const loot=c=>S.items.filter(i=>c.items.includes(i.id));
 function draw(){
  const box=document.getElementById('chests');if(!box||!S)return;
  if(!S.chain){put('chests',`<p class="chainOff">${L('Этот сервер бросает добычу сам: проверить её нельзя. Так работает только демо.','This server rolls loot itself, so it cannot be checked. Only the demo does this.')}</p>`);return}
  remember();
  const sealed=S.chests.filter(c=>!c.hash),opened=S.chests.filter(c=>c.hash),next=[...sealed].reverse().find(c=>c.height),last=opened[0],tip=S.chain.tip;
  const sameHero=seenHero===S.me.id;
  const justOpened=sameHero?opened.filter(c=>!openedBefore.has(c.id)&&closedBefore.has(c.id)):[];
  seenHero=S.me.id;closedBefore=new Set(sealed.map(c=>c.id));openedBefore=new Set(opened.map(c=>c.id));
  const left=next?Math.max(0,next.height+S.chain.depth-tip):0;
  const cubes=next&&S.chain.online?Array.from({length:6},(_,i)=>next.height+S.chain.depth-5+i).map(h=>`<i class="${h<=tip?'mined':''} ${h===next.height?'key':''}" title="${num(h)}"><b>${h===next.height?art():''}</b><small>${String(h).slice(-3)}</small></i>`).join(''):'';
  let title, hint;
  if(!sealed.length){
   title=L('Выиграй бой, чтобы получить сундук','Win a fight to earn a chest');
   hint=!S.chain.online?L('Новые сундуки дождутся связи с Zcash. Результат появится здесь.','New chests will wait for Zcash to reconnect. The result will appear here.'):S.me.wins===0?L('В первом сундуке точно будет предмет.','Your first chest is guaranteed to contain an item.'):L('В следующих сундуках предмет может не выпасть.','Later chests may be empty.');
  }else if(!S.chain.online||!next){
   title=L('Сундук получен. Ждём сеть Zcash','Chest earned. Waiting for Zcash');
   hint=L('Когда сеть ответит, сундук откроется сам. Можешь играть дальше.','Once the network responds, the chest opens automatically. You can keep playing.');
  }else{
   title=L('Сундук получен. Откроется сам','Chest earned. It opens automatically');
   hint=left?L(`Добычу решит блок №${num(next.height)}. Осталось блоков: ${left}.`,`Block ${num(next.height)} decides the loot. Blocks remaining: ${left}.`):L('Нужные блоки уже есть. Ждём результат.','The blocks are ready. Waiting for the result.');
  }
  const namedLoot=items=>items.map(i=>`<span style="color:${palette[i.rarity]}">${label(i)}</span>`).join(', ');
  const reward=last?namedLoot(loot(last)):'';
  const recent=!reward&&S.items.filter(i=>i.proof?.hero===S.me.id).sort((a,b)=>b.proof.win-a.proof.win)[0];
  put('chests',`<div class="chestGuide"><b>${L('Сундуки Zcash','Zcash chests')}</b><span>${L('Победи → дождись блока Zcash Testnet → получи результат. Открытие бесплатное и автоматическое.','Win → wait for a Zcash Testnet block → see your result. Chests open free and automatically.')}</span></div>
   <div class="chestNow">${art()}<div><b>${title}</b><span>${hint}${sealed.length>1?L(` В ожидании: ${sealed.length}.`,` Waiting: ${sealed.length}.`):''}</span></div></div>
   ${cubes?`<div class="chainLine">${cubes}</div>`:''}
   <div class="chestLast ">${last?`${art(reward?'loot':'openEmpty')}<div><b>${L('Сундук открыт','Chest opened')}${reward?' · '+reward:''}</b><span>${reward?L('Предмет уже в инвентаре.','The item is already in your inventory.'):last.items.length?L('Предмета больше нет в инвентаре.','The item is no longer in your inventory.'):L('В этом сундуке новых предметов нет.','No new items in this chest.')}</span>${recent?`<span class="previousLoot"><br>${L('Предыдущая добыча:','Previous loot:')} ${namedLoot([recent])} · ${btn('tab:bag',L('Инвентарь','Inventory'),'link')}</span>`:''}</div>${btn('chest:'+last.id,L('Как проверить?','Verify result'),'link')}`:`<span>${L('Результат появится здесь после открытия.','The result will appear here when the chest opens.')}</span>`}</div>
   ${S.season?`<p class="season">${L('Сезон Build Weekend: ускоренный прогресс','Build Weekend season: faster progress')}</p>`:''}
   ${broken?`<p class="chainOff" role="alert">${L(`Сервер обещал сундуку блок ${num(broken.was)}, а назвал ${num(broken.now)}. Не доверяй этой добыче.`,`The server promised block ${num(broken.was)} and now names ${num(broken.now)}. Do not trust this loot.`)}</p>`:''}`)
  if(justOpened.some(c=>c.id===last?.id)){
   box.querySelector('.chestLast .chestArt')?.classList.add('opening');
   if(typeof playSfx==='function'){
    playSfx('chest', 90);
    if(reward)playSfx('loot', 390);
   }
  }
 }
 const chances=p=>p.win===1?S.chain.firstChances:S.zones[p.zone-1].chances;
 function dialog(id){const c=find(id);if(!c)return;open(c.items.map(i=>S.items.find(x=>x.id===i)).find(Boolean),c)}
 function item(id){const it=S.items.find(x=>x.id===id)||S.market.map(l=>l.item).find(x=>x.id===id);if(it?.proof)open(it)}
 function open(it,c){
  shown={it,proof:it?.proof||{hero:S.me.id,win:c.last,zone:c.zone,height:c.height,hash:c.hash}};
  const p=shown.proof;
  popup(L('Проверка сундука','Check this chest'),`<p>${L('Хеш блока браузер берёт у публичного обозревателя, а не у игры, и сам повторяет расчёт.','Your browser takes the block hash from a public explorer, not from the game, and repeats the calculation itself.')}</p>
   <div class="pair"><span>${L('Блок testnet','Testnet block')}</span><b><a href="https://testnet.cipherscan.app/block/${p.height}" target="_blank" rel="noopener">${num(p.height)}</a></b></div>
   <div class="pair"><span>${L('Герой, победа, зона','Hero, victory, zone')}</span><b>${p.hero} · ${p.win} · ${p.zone}</b></div>
   <label class="hashField">${L('Хеш блока. Измени любую цифру и увидишь, что проверка не пройдёт','Block hash. Change any digit and the check fails')}<input id="hash" spellcheck="false" autocomplete="off" maxlength="64" value=""></label>
   <div id="verdict" aria-live="polite">${L('Запрашиваю блок…','Asking for the block…')}</div>`,true);
  const field=document.getElementById('hash');field.addEventListener('input',()=>verify(field.value.trim()));
  Veil.blockHash(p.height).then(h=>{if(document.getElementById('hash')===field){field.value=h;verify(h)}},()=>{field.value=p.hash;verify(p.hash,true)})
 }
 async function verify(hash,own){
  const {it,proof:p}=shown,box=document.getElementById('verdict');if(!box)return;
  if(!/^[0-9a-f]{64}$/i.test(hash)){box.innerHTML=`<p class="bad">${L('В хеше 64 знака: цифры и буквы a–f','A hash has 64 characters: digits and a–f')}</p>`;return}
  const w=Veil.perMillion(chances(p)),r=await Veil.check(p,w,it||{},hash),same=hash.toLowerCase()===p.hash,ok=it?r.ok&&same:!r.found&&same;
  const sum=w.reduce((a,b)=>a+b,0),text=r.found?S.rarities[r.found[0]]:L('пусто','empty');
  box.innerHTML=`<div class="pair"><span>${L('Первое число','First number')}</span><b>${num(r.first)}</b></div>
   <div class="ruler"><i style="width:${sum/1e4}%"></i><u style="left:${r.first/1e4}%"></u></div>
   <p>${L(`Предмет есть, если число меньше ${num(sum)} из 1 000 000. Здесь: ${text}.`,`There is an item if the number is below ${num(sum)} of 1,000,000. Here: ${text}.`)}</p>
   <div class="pair"><span>${L('Второе число выбирает вещь','The second number picks the item')}</span><b>${num(r.second)}${ok&&it?' · '+it.name:''}</b></div>
   <p class="${ok?'good':'bad'}">${ok?(own?L('Расчёт сходится, но обозреватель не ответил: хеш взят у игры.','The calculation matches, but the explorer did not answer: this hash came from the game.'):L('Сходится. Эту добычу выбрал блок, а не сервер.','It matches. The block chose this loot, not the server.')):same?L('Не сходится. Блок не мог создать этот предмет.','It does not match. This block cannot have made this item.'):L('Не сходится. Это не хеш обещанного блока, и числа получаются другие.','It does not match. This is not the hash of the promised block, and the numbers are different.')}</p>`
 }
 globalThis.Chests={draw,dialog,item}
})();
