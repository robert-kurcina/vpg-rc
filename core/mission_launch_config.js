(function(root){'use strict';
const ids=['battle-for-moscow','arduous','leningrad','kiev','kiev-odessa'];
const names=['Battle for Moscow','The Arduous Beginning','Target: Leningrad','Objective: Kiev','Kiev–Odessa'];
function options(id){
 if(!ids.includes(id))throw Error('Unknown mission');
 const native=id===ids[0];
 return {deployment:native?['historical','custom','manual']:['historical','custom'],strategy:native?['baseline','objective','capture']:['diagnostic','operational','reserve-relief'],difficulty:native?['0','1','3','8']:['0','1','3','7'],stacking:native?['historical','double']:['historical']};
}
function defaults(id=ids[0]){const o=options(id);return {id,assignment:'manual',german:o.strategy[0],soviet:o.strategy[0],germanDifficulty:'0',sovietDifficulty:'0',crt:'standard',victory:'historical',stacking:'historical',deployment:'historical'};}
function validate(input,id){
 const o=options(id),d=defaults(id),allowed={assignment:['manual','german','soviet','both'],german:o.strategy,soviet:o.strategy,germanDifficulty:o.difficulty,sovietDifficulty:o.difficulty,crt:['standard','advanced'],victory:['historical','graduated'],stacking:o.stacking,deployment:o.deployment};
 if(input.id!==id)throw Error('Mission configuration mismatch');
 for(const [k,v] of Object.entries(allowed)){if(!v.includes(input[k]))throw Error('Invalid mission option: '+k);d[k]=input[k];}return d;
}
function read(id,search=root.location?.search||''){const p=new URLSearchParams(search);if(p.get('resume')==='1'||!p.has('launch'))return null;return validate(JSON.parse(p.get('launch')),id);}
function url(href,d){const u=new URL(href,root.location.href);u.searchParams.delete('resume');u.searchParams.set('launch',JSON.stringify(validate(d,d.id)));return u.href;}
const api={ids,names,options,defaults,validate,read,url};if(typeof module==='object'&&module.exports)module.exports=api;else root.WargameMissionLaunch=api;
})(typeof globalThis!=='undefined'?globalThis:this);
