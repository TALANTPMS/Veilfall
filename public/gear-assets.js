// Eight atlases in server rarity order. Cells share ITEM_ATLAS_ORDER.
const gearAtlases = [
 'items-common-atlas.png',
 'items-uncommon-atlas.webp',
 'items-rare-atlas.webp',
 'items-epic-atlas.webp',
 'items-mythic-atlas.webp',
 'items-legendary-atlas.webp',
 'items-ultra-atlas.webp',
 'items-unreal-atlas.webp',
];

// Wearable sheets are fitted to the 289×400 facing-right base, not scaled UI tiles.
// Left and right are the hero's, so his left hand is the nearer one.
const wearIds=['common','uncommon','rare','epic','mythic','legendary','ultra','unreal'];
const standardWear = 'weapon shield dagger head shoulderL shoulderR chest belt legs knees bootL bootR enchant decor hawk hound';
const wearableOrder = {
 common: 'head chest shoulderL shoulderR belt legsL legsR knees bootL bootR weapon shield dagger enchant decor cuff',
 uncommon: standardWear,
 rare: standardWear,
 epic: 'weapon shield dagger head shoulderR shoulderL chest belt legsR legsL kneesR kneesL bootR bootL enchant decor',
 mythic: 'weapon shield dagger head shoulderL shoulderR chest belt legsL legsR kneesL kneesR bootL bootR decor enchant',
 legendary: standardWear,
 ultra: standardWear,
 unreal: standardWear,
};
// In these two sheets the pauldrons are drawn in screen order, opposite their slot IDs.
const shoulderCells={shoulderL:'shoulderR',shoulderR:'shoulderL'};
const shoulderFit={shoulderL:[169,69,48,54],shoulderR:[55,68,71,60]};
// Common greave atlas cells follow screen order. The fitted layers follow the hero's sides.
const commonLegCells={legsL:'legsR',legsR:'legsL'};
const commonBodyFit={chest:[78,69,113,108],legsL:[144,178,83,70],legsR:[69,178,81,73]};
// The base sprite supplies the trousers and near arm. Keep the metal thigh plates
// and cut the cuirass behind the near arm instead of painting fabric/armholes over it.
const commonMasks={
 chest:['evenodd,','M0 0H512V512H0Z M128 0H166L164 13 159 24 160 27 163 34 163 43 157 54 151 62 145 68 137 71 128 76Z'],
 legsR:['','M133 192L142 167 155 160 215 152 219 156 205 199 200 210 177 217 146 233 132 227 128 215Z'],
 legsL:['','M318 148L326 150 350 160 363 166 373 183 384 218 374 229 358 218 335 206 330 190Z'],
};
const gearFit={
 head:[108,-7,96,78], chest:[88,73,110,108], shoulderL:[169,70,47,45], shoulderR:[55,67,71,58],
 belt:[99,169,89,29], legs:[66,177,166,80], legsL:[150,179,80,79], legsR:[65,178,88,77],
 kneesL:[196,234,48,51], kneesR:[59,237,48,48], bootL:[200,276,89,122], bootR:[0,274,84,126],
 weapon:[243,41,111,159], dagger:[21,126,59,82], shield:[-25,137,113,103],
 enchant:[233,151,22,29], decor:[107,57,75,65],
};
function fittedGearMarkup(kind, rarity){
 const order=wearableOrder[wearIds[rarity]]?.split(' ');
 if(!order)return '';
 const image='items-'+wearIds[rarity]+'-wear.webp';
 const fit=(part, cellPart=part, half=0)=>{
  const refitShoulder=rarity<=1&&Object.hasOwn(shoulderCells,part);
  const commonFit=rarity===0&&Object.hasOwn(commonBodyFit,part);
  const atlasCell=refitShoulder?shoulderCells[part]:commonFit&&Object.hasOwn(commonLegCells,part)?commonLegCells[part]:cellPart;
  const i=order.indexOf(atlasCell);
  const rect=refitShoulder?shoulderFit[part]:commonFit?commonBodyFit[part]:part==='weapon'&&rarity===3?[224,43,58,156]:gearFit[part];
  if(i<0||!rect)return '';
  const [x,y,width,height]=rect;
  const cell=128,sx=i%4*cell+(half===2?64:0),sy=Math.floor(i/4)*cell;
  const aperture=rarity===0&&Object.hasOwn(commonMasks,part)?commonMasks[part]:null;
  const mask=aperture?';clip-path:path('+aperture[0]+'&quot;'+aperture[1]+'&quot;)':'';
  const svg='<svg x="'+x+'" y="'+y+'" width="'+width+'" height="'+height+'" viewBox="'+sx+' '+sy+' '+(half?64:128)+' 128" preserveAspectRatio="none" overflow="hidden"><image href="'+image+'" width="512" height="512" style="image-rendering:pixelated'+mask+'"/></svg>';
  if(part==='bootR')return '<g transform="translate(' +(2*x+width)+' 0) scale(-1 1)">'+svg+'</g>';
  if(part==='dagger')return '<g transform="rotate(180 '+(x+width/2)+' '+(y+height/2)+')">'+svg+'</g>';
  return svg;
 };
 if(kind==='legs')return fit('legs')||fit('legsL')+fit('legsR');
 if(kind==='knees')return fit('kneesL')+fit('kneesR')||fit('kneesR','knees',1)+fit('kneesL','knees',2);
 return fit(kind);
}
