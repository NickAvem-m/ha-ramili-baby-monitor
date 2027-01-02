// node tests/pip_notification.cjs
// Offline Android Companion simulation. No live HA, video stream or Android intents.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const root = path.resolve(__dirname, "../custom_components/ramili_talk");
const first = "camera.nursery";
const second = "camera.portable";
const start = "https://example.invalid/monitor?keep=1&ramili-view=RV100";
const tick = () => new Promise(resolve => setImmediate(resolve));

// Let HA and the camera resolve promises between timer callbacks.
function clock() {
  let now = 100000;
  const tasks = new Map();
  return {
    Date: class extends Date { static now() { return now; } },
    setTimeout(fn, delay = 0) {
      const key = {};
      tasks.set(key, {at:now + delay, fn});
      return key;
    },
    clearTimeout: key => tasks.delete(key),
    async advance(ms) {
      const end = now + ms;
      await tick();
      for (;;) {
        const next = [...tasks].filter(([, task]) => task.at <= end)
          .sort((a, b) => a[1].at - b[1].at)[0];
        if (!next) break;
        tasks.delete(next[0]);
        now = next[1].at;
        next[1].fn();
        await tick();
      }
      now = end;
    }
  };
}

class Element extends EventTarget {
  constructor(name) { super(); this.localName = name; }
  isConnected = true;
  controllers = new Set();
  dataset = {};
  attrs = new Map();
  children = [];
  style = {};
  addController(item) { this.controllers.add(item); }
  removeController(item) { this.controllers.delete(item); }
  update() { this.controllers.forEach(c => c.hostUpdated?.()); }
  setAttribute(name, value) { this.attrs.set(name, value); }
  hasAttribute(name) { return this.attrs.has(name); }
  removeAttribute(name) { this.attrs.delete(name); }
  querySelector() { return null; }
  append(item) { item.parentNode = this; this.children.push(item); }
  prepend(item) {
    if (item.parentNode) item.remove();
    item.isConnected = this.isConnected;
    item.nextElementSibling = this.children[0];
    item.parentNode = this;
    this.children.unshift(item);
  }
  remove() {
    this.isConnected = false;
    if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(c => c !== this);
    this.parentNode = null;
  }
  tap() {
    const event = new Event("click");
    Object.defineProperty(event, "isTrusted", {value:true});
    this.dispatchEvent(event);
  }
}

function companion(query, options = {}) {
  const timers = clock();
  const document = new Element("document"), window = new Element("window");
  const app = new Element("home-assistant"), main = new Element("home-assistant-main");
  const info = new Element("more-info-camera"), player = new Element("ha-camera-player");
  const frame = new Element("div");
  let controls;
  const rows = {RV100:{camera:first,privacy:"switch.private"}, VRC400:{camera:second,privacy:"switch.private"}};
  const states = Object.fromEntries([first,second].map(entity_id => [entity_id, {entity_id,state:"streaming",attributes:{}}]));
  states["switch.private"] = {entity_id:"switch.private",state:options.privacy ?? "off",attributes:{}};
  const opened = [], attempts = [], intents = [], checks = [], unexpected = [];
  const subscriptions = new Set();
  app.hass = {
    states, user:{id:"demo"}, language:"en", connection:Object.assign(new EventTarget(),{connected:true}),
    async callWS({type, model}) {
      if (type === "ramili_talk/targets" || type === "ramili_talk/panel") return rows;
      if (type === "ramili_talk/status") {
        checks.push(model);
        return options.status ?? {busy:false,paired:true};
      }
      unexpected.push(type);
      throw Error(type);
    }
  };
  app.hass.connection.subscribeMessage = async (handler, message) => {
    if (message.type === "frontend/subscribe_extra_js") return () => {};
    assert.equal(message.type, "ramili_talk/subscribe_video");
    subscriptions.add(handler);
    return () => subscriptions.delete(handler);
  };
  app.shadowRoot = {querySelector: sel => sel === "home-assistant-main" ? main : null};
  document.querySelector = sel => sel === "home-assistant" ? app : null;
  document.createElement = name => new Element(name);
  document.hidden = false;
  document.fullscreenEnabled = true;
  // Only simulate the PiP controller. Talkback's own UI is tested in controls_i18n.cjs.
  info.hass = app.hass;
  player.getRootNode = () => ({host:info});
  player.shadowRoot = new Element();
  player.shadowRoot.querySelector = sel => sel === ".player" ? frame : null;
  player._status = {playing:true,connecting:false,disconnected:false,unavailable:false,...options.stream};
  if (options.loading) {
    Object.assign(player._status,{connecting:true,playing:false});
    player._video = Object.assign(new Element("video"),{paused:true,readyState:0});
  }
  const play = () => {
    Object.assign(player._status,{connecting:false,playing:true});
    Object.assign(player._video,{paused:false,readyState:4});
    player._video.dispatchEvent(new Event("playing"));
    player.update();
  };
  frame.querySelector = sel => sel.startsWith(".overlay") ? controls :
    sel === "ramili-talk[compact]" && options.talking ? {call:true} : null;
  // The player can redraw just its overlay while the camera and .player stay mounted.
  function redrawControls(gap = false) {
    if (controls) {
      controls.isConnected = false;
      for (const item of controls.children) item.isConnected = false;
      controls = null;
      if (gap) player.update();
    }
    controls = new Element("div");
    const fsButton = new Element("ha-icon-button");
    controls.querySelectorAll = () => [fsButton];
    controls.append(fsButton);
    fsButton.matches = sel => sel === "ha-icon-button.control";
    fsButton.click = () => attempts.push(fsButton.isConnected ? player.stateObj.entity_id : "detached");
    player.update();
  }
  redrawControls();
  const fullscreen = () => {
    player.shadowRoot.fullscreenElement = frame;
    document.dispatchEvent(new Event("fullscreenchange"));
  };
  const show = id => {
    info.stateObj = player.stateObj = states[id];
    player.update();
    const status = new Event("camera-stream-status-changed");
    status.composedPath = () => [player, info, main, app];
    window.dispatchEvent(status);
  };
  // Node's EventTarget has no DOM tree. Deliver the same event to the
  // window's capture handlers before the main view opens its dialog.
  main.dispatchEvent = event => {
    window.dispatchEvent(event);
    return EventTarget.prototype.dispatchEvent.call(main,event);
  };
  main.addEventListener("hass-more-info", e => {
    opened.push(e.detail.entityId);
    show(e.detail.entityId);
  });
  const location = window.location = {
    href:start + query + "#page",
    assign(url) {
      // Record even invalid attempts. The production handler catches navigation errors.
      intents.push({
        id:player.stateObj.entity_id, fullscreen:player.shadowRoot.fullscreenElement === frame,
        home:url.includes("android.intent.category.HOME")
      });
    }
  };
  const history = {state:{view:3}, replaceState(state, _, url) {
    assert.equal(state, history.state);
    location.href = String(url);
  }};
  const context = vm.createContext({
    ...timers, window, document, location, history, URL, HTMLElement:Element, AbortController, cancelAnimationFrame(){},
    Event, CustomEvent:class extends Event {
      constructor(name, init) { super(name,init); this.detail = init?.detail; }
    },
    navigator:{userAgent:"Android Home Assistant/test"},
    customElements:{get(){},define(){},whenDefined:()=>new Promise(()=>{})}
  });
  for (const file of ["ramili-pip.js","ramili-talk.js"]) {
    const source = fs.readFileSync(path.join(root,file),"utf8");
    vm.runInContext(source.replaceAll("import.meta.url", JSON.stringify("https://example.invalid/ramili_talk/"+file)),
      context, {filename:file});
  }
  return {
    ...timers, window, document, player, frame, location, opened, attempts, intents, checks, unexpected,
    show, fullscreen, play, redrawControls, hass:app.hass, rows,
    sourceChanged: () => { for (const handler of subscriptions) handler(); },
    pip: () => controls.children.find(item => "ramiliPip" in item.dataset),
    retry: () => frame.children.find(item => item.className==="ramili-pip-retry" && !item.hidden)
  };
}

async function open(query, options = {}) {
  const phone = companion(query, options);
  await phone.advance(0);
  assert.deepEqual(phone.opened,[first]);
  assert.equal(phone.location.href,"https://example.invalid/monitor?keep=1#page");
  if (!options.stream?.unavailable) assert.ok(phone.pip(), "camera player exposes the native PiP control");
  // WebView may emit multiple lifecycle events for a single deep link.
  for (const name of ["pageshow","location-changed","popstate"]) phone.window.dispatchEvent(new Event(name));
  phone.player.update();
  await phone.advance(0);
  assert.deepEqual(phone.opened,[first]);
  assert.deepEqual(phone.unexpected,[]);
  return phone;
}

async function testControlRedraw(gap) {
  const waiting = await open("&ramili-pip=1",{loading:true});
  assert.deepEqual(waiting.attempts,[first], "request fullscreen even while connecting");
  waiting.redrawControls(gap);
  waiting.fullscreen();
  await waiting.advance(2200);
  assert.ok(waiting.pip(), "PiP control should reattach to the new overlay");
  assert.deepEqual(waiting.attempts,[first], "keep the pending launch through an overlay redraw");
  assert.deepEqual(waiting.intents,[], "fullscreen alone does not mean a live stream");
  waiting.play();
  await waiting.advance(379);
  assert.deepEqual(waiting.intents,[], "give the live fullscreen player time to settle");
  await waiting.advance(300);
  assert.deepEqual(waiting.intents,[{id:first,fullscreen:true,home:true}]);
  assert.deepEqual(waiting.checks,["RV100","RV100"], "recheck talkback after slow startup");

  const denied = await open("&ramili-pip=1");
  denied.frame.dispatchEvent(new Event("fullscreenerror"));
  assert.ok(denied.retry());
  denied.redrawControls(gap);
  await denied.advance(500);
  assert.deepEqual(denied.attempts,[first], "redrawing controls must not repeat an automatic attempt");
  assert.ok(denied.retry(), "preserve the manual action after an overlay redraw");
  denied.retry().tap();
  await denied.advance(0);
  assert.deepEqual(denied.attempts,[first,first], "manual retry uses the new fullscreen control");
  assert.deepEqual(denied.intents,[]);
  denied.fullscreen();
  await denied.advance(1000);
  assert.deepEqual(denied.intents,[{id:first,fullscreen:true,home:true}]);
  assert.deepEqual(denied.checks,["RV100","RV100"], "recheck talkback even on a fast manual retry");
}

async function testVideoBinding() {
  const blocked = companion("&ramili-pip=1");
  blocked.rows.RV100 = {video_disabled:true,name:"Demo"};
  await blocked.advance(31000);
  assert.deepEqual(blocked.opened,[]);
  assert.deepEqual(blocked.intents,[]);
  assert.deepEqual(blocked.checks,[]);
  assert.ok(!blocked.location.href.includes("ramili-view"));
  for (const initial of [{state:"unavailable"}, {state:"unknown"}, {attributes:{restored:true}}]) {
    const phone = companion("&ramili-pip=1");
    Object.assign(phone.hass.states[first], initial);
    await phone.advance(1000);
    assert.deepEqual(phone.opened,[], "never open a restored or unavailable camera");
    const next = "camera.returned";
    phone.hass.states[next] = {state:"idle",entity_id:next};
    phone.rows.RV100.camera = next;
    await phone.advance(1500);
    assert.deepEqual(phone.opened,[next]);
    assert.deepEqual(phone.attempts,[next]);
  }
  const stale = await open("&ramili-pip=1",{loading:true});
  stale.fullscreen();
  stale.rows.RV100.camera = "camera.replaced";
  stale.sourceChanged();
  await stale.advance(0);
  stale.play();
  await stale.advance(30000);
  assert.deepEqual(stale.intents,[], "do not launch PiP with an outdated camera binding");
  assert.deepEqual(stale.opened,[first], "do not open a second stream");
}

async function testEarlyFullscreen() {
  const slow = await open("&ramili-pip=1",{loading:true});
  assert.deepEqual(slow.checks,["RV100"]);
  assert.deepEqual(slow.attempts,[first]);
  slow.fullscreen();
  await slow.advance(6500);
  assert.deepEqual(slow.intents,[]);
  // The player can report playback before a frame has actually been decoded.
  Object.assign(slow.player._status,{connecting:false,playing:true});
  slow.player.update();
  await slow.advance(750);
  assert.deepEqual(slow.intents,[], "a paused, unready video cannot launch HOME");
  slow.play();
  await slow.advance(379);
  assert.deepEqual(slow.intents,[]);
  await slow.advance(30000);
  assert.deepEqual(slow.intents,[{id:first,fullscreen:true,home:true}]);
  assert.deepEqual(slow.checks,["RV100","RV100"]);
  assert.deepEqual(slow.attempts,[first], "stream updates must not repeat fullscreen");

  const retry = await open("&ramili-pip=1",{loading:true});
  retry.frame.dispatchEvent(new Event("fullscreenerror"));
  assert.ok(retry.retry(), "manual fallback is available before video starts");
  retry.retry().tap();
  assert.deepEqual(retry.attempts,[first,first], "use the tap immediately for fullscreen");
  retry.fullscreen();
  await retry.advance(1800);
  assert.deepEqual(retry.intents,[]);
  retry.play();
  await retry.advance(379);
  assert.deepEqual(retry.intents,[]);
  await retry.advance(30000);
  assert.deepEqual(retry.intents,[{id:first,fullscreen:true,home:true}]);
  assert.deepEqual(retry.attempts,[first,first]);
  assert.deepEqual(retry.checks,["RV100","RV100"]);

  // The last status response can arrive after the video has already stopped.
  const late = {loading:true};
  const stopped = await open("&ramili-pip=1",late);
  stopped.fullscreen();
  await stopped.advance(1400);
  let reply;
  late.status = new Promise(resolve => { reply = resolve; });
  stopped.play();
  await stopped.advance(700);
  assert.deepEqual(stopped.checks,["RV100","RV100"]);
  assert.deepEqual(stopped.intents,[]);
  stopped.player._video.paused = true;
  reply({busy:false});
  await stopped.advance(700);
  stopped.play();
  await stopped.advance(13000);
  assert.deepEqual(stopped.intents,[], "a stale status response cannot background a stopped player");
  assert.deepEqual(stopped.attempts,[first]);

  for (const [reason, delay, change] of [
    ["expired request",12001,()=>{}],
    ["talkback started",1800,(_,options)=>{options.status={busy:true};}],
    ["changed camera",1800,phone=>phone.show(second)],
    ["privacy enabled",1800,phone=>{phone.hass.states["switch.private"].state="on";}],
    ["hidden page",1800,phone=>{
      phone.document.hidden = true;
      phone.document.dispatchEvent(new Event("visibilitychange"));
    }],
    ["left fullscreen",1800,phone=>{
      phone.player.shadowRoot.fullscreenElement = null;
      phone.document.dispatchEvent(new Event("fullscreenchange"));
    }]
  ]) {
    const options = {loading:true};
    const phone = await open("&ramili-pip=1",options);
    assert.deepEqual(phone.attempts,[first]);
    phone.fullscreen();
    await phone.advance(delay);
    change(phone,options);
    phone.play();
    await phone.advance(30000);
    assert.deepEqual(phone.intents,[], "do not leave HA after " + reason);
    assert.deepEqual(phone.attempts,[first], "no repeat attempt after " + reason);
    assert.ok(!phone.retry(),reason);
  }
}

(async () => {
  for (const query of ["","&ramili-pip=yes","&ramili-pip=1&ramili-pip=1"]) {
    const regular = await open(query);
    await regular.advance(30000);
    assert.deepEqual(regular.attempts,[], "regular notification for " + query);
    assert.deepEqual(regular.intents,[]);
    assert.deepEqual(regular.checks,[]);
  }

  const accepted = await open("&ramili-pip=1");
  assert.deepEqual(accepted.attempts,[first]);
  assert.deepEqual(accepted.intents,[]);
  accepted.fullscreen();
  accepted.window.dispatchEvent(new Event("ramili-notification-pip"));
  accepted.player.update();
  await accepted.advance(379);
  assert.deepEqual(accepted.intents,[]);
  await accepted.advance(30000);
  assert.deepEqual(accepted.intents,[{id:first,fullscreen:true,home:true}]);
  assert.deepEqual(accepted.attempts,[first]);
  assert.deepEqual(accepted.checks,["RV100"]);
  assert.ok(!accepted.retry());

  for (const [reason, options] of [
    ["talkback on this device", {talking:true}],
    ["busy camera", {status:{busy:true}}],
    ["privacy", {privacy:"on"}],
    ["unknown privacy", {privacy:"unavailable"}],
    ["unavailable stream", {stream:{unavailable:true}}],
    ["busy while loading", {loading:true,status:{busy:true}}],
    ["privacy while loading", {loading:true,privacy:"on"}]
  ]) {
    const blocked = await open("&ramili-pip=1",options);
    await blocked.advance(30000);
    assert.deepEqual(blocked.attempts,[],reason);
    assert.deepEqual(blocked.intents,[],reason);
    assert.ok(!blocked.retry(),reason);
  }

  let reply;
  const status = new Promise(resolve => { reply = resolve; });
  const stale = await open("&ramili-pip=1",{status});
  assert.deepEqual(stale.checks,["RV100"]);
  assert.deepEqual(stale.attempts,[], "wait for status before requesting fullscreen");
  stale.hass.user = {id:"other"};
  reply({busy:false});
  await stale.advance(30000);
  assert.deepEqual(stale.attempts,[],"another signed-in user cannot inherit a request");
  assert.deepEqual(stale.intents,[]);

  const failed = await open("&ramili-pip=1");
  failed.frame.dispatchEvent(new Event("fullscreenerror"));
  assert.ok(failed.retry(),"offer a manual action immediately on fullscreenerror");
  await failed.advance(4000);
  assert.deepEqual(failed.attempts,[first]);
  assert.deepEqual(failed.intents,[]);

  const rejected = await open("&ramili-pip=1");
  await rejected.advance(3500);
  rejected.player.update();
  assert.deepEqual(rejected.attempts,[first], "try only once without a user gesture");
  assert.deepEqual(rejected.intents,[], "denied fullscreen must never trigger HOME");
  assert.ok(rejected.retry(), "offer a manual PiP action after denial");
  rejected.retry().tap();
  await rejected.advance(0);
  assert.deepEqual(rejected.attempts,[first,first], "manual PiP stays usable after denial");
  rejected.fullscreen();
  await rejected.advance(1000);
  assert.deepEqual(rejected.intents,[{id:first,fullscreen:true,home:true}]);
  assert.deepEqual(rejected.checks,["RV100","RV100"]);

  for (const [reason, change] of [
    ["camera change", phone => phone.show(second)],
    ["stream loss", phone => { phone.player._status.unavailable = true; }],
    ["privacy enabled", phone => { phone.hass.states["switch.private"].state = "on"; }],
    ["hidden page", phone => {
      phone.document.hidden = true;
      phone.document.dispatchEvent(new Event("visibilitychange"));
    }],
    ["navigation", phone => {
      phone.location.href = "https://example.invalid/other";
      phone.window.dispatchEvent(new Event("location-changed"));
    }]
  ]) {
    const switched = await open("&ramili-pip=1");
    await switched.advance(200);
    assert.deepEqual(switched.attempts,[first]);
    switched.fullscreen();
    change(switched);
    await switched.advance(30000);
    assert.deepEqual(switched.attempts,[first], "no second automatic attempt after " + reason);
    assert.deepEqual(switched.intents,[], "no delayed HOME after " + reason);
  }
  await testControlRedraw(false);
  await testControlRedraw(true);
  await testEarlyFullscreen();
  await testVideoBinding();
  console.log("Offline Android notification PiP checks passed");
})().catch(error => {console.error(error);process.exitCode=1;});
