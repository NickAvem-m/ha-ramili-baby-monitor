/* Run via node tests/matrix_browser.cjs [--dark] [--en] [--legacy] [--fold] [--timers] [--cameras] [--overview]. Intercepts ALL browser requests.
 * No real Home Assistant, web server, storage or phone contacts. */
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const dir=path.resolve(__dirname,'../custom_components/ramili_talk');
const origin='http://127.0.0.1:32251';
const legacy=process.argv.includes('--legacy');
const dark=process.argv.includes('--dark');
const fold=process.argv.includes('--fold');
const timers=process.argv.includes('--timers');
const overviewTest=process.argv.includes('--overview');
const cameraTest=process.argv.includes('--cameras');
const locale=process.argv.includes('--en')?'en':'ru';

async function install({locale,dark,oldTimers,legacy,cameraTest}){
  window.errors=[]; window.trace=[];
  function fail(problem){ errors.push(problem);throw Error(problem) }
  function step(msg) {trace.push(msg)}
  const labels=['Alpha',cameraTest?'iPhone':'Beta'];
  const names=locale==='en'?['Nursery','Portable']:['Детская','Переносная'];
  const cameras=['RV100','VRC400'].map((model,i)=>({model,label:names[i],actions:['motion'],snapshots:['motion'],blocked:{},
    buttons:{motion:i?['camera','light']:['camera','light','pause']}}));
  const detectors={};
  const panel=Object.fromEntries(cameras.map(({model,label})=>{
    const camera={camera:'camera.'+model.toLowerCase(),name:label};
    for(const [name,domain,state] of [['nightlight','light','off'],['volume','number','6'],['privacy','switch','off'],
        ...(model==='VRC400'?[['threshold','number','20'],['battery','sensor','74']]:[])]){
      const entity_id=domain+'.'+model.toLowerCase()+'_'+name;
      camera[name]=entity_id;
      detectors[entity_id]={entity_id,state,attributes:{min:0,max:100,step:1}};
    }
    detectors[camera.camera]={entity_id:camera.camera,state:'streaming',attributes:{}};
    for(const key of ['motion','crying','sound']){
      const entity_id='switch.'+model.toLowerCase()+'_'+key;
      camera[key]=entity_id;
      detectors[entity_id]={entity_id,state:'on',attributes:{}};
    }
    return [model,camera];
  }));
  const kinds=['ring','cry','motion','sound','battery','critical','connectivity','climate'];
  const phones=labels.map((label,i)=>({
    label, android:true, eligible:true,pause_until:0, blocked:{},
    modes:{ring:2,cry:2,motion:1,sound:i?0:1,battery:1,critical:2,connectivity:1,climate:1}
  }));
  if(cameraTest){
    phones[0].platform='android';
    Object.assign(phones[1],{android:false,platform:'ios'});
    Object.assign(phones[1].modes,{ring:1,cry:1,critical:1});
  }
  const matrix=window.model={
    revision:'a'.repeat(32),phones,cameras,
    enabled:Object.fromEntries(kinds.map(k=>[k,true])),
    night:{active:false,enabled:false,start:'22:00',end:'07:00'},
    mode:'Все',options:['Выключено','Только дома','Все',...labels.map(name=>'Только '+name)],entity:'select.ramili'
  };
  function current(){
    const mode=matrix.options.indexOf(matrix.mode);
    phones.forEach((p,i)=>{
      // Only the first owner is at home in this fixture.
      p.eligible=mode===2||(mode===1&&i===0)||mode===3+i;
      for(const k of kinds){
        p.blocked[k]=!p.modes[k]?'disabled':!p.eligible?(mode===1?'home':'mode'):
          p.pause_until>Date.now()/1000&&['motion','sound'].includes(k)?'pause':null;
      }
    });
    return structuredClone(matrix);
  }
  function matrixSet({index,kind,value,revision}){
    if(revision!==matrix.revision)fail('Stale revision in matrix_set');
    if(!Number.isInteger(index)||!phones[index])fail('Unknown phone');
    const p=phones[index];
    if(kind==='recipients'){
      if(index!==0||!Number.isInteger(value)||!matrix.options[value])fail('Invalid recipient mode');
      ha.states[matrix.entity].state=matrix.mode=matrix.options[value];
    }
    else if(kind==='pause'&&[0,15,30,60].includes(value))p.pause_until=value?Math.max(p.pause_until,Math.floor(Date.now()/1000)+value*60):0;
    else if(kinds.includes(kind)&&[0,1,2].includes(value))p.modes[kind]=value;
    else fail('Unexpected matrix_set command');
    matrix.revision=trace.length.toString(16).padStart(32,'0');
    return current();
  }
  let id=0;
  const menu=(step_id,menu_options,description_placeholders={})=>({type:'menu',step_id,menu_options,description_placeholders,flow_id:'mock'+id});
  const form=(step_id,data_schema)=>({type:'form',flow_id:'mock'+id,step_id,errors:{},last_step:true,data_schema});
  function eventForm(kind){
    const voice=phones.some(p=>p.modes[kind]===2)?'music_stream':'off';
    const list=(name,options,value,extra={})=>({name,selector:{select:{options,...extra}},description:{suggested_value:value}});
    const refs=labels.map((label,i)=>({value:'demo'+i,label}));
    const camids=cameras.map(({model:value,label})=>({label,value}));
    return form('event_'+kind,[
      {name:'enabled',type:'boolean',default:true},
      list('phones',refs,refs.filter((_,i)=>phones[i].modes[kind]).map(r=>r.value),{multiple:true}),
      list('event_cameras',camids,camids.map(c=>c.value),{multiple:true}),
      list('channel',['Ramili','alarm_stream'],'Ramili',{custom_value:true}),
      list('importance',[{value:'auto',label:locale==='en'?'Automatic':'Автоматически'},{value:'high',label:locale==='en'?'High':'Высокая'}],'auto'),
      list('voice',['off','music_stream','alarm_stream'],voice),
      list('ios_level',[{value:'auto',label:locale==='en'?'Automatic':'Автоматически'},{value:'active',label:locale==='en'?'Active':'Обычное'}],'auto'),
      list('ios_sound',['default','none'],'default',{custom_value:true}),
      {name:'night',type:'boolean',default:true},
      {name:'repeat',selector:{number:{min:0,max:3600,step:1,mode:'box'}},default:5},
      list('snapshots',camids,camids.map(c=>c.value),{multiple:true}),
      ...(legacy?[list('actions',camids,camids.map(c=>c.value),{multiple:true})]:
        ['camera','light','pause'].map(key=>list('button_'+key,camids,
          cameras.filter(c=>c.buttons[kind]?.includes(key)).map(c=>c.model),{multiple:true}))),
      list('navigation',['save','back'],'save')
    ]);
  }
  const root=()=>menu('init',['monitor','notifications','readiness']);
  let camera,screen;
  const nav=(...options)=>({name:'navigation',selector:{select:{options}}});
  const minutes=(name,value)=>({name,required:true,default:value,
    selector:{number:{min:0,max:720,step:1,mode:'box',unit_of_measurement:'min'}}});
  const setup=()=>menu('monitor_setup',['monitor_status','monitor_climate','monitor_timers','monitor','init'],{camera,status:''});
  const checks=()=>menu('readiness',['routing','test_notification','test_voice','init'],{report:'**RV100** · OK'});
  const assignments=()=>menu('camera_list',['add_camera','edit_camera','remove_camera','save_cameras'],{pending:'0',cameras:names.join(', '),notice:''});
  const notifications=()=>menu('notifications',['phones','phone','by_event','appearance','quiet','events','android','ios','voice','init']);
  const byEvent=()=>menu('by_event',[...kinds.map(k=>'event_'+k),'notifications','init'],Object.fromEntries(kinds.map(k=>['summary_'+k,'Телефонов · 2'])));
  const ha=window.hass={
    language:locale,locale:{language:locale},config:{language:locale,time_zone:'Europe/Moscow'},
    user:{id:'demo-user',is_admin:true},themes:{darkMode:dark},connection:Object.assign(new EventTarget(),{connected:true}),
    states:{...detectors,[matrix.entity]:{entity_id:matrix.entity,state:matrix.mode,attributes:{options:matrix.options,settings_revision:'mock'}}},
    async callWS(msg){
      step(msg);
      switch(msg.type){
        case 'ramili_talk/settings': return {entry_id:'demo-entry',eligible:['demo0','demo1'],mode:matrix.mode};
        case 'ramili_talk/panel': return {notifications:matrix.entity,...panel};
        case 'ramili_talk/matrix': return current();
        case 'ramili_talk/matrix_set': return matrixSet(msg);
        case 'ramili_talk/event_log': return {events:Array.from({length:24},(_,i)=>({
          time:'16:'+String(59-i).padStart(2,'0'),name:cameras[i%2].label,
          label:locale==='en'?'Motion detected':'Обнаружено движение'
        }))};
        default:fail('Unexpected websocket request '+msg.type);
      }
    },
    async callService(...args){fail('Unexpected service '+args.slice(0,2))},
    async callApi(method,url,payload={}){
      const route=url.split('?')[0];
      step({method,route,payload});
      if(route.startsWith('config/config_entries/flow')){
        if(method==='DELETE')return {};
        if(route.endsWith('/flow')&&payload.handler==='ramili_talk'){id++;return assignments()}
        fail('Unexpected reconfigure action');
      }
      if(!route.startsWith('config/config_entries/options/flow'))fail('Unexpected API '+route);
      if(method==='DELETE')return {};
      if(method!=='POST')fail('Unexpected API method '+method);
      if(route.endsWith('/flow')){id++;return root()}
      if(payload.navigation==='back')return ['test_notification','test_voice'].includes(screen)?checks():byEvent();
      const next=payload.next_step_id;
      if(next==='init')return root();
      if(next==='readiness')return checks();
      if(next==='routing')return menu('routing',['readiness','init'],{report:'**Demo** · OK'});
      if(next==='test_notification'||next==='test_voice'){
        screen=next;
        return form(next,[{name:'confirm',type:'boolean',default:false},nav('send','back','home')]);
      }
      if(['events','android','ios','voice','appearance','quiet','phones'].includes(next)){
        screen=next;
        return form(next,[nav('save','back','home')]);
      }
      if(next==='phone')return {...form('phone',[
        {name:'phone',selector:{select:{options:[{value:'demo1',label:phones[1].label+' · notify.demo1'}]}}},
        nav('next','back','home')]),last_step:false};
      if(payload.phone==='demo1'&&payload.navigation==='next')return {
        ...form('phone_rules',[nav('save','back','home')]),description_placeholders:{phone:labels[1],pause:'0'}};
      if(next==='monitor'){
        if(cameras.length===1){
          camera=cameras[0].label;
          return setup();
        }
        return {...form(next,[
        {name:'slot',required:true,default:cameras[0].model,selector:{select:{options:
          cameras.map(({model:value,label})=>({value,label:label+' · '+value}))}}},
        nav('next','back','home')
      ]),last_step:false};
      }
      if(payload.slot&&payload.navigation==='next'){
        camera=cameras.find(c=>c.model===payload.slot).label;
        return setup();
      }
      if(next==='monitor_timers')return {...form(next,[
        minutes('nightlight',30),...(oldTimers?[minutes('fade',5)]:[]),
        minutes('lullaby',15),nav('save','back','home')
      ]),description_placeholders:{camera}};
      if(['monitor_status','monitor_climate'].includes(next))return {...form(next,[nav('save','back','home')]),description_placeholders:{camera}};
      if(payload.navigation==='save'&&'nightlight' in payload)return setup();
      if(payload.navigation==='save'&&'snapshots' in payload)return 'phones' in payload?byEvent():notifications();
      if(next==='notifications')return notifications();
      if(next==='by_event')return byEvent();
      if(next?.startsWith('event_'))return eventForm(next.substring(6));
      fail('Unexpected options form payload '+JSON.stringify(payload));
    }
  };
  if(cameraTest){
    for(const tag of ['ramili-talk-volume','ramili-talk'])customElements.define(tag,class extends HTMLElement{
      setConfig({model,camera}){
        if(!camera)fail('Missing bound camera');
        this.textContent=model;
      }
    });
    let callback;
    ha.connection.subscribeMessage=async(fn,msg)=>{
      if(msg.type!=='ramili_talk/subscribe_video')fail('Unexpected subscription');
      callback=fn;
      return ()=>{callback=null};
    };
    const healthy=panel.RV100;
    window.disableVideo=disabled=>{
      panel.RV100=disabled?{name:'<b>Demo</b>',video_disabled:true}:healthy;
      callback?.();
      return !!callback;
    };
  }
  const Settings=await import('/ramili_talk/settings.js?v=0.11.1&ui=abc123');
  window.launch=()=>Settings.openSettings(ha);
  await window.launch();
}

async function smoke(browser,width){
  const height=timers?560:({360:800,790:960,1030:745})[width]||870;
  const context=await browser.newContext({viewport:{width,height},deviceScaleFactor:timers||(cameraTest||overviewTest)&&width===390?2:1,locale:locale==='en'?'en-US':'ru-RU',
    timezoneId:'Europe/Moscow',colorScheme:dark?'dark':'light',isMobile:true,hasTouch:true,offline:true,serviceWorkers:'block'});
  const page=await context.newPage();
  const errors=[];
  page.on('pageerror',error=>errors.push(String(error)));
  page.setDefaultTimeout(3600);
  await context.route('**/*',async route=>{
    const u=new URL(route.request().url());
    if(u.origin===origin&&u.pathname==='/')return route.fulfill({contentType:'text/html',body:'<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,"><body style="margin:0;background:#e7e8ee;font-family:Arial,sans-serif"></body>'});
    if(legacy&&u.origin===origin&&u.pathname==='/ramili_talk/matrix.js') return route.fulfill({status:404,body:'Unavailable'});
    if(u.origin===origin&&u.pathname.startsWith('/ramili_talk/')){
      if(u.searchParams.get('ui')!=='abc123')errors.push('Missing UI revision: '+u.pathname);
      const name=path.resolve(dir,decodeURIComponent(u.pathname.slice('/ramili_talk/'.length)));
      const mime={'.js':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.woff2':'font/woff2'}[path.extname(name)];
      if(name.startsWith(dir+'/')&&mime&&fs.existsSync(name))return route.fulfill({path:name,contentType:mime});
    }
    errors.push('Blocked '+u.href);
    return route.abort();
  });
  const $=s=>page.locator(s+':visible').first();
  const by=action=>$('[data-do="'+action+'"]');
  const tap=async loc=>{await loc.tap(); await page.waitForTimeout(180)};
  const act=async action=>tap(by(action));
  const outer=page.locator('ramili-settings dialog.main[open]');
  let baseline;
  const checkLayout=async name=>{
    const layout=await outer.evaluate(dialog=>{
      const editor=dialog.getRootNode().host;
      const dashboard=editor.dashboard;
      const overview=dashboard&&!dashboard.host.hidden;
      const inner=overview&&dashboard.dialog.open?dashboard.dialog:null;
      const box=el=>{
        const {x,y,width,height}=el.getBoundingClientRect();
        return {x,y,width,height};
      };
      // The recipient matrix may intentionally scroll horizontally with many phones.
      // Its *container* and the rest of the window must still fit the viewport.
      const scope='main,.card,.panel,.body,.sheethead,form,.foot,.nav,#bar,#shell';
      const panels=[dialog,...dialog.querySelectorAll(scope)];
      if(overview)panels.push(dashboard.host,...dashboard.root.querySelectorAll(scope));
      if(inner)panels.push(inner);
      const overflow=panels.filter(el=>el.clientWidth>0&&el.scrollWidth>el.clientWidth+2)
        .map(el=>[el.id||el.className||el.localName,el.scrollWidth,el.clientWidth]);
      const themes=[dialog];
      if(overview)themes.push(dashboard.host);
      if(inner)themes.push(inner);
      return {frame:box(dialog),sheet:inner&&box(inner),overflow,
        schemes:themes.map(el=>getComputedStyle(el).colorScheme)};
    });
    const msg=width+'px '+name;
    const {frame,sheet}=layout;
    assert.deepEqual(layout.overflow,[],msg+' horizontal overflow '+JSON.stringify(layout.overflow));
    assert.ok(layout.schemes.every(s=>s===(dark?'dark':'light')),msg+' theme '+layout.schemes);
    for(const rect of [frame,sheet].filter(Boolean)){
      assert.ok(rect.x>=-1&&rect.y>=-1&&rect.x+rect.width<=width+1&&rect.y+rect.height<=height+1,
        msg+' outside viewport '+JSON.stringify(rect));
    }
    if(!legacy){
      baseline??=frame;
      for(const key of ['x','y','width','height']){
        assert.ok(Math.abs(frame[key]-baseline[key])<=1,msg+' dialog '+key+': '+frame[key]+' vs '+baseline[key]);
      }
      if(['cell','recipients','pause','preview'].includes(name)){
        assert.ok(sheet&&sheet.height<frame.height&&sheet.width<=Math.min(frame.width+1,560),
          msg+' expected compact sheet, got '+JSON.stringify(sheet));
      }
    }
  };
  const snap=async name=>{
    await page.screenshot({path:path.join(require('node:os').tmpdir(),'live-'+width+'-'+name+(locale==='en'?'-en':'')+(dark?'-dark':'')+'.png'),animations:'disabled'});
    if(name!=='error')await checkLayout(name);
  };
  const overviewScroll=()=>page.evaluate(()=>document.querySelector('ramili-settings').dashboard.host.scrollTop);
  const enterDetail=async action=>{
    const item=by(action);
    await item.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}));
    const position=await overviewScroll();
    if(action==='detail readiness')assert.ok(position>0,'Exercise restoring a scrolled overview');
    await tap(item);
    return position;
  };
  const returned=async (name,position)=>{
    await by('cell motion 0').waitFor();
    await checkLayout(name);
    const actual=await overviewScroll();
    assert.ok(Math.abs(actual-position)<=2,name+' overview scroll '+actual+' vs '+position);
  };
  const disclose=async (title,key)=>{
    const summary=page.locator('#right form summary').filter({hasText:title});
    if(!await summary.evaluate(el=>el.parentElement.open))await summary.tap();
    await $('#right form [data-key="'+key+'"]').waitFor();
    await summary.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
    const level=title==='iPhone'?'ios_level':'importance';
    const choice=$('#right form [data-key="'+level+'"]');
    const hint=page.locator('#auto-'+level);
    assert.ok(await hint.isVisible());
    await snap('event-'+title.toLowerCase());
    await choice.selectOption(title==='iPhone'?'active':'high');
    assert.equal(await hint.isVisible(),false);
    await choice.selectOption('auto');
    assert.ok(await hint.isVisible());
    await summary.tap();
  };
  const closeSheet=async()=>{if(await by('dismiss').isVisible())await act('dismiss')};
  const writes=()=>page.evaluate(()=>trace.filter(s=>s.type==='ramili_talk/matrix_set').map(s=>[s.kind,s.index,s.value]));
  const recipientState=()=>page.evaluate(()=>[model.mode,model.revision,model.phones.map(p=>p.modes)]);
  const skipped=async()=>{
    const status=locale==='en'?'Skipped':'Не придёт';
    assert.deepEqual(await page.locator('.deliveryList .value').allTextContents(),[status,status]);
    assert.equal(await page.locator('dialog .push').count(),0);
  };
  try {
    await page.goto(origin+'/');await page.evaluate(install,{locale,dark,legacy,cameraTest,oldTimers:timers&&legacy});
    await page.waitForTimeout(220);
    if(overviewTest){
      const step=()=>page.evaluate(()=>document.querySelector('ramili-settings').page.step_id);
      const back=()=>tap($('[data-act="back"]'));
      const home=async()=>{await by('camera 0').waitFor();await checkLayout('overview')};
      const pathOf=el=>el.locator('path').first().getAttribute('d');
      const voice=await pathOf(by('cell ring 0'));
      assert.equal(voice,await pathOf($('.key .voice')));
      assert.notEqual(voice,await pathOf(by('cell motion 0')));
      assert.equal(await page.locator('[data-do="detail all"],[data-do*="monitor_attachments"]').count(),0);
      await snap('overview');
      await act('phone 1');
      assert.equal(await page.locator('dialog .row .micon').count(),8);
      assert.doesNotMatch(await $('dialog .body').innerText(),/<(svg|span)/);
      await act('detail phone 1');assert.equal(await step(),'phone_rules');await back();await home();
      await act('phone 0');await act('detail phone 0');assert.equal(await step(),'phone');await back();await home();
      // Only the second phone is available. Its name begins with the entire first name.
      await page.evaluate(async()=>{
        model.phones[1].label=model.phones[0].label+' · Beta';
        await document.querySelector('ramili-settings').dashboard.refresh();
      });
      await act('phone 0');await act('detail phone 0');assert.equal(await step(),'phone');await back();await home();
      await act('phone 1');await act('detail phone 1');assert.equal(await step(),'phone_rules');await back();await home();
      await page.evaluate(async()=>{
        model.phones[1].label='Beta';
        await document.querySelector('ramili-settings').dashboard.refresh();
      });
      await tap($('.bulk summary'));
      await $('.bulk').evaluate(el=>el.scrollIntoView({block:'center'}));
      await snap('bulk');
      for(const key of ['events','android','ios','voice','appearance','quiet','phones','camera_list','readiness']){
        const top=await enterDetail('detail '+key);
        assert.equal(await step(),key);
        assert.equal(await page.locator('[data-act="home"]:visible').count(),0);
        await checkLayout(key);
        if(key==='readiness'){
          for(const test of ['test_notification','test_voice','routing']){
            await tap($('[data-go="'+test+'"]'));
            assert.equal(await step(),test);
            if(test!=='routing')assert.equal(await page.locator('[data-key=confirm]').isChecked(),false);
            await back();
            assert.equal(await step(),'readiness');
          }
        }
        await back();
        await returned(key,top);
        assert.ok(await by('detail voice').isVisible());
      }
      await act('camera 1');await act('preview');
      assert.equal(await $('select[data-pick=camera]').inputValue(),'VRC400');
      await $('select[data-pick=kind]').selectOption('battery');
      assert.equal(await $('select[data-pick=camera]').inputValue(),'VRC400');
      await $('select[data-pick=kind]').selectOption('connectivity');
      const heading=locale==='en'?'Baby monitors':'Видеоняни';
      const message=locale==='en'?'Camera unavailable.':'Камера недоступна.';
      const cameraName=await page.evaluate(()=>model.cameras[1].label);
      assert.equal(await $('.push b').textContent(),heading+' · '+cameraName);
      assert.equal(await $('.push b').evaluate(el=>el.parentElement.lastChild.textContent),message);
      assert.doesNotMatch(await $('.push').innerText(),/ONVIF|Tuya Local/i);
      await act('dismiss');
      await act('event connectivity');await tap($('[data-act="preview"]'));
      assert.equal(await $('dialog.ask .card .title').textContent(),heading);
      assert.equal(await $('dialog.ask .card .sub').textContent(),message);
      assert.doesNotMatch(await $('dialog.ask .card').innerText(),/ONVIF|Tuya Local/i);
      await tap($('dialog.ask button'));await back();await home();
      await page.evaluate(()=>{model.phones[0].camera_blocks={VRC400:{climate:'no_checks'}}});
      await page.evaluate(()=>document.querySelector('ramili-settings').dashboard.refresh());
      await act('preview');await $('select[data-pick=kind]').selectOption('climate');
      await act('checkSetup 1');assert.equal(await step(),'monitor_climate');await back();await home();
      assert.equal(await page.evaluate(()=>trace.some(s=>['send','save'].includes(s.payload?.navigation))),false);
      await page.evaluate(async()=>{
        model.phones.length=0;model.revision='9'.repeat(32);
        await document.querySelector('ramili-settings').dashboard.refresh();
      });
      assert.equal(await page.locator('[data-do="detail phones"]:visible').count(),1);
      assert.equal(await page.locator('.bulk').count(),0);
      await home();
      assert.deepEqual([...errors,...await page.evaluate(()=>errors)],[]);
      console.log(width,locale,dark?'dark':'light','merged overview OK');
      return;
    }
    if(cameraTest){
      await page.evaluate(()=>disableVideo(true));
      await act('detail talk');
      await $('.talk-group .note').waitFor();
      assert.equal(await $('.talk-group h2').textContent(),'<b>Demo</b> · RV100');
      assert.equal(await page.locator('.talk-group h2 b').count(),0);
      assert.match(await $('.talk-group .note').textContent(),/Исправления|Repairs/);
      assert.equal(await page.locator('.talk-group ramili-talk').count(),1);
      const stable=await page.locator('.talk-group ramili-talk').elementHandle();
      await page.evaluate(()=>disableVideo(false));
      await page.locator('.talk-group .note').waitFor({state:'detached'});
      assert.equal(await page.locator('.talk-group ramili-talk').count(),2);
      assert.equal(await stable.evaluate(el=>el.isConnected),true);
      await tap($('[data-act="back"]'));
      await by('camera 0').waitFor();
      assert.equal(await page.evaluate(()=>disableVideo(false)),false);
      const camera=async index=>{
        await by('camera '+index).evaluate(el=>el.closest('.cameraPanel').scrollIntoView({block:'start'}));
        await act('camera '+index);
        assert.equal(await by('camera '+index).getAttribute('aria-pressed'),'true');
      };
      await camera(1);
      await snap('cameras');
      for(const key of ['monitor_timers','monitor_climate','monitor_status']){
        await act('shortcut 1 '+key);
        await $('form').waitFor();
        assert.deepEqual(await page.evaluate(()=>{
          const step=document.querySelector('ramili-settings').page;
          return [step.step_id,step.description_placeholders.camera];
        }),[key,locale==='en'?'Portable':'Переносная']);
        await snap(key);
        await tap($('[data-act="'+(key==='monitor_timers'?'save':'back')+'"]'));
        await by('camera 1').waitFor();
        assert.equal(await by('camera 1').getAttribute('aria-pressed'),'true');
      }
      await camera(0);
      assert.equal(await page.locator('.cameraPanel [data-do^="device "], .cameraPanel input').count(),0);
      await act('preview');
      const apple=locale==='en'?'Camera & talk':'Камера и рация';
      const combined=locale==='en'?'PiP / Camera':'PiP / Камера';
      assert.equal(await page.locator('.sample span').count(),3);
      assert.equal(await $('.sample span').innerText(),'PiP');
      await snap('preview-android');
      await act('choose 1');
      assert.equal(await $('.sample span').innerText(),apple);
      await snap('preview-ios');
      const changePlatform=async platform=>page.evaluate(async value=>{
        if(value==='legacy')delete model.phones[1].platform;
        else model.phones[1].platform=value;
        await document.querySelector('ramili-settings').dashboard.refresh();
      },platform);
      await changePlatform(null);
      assert.equal(await page.locator('dialog .push .sample, dialog .push .snapshot').count(),0);
      for(const platform of ['legacy','ipados','ios']){
        await changePlatform(platform);
        assert.equal(await $('.sample span').innerText(),apple);
      }
      await act('choose 0');
      await $('select[data-pick=camera]').selectOption('VRC400');
      assert.equal(await page.locator('.sample span').count(),2);
      await act('dismiss');
      await page.evaluate(()=>hass.states['light.rv100_nightlight'].state='on');
      await act('preview');
      assert.equal(await page.locator('.sample span').count(),2);
      await act('dismiss');
      await act('event motion');
      await $('.mediaChoices').waitFor();
      assert.equal(await $('.mediaChoices input[data-key=button_camera] + span').textContent(),combined);
      assert.match(await $('.mediaChoices').innerText(),/экране блокировки|lock screen/i);
      await $('.mediaChoices').evaluate(el=>el.scrollIntoView({block:'start'}));
      await snap('buttons');
      for(const key of ['button_camera','button_light','button_pause']){
        const check=$('.mediaChoices input[data-key='+key+'][value=RV100]');
        await check.uncheck();
      }
      await tap($('[data-act="preview"]'));
      const tags=async slot=>page.locator('.mediaPreview[data-camera='+slot+'] .mediaTag').evaluateAll(xs=>xs.map(x=>x.dataset.key));
      assert.deepEqual(await tags('RV100'),['snapshots']);
      assert.deepEqual(await tags('VRC400'),['snapshots','button_camera','button_light']);
      const draftCamera=()=>$('.mediaPreview .mediaTag[data-key=button_camera]').textContent();
      assert.equal(await draftCamera(),combined);
      await snap('button-preview');
      await tap($('dialog.ask button'));
      for(const [phone,label] of [['demo1','PiP'],['demo0',apple]]){
        const phoneCheck=$('input[data-key=phones][value='+phone+']');
        await phoneCheck.uncheck();
        await tap($('[data-act="preview"]'));
        assert.equal(await draftCamera(),label);
        await tap($('dialog.ask button'));
        await phoneCheck.check();
      }
      await tap($('[data-act="save"]'));
      await by('camera 0').waitFor();
      const sent=await page.evaluate(()=>trace.find(s=>s.payload?.navigation==='save'&&s.payload.phones)?.payload);
      assert.deepEqual(sent.button_camera,['VRC400']);
      assert.deepEqual(sent.button_light,['VRC400']);
      assert.deepEqual(sent.button_pause,[]);
      assert.deepEqual(sent.snapshots,['RV100','VRC400']);
      await page.evaluate(async()=>{
        model.cameras.shift();model.revision='d'.repeat(32);
        const dash=document.querySelector('ramili-settings').dashboard;
        await dash.refresh();
      });
      await camera(0);
      for(const target of ['monitor_timers','monitor_climate']){
        await act('shortcut 0 '+target);
        await $('form').waitFor();
        assert.equal(await page.evaluate(()=>document.querySelector('ramili-settings').page.step_id),target);
        await tap($('[data-act="back"]'));
      }
      assert.deepEqual(await writes(),[]);
      assert.deepEqual([...errors,...await page.evaluate(()=>errors)],[]);
      console.log(width,locale,dark?'dark':'light','camera shortcuts and buttons OK');
      return;
    }
    if(timers){
      const slot=width===390?'RV100':'VRC400';
      if(legacy){
        await tap($('[data-go="monitor"]'));
        await $('select[data-key="slot"]').selectOption(slot);
        await tap($('[data-act="save"]'));
        await tap($('[data-go="monitor_timers"]'));
      }else{
        const index=slot==='RV100'?0:1;
        await act('camera '+index);
        await act('shortcut '+index+' monitor_timers');
      }
      await $('input[data-key="nightlight"]').waitFor();
      assert.deepEqual(await page.locator('form input[data-key]').evaluateAll(xs=>xs.map(x=>x.dataset.key)),['nightlight','lullaby']);
      assert.doesNotMatch(await $('#right').innerText(),/затемн|яркост|\bfad(e|ing)|\bdim/i);
      assert.equal((await $('#right').innerText()).split(locale==='ru'?'· мин':'· min').length-1,2);
      await snap('timers');
      await $('input[data-key="nightlight"]').fill('25');
      await $('input[data-key="lullaby"]').fill('0');
      await tap($('[data-act="save"]'));
      assert.deepEqual(await page.evaluate(()=>trace.find(s=>s.payload?.navigation==='save')?.payload),
        {nightlight:25,lullaby:0,navigation:'save',...(legacy?{fade:5}:{})});
      assert.deepEqual([...errors,...await page.evaluate(()=>errors)],[]);
      console.log(slot,locale,dark?'dark':'light','timers OK');
      return;
    }
    let eventPosition;
    if(legacy){
      await tap($('[data-go="notifications"]'));
      await tap($('[data-go="mode"]'));
      const select=$('select[data-key="mode"]');
      await select.selectOption('Только дома');
      await tap($('[data-act="save"]'));
      assert.equal((await recipientState())[0],'Только дома');
      assert.deepEqual(await writes(),[['recipients',0,1]]);
      await tap($('[data-go="event_motion"]'));
    }else{
      await snap('home');await by('cell motion 0').waitFor();
      await act('cell motion 0');await snap('cell');
      await act('set motion 0 2');
      assert.deepEqual(await page.evaluate(()=>model.phones.map(p=>p.modes.motion)),[2,1]);
      await closeSheet();
      const before=await recipientState();
      await act('recipients');await act('pick 1');await snap('recipients');
      await act('dismiss');
      assert.deepEqual(await recipientState(),before);
      assert.deepEqual(await writes(),[['motion',0,2]]);
      await act('recipients');await act('pick 0');await act('apply');await closeSheet();
      const [mode,revision,modes]=await recipientState();
      assert.equal(mode,'Выключено');
      assert.notEqual(revision,before[1]);
      assert.deepEqual(modes,before[2]);
      assert.deepEqual(await page.evaluate(()=>model.phones.map(p=>[p.eligible,p.blocked.motion])),[[false,'mode'],[false,'mode']]);
      assert.ok(await by('cell motion 0').locator('.micon.voice').isVisible());
      await snap('off');
      await act('preview');await skipped();await snap('preview-skipped');await act('dismiss');
      await act('recipients');await act('pick 2');await act('apply');await closeSheet();
      const restored=await recipientState();
      assert.equal(restored[0],before[0]);
      assert.notEqual(restored[1],revision);
      assert.deepEqual(restored[2],before[2]);
      assert.deepEqual(await page.evaluate(()=>model.phones.map(p=>[p.eligible,p.blocked.motion])),[[true,null],[true,null]]);
      const saved=[['motion',0,2],['recipients',0,0],['recipients',0,2]];
      assert.deepEqual(await writes(),saved);
      for(const state of ['off','unavailable']){
        await page.evaluate(s=>hass.states['switch.rv100_motion'].state=s,state);
        await act('preview');await skipped();await snap('sensor-'+state);await act('dismiss');
      }
      await page.evaluate(()=>hass.states['switch.rv100_motion'].state='on');
      await act('pause');await by('start 0 15').waitFor();await snap('pause');
      await act('start 0 15');
      const frozen=await page.evaluate(()=>model.phones.map(p=>[p.blocked.motion,p.blocked.sound,p.blocked.cry,p.blocked.ring]));
      assert.deepEqual(frozen,[['pause','pause',null,null],[null,'disabled',null,null]]);
      await closeSheet();await snap('paused');
      await act('resume 0');await closeSheet();
      assert.equal(await page.evaluate(()=>model.phones[0].pause_until),0);
      await act('preview');await $('dialog .push').waitFor();await snap('preview');await act('dismiss');
      eventPosition=await enterDetail('event motion');
    }
    await $('form [data-key="enabled"]').waitFor({state:'attached'});
    assert.equal(await page.evaluate(()=>document.querySelector('ramili-settings').page.step_id),'event_motion');
    if(!legacy)assert.equal(await $('.mediaChoices input[data-key=button_camera] + span').textContent(),'PiP');
    await snap('extended');
    await disclose('Android','channel');
    await disclose('iPhone','ios_level');
    await tap($('[data-act="back"]'));
    if(!legacy){
      await returned('event back',eventPosition);
      const menuPosition=await enterDetail('detail readiness');
      await $('[data-go="test_notification"]').waitFor();
      await snap('checks');
      await tap($('#bar #overview'));
      await returned('menu overview',menuPosition);
      const journalPosition=await enterDetail('detail journal');
      await $('#right [data-go="journal"]').waitFor();
      await snap('journal');
      await tap($('[data-act="back"]'));
      await returned('journal back',journalPosition);
      await snap('returned');
      assert.deepEqual(await writes(),[['motion',0,2],['recipients',0,0],['recipients',0,2],['pause',0,15],['pause',0,0]]);
      await act('recipients');await act('pick 1');await act('apply');
      assert.ok(await by('cell motion 0').locator('.voice:not(.limited)').isVisible());
      assert.ok(await by('cell motion 1').locator('.bell.limited').isVisible());
      await act('preview');
      assert.deepEqual(await page.locator('.deliveryList .value').allTextContents(),
        locale==='en'?['Included','Skipped']:['Придёт','Не придёт']);
      await snap('presence');await act('dismiss');
      // Another session changes the mode while this sheet has an unsaved choice.
      await act('recipients');await act('pick 0');
      await page.evaluate(async()=>{
        model.revision='e'.repeat(32);
        model.mode='Все';
        hass.states[model.entity]={...hass.states[model.entity],state:model.mode};
        const editor=document.querySelector('ramili-settings');
        editor.updateHass(hass);
        await editor.dashboard.refresh();
      });
      assert.equal(await by('apply').count(),0);
      assert.ok(await by('cell motion 1').locator('.bell:not(.limited)').isVisible());
      assert.equal((await writes()).length,6);
      await page.evaluate(async()=>{
        for(let i=3;i<=6;i++){
          const label='Phone '+i;
          model.phones.push({...structuredClone(model.phones[0]),label});
          model.options.push('Только '+label);
        }
        model.revision='f'.repeat(32);
        await document.querySelector('ramili-settings').dashboard.refresh();
      });
      await act('recipients');await act('pick 8');await act('apply');
      assert.equal((await recipientState())[0],'Только Phone 6');
      assert.deepEqual(await page.evaluate(()=>model.phones.map(p=>p.eligible)),[false,false,false,false,false,true]);
      if(width===360){
        const pageRange=()=>page.locator('.pager span').textContent();
        // Locator.tap scrolls sticky controls into view, resetting the scroll
        // position before the first pointer event. Tap the visible buttons.
        const pageTap=async action=>{
          const box=await by(action).boundingBox();
          assert.ok(box&&box.x>=0&&box.y>=0&&box.y+box.height<=800);
          await page.touchscreen.tap(box.x+box.width/2,box.y+box.height/2);
          await page.waitForTimeout(180);
        };
        assert.match(await pageRange(),/^5–6/);
        await pageTap('prev');assert.match(await pageRange(),/^3–4/);
        await pageTap('next');assert.match(await pageRange(),/^5–6/);
      }
      await snap('many');
    }
    await tap(page.locator('[data-act="close"]:visible, [data-do="close"]:visible, [data-do="exit"]:visible').first());
    await page.locator('ramili-settings').waitFor({state:'detached'});
    assert.deepEqual([...errors,...await page.evaluate(()=>errors)],[]);
    console.log(width,'px',locale,dark?'dark':'light',legacy?'legacy':'matrix','OK');
  }catch(error){
    await snap('error');
    console.error({width,errors,debug:await page.evaluate(()=>({calls:trace?.slice(-7),errors:window.errors})),visible:await page.locator('button:visible').evaluateAll(bs=>bs.map(b=>b.dataset.do||b.dataset.act||b.dataset.go||b.textContent).slice(0,48))});
    throw error;
  }finally{await context.close()}
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium',args:['--no-sandbox','--disable-background-networking']});
  try{for(const width of (timers?[390,360]:fold?[360,790,900,1030]:overviewTest?[390,320,900]:cameraTest?[390,320,900]:[360,900]))await smoke(browser,width)}finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
