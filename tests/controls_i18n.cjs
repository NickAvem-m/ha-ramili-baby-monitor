// Exercise the real control modules with an offline Companion and HA state.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = path.join(__dirname, "../custom_components/ramili_talk");
const tags = new Map();
const next = () => new Promise(resolve => setImmediate(resolve));
class Element {
  constructor(localName) { this.localName = localName; }
  attrs = new Map();
  listeners = new Map();
  nodes = new Map();
  controllers = new Set();
  children = [];
  dataset = {};
  style = {};
  classList = {toggle() {}};
  get options() { return this.children; }
  set innerHTML(value) {
    for (const [, id, key] of value.matchAll(/<[^<>]*?(?:id="([^"]*)"[^<>]*?)?data-i18n="([^"]+)"/g)) {
      this.getElementById(id || key).dataset.i18n = key;
    }
  }
  getElementById(id) {
    if (!this.nodes.has(id)) this.nodes.set(id, Object.assign(new Element(), {id, parentElement:this}));
    return this.nodes.get(id);
  }
  querySelector(sel) { return this.getElementById(sel.replace(/^#/, "")); }
  querySelectorAll(sel) {
    if (sel === "[data-i18n]") return [...this.nodes.values()].filter(el => el.dataset.i18n);
    if (sel === "button") return ["LEFT","UP","STOP","DOWN","RIGHT","ARM"].map(k => this.getElementById(k));
    return [];
  }
  attachShadow() { return this.shadowRoot = new Element(); }
  setAttribute(name, value) { this.attrs.set(name,value); }
  hasAttribute(name) { return this.attrs.has(name); }
  removeAttribute(name) { this.attrs.delete(name); }
  toggleAttribute(name, value) { value ? this.setAttribute(name,"") : this.removeAttribute(name); }
  addEventListener(name, fn) { this.listeners.set(name, fn); }
  removeEventListener(name) { this.listeners.delete(name); }
  addController(ctrl) { this.controllers.add(ctrl); }
  removeController(ctrl) { this.controllers.delete(ctrl); }
  update() { for (const ctrl of this.controllers) ctrl.hostUpdated?.(); }
  emit(name, event) { this.listeners.get(name)({isTrusted:true,stopPropagation(){},...event}); }
  dispatchEvent() {}
  getRootNode() { return this; }
  replaceChildren(...items) { this.children = items; }
  append(node) { node.parentNode = this; node.isConnected = true; this.children.push(node); }
  prepend(node) { this.append(node); }
  remove() { this.isConnected = false; }
}
const document = Object.assign(new Element(), {
  createElement: name => new Element(name), fullscreenEnabled:true, documentElement:{requestFullscreen:async()=>{}}
});
const window = new Element();
const app = document.querySelector("home-assistant");
app.attachShadow();
app.isConnected = true;
const context = vm.createContext({
  window, document, URL, AbortController, HTMLElement:Element, Option:class {
    constructor(text,value) { this.text = text; this.value = value; }
  }, location:{href:"https://example.invalid/"}, CustomEvent:class {},
  navigator:{userAgent:"Android Home Assistant/test"}, innerWidth:400, innerHeight:800,
  ResizeObserver:class {observe() {} disconnect() {}},
  customElements:{get:name=>tags.get(name), define:(name,cls)=>tags.set(name,cls),
    whenDefined:()=>new Promise(()=>{})},
  clearTimeout, clearInterval, setTimeout:(fn,delay)=>delay===2000 ? {poll:fn} : setTimeout(fn,delay)
});
for (const name of ["ramili-talk.js","ramili-ptz.js","ramili-pip.js"]) {
  const script = fs.readFileSync(path.join(root,name), "utf8");
  vm.runInContext(script.replace("import.meta.url", '"https://example.invalid/ramili_talk/ramili-pip.js"'), context);
}
const create = name => new (tags.get("ramili-"+name))();
const row = {name:"Белый шум", camera:"camera.nursery", play:"switch.music",
  melody:"select.track", mode:"select.mode"};
const ruSongs = ["Baby Music Box","Рапунцель","Спокойных Снов","Белый шум","Custom"];
const enSongs = ["Baby Music Box","Rapunzel","Sweet dreams","White noise","Custom"];
const ruModes = ["По кругу","Повтор одной","Вперемешку"];
const enModes = ["Repeat all","Repeat one","Shuffle"];
const selectState = options => ({state:options[1],attributes:{options}});
const states = {
  [row.camera]:{state:"idle",entity_id:row.camera}, [row.play]:{state:"on"},
  [row.melody]:selectState(ruSongs), [row.mode]:selectState(ruModes),
  "button.stop":{state:"unknown",attributes:{icon:"mdi:stop-circle-outline"}},
  "switch.private":{state:"off",attributes:{icon:"mdi:incognito"}}
};
const calls = [], writes = [];
let paired = true;
const hass = {
  states,user:{id:"test",is_admin:true},connection:new Element(),
  callWS:async data => {
    calls.push(data);
    switch (data.type) {
      case "ramili_talk/targets":
      case "ramili_talk/panel": return {RV100:row,RV100_2:{camera:"camera.second"}};
      case "ramili_talk/status": return {paired};
      case "ramili_talk/qr": return {image:"demo"};
      case "ramili_talk/poll": return {paired:false};
      case "ramili_talk/cancel": return {};
      default: throw Error(data.type);
    }
  },
  callService:async(domain,service,data,target) => {
    writes.push([domain,service,data.option,target.entity_id]);
    states[target.entity_id].state=data.option;
  }
};
const ru = {...hass, locale:{language:"ru-RU"}, config:{language:"en"}};
const en = {...ru,language:"fr"};
app.hass = hass;

async function testTalk() {
  const card = create("talk");
  card.setConfig({model:"RV100"});
  card.hass = hass;
  card.isConnected = true;
  card.connectedCallback();
  card.setExpanded(true);
  await next();
  assert.equal(card.button.textContent, "Talk");
  assert.equal(card.measureButton.textContent, "Measure latency");
  assert.equal(card.heading.textContent, "Белый шум · Talk and lullabies");
  assert.equal(card.playing.textContent, "Playing · Rapunzel");
  assert.deepEqual(card.melody.options.map(o=>o.text), enSongs);
  assert.deepEqual(card.mode.options.map(o=>o.text), enModes);
  assert.deepEqual(card.mode.options.map(o=>o.value), ruModes);
  await card.setMusic("melody",card.melody.options[3].value);
  assert.deepEqual(writes.pop(),["select","select_option","Белый шум",row.melody]);
  const count = calls.length;
  card.hass = ru;
  assert.equal(card.button.textContent, "Говорить");
  assert.equal(card.measureButton.textContent, "Измерить задержку");
  assert.equal(card.playing.textContent, "Играет · Белый шум");
  assert.deepEqual(card.melody.options.map(o=>o.text), ruSongs);
  assert.deepEqual(card.mode.options.map(o=>o.text), ruModes);
  assert.equal(calls.length,count);
  const bilingual = {...ru,states:{...states,[row.melody]:selectState(enSongs),[row.mode]:selectState(enModes)}};
  card.hass = bilingual;
  assert.deepEqual(card.melody.options.map(o=>o.text), ruSongs);
  assert.deepEqual(card.mode.options.map(o=>o.text), ruModes);
  assert.deepEqual(card.melody.options.map(o=>o.value), enSongs);
  card.hass = en;
  card.show("stop","live");
  card.lastDelay = {ms:122,spread:3};
  card.renderDelay();
  assert.match(card.delayResult.textContent,/122 ms/);
  card.hass = {...hass,config:{language:"ru"}};
  assert.equal(card.button.textContent,"Стоп");
  assert.match(card.status.textContent,/Говорите/);
  assert.match(card.delayResult.textContent,/122 мс/);
  paired = false;
  await card.readStatus();
  card.region.value = "we";
  await card.pair();
  assert.equal(calls.at(-1).language,"ru");
  assert.equal(calls.at(-1).region,"we");
  assert.match(card.status.textContent,/Сканировать/);
  card.hass = en;
  assert.match(card.status.textContent,/Scan/);
  await card.pollTimer.poll();
  assert.equal(calls.at(-1).type,"ramili_talk/poll");
  assert.equal(calls.at(-1).language,"en");
  card.isConnected = false;
  card.disconnectedCallback();
  const editor = create("talk-editor");
  editor.setConfig({model:"RV100_2"});
  editor.hass = hass;
  await next();
  assert.deepEqual(editor.select.options.map(o=>o.text),["Белый шум","RV100 #2"]);
  editor.hass = ru;
  assert.equal(editor.querySelector("span").textContent,"Камера");
  assert.equal(editor.select.options[1].text,"RV100 №2");
  assert.equal(editor.select.value,"RV100_2");
  app.hass = ru;
  assert.equal(window.customCards[0].name,"Ramili · Рация");
  app.hass = en;
  assert.equal(window.customCards[0].name,"Ramili · Talk");
}
async function testDisabledTalk() {
  const card = create("talk"), conn = new Element();
  let event;
  conn.subscribeMessage = async (callback,{type}) => {
    assert.equal(type,"ramili_talk/subscribe_video");
    event = callback;
    return () => {};
  };
  const blocked = {video_disabled:true,name:"Луна"};
  const map = {RV100:blocked,VRC400:blocked};
  const requests = [];
  const ha = {...ru,connection:conn,callWS:async msg=>{
    requests.push(msg.type);
    return msg.type==="ramili_talk/targets" ? map : {paired:true};
  }};
  card.setConfig({model:"RV100"});
  card.hass = ha;
  card.isConnected = true;
  card.connectedCallback();
  card.setExpanded(true);
  await next();
  assert.equal(card.heading.textContent,"Луна · Рация недоступна");
  assert.match(card.status.textContent,/Настройки → Система → Исправления/);
  assert.ok(card.button.disabled && card.music.hidden);
  assert.ok(requests.length && requests.every(t=>t==="ramili_talk/targets"));
  map.RV100 = row;
  event();
  await next();
  assert.equal(card.ids.camera,row.camera);
  assert.equal(requests.at(-1),"ramili_talk/status");
  assert.ok(!card.button.disabled && !card.music.hidden);
  map.RV100 = blocked;
  event();
  await next();
  assert.equal(requests.at(-1),"ramili_talk/targets");
  assert.ok(!card.ids.camera && card.button.disabled && card.music.hidden);
  card.isConnected = false;
  card.disconnectedCallback();
}
function testPtz() {
  const bar = create("ptz-controls"), dock = create("ptz-dock");
  for (const el of [bar,dock]) {
    el.setConfig({model:"RV100",camera:row.camera,stop:"button.stop",privacy:"switch.private"});
    el.hass = hass;
    el.connectedCallback();
  }
  const up = bar.shadowRoot.getElementById("UP");
  assert.equal(up.title,"Up");
  assert.equal(dock.fold.title,"Hide joystick");
  bar.remote.note("forbidden");
  assert.match(bar.note.textContent,/permission/);
  bar.hass = ru;
  assert.equal(up.attrs.get("aria-label"),"Вверх");
  assert.equal(dock.fold.title,"Свернуть джойстик");
  assert.match(dock.note.textContent,/Нет прав/);
  bar.hass = {...en,states:{...states,"switch.private":{...states["switch.private"], state:"on"}}};
  assert.equal(bar.note.textContent,"Privacy mode");
  bar.disconnectedCallback();
  dock.disconnectedCallback();
}
async function testPip() {
  const info = new Element("more-info-camera"), player = new Element("ha-camera-player");
  info.stateObj = player.stateObj = states[row.camera];
  player.isConnected = true;
  player.host = info;
  const frame = player.attachShadow().querySelector(".player");
  const controls = new Element();
  controls.querySelectorAll = () => [new Element()];
  let talking = true;
  frame.querySelector = sel => sel.startsWith(".overlay") ? controls :
    sel.startsWith("ramili-talk") && talking ? {call:true} : null;
  window.emit("camera-stream-status-changed",{composedPath:()=>[player,info]});
  await next();
  const button = controls.children[0], note = frame.children[0];
  assert.match(button.label,/System PiP/);
  button.emit("click");
  assert.match(note.textContent,/End the talk session/);
  app.hass = ru;
  app.update();
  assert.match(button.title,/Системный PiP/);
  assert.match(note.textContent,/рации/);
  talking = false;
  const dialog = {localName:"ha-more-info-dialog",isConnected:true,closeDialog(){}};
  button.emit("pointerdown",{pointerId:1,isPrimary:true,button:0,timeStamp:0});
  button.emit("pointerup",{pointerId:1,timeStamp:500,composedPath:()=>[dialog]});
  const mini = app.shadowRoot.children[0].shadowRoot;
  const status = mini.getElementById("status"), sound = mini.getElementById("sound");
  assert.equal(status.textContent,"Подключение…");
  mini.querySelector("ha-camera-stream").emit("camera-stream-status-changed",{detail:{disconnected:true}});
  assert.equal(status.textContent,"Нет связи");
  app.hass = en;
  app.update();
  assert.equal(status.textContent,"Disconnected");
  assert.equal(sound.attrs.get("aria-label"),"Unmute");
  sound.onclick();
  assert.equal(sound.attrs.get("aria-label"),"Mute");
  mini.getElementById("close").onclick();
  player.isConnected = false;
  player.update();
  assert.equal(app.controllers.size,0);
}
(async()=>{
  await testTalk();
  await testDisabledTalk();
  testPtz();
  await testPip();
  assert.deepEqual(writes,[]);
  console.log("Talk, PTZ and PiP localization passed");
})().catch(error=>{console.error(error);process.exit(1);});
