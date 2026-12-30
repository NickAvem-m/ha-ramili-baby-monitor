/* node tests/pip_browser.cjs — a local HA shell, real Chromium fullscreen gating.
 * No cameras, servers or Android intents. Replace only the final OS boundary. */
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const dir=path.resolve(__dirname,'../custom_components/ramili_talk');
const origin='http://127.0.0.1:32251';
async function run(browser) {
  const context=await browser.newContext({viewport:{width:390,height:820},hasTouch:true,isMobile:true,
    userAgent:'Android Home Assistant/test'});
  const page=await context.newPage(), errors=[];
  page.setDefaultTimeout(14000);
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',route=>{
    const url=new URL(route.request().url());
    if(url.origin===origin&&url.pathname==='/monitor')return route.fulfill({contentType:'text/html',
      body:'<meta name="viewport" content="width=device-width"><home-assistant></home-assistant>'});
    if(url.origin===origin&&/^\/ramili_talk\/ramili-(pip|talk)\.js$/.test(url.pathname)){
      const src=fs.readFileSync(path.join(dir,path.basename(url.pathname)),'utf8');
      return route.fulfill({contentType:'text/javascript',body:src.replace('window.location.assign(home);','window.testHome(home);')});
    }
    errors.push('unexpected request');
    return route.abort();
  });
  await page.addInitScript(()=>{
    // Emulate a Companion WebView, which has no browser video PiP control.
    Object.defineProperty(document,'pictureInPictureEnabled',{value:false});
    addEventListener('DOMContentLoaded',async()=>{
      window.stats={opened:0,attempts:0,home:0,denied:0};
      const cold=location.search.includes('slow=1');
      const delayed=cold||location.search.includes('buffer=1');
      const trace=window.streamTrace={requests:[]};
      const app=document.querySelector('home-assistant');
      app.attachShadow({mode:'open'}).innerHTML='<home-assistant-main></home-assistant-main>';
      const main=app.shadowRoot.firstElementChild;
      const camera={entity_id:'camera.example',state:'streaming',attributes:{}};
      app.hass={language:'ru',user:{id:'demo'},connection:Object.assign(new EventTarget(),{connected:true}),
        states:{'camera.example':camera,'switch.demo':{state:'off',attributes:{}}},
        callWS:async({type})=>{
          if(type==='ramili_talk/status')return {busy:false};
          if(['ramili_talk/targets','ramili_talk/panel'].includes(type))return {RV100:{camera:camera.entity_id,privacy:'switch.demo'}};
          throw Error(type);
        }};
      main.addEventListener('hass-more-info',e=>{
        if(e.detail.entityId!==camera.entity_id)throw Error('wrong viewer');
        stats.opened++;
        const info=document.createElement('more-info-camera');
        const player=document.createElement('ha-camera-player');
        info.attachShadow({mode:'open'}).append(player);
        info.stateObj=player.stateObj=camera;
        player.addController=()=>{};
        player._status={connecting:delayed,playing:!delayed};
        player._video={paused:delayed,readyState:delayed?0:4};
        trace.opened=performance.now();
        const root=player.attachShadow({mode:'open'});
        root.innerHTML='<div class="player" style="position:relative;width:100%;height:216px;background:#273244"><div class="overlay"><div class="row"><div class="group"><ha-icon-button class="control"></ha-icon-button></div></div></div></div>';
        const frame=root.firstElementChild;
        root.querySelector('.control').onclick=async()=>{
          stats.attempts++;
          trace.requests.push({active:navigator.userActivation.isActive,
            connecting:player._status.connecting,readyState:player._video.readyState});
          try{await frame.requestFullscreen()}catch{
            stats.denied++;
            console.info('mock-fullscreen-denied');
          }
        };
        window.testHome=link=>{
          stats.home++;
          trace.home=performance.now();
          trace.validHome=root.fullscreenElement===frame&&link.includes('android.intent.category.HOME');
          console.info('mock-home');
        };
        main.attachShadow({mode:'open'}).append(info);
        const notify=()=>player.dispatchEvent(new CustomEvent('camera-stream-status-changed',
          {detail:player._status,composed:true,bubbles:true}));
        notify();
        if(delayed)setTimeout(()=>{
          trace.ready=performance.now();
          trace.activeAtReady=navigator.userActivation.isActive;
          trace.fullAtReady=root.fullscreenElement===frame;
          player._status={connecting:false,playing:true};
          player._video={paused:false,readyState:4};
          notify();
        },5600);
      });
      if(cold){
        // Cold starts have no transient activation even when the dialog first opens.
        while(navigator.userActivation.isActive)await new Promise(r=>setTimeout(r,100));
      }else{
        const go=document.createElement('button');
        go.textContent='Open test link';
        document.body.append(go);
        await new Promise(r=>go.onclick=r);
        go.remove();
      }
      await import('/ramili_talk/ramili-talk.js');
      await import('/ramili_talk/ramili-pip.js');
      // The real player is a custom element. Trigger the late module scan too.
      customElements.define('ha-camera-player', class extends HTMLElement {});
    });
  });
  // Playwright evaluation can grant fresh activation. Observe the browser's
  // own events passively until the fullscreen request and HOME have happened.
  const signal=name=>page.waitForEvent('console',{predicate:msg=>msg.text()===name});
  async function verify(delayed,cold=false){
    const {stats,trace}=await page.evaluate(()=>({stats:window.stats,trace:window.streamTrace}));
    assert.deepEqual(stats,{opened:1,attempts:cold?2:1,home:1,denied:cold?1:0});
    assert.equal(trace.validHome,true);
    if(!delayed)return;
    const early={active:true,connecting:true,readyState:0};
    assert.deepEqual(trace.requests,cold?[{...early,active:false},early]:[early]);
    assert.ok(trace.ready-trace.opened>=5500,'wait past Chromium transient activation');
    assert.equal(trace.activeAtReady,false);
    assert.equal(trace.fullAtReady,true,'enter fullscreen before the first frame');
    assert.ok(trace.home-trace.ready>=380,'allow at least 380 ms after playback starts before HOME');
  }
  for(const delayed of [false,true]){
    await page.goto(origin+'/monitor?'+(delayed?'buffer=1&':'')+'ramili-view=RV100&ramili-pip=1');
    await Promise.all([signal('mock-home'),page.getByText('Open test link').tap()]);
    await verify(delayed);
    await page.evaluate(()=>document.exitFullscreen());
  }
  await Promise.all([signal('mock-fullscreen-denied'),
    page.goto(origin+'/monitor?slow=1&ramili-view=RV100&ramili-pip=1')]);
  const retry=page.getByRole('button',{name:'Открыть PiP'});
  try{await retry.waitFor()}catch(error){
    console.error(errors,await page.evaluate(()=>({stats:window.stats,request:!!window[Symbol.for('ramili.android.pip.request')],pip:!!window[Symbol.for('ramili.android.pip.installed')],fullscreen:document.fullscreenEnabled,enabled:document.pictureInPictureEnabled,activated:navigator.userActivation.isActive})));
    throw error;
  }
  assert.equal(page.url(),origin+'/monitor?slow=1');
  await Promise.all([signal('mock-home'),retry.tap()]);
  await verify(true,true);
  assert.deepEqual(errors,[]);
  await context.close();
  console.log('Chromium early fullscreen, cold retry and HOME after stable playback OK');
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox','--disable-background-networking']});
  try{await run(browser)}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
