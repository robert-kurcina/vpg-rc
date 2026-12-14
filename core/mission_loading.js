/* Shared startup boundary; intentionally independent of the game engine. */
(function(root){
'use strict';
const panel=document.getElementById('mission-loading');
if(!panel)return;
const status=panel.querySelector('[data-loading-status]'),actions=panel.querySelector('[data-loading-actions]');
const content=[...document.querySelectorAll('body > header,body > main')];
let state='loading';
// A stalled request must not leave an indefinite spinner. This is a UI-only
// deadline, not a change to campaign AI timing or resource validation.
const startupDeadline=root.setTimeout(()=>fail('Mission initialization timed out. Check the connection and retry.'),90000);
function block(busy){for(const el of content){el.inert=busy;el.setAttribute('aria-busy',String(busy));}}
function stage(label){if(state==='loading')status.textContent=label;}
function fail(error){
 if(state!=='loading')return;root.clearTimeout(startupDeadline);state='error';panel.dataset.state='error';panel.setAttribute('aria-busy','false');
 panel.querySelector('h2').textContent='Mission could not load';status.setAttribute('role','alert');
 status.textContent=String(error?.message||error||'A required mission resource failed.');
 actions.hidden=false;actions.querySelector('button').focus();
}
function ready(){
 if(state!=='loading')return;root.clearTimeout(startupDeadline);state='ready';panel.dataset.state='ready';panel.setAttribute('aria-busy','false');block(false);panel.hidden=true;
}
block(true);
actions.querySelector('button').addEventListener('click',()=>root.location.reload());
// Script and stylesheet failures may occur before the game controller runs.
// Only required scripts/styles are fatal here; map image decoding is handled
// by the historical controller, and optional images do not block startup.
root.addEventListener('error',event=>{
 if(state!=='loading')return;
 const target=event.target;
 if(target?.tagName==='SCRIPT'||target?.tagName==='LINK'&&target.rel==='stylesheet')fail('Unable to load '+(target.src||target.href));
 else if(event instanceof ErrorEvent){
  // Native ResizeObserver delivery diagnostics are recoverable layout events,
  // not an initialization exception. Do not suppress the browser diagnostic
  // or ignore a real thrown Error with the same text.
  const resizeDiagnostic=target===root&&event.error==null&&
   (event.message==='ResizeObserver loop completed with undelivered notifications.'||
    event.message==='ResizeObserver loop limit exceeded');
  if(!resizeDiagnostic)fail(event.message);
 }
},true);
root.addEventListener('unhandledrejection',event=>fail(event.reason));
root.WargameMissionLoading=Object.freeze({stage,ready,fail,state:()=>state});
})(globalThis);
