// SPDX-License-Identifier: MIT
// Admin-only view over HA's options and reconfiguration flows. All changes go
// through the same server-side validation as Settings → Devices & services.
const buildQuery = new URL(import.meta.url).search;
const {defaults, renderFields, submission} = await import("./settings-fields.js" + buildQuery);

const ROOT = "/ramili_talk/";
const OPTIONS = "config/config_entries/options/flow";
const CONFIG = "config/config_entries/flow";
const events = {
  event_ring:["phone-ring-outline","green"], event_cry:["baby-face-outline","rose"],
  event_motion:["motion-sensor","blue"], event_sound:["waveform"],
  event_battery:["battery-low","low"], event_critical:["battery-alert-variant-outline","high"],
  event_connectivity:["access-point-network","blue"], event_climate:["thermometer","green"]
};
const symbols = {
  monitor:"cctv", notifications:"bell-outline", readiness:"clipboard-check-outline",
  monitor_status:"connection", monitor_climate:"thermometer", monitor_timers:"timer-outline",
  phones:"cellphone", phone:"account-cog-outline", appearance:"pencil-outline",
  quiet:"weather-night", routing:"account-check-outline",
  test_voice:"account-voice", test_notification:"bell-check-outline", voice:"account-voice",
  events:"bell-ring-outline", android:"android", ios:"apple", edit_camera:"pencil",
  add_camera:"plus", remove_camera:"minus-circle-outline", save_cameras:"check",
  camera_list:"link-variant", talk:"microphone-outline", journal:"history", mode:"account-group-outline",
  init:"cog-outline", recipient:"cellphone", phone_settings:"account-cog-outline", monitor_setup:"cctv",
  camera_pair:"link-variant", manual_path:"pencil-outline", confirm_critical:"bell-ring-outline",
  confirm_event_critical:"bell-ring-outline", initial_events:"bell-ring-outline", by_event:"bell-outline"
};
const shades = {
  monitor:"blue",talk:"green",readiness:"green",phones:"blue",recipient:"blue",journal:"slate",
  monitor_climate:"green",monitor_status:"blue",monitor_timers:"low",remove_camera:"high",
  test_voice:"green",test_notification:"blue",confirm_critical:"high",confirm_event_critical:"high"
};
const symbol = key => events[key] || [symbols[key] || "tune", shades[key]];
const legacy = ["events", "android", "ios", "voice"];
const node = (tag, cls, text) => {
  const element = document.createElement(tag);
  if (cls) element.className = cls;
  if (text != null) element.textContent = text;
  return element;
};
let outline;
const icon = (name, cls) => {
  if (outline) return outline(name,cls);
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
  row.append(pic(...symbol(target)), text, icon("chevron-right", "end"));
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
    this.positions = new Map();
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
    this.dashboard?.update(ha);
    this.toggleAttribute("light", !(ha.themes?.darkMode ?? matchMedia("(prefers-color-scheme: dark)").matches));
    this.widgets?.forEach(item => { item.hass = ha; });
  }
  async open(ha) {
    this.ha = ha;
    this.ru = lang(ha) === "ru";
    this.updateHass(ha);
    ha.connection.addEventListener("disconnected",this.disconnect);
    window.addEventListener("pagehide",this.disconnect);
    const url = file => ROOT + file + buildQuery;
    // The standard forms still work if the optional overview assets fail to load.
    try { outline = (await import("./matrix-icons.js" + buildQuery)).iconNode; } catch {}
    if (this.closed) return;
    const style = node("link");
    style.rel = "stylesheet";
    style.href = url("settings.css");
    const styled = new Promise((ok,fail) => { style.onload=ok; style.onerror=fail; });
    const bar = node("header");
    bar.id = "bar";
    const brand = node("div","brand");
    const logo = node("span","logo");
    logo.append(icon("baby-face-outline"));
    brand.append(logo,document.createTextNode("Ramili"));
    const art = node("img","dream");
    art.alt = "";
    art.src = url("dream.svg");
    this.nav = node("nav","nav");
    this.fallbackHome = button("home",this.t("К разделам","Sections"),"cog-outline");
    this.nav.append(button("back",this.t("Назад","Back"),"arrow-left"),this.fallbackHome);
    this.nav.hidden = true;
    const exit = button("close","","close");
    exit.setAttribute("aria-label",this.t("Закрыть","Close"));
    const summary = button("overview",this.t("Обзор","Overview"),"view-grid-outline");
    summary.setAttribute("aria-label",this.t("Обзор","Overview"));
    summary.title=summary.getAttribute("aria-label");
    summary.id = "overview";
    bar.append(brand,art,this.nav,summary,exit);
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
    await this.overview();
  }
  async overview() {
    if (this.busy || this.closed) return;
    this.busy = this.shell.inert = true;
    this.direct = null;
    this.cameraPage = null;
    try {
      await this.flow.cancel();
      const {Dashboard} = await import("/ramili_talk/matrix.js" + buildQuery);
      if (this.closed) return;
      this.dashboard ??= new Dashboard(this);
      this.form = null;
      this.stopTalkWatch?.();
      this.widgets = [];
      await this.dashboard.show();
      this.shell.replaceChildren();
      this.positions.clear();
    } catch {
      this.dashboard?.hide();
      this.notice = this.t("Обзор недоступен. Открыт список разделов.","Overview unavailable. Showing the list of sections.");
      this.busy = false;
      await this.run(() => this.flow.start());
    } finally {
      this.busy = this.shell.inert = false;
    }
  }
  async cameraSettings(key,slot) {
    let step = await this.options();
    if (step.type === "menu") step = await this.flow.choose("monitor");
    if (step.type === "abort") return step;
    // A single camera skips the picker. Check the revision even in that case
    // so that a change in bindings cannot silently redirect a shortcut.
    const snapshot = await this.ha.callWS({type:"ramili_talk/matrix"});
    if (snapshot.revision !== this.dashboard.data.revision ||
        !snapshot.cameras.some(cam=>cam.model===slot)) {
      return {type:"abort",reason:"changed"};
    }
    if (step.step_id === "monitor") {
      const choices = step.data_schema?.find(f=>f.name==="slot")?.selector?.select?.options;
      if (!choices?.some(c=>(c.value ?? c)===slot)) return {type:"abort",reason:"changed"};
      step = await this.flow.post({slot,navigation:"next"});
    } else if (snapshot.cameras.length !== 1) return {type:"abort",reason:"changed"};
    if (step.type === "abort") return step;
    if (step.step_id === "monitor_setup") step = await this.flow.choose(key);
    if (step.type === "abort") return step;
    if (step.step_id !== key || step.type !== "form") throw Error("Unexpected camera form");
    this.cameraPage = key;
    return step;
  }
  async detail(key,slot) {
    if (this.busy || this.closed) return;
    // Keep the current page visible while the server resolves the next form.
    this.dashboard.dismiss();
    this.dashboard.host.inert = true;
    // Remember which screen was opened from the overview. Substeps still
    // navigate through their own flow, including test and pairing confirmations.
    this.direct = key;
    this.list = null;
    await this.run(async () => {
      if (key === "phone" && Number.isInteger(slot)) {
        const step = await this.options("phone");
        if (step.step_id !== "phone") return step;
        const snapshot = await this.ha.callWS({type:"ramili_talk/matrix"});
        if (snapshot.revision !== this.dashboard.data.revision) return {type:"abort",reason:"changed"};
        // The picker only lists reachable phones. A column index is not a picker index.
        const name = snapshot.phones[slot]?.label;
        const choices = step.data_schema?.find(f=>f.name==="phone")?.selector?.select?.options || [];
        const matches = choices.filter(c=>c.label?.replace(/ · [^\s]+$/u,"")===name);
        if (!name || matches.length !== 1 || snapshot.phones.filter(p=>p.label===name).length !== 1) {
          this.notice = this.t("Проверьте, какой телефон доступен в списке.","Check which phone is available in the list.");
          return step;
        }
        this.direct = "phone_rules";
        return this.flow.post({phone:matches[0].value,navigation:"next"});
      }
      if (slot && ["monitor_timers","monitor_status","monitor_climate"].includes(key)) {
        return this.cameraSettings(key,slot);
      }
      if (["talk","journal","camera_list"].includes(key)) return this.go(key);
      if (key === "routing" || key === "readiness") {
        const initial = await this.options();
        if (initial.type !== "menu") return initial;
        const next = await this.flow.choose("readiness");
        return key === "routing" && next.type === "menu" ? this.flow.choose(key) : next;
      }
      if (!Object.hasOwn(events,key)) return this.options(key);
      const root = await this.options();
      if (root.type !== "menu") return root;
      this.notificationMenu = await this.flow.choose("notifications");
      const list = await this.flow.choose("by_event");
      if (!menu(list).includes(key)) return list;
      return this.flow.choose(key);
    });
  }
  disconnectedCallback() { this.close(); }
  close() {
    if (this.closed) return;
    this.closed = true;
    this.stopTalkWatch?.();
    this.dashboard?.hide();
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
      if (this.cameraPage && next.type === "menu" && next.step_id === "monitor_setup") {
        this.notice = next.description_placeholders?.status || this.t("Сохранено","Saved");
        this.busy = this.shell.inert = false;
        this.ui.removeAttribute("aria-busy");
        return await this.overview();
      }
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
        this.notice = next.reason==="unchanged" ? this.t("Без изменений","No changes") :
          this.flow.config && this.dashboard?.data?.phones?.length ?
          this.t("Камеры сохранены. Заново выберите получателей уведомлений.","Cameras saved. Select your notification recipients again.") :
          this.t("Сохранено","Saved");
        next = await this.flow.start();
      }
      if (next.step_id === "by_event" || Object.hasOwn(events,next.step_id)) {
        // Routing is advisory. If HA is reloading, never report an old recipient count.
        try {
          const info = await this.ha.callWS({type:"ramili_talk/settings"});
          this.info = info.entry_id === this.flow.entryId ? info : null;
        } catch { this.info = null; }
      }
      if (!this.closed && this.direct && !this.draft && !this.pendingCameras &&
          ["by_event","init"].includes(next.step_id) && !next.errors?.base) {
        if (next.description_placeholders?.status) this.notice = next.description_placeholders.status;
        this.busy = false;
        this.shell.inert = false;
        this.ui.removeAttribute("aria-busy");
        await this.overview();
        return;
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
    if (key === "mode") {
      return {type:"local",step_id:key,snapshot:await this.ha.callWS({type:"ramili_talk/matrix"})};
    }
    if (key === "talk") {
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
    if (action === "back" && this.direct && (this.direct === this.page?.step_id ||
        ["no_target","no_phones","no_android","choose_phones","no_cameras"].includes(this.page?.step_id))) action = "overview";
    if (action === "go" && this.isEvent && key === this.page.step_id) return;
    if (action === "save") {
      try { await this.save(); } catch { this.formError(this.t("Проверьте значения полей.","Check the field values.")); }
      return;
    }
    if (action === "preview") return this.preview();
    const leaving = action === "overview" || action === "close" || action === "home" ||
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
    if (action === "overview") {
      this.pendingCameras = this.dirty = false;
      return this.overview();
    }
    if (action === "home") {
      this.direct = false;
      this.cameraPage = null;
    }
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
    const previous = this.$("#right .body");
    if (previous && this.page?.type === "menu") this.remember(this.page.step_id,previous);
    const sidebar = this.$("#left .body");
    if (sidebar?.clientWidth) this.remember("by_event",sidebar);
    if (this.dashboard && !this.dashboard.host.hidden) {
      this.dashboard.hide();
      this.dashboard.host.inert = false;
    }
    this.page = page;
    this.stopTalkWatch?.();
    this.widgets = [];
    this.dirty = false;
    this.form = null;
    const key = page.step_id;
    this.isEvent = Object.hasOwn(events,key);
    const section = this.flow.config ? this.translations.config : this.translations.options;
    this.labels = section.step[key] || {};
    const split = this.isEvent && !!this.list && !this.direct;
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
    this.nav.hidden = key === "init" || !key;
    this.fallbackHome.hidden = !!this.direct;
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
    if (page.type === "menu") this.restore(key,body);
    if (split) this.restore("by_event",this.$("#left .body"));
  }
  remember(key,body) {
    this.positions.set(key,{top:body.scrollTop, open:[...body.querySelectorAll("details")].map(d=>d.open)});
  }
  restore(key,body) {
    const saved=this.positions.get(key);
    if (!saved) return;
    body.querySelectorAll("details").forEach((d,i)=>{if(saved.open[i])d.open=true;});
    body.scrollTop=saved.top;
  }
  heading(parent,title,id) {
    const row = node("div","hero");
    row.append(pic(...symbol(id)));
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
    if (id === "camera_list" && this.pendingCameras) {
      body.append(node("p","note",this.t("В списке есть несохранённые изменения.","The list has unsaved changes.")));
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
    this.heading(body,labels.notifications.title,"notifications");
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
      // Before HA restarts, its old schema still requires the previous value on save.
      const fields = page.step_id === "monitor_timers"
        ? this.schema.filter(field => field.name !== "fade") : this.schema;
      renderFields(card,fields,this.data,this.context);
      this.form.append(card);
    }
    this.priorityHints();
    const test = this.action === "send";
    const next = this.action === "next" && !page.last_step;
    const name = this.flow.config && page.step_id === "edit_camera" ? this.t("Далее","Next") :
      this.flow.config && page.step_id === "remove_camera" ? this.t("Убрать из списка","Remove from list") :
      this.flow.config ? this.t("Применить к списку","Apply to list") :
      this.translations.selector.navigation.options[next ? "next" : test ? "send" : "save"];
    foot.append(button("save",name,next ? "arrow-right" : test ? "send-outline" : "check","primary"));
  }
  priorityHints() {
    // Both the individual and bulk event editors offer the same platform settings.
    const step = this.page.step_id;
    for (const select of this.form.querySelectorAll("select[data-key]")) {
      const key = select.dataset.key;
      const ios = key === "ios_level" || (step === "ios" && key.endsWith("_level"));
      const android = key === "importance" || (step === "android" && key.endsWith("_level"));
      if (!ios && !android) continue;
      const ring = step === "event_ring" || key === "ring_level";
      const text = ios ? this.t(
        "Ramili не задаёт приоритет. Действуют настройки уведомлений и фокусирования iPhone.",
        "Ramili leaves the priority unset. Your iPhone notification and Focus settings apply.")
        : ring ? this.t("Для вызова Ramili запрашивает высокую важность. Учитываются настройки канала Android.",
          "Ramili requests high importance for calls. Android channel settings apply.")
        : this.t("Важность определяют настройки канала Android.","Android uses the channel’s importance.");
      const hint = node("small","priority",text);
      hint.id = "auto-"+key;
      select.setAttribute("aria-describedby",hint.id);
      select.closest(".form-item").append(hint);
      const show = () => { hint.hidden = select.value !== "auto"; };
      select.addEventListener("change",show);
      show();
    }
  }
  mediaPlatform(phone) {
    // Older dashboards only report whether Companion can use Android speech.
    if (!Object.hasOwn(phone,"platform")) return phone.android ? "android" : "ios";
    if (phone.platform === "android") return "android";
    return ["ios","ipados"].includes(phone.platform) ? "ios" : null;
  }
  cameraButton(platform) {
    if (platform === "android") return "PiP";
    if (platform === "ios") return this.t("Камера и рация","Camera & talk");
    return this.t("PiP / Камера","PiP / Camera");
  }
  mediaItems(platform) {
    return [
      ["snapshots",this.t("Снимок","Snapshot"),"image-outline"],
      ["button_camera",this.cameraButton(platform),"cctv"],
      ["button_light",this.t("Ночник","Night light"),"weather-night"],
      ["button_pause",this.t("Пауза 15 мин","Pause 15 min"),"pause-circle-outline"]
    ];
  }
  mediaCameras() {
    const field = this.schema.find(f=>f.name==="event_cameras");
    return (field?.selector?.select?.options || []).map(o=>typeof o==="string" ? {value:o,label:o} : o);
  }
  mediaChoices(items) {
    const card = node("section","card pad mediaChoices");
    const title = node("h2");
    title.append(icon("image-outline"),this.t("Снимки и кнопки","Snapshots and buttons"));
    card.append(title);
    const cameras = this.mediaCameras();
    for (const {value,label} of cameras) {
      const group = node("fieldset");
      const legend = node("legend","title",label);
      const skipped = node("small","",this.t("Камера не выбрана для события","Camera not selected for this event"));
      skipped.dataset.excluded = value;
      const grid = node("div","mediaGrid");
      for (const [key,name] of items) {
        const option = node("label","check");
        const box = node("input");
        box.type = "checkbox";
        box.dataset.key = key;
        box.value = value;
        box.checked = this.data[key].includes(value);
        box.onchange = () => {
          const selected = new Set(this.data[key]);
          if (box.checked) selected.add(value);
          else selected.delete(value);
          // Keep schema order so toggling twice restores the original draft.
          this.data[key] = cameras.map(c=>c.value).filter(slot=>selected.has(slot));
          this.change();
        };
        option.append(box,node("span","",name));
        grid.append(option);
      }
      group.append(legend,skipped,grid);
      card.append(group);
    }
    for (const [key,name] of items) {
      const error = this.context.errors[key];
      if (error) card.append(node("div","err",name+" · "+error));
    }
    card.append(node("small","hint",this.labels.data_description?.button_camera),
      node("small","hint",this.t(
        "Снимок может быть виден на экране блокировки. «Ночник» появится, когда он выключен. Пауза действует на этом телефоне для движения и звука со всех камер.",
        "A snapshot may appear on the lock screen. Night light appears when the light is off. Pause mutes motion and sound alerts from all cameras on this phone.")));
    return card;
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
    this.form.classList.add("event-form");
    fields(people,["enabled","phones","event_cameras"]);
    this.prediction = node("div","hint");
    people.append(this.prediction);
    this.form.append(people);
    const phones = this.dashboard?.data?.phones || [];
    const items = this.mediaItems(phones.length && phones.every(p => this.mediaPlatform(p)==="android")
      ? "android" : undefined);
    if (items.every(([key])=>Array.isArray(this.data[key]))) {
      this.form.append(this.mediaChoices(items));
      items.forEach(([key])=>shown.add(key));
    }
    const card = node("div","card platforms");
    const android = disclosure("Android","cellphone",!this.direct);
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
      [this.t("Снимки и кнопки","Snapshots and buttons"),"image-outline",["snapshots","actions"]],
      [this.t("Ночной режим и повторы","Quiet hours and repeats"),"weather-night",["repeat","night"]]
    ]) {
      if (!this.schema.some(f=>names.includes(f.name) && !shown.has(f.name))) continue;
      const section = disclosure(title,glyph,names.some(name=>this.context.errors[name]));
      fields(section.lastElementChild,names);
      card.append(section);
    }
    const remaining = this.schema.filter(f=>!shown.has(f.name));
    if (remaining.length) throw Error("unhandled event fields");
    this.form.append(card);
    this.change();
  }
  receivers() {
    if (Array.isArray(this.data.event_cameras) && !this.data.event_cameras.length) return [];
    const eligible = this.info?.eligible;
    if (!eligible) return null;
    const phones = this.schema.find(f=>f.name==="phones")?.selector?.select?.options || [];
    return phones.filter(p => this.data.enabled && eligible.includes(p.value) &&
        this.data.phones?.includes(p.value)).map(p=>p.label);
  }
  change() {
    this.dirty = JSON.stringify(this.data) !== this.before;
    // These pages choose the next form. Selecting a record alone changes nothing.
    if (["edit_camera","monitor","phone"].includes(this.page.step_id)) this.dirty = false;
    if (!this.isEvent) return;
    for (const caption of this.form.querySelectorAll("[data-excluded]")) {
      caption.hidden = this.data.event_cameras.includes(caption.dataset.excluded);
    }
    const active = this.$("#left .active .sub");
    if (active) {
      const summary = this.list.description_placeholders["summary_"+this.page.step_id.slice(6)];
      active.textContent = this.dirty || this.draft ? this.t("Есть несохранённые изменения","Unsaved changes") : summary;
    }
    const phones = this.receivers();
    this.prediction.textContent = !this.data.enabled ? this.t("Уведомления об этом событии выключены.","Alerts for this event are off.") :
      !this.data.phones?.length ? this.t("Выберите хотя бы один телефон.","Choose at least one phone.") :
      this.data.event_cameras?.length===0 ? this.t("Камеры не выбраны. Уведомлений не будет.","No cameras selected. No alerts will be sent.") :
      !phones ? this.t("Режим доставки пока недоступен.","Delivery mode currently unavailable.") :
      this.t("По режиму «","With “") + this.modeLabel(this.info.mode) + this.t("» подходят ","”, eligible phones · ") +
        phones.length + this.t(" из "," of ") + this.data.phones.length;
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
      event_connectivity:[this.t("Видеоняни","Baby monitors"),this.t("Камера недоступна.","Camera unavailable.")],
      event_climate:[this.t("Микроклимат","Climate"),this.t("Температура выше порога","Temperature above the limit")]
    }[this.page.step_id];
    const cameras = this.mediaCameras().filter(c=>this.data.event_cameras?.includes(c.value));
    const camera = Array.isArray(this.data.event_cameras)
      ? (cameras.length===1 ? cameras[0].label : "")
      : ["event_battery","event_critical"].includes(this.page.step_id) ? "VRC400" : "";
    const card = node("div","card line");
    const text = node("div","text");
    text.append(node("small","","Home Assistant · Ramili"),node("span","title",camera ? title+" · "+camera : title),
      node("span","sub",message));
    card.append(pic(...events[this.page.step_id]),text);
    const voice = this.form.querySelector('[data-voice][aria-pressed="true"]')?.textContent;
    const active = this.t("С учётом режима","Selected by mode");
    const group = people?.length ? people.join(", ") : people ? this.t("Никто","No one") : "—";
    const automatic = this.t("Автоматически","Automatic");
    const option = key => this.form.querySelector('[data-key="'+key+'"] option:checked')?.textContent;
    const level = option("importance");
    content.append(card);
    // Resolve a platform only for known recipients, not by their column order.
    const targets = this.dashboard?.data?.phones?.filter(p=>people?.includes(p.label)) || [];
    const platforms = new Set(targets.map(p=>this.mediaPlatform(p)).filter(Boolean));
    const known = targets.length > 0 && targets.length === people?.length;
    const platform = known && platforms.size === 1 ? [...platforms][0] : undefined;
    if (known && !platforms.size && cameras.length) {
      content.append(node("small","hint",this.t("Предпросмотр снимков и кнопок недоступен.",
        "Snapshot and button preview unavailable.")));
    } else for (const {value,label} of cameras) {
      const row = node("div","mediaPreview");
      row.dataset.camera = value;
      if (cameras.length>1) row.append(node("span","title",label));
      let hasButtons = false;
      for (const [key,name,glyph] of this.mediaItems(platform)) {
        const selected = this.data[key] ?? this.data.actions;
        if (!selected?.includes(value)) continue;
        if (key!=="snapshots") hasButtons = true;
        const tag = node("span","mediaTag");
        tag.dataset.key = key;
        tag.append(icon(glyph),name);
        row.append(tag);
      }
      if (!hasButtons) row.append(node("small","",this.t("Без кнопок","No buttons")));
      content.append(row);
    }
    if (Array.isArray(this.data.event_cameras) && !cameras.length) {
      content.append(node("small","hint",this.t("Нет выбранных камер","No cameras selected")));
    }
    content.append(node("p","report",active+" · "+group),
      node("p","note",["Android · "+(this.data.channel || automatic),level,voice && (this.t("Голос","Speech")+" · "+voice)].filter(Boolean).join("\n")),
      node("p","note",["iPhone",option("ios_level"),this.data.ios_sound].filter(Boolean).join(" · ")),
      node("small","",this.t("Пример без отправки. Отдельно проверьте паузы и доставку в «Кому придёт сейчас?».",
        "Preview only. Check pauses and routing separately under “Who would be notified now?”.")));
    this.prompt(this.t("Пример уведомления","Notification preview"),content);
    // The default focus on Close can scroll past the example on short screens.
    this.ask.scrollTop = 0;
  }
  local(body,foot) {
    const {step_id:id,mapping,rows} = this.page;
    if (id === "journal") {
      this.heading(body,this.t("Журнал событий","Event log"),id);
      body.append(node("p","intro",this.t("События с момента запуска HA. Доставку проверяйте на телефоне.",
        "Events since HA started. Check delivery on your phone.")));
      const log = node("div","card journal");
      body.append(log);
      if (!rows.length) log.append(node("p","sub",this.t("Событий пока нет","No events yet")));
      for (const row of rows) {
        const item = node("div","log");
        item.append(node("small","",row.time + " · " + (row.name || row.model)),node("span","",row.label));
        log.append(item);
      }
      foot.append(link("journal",this.t("Обновить","Refresh")));
      return;
    }
    if (id === "mode") {
      this.heading(body,this.t("Уведомления и вызов","Alerts and calls"),id);
      body.append(node("p","intro",this.t("Общий режим для всех камер. В каждом событии можно сузить список телефонов.",
        "Shared by all cameras. Each event can restrict the selected phones further.")));
      const {entity,mode,options} = this.page.snapshot;
      if (!entity || !Array.isArray(options) || !options.includes(mode)) {
        body.append(node("p","err",this.t("Режим недоступен. Проверьте список телефонов.","Mode unavailable. Check your phones.")));
        return;
      }
      this.form = node("form","card pad");
      this.form.onsubmit = e => e.preventDefault();
      this.error = node("p","err");
      this.data = {mode};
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
      "Значение 0 оставляет громкость как есть. Если она ниже минимума, HA попробует поднять её на время разговора и вернуть обратно. Изменения сохраняются сразу. Для привязки Smart Life раскройте камеру.",
      "Zero keeps the current volume. If the speaker is quieter than the minimum, HA tries to raise it during talkback and restore it afterwards. Changes save immediately. Expand a camera to link Smart Life.")));
    const talks = node("div","talks");
    const empty = node("p","err",this.t("Нет доступных камер","No cameras available"));
    body.append(talks,empty);
    // Replace only a changed camera. Remounting a different camera's widgets
    // while its microphone is in use would interrupt the call.
    const groups = new Map();
    const paint = rows => {
      for (const [model,group] of groups) {
        if (rows[model]?.camera || rows[model]?.video_disabled === true) continue;
        group.remove();
        groups.delete(model);
      }
      for (const [model,row] of Object.entries(rows)) {
        if (!/^(RV100|VRC400)(_[1-9]\d*)?$/.test(model) || (!row?.camera && row?.video_disabled !== true)) continue;
        const key = JSON.stringify([row.camera,row.name,row.video_disabled]);
        const previous = groups.get(model);
        if (previous?.key === key) continue;
        const group = node("section","talk-group");
        group.key = key;
        groups.set(model,group);
        const title = row.name && row.name !== model ? row.name + " · " + model : model;
        group.append(node("h2","",title));
        if (row.video_disabled === true) {
          group.append(node("p","note",this.t(
            "Рация недоступна. Включите видео ONVIF в Home Assistant → Настройки → Система → Исправления.",
            "Talk is unavailable. Enable ONVIF video in Home Assistant → Settings → System → Repairs.")));
        } else for (const tag of ["ramili-talk-volume","ramili-talk"]) {
          const widget = node(tag);
          widget.setConfig({model,camera:row.camera});
          widget.hass = this.ha;
          group.append(widget);
        }
        if (previous) previous.replaceWith(group);
        else talks.append(group);
      }
      this.widgets = talks.querySelectorAll("ramili-talk-volume,ramili-talk");
      empty.hidden = groups.size > 0;
    };
    paint(mapping);
    let version = 0, active = true;
    const sub = this.ha.connection.subscribeMessage?.(() => {
      if (!active) return;
      const request = ++version;
      this.ha.callWS({type:"ramili_talk/panel"}).then(rows => {
        if (request === version && talks.isConnected && !this.closed) paint(rows);
      }).catch(()=>{});
    },{type:"ramili_talk/subscribe_video"}).catch(()=>{});
    this.stopTalkWatch = () => {
      this.stopTalkWatch = null;
      active = false;
      ++version;
      sub?.then(stop => stop?.()).catch(()=>{});
    };
  }
  async setRecipients(snapshot, value) {
    const {entity,options,revision} = snapshot;
    if (!entity || !Number.isInteger(value) || !options[value]) throw Error("changed");
    const result = await this.ha.callWS({
      type:"ramili_talk/matrix_set",kind:"recipients",revision,index:0,value
    });
    if (result.entity !== entity || result.mode !== options[value]) throw Error("changed");
    return result;
  }
  async saveMode() {
    const {snapshot} = this.page;
    await this.run(async () => {
      try {
        await this.setRecipients(snapshot,snapshot.options.indexOf(this.data.mode));
        this.notice = this.t("Режим сохранён","Delivery mode saved");
      } catch {
        this.notice = this.t("Сохранение не подтверждено. Проверьте режим.","Save not confirmed. Check the delivery mode.");
        return this.go("mode");
      }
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
