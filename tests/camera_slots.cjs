// Render the actual panel logic with a fake HA card factory. No browser or network.
const assert = require("node:assert/strict");
const tags = new Map();
globalThis.customElements = {
  define: (tag, cls) => tags.set(tag, cls), get: tag => tags.get(tag),
  whenDefined: () => Promise.resolve()
};
class Element {
  attachShadow() { return this.shadowRoot = new Element(); }
  replaceChildren() {}
  append() {}
  replaceWith() {}
  listeners = {};
  addEventListener(type, fn) { (this.listeners[type] ??= []).push(fn); }
  fire(type, data = {}) {
    const event = {type, isTrusted:true, button:0, pointerId:1, target:this,
      stopPropagation() {}, preventDefault() {}, ...data};
    for (const fn of this.listeners[type] || []) fn(event);
  }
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
async function render(config) {
  const panel = new (tags.get("ramili-panel"))();
  panel.ha = {states,callWS:async () => mapping};
  panel.setConfig(config);
  panel.isConnected = true;
  await panel.load();
  return panel.childrenHA.map(card => card.spec).filter(spec => spec.type === "vertical-stack");
}
function ptzCards({cards}) {
  const video = cards.find(card => card.type === "picture-elements");
  return [...cards, ...video.elements].filter(card => card.type.startsWith("custom:ramili-ptz-"));
}
async function testPtz([bar, overlay], [second]) {
  const ws = [], services = [];
  const ha = {
    states:{...states},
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

  const original = {ptz_script:"script.pad0", ptz_script_2:"script.pad2"};
  let rendered = await render(original);
  assert.equal(rendered.length, 4);
  for (const [i, {cards}] of rendered.entries()) {
    const model = slots[i];
    const talk = cards.find(card => card.type === "custom:ramili-talk");
    assert.equal(talk.model, model);
    assert.equal(talk.camera, mapping[model].camera);
    const video = cards.find(card => card.type === "picture-elements");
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
