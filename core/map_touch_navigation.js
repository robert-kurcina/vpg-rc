/* Browser-only shared map navigation. No changes to source map geometry,
 * counter coordinates, gameplay transactions or renderer markup. */
(function(root,factory){
 const api=factory();root.WargameTouchMap=api;
 if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof globalThis!=='undefined'?globalThis:this,function(){
 'use strict';
 const MIN=.25, MAX=3, STEP=.25;
 function clamp(v){return Math.max(MIN,Math.min(MAX,Math.round(v/STEP)*STEP));}
 function mount({scroll,stage,toolbar,initialZoom,minimumWidth=0,counterDrag=null}={}){
  if(!scroll||!stage||!toolbar)throw Error('Map navigation requires a viewport, stage and toolbar');
  const coarse=typeof matchMedia==='function'&&matchMedia('(pointer: coarse)').matches;
  const mobile=()=>globalThis.WargameResponsiveShell?.getMode?.()==='mobile';
  let zoom=clamp(initialZoom??(mobile()||coarse?1.5:1));
  const fit=toolbar.querySelector('[data-map-zoom="fit"]');
  const out=toolbar.querySelector('[data-map-zoom="out"]');
  const inn=toolbar.querySelector('[data-map-zoom="in"]');
  const label=toolbar.querySelector('[data-map-zoom-label]');
  if(!fit||!out||!inn||!label)throw Error('Map navigation toolbar is incomplete');
  let oldWidth=0,oldHeight=0;
  fit.textContent='Fit';fit.setAttribute('aria-label','Fit entire map');
  function size({preserve=true}={}){
   const prevWidth=oldWidth||stage.getBoundingClientRect().width||1;
   const prevHeight=oldHeight||stage.getBoundingClientRect().height||1;
   const centerX=scroll.scrollLeft+scroll.clientWidth/2;
   const centerY=scroll.scrollTop+scroll.clientHeight/2;
   // Measure the SVG itself: stage height can include unrelated padding.
   const svg=stage.querySelector('svg'),box=svg?.getBoundingClientRect()||stage.getBoundingClientRect();
   const ratio=box.width>0&&box.height>0?box.width/box.height:1;
   const base=Math.max(1,Math.min(scroll.clientWidth,scroll.clientHeight*ratio));
   const width=base*zoom;
   stage.style.width=Math.max(1,Math.floor(width))+'px';
   stage.style.minWidth='0';stage.style.maxWidth='none';
   const measured=stage.getBoundingClientRect();oldWidth=measured.width;oldHeight=measured.height;
   if(preserve&&zoom!==1){
    scroll.scrollLeft=Math.max(0,centerX/prevWidth*oldWidth-scroll.clientWidth/2);
    scroll.scrollTop=Math.max(0,centerY/prevHeight*oldHeight-scroll.clientHeight/2);
   }
   label.textContent=Math.round(zoom*100)+'%';
   label.setAttribute('aria-label','Map zoom '+Math.round(zoom*100)+' percent');
   out.disabled=zoom<=MIN;inn.disabled=zoom>=MAX;
   fit.setAttribute('aria-pressed',String(zoom===1));
  }
  function setZoom(next){zoom=clamp(next);size();}
  function fitAll(){zoom=1;size({preserve:false});scroll.scrollLeft=0;scroll.scrollTop=0;}
  fit.addEventListener('click',fitAll);
  out.addEventListener('click',()=>setZoom(zoom-STEP));
  inn.addEventListener('click',()=>setZoom(zoom+STEP));
  // Avoid stealing keyboard events from game controls. Focused map accepts +/-.
  scroll.addEventListener('keydown',e=>{
   if(e.target!==scroll||e.ctrlKey||e.metaKey||e.altKey)return;
   if(e.key==='+'||e.key==='='){e.preventDefault();setZoom(zoom+STEP);}
   else if(e.key==='-'){e.preventDefault();setZoom(zoom-STEP);}
   else if(e.key==='0'){e.preventDefault();fitAll();}
  });
  // The counter controller is mounted before navigation, so its owns()
  // result distinguishes a draggable piece from any other map element.
  let mousePan=null,mouseClickSuppressed=false;
  function mouseDown(e){
   if(e.pointerType!=='mouse'||e.button!==0||e.shiftKey||e.ctrlKey||e.altKey||e.metaKey)return;
   mouseClickSuppressed=false;
   if(counterDrag?.owns()||e.target.closest('button,a,input,select,textarea')||!stage.contains(e.target))return;
   mousePan={id:e.pointerId,x:e.clientX,y:e.clientY,left:scroll.scrollLeft,top:scroll.scrollTop,dragging:false};
  }
  function mouseMove(e){
   const p=mousePan;if(!p||e.pointerId!==p.id)return;
   if(!(e.buttons&1)){endMouse(e);return;}
   if(!p.dragging){
    if(Math.hypot(e.clientX-p.x,e.clientY-p.y)<9)return;
    p.dragging=true;scroll.dataset.mapPanning='true';
    try{scroll.setPointerCapture(e.pointerId);}catch(_){}
   }
   scroll.scrollLeft=p.left-(e.clientX-p.x);scroll.scrollTop=p.top-(e.clientY-p.y);
   if(e.cancelable)e.preventDefault();
  }
  function endMouse(e){
   const p=mousePan;if(!p||e&&e.pointerId!==p.id)return;
   mousePan=null;delete scroll.dataset.mapPanning;
   if(p.dragging)mouseClickSuppressed=true;
   if(scroll.hasPointerCapture?.(p.id))scroll.releasePointerCapture(p.id);
  }
  function mouseClick(e){if(mouseClickSuppressed&&e.detail!==0){mouseClickSuppressed=false;e.preventDefault();e.stopImmediatePropagation();}}
  const mouseBlur=()=>endMouse();
  scroll.addEventListener('pointerdown',mouseDown);
  document.addEventListener('pointermove',mouseMove,{passive:false});
  document.addEventListener('pointerup',endMouse);document.addEventListener('pointercancel',endMouse);
  scroll.addEventListener('lostpointercapture',endMouse);scroll.addEventListener('click',mouseClick,true);
  window.addEventListener('blur',mouseBlur);
  // Touch UX: two fingers pan; one finger is reserved for counter selection.
  // Use the midpoint so two pointers move as one and never touch gameplay state.
  const HELP_KEY='wargame-two-finger-map-help-v1';
  let firstTouchObserved=false;
  let pan=null, pinchStart=null;
  let singleTouchStart=null;
  let suppressClicksUntil=0, gestureConsumed=false;
  let reminderTimeout=null;
  const reminder=document.createElement('div');
  reminder.className='touch-map-reminder';
  reminder.setAttribute('role','status');
  reminder.setAttribute('aria-live','polite');
  reminder.textContent='Drag a counter to move; use two fingers to pan or pinch to zoom.';
  reminder.hidden=true;
  scroll.parentElement.insertBefore(reminder,scroll);
  function remind(){
   if(firstTouchObserved)return;
   firstTouchObserved=true;
   try{if(sessionStorage.getItem(HELP_KEY)==='shown')return;sessionStorage.setItem(HELP_KEY,'shown');}catch(_){/* privacy mode */}
   reminder.hidden=false;
   if(reminderTimeout!==null)clearTimeout(reminderTimeout);
   reminderTimeout=setTimeout(()=>{reminder.hidden=true;},4200);
  }
  function midpoint(touches){
   return {x:(touches[0].clientX+touches[1].clientX)/2,
           y:(touches[0].clientY+touches[1].clientY)/2};
  }
  function distance(t){return Math.hypot(t[0].clientX-t[1].clientX,t[0].clientY-t[1].clientY);}
  function onTouchStart(e){
   remind();
   if(e.touches.length===2){
    counterDrag?.abort();
    gestureConsumed=true;
    pan=midpoint(e.touches);
    pinchStart={distance:Math.max(1,distance(e.touches)),zoom};
    singleTouchStart=null;
    suppressClicksUntil=Date.now()+650;
   }else if(e.touches.length===1){
    // A new tap after a completed pan must work immediately.
    suppressClicksUntil=0;gestureConsumed=false;
    pan=null;
    singleTouchStart={x:e.touches[0].clientX,y:e.touches[0].clientY};
   }else{gestureConsumed=true;pan=null;singleTouchStart=null;}
  }
  function onTouchMove(e){
   if(e.touches.length===2){
    // Explicit preventDefault suppresses native page scroll and pinch scaling.
    if(e.cancelable)e.preventDefault();
    const next=midpoint(e.touches);
    if(pan){scroll.scrollLeft-=next.x-pan.x;scroll.scrollTop-=next.y-pan.y;}
    if(pinchStart){const nextZoom=clamp(pinchStart.zoom*distance(e.touches)/pinchStart.distance);if(nextZoom!==zoom)setZoom(nextZoom);}
    pan=next;
    suppressClicksUntil=Date.now()+650;
   }else if(e.touches.length===1){
    if(scroll.dataset.terrainInspecting==='true'){
     gestureConsumed=true;suppressClicksUntil=Date.now()+650;
     if(e.cancelable)e.preventDefault();return;
    }
    if(counterDrag?.owns()){
     if(e.cancelable)e.preventDefault();
     return;
    }
    // A one-finger drag must not move the board or select a unit accidentally.
    if(singleTouchStart&&(singleTouchStart.dragging||Math.hypot(e.touches[0].clientX-singleTouchStart.x,
      e.touches[0].clientY-singleTouchStart.y)>9)){
     gestureConsumed=true;suppressClicksUntil=Date.now()+650;
     if(e.cancelable)e.preventDefault();singleTouchStart.dragging=true;
    }
   }else{
    pan=null;singleTouchStart=null;
   }
  }
  function onTouchEnd(e){
   if(e.touches.length!==2){pan=null;pinchStart=null;}
   if(e.type==='touchcancel'||scroll.dataset.terrainInspecting==='true')gestureConsumed=true;
   if(gestureConsumed){suppressClicksUntil=Date.now()+650;if(e.cancelable)e.preventDefault();}
   if(e.touches.length!==1)singleTouchStart=null;
   // Do not reinterpret a remaining finger as a new single-finger tap after panning.
   if(e.touches.length===1&&Date.now()<suppressClicksUntil)singleTouchStart=null;
  }
  function onClickCapture(e){
   if((e.detail!==0||e.sourceCapabilities?.firesTouchEvents)&&Date.now()<suppressClicksUntil){e.preventDefault();e.stopImmediatePropagation();}
  }
  scroll.addEventListener('touchstart',onTouchStart,{passive:true});
  scroll.addEventListener('touchmove',onTouchMove,{passive:false});
  scroll.addEventListener('touchend',onTouchEnd,{passive:false});
  scroll.addEventListener('touchcancel',onTouchEnd,{passive:false});
  scroll.addEventListener('click',onClickCapture,true);
  // Never mutate layout during ResizeObserver delivery. Coalesce notifications
  // into the next frame and skip identical viewport measurements.
  let observer=null,resizeFrame=null,destroyed=false,lastViewport=null;
  function viewportKey(){return [scroll.clientWidth,scroll.clientHeight,mobile()].join(':');}
  function scheduleResize(){
   if(destroyed||resizeFrame!==null)return;
   resizeFrame=requestAnimationFrame(()=>{
    resizeFrame=null;
    if(destroyed)return;
    const key=viewportKey();
    if(key===lastViewport)return;
    lastViewport=key;size();
   });
  }
  if(typeof ResizeObserver==='function'){
   observer=new ResizeObserver(scheduleResize);observer.observe(scroll);
  }
  if(typeof window!=='undefined')window.addEventListener('resize',scheduleResize);
  size({preserve:false});lastViewport=viewportKey();
  // On map-first touch screens, begin at the board's horizontal center rather
  // than its extreme left edge (some historical boards have large empty corners).
  // Desktop and the five-map viewer retain their established starting position.
  if(globalThis.WargameResponsiveShell?.getMode?.()==='mobile' && scroll.scrollWidth>scroll.clientWidth){
   scroll.scrollLeft=Math.round((scroll.scrollWidth-scroll.clientWidth)/2);
  }
  return Object.freeze({getZoom:()=>zoom,setZoom,fit:fitAll,refresh:()=>size(),destroy:()=>{if(destroyed)return;destroyed=true;observer?.disconnect();if(resizeFrame!==null)cancelAnimationFrame(resizeFrame);if(typeof window!=='undefined')window.removeEventListener('resize',scheduleResize);scroll.removeEventListener('touchstart',onTouchStart);scroll.removeEventListener('touchmove',onTouchMove);scroll.removeEventListener('touchend',onTouchEnd);scroll.removeEventListener('touchcancel',onTouchEnd);scroll.removeEventListener('click',onClickCapture,true);endMouse();scroll.removeEventListener('pointerdown',mouseDown);document.removeEventListener('pointermove',mouseMove);document.removeEventListener('pointerup',endMouse);document.removeEventListener('pointercancel',endMouse);scroll.removeEventListener('lostpointercapture',endMouse);scroll.removeEventListener('click',mouseClick,true);window.removeEventListener('blur',mouseBlur);reminder.remove();if(reminderTimeout!==null)clearTimeout(reminderTimeout)}});
 }
 return Object.freeze({MIN,MAX,STEP,clamp,mount});
});
