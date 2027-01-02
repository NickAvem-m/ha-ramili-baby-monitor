// Offline playback and permission regressions. Each "frame" is just a counter.
const {chromium} = require("playwright");
const path = require("node:path");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium",
    args:["--no-sandbox","--disable-background-networking"]});
  try {
    const page = await browser.newPage({viewport:{width:360,height:740}});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", route => route.abort());
    await page.clock.install({time:new Date("2026-01-01T00:00:00Z")});
    await page.clock.pauseAt(new Date("2026-01-01T00:00:05Z"));
    await page.setContent("<style>body{margin:0}ramili-video-source{width:360px}</style>");
    await page.addScriptTag({path:path.resolve(__dirname,"../custom_components/ramili_talk/video-source.js")});
    await page.evaluate(async () => {
      const mapping = {
        RV100:{camera:"camera.a",name:"Первая"},
        VRC400:{camera:"camera.b",name:"Вторая"}
      };
      window.health = {
        RV100:{camera:"camera.a",state:"live"},
        VRC400:{camera:"camera.b",state:"offline",empty:true,since:1798812000}
      };
      window.reads = 0;
      const connection = window.conn = Object.assign(new EventTarget(), {
        connected:true, subscribeMessage:async () => () => {}
      });
      window.ha = {connection, language:"ru",user:{id:"tester"},config:{time_zone:"Europe/Moscow"},
        states:{"camera.a":{state:"idle"},"camera.b":{state:"idle"}},
        callWS:async m => {
          if (m.type === "ramili_talk/panel") return mapping;
          if (m.type !== "ramili_talk/video_health") throw Error("unexpected WS");
          ++window.reads;
          if (window.hang) return new Promise(()=>{});
          return structuredClone(window.health);
        }};
      window.loadCardHelpers = async () => ({createCardElement(spec) {
        const card = document.createElement("hui-picture-elements-card");
        card.style.cssText = "display:block;height:202px;background:red";
        const image = document.createElement("hui-image");
        const stream = document.createElement("ha-camera-stream");
        card.attachShadow({mode:"open"}).append(image);
        image.attachShadow({mode:"open"}).append(stream);
        stream.stateObj = {entity_id:spec.camera_image};
        stream.videoElement = {readyState:4, paused:false, currentSrc:"synthetic", currentTime:0,
          requestVideoFrameCallback(callback) {
            if (!this.stuck) this.currentTime += 0.4;
            this.handle = setTimeout(()=>callback(0,{mediaTime:this.currentTime}),10);
            return this.handle;
          },
          cancelVideoFrameCallback(id) { clearTimeout(id); }};
        card.video = stream.videoElement;
        return card;
      }});
      for (const [slot, row] of Object.entries(mapping)) {
        const tile = document.createElement("ramili-video-source");
        tile.setConfig({model:slot,card:{type:"picture-elements",camera_view:"live",
          camera_image:slot==="RV100"?row.camera:"@ramili_camera"}});
        tile.hass = ha;
        tile.id = slot;
        document.body.append(tile);
      }
      window.get = id => document.getElementById(id).shadowRoot;
      window.check = id => {
        const node = get(id), mask = node.querySelector(".ramili-video-mask");
        const card = node.firstElementChild;
        const rect = mask.getBoundingClientRect();
        return { live:mask.hidden && !card.inert, covered:card.inert && !mask.hidden &&
          rect.width === 360 && rect.height === 202 && getComputedStyle(mask).backgroundColor==="rgb(19, 27, 33)",
          label:mask.shadowRoot.querySelector("section").textContent };
      };
    });
    const wait = ms => page.clock.runFor(ms);
    const status = () => page.evaluate(()=>[check("RV100"),check("VRC400")]);
    await wait(15); // only one frame
    assert.ok((await status()).every(v=>v.covered),"no old image on entry");
    await wait(40);
    assert.ok((await status())[0].live, "two advancing frames without the watchdog delay");
    await wait(1695);
    const [a,b] = await status();
    assert.ok(a.live && b.covered && b.label.includes("0%") && b.label.includes("Вторая"));
    assert.equal(await page.evaluate(()=>reads),1,"one request for two tiles");
    await page.evaluate(()=>health.VRC400={camera:"camera.b",state:"stale"});
    await wait(2700);
    assert.ok((await status())[1].covered,"cached HLS with moving frames remains blocked");
    await page.evaluate(()=>health.VRC400.state="live");
    await wait(3800); // next shared server sample and two newly presented frames
    assert.ok((await status()).every(v=>v.live),"automatic recovery");
    await page.evaluate(()=>get("RV100").firstElementChild.video.stuck=true);
    await wait(5400);
    assert.ok((await status())[0].covered && (await status())[1].live,"local freeze, other camera still live");
    await page.evaluate(()=>{get("RV100").firstElementChild.video.stuck=false;health.VRC400.state="privacy";});
    await wait(2400);
    assert.ok((await status())[0].live && (await status())[1].label.includes("Приватный"));
    await page.evaluate(()=>{
      health.VRC400.state="stale";
      get("VRC400").firstElementChild.video.srcObject={getVideoTracks:()=>[{muted:false,readyState:"live"}]};
    });
    await wait(3800);
    assert.ok((await status())[1].live,"real WebRTC can work while HLS is down");
    await page.evaluate(()=>health.VRC400.camera="camera.other");
    await wait(2700);
    assert.ok((await status())[1].covered,"wrong binding");
    await page.evaluate(()=>{conn.connected=false;conn.dispatchEvent(new Event("disconnected"));});
    assert.ok((await status()).every(v=>v.covered),"HA disconnect masks immediately");
    await page.evaluate(()=>{conn.connected=true;conn.dispatchEvent(new Event("ready"));});
    await wait(2000);
    assert.ok((await status())[0].live);
    await page.evaluate(()=>window.hang=true);
    await wait(6100);
    assert.ok((await status()).every(v=>v.covered),"expired proof never continues as live");
    const end = await page.evaluate(()=>{document.body.replaceChildren();return reads;});
    await wait(6400);
    assert.equal(await page.evaluate(()=>reads),end,"no requests after detach");
    assert.deepEqual(errors,[]);
    console.log("Guarded monitor + home dashboard OK");
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1});
