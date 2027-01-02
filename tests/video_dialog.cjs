// Offline HA dialog with an intentionally stale "live" badge and no camera devices.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const dir = path.resolve(__dirname, "../custom_components/ramili_talk");
const origin = "https://demo.invalid";

async function run(browser) {
  const page = await browser.newPage({userAgent:"Android Home Assistant/test"});
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin === origin && url.pathname === "/monitor")
      return route.fulfill({contentType:"text/html", body:"<home-assistant></home-assistant>"});
    if (url.origin === origin && /^\/ramili_talk\/(ramili-(talk|pip)|video-source)\.js$/.test(url.pathname)) {
      const source = fs.readFileSync(path.join(dir, path.basename(url.pathname)), "utf8");
      return route.fulfill({contentType:"text/javascript",
        body:source.replace("window.location.assign(home);", "window.homeCount++;")});
    }
    errors.push("unexpected request");
    return route.abort();
  });
  await page.goto(origin + "/monitor?ramili-view=VRC400&ramili-pip=1");
  await page.evaluate(async () => {
    Object.defineProperty(document, "pictureInPictureEnabled", {value:false});
    const app = document.querySelector("home-assistant");
    app.attachShadow({mode:"open"}).innerHTML = "<home-assistant-main></home-assistant-main>";
    const main = app.shadowRoot.firstElementChild;
    const dialog = document.createElement("ha-more-info-dialog");
    const info = document.createElement("more-info-camera");
    const player = document.createElement("ha-camera-player");
    info.attachShadow({mode:"open"}).append(player);
    const subscriptions = new Set(), controllers = new Set();
    info.addController = callback => controllers.add(callback);
    player.addController = callback => controllers.add(callback);
    const rows = {VRC400:{camera:"camera.portable",privacy:"switch.privacy"}, RV100:{camera:"camera.fixed"}};
    const connection = Object.assign(new EventTarget(), {connected:true, async subscribeMessage(fn, {type}) {
      if (type === "ramili_talk/subscribe_video") subscriptions.add(fn);
      return () => subscriptions.delete(fn);
    }});
    const states = {"switch.privacy":{state:"off"}};
    window.health = {RV100:{camera:"camera.fixed", state:"stale"}};
    for (const id of ["camera.portable","camera.fixed","camera.other"])
      states[id] = {entity_id:id,state:"idle",attributes:{}};
    app.hass = info.hass = {connection,states,user:{id:"test"},language:"ru",callWS:async ({type}) => {
      if (type === "ramili_talk/status") return {busy:false,paired:false};
      if (type === "ramili_talk/video_health") return structuredClone(window.health);
      if (type === "ramili_talk/panel" || type === "ramili_talk/targets") return rows;
      throw Error("unexpected call " + type);
    }};
    const root = player.attachShadow({mode:"open"});
    root.innerHTML = '<div class="player" style="position:relative;height:300px"><div class="viewport"><ha-camera-stream></ha-camera-stream></div><div class="overlay"><div class="row"><ha-camera-stream-badge>Live</ha-camera-stream-badge></div><div class="row"><div class="group"></div><div class="group"><ha-icon-button class="control"></ha-icon-button></div></div></div></div>';
    const frame = root.firstElementChild;
    const badge = frame.querySelector("ha-camera-stream-badge");
    const stream = frame.querySelector("ha-camera-stream");
    player._status = {connecting:false,playing:true};
    player._video = {paused:false,readyState:4};
    const notify = () => player.dispatchEvent(new CustomEvent("camera-stream-status-changed",
      {bubbles:true,composed:true,detail:player._status}));
    window.homeCount = window.fullscreenAttempts = 0;
    frame.querySelector(".control").onclick = () => {
      window.fullscreenAttempts++;
      Object.defineProperty(root, "fullscreenElement", {configurable:true,value:frame});
      document.dispatchEvent(new Event("fullscreenchange"));
    };
    window.switchTo = id => {
      stream.stateObj = info.stateObj = player.stateObj = states[id];
      controllers.forEach(controller => controller.hostUpdated?.());
      notify();
    };
    main.addEventListener("hass-more-info", event => {
      main.attachShadow({mode:"open"}).append(dialog);
      dialog.append(info);
      window.switchTo(event.detail.entityId);
    });
    await import("/ramili_talk/ramili-pip.js?ui=demo");
    await import("/ramili_talk/ramili-talk.js?ui=demo");
    const mounted = new Set();
    window.installGuard = () => {
      window[Symbol.for("ramili.video.guard")] = {attach(binding) {
        if (binding.camera !== rows[binding.slot]?.camera || binding.container !== frame ||
            binding.host !== player || binding.getHass() !== app.hass) throw Error("wrong dialog");
        mounted.add(binding);
        binding.onChange("stale");
        return () => mounted.delete(binding);
      }};
      window.dispatchEvent(new Event("ramili-video-guard-ready"));
    };
    window.updateVideo = status => [...mounted][0].onChange(status);
    window.snapshot = () => [mounted.size, [...mounted][0]?.slot || "", getComputedStyle(badge).visibility,
                             window.homeCount,window.fullscreenAttempts];
    window.replaceProfile = () => {
      rows.VRC400.camera = "camera.replacement";
      subscriptions.forEach(callback => callback());
    };
    window.closeInfo = () => {
      controllers.forEach(controller => controller.hostDisconnected?.());
      info.remove();
    };
    dialog.closeDialog = window.closeInfo;
    window.allowMini = () => {
      Object.defineProperty(root, "fullscreenElement", {configurable:true,value:null});
      document.documentElement.requestFullscreen = async () => {};
      frame.querySelector("[data-ramili-pip]").style.cssText = "display:block;width:44px;height:44px";
    };
    window.realMask = () => frame.querySelector(".ramili-video-mask");
    window.supplyFrames = () => {
      // HLS can decode an old buffered clip even when the source is dead.
      let counter = 0;
      stream.videoElement = {paused:false,readyState:4,currentSrc:"blob:local",
        getVideoPlaybackQuality:() => ({totalVideoFrames:++counter,droppedVideoFrames:0})};
    };
  });
  await page.waitForFunction(() => window.fullscreenAttempts === 1);
  // A late guard must not permit even one premature launch.
  await page.waitForTimeout(600);
  assert.equal(await page.evaluate(() => window.homeCount), 0);
  await page.evaluate(() => installGuard());
  await page.waitForTimeout(550);
  assert.deepEqual(await page.evaluate(() => snapshot()), [1,"VRC400","hidden",0,1]);
  await page.evaluate(() => updateVideo("live"));
  await page.waitForFunction(() => window.homeCount === 1);
  assert.deepEqual(await page.evaluate(() => snapshot()), [1,"VRC400","visible",1,1]);
  await page.evaluate(() => { updateVideo("offline"); replaceProfile(); });
  assert.deepEqual(await page.evaluate(() => snapshot()), [1,"VRC400","hidden",1,1]);
  await page.evaluate(() => switchTo("camera.other"));
  assert.deepEqual(await page.evaluate(() => snapshot()), [0,"","visible",1,1]);
  await page.evaluate(() => switchTo("camera.fixed"));
  await page.waitForFunction(() => snapshot()[1] === "RV100");
  assert.deepEqual(await page.evaluate(() => snapshot()), [1,"RV100","hidden",1,1]);
  await page.evaluate(async () => {
    switchTo("camera.other");
    await import("/ramili_talk/video-source.js?ui=demo");
    supplyFrames();
    switchTo("camera.fixed");
  });
  await page.waitForFunction(() => realMask()?.shadowRoot.querySelector("strong")?.textContent === "Видео не обновляется");
  assert.equal(await page.evaluate(() => snapshot()[2]), "hidden");
  await page.evaluate(() => { health.RV100.state = "live"; });
  await page.waitForFunction(() => realMask()?.hidden);
  assert.equal(await page.evaluate(() => snapshot()[2]), "visible");
  await page.evaluate(() => { health.RV100.state = "offline"; });
  await page.waitForFunction(() => realMask() && !realMask().hidden);
  assert.equal(await page.evaluate(() => snapshot()[2]), "hidden");
  await page.evaluate(() => { health.RV100.state = "live"; });
  await page.waitForFunction(() => realMask()?.hidden);
  await page.evaluate(() => allowMini());
  await page.locator("[data-ramili-pip]").click({delay:530,timeout:3000});
  const mini = page.locator("ramili-mini");
  await mini.waitFor({state:"attached",timeout:3000});
  await page.evaluate(() => {
    const root = document.querySelector("home-assistant").shadowRoot.querySelector("ramili-mini").shadowRoot;
    const stream = root.querySelector("ha-camera-stream");
    let count = 0;
    stream.videoElement = {readyState:4,getVideoPlaybackQuality:() => ({totalVideoFrames:++count,droppedVideoFrames:0})};
    stream.dispatchEvent(new CustomEvent("camera-stream-status-changed", {detail:{connecting:false}}));
  });
  const cover = mini.locator(".ramili-video-mask");
  await cover.waitFor({state:"hidden",timeout:5000});
  await page.evaluate(() => { health.RV100.state = "stale"; });
  await cover.waitFor({state:"visible",timeout:5000});
  await mini.locator("#close").click({timeout:3000});
  assert.equal(await mini.count(), 0);
  assert.equal(await page.evaluate(() => snapshot()[0]), 0);
  assert.equal(await page.evaluate(() => realMask()), null);
  assert.deepEqual(errors,[]);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || "/usr/bin/chromium",
    args:["--no-sandbox","--disable-background-networking"]});
  try {
    await run(browser);
    console.log("Ramili dialog guard, delayed readiness, stale PiP, handover and cleanup OK");
  } finally { await browser.close(); }
})().catch(error => {console.error(error);process.exitCode = 1;});
