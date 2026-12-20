// The chest panel: which testnet block will decide the loot, and a check that needs no trust in us.
(()=>{
 const en=()=>document.documentElement.lang==='en',L=(ru,e)=>en()?e:ru,num=n=>Number(n).toLocaleString(en()?'en':'ru');
 const memory='veilfall.promises';
 let shown=null,broken=null,openingHero=null,claimHistory=[],claiming=false,checking=0;
 const find=id=>S.chests.find(c=>c.id===id)||(openingHero===S.me.id?claimHistory.find(c=>c.id===id):null);
 const art=(state='sealed')=>`<svg class="chestArt ${state}" viewBox="0 0 96 86" aria-hidden="true">
  <ellipse cx="47" cy="72" rx="36" ry="7" fill="#11101a" opacity=".55"/>
  <g class="chestOpenLid" stroke="#241827" stroke-width="2" stroke-linejoin="round">
   <path d="M17 39V28C17 16 25 10 42 10h20c12 0 19 7 19 18v11Z" fill="#bb8249"/>
   <path d="M23 37v-9c0-9 7-13 20-13h18c9 0 14 5 14 13v9Z" fill="#ca8952" stroke="#805139"/>
   <path d="M27 24c11-5 26-6 42-3M24 29c13-4 31-5 47-2M24 34c13-4 31-4 47-1" fill="none" stroke="#9a613c" stroke-width="1"/>
   <path d="M23 20c3-4 6-5 10-6v24h-7l-3-4Z M61 12c4 0 6 1 9 2v24h-7Z" fill="#d8a957" stroke="#744936" stroke-width="1.2"/>
   <path d="m27 25 2-1m-1 8 2-1m35-10 2 1m-1 8 2 1" stroke="#ffe0a1" stroke-width="1.8" stroke-linecap="round"/>
  </g>
  <path d="M14 40q1-6 9-7h49q8 0 11 8v22q-1 7-9 10H24q-10-2-10-10Z" fill="#58333a" stroke="#1e1726" stroke-width="3" stroke-linejoin="round"/>
  <path d="M16 41q2-7 11-7h44q8 1 10 7l-9 10H26Z" fill="#dda467" stroke="#785036" stroke-width="2"/>
  <path d="M22 42l6-5h42l5 4-7 7H28Z" fill="#835137"/>
  <path d="M28 45q3-3 8-3h31l3 2-3 3H28Z" fill="#d19460"/>
  <path d="m32 44 28 0" stroke="#ae714a" stroke-width="1"/>
  <path d="M19 47q4 4 10 4h41l11-8v20q0 6-9 8H27q-7-1-8-7Z" fill="#985739" stroke="#563239" stroke-width="2"/>
  <path d="M69 52l12-8v19q-1 5-11 8Z" fill="#72443c"/>
  <path d="M23 56q5 2 12 2h31M24 64q6 2 12 2h27" fill="none" stroke="#bf7947" stroke-width="1.4"/>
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
  const sealed=S.chests.filter(c=>!c.hash),opened=S.chests.filter(c=>c.hash);
  const readyQueue=sealed.filter(c=>c.ready);
  const ready=readyQueue[0],next=sealed.find(c=>!c.ready);
  const last=opened[0],tip=S.chain.tip;
  const left=next?.height?Math.max(0,next.height+S.chain.depth-tip):0;
  const cubes=!ready&&next?.height&&S.chain.online?Array.from({length:6},(_,i)=>next.height+S.chain.depth-5+i).map(h=>`<i class="${h<=tip?'mined':''} ${h===next.height?'key':''}" title="${num(h)}"><b>${h===next.height?art():''}</b><small>${String(h).slice(-3)}</small></i>`).join(''):'';
  let title, hint;
  if(ready){
   title=readyQueue.length>1?L('Сундуки готовы к открытию','Chests ready to open'):L(`Сундук №${num(ready.id)} готов к открытию`,`Chest #${num(ready.id)} is ready`);
   hint=wins(ready)+' · '+L(`Блок №${num(ready.height)} подтверждён`,`Block ${num(ready.height)} confirmed`)+(ready.first===1?L(' · Гарантированный предмет',' · Guaranteed item'):'');
   hint+=' · '+L(`Готово в очереди: ${num(readyQueue.length)}`,`Ready in queue: ${num(readyQueue.length)}`);
  }else if(!sealed.length){
   title=L('Выиграй бой, чтобы получить сундук','Win a fight to earn a chest');
   hint=S.me.wins===0?L('Сундук за первую победу точно содержит предмет.','The chest for your first victory is guaranteed to contain an item.'):L('В следующих сундуках предмет может не выпасть.','Later chests may be empty.');
  }else{
   title=L('Сундук получен. Ждём блок Zcash','Chest earned. Waiting for Zcash');
   hint=!S.chain.online||!next?.height?L('Как только блок подтвердится, появится кнопка открытия.','The open button appears once the block is confirmed.'):left?L(`Блок №${num(next.height)}. Осталось блоков: ${left}.`,`Block ${num(next.height)}. Blocks remaining: ${left}.`):L('Ждём подтверждение блока.','Waiting for the block confirmation.');
  }
  const namedLoot=items=>items.map(i=>`<span style="color:${palette[i.rarity]}">${label(i)}</span>`).join(', ');
  const reward=last?namedLoot(loot(last)):'';
  const recent=!reward&&S.items.filter(i=>i.proof?.hero===S.me.id).sort((a,b)=>b.proof.win-a.proof.win)[0];
  put('chests',`<div class="chestGuide"><b>${L('Сундуки Zcash','Zcash chests')}</b><span>${L('Победи → дождись блока Zcash Testnet → открой сундук. Это бесплатно.','Win → wait for a Zcash Testnet block → open the chest. It’s free.')}</span></div>
   <div class="chestNow ${ready?'chestReady':''}">${art()}<div><b>${title}</b><span>${hint}</span>${ready?`<button class="gold openChestBtn" data-click="openChest:${ready.id}" aria-keyshortcuts="E" ${claiming?'disabled':''}>${readyQueue.length>1?L('Открыть все готовые','Open all ready chests'):L('Открыть сундук','Open chest')} <kbd aria-hidden="true">E</kbd></button>`:''}</div></div>
   ${cubes?`<div class="chainLine">${cubes}</div>`:''}
   <div class="chestLast ">${last?`${art(reward?'loot':'openEmpty')}<div><b>${L('Сундук открыт','Chest opened')}${reward?' · '+reward:''}</b><span>${reward?L('Предмет уже в инвентаре.','The item is already in your inventory.'):last.items.length?L('Предмета больше нет в инвентаре.','The item is no longer in your inventory.'):L('Предметов из этого сундука в инвентаре нет.','Nothing from this chest is in your inventory.')}</span>${recent?`<span class="previousLoot"><br>${L('Предыдущая добыча:','Previous loot:')} ${namedLoot([recent])} · ${btn('tab:bag',L('Инвентарь','Inventory'),'link')}</span>`:''}</div>${btn('chest:'+last.id,L('Как проверить?','Verify result'),'link')}`:`<span>${L('Результат появится здесь после открытия.','The result will appear here when the chest opens.')}</span>`}</div>
   ${S.season?`<p class="season">${L('Сезон Build Weekend: ускоренный прогресс','Build Weekend season: faster progress')}</p>`:''}
   ${broken?`<p class="chainOff" role="alert">${L(`Сервер обещал сундуку блок ${num(broken.was)}, а назвал ${num(broken.now)}. Не доверяй этой добыче.`,`The server promised block ${num(broken.was)} and now names ${num(broken.now)}. Do not trust this loot.`)}</p>`:''}`)
 }
 async function claim(id){
  const pending=find(id);
  if(!pending?.ready||pending.hash||busy||claiming)return;
  claiming=true;
  const trigger=document.getElementById('chests')?.querySelector('.openChestBtn');
  if(trigger){trigger.disabled=true;trigger.textContent=L('Открываем…','Opening…')}
  const chests=[];
  let cursor=null,more=false,failed=false;
  try{
   // The usual queue needs one request. Very large queues are processed in bounded pages.
   for(let page=0;page<8;page++){
    const result=await act('openReadyChests',cursor===null?{}:{afterChest:cursor});
    if(!result){failed=true;more=chests.length>0;break}
    chests.push(...(result.openedChests??[]));
    more=!!result.moreReadyChests;
    const next=result.nextReadyChestCursor;
    if(!more||!Number.isSafeInteger(next)||next<=(cursor??0))break;
    cursor=next;
   }
  }finally{claiming=false;draw()}
  if(!chests.length){if(failed)poll();else toast(L('Готовых сундуков больше нет.','No ready chests left.'));return}
  openingHero=S.me.id;
  claimHistory=chests;
  const rewards=chests.flatMap(loot);
  const list=rewards.slice(0,10).map(it=>`<div class="chestRewardCard">${itemIcon(it)}<div><strong style="color:${palette[it.rarity]}">${label(it)}</strong><small>${rarity(it)}</small></div></div>`).join('');
  const body=list?list+(rewards.length>10?`<p>${L(`Ещё предметов в инвентаре: ${num(rewards.length-10)}.`,`More items in the inventory: ${num(rewards.length-10)}.`)}</p>`:''):`<p>${L('Новых предметов не выпало.','No new items dropped.')}</p>`;
  const one=chests.length===1;
  const summary=one?L(`Блок №${num(chests[0].height)}`,`Block ${num(chests[0].height)}`):L(`Предметов: ${num(rewards.length)} · Пустых сундуков: ${num(chests.filter(c=>!c.items.length).length)}`,`Items: ${num(rewards.length)} · Empty chests: ${num(chests.filter(c=>!c.items.length).length)}`);
  const verify=one?btn('chest:'+chests[0].id,L('Проверить результат','Verify result'),'link'):`<details class="chestProofList"><summary>${L('Проверить отдельный сундук','Verify an individual chest')}</summary>${chests.map(c=>btn('chest:'+c.id,L(`Сундук №${num(c.id)} · блок №${num(c.height)}`,`Chest #${num(c.id)} · block ${num(c.height)}`),'link')).join('')}</details>`;
  popup(one?L(`Сундук №${num(chests[0].id)} открыт`,`Chest #${num(chests[0].id)} opened`):L(`Открыто сундуков: ${num(chests.length)}`,`Chests opened: ${num(chests.length)}`),`<div class="chestReveal">
   <div class="chestScene">${art(rewards.length?'loot':'openEmpty').replace('class="chestArt ','class="chestArt opening ')}</div>
   <div class="chestRevealResult">${body}<small>${summary}</small>
    ${more?`<small>${L('Есть ещё готовые сундуки. Открой оставшиеся следующим нажатием.','More chests are ready. Open the rest with another click.')}</small>`:''}
    <div class="chestRevealButtons">${btn(rewards.length?'tab:bag':'close',rewards.length?L('В инвентарь','View inventory'):L('Продолжить','Continue'),'gold')}${one?verify:''}</div>
    ${one?'':verify}
   </div></div>`);
  if(typeof playSfx==='function'){
   playSfx('chest',90);
   if(rewards.length)playSfx('loot',390);
  }
 }
 const chances=p=>p.win===1?S.chain.firstChances:
  (p.lootVersion??1)===1?(S.chain.legacyChances?.[p.zone-1]??S.zones[p.zone-1].chances):S.zones[p.zone-1].chances;
 const known=()=>[...S.items,...S.market.map(l=>l.item)];
 function dialog(id){
  const c=find(id);if(!c?.hash)return;
  const kept=new Map();
  for(const it of known())if(it.proof?.hero===S.me.id&&it.proof.win>=c.first&&it.proof.win<=c.last)kept.set(it.proof.win,it);
  open({hero:S.me.id,win:c.last,zone:c.zone,height:c.height,hash:c.hash,lootVersion:c.lootVersion},c.first,c.last,kept)
 }
 function item(id){const it=known().find(x=>x.id===id);if(it?.proof)open(it.proof,it.proof.win,it.proof.win,new Map([[it.proof.win,it]]))}
 function open(proof,first,last,kept){
  shown={proof,first,last,kept};
  popup(L('Проверка сундука','Check this chest'),`<p>${L('Хеш блока браузер берёт у публичного обозревателя, а не у игры, и сам повторяет расчёт.','Your browser takes the block hash from a public explorer, not from the game, and repeats the calculation itself.')}</p>
   <div class="pair"><span>${L('Блок testnet','Testnet block')}</span><b><a href="https://testnet.cipherscan.app/block/${proof.height}" target="_blank" rel="noopener">${num(proof.height)}</a></b></div>
   <div class="pair"><span>${first===last?L('Герой, победа, зона','Hero, victory, zone'):L('Герой, победы, зона','Hero, victories, zone')}</span><b>${proof.hero} · ${first===last?first:first+'–'+last} · ${proof.zone}</b></div>
   <label class="hashField">${L('Хеш блока. Измени любую цифру и увидишь, что проверка не пройдёт','Block hash. Change any digit and the check fails')}<input id="hash" spellcheck="false" autocomplete="off" maxlength="64" value=""></label>
   <div id="verdict" aria-live="polite">${L('Запрашиваю блок…','Asking for the block…')}</div>`,true);
  const field=document.getElementById('hash');field.addEventListener('input',()=>verify(field.value.trim()));
  Veil.blockHash(proof.height).then(h=>{if(document.getElementById('hash')===field){field.value=h;verify(h)}},()=>{field.value=proof.hash;verify(proof.hash,true)})
 }
 async function verify(hash,own){
  const box=document.getElementById('verdict'),turn=++checking;if(!box)return;
  if(!/^[0-9a-f]{64}$/i.test(hash)){box.innerHTML=`<p class="bad">${L('В хеше 64 знака: цифры и буквы a–f','A hash has 64 characters: digits and a–f')}</p>`;return}
  const {proof,first,last,kept}=shown,odds=win=>Veil.perMillion(chances({...proof,win}));
  const rows=await Veil.checkChest(proof,first,last,odds,kept,hash);
  if(turn!==checking||!box.isConnected)return;
  const same=hash.toLowerCase()===proof.hash,wrong=rows.some(r=>r.state==='wrong'),gone=rows.filter(r=>r.state==='gone').length;
  const one=rows.length===1,drops=rows.filter(r=>r.state!=='empty');
  // The numbers of one victory are explained in full: the only one, or the first with an item.
  const r=drops[0]||rows[0],sum=odds(r.win).reduce((a,b)=>a+b,0);
  const result=x=>x.state==='empty'?L('пусто','empty'):x.state==='same'&&same?label(x.item):x.found?L(`${S.rarities[x.found[0]]} предмет`,`${I18n.t(S.rarities[x.found[0]])} item`):L('пусто','empty');
  const list=one?'':`<p>${L(`Побед в сундуке: ${num(rows.length)}. Пустых: ${num(rows.length-drops.length)}.`,`Victories in this chest: ${num(rows.length)}. Empty: ${num(rows.length-drops.length)}.`)}</p>`+drops.slice(0,12).map(x=>`<div class="pair"><span>${L(`Победа №${num(x.win)}`,`Victory ${num(x.win)}`)} · ${num(x.first)}</span><b>${result(x)}</b></div>`).join('')+(drops.length>12?`<p>${L(`И ещё предметов: ${num(drops.length-12)}`,`And ${num(drops.length-12)} more items`)}</p>`:'');
  const good=own?L('Расчёт сходится, но обозреватель не ответил: хеш взят у игры.','The calculation matches, but the explorer did not answer: this hash came from the game.'):L('Сходится. Эту добычу выбрал блок, а не сервер.','It matches. The block chose this loot, not the server.');
  const verdict=!same?['bad',L('Не сходится. Это не хеш обещанного блока, и числа получаются другие.','It does not match. This is not the hash of the promised block, and the numbers are different.')]:
   wrong?['bad',L('Не сходится. Блок не мог создать этот предмет.','It does not match. This block cannot have made this item.')]:
   gone?['gone',L(`Блок дал предметы, которых у тебя уже нет: ${num(gone)}. Так бывает после разбора или продажи. Если ты этого не делал, сервер их утаил.`,`The block gave ${gone===1?'an item':num(gone)+' items'} you no longer have. That is normal after you salvage or sell. If you did neither, the server withheld ${gone===1?'it':'them'}.`)]:['good',good];
  box.innerHTML=`${list}<div class="pair"><span>${one?L('Первое число','First number'):L(`Победа №${num(r.win)}: первое число`,`Victory ${num(r.win)}: first number`)}</span><b>${num(r.first)}</b></div>
   <div class="ruler"><i style="width:${sum/1e4}%"></i><u style="left:${r.first/1e4}%"></u></div>
   <p>${L(`Предмет есть, если число меньше ${num(sum)} из 1 000 000. Здесь: ${result(r)}.`,`There is an item if the number is below ${num(sum)} of 1,000,000. Here: ${result(r)}.`)}</p>
   <div class="pair"><span>${L('Второе число выбирает вещь','The second number picks the item')}</span><b>${num(r.second)}${r.state==='same'&&same?' · '+r.item.name:''}</b></div>
   <p class="${verdict[0]}">${verdict[1]}</p>`
 }
 globalThis.Chests={draw,dialog,item,claim}
})();
