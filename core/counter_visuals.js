/* Exact official counter vector art from the user's counters-temp.svg.
   Pure presentation: rules, AI and damage decisions remain with the engine.
   Import script: scripts/import-official-counters.py */
(function(root,factory){const t=(typeof module==='object'&&module.exports)?require('./official_counter_templates'):root.WargameOfficialCounters;const api=factory(t);if(typeof module==='object'&&module.exports)module.exports=api;root.WargameCounterVisuals=api;})(typeof globalThis!=='undefined'?globalThis:this,function(T){
'use strict';
const NATO=Object.freeze(['infantry','armor','mechanized','shock','artillery','cavalry','support','depot']);
const KINDS=Object.freeze(['army-2','army-3','stuka','air','fleet']);
// The template geometry comes from counters-temp.svg. These *optional* game
// palettes are sampled from its embedded Battle for Moscow counter-sheet.
// Never infer a counter face from a generic faction CSS color.
const PALETTES=Object.freeze({battleForMoscow:Object.freeze({
 german:Object.freeze({primary:'#d0dbd4',secondary:'#d3ddd7'}),
 soviet:Object.freeze({primary:'#d0a67e',secondary:'#eb6f77'})
})});
const safe=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=n=>Number(n).toFixed(3);
// Reuse the actual authored black face border in its original SVG group.
// The shadow rectangle is intentionally excluded (stroke-width 5, opacity .5).
// Cloning beside the original preserves every ancestor transform verbatim.
function withInteractionBorder(body,selected){
 const borders=[...body.matchAll(/<rect\b[^>]*\/>/g)].filter(m=>
  /stroke:#000000;stroke-width:1;/.test(m[0])&&/width="50"/.test(m[0])&&/height="50"/.test(m[0])&&/rx="/.test(m[0])&&/ry="/.test(m[0]));
 if(borders.length!==1)throw Error('Expected exactly one authored counter face border');
 const original=borders[0][0];
 const geometry=original.replace(/\sstyle="[^"]*"/,'').replace(/\/>$/,'');
 const frame=geometry+' class="counter-selection-frame" data-interaction-border="true" fill="none" stroke="'+(selected?'#f1b932':'transparent')+'" stroke-width="2.6" pointer-events="none"/>';
 return body.replace(original,original+frame);
}
// One counter-to-hex geometry standard across every historical map.
// Baseline is the approved B4M shared browser: 46 units against a 101.9-unit
// high flat-topped hex (ry=58.83199243042287, vertical extent sqrt(3)*ry).
// This is a dimensionless ratio, not a fixed 46-pixel rule for every map.
const COUNTER_TO_HEX_HEIGHT=46/101.9;
function sizeForHexHeight(hexHeight){
 if(typeof hexHeight!=='number'||!Number.isFinite(hexHeight)||hexHeight<=0)throw Error('Invalid authoritative hex height');
 return Number((hexHeight*COUNTER_TO_HEX_HEIGHT).toFixed(3));
}
function sizeForMap(map){
 const height=map?.geometry?.calibration?.pitchY;
 if(typeof height==='number')return sizeForHexHeight(height);
 // The older B4M board predates the calibrated geometry metadata. Recover
 // the same vertical pitch from consecutive rows in a single hex column.
 const byColumn=new Map();
 for(const c of map?.cells||[]){
  const center=c.pixelCenter, id=String(c.id||'');
  if(!Array.isArray(center)||!Number.isFinite(center[1])||!/^[0-9]{4}$/.test(id))continue;
  const col=id.slice(0,2),row=Number(id.slice(2));
  if(!byColumn.has(col))byColumn.set(col,[]);
  byColumn.get(col).push([row,center[1]]);
 }
 const pitches=[];
 for(const cells of byColumn.values()){
  cells.sort((a,b)=>a[0]-b[0]);
  for(let i=1;i<cells.length;i++){
   const dr=cells[i][0]-cells[i-1][0];
   if(dr>0){const pitch=Math.abs(cells[i][1]-cells[i-1][1])/dr;if(pitch>0)pitches.push(pitch)}
  }
 }
 if(!pitches.length)throw Error('No authoritative map hex height');
 pitches.sort((a,b)=>a-b);
 return sizeForHexHeight(pitches[Math.floor(pitches.length/2)]);
}
function color(s,defaultColor){return typeof s==='string'&&/^(?:#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})|black|white|transparent)$/.test(s)?s:defaultColor;}
function val(x,fallback=''){return x===null||x===undefined?fallback:x;}
// Choose damage-strip contrast from the visible counter face, not its faction.
// Historical Soviet faces include scarlet fronts and pale salmon reverses;
// ochre, brown, green, blue and neutral fields retain the authored red strip.
function redCounterField(field){
 const hex=String(field||'').replace(/^#/,'');
 const digits=/^[0-9a-f]{3,4}$/i.test(hex)?hex.slice(0,3).split('').map(v=>parseInt(v+v,16)):
  /^[0-9a-f]{6}(?:[0-9a-f]{2})?$/i.test(hex)?[0,2,4].map(i=>parseInt(hex.slice(i,i+2),16)):null;
 if(!digits)return false;
 const [r,g,b]=digits.map(x=>x/255),hi=Math.max(r,g,b),lo=Math.min(r,g,b),delta=hi-lo;
 if(delta===0 || delta/hi<0.22)return false;
 let hue=hi===r?60*(((g-b)/delta+6)%6):hi===g?60*((b-r)/delta+2):60*((r-g)/delta+4);
 return hue<=18||hue>=342;
}
// For faction colors darker than the source grey, use black/white contrast.
function contrast(hex){const h=(hex||'').replace(/^#/,'');if(!/^[0-9a-f]{6}$/i.test(h))return '#000000';const rgb=[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);const lum=rgb[0]*.2126+rgb[1]*.7152+rgb[2]*.0722;return lum<.179?'#ffffff':'#000000';}
function model(u,base){
 const meta=u.counter||{};
 const template=meta.template||u.counterTemplate||u.counterKind||'army-2';
 const kind=KINDS.includes(template)?template:'army-2';
 const damaged=u.strength==='reduced'||u.damaged===true||u.counterStatus==='damaged';
 const face=(meta.faces||{})[damaged?'damaged':'full']||{};
 const colors=meta.colors||u.counterColors||{};
 const primary=color(face.color||colors.primary||base,'#909f97');
 const secondary=color(colors.secondary,'#d3ddd7');
 const digits=face.digits||(!damaged?meta.digits:meta.damagedDigits)||null;
 const combat=damaged?val(u.combatReduced,val(u.reduced,u.combatFull)):val(u.combatFull,val(u.full,u.combat));
 const atk=damaged?val(u.reducedAttack,combat):val(u.attack,val(u.offense,combat));
 const def=damaged?val(u.reducedDefense,combat):val(u.defense,combat);
 const mov=damaged?val(u.reducedMovement,u.movement):u.movement;
 const offense=val(face.offense,val(digits?.[0],atk));
 const defense=val(face.defense,val(digits?.[1],kind==='army-3'?def:mov));
 const movement=val(face.movement,val(digits?.[2],mov));
 const power=val(face.value,val(digits?.[0],damaged?val(u.airReducedShift,val(u.airShift,combat)):val(u.airShift,combat)));
 const rawNato=meta.nato||u.nato||u.type;
 const nato=({tank:'armor',panzer:'armor',motorized:'mechanized',mechanised:'mechanized',rifle:'infantry'})[rawNato]||rawNato;
 const palette=colors.digits||{};
 const fc=(name,index,fallback)=>color(face.digitColors?.[name]||palette[name]||(Array.isArray(palette)?palette[index]:undefined),fallback);
 const vars={
  primary,secondary,unit_id:safe(val(face.name,val(meta.name,val(u.label,u.id)))),size:safe(val(meta.size,val(u.size,'XXX'))),
  offense:safe(offense),defense:safe(kind==='army-2'?defense:kind==='army-3'?defense:power),movement:safe(movement),
  damage_text:safe(val(face.damageText,val(meta.damageText,'DAMAGED'))),
  dash:'-',dash_left:'-',dash_right:'-',
  color_reduced_bar:color(colors.reducedBar,redCounterField(primary)?'#ffffff':'#ff0000'),
  color_offense:fc('offense',0,contrast(primary)),color_defense:fc('defense',1,kind==='army-2'?'#ffffff':contrast(primary)),
  color_movement:fc('movement',2,contrast(primary)),color_damage_text:color(colors.damageText,contrast(primary)),color_unit_id:color(colors.nameText,contrast(primary)),color_size:color(colors.sizeText,contrast(primary)),
  status_reduced:damaged?'inline':'none',status_damaged:damaged?'inline':'none',status_undamaged:damaged?'none':'inline'
 };
 for(const entry of NATO)vars['nato_'+entry]=nato===entry?'inline':'none';
 return {kind,vars,damaged,nato:NATO.includes(nato)?nato:null};
}
function piece(u,x=0,y=0,factionColor='#909f97',{width=46,height=46,selected=false,activated=false}={}){
 const m=model(u,factionColor);const source=T?.[m.kind];
 if(!source)throw Error('Missing official counter template '+m.kind);
 // This is a locally extracted, unmodified geometry template; only named
 // fields, visibility and unit-specific colors receive substitutions.
 const body=source.replace(/@@([a-z0-9_]+)@@/g,(all,key)=>{if(!(key in m.vars))throw Error('Missing counter field '+key);return String(m.vars[key]);});
 const id=safe(u.id),side=safe(u.army||u.faction||u.side||'');
 // Phase activation is a pointer-inert overlay, never source counter art.
 const badge=activated?'<g class="counter-activation-badge" data-phase-activated="true" pointer-events="none" aria-hidden="true"><circle cx="47" cy="4.5" r="6.5" fill="#ffffff" stroke="#235a46" stroke-width="1.7"/><path d="M43.9 4.5 L46.2 6.8 L50.2 2.2" fill="none" stroke="#235a46" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>':'';
 return `<g class="counter-vector official-counter" style="user-select:none;-webkit-user-select:none;outline:none!important;-webkit-tap-highlight-color:transparent" data-unit-id="${id}" data-counter-template="${m.kind}" data-damaged="${m.damaged?'true':'false'}" data-nato-active="${m.nato||''}" data-side="${side}" data-layer-order="15" transform="translate(${fmt(x)},${fmt(y)}) scale(${fmt(width/50)},${fmt(height/50)})">`+
 withInteractionBorder(body,selected)+`<rect class="counter-hit-area" data-interaction="counter-body" x="0" y="0" width="50" height="50" fill="transparent" stroke="none" pointer-events="all"/>`+
 `<title>${id} — ${m.kind}${m.damaged?' (damaged)':''}</title>${badge}</g>`;
}
function layer(units,centerFor,factionColor,{width=44,height=44,selectedIds=[],activatedIds=[],stackOffsetX=7,stackOffsetY=6}={}){
 let out='<g class="universal-counter-layer" data-layer="unit-counters" data-layer-order="15">';
 const groups=new Map(),select=new Set(selectedIds),activated=new Set(activatedIds);
 for(const u of units){if(!u.position||u.strength==='dead')continue;const key=u.position.x+','+u.position.y;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(u);}
 for(const group of groups.values()){
  const {x,y}=centerFor(group[0].position),n=group.length,dx=stackOffsetX,dy=stackOffsetY;
  group.forEach((u,i)=>{
   const xx=x-width/2+(i-(n-1)/2)*dx,yy=y-height/2+(i-(n-1)/2)*dy;
   const raw=typeof factionColor==='function'?factionColor(u.army||u.faction||u.side):'#909f97';
   const svg=piece(u,xx,yy,raw,{width,height,selected:select.has(u.id),activated:activated.has(u.id)});
   out+=svg.replace('data-layer-order="15"',`data-stack-key="${safe(group[0].position.x+','+group[0].position.y)}" data-stack-index="${i}" data-stack-size="${n}" data-stack-top="${i===n-1?'true':'false'}" data-layer-order="15"`);
  });
 }
 return out+'</g>';
}
// Presentation-only movement intent. Callers supply authoritative legality;
// this does not calculate moves, mutate unit state or dispatch an order.
// Clicking a visible counter selects it; clicking the exposed legal hex
// commits. A repeated click on the selected counter may expose the one below.
function movementClick({selectedId=null,origin=null,hex=null,clickedId=null,legal=false}={}){
 if(clickedId!=null){
  if(selectedId===clickedId&&origin===hex)return 'same-origin';
  return 'select';
 }
 if(selectedId!=null&&legal&&hex!==origin)return 'commit';
 return selectedId!=null?'cancel':'none';
}
function orderedStack(units,known=[]){
 const byId=new Map(units.map(u=>[u.id,u]));
 const result=[];
 for(const id of known){if(byId.has(id)){result.push(byId.get(id));byId.delete(id);}}
 result.push(...byId.values());
 return result;
}
function swapBelow(units,id){
 const index=units.findIndex(u=>u.id===id);
 if(index<1)return null;
 const result=[...units];
 [result[index-1],result[index]]=[result[index],result[index-1]];
 return result;
}
// Shared pointer gesture controller. Stable host survives counter redraws.
// Adapters supply selection, current-state identity and authoritative commit.
function mountMovementDrag({host,identify,select,valid,destination,drop,cancel=()=>{}}){
 let pending=null,suppressed=null,preview=null;
 const contacts=new Set();
 function removePreview(){preview?.remove();preview=null;}
 function finish(p,abort){
  pending=null;removePreview();
  if(p.dragging){suppressed={x:p.lastX,y:p.lastY,until:Date.now()+500};
   if(abort)cancel(p.info);}
  if(host.hasPointerCapture?.(p.pointerId))host.releasePointerCapture(p.pointerId);
 }
 function abort(){if(pending)finish(pending,true);}
 function down(e){
  suppressed=null;
  if(e.pointerType==='touch'){contacts.add(e.pointerId);if(contacts.size>1){abort();return;}}
  if(pending||e.button!==0||e.shiftKey||e.ctrlKey||e.altKey||e.metaKey)return;
  const info=identify(e.target);if(!info)return;
  pending={info,pointerId:e.pointerId,x:e.clientX,y:e.clientY,lastX:e.clientX,lastY:e.clientY,dragging:false};
 }
 function move(e){
  const p=pending;if(!p||p.pointerId!==e.pointerId)return;
  p.lastX=e.clientX;p.lastY=e.clientY;
  if(!valid(p.info)){abort();return;}
  if(!p.dragging){
   if(Math.hypot(e.clientX-p.x,e.clientY-p.y)<9)return;
   // Capture the original art before selection rebuilds the SVG.
   const art=p.info.element.querySelector('.official-counter')||p.info.element;
   const b=art.getBoundingClientRect(),clone=art.cloneNode(true);
   clone.removeAttribute('transform');
   // Explicit hit areas in the cloned artwork must not intercept elementFromPoint.
   for(const n of [clone,...clone.querySelectorAll('*')]){
    n.setAttribute('pointer-events','none');n.style.setProperty('pointer-events','none','important');
   }
   clone.removeAttribute('data-unit-id');
   preview=document.createElementNS('http://www.w3.org/2000/svg','svg');
   preview.setAttribute('viewBox','-2 -2 54 54');preview.setAttribute('aria-hidden','true');
   preview.dataset.counterDragPreview='true';
   Object.assign(preview.style,{position:'fixed',pointerEvents:'none',zIndex:'2000',opacity:'.72',width:b.width+'px',height:b.height+'px',transform:'translate(-50%,-50%)'});
   preview.append(clone);document.body.append(preview);
   p.dragging=true;
   try{host.setPointerCapture?.(e.pointerId);}catch(_){/* document listeners still own release */}
   select(p.info);
   if(pending!==p||!preview)return;
  }
  preview.style.left=e.clientX+'px';preview.style.top=e.clientY+'px';
  if(e.cancelable)e.preventDefault();
 }
 function up(e){
  contacts.delete(e.pointerId);
  const p=pending;if(!p||p.pointerId!==e.pointerId)return;
  p.lastX=e.clientX;p.lastY=e.clientY;
  if(!p.dragging){pending=null;return;}
  const target=valid(p.info)?destination(document.elementFromPoint(e.clientX,e.clientY)):null;
  finish(p,false);
  if(target!=null&&valid(p.info))drop(p.info,target);else cancel(p.info);
  if(e.cancelable)e.preventDefault();
 }
 function pointerCancel(e){contacts.delete(e.pointerId);if(pending?.pointerId===e.pointerId)abort();}
 function lost(e){if(pending?.pointerId===e.pointerId)abort();}
 function click(e){
  if(suppressed&&Date.now()<suppressed.until&&e.detail!==0&&Math.hypot(e.clientX-suppressed.x,e.clientY-suppressed.y)<20){
   suppressed=null;e.preventDefault();e.stopImmediatePropagation();
  }
 }
 function key(e){if(e.key==='Escape'&&pending){abort();e.preventDefault();e.stopPropagation();}}
 // Listen on document for second contacts and releases outside the board.
 host.addEventListener('pointerdown',down);
 document.addEventListener('pointerdown',e=>{if(!host.contains(e.target)&&e.pointerType==='touch'&&pending){contacts.add(e.pointerId);abort();}});
 document.addEventListener('pointermove',move,{passive:false});
 document.addEventListener('pointerup',up);document.addEventListener('pointercancel',pointerCancel);
 host.addEventListener('lostpointercapture',lost);
 host.addEventListener('click',click,true);
 document.addEventListener('keydown',key,true);window.addEventListener('blur',abort);
 return Object.freeze({owns:()=>!!pending,abort});
}
// Movement-envelope presentation only. Adjacency is supplied by the board's
// canonical topology, never inferred by comparing projected pixel distances.
// vertices are clockwise E, SE, SW, W, NW, NE; each exposed side is drawn once.
function movementEnvelope(cells,selected,neighbor,vertices,origin=null){
 const wanted=new Set(selected);
 if(origin!=null)wanted.add(origin);
 const visible=cells.filter(c=>wanted.has(c.id));
 const ids=new Set(visible.map(c=>c.id));
 const directions=['SE','S','SW','NW','N','NE'];
 const fills=[],edges=[];
 for(const c of visible){
  const points=vertices(c);
  fills.push({id:c.id,points});
  directions.forEach((dir,i)=>{
   if(!ids.has(neighbor(c,dir)))edges.push({id:c.id,dir,points:[points[i],points[(i+1)%6]]});
  });
 }
 return {fills,edges};
}
function movementEnvelopeSvg(cells,selected,neighbor,vertices,origin=null){
 const {fills,edges}=movementEnvelope(cells,selected,neighbor,vertices,origin);
 if(!fills.length)return '';
 const color='#176db0',point=p=>p.map(fmt).join(',');
 return '<g data-movement-envelope="true" aria-hidden="true" pointer-events="none">'+
 fills.map(f=>'<polygon data-movement-fill="'+safe(f.id)+'" points="'+f.points.map(point).join(' ')+'" fill="'+color+'" fill-opacity=".24" stroke="none"/>').join('')+
 '<path data-movement-perimeter="true" d="'+edges.map(e=>'M'+point(e.points[0])+' L'+point(e.points[1])).join(' ')+'" fill="none" stroke="'+color+'" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'+
 '</g>';
}
// Combat overlay is deliberately per occupied hex, not a movement union.
const COMBAT_HEX_STYLE=Object.freeze({
 candidate:{color:'#946200',opacity:.09,width:1.8,dash:'4 3'},
 attacker:{color:'#946200',opacity:.23,width:3.5,dash:''},
 target:{color:'#a52e39',opacity:.10,width:2,dash:'4 3'},
 defender:{color:'#a52e39',opacity:.23,width:3.5,dash:''},
 committed:{color:'#62517f',opacity:.17,width:3,dash:'7 3'}
});
function combatHexes(cells,groups,vertices){
 const sets=Object.fromEntries(Object.keys(COMBAT_HEX_STYLE).map(k=>[k,new Set(groups[k]||[])]));
 const result=[];
 // At most one polygon per hex. Committed > selected > candidate.
 for(const c of cells){
  const kind=['committed','defender','attacker','target','candidate'].find(k=>sets[k].has(c.id));
  if(kind)result.push({id:c.id,kind,points:vertices(c)});
 }
 return result;
}
function combatHexSvg(cells,groups,vertices){
 const hexes=combatHexes(cells,groups,vertices);
 if(!hexes.length)return '';
 return '<g data-combat-hex-overlay="true" pointer-events="none" aria-hidden="true">'+hexes.map(h=>{
  const s=COMBAT_HEX_STYLE[h.kind];
  return '<polygon data-combat-hex="'+safe(h.id)+'" data-combat-role="'+h.kind+'" points="'+h.points.map(p=>p.map(fmt).join(',')).join(' ')+'" fill="'+s.color+'" fill-opacity="'+s.opacity+'" stroke="'+s.color+'" stroke-width="'+s.width+'" stroke-dasharray="'+s.dash+'" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>';
 }).join('')+'</g>';
}
// Delegated, read-only availability. Cache only for the current rendered node;
// all three browsers replace counter nodes when action context changes.
function mountActionHover({host,selector,identify,availability,blocked=()=>false}){
 const cache=new WeakMap();let active=null,focused=null,pressed=false;
 const style=document.createElement('style');
 style.textContent='[data-action-hover] .counter-selection-frame,[data-action-focus] .counter-selection-frame{stroke:#fff;stroke-width:3;paint-order:stroke;filter:none}[data-action-hover="target"] .counter-selection-frame,[data-action-focus="target"] .counter-selection-frame{stroke:#ffaba7}[data-action-hover]{cursor:pointer} [data-action-hover] .counter-selection-frame:not([stroke="transparent"]),[data-action-focus] .counter-selection-frame:not([stroke="transparent"]){stroke:#f1b932}[data-counter-interaction-surface] .official-counter,[data-counter-interaction-surface] .official-counter *,[data-counter-interaction-surface] .native-counter-layer,[data-counter-interaction-surface] .native-counter-layer *{outline:none!important;outline-offset:0!important;-webkit-tap-highlight-color:transparent}.official-counter:focus-visible .counter-selection-frame[stroke="transparent"],.native-counter-layer:focus-visible .counter-selection-frame[stroke="transparent"]{stroke:#25669a;stroke-width:3}.official-counter:focus-visible .counter-selection-frame:not([stroke="transparent"]),.native-counter-layer:focus-visible .counter-selection-frame:not([stroke="transparent"]){stroke:#f1b932}';
 host.dataset.counterInteractionSurface='true';
 document.head.append(style);
 const nodeFor=n=>n?.closest?.(selector);
 function role(node){
  if(!node||!host.contains(node)||blocked()||pressed)return null;
  if(!cache.has(node))cache.set(node,availability(identify(node))||null);
  return cache.get(node);
 }
 function clearHover(){active?.removeAttribute('data-action-hover');active=null;}
 function clearFocus(){focused?.removeAttribute('data-action-focus');focused=null;}
 function hover(e){
  if(e.pointerType==='touch'||!matchMedia('(any-hover:hover) and (any-pointer:fine)').matches){clearHover();return;}
  const node=nodeFor(e.target);if(node===active&&!blocked()&&!pressed)return;
  clearHover();const kind=role(node);
  if(kind){active=node;node.setAttribute('data-action-hover',kind);}
 }
 host.addEventListener('pointerover',hover);
 host.addEventListener('pointermove',hover);
 host.addEventListener('pointerleave',clearHover);
 host.addEventListener('focusin',e=>{clearFocus();const node=nodeFor(e.target),kind=role(node);if(kind){focused=node;node.setAttribute('data-action-focus',kind);}});
 host.addEventListener('focusout',clearFocus);
 host.addEventListener('pointerdown',()=>{pressed=true;clearHover();clearFocus();},true);
 const release=()=>{pressed=false;};
 document.addEventListener('pointerup',release,true);document.addEventListener('pointercancel',release,true);
 window.addEventListener('blur',()=>{release();clearHover();clearFocus();});
 return Object.freeze({clear:()=>{clearHover();clearFocus();}});
}
return Object.freeze({KINDS,NATO,PALETTES,COUNTER_TO_HEX_HEIGHT,sizeForHexHeight,sizeForMap,model,piece,layer,movementClick,orderedStack,swapBelow,mountMovementDrag,movementEnvelope,movementEnvelopeSvg,combatHexes,combatHexSvg,mountActionHover});
});
