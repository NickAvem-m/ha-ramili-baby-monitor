// SPDX-License-Identifier: MIT
// Run with node tests/settings_fields.mjs. Data URLs let Node load HA's .js as an ES module.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
const source = await readFile(new URL("../custom_components/ramili_talk/settings-fields.js", import.meta.url));
const { defaults, submission } = await import("data:text/javascript;base64," + source.toString("base64"));

const schema = [
  {name: "enabled", type: "boolean", default: true, description: {suggested_value: false}},
  {name: "phones", selector: {select: {multiple: true, options: ["a", "b"]}},
    description: {suggested_value: ["b"]}},
  {name: "section", type: "expandable", expanded: false, schema: [
    {name: "week", type: "boolean", default: false},
    {name: "level", selector: {number: {min: 0, max: 10}}, default: 10},
    {name: "note", selector: {text: {}}},
  ], description: {suggested_value: {level: 0, note: "Keep"}}},
  {name: "names", selector: {object: {fields: {
    rv100_3: {label: "RV100 3", selector: {text: {}}},
    vrc400_6: {label: "VRC400 6", selector: {text: {}}}
  }}}, description: {suggested_value: {rv100_3: "A", vrc400_6: "B"}}},
];
const model = defaults(schema);
assert.deepEqual(model, {
  enabled: false, phones: ["b"], section: {week: false, level: 0, note: "Keep"},
  names: {rv100_3: "A", vrc400_6: "B"}
});
model.phones.pop();
model.section.note = "";
model.names.vrc400_6 = "";
model.names.extra = "forged";
model.navigation = "send";
assert.deepEqual(submission(schema, model), {
  enabled: false, phones: [], section: {week: false, level: 0}, names: {rv100_3: "A"},
});
assert.deepEqual(defaults(schema).phones, ["b"]);

const pair = [
  {name: "pair", selector: {select: {options: ["manual", "auto"]}}, default: "auto"},
  {name: "camera", selector: {entity: {}}, visible: {field: "pair", operator: "eq", value: "manual"}},
  {name: "volume", selector: {entity: {}}, visible: {field: "pair", operator: "eq", value: "manual"}},
];
const edit = {...defaults(pair), camera: "camera.one", volume: "number.one"};
assert.deepEqual(submission(pair, edit), {pair: "auto"});
edit.pair = "manual";
assert.deepEqual(submission(pair, edit), edit);
assert.throws(() => defaults([{name: "unknown", selector: {file: {}}}]), TypeError);
assert.throws(() => defaults([{name: "__proto__", type: "boolean"}]), TypeError);
assert.throws(() => submission(schema, {...model, enabled: "false"}), TypeError);
