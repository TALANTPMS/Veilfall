// The chest panel: which testnet block will decide the loot, and a check that needs no trust in us.
(()=>{
 const en=()=>document.documentElement.lang==='en',L=(ru,e)=>en()?e:ru,num=n=>Number(n).toLocaleString(en()?'en':'ru');
 const memory='veilfall.promises',find=id=>S.chests.find(c=>c.id===id);
 let fresh=0,shown=null,broken=null,before=new Set();
 const art=open=>`<svg class="chestArt ${open?'open':''}" viewBox="0 0 64 56" aria-hidden="true">
  <path class="lid" d="M8 24V16q0-8 8-8h32q8 0 8 8v8z"/><path class="body" d="M6 25h52v23q0 3-3 3H9q-3 0-3-3z"/><path class="iron" d="M14 8h5v43h-5zM45 8h5v43h-5z"/><path class="glow" d="M10 24h44l-7-17H17z"/><rect class="lock" x="27" y="20" width="10" height="13" rx="2"/></svg>`;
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
  const ids=new Set(opened.map(c=>c.id)),newly=opened.some(c=>!before.has(c.id))&&before.size;before=ids;
  if(newly){fresh=Date.now();if(sound)chime(520,.25,0,.05,880)}
  const left=next?Math.max(0,next.height+S.chain.depth-tip):0;
  const cubes=next&&S.chain.online?Array.from({length:6},(_,i)=>next.height+S.chain.depth-5+i).map(h=>`<i class="${h<=tip?'mined':''} ${h===next.height?'key':''}" title="${num(h)}"><b>${h===next.height?art(false):''}</b><small>${String(h).slice(-3)}</small></i>`).join(''):'';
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
   <div class="chestNow">${art(false)}<div><b>${title}</b><span>${hint}${sealed.length>1?L(` В ожидании: ${sealed.length}.`,` Waiting: ${sealed.length}.`):''}</span></div></div>
   ${cubes?`<div class="chainLine">${cubes}</div>`:''}
   <div class="chestLast ${Date.now()-fresh<2600?'flash':''}">${last?`${art(true)}<div><b>${L('Сундук открыт','Chest opened')}${reward?' · '+reward:''}</b><span>${reward?L('Предмет уже в инвентаре.','The item is already in your inventory.'):last.items.length?L('Предмета больше нет в инвентаре.','The item is no longer in your inventory.'):L('В этом сундуке новых предметов нет.','No new items in this chest.')}</span>${recent?`<span class="previousLoot"><br>${L('Предыдущая добыча:','Previous loot:')} ${namedLoot([recent])} · ${btn('tab:bag',L('Инвентарь','Inventory'),'link')}</span>`:''}</div>${btn('chest:'+last.id,L('Как проверить?','Verify result'),'link')}`:`<span>${L('Результат появится здесь после открытия.','The result will appear here when the chest opens.')}</span>`}</div>
   ${S.season?`<p class="season">${L('Сезон Build Weekend: ускоренный прогресс','Build Weekend season: faster progress')}</p>`:''}
   ${broken?`<p class="chainOff" role="alert">${L(`Сервер обещал сундуку блок ${num(broken.was)}, а назвал ${num(broken.now)}. Не доверяй этой добыче.`,`The server promised block ${num(broken.was)} and now names ${num(broken.now)}. Do not trust this loot.`)}</p>`:''}`)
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
