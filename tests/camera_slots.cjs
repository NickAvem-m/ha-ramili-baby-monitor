// Render the actual panel logic with a fake HA card factory. No browser or network.
const assert = require("node:assert/strict");
const tags = new Map();
globalThis.customElements = {
  define: (tag, cls) => tags.set(tag, cls), get: tag => tags.get(tag),
  whenDefined: () => Promise.resolve()
};
class Element {
  attachShadow() { return this.shadowRoot = new Element(); }
  children = [];
  replaceChildren(...items) { this.children = items; }
  append(...items) { for (const item of items) this.insertBefore(item,null); }
  insertBefore(item, next) {
    const index = next ? this.children.indexOf(next) : this.children.length;
    assert.ok(index >= 0);
    this.children.splice(index,0,item);
    if (typeof item === "object") item.parentNode = this;
  }
  remove() {
    if (!this.parentNode) return;
    const siblings = this.parentNode.children;
    siblings.splice(siblings.indexOf(this),1);
    this.parentNode = null;
  }
  showModal() { this.open = true; }
  close() { this.open = false; this.onclose?.(); }
  replaceWith(item) { this.parentNode.insertBefore(item,this); this.remove(); }
  listeners = {};
  addEventListener(type, fn) { (this.listeners[type] ??= []).push(fn); }
  removeEventListener(type, fn) {
    this.listeners[type] = (this.listeners[type] || []).filter(f => f !== fn);
  }
  fire(type, data = {}) {
    const event = {type, isTrusted:true, button:0, pointerId:1, target:this,
      stopPropagation() {}, preventDefault() {}, ...data};
    for (const fn of this.listeners[type] || []) fn(event);
  }
  dispatchEvent(event) { this.fire(event.type, {detail:event.detail}); }
  getRootNode() { return this; }
  getElementById(id) { return this[id] ??= Object.assign(new Element(), {id}); }
  querySelector(id) { return this.getElementById(id); }
  querySelectorAll(selector) {
    return selector === "button" ? ["UP","DOWN","LEFT","RIGHT","STOP","ARM"].map(id => this.getElementById(id)) : [];
  }
  getBoundingClientRect() { return {x:0,y:0,left:0,top:0,width:100,height:100}; }
  setPointerCapture() {}
  toggleAttribute() {}
  setAttribute() {}
  hasAttribute() { return false; }
  classList = {add() {}, toggle() {}};
  style = {setProperty() {}};
}
globalThis.HTMLElement = Element;
globalThis.document = Object.assign(new Element(), {
  createComment: () => new Element(), createElement: () => new Element()
});
globalThis.window = Object.assign(new Element(), {
  loadCardHelpers: async () => ({createCardElement: spec => Object.assign(new Element(), {spec})})
});
require("../custom_components/ramili_talk/ramili-ptz.js");
require("../custom_components/ramili_talk/panel.js");

const slots = ["RV100","VRC400","RV100_2","VRC400_2"];
const mapping = {presets:{RV100_2:["right", "left"]}};
const states = {};
for (const [i, slot] of slots.entries()) {
  const camera = "camera.cam" + i;
  mapping[slot] = {
    camera, privacy:"switch.cam" + i, ptz_stop:"button.stop" + i, ptz_scripts:["script.pad" + i],
    volume:"number.volume" + i, nightlight:"light.night" + i
  };
  states[camera] = {state:"idle"};
}
async function renderPanel(config, user) {
  const panel = new (tags.get("ramili-panel"))();
  panel.ha = {states, user, language:"ru", callWS:async () => mapping};
  panel.setConfig(config);
  panel.isConnected = true;
  await panel.load();
  return panel.childrenHA.map(card => card.spec);
}
async function render(config) {
  return (await renderPanel(config)).filter(spec => spec.type === "vertical-stack");
}
function ptzCards({cards}) {
  const video = cards.find(card => card.type === "custom:ramili-video-source").card;
  return [...cards, ...video.elements].filter(card => card.type.startsWith("custom:ramili-ptz-"));
}
async function testLocalization() {
  const panel = new (tags.get("ramili-panel"))();
  const data = {RV100:{camera:"camera.cam0",name:"Звук",melody:"select.melody",repeat:"select.repeat",
    volume:"number.volume",nightlight:"light.night",lullaby:"switch.lullaby"},notifications:"select.alerts"};
  const modes = ["Выключено","Только дома","Все","Только Мама"];
  const calls = [];
  const ha = {states:{...states,"select.alerts":{state:modes[2],attributes:{options:modes}}},
    locale:{language:"fr"},config:{language:"ru"},callWS:async()=>data,
    callService:async(...args)=>calls.push(args)};
  panel.ha = ha;
  panel.isConnected = true;
  panel.setConfig({view:"monitor"});
  await panel.load();
  const [heading, alerts] = panel.childrenHA.map(c=>c.spec);
  assert.equal(heading.heading, "Cameras · Baby monitors");
  assert.equal(alerts.type, "custom:ramili-choice");
  const choice = new (tags.get("ramili-choice"))();
  choice.setConfig(alerts);
  choice.hass = ha;
  assert.deepEqual(choice.select.children.map(o=>o.textContent),["Off","Home only","All","Only Мама"]);
  choice.select.value = modes[3];
  await choice.change();
  assert.deepEqual(calls.splice(0), [["select","select_option",{entity_id:"select.alerts",option:"Только Мама"}]]);
  choice.select.value = "Only Мама";
  await choice.change();
  assert.deepEqual(calls, []);
  panel.setConfig({view:"settings"});
  await panel.load();
  let cards = panel.childrenHA[0].spec.cards;
  assert.equal(cards[0].heading,"Звук"); // user name that also occurs as a caption
  assert.ok(cards.some(c => c.name === "Lullaby"));
  assert.equal(cards.find(c=>c.type==="entities").entities[0].type,"custom:ramili-choice");
  panel.hass = {...ha, language:"ru-RU"};
  await panel.load();
  cards = panel.childrenHA[0].spec.cards;
  assert.ok(cards.some(c => c.name === "Колыбельная"));
  assert.equal(cards.find(c=>c.type==="entities").entities[0].type,undefined);
  data.english_profiles = ["RV100"];
  await panel.load();
  assert.equal(panel.childrenHA[0].spec.cards.find(c=>c.type==="entities").entities[0].type,"custom:ramili-choice");
  const editor = new (tags.get("ramili-panel-editor"))();
  editor.setConfig({view:"monitor"});
  editor.hass = ha;
  assert.equal(editor.form.schema[0].selector.select.options[0].label,"Monitor");
  editor.hass = {...ha,language:"ru"};
  assert.equal(editor.form.schema[0].selector.select.options[0].label,"Монитор");
}

async function testTimer(spec) {
  const timer = new (tags.get("ramili-lullaby-timer"))();
  const calls = [];
  let seconds = 0, duration = 15;
  const conn = new Element();
  const ha = {
    connection:conn, user:{id:"a"}, language:"ru", states:{[spec.entity]:{state:"off"}},
    callWS:async data => {
      calls.push(data);
      if ("minutes" in data) seconds = data.minutes * 60;
      if ("default_minutes" in data) duration = data.default_minutes;
      return {default_minutes:duration,remaining:seconds};
    }
  };
  assert.throws(() => timer.setConfig({...spec, model:"VRC400_01"}));
  timer.setConfig(spec);
  timer.hass = ha;
  timer.isConnected = true;
  timer.connectedCallback();
  const message = {type:"ramili_talk/lullaby_timer", model:spec.model, camera:spec.camera, entity:spec.entity};
  await Promise.resolve();
  assert.deepEqual(calls.splice(0), [message]);
  assert.match(timer.$("#status").textContent, /15 мин/);
  assert.equal(timer.$("#presets").hidden, false);
  assert.equal(timer.input.max, "720");
  assert.equal(timer.$("#cancel").textContent, "Без таймера");
  for (const bad of [0.5,-1,721,"15",null,NaN]) await timer.request(bad);
  for (const value of [30,720,0,15]) {
    const change = timer.request(value);
    assert.equal(timer.configuring, true);
    await change;
    assert.equal(timer.configuring, false);
    assert.equal(timer.defaultMinutes, value);
    assert.equal(timer.$("#cancel").hidden, value === 0);
    assert.equal(timer.deadline, 0);
  }
  assert.deepEqual(calls.splice(0), [30,720,0,15].map(default_minutes=>({...message,default_minutes})));
  assert.equal(ha.states[spec.entity].state, "off"); // Never start playback.
  ha.states[spec.entity].state = "on";
  timer.hass = ha;
  await Promise.resolve();
  for (let i=0; i<10; i++) timer.hass = ha;
  assert.deepEqual(calls.splice(0), [message]);
  assert.equal(timer.input.max,"180");
  for (const bad of [0.5,-1,181,"15",null,NaN]) await timer.request(bad);
  await timer.request(20);
  assert.match(timer.$("#status").textContent, /20:00/);
  await timer.request(180);
  assert.match(timer.$("#status").textContent, /03:00:00/);
  await timer.request(0);
  assert.deepEqual(calls.splice(0), [20,180,0].map(minutes=>({...message,minutes})));
  assert.equal(duration,15);
  assert.equal(timer.$("#cancel").hidden, true);
  conn.fire("disconnected");
  await timer.request(15);
  assert.equal(calls.length, 0);
  conn.fire("ready");
  await Promise.resolve();
  assert.deepEqual(calls.splice(0), [message]);
  timer.preview = true;
  await timer.request(15);
  assert.equal(calls.length, 0);
  timer.preview = false;
  let finish;
  timer.hass = {...ha, callWS:() => new Promise(resolve => {finish = resolve;})};
  const old = timer.request(30);
  timer.hass = {...ha,user:{id:"b"}};
  await Promise.resolve();
  finish({default_minutes:90,remaining:1800});
  await old;
  assert.equal(timer.$("#cancel").hidden, true);
  assert.equal(timer.defaultMinutes, 15);
  timer.hass = {...ha,callWS:async () => {throw Error();}};
  await Promise.resolve();
  assert.equal(timer.$("#retry").hidden, false);
  assert.equal(timer.$("#presets").hidden, true);
  timer.isConnected = false;
  timer.disconnectedCallback();
  assert.equal(conn.listeners.ready.length, 0);
}
async function testDynamicCards() {
  // Slots are not renumbered when a camera is absent.
  for (const model of ["RV100_13","VRC400_3","RV100_3","RV100_1","RV100_03","rv100","RV100_0"]) {
    const ref = model.toLowerCase();
    mapping[model] = {camera:"camera."+ref, lullaby:"switch."+ref,
      ptz_stop:"button."+ref, privacy:"switch.privacy_"+ref, temperature:"sensor."+ref};
    states[mapping[model].camera] = {state:"idle"};
  }
  mapping.ptz.push("RV100_3","RV100_13");
  const extra = ["RV100_3","VRC400_3","RV100_13"];
  const cards = await render({ptz_script:"script.pad0",ptz_script_2:"script.pad2"});
  assert.deepEqual(cards.map(s => s.cards.find(c=>c.type==="custom:ramili-talk").model),[...slots,...extra]);
  assert.equal(ptzCards(cards[4])[0].model, "RV100_3");
  assert.equal(ptzCards(cards[6])[0].model, "RV100_13");
  assert.equal(ptzCards(cards[5]).length,0);
  for (const slot of slots) mapping[slot].lullaby = "switch.music_"+slot.toLowerCase();
  const standard = await render({view:"settings"});
  const timers = standard.slice(0,7).map(({cards})=>{
    assert.ok(!cards.some(c=>c.type==="horizontal-stack"));
    return cards[cards.findIndex(c=>c.name==="Колыбельная")+1];
  });
  assert.deepEqual(timers,[...slots,...extra].map(model=>({
    type:"custom:ramili-lullaby-timer", model, camera:mapping[model].camera, entity:mapping[model].lullaby
  })));
  await testTimer(timers[5]);
  mapping.climate_graphs = {RV100_3:{temperature:"sensor.external",humidity:"sensor.bed"}};
  const graphs = await render({view:"settings", climate_graphs:true});
  const series = stack => stack.cards.find(c=>c.type==="horizontal-stack")?.cards || [];
  assert.deepEqual(series(graphs[0]), []);
  assert.deepEqual(series(graphs[4]).map(c=>c.entity), ["sensor.external","sensor.bed"]);
  assert.deepEqual(series(graphs[5]).map(c=>c.entity), ["sensor.vrc400_3"]);
  assert.equal(series(graphs[6])[0].graph, "line");
  assert.equal(series(graphs[6])[0].hours_to_show, 24);
  const editor = new (tags.get("ramili-panel-editor"))();
  editor.setConfig({view:"settings"});
  assert.deepEqual(editor.form.schema.map(f=>f.name),["view","model","climate_graphs"]);
  editor.isConnected = true;
  let finish;
  editor.hass = {connection:new Element(),callWS:()=>new Promise(resolve=>{finish=resolve;})};
  editor.hass = {connection:new Element(),callWS:async()=>mapping};
  await Promise.resolve();
  finish({});
  await Promise.resolve();
  assert.deepEqual(editor.form.schema[1].selector.select.options.map(o=>o.value), ["all",...slots,...extra]);
  editor.disconnectedCallback();
  for (const model of Object.keys(mapping)) {
    if (!slots.includes(model) && model !== "presets" && model !== "ptz") delete mapping[model];
  }
}

async function testVideoBinding() {
  const panel = new (tags.get("ramili-panel"))();
  const conn = new Element();
  const tick = () => new Promise(resolve => setImmediate(resolve));
  let handler, stopped = false, reads = 0;
  conn.subscribeMessage = async (fn, message) => {
    if (message.type === "frontend/subscribe_extra_js") return () => {};
    assert.deepEqual(message, {type:"ramili_talk/subscribe_video"});
    handler = fn;
    return () => { stopped = true; };
  };
  const first = {camera:"camera.main"};
  const old = {camera:"camera.old"};
  const next = {camera:"camera.next", video_binding:{automatic:true,last_change:1700000000}};
  let rows = {RV100:first, VRC400:old};
  const data = {connection:conn, user:{id:"demo"}, language:"ru",
    states:{[first.camera]:{state:"idle"},[old.camera]:{state:"idle"}},
    callWS:async msg => { assert.equal(msg.type, "ramili_talk/panel"); ++reads; return rows; }};
  panel.setConfig({view:"monitor"});
  panel.hass = data;
  panel.isConnected = true;
  panel.connectedCallback();
  await tick();
  const [heading, healthy, previous] = panel.childrenHA;
  assert.equal(reads,1);
  const feeds = () => panel.grid.children.filter(el => el.spec?.type === "vertical-stack");
  const source = stack => stack.spec.cards[0].card.camera_image;
  assert.deepEqual(feeds().map(source), [first.camera,old.camera]);

  // Let a newer source choice overtake the previous lookup.
  let finish;
  rows = new Promise(resolve => { finish = resolve; });
  handler();
  rows = {RV100:first,VRC400:next};
  handler();
  await tick();
  finish({RV100:first,VRC400:old});
  await tick();
  assert.deepEqual(feeds().map(source), [first.camera]);
  assert.equal(previous.parentNode,null);
  assert.equal(panel.pending.length,1);
  data.states[next.camera] = {state:"idle"};
  panel.hass = data;
  assert.deepEqual(feeds().map(source), [first.camera,next.camera]);
  assert.equal(feeds()[0],healthy);
  assert.equal(panel.childrenHA[0],heading);
  const active = feeds()[1];
  assert.equal(active.spec.cards.find(c=>c.type==="custom:ramili-talk").camera, next.camera);
  handler();
  await tick();
  assert.equal(feeds()[1],active);
  const disabled = {video_disabled:true,name:"Луна"};
  rows = {RV100:first,VRC400:disabled,RV100_2:disabled};
  handler();
  await tick();
  const messages = () => panel.childrenHA.filter(c=>c.spec?.type==="custom:ramili-video-disabled");
  assert.deepEqual(messages().map(c=>c.spec.model), ["VRC400","RV100_2"]);
  assert.ok(messages().every(c=>c.spec.name===disabled.name && !c.spec.camera));
  assert.equal(feeds()[0],healthy);
  assert.equal(feeds().length,1);
  assert.equal(active.parentNode,null);
  rows = {RV100:first,VRC400:next};
  handler();
  await tick();
  assert.equal(messages().length,0);
  assert.equal(feeds()[0],healthy);
  assert.deepEqual(feeds().map(source), [first.camera,next.camera]);
  rows = {RV100:first};
  handler();
  await tick();
  assert.deepEqual(feeds().map(source),[first.camera]);
  rows = {RV100:first,VRC400:next,VRC400_2:next};
  handler();
  await tick();
  assert.deepEqual(feeds().map(source),[first.camera], "reject duplicate sources");
  rows = {RV100:first,VRC400:old};
  handler();
  await tick();
  assert.deepEqual(feeds().map(source), [first.camera,old.camera]);
  assert.equal(feeds()[0],healthy);
  panel.isConnected = false;
  panel.disconnectedCallback();
  const count = reads;
  handler();
  await tick();
  assert.equal(reads,count);
  assert.equal(stopped,true);

  rows = {RV100:disabled};
  panel.isConnected = true;
  panel.ha = {...data,user:{id:"admin",is_admin:true}};
  panel.setConfig({view:"settings",model:"RV100"});
  await tick();
  assert.equal(messages().length,1);
  assert.equal(panel.waiting,null);
  assert.deepEqual(panel.childrenHA.at(-1).spec,{type:"custom:ramili-event-log", settings_only:true});
  const adminMenu = new (tags.get("ramili-event-log"))();
  adminMenu.setConfig(panel.childrenHA.at(-1).spec);
  adminMenu.isConnected = true;
  adminMenu.hass = panel.ha;
  assert.equal(adminMenu.$("#open").hidden,true);
  assert.equal(adminMenu.$("#settings").disabled,false);
  adminMenu.$("#open").onclick();
  assert.ok(!adminMenu.dialog.open,"never query the all-camera log for a disabled slot");

  for (const en of [true,false]) {
    rows = {VRC400:next};
    panel.ha = {...data,language:en?"en":"ru"};
    panel.isConnected = true;
    panel.setConfig({view:"settings"});
    await tick();
    const row = panel.childrenHA.at(-1).spec.cards.at(-1).entities.at(-1);
    assert.equal(row.type,"custom:ramili-video-binding");
    const info = new (tags.get("ramili-video-binding"))();
    info.setConfig(row);
    assert.match(info.shadowRoot.querySelector("small").textContent,en ? /serial number/ : /серийному номеру/);
    assert.match(info.shadowRoot.querySelector("#time").textContent,en ? /Last switch/ : /Последняя смена/);
    info.setConfig({...row,last_change:null});
    assert.equal(info.shadowRoot.querySelector("#time").textContent,"");
  }
}
async function testAdminCards() {
  const admin = {id:"admin",is_admin:true};
  const member = {id:"user",is_admin:false};
  const model = "RV100_2", camera = mapping[model].camera;
  const config = {model, camera};
  const volumeType = "custom:ramili-talk-volume";
  const logType = "custom:ramili-event-log";
  const counts = cards => [volumeType, logType].map(type =>
    cards.flatMap(stack => stack.cards || stack).filter(spec => spec.type === type).length);
  mapping[model].name = "Луна";
  const all = await renderPanel({view:"settings"},admin);
  assert.deepEqual(counts(all), [slots.length, 1]);
  assert.deepEqual(all.at(-1), {type:logType});
  const one = await renderPanel({view:"settings",model},admin);
  assert.deepEqual(counts(one), [1,1]);
  assert.deepEqual(one.at(-1), {type:logType,...config});
  const audio = one[0].cards;
  assert.equal(audio[0].heading, "Луна");
  assert.equal(one[1].cards[0].heading, "Луна");
  assert.deepEqual(audio[audio.findIndex(c=>c.entity===mapping[model].volume)+1],
    {type:volumeType,...config,inline:true});
  assert.deepEqual(counts(await renderPanel({view:"settings"},member)), [0,0]);
  assert.deepEqual(counts(await renderPanel({view:"monitor"},admin)), [0,0]);
  const overlay = async () => {
    const [stack] = await render({model});
    const image = stack.cards.find(c=>c.type==="custom:ramili-video-source").card.elements[0];
    return decodeURIComponent(image.image.split(",")[1]);
  };
  assert.match(await overlay(), />Луна<\/text>/);
  mapping[model].name = "<script>alert(1)</script>&";
  assert.match(await overlay(), /&lt;script&gt;alert\(1\)&lt;\/script&gt;&amp;/);
  delete mapping[model].name;
  assert.match(await overlay(), />RV100 №2<\/text>/);

  const conn = new Element();
  const calls = [];
  let level = 7, revision = "0000000000000001";
  let events = [];
  const ha = {
    connection:conn, user:admin, language:"ru", states,
    callWS:async data => {
      calls.push(data);
      if (data.type === "ramili_talk/event_log") return {events};
      if ("level" in data) {
        if (data.revision !== revision || data.expected !== level) throw {code:"changed"};
        level = data.level;
        revision = String(Number(revision)+1).padStart(16,"0");
      }
      return {level, revision, name:"Луна"};
    }
  };
  const Volume = tags.get(volumeType.slice(7)), Log = tags.get(logType.slice(7));
  const card = new Volume(), log = new Log();
  const read = {type:"ramili_talk/talk_volume",...config};
  assert.throws(() => card.setConfig({model}));
  assert.throws(() => log.setConfig({model:"RV100_1", camera}));
  for (const control of [card,log]) {
    control.setConfig(config);
    control.hass = {...ha,user:member};
    control.isConnected = true;
    control.connectedCallback();
    assert.equal(control.hidden,true);
    control.preview = true;
    control.hass = ha;
  }
  await card.request(0);
  log.$("#open").onclick();
  assert.deepEqual(calls, []);
  for (const control of [card,log]) control.preview = false;
  conn.fire("ready");
  await Promise.resolve();
  assert.deepEqual(calls.splice(0), [read]);
  assert.equal(card.select.value, "7");
  assert.match(card.$("span").textContent, /Луна/);
  const old = revision;
  for (const n of [0.2,-1,11,7,"5",null,NaN]) await card.request(n);
  const first = card.request(0);
  assert.equal(card.select.disabled, true);
  await card.request(3);
  await first;
  assert.deepEqual(calls.splice(0), [{...read,level:0,expected:7,revision:old}]);
  assert.match(card.$("small").textContent, /Не менять/);
  await card.request(10);
  assert.equal(card.select.value,"10");
  assert.equal(calls.shift().expected,0);
  // A concurrent edit triggers one new read, never a repeated write.
  level=3;
  await card.request(9);
  assert.equal(level,3);
  assert.equal(card.select.value,"3");
  assert.equal(calls.length,2);
  assert.deepEqual(calls.splice(0)[1],read);
  conn.fire("disconnected");
  await card.request(4);
  assert.deepEqual(calls,[]);
  conn.fire("ready");
  await Promise.resolve();
  assert.deepEqual(calls.splice(0),[read]);
  let finish;
  card.hass = {...ha, callWS:()=>new Promise(resolve=>{finish=resolve;})};
  const pending = card.request(5);
  card.hass = {...ha,user:member};
  finish({level:5,revision});
  await pending;
  assert.equal(card.hidden,true);
  assert.equal(card.level,null);
  assert.doesNotMatch(card.$("span").textContent, /Луна/);

  const event = {model,camera,name:"Луна",time:"29.12 12:34:56",label:"<b>Звук</b>"};
  events = [event,{...event,camera:"camera.replaced"},{...event,model:"VRC400"}];
  log.$("#open").onclick();
  await Promise.resolve();
  assert.deepEqual(calls.splice(0),[{type:"ramili_talk/event_log",language:"ru"}]);
  assert.equal(log.$("ul").children.length,1);
  assert.equal(log.$("ul").children[0].children[1].textContent,event.label);
  events = Array(60).fill(event);
  await log.request();
  assert.equal(log.$("ul").children.length,50);
  log.$("#close").onclick();
  assert.equal(log.$("ul").children.length,0);
  log.setConfig({});
  log.hass = {...ha,language:"en",callWS:()=>new Promise(resolve=>{finish=resolve;})};
  assert.equal(log.$("span").textContent,"Event log");
  log.$("#open").onclick();
  log.hass = {...ha,user:member};
  finish({events});
  await Promise.resolve();
  assert.equal(log.dialog.open,false);
  assert.equal(log.$("ul").children.length,0);
  for (const control of [card,log]) {
    control.isConnected = false;
    control.disconnectedCallback();
  }
  assert.equal(conn.listeners.ready.length,0);
}
async function testPtz([bar, overlay], [second]) {
  const ws = [], services = [];
  const ha = {
    language:"ru", states:{...states},
    callWS:async data => { ws.push(data); return {ok:true}; },
    callService:async (...args) => { services.push(args); }
  };
  for (const c of [bar, second]) {
    ha.states[c.privacy] = {state:"off", attributes:{icon:"mdi:incognito"}};
    ha.states[c.stop] = {state:"unknown", attributes:{icon:"mdi:stop-circle-outline"}};
  }
  const mount = cfg => {
    const el = new (tags.get(cfg.type.slice(7)))();
    el.setConfig(cfg);
    el.hass = ha;
    el.connectedCallback();
    return el;
  };
  const command = ({model, camera}, direction, continuous = false) => ({
    type:"ramili_talk/ptz", model, camera, direction, continuous, large:false
  });
  assert.throws(() => mount({...bar, model:"VRC400"}));
  assert.throws(() => mount({...bar, stop:"button.all"}));
  const first = mount(bar), pad = mount(overlay), other = mount(second);
  const dock = mount({...bar,type:"custom:ramili-ptz-dock"});
  dock.matchesCamera = () => true;
  assert.equal(first.remote, pad.remote);
  assert.equal(first.remote, dock.remote);
  assert.notEqual(first.remote, other.remote);
  const tap = (el, dir) => {
    const button = el.shadowRoot.getElementById(dir);
    button.fire("pointerdown");
    button.fire("pointerup");
    button.fire("click", {detail:1});
  };
  tap(first, "RIGHT");
  tap(other, "UP");
  dock.disk.fire("pointerdown", {clientX:10,clientY:50});
  dock.disk.fire("pointerup");
  first.arm.fire("click");
  assert.equal(pad.remote.active, true);
  pad.area.fire("pointerdown", {clientX:200,clientY:30});
  pad.area.fire("pointermove", {clientX:200,clientY:80});
  pad.area.fire("pointerup");
  assert.deepEqual(ws.splice(0), [
    command(bar,"RIGHT"), command(second,"UP"), command(bar,"LEFT"), command(bar,"DOWN")
  ]);
  // A hold ends at privacy activation. The eventual release must not send a second STOP.
  const left = first.shadowRoot.getElementById("LEFT");
  left.fire("pointerdown");
  await new Promise(resolve => setTimeout(resolve, 160));
  ha.states[bar.privacy].state = "on";
  first.hass = ha;
  left.fire("pointerup");
  tap(first, "RIGHT");
  assert.deepEqual(ws.splice(0), [command(bar,"LEFT",true),command(bar,"STOP",true)]);
  assert.equal(first.remote.active, false);
  ha.states[bar.privacy].state = "off";
  first.hass = ha;
  tap(first, "STOP");
  assert.deepEqual(ws.splice(0), [command(bar,"STOP")]);
  assert.deepEqual(services, []);

  // Release before HA reports contention. Only a scoped STOP may precede busy.
  let busy;
  first.hass = {...ha, callWS:data => {
    ws.push(data);
    if (data.direction !== "STOP") return new Promise((_,reject) => { busy = reject; });
    return Promise.resolve({ok:true});
  }};
  left.fire("pointerdown");
  await new Promise(resolve => setTimeout(resolve, 160));
  left.fire("pointerup");
  busy({code:"busy"});
  await Promise.resolve();
  assert.deepEqual(ws.splice(0), [command(bar,"LEFT",true),command(bar,"STOP",true)]);
  assert.equal(first.note.textContent, "");

  // A denied WS request is not retried as a service call.
  first.hass = {...ha, callWS:async data => { ws.push(data); throw {code:"forbidden"}; }};
  tap(first, "RIGHT");
  await Promise.resolve();
  assert.match(first.note.textContent, /Нет прав/);
  assert.deepEqual(ws.splice(0), [command(bar,"RIGHT")]);
  assert.deepEqual(services, []);
  // Rejection while another client owns the camera must not interrupt its hold.
  other.hass = {...ha, callWS:async data => { ws.push(data); throw {code:"busy"}; }};
  const up = other.shadowRoot.getElementById("UP");
  up.fire("pointerdown");
  await new Promise(resolve => setTimeout(resolve, 160));
  up.fire("pointerup");
  assert.deepEqual(ws.splice(0), [command(second,"UP",true)]);
  for (const el of [first,pad,other,dock]) el.disconnectedCallback();

  // Standalone Lovelace cards still work with just an explicit script.
  const script = "script.pad0";
  ha.states[script] = {state:"off", attributes:{mode:"restart", icon:"mdi:pan"}};
  const legacy = mount({...bar, model:undefined, script});
  tap(legacy,"DOWN");
  tap(legacy,"STOP");
  assert.deepEqual(services, ["DOWN","STOP"].map(direction => [
    "script", "turn_on", {entity_id:script, variables:{direction, continuous:false}}
  ]));
  const right = legacy.shadowRoot.getElementById("RIGHT");
  right.fire("pointerdown");
  await new Promise(resolve => setTimeout(resolve, 160));
  right.fire("pointerup");
  assert.deepEqual(services.slice(2), [
    ["script","turn_on",{entity_id:script,variables:{direction:"RIGHT",continuous:true}}],
    ["script","turn_on",{entity_id:script,variables:{direction:"STOP",continuous:false}}]
  ]);
  assert.deepEqual(ws, []);
  legacy.disconnectedCallback();
}
(async () => {
  await testLocalization();
  mapping.ptz = ["RV100", "RV100_2"];
  const automatic = await render({});
  for (const [i, stack] of automatic.entries()) {
    const model = slots[i];
    const controls = ptzCards(stack);
    assert.equal(controls.length, model.startsWith("RV100") ? 2 : 0);
    for (const card of controls) {
      assert.equal(card.model, model);
      assert.equal(card.camera, mapping[model].camera);
      assert.equal(card.stop, mapping[model].ptz_stop);
      assert.equal(card.privacy, mapping[model].privacy);
      assert.ok(!("script" in card));
    }
  }
  await testPtz(ptzCards(automatic[0]), ptzCards(automatic[2]));
  await testDynamicCards();
  await testAdminCards();
  await testVideoBinding();

  const original = {ptz_script:"script.pad0", ptz_script_2:"script.pad2"};
  let rendered = await render(original);
  assert.equal(rendered.length, 4);
  for (const [i, {cards}] of rendered.entries()) {
    const model = slots[i];
    const talk = cards.find(card => card.type === "custom:ramili-talk");
    assert.equal(talk.model, model);
    assert.equal(talk.camera, mapping[model].camera);
    const wrapper = cards.find(card => card.type === "custom:ramili-video-source");
    assert.equal(wrapper.model,model);
    const video = wrapper.card;
    assert.equal(video.type, "picture-elements");
    assert.equal(video.camera_image, talk.camera);
    const script = cards.find(card => card.type === "custom:ramili-ptz-controls")?.script;
    assert.equal(script, model.startsWith("RV100") ? "script.pad" + i : undefined);
    const presetGrid = cards.find(card => card.card?.type === "grid");
    if (model === "RV100_2") {
      const action = presetGrid.card.cards[1].tap_action;
      assert.equal(presetGrid.conditions[0].entity, "switch.cam2");
      assert.equal(action.target.entity_id, talk.camera);
      assert.equal(action.perform_action, "onvif.ptz");
      assert.ok(action.confirmation.text);
      assert.deepEqual(action.data, {move_mode:"GotoPreset", preset:"left"});
    } else assert.equal(presetGrid, undefined);
  }
  // An explicit but mismatched script blocks movement, even if native PTZ exists.
  const [mismatch] = await render({ptz_script_2:"script.pad0",model:"RV100_2"});
  assert.equal(ptzCards(mismatch).length, 0);
  assert.ok(mismatch.cards.some(card => card.type === "markdown"));
  mapping.ptz = ["RV100_2"];
  const mixed = await render({ptz_script:"script.pad0"});
  assert.ok(ptzCards(mixed[0]).every(card => card.script === "script.pad0" && !card.model));
  assert.equal(ptzCards(mixed[2])[0].model, "RV100_2");
  const [denied] = await render({model:"RV100"});
  assert.equal(ptzCards(denied).length, 0);
  delete mapping.ptz;
  for (const settings of [{ptz_script_2:"script.pad0"}, {ptz_script:"script.pad0"}]) {
    const [stack] = await render({...settings,model:"RV100_2"});
    assert.equal(stack.cards.some(card => card.type === "custom:ramili-ptz-controls"), false);
  }
  rendered = await render({view:"settings",model:"VRC400_2"});
  assert.equal(rendered.length, 2);
  assert.equal(rendered[0].cards[0].heading, "VRC400 №2");
  assert.ok(rendered[1].cards[0].heading.startsWith("VRC400 №2"));
  // Custom scripts remain available when there is only one legacy RV100.
  delete mapping.RV100_2;
  delete mapping.RV100.ptz_scripts;
  const [legacy] = await render({model:"RV100",ptz_script:"script.custom"});
  assert.equal(legacy.cards.find(card => card.type === "custom:ramili-ptz-controls").script, "script.custom");
  const editor = new (tags.get("ramili-panel-editor"))();
  for (const model of [undefined, ...slots]) {
    editor.setConfig({model});
    assert.deepEqual(editor.form.schema.map(field => field.name), ["view","model","live"]);
  }
  editor.setConfig({...original,model:"RV100"});
  assert.equal(editor.form.schema.at(-1).name, "ptz_script");
  editor.setConfig({...original,model:"RV100_2"});
  assert.equal(editor.form.schema.at(-1).name, "ptz_script_2");
  editor.setConfig({...original,model:"VRC400_2"});
  assert.ok(!editor.form.schema.some(field => field.name.startsWith("ptz_script")));
})().catch(err => { console.error(err); process.exitCode = 1; });
