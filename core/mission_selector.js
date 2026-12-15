(function(){'use strict';
 const L=WargameMissionLaunch,store=WargameMissionStorage.defaultStore(),$=id=>document.getElementById(id);
 const wizard=$('mission-wizard'),resume=$('resume-wizard'),fields=$('wizard-fields'),steps=$('wizard-steps');
 const cards=[...document.querySelectorAll('[data-mission]')];let generation=0,step=0,draft=L.defaults();
 const labels={manual:'Human vs Human / manual AI',german:'Computer Axis vs Human Soviet',soviet:'Human Axis vs Computer Soviet',both:'Computer vs Computer',historical:'Historical reference',custom:'Custom reference deployment',manualSetup:'Manual German deployment',standard:'Standard',advanced:'Advanced',graduated:'Experimental graduated victory',double:'Experimental double stacking',baseline:'Deterministic baseline',objective:'Defend objectives',capture:'Capture objectives',diagnostic:'Baseline diagnostic',operational:'Operational','reserve-relief':'Operational reserve relief','0':'Strategy defaults','1':'Novice','3':'Standard','7':'Expert','8':'Expert'};
 function el(tag,text){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node;}
 function choice(key,title,values,display=v=>labels[v]||v){
  const label=el('label',title),select=el('select');select.name=key;
  for(const v of values){const opt=el('option',display(v));opt.value=v;select.append(opt);}
  select.value=draft[key];select.onchange=()=>{if(key==='id'){draft=L.defaults(select.value);render();}else{draft[key]=select.value;if(key==='assignment')render();}};
  label.append(select);fields.append(label);
 }
 function render(){
  steps.replaceChildren();['Mission','Players','Rules','Deployment','Review'].forEach((name,i)=>{const li=el('li');const n=el('span',String(i+1));li.append(n,el('small',name));if(i===step)li.setAttribute('aria-current','step');steps.append(li);});
  fields.replaceChildren();$('wizard-error').textContent='';$('wizard-back').disabled=step===0;$('wizard-next').textContent=step===4?(draft.deployment==='historical'?'Start Mission':'Begin Deployment'):'Next';
  const o=L.options(draft.id);
  if(step===0)choice('id','Choose mission',L.ids,v=>L.names[L.ids.indexOf(v)]);
  if(step===1){choice('assignment','Faction control',['manual','german','soviet','both']);for(const side of ['german','soviet'])if(draft.assignment===side||draft.assignment==='both'){choice(side,side==='german'?'Axis strategy':'Soviet strategy',o.strategy);choice(side+'Difficulty','Difficulty',o.difficulty);}}
  if(step===2){choice('crt','Combat Results Table',['standard','advanced']);choice('victory','Victory conditions',['historical','graduated']);if(o.stacking.length>1)choice('stacking','Stacking',o.stacking);}
  if(step===3){choice('deployment','Opening deployment',o.deployment,v=>v==='manual'?labels.manualSetup:labels[v]);fields.append(el('p',draft.id===L.ids[0]?'Custom enables the candidate Soviet reserve redeployment. Manual enables German placement. Full Oberlabs free-form parity is not yet established.':'Custom opens the source-constrained deployment editor before play.'));}
  if(step===4){const dl=el('dl');for(const [k,title] of [['id','Mission'],['assignment','Players'],['crt','Combat table'],['victory','Victory'],['stacking','Stacking'],['deployment','Deployment']]){dl.append(el('dt',title),el('dd',k==='id'?L.names[L.ids.indexOf(draft.id)]:k==='deployment'&&draft[k]==='manual'?labels.manualSetup:labels[draft[k]]||draft[k]));}for(const side of ['german','soviet'])if(draft.assignment===side||draft.assignment==='both')dl.append(el('dt',side==='german'?'Axis AI':'Soviet AI'),el('dd',(labels[draft[side]]||draft[side])+' / '+labels[draft[side+'Difficulty']]));fields.append(dl);}
 }
 function open(id){draft=L.defaults(id);step=0;render();wizard.showModal();}
 $('launch-new').onclick=()=>open();$('wizard-cancel').onclick=()=>wizard.close();$('wizard-back').onclick=()=>{if(step>0){step--;render();}};
 $('wizard-next').onclick=()=>{if(step<4){step++;render();return;}try{const card=cards.find(c=>c.dataset.mission===draft.id);location.assign(L.url(card.querySelector('a:not([data-resume])').href,draft));}catch(e){$('wizard-error').textContent=e.message;}};
 $('launch-resume').onclick=()=>{resume.showModal();void refresh();};$('resume-close').onclick=()=>resume.close();
 async function refresh(){const token=++generation;await Promise.all(cards.map(async card=>{
  const link=card.querySelector('[data-resume]'),status=card.querySelector('[data-status]');
  try{const exists=await store.exists(card.dataset.mission);if(token!==generation)return;link.hidden=!exists;status.textContent=exists?'Local save available':'No local save';}
  catch(e){if(token!==generation)return;link.hidden=true;status.textContent='Local save unavailable: '+e.message;}
 }));}
 for(const card of cards){const link=card.querySelector('a:not([data-resume])');link.hidden=true;link.onclick=e=>{e.preventDefault();resume.close();open(card.dataset.mission);};}
 const requested=new URLSearchParams(location.search).get('new');if(L.ids.includes(requested))open(requested);
 refresh();addEventListener('pageshow',refresh);WargameMissionStorage.subscribe(refresh);
})();