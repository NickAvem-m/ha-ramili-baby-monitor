// SPDX-License-Identifier: MIT
// Admin-only view over HA's options and reconfiguration flows. All changes go
// through the same server-side validation as Settings → Devices & services.
import {defaults, renderFields, submission} from "./settings-fields.js?v=0.10.0";

const ROOT = "/ramili_talk/";
const OPTIONS = "config/config_entries/options/flow";
const CONFIG = "config/config_entries/flow";
const events = {
  event_ring:["phone-ring-outline","green"], event_cry:["baby-face-outline","purple"],
  event_motion:["motion-sensor"], event_sound:["waveform"],
  event_battery:["battery-low","low"], event_critical:["battery-alert-variant-outline","high"],
  event_connectivity:["access-point-network-off"], event_climate:["thermometer"]
};
const symbols = {
  monitor:"cctv", notifications:"bell-outline", readiness:"clipboard-check-outline",
  monitor_status:"connection", monitor_climate:"thermometer", monitor_timers:"timer-outline",
  phones:"cellphone", phone:"account-cog-outline", appearance:"pencil-outline",
  attachments:"image-outline", quiet:"weather-night", routing:"account-check-outline",
  test_voice:"account-voice", test_notification:"bell-check-outline", voice:"volume-high",
  events:"bell-ring-outline", android:"android", ios:"apple", edit_camera:"pencil",
  add_camera:"plus", remove_camera:"minus-circle-outline", save_cameras:"check",
  camera_list:"link-variant", talk:"microphone-outline", journal:"history", mode:"account-group-outline"
};
const legacy = ["events", "android", "ios", "voice", "attachments"];
const node = (tag, cls, text) => {
  const element = document.createElement(tag);
  if (cls) element.className = cls;
  if (text != null) element.textContent = text;
  return element;
};
const icon = (name, cls) => {
  const item = node("ha-icon", cls);
  item.setAttribute("icon", "mdi:" + name);
  item.setAttribute("aria-hidden", "true");
  return item;
};
const pic = (name, color = "accent") => {
  const item = node("span", "pic");
  item.style.setProperty("--shade", "var(--" + color + ")");
  item.append(icon(name));
  return item;
};
function button(action, name, glyph, cls = "") {
  const el = node("button", "btn " + cls);
  el.type = "button";
  el.dataset.act = action;
  if (glyph) el.append(icon(glyph));
  el.append(document.createTextNode(name));
  return el;
}
function link(target, name, description = "", active = false) {
  const row = node("button", "link" + (active ? " active" : ""));
  row.type = "button";
  row.dataset.go = target;
  if (active) row.setAttribute("aria-current", "page");
  const text = node("span", "text");
  text.append(node("span", "title", name));
  if (description) text.append(node("span", "sub", description));
  row.append(pic(...(events[target] || [symbols[target] || "tune"])), text, icon("chevron-right", "end"));
  return row;
}
function disclosure(title, glyph, open = false) {
  const section = node("details");
  section.open = open;
  const header = node("summary");
  header.append(icon(glyph), document.createTextNode(title));
  section.append(header, node("div", "fields"));
  return section;
}
function label(template, step) {
  return (template || "").replaceAll("**","").replace(/\{(\w+)\}/g,
    (_, key) => step.description_placeholders?.[key] ?? "").trim();
}
function lang(ha) {
  return /^ru(?:-|$)/i.test(ha?.language || ha?.locale?.language || ha?.config?.language || "") ? "ru" : "en";
}
const menu = step => step?.menu_options || [];
const pathFor = (base, id) => base + "/" + encodeURIComponent(id);

// Each window owns exactly one live flow. Never replay a form submission or
// cancel another session. Back on an options form sends only its navigation key.
class Flow {
  constructor(ha, entryId) {
    this.ha = ha;
    this.entryId = entryId;
    this.closed = false;
  }
  async cancel() {
    const path = this.path;
    this.path = null;
    if (path) await this.ha.callApi("DELETE", path).catch(() => {});
  }
  async start(reconfigure = false) {
    await this.cancel();
    if (this.closed) return;
    this.config = reconfigure;
    const base = reconfigure ? CONFIG : OPTIONS;
    const data = reconfigure ? {handler:"ramili_talk", entry_id:this.entryId} : {handler:this.entryId};
    const step = await this.ha.callApi("POST", base + "?ramili_language=" + lang(this.ha), data);
    if (["menu","form"].includes(step.type)) {
      if (!step.flow_id) throw Error("missing flow id");
      this.path = pathFor(base,step.flow_id);
    }
    if (this.closed) return this.cancel();
    return this.step = step;
  }
  async post(data) {
    if (!this.path || this.closed) throw Error("closed");
    const step = await this.ha.callApi("POST", this.path + "?ramili_language=" + lang(this.ha), data);
    if (step.type === "abort" || step.type === "create_entry") this.path = null;
    return this.step = step;
  }
  async choose(key) {
    if (!menu(this.step).includes(key)) throw Error("unknown step");
    return this.post({next_step_id:key});
  }
}

class Settings extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this.$ = query => this.shadowRoot.querySelector(query);
    this.disconnect = () => this.close();
    this.ui = node("dialog", "main");
    this.ui.setAttribute("aria-label","Ramili");
    this.ui.oncancel = e => { e.preventDefault(); this.act("close"); };
    this.ui.onclose = this.disconnect;
    this.ui.onclick = e => {
      const btn = e.target.closest("button");
      if (!btn || btn.disabled) return;
      if (this.busy) {
        if (btn.dataset.act === "close" && !this.form) this.close();
        return;
      }
      if (btn.dataset.voice) {
        this.data.voice = btn.dataset.voice;
        this.change();
      } else if (btn.dataset.go) this.act("go",btn.dataset.go);
      else if (btn.dataset.act) this.act(btn.dataset.act);
    };
  }
  t(ru,en) { return this.ru ? ru : en; }
  updateHass(ha) {
    if (ha?.user?.is_admin !== true || ha.connection !== this.ha.connection ||
        this.ha.user.id !== ha.user.id || lang(ha) !== lang(this.ha)) return this.close();
    this.ha = ha;
    this.toggleAttribute("light", !(ha.themes?.darkMode ?? matchMedia("(prefers-color-scheme: dark)").matches));
    this.widgets?.forEach(item => { item.hass = ha; });
  }
  async open(ha) {
    this.ha = ha;
    this.ru = lang(ha) === "ru";
    this.updateHass(ha);
    ha.connection.addEventListener("disconnected",this.disconnect);
    window.addEventListener("pagehide",this.disconnect);
    const url = file => ROOT + file + "?v=0.10.0";
    const style = node("link");
    style.rel = "stylesheet";
    style.href = url("settings.css");
    const styled = new Promise((ok,fail) => { style.onload=ok; style.onerror=fail; });
    const bar = node("header");
    bar.id = "bar";
    const brand = node("div","row");
    brand.append(icon("cctv"),document.createTextNode("Ramili"));
    const exit = button("close","","close");
    exit.setAttribute("aria-label",this.t("Закрыть","Close"));
    bar.append(brand,exit);
    this.shell=node("div","single");
    this.shell.id="shell";
    this.ui.append(bar,this.shell);
    this.shadowRoot.append(style,this.ui);
    this.shell.append(node("div","body",this.t("Загрузка…","Loading…")));
    const [translations, info] = await Promise.all([
      fetch(url("translations/"+lang(ha)+".json")).then(response => response.json()),
      ha.callWS({type:"ramili_talk/settings"}), styled
    ]);
    if (!this.isConnected) return;
    this.translations = translations;
    this.info = info;
    this.flow = new Flow(ha,info.entry_id);
    this.ui.showModal();
    await this.run(() => this.flow.start());
  }
  disconnectedCallback() { this.close(); }
  close() {
    if (this.closed) return;
    this.closed = true;
    this.ha.connection.removeEventListener("disconnected",this.disconnect);
    window.removeEventListener("pagehide",this.disconnect);
    this.ask?.close();
    if (this.flow) {
      this.flow.closed = true;
      void this.flow.cancel();
    }
    this.ui.close();
    this.remove();
  }
  async run(operation) {
    if (this.busy || this.closed) return;
    this.busy = this.shell.inert = true;
    this.ui.setAttribute("aria-busy","true");
    try {
      let next = await operation();
      if (!next || this.closed) return;
      if (next.step_id === "notifications" && menu(next).includes("by_event")) {
        this.notificationMenu = next;
        const status = next.description_placeholders?.status;
        next = await this.flow.choose("by_event");
        if (status) this.notice = status;
      }
      if (this.closed) return;
      if (next.step_id === "by_event") this.list = next;
      if (next.step_id === "camera_list" && this.flow.config) {
        this.pendingCameras = next.description_placeholders?.pending === "1";
      }
      if (next.type === "create_entry" || (next.type === "abort" &&
          ["reconfigure_successful","unchanged"].includes(next.reason))) {
        this.pendingCameras = false;
        this.notice = this.t("Сохранено","Saved");
        next = await this.flow.start();
      }
      if (next.step_id === "by_event" || Object.hasOwn(events,next.step_id)) {
        // Routing is advisory. If HA is reloading, never report an old recipient count.
        try {
          const info = await this.ha.callWS({type:"ramili_talk/settings"});
          this.info = info.entry_id === this.flow.entryId ? info : null;
        } catch { this.info = null; }
      }
      if (!this.closed) this.render(next);
    } catch (error) {
      if (this.closed) return;
      if (error?.body?.errors && this.form) {
        this.formError(this.t("Проверьте значения полей.","Check the field values."));
      } else {
        this.render({type:"abort",reason:"editor_error"});
      }
    } finally {
      this.busy = this.shell.inert = false;
      this.ui.removeAttribute("aria-busy");
    }
  }
  async options(key) {
    const root = await this.flow.start();
    if (!key || root?.type !== "menu") return root;
    const step = await this.flow.choose("notifications");
    if (step.type !== "menu") return step;
    return this.flow.choose(key);
  }
  async go(key) {
    if (key === "camera_list") return this.flow.start(true);
    if (key === "journal") {
      const {events:rows} = await this.ha.callWS({type:"ramili_talk/event_log",language:lang(this.ha)});
      return {type:"local",step_id:key,rows};
    }
    if (key === "talk" || key === "mode") {
      return {type:"local",step_id:key,mapping:await this.ha.callWS({type:"ramili_talk/panel"})};
    }
    if (this.page.type === "local") return this.options();
    if (this.page.step_id === "by_event" || this.isEvent) {
      if (!Object.hasOwn(events,key)) return this.options(key);
      if (this.isEvent) {
        const previous = await this.flow.post({navigation:"back"});
        if (previous.step_id !== "by_event") return previous;
      }
    }
    return this.flow.choose(key);
  }
  async back() {
    const step = this.page.step_id;
    if (step === "mode") return this.options("by_event");
    if (this.flow.config && this.form) {
      return this.flow.post(step === "camera_pair" ? {action:"back"} : {slot:"back"});
    }
    if (this.form && this.navChoices?.includes("back")) return this.flow.post({navigation:"back"});
    if (step === "monitor_setup" && menu(this.page).includes("monitor")) return this.flow.choose("monitor");
    if (step !== "init" && step !== "by_event") {
      for (const to of ["by_event","readiness","notifications"]) {
        if (menu(this.page).includes(to)) return this.flow.choose(to);
      }
    }
    return this.options();
  }
  async act(action,key) {
    if (this.busy || this.closed || this.ask?.open) return;
    if (action === "go" && this.isEvent && key === this.page.step_id) return;
    if (action === "save") {
      try { await this.save(); } catch { this.formError(this.t("Проверьте значения полей.","Check the field values.")); }
      return;
    }
    if (action === "preview") return this.preview();
    const leaving = action === "close" || action === "home" ||
      (action === "back" && this.page.step_id === "camera_list");
    const previousRecipient = action === "back" && (this.page.step_id === "initial_events" ||
      (this.page.step_id === "recipient" && this.phoneStep > 1));
    const preservesDraft = previousRecipient || (action === "back" && this.page.step_id === "confirm_event_critical");
    if (this.dirty || (this.draft && !preservesDraft) || (leaving && this.pendingCameras)) {
      const discard = await this.prompt(
        this.t("Отменить несохранённые изменения?","Discard unsaved changes?"),
        this.t("Если выйти сейчас, изменения на этом шаге будут потеряны.",
               "Leaving now will discard your changes in this step."),
        this.t("Не сохранять","Discard"));
      if (!discard || this.closed) return;
    }
    if (action === "close") return this.close();
    if (!preservesDraft) this.draft = false;
    if (previousRecipient && this.page.step_id === "recipient") this.phoneStep--;
    if (action === "home" || (action === "back" && this.page.step_id === "camera_list")) this.pendingCameras = false;
    return this.run(() => {
      if (action === "home") return this.options();
      if (action === "back") return this.back();
      if (action === "go") return this.go(key);
    });
  }
  prompt(title,content,confirm) {
    const box = this.ask = node("dialog","ask");
    box.setAttribute("aria-label",title);
    const buttons = node("div","links");
    const back = button("",confirm ? this.t("Остаться","Stay") : this.t("Закрыть","Close"),
                        null,confirm ? "" : "primary");
    back.onclick = () => box.close("cancel");
    buttons.append(back);
    if (confirm) {
      const ok = button("",confirm,null,"primary");
      ok.onclick = () => box.close("yes");
      buttons.append(ok);
    }
    box.append(node("h1","",title),typeof content === "string" ? node("p","intro",content) : content, buttons);
    this.shadowRoot.append(box);
    box.showModal();
    return new Promise(resolve => {
      box.onclose = () => {box.remove();resolve(box.returnValue === "yes");};
    });
  }
  formError(text) {
    this.error.textContent = text;
    this.error.hidden = false;
    this.error.scrollIntoView({block:"nearest"});
  }
  async save() {
    if (!this.form || !this.form.reportValidity()) return;
    if (this.page.step_id === "mode") return this.saveMode();
    const payload = submission(this.schema, this.data);
    if (this.action) payload.navigation = this.action;
    if (this.page.step_id === "camera_pair") payload.action = "apply";
    if (this.action === "send" && !payload.confirm) {
      this.formError(this.translations.options.error.confirm_test);
      return;
    }
    if (this.page.step_id === "phones" && !payload.phones?.length &&
        !await this.prompt(this.t("Удалить получателей?","Remove recipients?"),
          this.t("Отправка на телефоны будет отключена.","Phone alerts will stop."),
          this.t("Убрать телефоны","Remove phones"))) return;
    return this.run(async () => {
      const current = this.page.step_id;
      const next = await this.flow.post(payload);
      if (next.type === "form") {
        if (next.step_id === "recipient" && !Object.keys(next.errors || {}).length) {
          this.phoneStep = current === "phones" ? 1 : this.phoneStep + 1;
        }
        // HA may have accepted only the first part of a multi-step edit.
        if (["recipient","initial_events","manual_path","confirm_critical","confirm_event_critical"].includes(next.step_id)
            || Object.keys(next.errors || {}).length) this.draft ||= this.dirty;
      } else this.draft = false;
      return next;
    });
  }
  render(page) {
    this.page = page;
    this.widgets = [];
    this.dirty = false;
    this.form = null;
    const key = page.step_id;
    this.isEvent = Object.hasOwn(events,key);
    const section = this.flow.config ? this.translations.config : this.translations.options;
    this.labels = section.step[key] || {};
    const split = this.isEvent && !!this.list;
    this.ui.classList.toggle("split",split);
    this.shell.classList.toggle("single",!split);
    this.shell.replaceChildren();
    this.ui.setAttribute("aria-label",label(this.labels.title,page) || "Ramili");
    if (split) {
      const left = node("aside","panel");
      left.id = "left";
      const index = node("div","body");
      left.append(index);
      this.eventList(index);
      this.shell.append(left);
    }
    const panel = node("section","panel");
    panel.id = "right";
    this.shell.append(panel);
    if (key !== "init") {
      const nav = node("nav","nav");
      nav.append(button("back",this.t("Назад","Back"),"arrow-left"),
        button("home",this.t("Все настройки","All settings"),"view-grid-outline"));
      panel.append(nav);
    }
    const body = node("div","body");
    panel.append(body);
    if (this.notice) {
      const status = node("p","note",this.notice);
      status.setAttribute("role","status");
      body.append(status);
      this.notice = null;
    }
    const foot = node("div","foot");
    if (page.type === "abort") {
      body.append(node("p","intro",section.abort[page.reason] || this.t(
        "Не удалось открыть этот экран. Проверьте соединение и откройте настройки заново.",
        "Could not load this page. Check your connection and reopen settings.")));
      return;
    }
    if (page.type === "local") this.local(body,foot);
    else if (key === "by_event") this.eventList(body);
    else {
      this.heading(body,label(this.labels.title,page),key);
      if (key === "init") {
        body.append(node("p","intro",this.t("Управление камерами и доставкой уведомлений.",
          "Manage cameras and phone alerts.")));
      }
      const desc = label(this.labels.description,page)
        .replace(/\[(ONVIF|Tuya Local)\]\(\/config\/integrations\/integration\/\w+\)/g,"$1").trim();
      if (key === "routing") this.report(body,desc);
      else if (desc && key !== "readiness") body.append(node("p","intro",desc));
      if (page.type === "menu") this.menu(body);
      else if (page.type === "form") this.edit(body,foot,section);
      else throw Error("unknown flow response");
    }
    if (foot.childElementCount) panel.append(foot);
  }
  heading(parent,title,id) {
    const row = node("div","hero");
    if (events[id]) row.append(pic(...events[id]));
    row.append(node("h1","",title));
    parent.append(row);
  }
  group(body,items,heading) {
    if (!items.length) return;
    if (heading) body.append(node("h2","",heading));
    const box = node("div","card");
    box.append(...items);
    body.append(box);
  }
  report(body,text) {
    // HA formats reports as Markdown. Recognize row headings only, keeping
    // names and every other server-provided string as plain text.
    let card;
    for (const paragraph of text.split(/\n\s*\n/)) {
      const match = /^\*\*([^*]+)\*\*([\s\S]*)$/.exec(paragraph);
      if (!match) {
        card = null;
        body.append(node("p","intro",paragraph));
        continue;
      }
      if (!card) {
        card = node("div","card report");
        body.append(card);
      }
      const line = node("div","line");
      const content = node("div","text");
      content.append(node("span","title",match[1]),
        node("span","sub",match[2].trim().replace(/^·\s*/,"")));
      line.append(content);
      card.append(line);
    }
  }
  menu(body) {
    const id = this.page.step_id;
    const captions = this.labels.menu_options || {};
    if (id === "init") {
      this.group(body,[
        link("monitor", captions.monitor, this.t("Связь, питание и микроклимат","Connectivity, power and climate")),
        link("talk",this.t("Рация","Talkback"),this.t("Smart Life, громкость и параметры звука","Smart Life, volume and audio settings")),
        link("notifications",captions.notifications,this.t("Получатели, каналы, голос и паузы","Recipients, channels, speech and pauses")),
        link("readiness",captions.readiness,this.t("Состояние камер, проверка доставки и голоса","Camera status, delivery and speech tests")),
        link("journal",this.t("Журнал событий","Event log"),this.t("Последние 50 событий","Last 50 events"))
      ]);
      this.group(body,[link("camera_list",this.t("Подключённые камеры","Camera assignments"),
        this.t("Добавить камеру, изменить привязку или убрать из списка","Add, remap or remove a camera"))]);
      return;
    }
    const items = menu(this.page).filter(key => key !== "init" && !captions[key]?.startsWith("←"))
      .map(key => link(key,captions[key] || this.translations.options.step[key]?.title || key));
    this.group(body,items);
    if (id === "readiness") {
      this.report(body,label("{report}",this.page));
      const links = node("div","row");
      for (const [domain,title] of [["onvif","ONVIF"],["tuya_local","Tuya Local"]]) {
        const a = node("a","",title);
        a.href = "/config/integrations/integration/" + domain;
        a.addEventListener("click",() => this.close());
        links.append(a);
      }
      body.append(links);
    }
  }
  modeLabel(value) {
    if (!value) return this.t("Выключено","Off");
    const options = [["Выключено","Off"],["Только дома","Home only"],["Все","All"]];
    const known = options.find(pair => pair.includes(value));
    return known ? this.t(...known) : value.replace(/^(Только |Only )/,this.t("Только ","Only "));
  }
  eventList(body) {
    const list = this.list;
    const summary = list.description_placeholders || {};
    const labels = this.translations.options.step;
    const names = labels.notifications.menu_options;
    this.heading(body,labels.notifications.title);
    if (summary.status && !this.isEvent) body.append(node("p","note",summary.status));
    const row = key => link(key,names[key]);
    const links = [row("phones"),row("phone")];
    if (this.info?.mode) links.push(link("mode",this.t("Уведомления и вызов","Alerts and calls"),this.modeLabel(this.info.mode)));
    this.group(body,links);
    const group = (title,keys) => this.group(body,keys.filter(key => menu(list).includes(key)).map(key =>
      link(key,labels.by_event.menu_options[key] || labels[key]?.title,
           summary["summary_"+key.slice(6)], key === this.page.step_id)),title);
    group(this.t("События","Events"),["event_ring","event_cry","event_motion","event_sound"]);
    group(this.t("Аккумулятор VRC400","VRC400 battery"),["event_battery","event_critical"]);
    group(this.t("Контроль камеры","Monitoring"),["event_connectivity","event_climate"]);
    this.group(body,[row("appearance"),row("quiet")],this.t("Общие параметры","Shared settings"));
    const tools = disclosure(this.t("Несколько событий сразу","Edit multiple events"),"tune");
    const box = node("div","card");
    tools.lastElementChild.append(...legacy.filter(key => menu(this.notificationMenu).includes(key)).map(row));
    box.append(tools);
    body.append(box);
  }
  edit(body,foot,section) {
    const page = this.page;
    const nav = page.data_schema.find(f => f.name === "navigation");
    this.navChoices = nav?.selector?.select?.options || [];
    this.action = nav?.description?.suggested_value || this.navChoices[0];
    if (!this.flow.config && !["next","save","send"].includes(this.action)) throw Error("unsupported operation");
    this.schema = page.data_schema.filter(field => !["navigation","action"].includes(field.name));
    if (this.flow.config && ["edit_camera","remove_camera"].includes(page.step_id)) {
      // The HA picker also embeds Back in its list. This window has its own button.
      this.schema = this.schema.map(field => {
        if (field.name !== "slot") return field;
        const select = field.selector.select;
        const options = select.options.filter(choice => choice.value !== "back");
        return {name:"slot",required:true,selector:{select:{...select,options}}};
      });
    }
    this.data = defaults(this.schema);
    this.before = JSON.stringify(this.data);
    const errors = Object.fromEntries(Object.entries(page.errors||{}).map(([field,code]) =>
      [field, section.error[code] || this.t("Проверьте значение","Check this value")]));
    this.context = {hass:this.ha,ru:this.ru,labels:this.labels,selectors:this.translations.selector,
                    errors,change:() => this.change()};
    this.error = node("div","err top",errors.base || "");
    this.error.setAttribute("role","alert");
    this.error.hidden = !errors.base;
    this.form = node("form");
    this.form.addEventListener("invalid", e => {
      for (let group = e.target.closest("details"); group; group = group.parentElement?.closest("details")) {
        group.open = true;
      }
    }, true);
    this.form.onsubmit = e => e.preventDefault();
    body.append(this.error,this.form);
    if (this.isEvent) {
      this.eventForm();
      foot.append(button("preview",this.t("Как выглядит","Preview"),"eye-outline"));
    } else {
      const card = node("div","card pad");
      renderFields(card,this.schema,this.data,this.context);
      this.form.append(card);
    }
    const test = this.action === "send";
    const next = this.action === "next" && !page.last_step;
    const name = this.flow.config && page.step_id === "edit_camera" ? this.t("Далее","Next") :
      this.flow.config && page.step_id === "remove_camera" ? this.t("Убрать из списка","Remove from list") :
      this.flow.config ? this.t("К списку","Apply to list") :
      this.translations.selector.navigation.options[next ? "next" : test ? "send" : "save"];
    foot.append(button("save",name,next ? "arrow-right" : test ? "send-outline" : "check","primary"));
  }
  eventForm() {
    // Split the single validated event form into visual groups. Do not lose
    // unknown fields when HA and an already open browser have different versions.
    const shown = new Set();
    const fields = (container,names) => {
      const group = this.schema.filter(f=>names.includes(f.name));
      group.forEach(f=>shown.add(f.name));
      renderFields(container,group,this.data,this.context);
    };
    const people = node("div","card pad");
    fields(people,["enabled","phones"]);
    this.prediction = node("div","hint");
    people.append(this.prediction);
    const card = node("div","card");
    const android = disclosure("Android","cellphone",true);
    const body = android.lastElementChild;
    fields(body,["channel","importance"]);
    const voice = this.schema.find(f=>f.name==="voice");
    if (voice) {
      shown.add("voice");
      body.append(node("span","legend",this.t("Голос","Speech")));
      const seg = node("div","seg");
      seg.setAttribute("role","group");
      seg.setAttribute("aria-label",this.t("Голос","Speech"));
      const choices = {off:[this.t("Выкл.","Off"),"volume-off"], music_stream:[this.t("Медиа","Media"),"volume-high"],
        alarm_stream:[this.t("Будильник","Alarm"),"alarm"]};
      for (const opt of voice.selector.select.options) {
        const value = opt.value ?? opt;
        const [title,glyph] = choices[value];
        const control = button("",title,glyph);
        control.dataset.voice = value;
        seg.append(control);
      }
      this.hint = node("div","hint");
      body.append(seg,this.hint);
      if (this.context.errors.voice) body.append(node("div","err",this.context.errors.voice));
    }
    card.append(android);
    for (const [title,glyph,names] of [
      ["iPhone","apple",["ios_level","ios_sound"]],
      [this.t("Снимки и кнопки","Snapshots and actions"),"image-outline",["snapshots","actions"]],
      [this.t("Пауза и повторы","Quiet hours and repeats"),"weather-night",["repeat","night"]]
    ]) {
      if (!this.schema.some(f=>names.includes(f.name))) continue;
      const section = disclosure(title,glyph,names.some(name=>this.context.errors[name]));
      fields(section.lastElementChild,names);
      card.append(section);
    }
    const remaining = this.schema.filter(f=>!shown.has(f.name));
    if (remaining.length) throw Error("unhandled event fields");
    this.form.append(people,card,node("p","hint",this.t(
      "Для обычного уведомления без озвучки выберите «Выкл.» и обычный канал Android. Его звук зависит от настроек телефона.",
      "For a standard notification without speech, choose Off and a regular Android channel. Sound follows the phone’s settings.")));
    this.change();
  }
  receivers() {
    const eligible = this.info?.eligible;
    if (!eligible) return null;
    const phones = this.schema.find(f=>f.name==="phones")?.selector?.select?.options || [];
    return phones.filter(p => this.data.enabled && eligible.includes(p.value) &&
        this.data.phones?.includes(p.value)).map(p=>p.label);
  }
  change() {
    this.dirty = JSON.stringify(this.data) !== this.before;
    // These pages choose the next form. Selecting a record alone changes nothing.
    if (["edit_camera","monitor","phone","attachments"].includes(this.page.step_id)) this.dirty = false;
    if (!this.isEvent) return;
    const active = this.$("#left .active .sub");
    if (active) {
      const summary = this.list.description_placeholders["summary_"+this.page.step_id.slice(6)];
      active.textContent = this.dirty || this.draft ? this.t("Есть несохранённые изменения","Unsaved changes") : summary;
    }
    const phones = this.receivers();
    this.prediction.textContent = !phones ? this.t("Режим доставки пока недоступен.","Delivery mode currently unavailable.") :
      this.t("На панели","Dashboard") + " · " + this.modeLabel(this.info.mode) +
      " · " + this.t("Выбрано с учётом режима","Selected by mode") + " · " + phones.length;
    if (!this.hint) return;
    for (const b of this.form.querySelectorAll("[data-voice]")) b.setAttribute("aria-pressed",String(this.data.voice===b.dataset.voice));
    this.hint.textContent = this.data.voice === "off"
      ? this.t("Без озвучки. Мелодия зависит от канала и режима телефона.","No speech. Sound depends on the channel and phone mode.")
      : this.data.voice === "alarm_stream"
        ? this.t("Голос использует громкость будильника. Его может быть слышно на вибрации.",
                 "Speech uses the alarm volume and may play even in vibrate mode.")
        : this.t("Голос использует громкость медиа. На вибрации он тоже может быть слышен.",
                 "Speech uses media volume and may play even in vibrate mode.");
  }
  preview() {
    const people = this.receivers();
    const content = node("div");
    const [title,message] = {
      event_ring:[this.t("Вызов","Call"), this.t("Нажата кнопка вызова","Call button pressed")],
      event_motion:[this.t("Видеоняни","Baby monitors"),this.t("Обнаружено движение","Motion detected")],
      event_sound:[this.t("Видеоняни","Baby monitors"),this.t("Обнаружен звук","Sound detected")],
      event_cry:[this.t("Видеоняни","Baby monitors"),this.t("Обнаружен плач","Crying detected")],
      event_battery:[this.t("Низкий заряд","Low battery"),this.t("Подключите камеру к питанию.","Connect the charger.")],
      event_critical:[this.t("Критический заряд","Battery critical"),
        this.t("Осталось 10 %. Подключите камеру к питанию.","10% remaining. Connect the charger.")],
      event_connectivity:[this.t("Связь","Connection"),this.t("Камера недоступна","Camera unavailable")],
      event_climate:[this.t("Микроклимат","Climate"),this.t("Температура выше порога","Temperature above the limit")]
    }[this.page.step_id];
    const camera = ["event_battery","event_critical"].includes(this.page.step_id) ? "VRC400" : "RV100";
    const card = node("div","card line");
    const text = node("div","text");
    text.append(node("small","","Home Assistant · Ramili"),node("span","title",title+" · "+camera),
      node("span","sub",message));
    card.append(pic(...events[this.page.step_id]),text);
    const voice = this.form.querySelector('[data-voice][aria-pressed="true"]')?.textContent;
    const active = this.t("С учётом режима","Selected by mode");
    const group = people?.length ? people.join(", ") : people ? this.t("Никто","No one") : "—";
    const automatic = this.t("Автоматически","Automatic");
    const option = key => this.form.querySelector('[data-key="'+key+'"] option:checked')?.textContent;
    const level = option("importance");
    content.append(card,node("p","report",active+" · "+group),
      node("p","note",["Android · "+(this.data.channel || automatic),level,voice && (this.t("Голос","Speech")+" · "+voice)].filter(Boolean).join("\n")),
      node("p","note",["iPhone",option("ios_level"),this.data.ios_sound].filter(Boolean).join(" · ")),
      node("small","",this.t("Пример без отправки. Отдельно проверьте паузы и доставку в «Кому придёт сейчас?».",
        "Preview only. Check pauses and routing separately under “Who would be notified now?”.")));
    this.prompt(this.t("Пример уведомления","Notification preview"),content);
  }
  local(body,foot) {
    const {step_id:id,mapping,rows} = this.page;
    if (id === "journal") {
      this.heading(body,this.t("Журнал событий","Event log"),id);
      body.append(node("p","intro",this.t("События с момента запуска HA. Доставку проверяйте на телефоне.",
        "Events since HA started. Check delivery on your phone.")));
      if (!rows.length) body.append(node("p","sub",this.t("Событий пока нет","No events yet")));
      for (const row of rows) {
        const item = node("div","log");
        item.append(node("small","",row.time + " · " + (row.name || row.model)),node("span","",row.label));
        body.append(item);
      }
      foot.append(link("journal",this.t("Обновить","Refresh")));
      return;
    }
    if (id === "mode") {
      this.heading(body,this.t("Уведомления и вызов","Alerts and calls"),id);
      body.append(node("p","intro",this.t("Общий режим для всех камер. В каждом событии можно сузить список телефонов.",
        "Shared by all cameras. Each event can restrict the selected phones further.")));
      const state = this.ha.states[mapping.notifications];
      const options = state?.attributes?.options;
      if (!state || !Array.isArray(options) || !options.includes(state.state)) {
        body.append(node("p","err",this.t("Режим недоступен. Проверьте список телефонов.","Mode unavailable. Check your phones.")));
        return;
      }
      this.mode = {entity:state.entity_id, current:state.state, revision:state.attributes.settings_revision};
      this.form = node("form","card pad");
      this.form.onsubmit = e => e.preventDefault();
      this.error = node("p","err");
      this.data = {mode:state.state};
      this.before = JSON.stringify(this.data);
      const values = options.map(value => ({value, label:this.modeLabel(value)}));
      renderFields(this.form,[{name:"mode",required:true,label:this.t("Доставка","Delivery"),selector:{select:{options:values}}}],
        this.data,{hass:this.ha,ru:this.ru,change:()=>this.change()});
      body.append(this.error,this.form);
      foot.append(button("save",this.t("Сохранить","Save"),"check","primary"));
      return;
    }
    this.heading(body,this.t("Рация","Talkback"),id);
    body.append(node("p","intro",this.t(
      "Минимальная громкость действует со следующего разговора. Изменения сохраняются сразу. Для привязки Smart Life или проверки звука разверните карточку нужной камеры.",
      "Minimum volume applies to the next talk session. Changes save immediately. Expand a camera to link Smart Life or check audio.")));
    for (const [model,row] of Object.entries(mapping)) {
      if (!/^(RV100|VRC400)(_[1-9]\d*)?$/.test(model) || !row.camera) continue;
      const title = row.name && row.name !== model ? row.name + " · " + model : model;
      const camera = {model,camera:row.camera};
      body.append(node("h2","",title));
      for (const tag of ["ramili-talk-volume","ramili-talk"]) {
        const widget = node(tag);
        widget.setConfig(camera);
        widget.hass = this.ha;
        this.widgets.push(widget);
        body.append(widget);
      }
    }
    if (!this.widgets.length) body.append(node("p","err",this.t("Нет доступных камер","No cameras available")));
  }
  async saveMode() {
    const {entity,current,revision} = this.mode;
    await this.run(async () => {
      const row = this.ha.states[entity];
      if (!row || row.state !== current || row.attributes.settings_revision !== revision ||
          !row.attributes.options.includes(this.data.mode) ||
          (await this.ha.callWS({type:"ramili_talk/panel"})).notifications !== entity) {
        throw Error("changed");
      }
      if (this.data.mode !== current) {
        await this.ha.callService("select","select_option",{entity_id:entity,option:this.data.mode});
      }
      this.notice = this.t("Режим сохранён","Delivery mode saved");
      return this.options("by_event");
    });
  }
}

if (!customElements.get("ramili-settings")) customElements.define("ramili-settings", Settings);

export async function openSettings(hass) {
  if (hass?.user?.is_admin !== true || !hass.user.id || !hass.connection?.connected) return;
  if (document.querySelector("ramili-settings")) return;
  const dialog = node("ramili-settings");
  document.body.append(dialog);
  try { await dialog.open(hass); }
  catch (error) {
    dialog.close();
    throw error;
  }
}
