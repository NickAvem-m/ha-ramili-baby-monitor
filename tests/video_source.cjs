// Local fixture for existing Lovelace cards. No camera or server is involved.
const {chromium} = require("playwright");
const path = require("node:path");
const assert = require("node:assert/strict");

async function run(page) {
  await page.route("**/*", route => route.abort());
  await page.addScriptTag({path:path.resolve(__dirname,"../custom_components/ramili_talk/video-source.js")});
  return page.evaluate(async () => {
    const verify = (ok,label) => { if (!ok) throw Error(label); };
    const subscriptions = new Set();
    const connection = Object.assign(new EventTarget(), {
      connected:true,
      async subscribeMessage(fn,msg) {
        verify(msg.type === "ramili_talk/subscribe_video","subscription");
        subscriptions.add(fn);
        return () => subscriptions.delete(fn);
      }
    });
    const tick = () => new Promise(done => setTimeout(done,0));
    let mapping = {VRC400:{camera:"camera.original"}};
    let count = 0;
    const ha = {connection,language:"ru",user:{id:"demo"},
      callWS:async msg => {
        verify(msg.type === "ramili_talk/panel","permission checked map");
        return mapping;
      }};
    window.loadCardHelpers = async () => ({createCardElement(spec) {
      ++count;
      const el = document.createElement("div");
      el.config = spec;
      return el;
    }});
    const outer = document.createElement("ramili-video-source");
    const inner = {type:"picture-elements", camera_image:"@ramili_camera", camera_view:"live",
      elements:[{entity:"@ramili_camera"},{entity:"switch.light"}]};
    outer.setConfig({model:"VRC400",card:inner});
    outer.hass = ha;
    document.body.append(outer);
    await tick();
    const child = () => outer.shadowRoot.firstElementChild;
    const original = child();
    verify(original.config.camera_image === "camera.original" && count === 1, "initial");
    const changed = () => { for (const fn of subscriptions) fn(); };
    changed();
    await tick();
    verify(child() === original && count === 1,"unchanged feed");
    let resolve;
    mapping = new Promise(done => { resolve = done; });
    changed();
    mapping = {VRC400:{camera:"camera.alternate"}};
    changed();
    await tick();
    resolve({VRC400:{camera:"camera.old"}});
    await tick();
    const card = child().config;
    verify(card.camera_image === "camera.alternate" && count === 2,"stale reply");
    verify(card.elements[0].entity === card.camera_image && card.elements[1].entity === "switch.light","overlay");
    verify(inner.camera_image === "@ramili_camera","original preserved");
    const name = "<img src=x> · <script>";
    mapping = {VRC400:{name,video_disabled:true}, RV100:{camera:"camera.other"}};
    changed();
    await tick();
    verify(!outer.camera && !outer.stopGuard && !outer.shadowRoot.querySelector(".ramili-video-mask"),"old player removed");
    verify(child().localName === "ramili-video-disabled" && count === 2,"no stale camera");
    const note = child().shadowRoot;
    verify(note.querySelector("strong").textContent.includes(name) && !note.querySelector("img,script"),"inert camera name");
    verify(note.querySelector("small").textContent.includes("администратора"),"member advice");
    outer.hass = {...ha,user:{...ha.user,is_admin:true},language:"en"};
    verify(note.querySelector("small").textContent.includes("Settings → System → Repairs"),"admin advice");
    outer.setConfig({model:"VRC400",card:{type:"custom:ramili-ptz-controls",camera:"@ramili_camera"}});
    await tick();
    verify(child().shadowRoot.querySelector("strong").textContent.includes("Pan and tilt unavailable") &&
           !outer.camera && count === 2,"no controls while disabled");
    outer.hass = ha;
    outer.setConfig({model:"VRC400",card:inner});
    mapping = {VRC400:{camera:"camera.alternate"}};
    changed();
    await tick();
    verify(child().config.camera_image === "camera.alternate" && count === 3,"automatic recovery");
    outer.setConfig({model:"VRC400",card:{type:"custom:ramili-lullaby-timer",camera:"@ramili_camera",entity:"switch.demo"}});
    await tick();
    verify(child().config.camera === card.camera_image && child().config.entity === "switch.demo","timer");
    mapping = {RV100:{camera:"camera.unrelated"}};
    changed();
    await tick();
    verify(!child().config && child().textContent === "Камера недоступна","no fallback to other camera");
    outer.remove();
    await tick();
    verify(!subscriptions.size && !child(),"unsubscribe");
    return true;
  });
}

(async()=>{
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium",
    args:["--no-sandbox","--disable-background-networking"]});
  try {
    assert.equal(await run(await browser.newPage()),true);
    console.log("Chromium Ramili card rebinding OK");
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1});
