const palette=['#c2cad7','#62e19a','#64adff','#bd8cff','#ff648c','#ffb32d','#49f3fc','#fff8cb'];
const slots={head:'Шлем',chest:'Кираса',shoulderL:'Левое плечо',shoulderR:'Правое плечо',belt:'Пояс',legs:'Поножи',knees:'Наколенники',bootL:'Левый сапог',bootR:'Правый сапог',weapon:'Оружие',offhand:'Вторая рука',enchant:'Чары',decor:'Подвеска',pet:'Питомец'};
const shapes={
 battle:'M3 3l5 1 12 12-4 4L4 8z M14 20l6-6M18 18l4 4M15 8l4-4 3-1-1 5-4 3M3 15l6 6M2 22l7-7',
 bag:'M4 10a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v10a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1zM9 4V2h6v2M8 21v-8h8v8M8 9h8M12 13v2',
 market:'M3 10V8l2-5h14l2 5v2q-3 4-6 0-3 4-6 0-3 4-6 0M5 12v9h14v-9M10 21v-6h4v6',
 cup:'M6 3h12v6a6 6 0 0 1-12 0zM6 5H2q0 7 5 7M18 5h4q0 7-5 7M12 15v4M7 21h10M10 19h4',
 group:'M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M12 7a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0M16 4q6 3 0 7m1 4q5 0 5 6',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 15v2',
 gem:'M2 9l5-6h10l5 6-10 12zM2 9h20M9 4L7 9l5 12 5-12-3-5',
 sound:'M3 9h4l5-5v16l-5-5H3zM16 8q4 4 0 8m3-11q7 7 0 14',
 mute:'M3 9h4l5-5v16l-5-5H3zM16 9l6 6m0-6l-6 6',
 down:'M6 9l6 6 6-6',next:'M9 5l7 7-7 7',close:'M5 5l14 14M19 5L5 19',
 settings:'M3 6h5m4 0h9M3 12h10m4 0h4M3 18h3m4 0h11M8 4v4h4V4zM13 10v4h4v-4zM6 16v4h4v-4z',
 log:'M5 3h15v18H5zM3 7h4M3 12h4M3 17h4M11 8h5M11 12h4',
 clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 6v6l4 2',
 pause:'M7 5h3v14H7zM14 5h3v14h-3z',play:'M6 3l14 9-14 9z',
 map:'M2 6l7-3 6 3 7-3v15l-7 3-6-3-7 3zM9 3v15M15 6v15',
 spark:'M10 3q0 9-8 10 8 1 8 9 1-8 8-9-7-1-8-10zM18 2v6m-3-3h6',
 expand:'M8 4H4v4M16 4h4v4M4 16v4h4m8 0h4v-4',
 coin:'M20 6q0 4-8 4T4 6q0-4 8-4t8 4zM4 6v11q8 7 16 0V6M4 12q8 6 16 0',
 power:'M14 2L4 14h7l-1 8 10-12h-7z',
 head:'M3 12a9 9 0 0 1 18 0v7l-6 2v-6l3-3h-5v5h-2v-5H6l3 3v6l-6-2z',
 chest:'M3 5l5-3q4 7 8 0l5 3-3 7v8l-6 2-6-2v-8zM6 10l6 2 6-2M12 12v6',
 belt:'M2 8h20v8H2zM9 7h6v10H9zM4 12h1m13 0h1',
 legs:'M6 3h12l2 18h-6l-2-10-2 10H4zM6 7h12',
 knees:'M6 5l6-3 6 3 2 10-8 7-8-7zM8 9l4-2 4 2-4 6z',
 boot:'M5 3h9v10l7 3v5H3v-5l2-4zM5 7h9M3 18h18',
 shoulder:'M2 17l2-9 6-4 9 2 3 8-7 5-6-4zM4 11l6-3 10 2M3 20l6-2 5 3',
 weapon:'M5 16L17 3l5-1-1 5L8 19M3 14l7 7M7 17l-5 5',
 shield:'M12 2l9 4-2 10-7 6-7-6L3 6zM12 6v11',
 decor:'M3 3l9 9 9-9M12 12l-4 4 4 6 4-6z',
 pet:'M8 14q4-6 8 0 6 8-4 6-10 2-4-6zM4 9a1 2 0 1 0 .01 0M9 4a1 2 0 1 0 .01 0M15 4a1 2 0 1 0 .01 0M20 9a1 2 0 1 0 .01 0',
 heart:'M12 21L3 12C-2 4 8 0 12 7c4-7 14-3 9 5z',
 skull:'M5 17q-3-2-3-6a10 9 0 1 1 20 0q0 4-3 6h-2v4H7v-4zM7 11h2v2H7zm8 0h2v2h-2z',
 radio:'M4 5q-6 7 0 14M8 8q-4 4 0 8M20 5q6 7 0 14M16 8q4 4 0 8M11 12a1 1 0 1 1 2 0 1 1 0 1 1-2 0',
 chart:'M4 20v-7h3v7zM11 20V4h3v16zM18 20V9h3v11z'
};
function I(k,n=19){
 k=({offhand:'shield',dagger:'weapon',enchant:'spark',hawk:'pet',hound:'pet'})[k]||k.replace(/[LR]$/,'');
 return '<svg aria-hidden="true" width="'+n+'" height="'+n+'" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" fill="'+(['pause','play'].includes(k)?'currentColor':'none')+'"><path d="'+shapes[k]+'"/></svg>'
}
// All wearable meshes share the base figure's 289 × 400 coordinate space.
// Order controls occlusion. Trim and gemstones follow the individual item's tier.
const layers={
 legs:'M104 177L172 176 192 188 205 196 234 231 216 230 183 247 170 268 153 250 150 226 130 267 111 254 86 242 65 248 81 215 93 199Z|M107 195L139 190 112 224 80 233M166 195L186 199 210 220 169 216 158 204M80 245L105 246 126 259 129 250 111 235 85 234M180 250L218 228 223 220 188 228Z',
 chest:'M120 66L143 81 158 80 161 72 190 80 194 112 181 125 174 163 181 177 146 185 106 177 111 152 91 130 101 90 90 80Z|M104 86L120 78 154 91 158 109 146 117 120 112 104 102M166 91L178 84 190 91 187 108 168 114 163 106M114 124L152 133 174 121 174 133 151 145 114 135M116 146L151 155 172 143 170 157 151 169 112 159Z',
 shoulderL:'M169 78L178 73 198 79 209 95 208 118 196 109 192 96Z|M184 80L196 83 204 99 196 94Z',
 shoulderR:'M55 109L60 84 81 69 108 68 125 81 109 95 98 117 76 115 58 126Z|M62 96L73 81 94 74 111 80 89 92 78 104 62 112ZM83 107L96 101 94 110Z',
 belt:'M103 168L142 176 177 169 185 187 146 199 100 188Z|M133 171H162V198H133ZM108 176L123 179V187L107 183ZM170 178L178 177V185L170 187Z',
 knees:'M68 243L91 237 111 247 104 268 81 286 59 273ZM193 242L219 231 239 248 246 269 223 283 203 269Z|M77 247L96 251 85 269 69 266ZM210 246L225 243 235 262 221 270Z',
 bootL:'M203 278L222 285 246 278 245 334 248 355 265 367 288 381 288 394 213 394 208 382 215 353 211 326 200 311Z|M207 288L224 298 239 289 235 322 227 341 218 312ZM217 361L242 354 251 365 223 379ZM215 383H284V390H215Z',
 bootR:'M36 292L61 270 82 285 72 317 38 359 34 374 44 391 41 399 1 399 1 387 11 367 25 335Z|M39 296L57 282 71 288 44 333 31 342ZM17 358L33 353 30 370 16 377ZM5 388L22 380 38 389 38 395H4Z',
 head:'M123 51L116 30 124 12 144 2 171 4 190 20 190 35 166 32 157 41 155 68 131 62 131 52Z|M122 26L151 18 169 19 185 28 168 28 152 34 130 33 133 47 146 43 149 59 137 52 128 51ZM135 12L148 7 171 10 151 12Z',
 decor:'M111 71L148 117 174 81 171 91 149 127 104 77Z|M149 111L162 126 150 142 136 126Z',
 weapon:'M32 170L29 140 72 26 85 10 89 40 49 145 40 173Z|M38 147L76 32 81 28 79 46 47 145ZM8 142L18 135 39 149 69 150 67 162 39 157 10 154Z',
 dagger:'M246 161L265 72 278 56 280 86 263 163Z|M257 147L274 77 270 106ZM234 141L253 146 282 149 281 159 257 154 236 154Z',
 enchant:'M7 195L2 165 14 177 16 147 25 164 33 139 38 172 54 155 52 177 66 171 57 201 45 220 15 218Z|M7 169L14 185 8 192 3 181ZM23 206L32 190 42 204 32 214ZM6 128L13 111 19 128 12 138ZM52 224L61 205 70 222 61 234Z'
}
const metals = document.createElementNS("http://www.w3.org/2000/svg","svg");
metals.style.cssText='position:absolute;width:0;height:0;pointer-events:none';
metals.innerHTML='<defs>'+palette.map((c,i)=>'<linearGradient id="tier'+i+'" x1="0%" y1="0%" x2="70%" y2="100%"><stop stop-color="#fff6cd"/><stop offset="28%" stop-color="'+c+'"/><stop offset="47%" stop-color="#fbfaff"/><stop offset="49%" stop-color="'+c+'"/><stop offset="80%" stop-color="'+c+'"/><stop offset="100%" stop-color="#253052"/></linearGradient>').join('')+'</defs>';
document.body.append(metals);
function figure(gear=[],portrait=false){
 const obj=Object.fromEntries(gear.map(it=>[it.kind,it]));
 const paths=Object.entries(layers).map(([k,ps])=>{
  const it=obj[k]; if(!it)return '';
  const c=palette[it.rarity],pieces=ps.split('|');
  return '<g class="'+(k==='enchant'?'aura':it.upgrade>0||it.rarity>=3?'shine':'')+'" style="color:'+c+'"><path d="'+pieces[0]+'" fill="'+(k==='enchant'?'#47c9ef88':'#27314d')+'"/><path d="'+pieces[1]+'" fill="url(#tier'+it.rarity+')" stroke-width="2"/><path d="'+pieces[1]+'" fill="none" stroke="#fff9c8" stroke-width="1.2"/></g>'
 }).join('');
 let pet=gear.find(x=>x.slot==='pet');
 return '<div class="figure"><img class="base" alt="" src="body.webp"><svg viewBox="0 0 289 400" stroke="#111426" stroke-width="4" stroke-linejoin="bevel">'+paths+'</svg>'+(obj.shield?'<img class="buckler" src="shield.webp" alt="">':'')+(pet&&!portrait?'<img class="companion '+pet.kind+'" src="'+pet.kind+'.webp" alt="">':'')+'</div>'
}
let audioCtx;
function soundOn(){
 if(!audioCtx)audioCtx=new AudioContext();
 audioCtx.resume()
}
function chime(freq,dur,delay,gain=.05,end=freq,type='sine'){
 if(!audioCtx||!sound||document.hidden)return;
 const o=audioCtx.createOscillator(),v=audioCtx.createGain(),t=audioCtx.currentTime+delay;
 o.type=type;o.frequency.setValueAtTime(freq,t);o.frequency.exponentialRampToValueAtTime(end,t+dur);
 v.gain.setValueAtTime(0,t);v.gain.linearRampToValueAtTime(gain,t+.01);
 v.gain.exponentialRampToValueAtTime(.0001,t+dur);o.connect(v);v.connect(audioCtx.destination);o.start(t);o.stop(t+dur+.03)
}
function strike(last){
 if(!last)return;
 const source=document.getElementById(last.actor),first=document.getElementById(last.targets[0]);
 if(!first||!source)return;
 const dx=(first.offsetLeft-source.offsetLeft)*.7;
 if(!reduced){
  source.animate([{transform:'translateX(0)'},{transform:'translateX('+(-dx*.06)+'px)',offset:.14},{transform:'translateX('+dx+'px)',offset:.36},{transform:'translateX('+dx*.94+'px)',offset:.45},{transform:'translateX(0)'}],{duration:640,easing:'ease-in-out'});
  chime(540,.17,.035,.024,135,'triangle')
 }
 for(const h of last.hits){
  const target=document.getElementById(h.target); if(!target)continue;
  const fx=document.createElement('div');fx.className='fx';fx.innerHTML='<strong>'+(h.damage?'−'+h.damage:'Блок')+'</strong>';
  if(!reduced){
   for(let i=0;i<10;i++){
    const bit=document.createElement('i');fx.append(bit);
    const a=i*Math.PI/5;
    bit.animate([{opacity:0},{opacity:1,offset:.1},{opacity:0,transform:'translate('+Math.cos(a)*66+'px,'+(Math.sin(a)*62+10)+'px) rotate(130deg)'}],{duration:490,delay:210});
   }
   target.animate([{filter:'brightness(2.8)',translate:'0'},{filter:'brightness(1.2)',translate:(dx>0?12:-12)+'px'},{filter:'none',translate:'0'}],{duration:320,delay:209})
  }
  target.append(fx);setTimeout(()=>fx.remove(),1750)
 }
 chime(170,.22,.2,.11,40,'triangle');chime(875,.09,.2,.024,80,'square');
 if(last.kind==='win')[392,494,587,784].forEach((f,i)=>chime(f,.52,.36+i*.105,.035))
}
