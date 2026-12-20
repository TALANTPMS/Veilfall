// The same loot calculation as veil.py, for anyone who wants to check a chest.
// It uses the block hash and the published odds, and nothing from the game server.
(()=>{
 const LIMIT=4294000000,EXPLORER='https://api.testnet.cipherscan.app/api/block/';
 const bytes=hex=>{
  if(!/^[0-9a-f]{64}$/i.test(hex))throw Error('A block hash has 64 hexadecimal characters');
  return Uint8Array.from(hex.match(/../g),x=>parseInt(x,16))
 };
 async function rolls(block,hero,win,zone){
  const key=await crypto.subtle.importKey('raw',bytes(block),{name:'HMAC',hash:'SHA-256'},false,['sign']),out=[];
  for(let part=0;out.length<2;part++){
   const text=new TextEncoder().encode(`veilfall/chest/v1|${hero}|${win}|${zone}|${part}`);
   const view=new DataView(await crypto.subtle.sign('HMAC',key,text));
   for(let i=0;i<32;i+=4){const word=view.getUint32(i);if(word<LIMIT&&out.length<2)out.push(word%1000000)}
  }
  return out
 }
 function loot(weights,zone,first,second){
  for(let rarity=0;rarity<weights.length;rarity++){
   if(first<weights[rarity]){
    if(zone>=3&&second>=995000)return [rarity,second<997500?14:15];
    return [rarity,Math.floor(second*14/(zone>=3?995000:1000000))]
   }
   first-=weights[rarity]
  }
  return null
 }
 // The hash comes from a public explorer, never from the game server.
 async function blockHash(height){
  const reply=await fetch(EXPLORER+Number(height),{cache:'no-store'});
  if(!reply.ok)throw Error('The explorer does not have this block yet');
  const block=await reply.json();
  if(Number(block.height)!==Number(height))throw Error('Unexpected block');
  return block.hash.toLowerCase()
 }
 // Odds arrive as percent, as the game shows them. The calculation uses parts per million.
 const perMillion=chances=>chances.map(n=>Math.round(n*10000));
 // proof is items[].proof. item is {rarity, variant}. hash can be given to try a changed one.
 async function check(proof,weights,item,hash){
  const block=hash||await blockHash(proof.height),[first,second]=await rolls(block,proof.hero,proof.win,proof.zone);
  const found=loot(weights,proof.zone,first,second);
  return {block,first,second,found,ok:!!found&&found[0]===item.rarity&&found[1]===item.variant}
 }
 // One chest can hold several victories, and an item may be sold or salvaged since. So every
 // victory is recalculated and compared with what is left of it. kept maps a victory to its item.
 // same: the block made this item. gone: the block made an item that is not here any more.
 // empty: nothing dropped. wrong: there is an item that this block could not have made.
 async function checkChest(proof,first,last,weightsFor,kept,hash){
  const rows=[];
  for(let win=first;win<=last;win++){
   const item=kept.get(win),r=await check({...proof,win},weightsFor(win),item||{},hash);
   rows.push({win,item,...r,state:item?(r.ok?'same':'wrong'):r.found?'gone':'empty'})
  }
  return rows
 }
 const Veil={rolls,loot,blockHash,perMillion,check,checkChest};
 if(typeof module==='object'&&module.exports)module.exports=Veil;else globalThis.Veil=Veil
})();
