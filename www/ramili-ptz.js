// Ramili RV100 · Home Assistant · native picture-elements overlay + control strip.
// Module only talks to HA. No access to the stream, credentials or camera IP.
const controls = new Map();
const domains = {script:"script",stop:"button",privacy:"switch",camera:"camera"};
// One remote per camera, shared by the overlay, button strip and player dock.
// Explicit scripts keep their original binding even on standalone dashboards.
const remoteKey = c => c.script || c.model + ":" + c.camera;
const sameTarget = (a,b) => remoteKey(a) === remoteKey(b) &&
  Object.keys(domains).every(k => a[k] === b[k]);
const validScript = (entity) => ["on","off"].includes(entity?.state) &&
  entity.attributes?.mode === "restart" && entity.attributes?.icon === "mdi:pan" &&
  !entity.attributes?.restored;
const language = hass => /^ru(?:-|$)/i.test(hass?.language || hass?.locale?.language || hass?.config?.language || "") ? "ru" : "en";
const labels = {
  busy: ["Camera busy", "Камера занята"],
  camera_changed: ["Camera changed. Refresh the dashboard", "Камера изменилась. Обновите панель"],
  forbidden: ["You do not have permission to control this camera", "Нет прав на управление камерой"],
  camera_unavailable: ["Camera unavailable", "Камера недоступна"],
  ptz_unavailable: ["Pan and tilt unavailable", "Поворот недоступен"],
  offline: ["Disconnected from HA", "Нет связи с HA"],
  mismatch: ["Check the dashboard and joystick settings", "Сверьте настройки панели и джойстика"],
  script: ["Check the joystick script", "Проверьте сценарий джойстика"],
  video: ["Video unavailable", "Видео недоступно"],
  stop: ["Check the stop button", "Проверьте кнопку остановки"],
  privacy: ["Check the privacy switch", "Проверьте переключатель приватности"],
  private: ["Privacy mode", "Приватный режим"],
  failed: ["Command failed", "Команда не прошла"],
  overlay: ["Add the joystick overlay to the video", "Добавьте слой джойстика на видео"],
  select: ["Select a connected RV100", "Выберите подключённую RV100"],
  identifier: ["Check the entity ID for", "Проверьте идентификатор"],
  preview: ["Preview", "Просмотр"],
  controls: ["Camera controls", "Поворот камеры"],
  LEFT: ["Left", "Влево"],
  UP: ["Up", "Вверх"],
  STOP: ["Stop", "Стоп"],
  DOWN: ["Down", "Вниз"],
  RIGHT: ["Right", "Вправо"],
  ARM: ["Joystick and video swipes", "Джойстик и свайпы по видео"],
  swipes: ["Swipes", "Свайпы"],
  done: ["Done", "Готово"],
  show: ["Show joystick", "Показать джойстик"],
  hide: ["Hide joystick", "Свернуть джойстик"]
};
const commandErrors = new Set(["busy", "camera_changed", "forbidden", "camera_unavailable", "ptz_unavailable"]);
const sectors = ["RIGHT","DOWN","LEFT","UP"];
const keyDirs = { ArrowRight:"RIGHT", ArrowLeft:"LEFT", ArrowUp:"UP", ArrowDown:"DOWN" };
const listen = (target, events, fn, signal) => events.split(" ").forEach(e =>
  target.addEventListener(e, fn, {signal}));
function inEditor(el) {
  for (let n=el; n; n=n.getRootNode()?.host) {
    if (n.preview === true || /(?:dialog-edit-card|card-preview|element-editor)/.test(n.localName)) return true;
  }
  return false;
}
class Remote {
  nodes = new Set();
  active = false;
  direction = "";
  message = "";
  serial = 0;
  add(el) {
    this.nodes.add(el);
    this.update(el);
  }
  remove(el) {
    this.reset();
    this.nodes.delete(el);
    if (!this.nodes.size) {
      controls.delete(remoteKey(el.cfg));
      clearTimeout(this.flash);
      this.hass = null;
    } else {
      this.update(this.nodes.values().next().value);
    }
  }
  update(el) {
    if (!el.ha) return;
    this.hass = el.ha;
    const c = el.cfg, s = this.hass.states || {};
    const mismatch = [...this.nodes].some(n => !sameTarget(n.cfg,c));
    this.cfg = c;
    const online = this.hass.connected !== false && this.hass.connection?.connected !== false;
    const state = id => s[id]?.state;
    this.reason = !online ? "offline" :
      mismatch ? "mismatch" :
      c.script && !validScript(s[c.script]) ? "script" :
      !s[c.camera] || ["unavailable","unknown"].includes(state(c.camera)) ? "video" :
      state(c.stop) === "unavailable" || s[c.stop]?.attributes?.restored ||
        s[c.stop]?.attributes?.icon !== "mdi:stop-circle-outline" ? "stop" :
      s[c.privacy]?.attributes?.icon !== "mdi:incognito" ||
        s[c.privacy]?.attributes?.restored ? "privacy" :
      state(c.privacy) === "on" ? "private" :
      state(c.privacy) !== "off" ? "camera_unavailable" : "";
    if (this.reason && (this.active || this.pointer)) this.reset();
    this.paint();
  }
  paint() {
    for (const n of this.nodes) n.paint(this);
  }
  note(text) {
    clearTimeout(this.flash);
    this.message = text;
    this.paint();
    this.flash = setTimeout(()=>{this.message="";this.paint()},2400);
  }
  send(dir, continuous=false) {
    const ha=this.hass;
    if (!ha || ha.connected===false || ha.connection?.connected===false) {
      this.note("offline");
      return;
    }
    const {script,model,camera}=this.cfg;
    if (script && !validScript(ha.states?.[script])) return;
    if (dir !== "STOP" && (this.reason || document.hidden || !sectors.includes(dir))) return;
    const op=++this.serial;
    const held=continuous && dir !== "STOP";
    if (held) this.waiting=op;
    const failed=error=>{
      if (op!==this.serial || !this.nodes.size) return;
      // Another client can own the motor. A rejected hold must not stop theirs.
      if (!script && error?.code === "busy") this.running=false;
      this.finish(false);
      this.note(commandErrors.has(error?.code) ? error.code : "failed");
    };
    try {
      // Both paths start a bounded turn in HA. Never retry through the other path.
      const request=script ? ha.callService("script","turn_on",{
        entity_id:script, variables:{direction:dir, continuous:held}
      }) : ha.callWS({
        type:"ramili_talk/ptz", model, camera, direction:dir, continuous, large:false
      });
      Promise.resolve(request).then(()=>{if(this.waiting===op)this.waiting=0},failed);
    } catch (error) { failed(error); }
  }
  arm(want) {
    if (want && (this.reason || ![...this.nodes].some(n=>n.overlay))) {
      this.note(this.reason || "overlay");
      return;
    }
    this.finish(false);
    this.active=want;
    this.refresh();
    this.paint();
  }
  refresh() {
    clearTimeout(this.idle);
    if (this.active) this.idle=setTimeout(()=>this.reset(),20000);
  }
  begin(owner,id,mode,x,y) {
    if (this.reason || this.pointer || document.hidden) return false;
    this.pointer={owner,id,mode,x,y};
    this.refresh();
    this.limit=setTimeout(()=>this.finish(false),4000);
    return true;
  }
  steer(dir) {
    if (!this.pointer || this.direction===dir || this.reason) return;
    this.direction=dir;
    this.paint();
    if (!dir) { this.halt(); return; }
    if (this.running) { this.pulse(); return; }
    // A quick tap becomes one bounded HA step. A hold renews a short server lease.
    if (!this.startTimer) this.startTimer=setTimeout(()=>this.pulse(),130);
  }
  pulse() {
    this.startTimer=0;
    clearTimeout(this.repeat);
    if (!this.pointer || !this.direction || document.hidden || this.reason ||
        this.pointer.owner.getRootNode()?.host?.matchesCamera?.()===false) {
      this.finish(false);return;
    }
    const now=performance.now();
    if (this.running && now-this.lastPulse>780) {this.finish(false);return;}
    // Stop instead of building up commands when a connection is slow.
    if (this.running && this.waiting) {
      if (now-this.lastPulse>640) { this.finish(false);return; }
      this.repeat=setTimeout(()=>this.pulse(),100);
      return;
    }
    this.running=true;
    this.lastPulse=now;
    this.repeat=setTimeout(()=>this.pulse(),450);
    this.send(this.direction,true);
  }
  halt(force=false) {
    clearTimeout(this.startTimer); this.startTimer=0;
    clearTimeout(this.repeat);
    const stop=force || this.running;
    this.running=false; this.waiting=0;
    // A release can precede a busy reply. End only this connection's hold.
    // The explicit STOP button can still stop the camera from any client.
    if (stop) this.send("STOP",!force);
  }
  finish(tap,force=false) {
    const p=this.pointer, d=this.direction;
    const step=p && tap && !force && !this.running && this.startTimer && d &&
      p.owner.getRootNode()?.host?.matchesCamera?.()!==false;
    this.pointer=null; this.direction="";
    clearTimeout(this.limit);
    this.halt(force);
    if (step) this.send(d);
    if (p && p.id>=0 && p.owner.hasPointerCapture?.(p.id)) p.owner.releasePointerCapture(p.id);
    this.refresh();
    this.paint();
  }
  reset() {
    this.active=false;
    this.finish(false);
  }
}

class Surface extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
  }
  setConfig(config) {
    if (config.script === undefined && !(typeof config.model === "string" && /^RV100(?:_(?:[2-9]|[1-9][0-9]+))?$/.test(config.model)))
      throw new Error(this.t("select"));
    for (const [k,domain] of Object.entries(domains)) {
      const id=config[k];
      if (k === "script" && id === undefined) continue;
      if (typeof id!=="string" || !id.startsWith(domain+".") || !/^[a-z]+\.[a-z0-9_]+$/.test(id) ||
          id.endsWith(".all") || id.endsWith(".none")) throw new Error(this.t("identifier")+" "+k);
    }
    const changed=this.cfg && !sameTarget(this.cfg,config);
    if (changed) this.disconnectRemote();
    this.cfg={...config};
    if (this.isConnected && !this.remote) this.connectRemote();
  }
  t(key) {
    const lang=this.language ?? language(this.ha ?? document.querySelector("home-assistant")?.hass);
    return key ? labels[key][lang === "ru" ? 1 : 0] : "";
  }
  set hass(v) {
    this.ha=v;
    if (this.previewOnly) this.paint({active:false,direction:"",reason:"preview",message:""});
    else this.remote?.update(this);
  }
  get hass(){return this.ha}
  connectedCallback() {
    if (this.cfg && !this.remote) this.connectRemote();
  }
  disconnectedCallback(){this.disconnectRemote()}
  disconnectRemote() {
    this.abort?.abort();
    this.remote?.remove(this);
    this.remote=null;
    this.paintKey=null;
  }
  connectRemote() {
    this.abort=new AbortController();
    const sig=this.abort.signal;
    if (inEditor(this)) {
      this.previewOnly=true;
      this.paint({active:false,direction:"",reason:"preview",message:""});
      return;
    }
    this.previewOnly=false;
    const id=remoteKey(this.cfg);
    if (!controls.has(id)) controls.set(id,new Remote());
    this.remote=controls.get(id);
    this.remote.add(this);
    const reset=()=>this.remote?.reset();
    listen(window,"pagehide blur",reset,sig);
    listen(document,"visibilitychange",()=>{if(document.hidden)reset()},sig);
    listen(document,"keydown",e=>{
      if (e.key==="Escape" && (this.remote.active || this.remote.pointer)) reset();
    },sig);
    listen(document,"pointerdown",e=>{
      const p=this.remote.pointer;
      if(p && p.id!==e.pointerId) this.remote.finish(false);
    },sig);
    listen(this.shadowRoot,"contextmenu dragstart",e=>e.preventDefault(),sig);
    this.bind(sig);
  }
  capture(el,mode,cb,sig) {
    const current=e=>this.remote?.pointer?.owner===el && this.remote.pointer.id===e.pointerId;
    listen(el,"pointerdown",e=>{
      if (!e.isTrusted || e.isPrimary===false || e.button!==0) return;
      if (!this.remote.begin(el,e.pointerId,mode,e.clientX,e.clientY)) return;
      try{el.setPointerCapture(e.pointerId)}catch{this.remote.finish(false);return}
      e.stopPropagation();
      cb(e,true);
    },sig);
    listen(el,"pointermove",e=>{if(e.isTrusted && current(e)) cb(e,false)},sig);
    listen(el,"pointerup pointercancel lostpointercapture",e=>{
      if (!current(e)) return;
      e.stopPropagation();
      this.remote.finish(e.isTrusted && e.type==="pointerup");
    },sig);
  }
}
function drawSet(el,r) {
  // Docks share their owner's remote. A language change must not release
  // a held direction or replace the button with pointer capture.
  const lang=language(r.hass ?? el.ha);
  if (lang!==el.language) {
    el.language=lang;
    el.shadowRoot.querySelector('[role="group"]')?.setAttribute("aria-label",el.t("controls"));
    for (const button of el.btns || el.buttons || []) {
      button.title=el.t(button.id);
      button.setAttribute("aria-label",button.title);
    }
    el.updateFold?.();
  }
  const state=[lang,r.active,r.direction,r.reason,r.message].join("|");
  if (state===el.paintKey) return false;
  el.paintKey=state;
  return true;
}
function steerAxes(remote,p,dx,dy){
  const distance=Math.hypot(dx,dy);
  const dead=remote.direction?9:p.stick?12:18;
  if(distance<dead){
    remote.steer("");
    if (p.stick && distance<9) p.axis=null;
    return;
  }
  p.moved=true;
  // A swipe stays on the first clear axis. The stick can be re-centred.
  const ax=Math.abs(dx),ay=Math.abs(dy);
  if (!p.axis) {
    if(Math.max(ax,ay)<1.12*Math.min(ax,ay))return;
    p.axis=ax>ay?"x":"y";
  }
  const horizontal=p.axis==="x";
  const delta=horizontal?dx:dy;
  if(Math.abs(delta)<dead){remote.steer("");return;}
  remote.steer(horizontal?(delta>0?"RIGHT":"LEFT"):(delta>0?"DOWN":"UP"));
}
class VideoPad extends Surface {
  constructor() {
    super();
    this.overlay=true;
    this.shadowRoot.innerHTML=`
      <style>
        :host{display:block;position:absolute;inset:0;pointer-events:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
        #surface{position:absolute;inset:0;overflow:hidden;border-radius:var(--ha-card-border-radius,12px);box-shadow:inset 0 0 0 2px #42d4c0a8;display:none}
        :host([armed]) #surface{display:block;touch-action:none;pointer-events:auto;cursor:grab}
        #pad{position:absolute;box-sizing:border-box;left:12px;top:52%;transform:translateY(-50%);height:min(98px,59%);aspect-ratio:1;border-radius:50%;background:#0d192bb8;box-shadow:0 2px 8px #0003,inset 0 0 0 1px #fff5;touch-action:none}
        #pad::before{content:"";position:absolute;inset:21%;border:1px solid #ffffff3d;border-radius:50%}
        i{position:absolute;inset:5px;text-align:center;transform:rotate(var(--a))}
        i::after{content:"";display:inline-block;width:6px;height:6px;border:2px solid #fffc;border-left:0;border-bottom:0;transform:translateY(-3px) rotate(-45deg)}
        i.on::after{border-color:#69ffe6}
        #nub{position:absolute;inset:32%;border-radius:50%;background:#f4fffeef;box-shadow:0 2px 5px #0004;transform:translate(var(--dx,0),var(--dy,0));transition:transform 80ms ease-out}
        #pad.moving #nub{background:#75ffe9}
        #surface:active{cursor:grabbing}
        #pad *{pointer-events:none}
        @media(prefers-reduced-motion:reduce){#nub{transition:none}}
      </style>
      <div id="surface" aria-hidden="true">
        <div id="pad">${sectors.map((dir,i)=>'<i data-sector="'+dir+'" style="--a:'+(i*90+90)+'deg"></i>').join("")}<b id="nub"></b></div>
      </div>`;
    this.pad=this.shadowRoot.getElementById("pad");
    this.area=this.shadowRoot.getElementById("surface");
  }
  bind(sig) {
    this.watchPlayer(sig);
    listen(this.area,"pointerup",e=>{
      const p=this.remote.pointer;
      if(p?.owner===this.area && p.id===e.pointerId && !p.stick && !p.moved && Math.hypot(e.clientX-p.x,e.clientY-p.y)<7){
        this.remote.reset();
        this.dispatchEvent(new CustomEvent("hass-more-info",{bubbles:true,composed:true,detail:{entityId:this.cfg.camera}}));
      }
    },sig);
    this.capture(this.area,"pan",(e,first)=>{
      const p=this.remote.pointer;
      if(first) {
        const rect=this.pad.getBoundingClientRect();
        const cx=rect.left+rect.width/2,cy=rect.top+rect.height/2;
        p.stick=Math.hypot(e.clientX-cx,e.clientY-cy)<=rect.width*.55;
        if(p.stick){p.x=cx;p.y=cy}
      }
      const dx=e.clientX-p.x,dy=e.clientY-p.y;
      steerAxes(this.remote,p,dx,dy);
    },sig);
    listen(this.area,"click dblclick",e=>{e.preventDefault();e.stopPropagation()},sig);
  }
  // Match only the configured camera. Native event hooks work for bottom
  // sheets and desktop dialogs. A short scoped fallback covers cached dialogs.
  watchPlayer(signal) {
    if(!this.cfg.camera)return;
    const find=()=>{
      if(signal.aborted || this.dock?.isConnected)return;
      const app=document.querySelector("home-assistant");
      const roots=[document,app?.shadowRoot,app?.shadowRoot?.querySelector("home-assistant-main")?.shadowRoot];
      const dialog=roots.map(r=>r?.querySelector("ha-more-info-dialog")).find(Boolean);
      if(!dialog?.shadowRoot)return;
      const inspect=(node,depth)=>{
        if (!node || depth>7)return;
        const el=node.querySelector("more-info-camera");
        if(el)return el;
        for(const child of node.querySelectorAll("*")){
          if (!child.shadowRoot)continue;
          const found=inspect(child.shadowRoot,depth+1);
          if(found)return found;
        }
      };
      this.mountDock(inspect(dialog.shadowRoot,0));
    };
    const seen=e=>{
      const path=e.composedPath();
      if(path[0]?.localName==="ramili-ptz-dock")return;
      const info=path.find(el=>el.localName==="more-info-camera");
      if(info && this.stockPlayer && info.shadowRoot?.querySelector("ha-camera-player")===this.stockPlayer && !this.matchesPlayer?.())this.unmountDock();
      if(info?.stateObj?.entity_id!==this.cfg.camera)return;
      queueMicrotask(()=>{if(!signal.aborted)this.mountDock(info)});
    };
    for(const ev of ["camera-controls-height-changed","camera-aspect-ratio-changed","camera-stream-status-changed"])
      window.addEventListener(ev,seen,{capture:true,signal});
    window.addEventListener("hass-more-info",e=>{
      if(e.detail?.entityId!==this.cfg.camera)return;
      this.remote.reset();
      for(const delay of [100,350,1000,2500,5000])setTimeout(find,delay);
    },{capture:true,signal});
    signal.addEventListener("abort",()=>this.unmountDock(),{once:true});
  }
  mountDock(info) {
    const player=info?.shadowRoot?.querySelector("ha-camera-player");
    const valid=()=>info?.isConnected && player?.isConnected &&
      info.stateObj?.entity_id===this.cfg.camera && player.stateObj?.entity_id===this.cfg.camera;
    if(!valid())return;
    if(this.dock?.isConnected && this.stockPlayer===player){
      this.adjustDock?.();return;
    }
    this.unmountDock();
    if(info.shadowRoot.querySelector("ramili-ptz-dock"))return;
    const localAbort=new AbortController();
    const make=()=>{
      const el=document.createElement("ramili-ptz-dock");
      el.matchesCamera=valid;
      el.setConfig(this.cfg);
      el.hass=this.ha;
      return el;
    };
    this.stockPlayer=player;
    this.matchesPlayer=valid;
    this.dock=make();
    const dock=this.dock;
    dock.onRemoved=()=>queueMicrotask(()=>{
      if(this.dock===dock && !dock.isConnected)this.unmountDock();
    });
    this.remote.reset();
    info.shadowRoot.append(this.dock);
    let fsPad,fsFrame,fsStyle,frameId=0;
    const leave=()=>{
      fsPad?.remove();
      fsStyle?.remove();
      fsFrame?.removeAttribute("data-ramili-dock");
      fsPad=fsStyle=fsFrame=null;
    };
    const wide=window.matchMedia("(orientation: landscape)");
    const place=()=>{
      const frame=player.shadowRoot?.querySelector(".player");
      const full=frame && (player.shadowRoot.fullscreenElement===frame ||
        frame.matches(":fullscreen") || frame.classList.contains("fullscreen"));
      const floating=!!frame && wide.matches;
      // The native player keeps its full height in landscape. Only the circle
      // and its folding button receive touches. Leave pinch events to HA.
      dock.toggleAttribute("parked",floating);
      if (!frame || (!full && !floating) || !valid()) {leave();return;}
      if(!fsPad?.isConnected || fsFrame!==frame){
        leave();
        this.remote.reset();
        fsFrame=frame;
        fsStyle=document.createElement("style");
        fsStyle.textContent=`
          .player[data-ramili-dock] {
            --rv-pad-height:clamp(128px,23dvh,184px);
            padding-bottom:calc(var(--safe-bottom,0px) + var(--rv-pad-height))!important;
          }
          .player[data-ramili-dock] .overlay {bottom:var(--rv-pad-height)!important}`;
        fsPad=make();
        fsPad.toggleAttribute("maximized",!!full);
        fsPad.toggleAttribute("floating",floating);
        fsFrame.append(fsStyle,fsPad);
      }
      if(fsPad.hasAttribute("floating")!==floating || fsPad.hasAttribute("maximized")!==!!full)
        this.remote.reset();
      fsPad.toggleAttribute("floating",floating);
      fsPad.toggleAttribute("maximized",!!full);
      fsFrame.toggleAttribute("data-ramili-dock",!!full && !floating);
      if(floating){
        const h=frame.clientHeight;
        fsPad.style.setProperty("--rv-side",Math.max(92,Math.min(140,h-120))+"px");
        fsPad.toggleAttribute("compact",h>0 && h<210);
        fsPad.updateFold();
      }
    };
    const sync=()=>{
      cancelAnimationFrame(frameId);
      frameId=requestAnimationFrame(()=>{
        if(!valid() || !this.dock?.isConnected){this.unmountDock();return}
        place();
        const extra=this.dock.offsetHeight;
        if(fsPad && !wide.matches)return;
        const base=info.shadowRoot.querySelector(".buttons")?.offsetHeight || 0;
        const height=(extra+base)+"px";
        this.dock.dispatchEvent(new CustomEvent("camera-controls-height-changed",{bubbles:true,composed:true,detail:{height}}));
      });
    };
    this.adjustDock=sync;
    const resize=new ResizeObserver(sync);
    resize.observe(this.dock);
    resize.observe(player);
    listen(wide,"change",sync,localAbort.signal);
    listen(document,"fullscreenchange webkitfullscreenchange",sync,localAbort.signal);
    listen(window,"resize",sync,localAbort.signal);
    const mutations=new MutationObserver(sync);
    mutations.observe(info.shadowRoot,{childList:true});
    const frame=player.shadowRoot?.querySelector(".player");
    if (frame){resize.observe(frame);mutations.observe(frame,{attributes:true,attributeFilter:["class"]})}
    // HA can reuse the same player and change just its reactive stateObj
    // without replacing any DOM. Watch its identity only while it is open.
    const identity=setInterval(()=>{
      if (!valid() || !dock.isConnected) this.unmountDock();
    },200);
    this.disposeStock=()=>{
      clearInterval(identity);
      cancelAnimationFrame(frameId);
      resize.disconnect();mutations.disconnect();localAbort.abort();leave();
      this.dock.remove();
    };
    sync();
  }
  unmountDock() {
    this.disposeStock?.();
    this.disposeStock=this.dock=this.matchesPlayer=this.stockPlayer=this.adjustDock=null;
  }
  set hass(v){
    super.hass=v;
    if(this.matchesPlayer && !this.matchesPlayer())this.unmountDock();
  }
  get hass(){return super.hass}
  paint(r) {
    if(!drawSet(this,r))return;
    this.toggleAttribute("armed",!!r.active && !r.reason);
    const i=sectors.indexOf(r.direction);
    this.pad.classList.toggle("moving",i!==-1);
    const a=i*Math.PI/2;
    this.pad.style.setProperty("--dx",(i<0?0:Math.cos(a)*63)+"%");
    this.pad.style.setProperty("--dy",(i<0?0:Math.sin(a)*63)+"%");
    this.pad.querySelectorAll("i").forEach(j=>j.classList.toggle("on",j.dataset.sector===r.direction));
  }
}

const upIcon = '<path d="M5 11l7-7 7 7M12 4v16" />';
const stopIcon = '<rect x="5" y="5" width="14" height="14" rx="2.5" fill="currentColor" stroke="none"/>';
const swipeIcon = '<path d="M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5M6 12h12m-3-3 3 3-3 3m-6 0-3-3 3-3"/>';
const glyph=(path,angle=0)=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="transform:rotate('+angle+'deg)">'+path+'</svg>';
class ButtonBar extends Surface {
  constructor() {
    super();
    this.shadowRoot.innerHTML=`
      <style>
        :host{display:block;container-type:inline-size}
        ha-card{display:block;position:relative;overflow:hidden}
        #row{padding:3px;display:grid;grid-template-columns:repeat(5,minmax(0,1fr)) minmax(78px,1.9fr);gap:1px;align-items:center}
        button{display:flex;align-items:center;justify-content:center;gap:4px;padding:0;min-width:0;height:44px;background:transparent;color:var(--primary-text-color);border:0;border-radius:12px;cursor:pointer;touch-action:pan-y;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent;font:500 13px var(--ha-font-family-body,Roboto,sans-serif)}
        svg{display:block;width:21px;height:21px;pointer-events:none}
        #STOP{color:var(--error-color,#ed654e);background:color-mix(in srgb,currentColor 9%,transparent)}
        #STOP svg{width:24px;height:24px}
        #ARM{font-size:12px;touch-action:manipulation;color:var(--primary-text-color);background:color-mix(in srgb,var(--state-icon-color,#657989) 12%,transparent)}
        #ARM svg{width:19px;height:19px}
        #ARM[aria-pressed=true],button.on:not(#STOP){background:#067569;color:white}
        button:focus-visible{outline:2px solid var(--primary-color,#00897b);outline-offset:-3px}
        @media(hover:hover){button:hover:enabled{background-color:color-mix(in srgb,currentColor 10%,transparent)}}
        button:active:enabled{filter:brightness(.85)}
        button:disabled{opacity:.42;cursor:default}
        #note{position:absolute;inset:2px 3px;padding:0 6px;background:var(--ha-card-background,var(--card-background-color,#fff));font-size:13px;display:flex;align-items:center;justify-content:center;color:var(--primary-text-color);pointer-events:none;text-align:center}
        #note:empty{display:none}
        :host([muted]) #row{visibility:hidden}
        @container(max-width:290px){#row{grid-template-columns:repeat(6,minmax(0,1fr))}#ARM span{display:none}}
      </style>
      <ha-card>
        <div id="row" role="group">
        ${[["LEFT",-90],["UP",0],["STOP",0],["DOWN",180],["RIGHT",90]].map(([k,a])=>'<button id="'+k+'" type="button">'+glyph(k==="STOP"?stopIcon:upIcon,a)+'</button>').join("")}
        <button id="ARM" aria-pressed="false" type="button">${glyph(swipeIcon)}<span></span></button>
        </div><div role="status" id="note"></div>
      </ha-card>`;
    this.btns=[...this.shadowRoot.querySelectorAll("button")];
    this.arm=this.shadowRoot.getElementById("ARM");
    this.note=this.shadowRoot.getElementById("note");
  }
  getCardSize(){return 1}
  getGridOptions(){return {columns:12,rows:1,min_columns:6,min_rows:1}}
  bind(sig) {
    for(const b of this.btns){
      const dir=b.id;
      if(dir==="ARM"){
        listen(b,"click",e=>{if(e.isTrusted)this.remote.arm(!this.remote.active)},sig);
      } else if(dir==="STOP") {
        listen(b,"pointerdown",e=>{if(e.button===0)this.remote.finish(false,true)},sig);
        listen(b,"click",e=>{if(e.detail===0)this.remote.finish(false,true)},sig);
      } else {
        this.capture(b,"arrow",(e,first)=>{if(first)this.remote.steer(dir)},sig);
        listen(b,"click",e=>{if(e.isTrusted && e.detail===0 && !this.remote.pointer)this.remote.send(dir)},sig);
      }
    }
    const row=this.shadowRoot.getElementById("row");
    listen(row,"keydown keyup",e=>{
      const dir=keyDirs[e.key];
      if (!e.isTrusted || !dir || e.ctrlKey || e.metaKey || e.altKey) return;
      e.preventDefault();
      e.stopPropagation();
      if (e.type==="keydown"){
        if (!e.repeat && this.remote.begin(row,-1,"key",0,0))this.remote.steer(dir);
      }else if (this.remote.pointer?.mode==="key" && dir===this.remote.direction) this.remote.finish(true);
    },sig);
    listen(row,"focusout",()=>{if(this.remote.pointer?.mode==="key")this.remote.finish(false)},sig);
  }
  paint(r) {
    if(!drawSet(this,r))return;
    this.arm.setAttribute("aria-pressed",String(r.active));
    this.arm.querySelector("span").textContent=this.t(r.active?"done":"swipes");
    for(const b of this.btns) {
      b.disabled=!!r.reason || (!!r.message && b.id!=="STOP");
      b.classList.toggle("on",r.direction===b.id);
    }
    this.toggleAttribute("muted",!!r.reason);
    this.note.textContent=this.t(r.reason || r.message);
  }
}
// This separate control is a sibling of HA's native player. It never handles
// touches on the video. The player retains its own zoom, sound and full-screen UI.
class StockDock extends Surface {
  disconnectedCallback(){super.disconnectedCallback();this.onRemoved?.()}
  constructor() {
    super();
    this.shadowRoot.innerHTML=`
      <style>
        :host{
          --pad-size:clamp(120px,24dvh,168px);
          background:var(--ha-dialog-surface-background,var(--card-background-color,transparent));
          display:flex;flex:0 0 auto;align-items:center;justify-content:center;
          padding:12px 0 16px;box-sizing:border-box;cursor:auto;
          user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;
          position:relative;color:var(--primary-text-color,#202b32)
        }
        :host([maximized]){
          position:absolute;bottom:var(--safe-bottom,0px);left:0;right:0;
          height:var(--rv-pad-height);padding:6px 0;background:#080e14;color:#fff;z-index:2;
          --pad-size:calc(var(--rv-pad-height) - 12px);
        }
        #disk{
          width:var(--pad-size);height:var(--pad-size);border-radius:50%;
          position:relative;touch-action:none;cursor:grab;
          background:color-mix(in srgb,currentColor 7%,transparent);
          box-shadow:inset 0 0 0 1px color-mix(in srgb,currentColor 10%,transparent)
        }
        /* Reserve a microphone row only in the inline portrait dock.
           Reserve mic (52) + gap (10) + bottom (8) less existing padding (16).
           The observer reports this height to HA. Keep the disk in flow even
           during the first frame, before the talk control measures the dock. */
        :host(:not([maximized]):not([floating]):not([parked])) #disk:has(~ ramili-talk[compact][under]){
          margin-bottom:54px;
          translate:none!important;
        }
        :host(:not([maximized]):not([floating]):not([parked])) ramili-talk[compact][under]{
          /* Keep the same bottom inset while the observer catches up on first mount. */
          top:calc(100% - 34px)!important;
        }
        :host([maximized]) #disk{background:#1b2731}
        #disk:active{cursor:grabbing}
        button{
          position:absolute;box-sizing:border-box;display:grid;place-items:center;
          border-radius:50%;border:0;background:transparent;color:inherit;
          width:32%;height:32%;cursor:pointer;padding:0;touch-action:none;
          transition:color .1s,background .1s; -webkit-tap-highlight-color:transparent;
        }
        button:focus-visible{outline:2px solid var(--primary-color,#00afaa)}
        #UP{top:0;left:34%} #LEFT{left:0;top:34%}
        #RIGHT{right:0;top:34%} #DOWN{bottom:0;left:34%}
        #STOP{
          top:33%;left:33%;height:34%;width:34%;color:var(--error-color,#f2625b);
          background:var(--card-background-color,#fff);box-shadow:0 2px 6px #0002;
          transition:transform 90ms ease-out;z-index:1
        }
        :host([maximized]) #STOP{background:#354352;color:#ff817a}
        #STOP:active{background:#ae3a33;color:white}
        svg{width:53%;height:53%;max-width:28px;max-height:28px;pointer-events:none}
        #STOP svg{width:49%;height:49%}
        .on{background:#067569;color:#fff}
        :host([muted]) #disk{visibility:hidden}
        #note{position:absolute;font-size:13px;text-align:center;pointer-events:none;max-width:95%}
        #note:empty{display:none}
        #fold{display:none}
        :host([parked]){display:none!important}
        :host([floating]){
          --pad-size:var(--rv-side,128px);
          background:transparent;color:#fff;pointer-events:none;
          position:absolute;z-index:3;inset:auto;top:50%;
          right:calc(12px + var(--safe-right,0px));
          padding:0;width:auto;height:auto;transform:translateY(-50%);
        }
        :host([floating]) #disk{
          pointer-events:auto;background:rgba(12,21,30,.63);
          box-shadow:inset 0 0 0 1px #ffffff42,0 2px 6px #0001;
        }
        :host([floating]) #STOP{background:#ffffffeb;color:#cc3636}
        :host([floating]) #fold{
          display:grid;pointer-events:auto;position:absolute;z-index:3;
          top:-6px;right:-5px;height:40px;width:40px;border-radius:20px;
          color:white;background:rgba(22,33,45,.84);box-shadow:inset 0 0 0 1px #ffffff38;
        }
        :host([floating]) #fold svg{width:22px;height:22px}
        :host([floating][folded]) #disk,
        :host([floating][folded]) #note{display:none}
        :host([floating][folded]) #fold{
          position:relative;top:auto;right:0;height:44px;width:44px;border-radius:50%;
          background:rgba(12,21,30,.58)
        }
        :host([floating][muted]) #note{
          background:#182330eb;color:white;line-height:1.3;border-radius:16px;
          max-width:none;width:max-content;padding:6px 10px;right:0
        }
        @media(prefers-reduced-motion:reduce){button,#STOP{transition:none}}
      </style>
      <div id="disk" role="group">
        ${[["UP",0],["LEFT",-90],["STOP",0],["RIGHT",90],["DOWN",180]].map(([k,a])=>'<button id="'+k+'" type="button">'+glyph(k==="STOP"?stopIcon:upIcon,a)+'</button>').join("")}
      </div>
      <button id="fold" type="button" aria-controls="disk"></button>
      <span id="note" role="status"></span>`;
    this.disk=this.shadowRoot.getElementById("disk");
    this.stopBtn=this.shadowRoot.getElementById("STOP");
    this.buttons=[...this.disk.querySelectorAll("button")];
    this.fold=this.shadowRoot.getElementById("fold");
    this.note=this.shadowRoot.getElementById("note");
  }
  updateFold(){
    const folded=this.remote?.folded ?? this.hasAttribute("compact");
    const title=this.t(folded?"show":"hide");
    if (this.fold.hasAttribute("aria-expanded") && this.hasAttribute("folded")===folded && this.fold.title===title)return;
    this.toggleAttribute("folded",folded);
    this.fold.title=title;
    this.fold.setAttribute("aria-label",title);
    this.fold.setAttribute("aria-expanded",String(!folded));
    this.fold.innerHTML=glyph(folded ?
      '<path d="M12 2v20M2 12h20M9 5l3-3 3 3M5 9l-3 3 3 3M19 9l3 3-3 3M9 19l3 3 3-3"/>' :
      '<path d="m9 6 6 6-6 6"/>');
  }
  bind(sig) {
    this.updateFold();
    listen(this.fold,"click",e=>{
      e.stopPropagation();
      this.remote.finish(false);
      this.remote.folded=!this.hasAttribute("folded");
      this.updateFold();
    },sig);
    listen(this.disk,"pointerup",e=>{
      const p=this.remote.pointer;
      if(p?.owner===this.disk && p.id===e.pointerId && p.center){
        e.stopPropagation();
        this.remote.finish(false,true);
      }
    },sig);
    this.capture(this.disk,"stick",(e,first)=>{
      if (!this.matchesCamera?.()) {this.remote.finish(false);return}
      const p=this.remote.pointer;
      if (first) {
        const rect=this.disk.getBoundingClientRect();
        p.x=rect.x+rect.width/2; p.y=rect.y+rect.height/2;
        p.stick=true;
        if(e.target===this.stopBtn){
          p.center=true;
          return;
        }
      }
      const dx=e.clientX-p.x,dy=e.clientY-p.y;
      if (p.center && Math.hypot(dx,dy)<this.stopBtn.offsetWidth/2) return;
      p.center=false;
      steerAxes(this.remote,p,dx,dy);
    },sig);
    for(const b of this.buttons) listen(b,"click",e=>{
      if(!e.isTrusted || e.detail!==0 || !this.matchesCamera?.())return;
      if(b.id==="STOP")this.remote.finish(false,true);
      else this.remote.send(b.id);
    },sig);
    listen(this.disk,"keydown keyup",e=>{
      const dir=keyDirs[e.key];
      if (!e.isTrusted || !dir || !this.matchesCamera?.())return;
      e.stopPropagation();e.preventDefault();
      if(e.type==="keydown"){
        if(!e.repeat && this.remote.begin(this.disk,-1,"key",0,0))this.remote.steer(dir);
      }else if(this.remote.pointer?.owner===this.disk && dir===this.remote.direction)this.remote.finish(true);
    },sig);
    listen(this.disk,"focusout",()=>{if(this.remote.pointer?.mode==="key")this.remote.finish(false)},sig);
    this.paint(this.remote);
  }
  paint(r) {
    if(!drawSet(this,r))return;
    this.toggleAttribute("muted",!!r.reason||!!r.message);
    this.note.textContent=this.t(r.reason || r.message);
    for(const b of this.buttons) {
      b.disabled=!!r.reason || !!r.message;
      b.classList.toggle("on",b.id===r.direction);
    }
    const a=sectors.indexOf(r.direction);
    this.stopBtn.style.transform=a<0?"none":"translate("+Math.round(20*Math.cos(a*Math.PI/2))+"%,"+Math.round(20*Math.sin(a*Math.PI/2))+"%)";
  }
}

if(!customElements.get("ramili-ptz-dock"))customElements.define("ramili-ptz-dock",StockDock);
if(!customElements.get("ramili-ptz-overlay"))customElements.define("ramili-ptz-overlay",VideoPad);
if(!customElements.get("ramili-ptz-controls"))customElements.define("ramili-ptz-controls",ButtonBar);
