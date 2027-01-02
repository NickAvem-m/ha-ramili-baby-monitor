/*
MIT License

Copyright (c) 2026 ha-ramili-baby-monitor contributors

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
*/
// SPDX-License-Identifier: MIT
// Ramili · Picture-in-picture · Android Companion
// Companion enters system PiP on Home from the WebView's fullscreen view.
// Leave native browser PiP, unrelated cameras and the dashboard tiles alone.
(() => {
  const agent = navigator.userAgent;
  if (!/Android/i.test(agent) || !(/Home Assistant\//i.test(agent) ||
      (/\bwv\b/i.test(agent) && window.externalApp)) || document.pictureInPictureEnabled) return;
  // The integration always owns the camera list. A standalone /local/ module
  // accepts explicit entities only when no managed module has been loaded.
  const url = new URL(import.meta.url);
  const resource = "/ramili_talk/ramili-pip.js";
  let managed = url.pathname.endsWith(resource);
  const cameras = new Set(url.searchParams.getAll("camera")
    .filter(id => /^camera[.][a-z0-9_]+$/.test(id)));
  const pipRequest = Symbol.for("ramili.android.pip.request");
  const installed = Symbol.for("ramili.android.pip.installed");
  const videoGuard = Symbol.for("ramili.video.guard");
  const videoStatus = Symbol.for("ramili.video.status");
  // Versioned managed modules load in any order. The standalone module
  // has no health endpoint and continues to use its native readiness test.
  const needsGuard = () => managed && (url.searchParams.has("ui") || !!window[videoGuard]);
  if (!managed && !cameras.size) return;
  if (window[installed]) {
    if (managed) window[installed].manage?.();
    return;
  }
  const language = hass => /^ru(?:-|$)/i.test(hass?.language || hass?.locale?.language || hass?.config?.language || "") ? "ru" : "en";
  const labels = {
    connecting: ["Connecting…", "Подключение…"],
    expand: ["Expand camera", "Развернуть камеру"],
    close: ["Close mini window", "Закрыть мини-окно"],
    unmute: ["Unmute", "Включить звук"],
    mute: ["Mute", "Выключить звук"],
    offline: ["Disconnected", "Нет связи"],
    talk: ["End the talk session first", "Сначала завершите разговор по рации"],
    home: ["Swipe up to go Home and open PiP", "Для мини-окна сделайте жест «Домой»"],
    retry: ["Open PiP", "Открыть PiP"],
    fullscreen: ["Could not enter fullscreen", "Не удалось открыть полный экран"],
    unavailable: ["Mini window unavailable", "Мини-окно недоступно"],
    exit: ["Exit fullscreen first", "Сначала выйдите из полного экрана"],
    pip: ["System PiP · hold for a mini window in HA", "Системный PiP · удерживайте для мини-окна в HA"]
  };
  const text = (key, lang) => key ? labels[key][lang === "ru" ? 1 : 0] : "";
  const clients = new Set();
  window[installed] = {
    manage() {
      if (managed) return;
      managed = true;
      mini?.close();
      for (const sync of clients) sync();
      clients.clear();
    }
  };
  // HA emits a removal/addition when the config entry is reconfigured.
  // Subscribe only while a camera dialog or miniature is open.
  function watchResource(connection, changed) {
    const ready = () => changed(true);
    const offline = () => changed(false);
    connection.addEventListener("ready", ready);
    connection.addEventListener("disconnected", offline);
    let active = true;
    const subscription = connection.subscribeMessage?.(event => {
      if (active && event?.item?.url?.split("?")[0] === resource)
        changed(event.change_type === "added");
    }, {type:"frontend/subscribe_extra_js"}).catch(() => undefined);
    return () => {
      active = false;
      connection.removeEventListener("ready", ready);
      connection.removeEventListener("disconnected", offline);
      subscription?.then(stop => stop?.()).catch(() => {});
    };
  }
  const bound = new WeakSet();
  // One live inset for the current HA client. The standard camera stream gets
  // its Lit providers from home-assistant and releases playback on removal.
  let mini;
  function showMini(app, id, muted, slot) {
    if (!app.isConnected || !app.hass?.states?.[id]) return;
    mini?.close();
    const host = document.createElement("ramili-mini");
    const shadow = host.attachShadow({mode:"open"});
    shadow.innerHTML = `
      <style>
        :host {
          position:fixed;z-index:2000;pointer-events:none;
          top:calc(8px + var(--safe-area-inset-top, env(safe-area-inset-top,0px)));
          right:calc(8px + var(--safe-area-inset-right, env(safe-area-inset-right,0px)));
          bottom:calc(8px + var(--safe-area-inset-bottom, env(safe-area-inset-bottom,0px)));
          left:calc(8px + var(--safe-area-inset-left, env(safe-area-inset-left,0px)));
        }
        #win {
          pointer-events:auto;position:absolute;overflow:hidden;isolation:isolate;
          background:#10171d;color:white;border-radius:14px;aspect-ratio:16/9;
          box-shadow:0 3px 14px #0005,0 0 0 1px #ffffff38;
          -webkit-user-select:none;user-select:none;touch-action:none;-webkit-touch-callout:none;
        }
        #media,ha-camera-stream {position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
        #media {isolation:isolate}
        #status {position:absolute;inset:0;display:grid;place-items:center;
          background:#10171d;font:500 13px/1.3 Roboto,sans-serif;pointer-events:none}
        #status:empty {display:none}
        button {cursor:pointer;position:absolute;display:grid;place-items:center;
          color:white;border:none;width:38px;height:38px;padding:0;background:none;
          border-radius:50%;-webkit-tap-highlight-color:transparent}
        #open {inset:0;width:100%;height:100%;border-radius:0;touch-action:none;cursor:grab}
        button:focus-visible {outline:2px solid #68d3ff;outline-offset:-3px}
        button[hidden] {display:none}
        #close {top:0;right:0}
        :host([system]) {
          position:fixed;inset:0;margin:0;padding:0;border:0;width:100%;height:100%;
          z-index:2147483647;pointer-events:auto;background:black;overflow:hidden;
        }
        :host([system]) #win {
          inset:0;width:100%!important;height:100%;transform:none!important;
          border-radius:0;box-shadow:none;background:black;pointer-events:none;
        }
        :host([system]) :is(button,svg) {display:none}
        ha-camera-stream {--video-max-height:100%}
        #sound {bottom:0;left:0}
        svg {box-sizing:border-box;width:28px;height:28px;border-radius:50%;background:#030b15a8;
          border:1px solid #ffffff44;padding:4px;stroke:currentColor;fill:none;stroke-width:2;
          stroke-linejoin:round;stroke-linecap:round;pointer-events:none}
        #sound[aria-pressed=true] .off,#sound[aria-pressed=false] .on {display:none}
      </style>
      <div id="win">
        <div id="media">
          <ha-camera-stream></ha-camera-stream>
          <div id="status" role="status"></div>
        </div>
        <button id="open"></button>
        <button id="close"><svg viewBox="0 0 24 24"><path d="M6 6L18 18M6 18L18 6"/></svg></button>
        <button id="sound" hidden><svg viewBox="0 0 24 24"><path d="M3 9H7L12 5V19L7 15H3Z"/>
          <path class="off" d="M16 10L21 15M21 10L16 15"/>
          <path class="on" d="M16 9Q19 12 16 15M19 6Q25 12 19 18"/></svg></button>
      </div>`;
    const el = key => shadow.getElementById(key);
    const win = el("win"), open = el("open"), audio = el("sound");
    const stream = shadow.querySelector("ha-camera-stream");
    const user = app.hass.user?.id;
    const connection = app.hass.connection;
    const abort = new AbortController();
    const opts = {signal:abort.signal};
    let size = Math.min(228, Math.max(164, innerWidth * .44));
    let x = Infinity, y = 56;
    // Companion 2026.11.1 snapshots fullscreen readiness at onUserLeaveHint.
    // Arm it during the PiP tap. The same stream stays mounted on both sides.
    const page = document.documentElement;
    let owned = false, blurred = false, stopGuard;
    let area = innerWidth * innerHeight;
    const full = () => owned && document.fullscreenElement === page;
    const release = () => {
      if (full()) document.exitFullscreen().catch(()=>{});
      owned = false;
    };
    function fit() {
      if (!host.isConnected) return;
      // Android uses a 16:9 window for the custom view. Cover the panel on
      // focus loss, including the transition before the viewport shrinks.
      const small = Math.abs(innerWidth/innerHeight - 16/9)<.09 &&
        innerWidth*innerHeight < area*.78;
      const outside = full() && (blurred || document.hidden || small);
      if (outside !== host.hasAttribute("system")) {
        host.toggleAttribute("system",outside);
        if (outside && host.showPopover) {
          host.popover = "manual";
          try { host.showPopover(); } catch { host.removeAttribute("popover"); }
        } else host.removeAttribute("popover");
      }
      if (outside) return;
      if (!blurred && innerWidth && innerHeight) area=innerWidth*innerHeight;
      const w = host.clientWidth, h = host.clientHeight;
      if (!w || !h) return;
      size = Math.min(w,h*16/9,460,Math.max(124,size));
      x = Math.max(0, Math.min(w-size,x));
      y = Math.max(0, Math.min(h-size*9/16,y));
      win.style.width = size+"px";
      win.style.transform = "translate3d("+x+"px,"+y+"px,0)";
    }
    const resize = new ResizeObserver(fit);
    function close() {
      if (mini?.host !== host) return;
      mini = undefined;
      unwatch?.();
      stopGuard?.();
      abort.abort();
      resize.disconnect();
      release();
      app.removeController?.(watch);
      host.remove();
    }
    let lang, status = "connecting";
    function localize() {
      lang = language(app.hass);
      open.setAttribute("aria-label", text("expand", lang));
      el("close").setAttribute("aria-label", text("close", lang));
      audio.setAttribute("aria-label", text(stream.muted ? "unmute" : "mute", lang));
      el("status").textContent = text(status, lang);
    }
    function update() {
      const state = app.hass?.states?.[id];
      if (!state || app.hass.user?.id !== user || !host.isConnected ||
          app.hass.connection !== connection || connection?.connected === false) return close();
      if (language(app.hass) !== lang) localize();
      if (stream.stateObj !== state) stream.stateObj = state;
    }
    const watch = {hostUpdated:update,hostDisconnected:close};
    const unwatch = managed ? watchResource(connection, close) : null;
    function setMuted(value) {
      stream.muted = value;
      audio.setAttribute("aria-pressed", String(!value));
      audio.setAttribute("aria-label", text(value ? "unmute" : "mute", lang));
      const video = stream.videoElement;
      if (video) {
        video.muted = value;
        if (video.paused && (video.srcObject || video.currentSrc))
          video.play().catch(() => { if (host.isConnected && !value && !stream.muted) setMuted(true); });
      }
    }
    audio.onclick = () => setMuted(!stream.muted);
    el("close").onclick = close;
    stream.addEventListener("camera-stream-status-changed", e => {
      const s = e.detail;
      status = s.unavailable || s.disconnected ? "offline" : s.connecting ? "connecting" : "";
      el("status").textContent = text(status, lang);
      audio.hidden = !s.hasAudio;
      if (!el("status").textContent) requestAnimationFrame(() => {
        if (host.isConnected) setMuted(stream.muted);
      });
    });
    localize();
    stream.fitMode = "contain";
    stream.stateObj = app.hass.states[id];
    setMuted(muted);
    const pointers = new Map();
    let drag, skipClick = false;
    function start() {
      const [a,b] = pointers.values();
      drag = !a ? null : b ? {cx:x+size/2,cy:y+size*9/32,
        size,span:Math.max(1,Math.hypot(a.x-b.x,a.y-b.y))} :
        {x:a.x,y:a.y,left:x,top:y};
    }
    open.onpointerdown = e => {
      if (e.button !== 0) return;
      skipClick = pointers.size > 0;
      open.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
      start();
    };
    open.onpointermove = e => {
      if (!drag || !pointers.has(e.pointerId)) return;
      pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
      const [a,b] = pointers.values();
      if (b) {
        size = Math.max(124,Math.min(460,host.clientWidth,host.clientHeight*16/9,
          drag.size*Math.hypot(a.x-b.x,a.y-b.y)/drag.span));
        x = drag.cx - size/2; y = drag.cy - size*9/32;
      } else {
        const dx = a.x - drag.x, dy = a.y - drag.y;
        if (!skipClick && Math.hypot(dx,dy)<7) return;
        skipClick = true;
        x = drag.left+dx; y = drag.top+dy;
      }
      fit();
    };
    open.onpointerup = open.onpointercancel = open.onlostpointercapture = e => {
      if (pointers.delete(e.pointerId)) start();
    };
    open.oncontextmenu = e => e.preventDefault();
    open.onclick = e => {
      if (skipClick || pointers.size) {skipClick = false;return;}
      close();
      app.dispatchEvent(new CustomEvent("hass-more-info",{
        bubbles:true,composed:true,detail:{entityId:id}
      }));
    };
    mini = {host,close};
    app.shadowRoot.append(host);
    if (managed && slot) {
      const guardMini = () => {
        if (host.isConnected && !stopGuard && window[videoGuard]) {
          stopGuard = window[videoGuard].attach({
            host, container:el("media"), camera:id, slot, getHass:() => app.hass,
            onChange:status => {
              audio.disabled = status === "privacy";
              if (status === "privacy") {
                stream.muted = true;
                if (stream.videoElement) stream.videoElement.muted = true;
                audio.setAttribute("aria-pressed", "false");
                localize();
              }
            },
            retry:() => {
              if (mini?.host === host && stream.isConnected && !stream.microphoneTrack)
                el("media").prepend(stream);
            }
          });
        }
      };
      guardMini();
      if (!stopGuard) window.addEventListener("ramili-video-guard-ready", guardMini, opts);
    }
    app.addController?.(watch);
    fit();
    resize.observe(host);
    window.addEventListener("hass-more-info", e => {
      if (e.detail?.entityId?.startsWith("camera.")) close();
    },{...opts,capture:true});
    window.addEventListener("pagehide",close,opts);
    window.addEventListener("blur",()=>{blurred=true;fit()},opts);
    window.addEventListener("focus",()=>{blurred=false;fit()},opts);
    // Android handles touches on its PiP window itself. A real tap here means
    // we are back in HA, even if a WebView skipped the focus callback.
    host.addEventListener("click",e=>{
      if (!e.isTrusted || !host.hasAttribute("system")) return;
      blurred=false;
      area=innerWidth*innerHeight;
      fit();
    },opts);
    window.addEventListener("resize",fit,opts);
    document.addEventListener("visibilitychange",fit,opts);
    document.addEventListener("fullscreenchange",()=>{
      if (!document.fullscreenElement) owned=false;
      fit();
    },opts);
    if (!document.fullscreenElement && document.fullscreenEnabled) {
      page.requestFullscreen().then(()=>{
        owned=document.fullscreenElement===page;
        if (!host.isConnected) return release();
        fit();
      }).catch(()=>{}); // In-app playback still works if Android refuses fullscreen.
    }
  }
  function attach(player) {
    if (!player?.addController || bound.has(player)) return;
    bound.add(player);
    const root = player.shadowRoot;
    const info = player.getRootNode().host;
    const hass = () => document.querySelector("home-assistant")?.hass;
    const camera = () => player.isConnected && info?.localName === "more-info-camera" &&
      info.stateObj?.entity_id === player.stateObj?.entity_id ? player.stateObj?.entity_id : null;
    let scope;
    function sameScope() {
      const ha = hass();
      return scope && scope.id === camera() && scope.connection === ha?.connection &&
        scope.user === ha?.user?.id && !!ha.states?.[scope.id];
    }
    const valid = () => managed ? sameScope() && scope.connection.connected !== false &&
      scope.allowed : cameras.has(camera());
    function refresh(online) {
      const request = scope;
      request.allowed = false;
      const revision = ++request.revision;
      if (frame) remove();
      if (!online || !sameScope() || request.connection.connected === false) return;
      // The panel endpoint enforces both read and control permissions and
      // resolves current camera entity IDs even if a camera was renamed.
      hass().callWS({type:"ramili_talk/panel"}).then(rows => {
        if (scope !== request || request.revision !== revision || !sameScope()) return;
        const matches = Object.keys(rows || {}).filter(model =>
          /^(RV100|VRC400)(?:_(?:[2-9]|[1-9][0-9]+))?$/.test(model) && rows[model]?.camera === request.id);
        request.allowed = matches.length === 1;
        request.slot = request.allowed ? matches[0] : null;
        request.privacy = rows?.[request.slot]?.privacy;
        sync();
      }).catch(() => {}); // Failure leaves HA's native controls untouched.
    }
    function authorize() {
      if (sameScope()) return;
      scope?.unwatch();
      scope = null;
      const ha = hass(), id = camera();
      if (!/^camera[.][a-z0-9_]+$/.test(id) || !ha?.states?.[id] || !ha.user?.id ||
          !ha.connection || !ha.callWS) return;
      scope = {id, user:ha.user.id, connection:ha.connection, revision:0,
               unwatch:watchResource(ha.connection, refresh)};
      refresh(true);
    }
    let frame, button, note, style, controller, timer, entering, current;
    let homeTimer, fallback, deadline = 0;
    let lang, noteKey, retry, automatic, notificationLaunch;
    // The player can stay mounted when the HA profile language changes.
    function localize() {
      if (!button || lang === language(hass())) return;
      lang = language(hass());
      button.label = button.title = text("pip", lang);
      retry.textContent = text("retry", lang);
      note.textContent = text(noteKey, lang);
    }
    // Companion routes a fixed intent: link on this phone to Android's Home screen.
    const home = "intent:#Intent;action=android.intent.action.MAIN;category=android.intent.category.HOME;launchFlags=0x10000000;end";
    function cancelHome() {
      clearTimeout(homeTimer);
      clearTimeout(fallback);
      notificationLaunch = undefined;
      deadline = 0;
    }
    const full = () => !!frame && root.fullscreenElement === frame;
    function releaseRequest() {
      const request = automatic;
      automatic = undefined;
      request?.cancel();
    }
    function clear() {
      releaseRequest();
      if (retry) retry.hidden = true;
      cancelHome();
      clearTimeout(timer);
      clearTimeout(entering);
      entering = undefined;
      noteKey = "";
      if (note) note.textContent = "";
      frame?.removeAttribute("data-ramili-ready");
    }
    function remove() {
      clear();
      controller?.abort();
      button?.remove();
      retry?.remove();
      retry = undefined;
      note?.remove();
      style?.remove();
      frame?.removeAttribute("data-ramili-touch");
      frame = button = note = style = controller = current = undefined;
    }
    function tell(message, delay) {
      clearTimeout(timer);
      noteKey = message;
      note.textContent = text(message, lang);
      timer = setTimeout(clear, delay);
    }
    function talking() {
      const mic = frame.querySelector("ramili-talk[compact]") ||
        frame.querySelector("ramili-ptz-dock")?.shadowRoot?.querySelector("ramili-talk") ||
        info.shadowRoot?.querySelector("ramili-ptz-dock")?.shadowRoot?.querySelector("ramili-talk");
      return mic?.call || mic?.pairing || mic?.shadowRoot?.querySelector("#talk.stop");
    }
    function cameraAvailable() {
      if (!managed || !valid() || document.hidden || !frame?.isConnected || camera() !== current) return false;
      const states = hass().states;
      const privacy = states[scope.privacy], video = states[current];
      return privacy?.state === "off" && !privacy.attributes?.restored &&
        video && !["unknown","unavailable","off"].includes(video.state) && !video.attributes?.restored &&
        !player._status?.inApp && !player._status?.unavailable && !player._status?.disconnected;
    }
    function safeToLaunch(request) {
      return cameraAvailable() && window[pipRequest] === request && !request.signal.aborted &&
        request.expires > Date.now() && request.path === new URL(location.href).pathname &&
        request.slot === scope.slot && request.connection === scope.connection &&
        request.user === scope.user && request.id === current;
    }
    function verified() {
      const evidence = frame?.[videoStatus];
      return !needsGuard() || (evidence?.status === "live" && evidence.camera === current &&
        evidence.slot === scope?.slot);
    }
    function streamReady() {
      // A poster or an open dialog does not establish a playing camera stream.
      const video = player._video;
      return verified() && player._status?.connecting === false && player._status.playing !== false &&
        (!video || (!video.paused && video.readyState >= 2));
    }
    function fromNotification() {
      const request = window[pipRequest];
      if (!managed || !request || request.id !== current || request.claimed) return;
      if (!safeToLaunch(request) || document.fullscreenElement || entering || deadline) return request.cancel();
      request.claimed = true;
      automatic = request;
      request.signal.addEventListener("abort", () => {
        if (automatic === request) clear();
      }, {once:true});
      // Use any remaining user activation as soon as HA has a fullscreen
      // control. Only the subsequent Home action needs a playing stream.
      async function attempt() {
        if (!safeToLaunch(request) || document.fullscreenElement) return request.cancel();
        if (!button?.isConnected) {
          setTimeout(attempt, 120);
          return;
        }
        let status;
        try { status = await hass().callWS({type:"ramili_talk/status",model:request.slot}); }
        catch { return request.cancel(); }
        if (!safeToLaunch(request) || document.fullscreenElement) return request.cancel();
        if (!button?.isConnected) {
          setTimeout(attempt, 120);
          return;
        }
        if (status?.busy !== false || talking()) {
          request.cancel();
          if (frame && status?.busy) tell("talk", 3500);
          return;
        }
        enter(true);
      }
      void attempt();
    }
    function denied() {
      if (!automatic) return tell("fullscreen", 3000);
      const canRetry = safeToLaunch(automatic) && !full();
      clear();
      if (canRetry) {
        retry.hidden = false;
        timer = setTimeout(clear, 12000);
      }
    }
    function prepare(alreadyFull = false) {
      const launch = notificationLaunch;
      function active() {
        if (launch !== notificationLaunch) return false;
        if (!valid() || player.stateObj.entity_id !== current || !full() || Date.now() >= deadline ||
            document.hidden || player._status?.unavailable || player._status?.disconnected ||
            (launch && (automatic ? !safeToLaunch(automatic) :
              !cameraAvailable() || launch.path !== new URL(location.href).pathname))) {
          clear();
          return false;
        }
        if (talking()) {
          clear();
          tell("talk", 3500);
          return false;
        }
        return true;
      }
      // Leave the controls visible during connection, including on a manual
      // retry. A poster alone must never send Companion to the background.
      function waitForVideo() {
        if (!active()) return;
        if (!verified() || (launch && !streamReady())) {
          homeTimer = setTimeout(waitForVideo, 120);
          return;
        }
        frame.removeAttribute("data-ramili-touch");
        frame.setAttribute("data-ramili-ready", "");
        // Allow the Android fullscreen view to attach and register for PiP.
        if (alreadyFull) void goHome();
        else homeTimer = setTimeout(goHome, 380);
      }
      async function goHome() {
        if (!active()) return;
        if (launch && (!automatic || Date.now() - launch.start >= 1000)) {
          // Someone may have started talkback while the video was loading.
          let status;
          try { status = await hass().callWS({type:"ramili_talk/status",model:scope.slot}); }
          catch { /* No confirmation: keep the viewer open. */ }
          if (!active()) return;
          if (status?.busy !== false) {
            clear();
            if (status?.busy) tell("talk", 3500);
            return;
          }
        }
        if (!frame.hasAttribute("data-ramili-ready") || !verified() || (launch && !streamReady())) return clear();
        releaseRequest();
        cancelHome();
        const manual = () => {
          if (valid() && full() && !document.hidden && frame.hasAttribute("data-ramili-ready"))
            tell("home", 5000);
          else clear();
        };
        fallback = setTimeout(manual, 1300);
        try {
          window.location.assign(home);
        } catch {
          clearTimeout(fallback);
          manual();
        }
      }
      waitForVideo();
    }
    function press(event) {
      event.stopPropagation();
      if (!event.isTrusted || !valid() || document.hidden || entering || deadline) return;
      clear();
      enter(event.currentTarget === retry);
    }
    function enter(fromAlert = false) {
      if (talking()) return tell("talk", 3500);
      if (fromAlert) {
        if (!cameraAvailable()) return clear();
        const start = Date.now();
        notificationLaunch = {start, path:new URL(location.href).pathname};
        deadline = automatic?.expires ?? start + 12000;
        // Also bound a manual retry or a pending status response.
        fallback = setTimeout(clear, deadline - start);
      } else deadline = Date.now() + 2600;
      if (full()) return prepare(true);
      const fs = button.nextElementSibling;
      if (!fs?.isConnected || !fs.matches("ha-icon-button.control")) return clear();
      // Use HA's own transition guard so WebRTC survives the activity change.
      entering = setTimeout(() => {
        entering = undefined;
        if (!frame) return;
        if (full()) prepare();
        else denied();
      }, 1800);
      try { fs.click(); }
      catch { clearTimeout(entering); entering = undefined; denied(); }
    }
    async function minimize(event) {
      event.stopPropagation();
      if (!event.isTrusted || !valid() || document.hidden || entering || deadline) return;
      clear();
      if (talking()) return tell("talk",3500);
      const dialog = event.composedPath().find(n=>n.localName==="ha-more-info-dialog");
      const app = document.querySelector("home-assistant");
      const id = current;
      if (!dialog?.closeDialog || !app?.shadowRoot || !app.hass?.states?.[id])
        return tell("unavailable",2500);
      const muted = root.querySelector("ha-camera-stream")?.muted ?? true;
      if (full()) {
        try { await document.exitFullscreen(); }
        catch { if (valid()) tell("exit",3000); return; }
      }
      if (!valid() || !verified() || current !== id || !dialog.isConnected || dialog._open === false ||
          (dialog._entityId && dialog._entityId !== id) || talking()) return;
      showMini(app,id,muted,scope?.slot);
      // The regular X also calls closeDialog. Let HA unwind the dialog history itself.
      dialog.closeDialog();
    }
    function bindGestures(options) {
      let hold, suppress = false, swipe;
      // Tap starts Android PiP via Home. Holding keeps the small player in HA.
      button.addEventListener("contextmenu", e=>e.preventDefault(), options);
      button.addEventListener("pointerdown", e=>{
        suppress = false;
        hold = e.isPrimary && e.button===0 ? e : null;
      }, options);
      button.addEventListener("pointercancel", ()=>{hold=null}, options);
      button.addEventListener("pointerup", e=>{
        const start = hold;
        hold = null;
        if (!start || start.pointerId!==e.pointerId) return;
        suppress = Math.hypot(e.clientX-start.clientX,e.clientY-start.clientY)>16;
        if (!suppress && e.timeStamp-start.timeStamp>=460) {
          suppress = true;
          minimize(e);
        }
      }, options);
      button.addEventListener("click", e=>{
        if (suppress) {suppress=false;e.stopPropagation();return}
        press(e);
      },options);

      const touchOptions = {...options,passive:true};
      const zoomed = v => v.matches(".zoomed,.camera-player-zoomed") ||
        (player._zoom?.scale ?? 1)>1.01;
      const cancel = () => {swipe=undefined};
      frame.addEventListener("touchstart", e=>{
        cancel();
        if (!full() || !valid()) return;
        // Don't let the underlying HA bottom sheet interpret the same pull as close.
        e.stopPropagation();
        const view = frame.querySelector(".viewport");
        if (!view || !e.composedPath().includes(view) || e.touches.length!==1 ||
            zoomed(view) || talking()) return;
        const t = e.touches[0];
        swipe = {view,x:t.clientX,y:t.clientY,id:t.identifier,time:e.timeStamp};
      },touchOptions);
      frame.addEventListener("touchcancel",cancel,touchOptions);
      frame.addEventListener("touchend", e=>{
        const start = swipe;
        cancel();
        if (!start || !full() || !valid() || !start.view.isConnected || zoomed(start.view) ||
            e.touches.length || e.changedTouches.length!==1 || talking()) return;
        const t = e.changedTouches[0], dy = t.clientY-start.y, dt = e.timeStamp-start.time;
        if (t.identifier!==start.id || dt>900 || dy < (dt<=320 ? 52 : 80) ||
            dy<1.6*Math.abs(t.clientX-start.x)) return;
        document.exitFullscreen().catch(()=>{});
      },touchOptions);
      document.addEventListener("fullscreenchange",cancel,options);
      window.addEventListener("blur",cancel,options);
    }
    function sync() {
      if (!player.isConnected) return detach();
      if (managed) authorize();
      else clients.add(sync);
      const next = root?.querySelector(".player");
      const controls = next?.querySelector(".overlay > .row:last-child > .group:last-child");
      const native = controls?.querySelectorAll("ha-icon-button.control:not([data-ramili-pip])");
      if (!valid() || !document.fullscreenEnabled ||
          player._status?.unavailable || player._status?.disconnected) {
        if (frame) remove();
        return;
      }
      // Lit may redraw the control group without closing the camera. Keep
      // the request and retry prompt associated with this exact player frame.
      if (frame && frame === next && current === player.stateObj.entity_id) {
        if (native?.length !== 1) {
          button.remove();
          return;
        }
        if (button.parentNode !== controls || !button.isConnected) controls.prepend(button);
        localize();
        return;
      }
      remove();
      if (native?.length !== 1) return;
      current = player.stateObj.entity_id;
      frame = next;
      controller = new AbortController();
      const options = {signal: controller.signal};
      button = document.createElement("ha-icon-button");
      button.className = "control";
      button.dataset.ramiliPip = "";
      button.path = "M2 4H22V20H2ZM4 6V18H20V6ZM11 11H18V16H11Z";
      bindGestures(options);
      retry = document.createElement("button");
      retry.type = "button";
      retry.className = "ramili-pip-retry";
      retry.hidden = true;
      retry.addEventListener("click", press, options);
      note = document.createElement("div");
      note.className = "ramili-pip-note";
      note.setAttribute("role","status");
      lang = undefined;
      localize();
      const app = document.querySelector("home-assistant");
      if (app?.addController && app.removeController) {
        const observer = {hostUpdated: localize};
        app.addController(observer);
        controller.signal.addEventListener("abort", () => app.removeController(observer), {once:true});
      }
      style = document.createElement("style");
      style.textContent = `
        .ramili-pip-note {
          position:absolute;z-index:8;left:50%;transform:translateX(-50%);
          bottom:calc(16px + var(--safe-bottom,0px));box-sizing:border-box;
          width:max-content;max-width:90%;padding:10px 16px;border-radius:20px;
          color:white;background:rgba(15,27,39,.92);font:500 14px/1.35 Roboto,sans-serif;
          text-align:center;pointer-events:none;
        }
        .ramili-pip-note:empty,.ramili-pip-retry[hidden] {display:none}
        .ramili-pip-retry {
          position:absolute;z-index:9;left:50%;bottom:56px;transform:translateX(-50%);
          min-height:46px;padding:10px 22px;border:1px solid #ffffff52;border-radius:24px;
          color:white;background:rgba(20,22,42,.92);box-shadow:0 3px 16px #0004;
          font:600 15px/1.3 Roboto,sans-serif;white-space:nowrap;cursor:pointer;
        }
        [data-ramili-pip] {touch-action:none;user-select:none;-webkit-touch-callout:none}
        .player:fullscreen > .viewport {touch-action:none}
        .player:fullscreen[data-ramili-ready] {padding-bottom:var(--safe-bottom,0px)!important}
        .player:fullscreen[data-ramili-ready] > :is(.overlay,ramili-ptz-dock,ramili-talk) {visibility:hidden!important}
        @media (max-width:540px) and (max-height:300px) and (min-aspect-ratio:3/2) and (max-aspect-ratio:2/1) {
          .player:fullscreen:not([data-ramili-touch]) > :is(.overlay,ramili-ptz-dock,ramili-talk,.ramili-pip-note) {visibility:hidden!important}
        }
      `;
      root.append(style);
      frame.append(note);
      frame.append(retry);
      controls.prepend(button);
      frame.addEventListener("fullscreenerror", () => {
        if (entering && automatic && !full()) denied();
      }, options);
      window.addEventListener("ramili-notification-pip", fromNotification, options);
      document.addEventListener("fullscreenchange", () => {
        retry.hidden = true;
        if (full() && entering) {
          clearTimeout(entering);
          entering = undefined;
          prepare();
        } else if (!full()) {
          clear();
          frame.removeAttribute("data-ramili-touch");
        }
      }, options);
      frame.addEventListener("pointerdown", e => {
        if (e.target !== retry) retry.hidden = true;
        if (!full()) return;
        clear();
        frame.setAttribute("data-ramili-touch", "");
      }, {capture:true,...options});
      window.addEventListener("resize", () => frame.removeAttribute("data-ramili-touch"), options);
      // On large foldables the system window can be wider than the compact layout.
      window.addEventListener("pagehide", clear, options);
      document.addEventListener("visibilitychange", () => {
        if (notificationLaunch && document.hidden) clear();
      }, options);
      window.addEventListener("blur", () => {
        if (!frame.hasAttribute("data-ramili-ready")) return;
        cancelHome();
        clearTimeout(timer);
        noteKey = "";
        note.textContent = "";
      }, options);
      window.addEventListener("focus", () => {
        if (!deadline && frame.hasAttribute("data-ramili-ready") && !note.textContent) clear();
      }, options);
      fromNotification();
    }
    function detach() {
      clients.delete(sync);
      scope?.unwatch();
      scope = null;
      remove();
    }
    player.addController({hostUpdated:sync,hostDisconnected:detach});
    sync();
  }
  function detect(event) {
    const path = event.composedPath();
    if (!path.some(n => n.localName === "more-info-camera")) return;
    const player = path.find(n => n.localName === "ha-camera-player") ||
      path.find(n => n.localName === "more-info-camera")?.shadowRoot?.querySelector("ha-camera-player");
    if (player) attach(player);
  }
  for (const name of ["camera-aspect-ratio-changed","camera-controls-height-changed","camera-stream-status-changed"])
    window.addEventListener(name, detect, true);
  // Notification links can open the dialog before the last module arrives.
  customElements.whenDefined("ha-camera-player").then(() => {
    function find(root) {
      for (const el of root.querySelectorAll("home-assistant, home-assistant-main, ha-more-info-dialog, ha-dialog, more-info-camera")) {
        if (el.localName === "more-info-camera") attach(el.shadowRoot?.querySelector("ha-camera-player"));
        else if (el.shadowRoot) find(el.shadowRoot);
      }
    }
    find(document);
  });
})();
