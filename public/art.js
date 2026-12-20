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

/* Fitted Common set: flat color steps and selective edge highlights stay
 * readable on a 100px battle sprite. All coordinates are in body.webp space. */
const commonMetal={
 ink:'#131b2b', deep:'#1f3351', indigo:'#304c70', blue:'#5179a3', ice:'#8eb9db', gleam:'#d3ebf5',
 leather:'#33232a', darkLeather:'#211a25', hide:'#583a30', edge:'#a0714d',
 bronze:'#916040', brass:'#d5a363', lightBrass:'#f6d695', amber:'#db8a2c', amberLit:'#ffca61',
 rune:'#5aa69d', runeLight:'#a2dac0', woodDark:'#4b3028', wood:'#755239', woodMid:'#946a43', woodLight:'#bb8b56', silver:'#aabdc9', silverLight:'#e4eff0',
};
function commonGear(kind){
 const c=commonMetal;
 const fill=(d,k)=>'<path d="'+d+'" fill="'+c[k]+'" stroke="none"/>';
 const edge=(d,k='ink',w=2)=>'<path d="'+d+'" fill="none" stroke="'+c[k]+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="bevel"/>';
 const shape=(d,k,w=3)=>'<path d="'+d+'" fill="'+c[k]+'" stroke="'+c.ink+'" stroke-width="'+w+'"/>';
 const r=(x,y,sz=2.6)=>'<circle cx="'+x+'" cy="'+y+'" r="'+sz+'" fill="'+c.bronze+'" stroke="'+c.ink+'" stroke-width="1"/><circle cx="'+(x-.4)+'" cy="'+(y-.7)+'" r="'+sz*.52+'" fill="'+c.lightBrass+'" stroke="none"/>';
 const f=(points,sz)=>points.map(([x,y])=>r(x,y,sz)).join('');
 switch(kind){
 case 'head':return shape('M120 49L118 33 121 22 132 15 151 10 171 12 185 22 190 32 187 38 168 36 155 43 150 51 148 62 135 62 125 55Z','deep')
  +fill('M121 34L125 23 139 17 151 14 167 16 181 25 165 24 148 30 136 37 128 43Z','blue')
  +fill('M126 24L141 16 153 15 165 17 149 20 139 25 133 31 125 34Z','ice')
  +fill('M134 44L149 34 165 28 183 28 189 33 183 38 166 35 151 41 141 49 149 52 147 58 137 58Z','indigo')
  +edge('M128 39L145 28 164 22 176 25','gleam',2)+edge('M151 40L166 34 183 35','brass',2)+f([[135,47],[143,40]],2.2);
 case 'chest':return shape('M91 83L112 73 126 81 149 87 166 77 180 77 193 91 197 110 184 124 177 148 176 167 164 175 141 180 108 172 108 154 103 136 91 126 88 105Z','deep')
  +fill('M93 86L111 77 132 88 146 94 145 119 136 126 111 121 96 114 91 103Z','blue')
  +fill('M96 88L111 79 134 90 140 100 126 102 108 97Z','ice')
  +fill('M150 94L167 82 181 81 191 92 193 104 180 117 154 123 151 118Z','blue')
  +fill('M153 96L170 85 180 85 188 94 181 98 160 104Z','ice')
  +fill('M105 122L138 131 149 125 176 120 174 135 148 144 106 135ZM110 139L148 148 173 140 170 154 147 163 110 154ZM112 158L147 167 170 160 165 170 142 176 113 167Z','indigo')
  +fill('M109 125L137 133 144 129 155 129 171 124 169 129 147 139 111 132ZM114 142L147 151 169 144 168 149 146 157 114 149ZM116 161L145 169 165 164 146 174 117 166Z','blue')
  +edge('M98 89L111 81 126 88M157 95L172 86 180 87M113 128L137 135M116 145L136 152','gleam',1.6)
  +edge('M92 111L106 120M190 109L177 121','brass',2.2)+f([[102,116],[112,121],[158,122],[181,115],[116,162],[162,161]],2.3);
 case 'shoulderL':return shape('M169 81L175 72 187 71 200 76 210 88 213 105 207 113 201 108 194 110 187 102 182 98 173 94Z','deep')
  +fill('M174 81L181 74 192 75 204 84 209 95 203 94 193 88 182 87Z','blue')
  +fill('M177 81L184 76 192 77 200 82 193 82 185 83Z','ice')
  +fill('M185 89L195 90 206 98 208 105 201 103 194 106 187 98Z','indigo')
  +edge('M179 80L188 77 197 80','gleam',1.8)+edge('M191 93L203 99','blue',1.8)+f([[177,90],[204,105]],2.3);
 case 'shoulderR':return shape('M58 104L60 92 66 82 81 72 100 69 116 75 124 84 118 95 108 99 100 115 89 121 79 116 67 126 57 124Z','deep')
  +fill('M61 105L66 92 79 81 98 74 112 77 119 84 111 90 96 89 79 98 67 110Z','blue')
  +fill('M69 92L84 81 99 76 108 79 94 84 82 92 70 101Z','ice')
  +fill('M65 115L79 105 100 95 111 96 103 104 96 112 85 113 77 119 62 121Z','indigo')
  +edge('M74 89L87 81 100 77M69 104L79 97 95 90','gleam',1.8)+edge('M63 120L79 112 90 110','blue',2)+f([[66,116],[98,106],[114,86]],2.2);
 case 'belt':return shape('M104 171L126 176 146 176 171 172 184 175 187 187 177 194 148 199 116 194 101 187Z','leather')
  +fill('M104 176L124 181 146 182 168 177 184 177 182 184 167 188 145 190 122 188 105 184Z','hide')
  +edge('M107 178L126 183M169 181L181 179','edge',1.8)+edge('M109 186L127 191M165 190L181 185','edge',1.1)
  +shape('M135 175L153 175 161 179 161 190 153 195 137 194 131 188 132 180Z','brass',2)
  +shape('M138 180L152 180 155 183 155 188 151 190 139 189 136 186Z','hide',1.5)
  +edge('M136 186L148 185','lightBrass',2)+f([[118,185],[124,186],[171,184],[177,183]],1.7);
 case 'legs':return shape('M103 177L121 180 147 183 172 178 185 182 207 197 229 229 217 237 191 247 174 255 159 245 151 222 137 224 121 246 107 252 94 246 74 242 65 245 76 216 89 193Z','indigo')
  +fill('M101 187L123 187 140 193 132 201 121 229 108 243 91 240 75 238 85 215Z','deep')
  +fill('M101 192L119 191 127 198 117 224 104 238 86 234 91 219Z','blue')
  +fill('M155 194L173 185 188 190 202 201 216 224 202 233 180 244 165 239 157 224Z','deep')
  +fill('M161 197L178 190 192 197 207 217 200 227 179 235 168 231 162 218Z','blue')
  +fill('M99 198L118 196 114 203 91 224 92 215ZM170 198L178 195 190 201 200 215 187 211Z','ice')
  +edge('M133 194L132 210 120 232M152 191L152 217 160 238M87 230L104 234M178 232L200 222','deep',2)
  +edge('M102 197L112 195M171 198L178 196M177 229L190 222','gleam',1.4)+f([[91,227],[104,233],[176,229],[195,222]],2.1);
 case 'knees':return shape('M66 244L79 238 91 239 103 247 103 260 96 273 82 282 69 277 61 268 60 257ZM196 246L210 238 223 238 235 245 243 257 241 272 229 283 213 283 204 275 196 263Z','deep')
  +fill('M64 254L72 246 82 243 92 246 98 253 93 266 82 275 72 269 66 264ZM201 253L213 245 226 245 236 254 236 267 226 275 215 274 206 267Z','blue')
  +fill('M69 251L81 245 91 248 82 251 72 261ZM207 251L217 247 226 247 232 254 222 251 214 255Z','ice')
  +edge('M64 266L76 271 84 278M205 268L214 272 224 276','indigo',3)
  +edge('M72 251L81 247M211 251L220 248','gleam',1.8)+f([[71,265],[92,255],[211,266],[232,258]],2.2);
 case 'bootL':return shape('M207 282L222 285 240 282 245 287 244 313 242 334 244 356 253 368 270 373 285 382 288 390 283 395 215 396 208 391 209 377 215 354 213 333 208 312 203 298Z','darkLeather')
  +fill('M209 290L225 295 239 290 238 306 233 322 231 342 234 360 225 373 216 376 219 353 218 334 212 312Z','hide')
  +fill('M214 315L226 320 238 313 236 324 228 332 217 329ZM215 347L227 350 239 345 241 355 232 360 218 359Z','leather')
  +fill('M232 382L245 374 257 371 272 376 285 384 284 389 265 391 242 391 226 389Z','blue')
  +fill('M238 384L250 376 257 374 269 378 280 384 268 388 246 388Z','ice')
  +edge('M209 291L224 296 239 290M215 315L225 319 237 315M216 348L226 352 237 349','edge',2)
  +edge('M214 390L234 394 282 391M242 384L254 377 268 380','gleam',1.5)
  +f([[215,292],[233,293],[225,321],[225,352],[244,387]],2);
 case 'bootR':return shape('M40 293L52 279 66 275 80 282 81 291 73 313 61 328 48 344 37 363 34 374 42 386 41 395 36 399 3 399 1 391 6 378 15 363 24 339 31 314Z','darkLeather')
  +fill('M44 296L53 283 65 280 76 286 72 301 64 313 49 331 39 352 30 367 17 373 27 346 34 321Z','hide')
  +fill('M36 310L49 317 64 314 60 323 48 329 31 321ZM23 346L35 347 46 341 41 353 33 358 19 354Z','leather')
  +fill('M6 384L16 374 26 373 36 379 41 388 36 394 5 395 4 390Z','blue')
  +fill('M8 386L17 378 26 377 35 383 37 388 29 391 9 392Z','ice')
  +edge('M42 293L53 284 66 282 73 287M35 314L48 322 61 318M23 349L34 352 42 348','edge',2)
  +edge('M8 390L18 380 25 379 33 384M5 396L34 396','gleam',1.5)+f([[52,287],[68,287],[49,322],[33,351],[15,388]],2);
 case 'decor':return edge('M119 57L119 70 130 83 143 99 151 95 160 80 166 67','ink',3.2)
  +edge('M119 57L120 69 131 82 143 96 151 93 160 79 166 67','bronze',1.7)
  +edge('M121 70L134 86M153 90L161 77','brass',1.15)
  +shape('M142 96L146 93 150 96 150 100 156 106 153 113 146 117 139 112 136 106 141 101Z','brass',2)
  +fill('M145 101L151 105 151 110 146 113 142 109 142 105Z','amber')
  +fill('M144 104L147 103 149 106 146 109 143 108Z','amberLit');
 case 'weapon':return shape('M25 188L36 151 54 100 71 50 87 28 88 53 74 93 58 133 47 163 37 194Z','deep')
  +fill('M37 151L57 101 74 52 85 34 84 53 68 94 55 131 43 156Z','blue')
  +fill('M41 148L61 95 77 50 85 34 79 55 65 98 48 143Z','ice')
  +edge('M43 148L64 92 81 45','gleam',2.4)
  +shape('M23 151L31 149 45 159 61 157 66 161 64 168 47 167 38 164 25 160 19 157Z','brass',2.4)
  +shape('M34 164L45 167 39 184 32 183 31 179Z','hide',1.8)
  +edge('M34 169L43 172M33 174L41 177','edge',1.3)
  +shape('M29 182L39 184 39 189 35 193 27 190 26 186Z','bronze',2)
  +r(43,163,2.9);
 case 'dagger':return shape('M240 167L249 153 254 127 267 99 281 81 283 98 275 125 261 154 256 171Z','deep')
  +fill('M251 155L260 126 272 100 281 86 277 106 263 137 256 156Z','ice')
  +fill('M260 132L272 103 279 91 274 110 262 135Z','gleam')
  +shape('M237 152L245 152 254 157 267 155 273 160 269 164 255 164 244 160 236 160Z','brass',2.2)
  +shape('M247 163L256 165 252 175 249 178 241 175 243 170Z','leather',1.8)
  +edge('M244 169L251 172','edge',1.5)+r(253,160,2.7);
 case 'shield':return shape('M206 142L218 130 233 124 250 121 268 126 282 137 289 153 288 174 280 190 266 202 247 209 228 206 213 195 204 180 201 161Z','deep',4)
  +shape('M209 146L221 134 235 128 250 125 266 130 279 141 285 154 284 172 276 188 263 199 247 205 230 202 216 192 208 179 205 161Z','brass',2)
  +shape('M214 147L224 137 236 132 250 130 264 134 275 143 280 155 279 170 271 186 259 194 246 200 231 197 220 188 212 176 210 160Z','wood',2.5)
  +fill('M214 149L226 138 233 135 234 193 224 187 215 175 213 161ZM239 133L249 131 250 197 245 199 237 195ZM257 132L264 135 269 139 268 187 258 194Z','woodMid')
  +edge('M235 135L236 195M252 132L253 196M269 140L269 186','woodDark',1.4)
  +edge('M218 153L218 169M224 145L225 181M241 140L242 157M258 177L258 190','woodLight',1.1)
  +shape('M242 133L251 131 253 139 252 150 254 157 263 160 274 156 279 158 279 165 273 170 262 167 254 170 251 181 253 191 248 199 241 199 239 191 243 181 243 171 232 168 218 173 213 170 212 164 219 160 232 163 242 160 245 151 244 141Z','brass',1.8)
  +edge('M248 135L247 151M220 165L232 165M262 164L274 160M246 181L244 194','lightBrass',1.35)
  +shape('M234 158L243 151 254 152 262 158 265 167 261 176 252 181 241 180 234 174 231 166Z','indigo',2.4)
  +fill('M236 159L243 154 253 155 259 160 261 166 257 174 250 178 242 177 237 173 235 166Z','silver')
  +fill('M237 163L242 158 248 157 253 158 248 162 242 169 237 168Z','silverLight')
  +fill('M251 164L258 163 260 168 255 174 248 177 244 175Z','blue')
  +edge('M212 148L221 138 232 132M253 126L264 130 275 140','lightBrass',1.55)
  +f([[218,140],[236,130],[263,133],[279,149],[281,171],[268,191],[247,201],[224,194],[209,176],[207,155]],2.2);
 case 'enchant':return shape('M25 177L36 175 50 181 49 187 43 189 31 186 23 185Z','darkLeather',2.5)
  +fill('M25 178L36 177 47 182 45 184 36 181 26 182Z','rune')
  +shape('M35 174L42 172 48 176 45 182 39 184 34 179Z','indigo',1.8)
  +edge('M39 175L43 177 40 180 38 179','runeLight',1.5)+r(30,182,1.5)+r(44,184,1.5);
 default:return '';
 }
}
const metals = document.createElementNS("http://www.w3.org/2000/svg","svg");
metals.style.cssText='position:absolute;width:0;height:0;pointer-events:none';
metals.innerHTML='<defs>'+palette.map((c,i)=>'<linearGradient id="tier'+i+'" x1="0%" y1="0%" x2="70%" y2="100%"><stop stop-color="#fff6cd"/><stop offset="28%" stop-color="'+c+'"/><stop offset="47%" stop-color="#fbfaff"/><stop offset="49%" stop-color="'+c+'"/><stop offset="80%" stop-color="'+c+'"/><stop offset="100%" stop-color="#253052"/></linearGradient>').join('')+'</defs>';
document.body.append(metals);
// Final artwork uses the canonical facing-right body, x/y 289x400.
// "Left" is the hero's anatomical left: the viewer-right hand in this pose.
const helmetSkin='0,58 111,58 132,51 145,38 158,31 183,31 196,48 197,59 289,59 289,400 0,400';
const helmetCss=helmetSkin.split(' ').map(pt=>pt.split(',').map((v,i)=>(100*Number(v)/(i?400:289)).toFixed(2)+'%').join(' ')).join(',');
const handKind={weapon:'left',dagger:'right',shield:'right',enchant:'left'};
function fallbackHand(kind,markup,common){
 // Adjust the legacy art only. Exported fitted sprites already use these hand anchors.
 const offsets={weapon:common?'218 -9':'218 26',dagger:common?'-212 14':'-212 30',shield:common?'-207 18':'0 0',enchant:common?'215 -8':'215 -12'};
 return offsets[kind]?'<g transform="translate('+offsets[kind]+')">'+markup+'</g>':markup;
}
const commonKitKinds='head chest shoulderL shoulderR belt legs knees bootL bootR weapon'.split(' ');
let commonAttackImage;
function isCommonKit(gear){
 return gear.length===commonKitKinds.length&&commonKitKinds.every(kind=>gear.some(it=>it.rarity===0&&it.kind===kind));
}
function swordHero(actor){
 return actor?.classList.contains('human')&&!!actor.querySelector('.commonKit,[data-gear="weapon"]');
}
function commonKitPose(container,base){
 if(!commonAttackImage?.complete||!commonAttackImage.naturalWidth||!base.complete)return null;
 const root=poseSvg('svg',{viewBox:'0 0 289 400','aria-hidden':'true'});
 root.classList.add('poseSprite','commonKitPose');
 const strips=poseSvg('svg',{x:-90,width:512,height:400,overflow:'hidden'},root);
 const art=poseSvg('image',{href:commonAttackImage.src,width:1536,height:400},strips);
 // Hilt and tip checkpoints in the same coordinates as the authored animation.
 const blade=[[[246,109],[185,17]],[[272,188],[392,216]],[[220,219],[318,277]]];
 let shot=0;
 return {root,container,original:[base],frame(i){
  shot=i<2?0:i<4?1:2;
  art.setAttribute('x',-512*shot);
 },blade(){return blade[shot]}};
}
function paintBladeSweep(root,from,to){
 if(!from||!to)return;
 const [h0,t0]=from,[h1,t1]=to;
 const mx=(t0[0]+t1[0])/2+54,my=(t0[1]+t1[1])/2-62;
 const ix=(h0[0]+h1[0])/2+15,iy=(h0[1]+h1[1])/2-28;
 const inner=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];
 const a=inner(h0,t0,.69),b=inner(h1,t1,.65);
 const sweep=poseSvg('g',{'class':'bladeSweep','aria-hidden':'true'});
 const outline='M'+t0.join(' ')+' Q'+mx+' '+my+' '+t1.join(' ');
 poseSvg('path',{d:outline+' L'+b.join(' ')+' Q'+(ix+58)+' '+(iy-16)+' '+a.join(' ')+' Z',fill:'#79cfff','fill-opacity':'.57'},sweep);
 poseSvg('path',{d:outline,fill:'none',stroke:'#eafaff','stroke-width':5,'stroke-linecap':'round'},sweep);
 root.append(sweep);setTimeout(()=>sweep.remove(),240);
}
function bladeSparks(target,dir,impact,blocked,contactY){
 const stars=document.createElement('div');
 stars.className='bladeSparks'+(blocked?' guarded':'');
 stars.setAttribute('aria-hidden','true');
 stars.style.cssText='left:'+ (dir>0?'24%':'76%')+';--impact-delay:'+impact+'ms';
 if(Number.isFinite(contactY)){
  const bounds=target.getBoundingClientRect();
  stars.style.top=Math.max(20,Math.min(77,100*(contactY-bounds.top)/bounds.height))+'%';
 }
 for(const [rot,x,y] of [[-75,2,-13],[-36,11,-8],[9,13,1],[41,7,9],[93,-2,12]]){
  const spark=document.createElement('i');
  spark.style.cssText='--rot:'+rot+'deg;--spark-x:'+(dir*x)+'px;--spark-y:'+y+'px';
  stars.append(spark);
 }
 target.append(stars);setTimeout(()=>stars.remove(),impact+260);
}

function figure(gear=[],portrait=false){
 if(isCommonKit(gear)){
  if(!portrait&&!commonAttackImage){
   commonAttackImage=new Image();
   commonAttackImage.src='common-kit-attack.webp';
  }
  return '<div class="figure commonKit" data-facing="right"><img class="base" src="common-kit-idle.webp" alt=""></div>';
 }
 const obj=Object.fromEntries(gear.map(it=>[it.kind,it]));
 const paths=Object.entries({...layers,shield:''}).map(([k,ps])=>{
  const it=obj[k]; if(!it)return '';
  const fitted=typeof fittedGearMarkup==='function'?fittedGearMarkup(k,it.rarity):'';
  const hand=handKind[k]?' data-hand="'+handKind[k]+'"':'';
  const tag='<g data-gear="'+k+'"'+hand;
  if(fitted)return tag+' data-fitted="sprite">'+fitted+'</g>';
  if(it.rarity===0)return tag+' data-fitted="common">'+fallbackHand(k,commonGear(k),true)+'</g>';
  if(k==='shield')return tag+'><image href="shield.webp" x="-4" y="131" width="93" height="122"/></g>';
  if(!ps)return '';
  const c=palette[it.rarity],pieces=ps.split('|');
  const markup='<path d="'+pieces[0]+'" fill="'+(k==='enchant'?'#47c9ef88':'#27314d')+'"/><path d="'+pieces[1]+'" fill="url(#tier'+it.rarity+')" stroke-width="2"/><path d="'+pieces[1]+'" fill="none" stroke="#fff9c8" stroke-width="1.2"/>';
  return tag+' class="'+(k==='enchant'?'aura':it.upgrade>0||it.rarity>=3?'shine':'')+'" style="color:'+c+'">'+fallbackHand(k,markup,false)+'</g>';
 }).join('');
 const pet=gear.find(x=>x.slot==='pet');
 const hair=obj.head?' style="clip-path:polygon('+helmetCss+')"':'';
 return '<div class="figure" data-facing="right"><img class="base" alt="" src="body.webp"'+hair+'><svg viewBox="0 0 289 400" stroke="#111426" stroke-width="4" stroke-linejoin="bevel">'+paths+'</svg>'+(pet&&!portrait?'<img class="companion '+pet.kind+'" src="'+pet.kind+'.webp" alt="">':'')+'</div>';
}

// Integer transforms for hand-authored sprite cels. The original lit pixels
// and every fitted gear layer are reused; the neutral sprite is never edited.
// Values describe stance, torso, back upper arm/forearm, front upper arm/forearm.
const heroCels={
 fist:[
  [-8,8,-7,10,-12,19,30], [-6,5,-5,7,-6,3,13],
  [13,-7,13,-15,12,-48,-17], [18,-9,17,-22,8,-59,2],
  [12,-4,9,-12,5,-38,-12], [3,5,-3,5,-6,8,22], [0,0,0,0,0,0,0]
 ],
 weapon:[
  [-7,6,-9,2,-7,26,31], [-7,2,-10,8,-4,34,33],
  [10,-7,13,-14,4,-46,-9], [17,-8,17,-19,4,-61,3],
  [11,-3,9,-6,4,-37,-4], [2,4,-4,4,-5,7,17], [0,0,0,0,0,0,0]
 ],
 dagger:[
  [-7,8,-8,19,-10,12,18], [-5,3,-8,26,8,1,25],
  [12,-7,15,-37,-35,-16,2], [15,-9,19,-47,-38,-22,9],
  [9,-4,12,-25,-29,-11,15], [2,5,-4,9,-4,11,14], [0,0,0,0,0,0,0]
 ]
};
const heroSlices={
 hips:'103,167 182,166 201,189 220,224 206,240 179,247 155,244 129,246 104,244 73,235 91,204',
 rearThigh:'101,175 148,182 159,221 124,244 111,261 86,290 53,277 49,261 60,248 73,224 91,199',
 rearShin:'62,250 94,264 82,288 68,306 55,328 41,356 37,371 49,400 0,400 0,367 16,340 23,317 42,286',
 frontThigh:'151,177 185,168 212,203 230,224 248,254 242,281 212,293 193,274 190,258 171,248 153,230',
 frontShin:'199,252 240,251 247,276 247,313 255,357 281,368 289,381 289,400 193,400 203,385 205,359 199,331 193,306',
 core:'97,79 104,62 109,55 123,49 110,0 201,0 197,51 175,67 190,78 196,104 183,127 181,163 188,186 96,185 106,146 91,117 96,103 77,95',
 rear:'56,77 80,69 105,67 112,88 103,108 91,125 73,139 52,156 39,142 45,122 49,101',
 rearFore:'48,119 77,130 70,150 63,158 58,166 62,193 47,219 8,222 8,177 30,147',
 front:'172,73 198,67 213,83 218,110 219,124 230,150 210,164 188,146 187,129 175,112',
 frontFore:'192,126 223,128 233,140 242,151 254,157 289,151 289,201 240,201 212,185 196,166',
};
const celTiming=[0,85,174,240,332,445,535];
let poseSerial=0;
function poseSvg(tag,attrs={},parent){
 const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
 for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);
 if(parent)parent.append(node);
 return node;
}
function poseBoard(src,width,height,skin){
 const root=poseSvg('svg',{viewBox:`0 0 ${width} ${height}`,'aria-hidden':'true',preserveAspectRatio:'none'});
 root.classList.add('poseSprite');
 root.style.cssText='position:absolute;inset:0;width:100%;height:100%;overflow:visible;pointer-events:none;image-rendering:pixelated';
 const defs=poseSvg('defs',{},root),id='attack-cel-'+(++poseSerial);
 if(skin){
  const clip=poseSvg('clipPath',{id:id+'-skin'},defs);
  poseSvg('polygon',{points:skin},clip);
 }
 poseSvg('image',{id,href:src,width,height,preserveAspectRatio:'none',...(skin?{'clip-path':'url(#'+id+'-skin)'}:{})},defs);
 function part(name,polygon,parent=root){
  const clip=poseSvg('clipPath',{id:id+'-'+name},defs);
  poseSvg('polygon',{points:polygon},clip);
  const group=poseSvg('g',{},parent);
  poseSvg('use',{href:'#'+id,'clip-path':`url(#${id}-${name})`},group);
  return group;
 }
 return {root,part};
}
function heroPose(source){
 const figure=source.querySelector('.figure'),base=figure?.querySelector('.base'),gear=figure?.querySelector(':scope > svg');
 if(!base?.complete||!base.naturalWidth)return null;
 if(figure.classList.contains('commonKit'))return commonKitPose(figure,base);
 if(!gear)return null;
 const board=poseBoard(base.getAttribute('src'),289,400,gear.querySelector('[data-gear=head]')?helmetSkin:null);
 const rearThigh=board.part('rear-thigh',heroSlices.rearThigh);
 const rearShin=board.part('rear-shin',heroSlices.rearShin,rearThigh);
 const frontThigh=board.part('front-thigh',heroSlices.frontThigh);
 const frontShin=board.part('front-shin',heroSlices.frontShin,frontThigh);
 const hips=board.part('hips',heroSlices.hips);
 const waistGear=poseSvg('g',{},board.root),rearGreave=poseSvg('g',{},board.root),frontGreave=poseSvg('g',{},board.root);
 const rear=board.part('rear',heroSlices.rear),rearFore=board.part('rearFore',heroSlices.rearFore,rear);
 const core=board.part('core',heroSlices.core);
 const front=board.part('front',heroSlices.front),frontFore=board.part('frontFore',heroSlices.frontFore,front);
 const sword=poseSvg('g',{'data-mount':'left-hand'},frontFore);
 const dagger=poseSvg('g',{'data-mount':'right-hand'},rearFore);
 const attach={bootL:frontShin,bootR:rearShin,shoulderL:front,shoulderR:rear,weapon:sword,dagger,shield:rearFore,enchant:frontFore};
 // Full-canvas fitted raster pieces and existing combined SVG armour use the
 // same clipping contract. Head/chest/belt stay on torso, never the sword.
 const defs=board.root.querySelector('defs'),rigId=defs.querySelector('image').id;
 const meshClip={rear:'0,193 150,193 150,400 0,400',front:'150,193 289,193 289,400 150,400',waist:'0,0 289,0 289,198 0,198'};
 for(const [side,points] of Object.entries(meshClip)){
  const clip=poseSvg('clipPath',{id:rigId+'-gear-'+side},defs);
  poseSvg('polygon',{points},clip);
 }
 function fittedCopy(layer,container,partition){
  const copy=layer.cloneNode(true);
  copy.setAttribute('stroke','#111426');copy.setAttribute('stroke-width','4');copy.setAttribute('stroke-linejoin','bevel');
  if(partition)copy.setAttribute('clip-path','url(#'+rigId+'-gear-'+partition+')');
  container.append(copy);
 }
 for(const layer of gear.children){
  const kind=layer.dataset.gear;
  if(kind==='legs'){
   fittedCopy(layer,waistGear,'waist');
   fittedCopy(layer,rearGreave,'rear');
   fittedCopy(layer,frontGreave,'front');
  }else if(kind==='knees'){
   fittedCopy(layer,rearShin,'rear');
   fittedCopy(layer,frontShin,'front');
  }else fittedCopy(layer,attach[kind]||core);
 }
 const equipped=sword.childElementCount?'weapon':dagger.childElementCount?'dagger':'fist';
 function pose([x,y,torso,back,backElbow,arm,elbow],legs=[0,0,0,0],facing){
  const stance=`translate(${x} ${y}) rotate(${torso} 144 177)`;
  const pelvis=`translate(${Math.round(x*.6)} ${y})`;
  core.setAttribute('transform',stance);
  hips.setAttribute('transform',pelvis);
  waistGear.setAttribute('transform',pelvis);
  const rearMove=pelvis+` rotate(${legs[0]} 121 187)`;
  rearThigh.setAttribute('transform',rearMove);rearGreave.setAttribute('transform',rearMove);
  rearShin.setAttribute('transform',`rotate(${legs[1]} 76 268)`);
  const frontMove=pelvis+` rotate(${legs[2]} 169 188)`;
  frontThigh.setAttribute('transform',frontMove);frontGreave.setAttribute('transform',frontMove);
  frontShin.setAttribute('transform',`rotate(${legs[3]} 224 271)`);
  rear.setAttribute('transform',stance+` rotate(${back} 87 91)`);
  rearFore.setAttribute('transform',`rotate(${backElbow} 53 136)`);
  front.setAttribute('transform',stance+` rotate(${arm} 195 96)`);
  frontFore.setAttribute('transform',`rotate(${elbow} 209 139)`);
  // Nested under the left forearm: pivot in the left fist on every cel.
  const wrist=(facing??(torso+arm+elbow))-(torso+arm+elbow);
  sword.setAttribute('transform',`rotate(${wrist} 253 177)`);
  const daggerWrist=facing==null?0:-Math.round((torso+back+backElbow)*.46);
  dagger.setAttribute('transform',`rotate(${daggerWrist} 36 190)`);
 }
 function frame(i){
  const heldBlade=equipped==='weapon'?[-26,-50,32,84,107,23,0][i]:undefined;
  const bend=[3,2,-1,-5,-3,2,0][i];
  pose(heroCels[equipped][i],[bend,0,-bend,0],heldBlade);
 }
 function blade(){
  const ctm=sword.getCTM(),viewport=board.root.getCTM();
  if(!ctm||!viewport)return null;
  const matrix=viewport.inverse().multiply(ctm);
  const bounds=sword.querySelector('svg');
  const tx=bounds?bounds.x.baseVal.value+bounds.width.baseVal.value*.94:304;
  const ty=bounds?bounds.y.baseVal.value+3:36;
  return [[253,177],[tx,ty]].map(([x,y])=>{const pt=new DOMPoint(x,y).matrixTransform(matrix);return [Math.round(pt.x),Math.round(pt.y)]});
 }
 return {root:board.root,container:figure,original:[base,gear],frame,blade};
}
function monsterPose(source){
 const base=source.querySelector(':scope > img');
 if(!base?.complete||!base.naturalWidth)return null;
 const board=poseBoard(base.getAttribute('src'),100,100);
 const blob=source.classList.contains('slug')||source.classList.contains('bogbeast');
 if(blob){
  const body=board.part('body','0,0 100,0 100,100 0,100');
  const cels=[[1.15,.74,5],[1.19,.7,5],[.78,1.27,-7],[1.07,1.13,-9],[1.17,.89,-4],[1.04,.96,0],[1,1,0]];
  return {root:board.root,container:source,original:[base],frame(i){
   const [x,y,shift]=cels[i];
   body.setAttribute('transform',`translate(${50+shift} 100) scale(${x} ${y}) translate(-50 -100)`);
  }};
 }
 const dragon=source.classList.contains('dragon')||source.classList.contains('veilwyrm');
 const body=board.part('body',dragon?'36,0 100,0 100,100 0,100 0,76 17,60 24,36':'29,0 100,0 100,100 0,100 0,74 18,57');
 const head=board.part('head',dragon?'0,0 49,0 33,29 31,53 24,74 0,80':'0,0 45,0 48,34 37,61 18,78 0,79');
 const cels=dragon?
  [[3,4,12,-5],[2,5,16,-7],[-7,-3,-21,7],[-12,5,-35,8],[-8,7,-20,4],[-3,2,-7,2],[0,0,0,0]]:
  [[5,5,12,-7],[3,6,16,-9],[-7,-8,-12,13],[-13,-4,-20,13],[-7,4,-10,5],[-3,5,4,1],[0,0,0,0]];
 return {root:board.root,container:source,original:[base],frame(i){
  const [x,y,angle,bodyAngle]=cels[i];
  body.setAttribute('transform',`translate(${Math.round(x/3)} ${Math.round(y/2)}) rotate(${bodyAngle} 57 78)`);
  const bodyTransform=body.getAttribute('transform');
  head.setAttribute('transform',bodyTransform+` translate(${Math.round(x/4)} ${Math.round(y/3)}) rotate(${Math.round(angle*.65)} 34 59)`);
 }};
}
function runAttackCels(source,aimed,target){
 const fighter=source.classList.contains('human'),sword=swordHero(source);
 const pose=fighter?heroPose(source):monsterPose(source);
 if(!pose)return 0;
 const {root,container,original,frame,blade}=pose;
 const oldVisibility=original.map(el=>el.style.visibility);
 const oldDepth=source.style.zIndex,oldFacing=container.dataset.facing;
 const forward=aimed<0?'left':'right';
 original.forEach(el=>el.style.visibility='hidden');
 source.style.zIndex='6';
 container.append(root);
 function face(direction){container.dataset.facing=direction;container.style.transform=direction==='left'?'scaleX(-1)':''}
 function schedule(at,action){setTimeout(()=>{if(root.isConnected)action()},at)}
 if(fighter){
  face(forward);
  root.dataset.motion=sword?'sword-dash':'melee-dash';
  const direction=aimed<0?-1:1;
  frame(3);
  const [tipX,tipY]=(sword&&blade?.()?.[1])||[258,177];
  const enemy=target?.getBoundingClientRect();
  // Measure against the painted SVG, including the actor's centering and facing.
  const point=new DOMPoint(tipX,tipY).matrixTransform(root.getScreenCTM());
  const contact=enemy?enemy.left+enemy.width*(direction>0?.24:.76):point.x+aimed*.65;
  // The arena anchor is the actor's center; the moving sheet starts half a box behind it.
  const centering=source.offsetWidth/2;
  const advance=direction*Math.max(0,(contact-point.x)*direction+centering);
  root.dataset.contactY=point.y;
  frame(1);
  schedule(155,()=>{
   const windup=sword?blade?.():null;
   frame(3);
   if(sword)paintBladeSweep(root,windup,blade?.());
  });
  schedule(232,()=>frame(4));
  const move=x=>'calc(-50% + '+x+'px) 0px';
  source.animate([
   {translate:move(0),offset:0},
   {translate:move(-direction*Math.min(6,Math.abs(aimed)*.06)),offset:.12,easing:'cubic-bezier(.28,.16,.25,1)'},
   {translate:move(advance),offset:.30},
   {translate:move(advance),offset:.51,easing:'cubic-bezier(.4,0,.16,1)'},
   {translate:move(0),offset:1}
  ],{duration:515,easing:'linear'});
 }else{
  frame(0);
  celTiming.slice(1).forEach((at,i)=>schedule(at,()=>frame(i+1)));
  source.animate([{transform:'translateX(0)'},{transform:`translateX(${-aimed*.035}px)`,offset:.18},{transform:`translateX(${aimed*.19}px)`,offset:.47},{transform:'translateX(0)'}],{duration:550,easing:'ease-out'});
 }
 setTimeout(()=>{
  root.remove();
  original.forEach((el,i)=>el.style.visibility=oldVisibility[i]);
  source.style.zIndex=oldDepth;
  if(fighter)face(oldFacing||'right');
 },fighter?532:570);
 return fighter?155:209;
}

let audioCtx,sfxEpoch=0;
const sfxVolumes={swing:.31,impact:.23,chest:.20,loot:.25,hit:.14,menu:.14,confirm:.19,defeat:.11};
const sfxFile=name=>name==='hit'?'chest':name;
const sfxBuffers=new Map(),sfxLoads=new Set(),voiceNodes=new Set(),sfxTimes=new Map();
const sfxEnabled=()=>!!audioCtx&&sound&&!document.hidden;
function trackSound(source,volume){
 voiceNodes.add(source);
 source.onended=()=>{voiceNodes.delete(source);source.disconnect();volume.disconnect()};
}
function stopSounds(){
 sfxEpoch++;
 sfxTimes.clear();
 for(const source of voiceNodes){try{source.stop()}catch{}}
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopSounds()});
function soundOn(){
 const Audio=globalThis.AudioContext||globalThis.webkitAudioContext;
 if(!Audio)return;
 try{
  if(!audioCtx)audioCtx=new Audio();
  audioCtx.resume().catch(()=>{});
  const loading=[];
  for(const name of new Set(Object.keys(sfxVolumes).map(sfxFile))){
   if(sfxLoads.has(name))continue;
   sfxLoads.add(name);
   loading.push(fetch('sfx/'+name+'.mp3').then(r=>{if(!r.ok)throw Error('Sound unavailable');return r.arrayBuffer()})
    .then(bytes=>audioCtx.decodeAudioData(bytes))
    .then(buffer=>sfxBuffers.set(name,buffer)).catch(()=>{}));
  }
  return Promise.all(loading)
 }catch{}
}
function playSfx(name,delay=0){
 if(!sfxEnabled()||!Object.hasOwn(sfxVolumes,name))return;
 const epoch=sfxEpoch;
 function play(){
  if(epoch!==sfxEpoch||!sfxEnabled())return;
  const t=audioCtx.currentTime,previous=sfxTimes.get(name);
  if(previous!==undefined&&t-previous<.12)return;
  sfxTimes.set(name,t);
  const buffer=sfxBuffers.get(sfxFile(name));
  if(!buffer)return;
  const source=audioCtx.createBufferSource(),volume=audioCtx.createGain();
  source.buffer=buffer;volume.gain.value=sfxVolumes[name];
  source.connect(volume);volume.connect(audioCtx.destination);trackSound(source,volume);source.start()
 }
 if(delay>0)setTimeout(play,delay);else play()
}
function strike(last){
 if(!last)return;
 const source=document.getElementById(last.actor),first=document.getElementById(last.targets[0]);
 if(!first||!source)return;
 const aimed=first.offsetLeft-source.offsetLeft;
 const sword=swordHero(source);
 const impact=reduced?0:runAttackCels(source,aimed,first)||209;
 if(sword)playSfx('swing',Math.max(0,impact-125));
 for(const h of last.hits){
  const target=document.getElementById(h.target); if(!target)continue;
  const fx=document.createElement('div');fx.className='fx';if(impact)fx.style.setProperty('--impact-delay',impact+'ms');fx.innerHTML='<strong>'+(h.damage?'−'+h.damage:'Блок')+'</strong>';
  if(!reduced){
   if(sword)bladeSparks(target,aimed>0?1:-1,impact,!h.damage,target===first?Number(source.querySelector('[data-contact-y]')?.dataset.contactY):NaN);
   for(let i=0;!sword&&i<10;i++){
    const bit=document.createElement('i');fx.append(bit);
    const a=i*Math.PI/5;
    bit.animate([{opacity:0},{opacity:1,offset:.1},{opacity:0,transform:'translate('+Math.cos(a)*66+'px,'+(Math.sin(a)*62+10)+'px) rotate(130deg)'}],{duration:490,delay:impact});
   }
   target.animate([{filter:sword?'brightness(1.46)':'brightness(2.8)',translate:'0'},{filter:'brightness(1.2)',translate:(aimed>0?1:-1)*(sword?5:12)+'px'},{filter:'none',translate:'0'}],{duration:sword?160:320,delay:impact})
  }
  target.append(fx);setTimeout(()=>fx.remove(),1750+impact)
 }
 if(sword||last.hits.some(h=>!h.damage))playSfx('impact',impact);
 else playSfx('hit',impact);
 if(last.kind==='loss')playSfx('defeat',impact+230);
 return impact;
}
