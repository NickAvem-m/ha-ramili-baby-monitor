// Render the actual panel logic with a fake HA card factory. No browser or network.
const assert = require("node:assert/strict");
const tags = new Map([["ramili-ptz-controls", true], ["ramili-ptz-overlay", true]]);
globalThis.customElements = {
  define: (tag, cls) => tags.set(tag, cls), get: tag => tags.get(tag),
  whenDefined: () => Promise.resolve()
};
class Element {
  attachShadow() { return this.shadowRoot = new Element(); }
  replaceChildren() {}
  append() {}
  replaceWith() {}
  addEventListener() {}
  classList = {add() {}};
}
globalThis.HTMLElement = Element;
globalThis.document = {createComment: () => new Element(), createElement: () => new Element()};
globalThis.window = {
  loadCardHelpers: async () => ({createCardElement: spec => Object.assign(new Element(), {spec})})
};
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
(async () => {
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
  editor.setConfig({model:"RV100"});
  assert.equal(editor.form.schema.at(-1).name, "ptz_script");
  editor.setConfig({model:"RV100_2"});
  assert.equal(editor.form.schema.at(-1).name, "ptz_script_2");
  editor.setConfig({model:"VRC400_2"});
  assert.ok(!editor.form.schema.some(field => field.name.startsWith("ptz_script")));
})().catch(err => { console.error(err); process.exitCode = 1; });
