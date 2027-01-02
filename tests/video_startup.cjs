// Deterministic presentation counters and delayed WebSocket replies, no media or HA.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium",
    args:["--no-sandbox","--disable-background-networking"]});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", route => route.abort());
    await page.clock.install({time: new Date("2026-01-01T00:00:00Z")});
    await page.clock.pauseAt(new Date("2026-01-01T00:00:05Z"));
    await page.addScriptTag({path:path.resolve(__dirname,"../custom_components/ramili_talk/video-source.js")});
    await page.evaluate(() => {
      window.mount = direct => {
        window.end?.();
        const host = document.createElement("div"), camera = "camera.demo";
        host.style.cssText = "position:relative;width:360px;height:202px;background:red";
        document.body.append(host);
        const root = host.attachShadow({mode:"open"});
        const stream = document.createElement("ha-camera-stream");
        root.append(stream);
        const pending = new Map(), replies = [], changes = [];
        let id = 0, latest, mediaTime = 1;
        stream.stateObj = {entity_id:camera};
        stream.videoElement = {paused:false, readyState:4, currentSrc:"fixture",
          srcObject:direct ? {getVideoTracks:()=>[{readyState:"live",muted:false}]} : null,
          requestVideoFrameCallback(fn) { pending.set(++id, latest = fn); return id; },
          cancelVideoFrameCallback(key) { pending.delete(key); }};
        const frames = setInterval(() => {
          for (const [key, fn] of [...pending]) {
            pending.delete(key);
            fn(performance.now(), {mediaTime});
          }
        }, 20);
        const ha = {connection:Object.assign(new EventTarget(), {connected:true}),
          user:{id:"demo"}, language:"ru", states:{[camera]:{state:"idle"}},
          callWS:() => new Promise(resolve => replies.push(resolve))};
        const stop = window[Symbol.for("ramili.video.guard")].attach({host,container:root,
          camera,slot:"RV100",getHass:()=>ha,onChange:s=>changes.push(s)});
        const mask = root.querySelector(".ramili-video-mask");
        window.check = () => ({covered:!mask.hidden && mask.offsetWidth===360 && mask.offsetHeight===202,
          text:mask.shadowRoot.querySelector("strong")?.checkVisibility({opacityProperty:true,visibilityProperty:true})
            ? mask.shadowRoot.querySelector("strong").innerText : "", flashed:changes.includes("live")});
        window.reply = (state,n=0) => replies[n]({RV100:{camera,state}});
        window.advance = () => ++mediaTime;
        window.end = () => {
          clearInterval(frames);
          stop();
          host.remove();
          window.end = undefined;
          latest?.(performance.now(), {mediaTime:99});
          return changes.length;
        };
        return check();
      };
    });
    const wait = ms => page.clock.runFor(ms);
    const read = () => page.evaluate(()=>check());
    for (const direct of [false,true]) {
      const initial = await page.evaluate(d=>mount(d),direct);
      assert.ok(initial.covered && !initial.flashed);
      assert.doesNotMatch(initial.text,/проверяем|checking/i);
      if (!direct) await page.evaluate(()=>reply("live"));
      await wait(260);
      const first = await read();
      assert.ok(first.covered && !first.flashed,"one repeated frame is insufficient");
      assert.doesNotMatch(first.text,/проверяем|checking/i);
      await page.evaluate(()=>advance());
      if (direct) {
        await wait(350);
        assert.ok(!(await read()).flashed,"wait for delayed health before showing WebRTC");
        await page.evaluate(()=>reply("unknown"));
      }
      await wait(249);
      assert.ok(!(await read()).covered && (await read()).flashed,"fast reveal after both proofs");
    }
    for (const [state, label] of [["privacy",/Приват/],["offline",/недоступна/],["stale",/не обновляется/]]) {
      await page.evaluate(()=>mount(false));
      await wait(state==="stale" ? 5500 : 160);
      await page.evaluate(s=>{ advance(); reply(s,s==="stale"?1:0); },state);
      await wait(450);
      if (state==="stale") await page.evaluate(()=>{ reply("live",0); advance(); });
      await wait(600);
      const result = await read();
      assert.ok(result.covered && !result.flashed,state+" never exposes a frame");
      assert.match(result.text,label);
    }
    await page.evaluate(()=>mount(false));
    await wait(120);
    await page.evaluate(()=>{ end(); reply("live"); });
    await wait(500);
    assert.ok(!(await read()).flashed,"late callbacks after detach");
    assert.deepEqual(errors,[]);
    console.log("Silent startup, frame proof and late replies OK");
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
