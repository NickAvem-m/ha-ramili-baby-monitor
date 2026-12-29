// SPDX-License-Identifier: MIT
// Test the window's navigation without a browser, HA credentials or a phone.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
const root = new URL("../custom_components/ramili_talk/", import.meta.url);
const read = name => readFile(new URL(name, root), "utf8");
const {version} = JSON.parse(await read("manifest.json"));
const fields = "./settings-fields.js?v=" + version;
const source = await read("settings.js");
assert(source.includes(fields));
assert((await read("panel.js")).includes("settings.js?v=" + version));
const url = text => "data:text/javascript;base64," + Buffer.from(text).toString("base64");
let Window;
globalThis.HTMLElement = class {};
globalThis.customElements = {
  get() {},
  define(name, klass) {assert.equal(name,"ramili-settings"); Window = klass;}
};
const editor = source.replace(fields, url(await read("settings-fields.js")));
const {openSettings, Flow} = await import(url(editor + "\nexport { Flow };"));

// No DOM access, API calls or dialog for non-admin / disconnected sessions.
await openSettings({user:{id:"guest",is_admin:false},connection:{connected:true}});
await openSettings({user:{id:"admin",is_admin:true},connection:{connected:false}});

const calls = [];
const api = {
  language:"ru",
  async callApi(method,path,data) {
    calls.push({method,path,data});
    if (method === "DELETE") return;
    if (data.next_step_id) return {type:"form",step_id:data.next_step_id};
    if (data.navigation === "back") return {type:"menu",step_id:"readiness"};
    return {type:"menu", flow_id:"our-session", menu_options:["test_voice","test_notification"]};
  }
};
const flow = new Flow(api,"entry");
await flow.start();
assert.deepEqual(calls[0],{method:"POST",path:"config/config_entries/options/flow?ramili_language=ru",
                           data:{handler:"entry"}});
await assert.rejects(() => flow.choose("unknown"));
assert.equal(calls.length,1);
const view = Object.create(Window.prototype);
Object.assign(view, {
  flow, ru:true, navChoices:["send","back","home"], action:"send",
  form:{reportValidity:()=>true}, schema:[{name:"confirm",type:"boolean"}],
  data:{confirm:false}, translations:{options:{error:{confirm_test:"Confirm"}}},
  formError(text) {this.problem = text;}
});
for (const key of ["test_voice","test_notification"]) {
  await flow.start();
  view.page = await flow.choose(key);
  const length = calls.length;
  await view.save();
  assert.equal(view.problem,"Confirm");
  assert.equal(calls.length,length);
  await view.back();
  assert.deepEqual(calls.at(-1).data,{navigation:"back"});
}
await flow.start(true);
assert.equal(calls.at(-2).method,"DELETE");
assert.equal(calls.at(-2).path,"config/config_entries/options/flow/our-session");
assert.deepEqual(calls.at(-1).data,{handler:"ramili_talk",entry_id:"entry"});
view.page = {step_id:"remove_camera"};
await view.back();
assert.deepEqual(calls.at(-1).data,{slot:"back"});
view.page = {step_id:"camera_pair"};
await view.back();
assert.deepEqual(calls.at(-1).data,{action:"back"});
await flow.cancel();
assert.equal(calls.at(-1).path,"config/config_entries/flow/our-session");
await assert.rejects(() => flow.post({navigation:"send"}));

// Closing while the initial POST is in flight must cancel just this returned flow.
let resolveStart;
const cancelled = [];
const delayed = new Flow({callApi(method,path) {
  if (method === "POST") return new Promise(resolve => {resolveStart=resolve;});
  cancelled.push(path);
  return Promise.resolve();
}},"entry");
const opening = delayed.start();
await Promise.resolve();
delayed.closed = true;
resolveStart({type:"menu",flow_id:"late"});
await opening;
assert.deepEqual(cancelled,["config/config_entries/options/flow/late"]);

// HA can accept the first step of a change without committing it.
let prompted = 0;
Object.assign(view,{
  page:{step_id:"phones"}, action:"next", dirty:true,
  schema:[{name:"phones",selector:{select:{multiple:true}}}],data:{phones:["first"]},
  run:async operation=>operation(),
  flow:{post:async () => ({step_id:"recipient",type:"form"})},
  prompt:async () => {prompted++;return false;}
});
await view.save();
assert.equal(view.draft,true);
view.dirty=false;
view.page = {step_id:"recipient"};
await view.act("home");
await view.act("close");
assert.equal(prompted,2);
assert.equal(view.draft,true);
assert.equal(view.modeLabel("Home only"),"Только дома");
view.ru=false;
assert.equal(view.modeLabel("Только Alpha"),"Only Alpha");
