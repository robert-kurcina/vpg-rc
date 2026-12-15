#!/usr/bin/env python3
"""Real HTTP origin acceptance for all five routes and mission storage.
Run against the local server or a GitHub Pages repository-relative URL.
Uses a new isolated browser context; never modifies an ordinary user's saves.
No intercepted network, localStorage mock, or IndexedDB fixture.
Optional --terminal-save supplies a completed native Moscow JSON from the runner.
"""
import argparse,json,subprocess,os,tempfile,time,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://localhost:8765/index.html');parser.add_argument('--chromium',default=None);parser.add_argument('--terminal-save',type=Path);parser.add_argument('--evidence-dir',type=Path,help='Capture actual engine screenshots at desktop and tablet widths');parser.add_argument('--live-scenario',choices=['arduous','leningrad','kiev','kiev-odessa'],help='Play one fresh historical campaign through the actual automatic browser controller');parser.add_argument('--operational-parity',action='store_true',help='Run live scenario from the exact authenticated headless opening and compare terminal campaign receipts');args=parser.parse_args()
if args.operational_parity and not args.live_scenario:parser.error('--operational-parity requires --live-scenario')
if args.evidence_dir: args.evidence_dir.mkdir(parents=True,exist_ok=True)
missions=['battle-for-moscow','arduous','leningrad','kiev','kiev-odessa']
with sync_playwright() as pw:
 browser=pw.chromium.launch(headless=True,executable_path=args.chromium,args=['--no-sandbox','--disable-dev-shm-usage']);context=browser.new_context(viewport={'width':1180,'height':820});page=context.new_page();page.set_default_timeout(60000)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.add_init_script("""window.__uatResizeDiagnostics=[];
 window.addEventListener('error',e=>{if(e.message==='ResizeObserver loop completed with undelivered notifications.'||
 e.message==='ResizeObserver loop limit exceeded')window.__uatResizeDiagnostics.push(e.message);});""")
 page.goto(args.url,wait_until='domcontentloaded')
 def selector():
  expect(page.locator('[data-mission]')).to_have_count(5)
 def card(id):return page.locator(f'[data-mission="{id}"]')
 def resume_modal():
  if not page.locator('#resume-wizard').is_visible():page.locator('#launch-resume').click()
 def resume_mission(id):
  resume_modal();card(id).locator('[data-resume]').click()
 def launch_mission(id,deployment='historical'):
  if page.locator('#resume-wizard').is_visible():page.locator('#resume-close').click()
  page.locator('#launch-new').click()
  expect(page.locator('#wizard-steps [aria-current="step"]')).to_contain_text('Mission')
  page.locator('#wizard-fields select[name="id"]').select_option(id)
  for step in ['Players','Rules','Deployment','Review']:
   page.locator('#wizard-next').click()
   expect(page.locator('#wizard-steps [aria-current="step"]')).to_contain_text(step)
  page.locator('#wizard-back').click()
  expect(page.locator('#wizard-fields select[name="deployment"]')).to_have_value('historical')
  page.locator('#wizard-fields select[name="deployment"]').select_option(deployment)
  page.locator('#wizard-next').click()
  page.locator('#wizard-next').click()
 def ready(id):
  page.wait_for_function("""id=>document.getElementById('mission-loading')?.dataset.state==='error'||(id==='battle-for-moscow'?!!window.__nativePreviewReady:!!window.HistoricalBrowserPreview)""",arg=id)
  if page.locator('#mission-loading').get_attribute('data-state')=='error':
   raise AssertionError(f'{id} initialization failed: {page.locator("#mission-loading").inner_text()}')
  if id=='battle-for-moscow':page.evaluate('window.__nativePreviewReady')
  expect(page.locator('#mission-loading')).to_have_attribute('data-state','ready')
  expect(page.locator('#mission-loading')).to_be_hidden()
  assert page.evaluate("!document.querySelector('main').inert")
  expect(page.locator('#mission-menu-toggle')).to_be_visible()
  # Both production controllers own the same page-lifetime mount contract.
  assert page.evaluate("""async id=>{
   const M=WargameMissionStorage,undo=document.getElementById('undo');
   const fail=()=>{throw Error('duplicate mount replaced callbacks');};
   const redo=M.mountToolbar({undo,redo:fail,settings:fail});
   if(redo!==document.getElementById('redo'))return false;
   // The original anchor was relocated into mission maintenance, not replaced.
   const anchor=document.getElementById(id==='battle-for-moscow'?'save-game':'save').parentElement;
   const args={id,anchor,save:fail,restore:fail,busy:fail};
   const a=M.mount(args),b=M.mount(args);
   if(a!==b)return false;
   await a;
   try{await M.mount({...args,anchor:document.body});return false;}catch(e){
    if(!e.message.includes('another owner'))throw e;
   }
   const events=[],fn=value=>events.push(value);
   const off=M.subscribe(fn);
   if(M.subscribe(fn)!==off)return false;
   const emit=()=>window.dispatchEvent(new StorageEvent('storage',{key:M.key(id)}));
   emit();off();off();emit();
   const again=M.subscribe(fn);off();emit();again();emit();
   return events.length===2&&events.every(v=>v===id);
  }""",id)
  expect(page.locator('.mission-history-toolbar')).to_have_count(1)
  expect(page.locator('#redo')).to_have_count(1)
  expect(page.locator('#mission-settings')).to_have_count(1)
  expect(page.locator('#mission-menu-toggle')).to_have_count(1)
  expect(page.locator('.mission-leave-dialog')).to_have_count(1)
 def verify_snapshot_isolation():
  assert page.evaluate("""()=>{const api=HistoricalBrowserPreview,a=api.snapshot(),b=api.snapshot();
   const original=JSON.stringify(b);a.cursor.turn=-999;
   const unit=Object.values(a.state?.units||{})[0];if(unit)unit.hex='invalid';
   return JSON.stringify(api.snapshot())===original&&a!==b;
  }""")
 def snapshot(id):return page.evaluate('WargameSession.serialize(__nativePreview.getSession())' if id=='battle-for-moscow' else 'HistoricalBrowserPreview.save()')
 def menu():
  if not page.locator('#mission-menu').is_visible():page.locator('#mission-menu-toggle').click()
 def verify_shell(id):
  # Exercise the approved shared controls without changing mission state.
  expect(page.locator('#mission-phase-label')).not_to_have_text('')
  expect(page.locator('#mission-menu-toggle .mission-hamburger-glyph > span')).to_have_count(3)
  menu();expect(page.locator('#mission-menu .mission-menu-row')).to_have_count(8)
  page.locator('#mission-menu-toggle').click()
  toggle=page.locator('#mission-sidebar-toggle');gear=page.locator('#mission-settings')
  expect(toggle).to_be_visible();expect(gear).to_be_visible()
  page.set_viewport_size({'width':820,'height':1180})
  page.evaluate("WargameResponsiveShell.setPreference('mobile')")
  expect(page.locator('#mission-phase-bar > #mission-sidebar-toggle')).to_be_visible()
  expect(page.locator('body')).to_have_attribute('data-layout-mode','mobile')
  expect(toggle).to_have_attribute('aria-expanded','false')
  gear.click();expect(page.locator('#settings-section')).to_be_visible();expect(gear).to_have_attribute('aria-pressed','true')
  page.keyboard.press('Escape');expect(gear).to_have_attribute('aria-pressed','false');expect(toggle).to_have_attribute('aria-expanded','false')
  toggle.click();expect(toggle).to_have_attribute('aria-expanded','true')
  gear.click();expect(page.locator('#settings-section')).to_be_visible()
  gear.click();expect(toggle).to_have_attribute('aria-expanded','true')
  toggle.click();expect(toggle).to_have_attribute('aria-expanded','false')
  if args.evidence_dir:page.screenshot(path=str(args.evidence_dir/f'{id}-tablet.png'),full_page=True)
  page.set_viewport_size({'width':390,'height':844})
  toggle.click();expect(toggle).to_have_attribute('aria-expanded','true')
  toggle.click();expect(toggle).to_have_attribute('aria-expanded','false')
  page.set_viewport_size({'width':1180,'height':820})
  page.evaluate("WargameResponsiveShell.setPreference('auto')")
  expect(page.locator('#map-navigation > #mission-sidebar-toggle')).to_be_visible()
  print('PASS shared mission menu and mobile panel/settings lifecycle:',id,flush=True)
 def verify_mobile_map(id):
  # Use the actual campaign DOM; presentation operations must not commit orders.
  before=snapshot(id)
  page.evaluate("WargameResponsiveShell.setPreference('mobile')")
  stage=page.locator('#map-scroll > #map, #map-scroll > #map-viewport')
  fit=page.locator('[data-map-zoom="fit"]')
  for w,h in [(320,640),(375,667),(390,844),(430,932),(844,390),(820,1180)]:
   page.set_viewport_size({'width':w,'height':h})
   expect(fit).to_be_visible()
   for control in ['#mission-menu-toggle','#mission-settings','#mission-sidebar-toggle','[data-map-zoom="in"]','[data-map-zoom="out"]']:
    expect(page.locator(control)).to_be_visible()
   assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),(id,w,h)
   assert page.evaluate("""()=>{const r=document.querySelector('#map-scroll').getBoundingClientRect();return r.width>0&&r.height>0&&r.bottom<=innerHeight+2}"""),(id,w,h)
   fit.click()
   expect(fit).to_have_attribute('aria-pressed','true')
   page.wait_for_function("""()=>{const s=document.querySelector('#map-scroll'),m=s.querySelector('#map,#map-viewport'),r=m.getBoundingClientRect();return r.width<=s.clientWidth+2&&r.height<=s.clientHeight+2}""")
   for percent in (75,50,25):
    page.locator('[data-map-zoom="out"]').click()
    expect(page.locator('[data-map-zoom-label]')).to_have_text(str(percent)+'%')
   expect(page.locator('[data-map-zoom="out"]')).to_be_disabled()
   fit.click()
   for _ in range(8):page.locator('[data-map-zoom="in"]').click()
   # An oversized stage must not be centered into inaccessible negative space.
   assert page.evaluate("""()=>{const s=document.querySelector('#map-scroll'),m=s.querySelector('#map,#map-viewport');s.scrollLeft=0;const left=m.getBoundingClientRect().left>=s.getBoundingClientRect().left-2;s.scrollLeft=s.scrollWidth;return left&&m.getBoundingClientRect().right<=s.getBoundingClientRect().right+2}"""),(id,w,h)
   assert page.evaluate("""()=>{const s=document.querySelector('#map-scroll'),m=s.querySelector('#map,#map-viewport');
    s.scrollTop=0;const top=m.getBoundingClientRect().top>=s.getBoundingClientRect().top-2;
    s.scrollTop=s.scrollHeight;return top&&m.getBoundingClientRect().bottom<=s.getBoundingClientRect().bottom+2}"""),(id,w,h)
   assert snapshot(id)==before
  # A synthetic shell context exercises the presentation contract without
  # introducing a second selection or gameplay path.
  page.evaluate("""()=>WargameResponsiveShell.setContext({title:'Regression selection',detail:'Read-only',target:'setup-panel'})""")
  context=page.locator('.mobile-unit-context')
  expect(context).to_be_visible()
  expect(context).to_contain_text('Regression selection')
  assert page.evaluate("""()=>{const a=document.querySelector('#map-scroll').getBoundingClientRect(),b=document.querySelector('.mobile-unit-context').getBoundingClientRect();return a.bottom<=b.top+2}""")
  page.evaluate("WargameResponsiveShell.setContext()")
  expect(context).to_be_hidden()
  assert snapshot(id)==before
  page.set_viewport_size({'width':1180,'height':820})
  page.evaluate("WargameResponsiveShell.setPreference('auto')")
  fit.click()
  page.wait_for_function("""()=>{const s=document.querySelector('#map-scroll'),m=s.querySelector('#map,#map-viewport'),r=m.getBoundingClientRect();return r.width<=s.clientWidth+2&&r.height<=s.clientHeight+2}""")
  assert page.evaluate('window.__uatResizeDiagnostics')==[], (id,'real observer delivery diagnostic')
  print('PASS mobile viewport, fit modes, map edge reachability and context:',id,flush=True)
 def verify_touch_navigation(id):
  # Real Chromium touch input through CDP, not DOM-dispatched TouchEvents.
  # The same production navigation mount is used by all five campaigns.
  before=snapshot(id)
  page.set_viewport_size({'width':390,'height':844})
  page.evaluate("WargameResponsiveShell.setPreference('mobile')")
  page.locator('[data-map-zoom="fit"]').click()
  for _ in range(8):page.locator('[data-map-zoom="in"]').click()
  viewport=page.locator('#map-scroll')
  session=context.new_cdp_session(page)
  def touch(kind,points):
   session.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[{'x':x,'y':y,'id':i} for i,(x,y) in enumerate(points)]})
  try:
   session.send('Emulation.setTouchEmulationEnabled',{'enabled':True,'maxTouchPoints':2})
   # Use the upper-left region: zoom controls are on the right and the
   # historical support window occupies the bottom. Confirm hit testing.
   box=viewport.bounding_box()
   x=round(box['x']+box['width']*.28);y=round(box['y']+min(70,box['height']*.2))
   assert page.evaluate("([x,y])=>!!document.elementFromPoint(x,y)?.closest('#map-scroll')",[x,y]),(id,x,y)
   viewport.evaluate("(s)=>{s.scrollLeft=0;s.scrollTop=0}")
   touch('touchStart',[(x,y)])
   touch('touchMove',[(x-45,y)])
   touch('touchEnd',[])
   assert viewport.evaluate("(s)=>s.scrollLeft")==0,(id,'single finger panned')
   touch('touchStart',[(x,y),(x+35,y)])
   touch('touchMove',[(x-45,y),(x-10,y)])
   touch('touchEnd',[])
   assert viewport.evaluate("(s)=>s.scrollLeft")>0,(id,'two-finger drag did not pan')
   assert snapshot(id)==before,(id,'drag committed order')
   # Pinch below the maximum, with the same midpoint.
   page.locator('[data-map-zoom="out"]').click()
   page.locator('[data-map-zoom="out"]').click()
   zoom=page.locator('[data-map-zoom-label]')
   old=int(zoom.inner_text().rstrip('%'))
   touch('touchStart',[(x-20,y),(x+20,y)])
   touch('touchMove',[(x-35,y),(x+35,y)])
   touch('touchEnd',[])
   assert int(zoom.inner_text().rstrip('%'))>old,(id,'pinch did not zoom')
   assert snapshot(id)==before,(id,'pinch committed order')
   touch('touchStart',[(x,y)])
   touch('touchMove',[(x-20,y)])
   touch('touchCancel',[])
   assert snapshot(id)==before,(id,'cancel committed order')
  finally:
   session.send('Emulation.setTouchEmulationEnabled',{'enabled':False})
   session.detach()
   page.set_viewport_size({'width':1180,'height':820})
   page.evaluate("WargameResponsiveShell.setPreference('auto')")
  assert snapshot(id)==before
  print('PASS Chromium touch drag, pinch, cancel and state preservation:',id,flush=True)
 def verify_tooltip_tracking(id):
  before=snapshot(id)
  target=page.locator('#map [data-board-cell]' if id=='battle-for-moscow' else '#counter-overlay [data-hex]').first
  tip=page.locator('.wargame-terrain-tooltip')
  arrow=page.locator('.wargame-tooltip-pointer')
  page.locator('#map-scroll').dispatch_event('pointerleave')
  target.dispatch_event('pointermove',{'pointerType':'mouse','clientX':420,'clientY':300,'buttons':0,'bubbles':True})
  expect(tip).to_be_visible()
  first=tip.inner_text()
  origin=tip.bounding_box()
  target.dispatch_event('pointermove',{'pointerType':'mouse','clientX':480,'clientY':360,'buttons':0,'bubbles':True})
  page.wait_for_function("""p=>{const r=document.querySelector('.wargame-terrain-tooltip').getBoundingClientRect();return Math.abs(r.x-p.x)>1||Math.abs(r.y-p.y)>1}""",arg=origin)
  assert tip.inner_text()==first
  expect(arrow).to_be_visible()
  assert snapshot(id)==before
  page.keyboard.press('Escape')
  expect(tip).to_be_hidden()
  expect(arrow).to_be_hidden()
  page.locator('#map-scroll').dispatch_event('pointerleave')
  print('PASS terrain tooltip follows pointer without changing state:',id,flush=True)
 def verify_reference(id):
  before=snapshot(id)
  menu();page.get_by_role('button',name='See TEC',exact=True).click()
  dialog=page.locator('#game-reference-dialog')
  expect(dialog).to_be_visible()
  expect(dialog.locator('[data-terrain=forest]')).to_contain_text('-1 attacker column')
  if id in ('battle-for-moscow','arduous'):
   specimen=dialog.locator('[data-terrain=fortification] .fortification-asset')
   expect(specimen).to_have_count(1)
   assert page.evaluate("""async()=>{const image=document.querySelector('#game-reference-dialog .fortification-asset');const url=image.getAttribute('href');const probe=new Image();probe.src=url;await probe.decode();return probe.naturalWidth>0}""")
  if id=='battle-for-moscow':
   expect(dialog.locator('[aria-label="Conditional weather effects"]')).to_be_visible()
   expect(dialog.locator('[data-terrain=weather-mud]')).to_have_count(1)
  if args.evidence_dir:dialog.screenshot(path=str(args.evidence_dir/f'{id}-terrain-reference.png'))
  dialog.get_by_role('button',name='Close rules and charts').click()
  expect(page.locator('#mission-menu-toggle')).to_be_focused()
  assert snapshot(id)==before
  print('PASS actual shared terrain reference and source assets:',id,flush=True)
 def verify_moscow_orders():
  # Start from the restored historical opening. Use real controls to reach movement.
  for _ in range(5):
   kind=page.evaluate("WargameCore.currentPhase(__nativePreview.configuration(),__nativePreview.getSession().state).kind")
   if kind=='move':break
   assert kind in ('redeployment','combat'),kind
   page.locator('#mission-phase-action').click()
  else:raise AssertionError('Moscow movement phase not reached')
  order=page.evaluate("""()=>{const s=__nativePreview.getSession();for(const u of s.state.units){
    if(!u.position||WargameCore.unitSide(u)!==s.state.side)continue;
    const moves=WargameSession.legal(s,{type:'move',unitId:u.id});
    const dest=moves.find(m=>!s.state.units.some(v=>v.position?.x===m.x&&v.position?.y===m.y));
    if(dest)return {id:u.id,x:dest.x,y:dest.y};
   }return null;}""")
  assert order,'No legal opening movement fixture'
  before=snapshot('battle-for-moscow')
  counter=page.locator('[data-native-unit="'+order['id']+'"]')
  counter.locator('.counter-hit-area').hover()
  expect(counter).to_have_attribute('data-action-hover','available')
  # Verify real rendered geometry and computed styling, not only attributes.
  assert counter.evaluate("""el=>{
    const frame=el.querySelector('.counter-selection-frame');
    const original=frame?.previousElementSibling;
    if(!original||original.parentNode!==frame.parentNode)return false;
    const keys=['x','y','width','height','rx','ry','transform'];
    const a=original.getScreenCTM(),b=frame.getScreenCTM();
    return keys.every(k=>original.getAttribute(k)===frame.getAttribute(k))&&
      ['a','b','c','d','e','f'].every(k=>Math.abs(a[k]-b[k])<1e-7)&&
      getComputedStyle(frame).filter==='none'&&
      getComputedStyle(frame).stroke==='rgb(255, 255, 255)'&&
      getComputedStyle(frame).pointerEvents==='none'&&
      el.querySelectorAll('.counter-selection-frame').length===1;
  }"""), 'Hover outline differs from authored border'
  assert snapshot('battle-for-moscow')==before
  counter.locator('.counter-hit-area').click()
  expect(counter).to_have_attribute('aria-pressed','true')
  assert snapshot('battle-for-moscow')==before
  # Exercise actual counter selection in the mobile shell, not a fabricated context.
  page.set_viewport_size({'width':390,'height':844})
  page.evaluate("WargameResponsiveShell.setPreference('mobile')")
  context_strip=page.locator('.mobile-unit-context')
  expect(context_strip).to_be_visible()
  expect(context_strip).to_contain_text(order['id'])
  expect(context_strip).to_contain_text('Printed')
  expect(context_strip).to_contain_text('Hex')
  assert snapshot('battle-for-moscow')==before
  # Keyboard cancellation clears the actual selection, not merely the strip.
  page.keyboard.press('Escape')
  expect(context_strip).to_be_hidden()
  assert snapshot('battle-for-moscow')==before
  counter.locator('.counter-hit-area').click()
  expect(context_strip).to_contain_text(order['id'])
  assert snapshot('battle-for-moscow')==before
  page.set_viewport_size({'width':844,'height':390})
  expect(context_strip).to_be_visible()
  assert snapshot('battle-for-moscow')==before
  page.set_viewport_size({'width':1180,'height':820})
  page.evaluate("WargameResponsiveShell.setPreference('auto')")
  expect(context_strip).to_be_hidden()
  page.keyboard.press('Escape')
  counter.focus()
  assert counter.evaluate("""el=>[el,...el.querySelectorAll('*')].every(n=>{
    const s=getComputedStyle(n);return s.outlineStyle==='none'||parseFloat(s.outlineWidth)===0;
  })"""), 'Native outline remains on focused counter or descendant'
  page.keyboard.press('Enter')
  expect(counter).to_have_attribute('aria-pressed','true')
  expect(counter).to_be_focused()
  assert counter.evaluate("el=>getComputedStyle(el).outlineStyle==='none'")
  assert snapshot('battle-for-moscow')==before
  page.locator('[data-map-zoom="in"]').click()
  expect(counter).to_have_attribute('aria-pressed','true')
  page.keyboard.press('Escape')
  counter.locator('.counter-hit-area').click()
  expect(counter).to_have_attribute('aria-pressed','true')
  expect(page.locator('[data-movement-envelope]')).to_have_count(1)
  # The origin joins the visual envelope but is not a legal destination.
  origin=page.evaluate("""id=>{const u=__nativePreview.getSession().state.units.find(u=>u.id===id);
    return String(u.position.x+1).padStart(2,'0')+String(u.position.y+1).padStart(2,'0')}""",order['id'])
  expect(page.locator(f'[data-movement-fill="{origin}"]')).to_have_count(1)
  assert page.locator('[data-movement-fill]').count()==page.locator('.native-board-hit[tabindex="0"]').count()+1
  assert page.locator(f'[data-board-cell="{origin}"][tabindex="0"]').count()==0
  expect(page.locator('[data-movement-perimeter]')).to_have_attribute('vector-effect','non-scaling-stroke')
  destination=page.locator('.native-board-hit[tabindex="0"]').first
  destination.click()
  after=snapshot('battle-for-moscow')
  assert after!=before
  page.locator('#undo').click();assert snapshot('battle-for-moscow')['state']==before['state']
  page.locator('#redo').click();assert snapshot('battle-for-moscow')['state']==after['state']
  print('PASS Moscow real counter selection, keyboard, zoom, movement, Undo and Redo',flush=True)
 def verify_moscow_stacking_and_interrupt():
  id='battle-for-moscow'
  original=snapshot(id)
  # Start a fresh double-stack mission with a fixed seed through the existing UI.
  gear=page.locator('#mission-settings');gear.click()
  page.locator('#seed').fill('7')
  page.locator('#stacking-mode').select_option('double')
  page.locator('#settings-section details.settings-category').filter(has=page.locator('#new-game')).locator('summary').click()
  page.evaluate("window.__nativePreview ? __nativePreview.start() : HistoricalBrowserPreview.reset()")
  if gear.get_attribute('aria-pressed')=='true':gear.click()
  opening=snapshot(id)
  for _ in range(5):
   kind=page.evaluate("WargameCore.currentPhase(__nativePreview.configuration(),__nativePreview.getSession().state).kind")
   if kind=='move':break
   assert kind in ('redeployment','combat'),kind
   page.locator('#mission-phase-action').click()
  else:raise AssertionError('Moscow double-stack movement phase not reached')
  order=page.evaluate("""()=>{const s=__nativePreview.getSession();for(const u of s.state.units){
    if(!u.position||u.strength==='dead'||WargameCore.unitSide(u)!==s.state.side)continue;
    for(const m of WargameSession.legal(s,{type:'move',unitId:u.id})){
     const occupants=s.state.units.filter(v=>v.position?.x===m.x&&v.position?.y===m.y&&v.strength!=='dead');
     if(occupants.length===1&&occupants[0].id!==u.id&&WargameCore.unitSide(occupants[0])===s.state.side)return {id:u.id,other:occupants[0].id,x:m.x,y:m.y};
    }
   }return null;}""")
  assert order,'No legal occupied-hex move in source opening'
  before=snapshot(id)
  counter=lambda unit:page.locator('[data-native-unit="'+unit+'"]')
  counter(order['id']).locator('.counter-hit-area').click()
  counter(order['other']).locator('.counter-hit-area').click()
  expect(counter(order['other'])).to_have_attribute('aria-pressed','true')
  assert snapshot(id)==before,'Selecting occupied destination counter committed movement'
  counter(order['id']).locator('.counter-hit-area').click()
  # The highlighted hex is a separate keyboard-accessible destination.
  cell=page.evaluate("""o=>{const u=document.querySelector('[data-native-unit="'+o.other+'"]');const svg=u.closest('svg');const b=u.getBBox();const pt=new DOMPoint(b.x+b.width/2,b.y+b.height/2);return Array.from(svg.querySelectorAll('.native-board-hit[tabindex="0"]')).find(p=>p.isPointInFill(pt))?.dataset.boardCell}""",order)
  assert cell,'Occupied legal hex missing interactive destination'
  page.locator('[data-board-cell="'+cell+'"]').focus();page.keyboard.press('Enter')
  after=snapshot(id)
  occupants=[u for u in after['state']['units'] if u.get('position')=={'x':order['x'],'y':order['y']} and u['strength']!='dead']
  assert {u['id'] for u in occupants}=={order['id'],order['other']}
  # First click selects; repeated click exposes the adjacent lower counter.
  # The engine receipt and save must remain byte-for-byte equivalent.
  stack=page.locator(f'[data-native-unit="{order["id"]}"],[data-native-unit="{order["other"]}"]')
  expect(stack).to_have_count(2)
  top=stack.last.get_attribute('data-native-unit')
  lower=stack.first.get_attribute('data-native-unit')
  counter(top).locator('.counter-hit-area').click()
  expect(counter(top)).to_have_attribute('aria-pressed','true')
  assert stack.last.get_attribute('data-native-unit')==top
  counter(top).locator('.counter-hit-area').click()
  expect(page.locator('#message')).to_contain_text('Stack order swapped')
  assert stack.last.get_attribute('data-native-unit')==lower
  assert snapshot(id)==after
  page.locator('#undo').click();assert snapshot(id)['state']==before['state']
  # Exercise actual pointer movement and compare to the click transaction.
  source=counter(order['id']).locator('.counter-hit-area')
  target=counter(order['other']).locator('.counter-hit-area')
  source.scroll_into_view_if_needed();target.scroll_into_view_if_needed()
  a=source.bounding_box();b=target.bounding_box()
  ax,ay=a['x']+a['width']/2,a['y']+a['height']/2
  bx,by=b['x']+b['width']/2,b['y']+b['height']/2
  assert page.evaluate("""([x,y,id])=>document.elementFromPoint(x,y)?.closest('[data-native-unit]')?.dataset.nativeUnit===id""",[ax,ay,order['id']])
  page.mouse.move(ax,ay);page.mouse.down();page.mouse.move(bx,by,steps=8)
  expect(page.locator('[data-counter-drag-preview]')).to_be_visible()
  assert snapshot(id)['state']==before['state']
  assert page.evaluate("""([x,y,id])=>document.elementFromPoint(x,y)?.closest('[data-native-unit]')?.dataset.nativeUnit===id""",[bx,by,order['other']]), 'Drag preview intercepted destination hit test'
  page.mouse.up()
  expect(page.locator('[data-counter-drag-preview]')).to_have_count(0)
  assert snapshot(id)['state']==after['state'], page.locator('#message').inner_text()
  # Escape during a drag must leave the authoritative state untouched.
  page.locator('#undo').click();assert snapshot(id)['state']==before['state']
  source.scroll_into_view_if_needed();target.scroll_into_view_if_needed()
  a=source.bounding_box();b=target.bounding_box()
  page.mouse.move(a['x']+a['width']/2,a['y']+a['height']/2);page.mouse.down()
  page.mouse.move(b['x']+b['width']/2,b['y']+b['height']/2,steps=8)
  expect(page.locator('[data-counter-drag-preview]')).to_be_visible()
  page.keyboard.press('Escape');page.mouse.up()
  expect(page.locator('[data-counter-drag-preview]')).to_have_count(0)
  assert snapshot(id)['state']==before['state']
  print('PASS Moscow drag into occupied hex and Escape cancellation',flush=True)
  print('PASS Moscow occupied-hex double-stack selection, movement and Undo/Redo',flush=True)
  def restore(payload):
   page.locator('#load-game').set_input_files({'name':'restore.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
   expect(page.locator('#load-game')).to_have_value('')
   assert snapshot(id)==payload
  restore(opening)
  gear.click()
  page.locator('#native-ai-assignment').select_option('german')
  page.locator('#ai-strategy').select_option('objective')
  gear.click()
  profile=json.loads((Path(__file__).resolve().parents[1]/'games/battle-for-moscow/native-preview/ai-config-objective.json').read_text())
  expected=page.evaluate("p=>WargameSession.serialize(WargameNativeSessionAI.playSide(__nativePreview.getSession(),p).session)",profile)
  page.evaluate("""()=>{const initial=__nativePreview.getSession().history.length;const timer=setInterval(()=>{if(__nativePreview.getSession().history.length>initial&&document.getElementById('mission-phase-action').textContent==='Stop AI'){clearInterval(timer);document.getElementById('mission-phase-action').click();}},0);}""")
  page.locator('#native-ai-resume').click()
  page.wait_for_function('document.getElementById("message").textContent.includes("AI paused at a legal action boundary")',timeout=30000)
  paused=snapshot(id)
  assert paused['state']!=opening['state'] and paused['state']['side']=='german'
  assert paused['state']['pendingRoll'] is None
  page.wait_for_timeout(200);assert snapshot(id)==paused
  page.locator('#native-ai-resume').click()
  page.wait_for_function('__nativePreview.getSession().state.side==="soviet"',timeout=30000)
  # Player configuration is portable metadata, not an engine receipt.
  actual=snapshot(id);actual.pop('playerSession',None)
  assert actual==expected
  restore(original)
  print('PASS Moscow persistent Stop AI and exact resumed side journal',flush=True)
 def verify_moscow_pending():
  # Reuse source-legal double-stack fixtures on the actual HTTP origin.
  fixtures=json.loads(subprocess.check_output(['node',str(Path(__file__).resolve().parent/'b4m-double-stack-browser-fixture-v697.js')],text=True))
  page.set_viewport_size({'width':820,'height':1180})
  page.evaluate("WargameResponsiveShell.setPreference('mobile')")
  toggle=page.locator('#mission-sidebar-toggle')
  for outcome,fixture in fixtures.items():
   page.locator('#load-game').set_input_files({'name':'pending.json','mimeType':'application/json','buffer':json.dumps(fixture['pending']).encode()})
   expect(page.locator('#load-game')).to_have_value('')
   assert snapshot('battle-for-moscow')==fixture['pending']
   if toggle.get_attribute('aria-expanded')=='true':toggle.click()
   page.locator('#mission-phase-action').click()
   expect(toggle).to_have_attribute('aria-expanded','true')
   expect(page.locator('#choice-defender-loss')).to_be_visible()
   choices=fixture['choices']
   page.locator('#choice-defender-loss').select_option(choices['defenderLossId'])
   if outcome=='EX':page.locator('#choice-exchange').fill(','.join(choices['exchangeOrder']))
   for id,point in choices['retreats'].items():page.locator(f'[data-stack-retreat="{id}"]').select_option(f"{point['x']},{point['y']}")
   page.locator('#choice-advance').select_option('none')
   assert snapshot('battle-for-moscow')==fixture['pending']
   page.locator('#resolve-battle').click()
   assert snapshot('battle-for-moscow')==fixture['resolved']
   page.locator('#undo').click();assert snapshot('battle-for-moscow')==fixture['pending']
   page.locator('#redo').click();assert snapshot('battle-for-moscow')==fixture['resolved']
   print('PASS actual mobile double-stack consequence and exact Undo/Redo:',outcome,flush=True)
  if toggle.get_attribute('aria-expanded')=='true':toggle.click()
  page.set_viewport_size({'width':1180,'height':820})
  page.evaluate("WargameResponsiveShell.setPreference('auto')")
 def verify_historical_mandatory_orders(id):
  if id not in ('arduous','leningrad'):return
  original=snapshot(id)
  page.set_viewport_size({'width':820,'height':1180})
  page.evaluate("WargameResponsiveShell.setPreference('mobile')")
  toggle=page.locator('#mission-sidebar-toggle')
  snap=lambda:page.evaluate('HistoricalBrowserPreview.snapshot()')
  view=lambda:page.evaluate('HistoricalBrowserPreview.view()')
  choose=lambda a:page.evaluate('(a)=>HistoricalBrowserPreview.choose(a)',a)
  def close_panel():
   if toggle.get_attribute('aria-expanded')=='true':toggle.click()
  if id=='leningrad':
   close_panel()
   expect(page.locator('#mission-phase-action')).to_have_text('Support orders')
   page.locator('#mission-phase-action').click()
   # Production support window uses map targeting, not the older direct
   # strike button. Select the eligible air counter, then its highlighted
   # Fleet hex and the exact engine-authorized confirmation.
   action=next(a for a in view()['commands'] if a.get('action',{}).get('type')=='declare-fleet-attack')
   face=action['action']['faceId']
   air=page.locator('[data-support-face="'+face+'"]')
   expect(air).to_be_visible()
   air.click()
   fleet_hex=snap()['state']['supportMarkers']['balticFleet']['hex']
   target=page.locator('[data-support-target="'+fleet_hex+'"]')
   expect(target).to_be_visible()
   target.focus();page.keyboard.press('Enter')
   confirm=page.locator('[data-support-confirm]').filter(has_text='Naval air strike')
   expect(confirm).to_have_count(1)
   confirm.click()
   page.get_by_role('button',name='Hide Support window').click()
   assert snap()['combat']['pendingSeaFaceId']==face
   close_panel()
   page.locator('#mission-phase-action').click()
   expect(page.locator('#roll-panel')).to_be_visible()
   pending=snapshot(id)
   page.locator('#die').select_option('6')
   page.locator('#submit-die').click()
   assert snap()['state']['airUse']['1'][face]=='fleet'
   resolved=snapshot(id)
   page.locator('#undo').click();assert snapshot(id)==pending
   page.locator('#redo').click();assert snapshot(id)==resolved
   print('PASS hidden-panel Fleet commitment, die and exact Undo/Redo',flush=True)
  else:
   for _ in range(4):
    if snap()['phaseKind']=='special-movement':break
    if view().get('proposals'):
     # A real checked proposal is a presentation-only selection.
     before_selection=snapshot(id)
     page.evaluate("WargameResponsiveShell.openAt('battle-choices')")
     expect(toggle).to_have_attribute('aria-expanded','true')
     assert snapshot(id)==before_selection
     proposal=page.locator('#battle-proposals input[data-battle-key]').first
     expect(proposal).to_be_visible()
     battle=json.loads(proposal.get_attribute('data-battle-key'))
     attacker_hexes={snap()['state']['units'][u]['hex'] for u in battle['attackers']}
     proposal.check()
     for h in attacker_hexes:
      expect(page.locator(f'[data-combat-hex="{h}"][data-combat-role="attacker"]')).to_have_count(1)
     expect(page.locator(f'[data-combat-hex="{battle["defenderHex"]}"][data-combat-role="defender"]')).to_have_count(1)
     assert snapshot(id)==before_selection
     page.locator('#clear-battle-selection').click()
     expect(page.locator('[data-combat-role="attacker"]')).to_have_count(0)
     assert snapshot(id)==before_selection
     print('PASS historical combat proposal highlighting and read-only cancellation',flush=True)
     close_panel()
    a=next(x for x in view()['commands'] if x.get('action',{}).get('type') in ('finish-air-sea','commit-battles','finish-combat') and not x.get('action',{}).get('battles'))
    assert choose(a)
   assert snap()['phaseId']=='german-special-movement'
   for _ in range(5):
    counts={}
    for u in snap()['state']['units'].values():
     if u['owner']=='german' and not u.get('marker'):counts[u['hex']]=counts.get(u['hex'],0)+1
    moves=[a for a in view()['commands'] if a['type']=='declare-ground-move']
    a=next((a for a in moves if counts.get(a['request']['path'][-1],0)>=2),None)
    if a is None:a=next((a for a in moves if counts.get(a['request']['path'][-1],0)==1),None)
    assert a and choose(a) and choose({'type':'resolve-ground-move'})
    if view().get('stackPenalty'):break
   assert view().get('stackPenalty')==1
   close_panel()
   expect(page.locator('#mission-phase-action')).to_have_text('Stacking orders')
   page.locator('#mission-phase-action').click()
   expect(toggle).to_have_attribute('aria-expanded','true')
   page.get_by_role('button',name='End movement — remove 1 excess unit(s)',exact=True).click()
   assert snap()['stackingCleanup']
   close_panel()
   page.locator('#mission-phase-action').click()
   expect(toggle).to_have_attribute('aria-expanded','true')
   locked=snapshot(id);before_count=len(snap()['state']['units'])
   expect(page.locator('#actions button')).to_have_count(3)
   page.locator('#actions button').first.click()
   assert len(snap()['state']['units'])==before_count-1
   resolved=snapshot(id)
   page.locator('#undo').click();assert snapshot(id)==locked
   page.locator('#redo').click();assert snapshot(id)==resolved
   page.get_by_role('button',name='Complete phase after overstack removal',exact=True).click()
   assert snap()['phaseId']=='soviet-buildup'
   print('PASS hidden-panel stacking cleanup and exact Undo/Redo',flush=True)
  assert page.evaluate('(s)=>HistoricalBrowserPreview.restore(s)',original)
  assert snapshot(id)==original
  close_panel()
  page.set_viewport_size({'width':1180,'height':820})
  page.evaluate("WargameResponsiveShell.setPreference('auto')")
 def verify_optional_modes(id):
  native=id=='battle-for-moscow'
  before=snapshot(id)
  gear=page.locator('#mission-settings');gear.click()
  expect(page.locator('#victory-mode')).to_have_value('historical')
  page.locator('#victory-mode').select_option('graduated')
  page.locator('#advanced-crt').check()
  if native:page.locator('#stacking-mode').select_option('double')
  assert snapshot(id)==before,'Next-mission settings altered active game'
  # Faction assignments are immediate preferences; selecting them pauses automation.
  assignment=page.locator('#native-ai-assignment' if native else '#ai-assignment')
  for value in ('german','soviet','both','manual'):
   assignment.select_option(value)
   expect(assignment).to_have_value(value)
  gear.click()
  # Existing new-game control is retained in Settings maintenance.
  gear.click()
  page.locator('#settings-section details.settings-category').filter(has=page.locator('#new-game')).locator('summary').click()
  page.evaluate("window.__nativePreview ? __nativePreview.start() : HistoricalBrowserPreview.reset()")
  expect(page.locator('#graduated-score')).to_have_count(1)
  graded=snapshot(id);assert graded!=before
  if gear.get_attribute('aria-pressed')=='true':gear.click()
  leave('Save and return')
  resume_mission(id);ready(id)
  assert snapshot(id)==graded
  expect(page.locator('#graduated-score')).to_have_count(1)
  expect(page.locator('#victory-mode')).to_have_value('graduated')
  expect(page.locator('#advanced-crt')).to_be_checked()
  if native:expect(page.locator('#stacking-mode')).to_have_value('double')
  print('PASS actual optional-mode save/resume and faction settings:',id,flush=True)
 def verify_historical_terminal(id):
  fixtures=Path(__file__).resolve().parent/'fixtures/terminal-v694'
  for suffix in ('','-graduated'):
   path=fixtures/(id+suffix+'.json')
   if id=='leningrad':
    # Original pre-adjudication saves must be explicitly rejected, not rebound.
    before=snapshot(id)
    page.locator('#load').set_input_files(str(path))
    expect(page.locator('#load')).to_have_value('')
    expect(page.locator('#message')).to_contain_text('source configuration or rules version')
    assert snapshot(id)==before
    with tempfile.TemporaryDirectory() as tmp:
     updated=Path(tmp)/path.name
     subprocess.run(['node',str(Path(__file__).resolve().parent/'replay-terminal-journal-v694.js'),id,'standard',str(path),str(updated)],check=True,env={**os.environ,'LENINGRAD_TERMINAL_POLICY_REPLAY':'1','VICTORY_MODE':'graduated' if suffix else 'historical'})
     expected=json.loads(updated.read_text())
     page.locator('#load').set_input_files({'name':path.name,'mimeType':'application/json','buffer':json.dumps(expected).encode()})
   else:
    expected=json.loads(path.read_text())
    page.locator('#load').set_input_files(str(path))
   expect(page.locator('#load')).to_have_value('')
   assert snapshot(id)==expected,(id,suffix,page.locator('#message').inner_text())
   terminal=page.evaluate('HistoricalBrowserPreview.snapshot()')
   assert terminal['cursor']['complete']
   expect(page.locator('#campaign-result strong')).to_be_visible()
   expect(page.locator('#ai-step')).to_be_disabled()
   page.locator('#undo').click()
   assert not page.evaluate('HistoricalBrowserPreview.snapshot().cursor.complete')
   page.locator('#redo').click()
   assert snapshot(id)==expected
   leave('Save and return')
   resume_mission(id);ready(id)
   assert snapshot(id)==expected
   assert page.evaluate('HistoricalBrowserPreview.snapshot().cursor.complete')
   expect(page.locator('#redo')).to_be_disabled()
   print('PASS real-origin terminal restoration, history and IndexedDB:',id,suffix or 'historical',flush=True)
 def verify_live_campaign(id):
  launch_mission(id);ready(id)
  gear=page.locator('#mission-settings');gear.click()
  expect(page.locator('#victory-mode')).to_have_value('historical')
  expect(page.locator('#advanced-crt')).not_to_be_checked()
  assignment=page.locator('#ai-assignment')
  parity_expected=None;headless_report=None
  if args.operational_parity:
   # Run the existing Node controller on the same runner, using identical
   # browser policy defaults (including naval budgets and selection mode).
   # The authenticated opening is transferred through the ordinary restore API.
   with tempfile.TemporaryDirectory() as tmp:
    opening=Path(tmp)/'opening.json';final_path=Path(tmp)/'final.json';report=Path(tmp)/'report.json'
    cmd=['node',str(Path(__file__).resolve().parent/'historical-operational-qualification-v644.test.js'),id,'standard','7','5000','campaign','baseline','greedy','same','3','3']
    subprocess.run(cmd,check=True,timeout=600,env={**os.environ,'BROWSER_PARITY':'1','VICTORY_MODE':'historical','OPENING_SAVE_PATH':str(opening),'FINAL_SAVE_PATH':str(final_path),'AUDIT_PATH':str(report)})
    opening_save=json.loads(opening.read_text());parity_expected=json.loads(final_path.read_text());headless_report=json.loads(report.read_text())
   assert page.evaluate('(save)=>HistoricalBrowserPreview.restore(save)',opening_save),page.locator('#message').inner_text()
   assert snapshot(id)==opening_save,'Authenticated opening was not restored exactly'
   for key in ('ai-policy','ai-policy-soviet'):page.locator('#'+key).select_option('operational')
   for key in ('ai-difficulty','ai-difficulty-soviet'):page.locator('#'+key).select_option('3')
   assignment.select_option('both');gear.click()
  else:
   actor=page.evaluate('HistoricalBrowserPreview.snapshot().actor')
   opponent='soviet' if actor=='german' else 'german'
   assignment.select_option(opponent);gear.click()
   # A human-owned opening must not be consumed by the automatic controller.
   before=page.evaluate('HistoricalBrowserPreview.snapshot().actionCount')
   page.locator('#ai-resume').click()
   expect(page.locator('#ai-ownership-status')).to_have_text('Human controls current side')
   assert page.evaluate('HistoricalBrowserPreview.snapshot().actionCount')==before
   page.locator('#ai-resume').click()
   gear.click();assignment.select_option(actor);gear.click()
   page.locator('#ai-resume').click()
   page.wait_for_function("HistoricalBrowserPreview.snapshot().actor!=="+json.dumps(actor)+" && document.getElementById('ai-stop').hidden",timeout=180000)
   expect(page.locator('#ai-ownership-status')).to_have_text('Human controls current side')
   assert page.evaluate('HistoricalBrowserPreview.snapshot().actionCount')>before
   gear.click();assignment.select_option('both');gear.click()
  verify_snapshot_isolation()
  baseline=page.evaluate('HistoricalBrowserPreview.performanceStats()')
  started=time.monotonic()
  page.locator('#ai-resume').click()
  # Sample actual committed progress, not speculative actions or fixed sleeps.
  try:
   while True:
    info=page.evaluate("""()=>{const s=HistoricalBrowserPreview.snapshot();return {turn:s.cursor.turn,phase:s.phaseId,actor:s.actor,actions:s.actionCount,complete:s.cursor.complete,ownership:document.getElementById('ai-ownership-status').textContent,message:document.getElementById('message').textContent,running:!document.getElementById('ai-stop').hidden,timing:HistoricalBrowserPreview.performanceStats()}}""")
    print('LIVE',id,round(time.monotonic()-started,2),json.dumps(info),flush=True)
    if info['complete'] or (not info['running'] and info['message'].startswith('AI stopped:')):break
    assert info['timing'].get('humanView',{}).get('count',0)==baseline.get('humanView',{}).get('count',0), 'Human catalogue rebuilt during AI/AI'
    if time.monotonic()-started>=600:raise AssertionError('Campaign timed out: '+json.dumps(info))
    page.wait_for_timeout(1000 if args.operational_parity else 5000)
  finally:
   if args.evidence_dir:
    (args.evidence_dir/f'{id}-performance.json').write_text(json.dumps(page.evaluate('HistoricalBrowserPreview.performanceStats()'),indent=2))
  print('LIVE elapsed seconds',id,round(time.monotonic()-started,2),flush=True)
  verify_snapshot_isolation()
  terminal=page.evaluate('HistoricalBrowserPreview.snapshot()')
  assert terminal['cursor']['complete'],page.locator('#message').inner_text()
  expect(page.locator('#ai-resume')).to_be_disabled()
  expect(page.locator('#campaign-result strong')).to_be_visible()
  final=snapshot(id)
  if args.operational_parity:
   # Portable player metadata differs from Node; compare the authenticated
   # campaign envelope including every receipt, opening and final state hash.
   actual=final['campaign']
   elapsed=time.monotonic()-started
   result={'scenario':id,'seed':7,'difficulty':3,'browserSeconds':elapsed,'headlessSeconds':headless_report['computeElapsedMs']/1000,'actions':terminal['actionCount'],'exactCampaign':actual==parity_expected,'campaignDigest':hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest(),'headlessCpuMs':headless_report.get('computeCpuMs'),'heapStartBytes':headless_report.get('heapStartBytes'),'heapEndBytes':headless_report.get('heapEndBytes'),'terminal':terminal['terminal']}
   if args.evidence_dir:
    (args.evidence_dir/f'{id}-operational-parity.json').write_text(json.dumps(result,indent=2))
   print('OPERATIONAL PARITY',json.dumps(result),flush=True)
   assert actual['bindings']==parity_expected['bindings'],'Opening/configuration binding differs'
   if actual['journal']!=parity_expected['journal']:
    first=next((i for i,(x,y) in enumerate(zip(actual['journal'],parity_expected['journal'])) if x!=y),min(len(actual['journal']),len(parity_expected['journal'])))
    raise AssertionError(f'First differing receipt: {first}; journal lengths: {len(actual["journal"])} / {len(parity_expected["journal"])}')
   assert actual==parity_expected,'Campaign envelope differs'
   assert terminal['terminal']==headless_report['terminal']
   assert info['timing'].get('boardSave',{}).get('count',0)==0
  if args.evidence_dir:page.screenshot(path=str(args.evidence_dir/f'{id}-live-terminal.png'),full_page=True)
  leave('Save and return');resume_mission(id);ready(id)
  assert snapshot(id)==final
  assert page.evaluate('HistoricalBrowserPreview.snapshot().cursor.complete')
  print('PASS full live browser campaign:',id,terminal['actionCount'],terminal['terminal'],flush=True)
  leave('Discard unsaved progress')
 def leave(label):
  menu();page.get_by_role('button',name='Exit Game',exact=True).click();page.get_by_role('dialog',name='Leave mission').get_by_role('button',name=label,exact=True).click();selector()
 selector()
 if not args.live_scenario:
  # Isolated fault injection; normal real-origin acceptance below is unchanged.
  from urllib.parse import urljoin
  target=card('arduous').locator('a:not([data-resume])')
  mission_url=urljoin(page.url,target.get_attribute('href'))
  probe=context.new_page()
  probe.emulate_media(reduced_motion='reduce')
  held=[]
  def delay_config(route):
   held.append(route)
  pattern='**/games/arduous/native-preview/config.json'
  probe.route(pattern,delay_config)
  probe.goto(mission_url,wait_until='domcontentloaded')
  expect(probe.locator('#mission-loading')).to_be_visible()
  expect(probe.locator('#mission-loading')).to_have_attribute('data-state','loading')
  expect(probe.locator('[data-loading-status]')).to_contain_text('configuration')
  assert probe.evaluate("document.querySelector('main').inert")
  assert probe.locator('.mission-loading-spinner').evaluate("(el)=>getComputedStyle(el).animationName")=='none'
  until=time.monotonic()+10
  while not held and time.monotonic()<until:probe.wait_for_timeout(50)
  assert len(held)==1
  if args.evidence_dir:
   probe.screenshot(path=str(args.evidence_dir/'arduous-loading-desktop.png'))
   probe.set_viewport_size({'width':820,'height':1180})
   probe.screenshot(path=str(args.evidence_dir/'arduous-loading-tablet.png'))
  # Exercise native-style diagnostics while startup is actually blocked.
  # A subsequent real resource failure must still reach the error boundary.
  probe.evaluate("""()=>{for(const message of [
   'ResizeObserver loop completed with undelivered notifications.',
   'ResizeObserver loop limit exceeded'
  ])window.dispatchEvent(new ErrorEvent('error',{message}));}""")
  expect(probe.locator('#mission-loading')).to_have_attribute('data-state','loading')
  held[0].abort('failed')
  expect(probe.locator('#mission-loading')).to_have_attribute('data-state','error')
  expect(probe.get_by_role('button',name='Retry loading')).to_be_visible()
  expect(probe.get_by_role('link',name='Choose mission',exact=True)).to_be_visible()
  assert probe.evaluate("document.querySelector('main').inert")
  if args.evidence_dir:probe.screenshot(path=str(args.evidence_dir/'arduous-loading-error.png'))
  probe.unroute(pattern,delay_config)
  probe.get_by_role('button',name='Retry loading').click()
  expect(probe.locator('#mission-loading')).to_have_attribute('data-state','ready',timeout=60000)
  expect(probe.locator('#mission-loading')).to_be_hidden()
  assert probe.evaluate("!document.querySelector('main').inert")
  # A genuine exception with identical wording is not a native diagnostic.
  probe.route(pattern,delay_config)
  probe.reload(wait_until='domcontentloaded')
  expect(probe.locator('#mission-loading')).to_have_attribute('data-state','loading')
  probe.evaluate("""()=>{const message='ResizeObserver loop completed with undelivered notifications.';
   window.dispatchEvent(new ErrorEvent('error',{message,error:new Error(message)}));}""")
  expect(probe.locator('#mission-loading')).to_have_attribute('data-state','error')
  probe.close()
  print('PASS delayed startup, recoverable resize diagnostics, genuine errors, resource failure and retry',flush=True)
 if args.live_scenario:
  verify_live_campaign(args.live_scenario)
  assert not errors,errors
  browser.close()
  raise SystemExit(0)
 # A real wizard-launched manual Moscow setup must present source counter art.
 launch_mission('battle-for-moscow','manual');ready('battle-for-moscow')
 expect(page.locator('.deployment-pool-group').first).to_contain_text('To deploy')
 tray=page.locator('#unit-selection [data-deployment-unit]')
 assert tray.count()>0
 assert tray.count()==page.locator('#unit-selection .official-counter').count()
 candidate=page.evaluate("""()=>{const s=__nativePreview.getSession();for(const u of s.state.units){
  if(u.position)continue;const moves=WargameSession.legal(s,{type:'setup-place',unitId:u.id});
  if(moves.length)return {id:u.id,x:moves[0].x,y:moves[0].y};
 }return null;}""")
 assert candidate,'No manual deployment fixture'
 button=page.locator('[data-deployment-unit="'+candidate['id']+'"]')
 expect(button).to_contain_text('Unplaced')
 expect(button.locator('svg .official-counter')).to_be_visible()
 before=snapshot('battle-for-moscow')
 button.click()
 expect(button).to_have_attribute('aria-pressed','true')
 assert snapshot('battle-for-moscow')==before
 dest=page.locator('.native-board-hit[tabindex="0"]').first
 button.scroll_into_view_if_needed();dest.scroll_into_view_if_needed()
 a=button.locator('svg').bounding_box();b=dest.bounding_box()
 assert a and b
 page.mouse.move(a['x']+a['width']/2,a['y']+a['height']/2);page.mouse.down()
 page.mouse.move(b['x']+b['width']/2,b['y']+b['height']/2,steps=10);page.mouse.up()
 expect(button).to_contain_text('Hex')
 expect(button.locator('svg .official-counter')).to_be_visible()
 placed=snapshot('battle-for-moscow')
 undo=page.locator('#deployment-undo');redo=page.locator('#deployment-redo')
 expect(undo).to_be_enabled();expect(redo).to_be_disabled()
 undo.click()
 expect(button).to_contain_text('Unplaced')
 assert snapshot('battle-for-moscow')==before
 expect(undo).to_be_disabled();expect(redo).to_be_enabled()
 redo.click()
 expect(button).to_contain_text('Hex')
 assert snapshot('battle-for-moscow')==placed
 expect(undo).to_be_enabled();expect(redo).to_be_disabled()
 button.click()
 assert snapshot('battle-for-moscow')==placed
 expect(button).to_have_attribute('aria-pressed','true')
 assert button.evaluate("""el=>{const g=el.closest('.deployment-on-map');const shadow=el.querySelector('rect[style*="stroke-width:5;"][style*="stroke-opacity:0.25"]');return !!g&&getComputedStyle(el).borderTopWidth==='0px'&&!!shadow&&getComputedStyle(shadow).display==='none';}""")
 source=page.locator('[data-native-unit="'+candidate['id']+'"] .counter-hit-area')
 # Pick an empty legal destination distinct from the current counter.
 # Find a visible legal hit not covered by the selected counter.
 target_index=page.evaluate("""id=>{const src=document.querySelector('[data-native-unit="'+id+'"] .counter-hit-area').getBoundingClientRect();return [...document.querySelectorAll('.native-board-hit[tabindex="0"]')].findIndex(n=>{const r=n.getBoundingClientRect();return Math.hypot(r.x+r.width/2-src.x-src.width/2,r.y+r.height/2-src.y-src.height/2)>src.width;});}""",candidate['id'])
 assert target_index>=0
 dest=page.locator('.native-board-hit[tabindex="0"]').nth(target_index)
 source.scroll_into_view_if_needed();dest.scroll_into_view_if_needed()
 a=source.bounding_box();b=dest.bounding_box()
 page.mouse.move(a['x']+a['width']/2,a['y']+a['height']/2);page.mouse.down()
 page.mouse.move(b['x']+b['width']/2,b['y']+b['height']/2,steps=10);page.mouse.up()
 assert snapshot('battle-for-moscow')!=placed
 undo.click();assert snapshot('battle-for-moscow')==placed
 leave('Discard unsaved progress')
 print('PASS native manual deployment official tray, drag placement, reposition, undo and redo',flush=True)
 for id in missions:
  resume_modal();expect(card(id).locator('[data-status]')).to_have_text('No local save')
  launch_mission(id);ready(id);before=snapshot(id)
  if args.evidence_dir:
   page.screenshot(path=str(args.evidence_dir/f'{id}-desktop.png'),full_page=True)
  verify_shell(id);assert snapshot(id)==before
  verify_mobile_map(id);assert snapshot(id)==before
  verify_touch_navigation(id);assert snapshot(id)==before
  # Exercise the shared transport in the actual browser, independent of menu placement.
  with page.expect_download() as export:
   page.evaluate("id=>document.getElementById(id==='battle-for-moscow'?'save-game':'save').click()",id)
  exported=export.value
  if id=='battle-for-moscow':assert exported.suggested_filename==f'native-{id}-turn-{before["state"]["turn"]}.json'
  else:assert exported.suggested_filename in ('historical-deployment-save.json','historical-candidate-save.json')
  assert json.loads(Path(exported.path()).read_text())==before
  verify_reference(id)
  verify_tooltip_tracking(id)
  # Cancellation must not mutate or navigate, and must release the controls.
  menu()
  page.once('dialog',lambda d:d.dismiss())
  page.get_by_role('button',name='Abandon Mission',exact=True).click()
  expect(page.get_by_role('button',name='Save Mission',exact=True)).to_be_enabled()
  assert snapshot(id)==before
  assert not page.evaluate("(id)=>WargameMissionStorage.defaultStore().exists(id)",id)
  menu();page.get_by_role('button',name='Exit Game',exact=True).click()
  dialog=page.get_by_role('dialog',name='Leave mission')
  dialog.get_by_role('button',name='Cancel',exact=True).click()
  expect(dialog).to_be_hidden()
  assert snapshot(id)==before
  leave('Save and return');resume_modal();expect(card(id).locator('[data-resume]')).to_be_visible()
  # An actual successful new save should not be stored in the legacy quota-limited key.
  assert page.evaluate('(id)=>localStorage.getItem(WargameMissionStorage.key(id))===null',id)
  resume_mission(id);ready(id);assert snapshot(id)==before
  menu();page.once('dialog',lambda d:d.dismiss())
  page.get_by_role('button',name='Resume Mission',exact=True).click()
  expect(page.get_by_role('button',name='Resume Mission',exact=True)).to_be_enabled()
  assert snapshot(id)==before
  assert page.evaluate("(id)=>WargameMissionStorage.defaultStore().exists(id)",id)
  page.locator('#mission-menu-toggle').click()
  if id=='battle-for-moscow':
   verify_moscow_orders()
   verify_moscow_stacking_and_interrupt()
   verify_moscow_pending()
  else:verify_historical_mandatory_orders(id)
  leave('Discard unsaved progress');resume_modal();expect(card(id).locator('[data-resume]')).to_be_visible()
  resume_mission(id);ready(id)
  verify_optional_modes(id)
  if id!='battle-for-moscow':verify_historical_terminal(id)
  leave('Discard unsaved progress')
  print('PASS real-origin save, selector, resume and preservation:',id,flush=True)
 if args.terminal_save:
  path=args.terminal_save.resolve();expected=json.loads(path.read_text());assert expected['state']['over']
  resume_mission('battle-for-moscow');ready('battle-for-moscow')
  page.locator('#load-game').set_input_files(str(path));expect(page.locator('#load-game')).to_have_value('');expect(page.locator('#phase-status')).to_contain_text('Game finished')
  assert snapshot('battle-for-moscow')==expected
  leave('Save and return');resume_modal();expect(card('battle-for-moscow').locator('[data-resume]')).to_be_visible()
  resume_mission('battle-for-moscow');ready('battle-for-moscow');assert snapshot('battle-for-moscow')==expected
  leave('Discard unsaved progress');print('PASS actual real-origin Moscow terminal mission and exact restoration',flush=True)
 resume_mission('battle-for-moscow');ready('battle-for-moscow');menu();page.once('dialog',lambda d:d.accept());page.get_by_role('button',name='Abandon Mission',exact=True).click();selector()
 resume_modal();expect(card('battle-for-moscow').locator('[data-status]')).to_have_text('No local save')
 for id in missions[1:]:resume_modal();expect(card(id).locator('[data-resume]')).to_be_visible()
 assert not errors,errors
 print('PASS confirmed abandonment is mission-scoped; four other real-origin saves preserved')
 browser.close()
