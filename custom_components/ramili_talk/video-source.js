// Resolve one user-selected Ramili slot for an existing Lovelace card.
// No URLs, thumbnails or video frames are cached by the wrapper.
(() => {
  if (customElements.get("ramili-video-source")) return;

  // Health replies contain counters' verdict only. Share a single short-lived
  // request per connection and account, even with both tiles and a dialog open.
  const health = new WeakMap();
  function readHealth(ha, now, started, wake) {
    const conn = ha?.connection, user = ha?.user?.id;
    if (!conn || !user || conn.connected === false) return null;
    let cache = health.get(conn);
    if (!cache || cache.user !== user) {
      cache = {user, next:0, id:0};
      health.set(conn, cache);
    }
    if (now >= cache.next || (cache.requested < started - 500 && !cache.pending)) {
      const id = ++cache.id;
      cache.requested = now;
      cache.pending = new Set();
      cache.next = now + 5000;
      Promise.resolve().then(() => ha.callWS({type:"ramili_talk/video_health"}))
        .then(data => {
          if (id !== cache.id || performance.now() - now >= 5000) return;
          cache.rows = data;
          cache.at = now;
        }).catch(() => {
          if (id === cache.id) cache.rows = null;
        }).finally(() => {
          if (id === cache.id) {
            const waiting = cache.pending;
            cache.pending = null;
            cache.next = Math.max(now + 2000, performance.now() + 250);
            // Do not wait for the watchdog tick once this answer arrives.
            for (const check of waiting) check();
          }
        });
    }
    cache.pending?.add(wake);
    return now - cache.at < 5000 && cache.at >= started - 500 ? cache.rows : null;
  }

  function cameraStream(node) {
    // HA exposes the *visible* videoElement. The hidden candidate (during
    // WebRTC upgrade) and the poster must never count as displayed frames.
    for (let depth = 0; node && depth < 7; ++depth) {
      if (node.localName === "ha-camera-stream") return node;
      const root = node.shadowRoot || node;
      node = root.querySelector("ha-camera-stream") ||
        root.querySelector("hui-image, hui-picture-elements-card, hui-picture-entity-card, hui-picture-glance-card, hui-card");
    }
  }

  // Follow the first pair of presented frames immediately. After that, sample
  // at the watchdog cadence. Never read pixels or trust a poster or repeated PTS.
  class Playback {
    constructor(wake) {
      this.wake = wake;
      this.generation = 0;
    }

    reset() {
      ++this.generation;
      if (this.pending != null) this.video?.cancelVideoFrameCallback?.(this.pending);
      this.pending = this.video = this.source = this.last = this.progress = null;
      this.burst = 0;
    }

    fresh(video, now) {
      const source = video?.srcObject || video?.currentSrc;
      if (video !== this.video || source !== this.source ||
          (this.progress != null && now - this.progress >= 4500)) {
        this.reset();
        this.video = video;
        this.source = source;
      }
      if (!video || video.paused || video.ended || video.error || video.seeking ||
          video.readyState < 2 || video.srcObject?.getVideoTracks?.().every(t =>
            t.readyState === "ended" || t.muted)) {
        this.reset();
        return false;
      }
      const observe = value => {
        if (!Number.isFinite(value)) return;
        if (this.last != null && value > this.last) this.progress = performance.now();
        if (this.last != null && value < this.last) this.progress = null;
        this.last = value;
      };
      if (typeof video.requestVideoFrameCallback === "function") {
        if (this.pending == null) {
          const generation = this.generation;
          this.pending = video.requestVideoFrameCallback((_, frame) => {
            if (this.generation !== generation) return;
            this.pending = null;
            if (this.video !== video || source !== (video.srcObject || video.currentSrc)) {
              this.reset();
              this.wake();
              return;
            }
            if (this.progress != null && performance.now() - this.progress >= 4500) {
              this.reset();
              this.wake();
              return;
            }
            const first = this.progress == null;
            observe(frame.mediaTime);
            // Limit rapid checks even on decoders repeating one timestamp.
            if (first && (this.progress != null || ++this.burst < 5)) this.wake();
          });
        }
      } else {
        const quality = video.getVideoPlaybackQuality?.();
        observe(quality ? quality.totalVideoFrames - quality.droppedVideoFrames :
          video.webkitDecodedFrameCount ?? video.currentTime);
      }
      // A resumed HLS tab can briefly play a backlog while the server is
      // already receiving newer data. Wait for it to catch up to the edge.
      const ranges = video.seekable;
      if (!video.srcObject && ranges?.length && ranges.end(ranges.length - 1) - video.currentTime > 10)
        return false;
      return this.progress != null && now - this.progress < 4500;
    }
  }

  function createMask(container) {
    const el = document.createElement("div");
    el.className = "ramili-video-mask";
    el.style.cssText = "position:absolute;inset:0;z-index:30;overflow:hidden;border-radius:inherit;" +
      "background:#131b21;color:#f3f6fa;container-type:size;touch-action:pan-y";
    const ui = el.attachShadow({mode:"open"});
    ui.innerHTML = '<style>' +
      '*{box-sizing:border-box}[hidden]{display:none!important}section{display:flex;flex-direction:column;align-items:center;justify-content:center;' +
      'gap:6px;height:100%;padding:10px 14px;text-align:center;font:500 14px/1.3 var(--ha-font-family-body,system-ui,sans-serif)}' +
      'strong{font-size:clamp(15px,4cqw,20px);font-weight:650}small{font-size:13px;color:#b8c9d4}' +
      'ha-icon{--mdc-icon-size:28px;color:#ffd192;margin-bottom:3px}span{font-size:13px;color:#c3d7df;' +
      'overflow:hidden;max-width:78%;white-space:nowrap;text-overflow:ellipsis}' +
      ':empty:not(ha-icon){display:none}button{position:absolute;right:6px;top:6px;padding:11px;' +
      'border:0;border-radius:50%;background:#2a373f;color:white;cursor:pointer;line-height:1}' +
      'button ha-icon{color:inherit;--mdc-icon-size:21px;margin:0}' +
      'button.play{position:static;font:inherit;padding:9px 16px;border-radius:20px}' +
      '@container (max-height:155px){section>ha-icon,small{display:none}section{gap:3px;font-size:12px}}' +
      '@container (max-height:85px){span,b{display:none}strong{font-size:12px}}' +
      '</style><section hidden role="status" aria-live="polite"><ha-icon></ha-icon><span></span>' +
      '<strong></strong><b></b><small></small><button type="button" class="play" hidden></button></section>' +
      '<button type="button" hidden><ha-icon icon="mdi:fullscreen-exit"></ha-icon></button>';
    const section = ui.querySelector("section");
    const exit = ui.querySelector("button:not(.play)"), play = ui.querySelector(".play");
    exit.onclick = e => {
      e.stopPropagation();
      if (document.exitFullscreen) document.exitFullscreen().catch(()=>{});
      else document.webkitExitFullscreen?.();
    };
    play.onclick = e => {
      e.stopPropagation();
      const video = cameraStream(container)?.videoElement;
      if (video?.isConnected && video.paused) video.play().catch(()=>{});
    };
    container.append(el);
    let key;
    return {
      el,
      show(status, row, name, ha) {
        el.hidden = status === "live" || status === "still";
        section.hidden = el.hidden || status === "checking";
        if (el.hidden) return;
        const en = !/^ru/i.test(ha?.language || ha?.locale?.language || ha?.config?.language || "");
        const zone = ha?.config?.time_zone;
        exit.hidden = !(container.getRootNode().fullscreenElement === container ||
          container.getRootNode().webkitFullscreenElement === container || container === document.fullscreenElement ||
          container.classList?.contains("fullscreen"));
        exit.title = exit.ariaLabel = en ? "Exit fullscreen" : "Выйти из полноэкранного режима";
        // Hide cached pictures silently during normal startup. Retain the
        // fullscreen exit, but show no status text or icon until a real issue.
        if (section.hidden) return;
        play.hidden = !(status === "stale" && row?.state === "live" &&
          cameraStream(container)?.videoElement?.paused);
        const next = [status,row?.empty,row?.since,name,en,zone].join("|");
        if (next === key) return;
        key = next;
        const privacy = status === "privacy";
        const empty = row?.empty && status === "offline";
        ui.querySelector("ha-icon").setAttribute("icon", privacy ?
          "mdi:eye-off-outline" : empty ? "mdi:battery-alert-variant-outline" : "mdi:video-off-outline");
        ui.querySelector("span").textContent = name || "";
        ui.querySelector("strong").textContent = ({
          offline: en ? "Camera unavailable" : "Камера недоступна",
          privacy: en ? "Privacy mode" : "Приватный режим",
          stale: en ? "No fresh video" : "Видео не обновляется",
          unknown: en ? "Cannot verify live video" : "Не удалось проверить видео",
        })[status];
        ui.querySelector("b").textContent = empty ? (en ? "Battery depleted · 0%" : "Аккумулятор разряжен · 0%") : "";
        play.textContent = en ? "Play video" : "Запустить видео";
        const time = ui.querySelector("small");
        time.textContent = "";
        if (!privacy && Number.isFinite(row?.since) && row.since > 0) {
          try {
            const stamp = new Date(row.since * 1000).toLocaleTimeString(en ? "en-GB" : "ru-RU",
              {hour:"2-digit",minute:"2-digit",hour12:false,timeZone:zone});
            time.textContent = (en ? "Interruption detected at " : "Сбой замечен в ") + stamp;
          } catch { /* Unknown client timezone: don't guess. */ }
        }
      }
    };
  }

  function attach({host, container, camera, slot, getHass, onChange, name, still, retry}) {
    const mask = createMask(container);
    let stillBadge, stillLoaded, stillImage;
    if (still) {
      stillBadge = document.createElement("div");
      stillBadge.style.cssText = "position:absolute;top:8px;right:8px;z-index:20;color:white;" +
        "background:#121820ef;border-radius:10px;font-size:12px;padding:5px 10px;pointer-events:none";
      container.append(stillBadge);
    }
    const loaded = () => { stillLoaded = performance.now(); };
    const progress = new Playback(safeCheck);
    let started = performance.now(), state, lastConnection, user, interval;
    let stopped = false, failed = false, retryAt = 0, lastSample;
    let watched, fallback, handover;
    const events = ["loadeddata", "playing", "emptied", "seeked", "ended", "error"];
    function watch(video) {
      if (watched === video) return;
      for (const event of events) {
        watched?.removeEventListener?.(event, safeCheck);
        video?.addEventListener?.(event, safeCheck);
      }
      watched = video;
    }
    function reset() {
      progress.reset();
      watch(null);
      started = performance.now();
      handover = null;
      lastSample = null;
    }
    function display(next, row, ha) {
      const label = name || ha?.states?.[camera]?.attributes?.friendly_name;
      if (stillBadge) {
        stillBadge.hidden = next !== "still";
        stillBadge.textContent = /^ru/i.test(ha?.language || ha?.locale?.language || "") ?
          "Снимок · без трансляции" : "Snapshot · not live";
      }
      mask.show(next, row, label, ha);
      if (state !== next) {
        state = next;
        onChange?.(next);
      }
    }
    function disconnected() {
      health.delete(lastConnection);
      reset();
      display("offline", null, getHass());
    }
    function check() {
      if (stopped) return;
      if (!host.isConnected || !container.isConnected) return stop();
      const ha = getHass(), now = performance.now();
      if (ha?.connection !== lastConnection || user !== ha?.user?.id) {
        health.get(lastConnection)?.pending?.delete(safeCheck);
        lastConnection?.removeEventListener?.("disconnected", disconnected);
        lastConnection = ha?.connection;
        user = ha?.user?.id;
        lastConnection?.addEventListener?.("disconnected", disconnected);
        reset();
      }
      const isTile = container === host.shadowRoot;
      // Keep Android Companion's active fullscreen/PiP surface monitored.
      if (isTile && document.hidden) {
        reset();
        return display("checking", null, ha);
      }
      if (lastSample && now - lastSample > 4500) reset();
      lastSample = now;
      const rows = readHealth(ha, now, started, safeCheck);
      const row = rows?.[slot];
      const entity = ha?.states?.[camera];
      if (!lastConnection || lastConnection.connected === false ||
          (rows && row?.camera !== camera) || entity?.attributes?.restored ||
          ["unknown", "unavailable", "off"].includes(entity?.state) ||
          row?.state === "privacy" || row?.state === "offline") {
        const valid = row?.camera === camera ? row : null;
        progress.reset();
        failed = true;
        return display(valid?.state === "privacy" ? "privacy" : "offline", valid, ha);
      }
      if (!entity || (!row && now - started >= 5000)) {
        progress.reset();
        return display(now - started < 5000 ? "checking" : "unknown", null, ha);
      }

      const stream = cameraStream(container);
      const video = stream?.videoElement;
      const match = !stream?.stateObj?.entity_id || stream.stateObj.entity_id === camera;
      watch(!still && match ? video : null);
      // The health round trip and frame verification run concurrently. Neither
      // is sufficient on its own. Check again as soon as both are ready.
      const active = !still && progress.fresh(watched, now);
      if (!row) return display("checking", null, ha);
      const direct = active && video.srcObject?.getVideoTracks?.().some(t =>
        t.readyState === "live" && !t.muted);
      // A real advancing WebRTC track can still be usable even when HLS
      // failed. HLS playback alone cannot override a stale server buffer.
      if (row.state === "stale" && !direct) {
        if (!video?.srcObject) progress.reset();
        failed = true;
        retryAt = 0;
        // Initially HLS may have no segments while WebRTC is connecting.
        // Keep the picture covered without announcing a false outage.
        if (state !== "live" && state !== "stale" && now - started < (row.since ? 500 : 4500))
          return display("checking", null, ha);
        return display("stale", row, ha);
      }
      if (active && (direct || row.state === "live")) {
        failed = false;
        retryAt = 0;
        handover = null;
        return display("live", row, ha);
      }
      // Explicit snapshot-only cards have no decoder. Keep them labelled as
      // stills even while HA has a live upstream. Never pass a poster as live.
      if (still) {
        const card = container.querySelector("hui-picture-elements-card, hui-picture-entity-card, hui-picture-glance-card");
        const image = card?.shadowRoot?.querySelector("hui-image")?.shadowRoot?.querySelector("#image");
        if (image !== stillImage) {
          stillImage?.removeEventListener("load", loaded);
          stillImage = image;
          stillLoaded = null;
          image?.addEventListener("load", loaded);
          if (image?.complete && image.naturalWidth) loaded();
        }
        if (image && stillLoaded != null && now - stillLoaded < 16000)
          return display("still", row, ha);
      }
      if (failed && row.state === "live" && retry && !document.hidden) {
        if (!retryAt) retryAt = now + 4500;
        else if (now >= retryAt) {
          // One remount on confirmed upstream recovery if HA did not resume.
          failed = false;
          return retry();
        }
      }
      // An HLS -> WebRTC upgrade replaces the video element. Cover it until
      // verified without briefly showing an error on a normal switch.
      if (state === "live") handover = now;
      const checking = state !== "stale" && (handover != null ?
        now - handover < 450 : now - started < 9000);
      display(checking ? "checking" : "stale", row, ha);
    }
    function safeCheck() {
      if (stopped) return;
      try {
        check();
        // Fallback only while the HA player is mounting or on older browsers
        // without frame callbacks. Normal playback keeps its 400 ms timer.
        if (!stopped && !still && !fallback && !document.hidden && state === "checking" &&
            (!watched || typeof watched.requestVideoFrameCallback !== "function") &&
            performance.now() - started < 2000) {
          fallback = setTimeout(() => { fallback = null; safeCheck(); }, 50);
        }
      }
      catch {
        if (!stopped) display("unknown", null, getHass());
      }
    }
    function resume() {
      if (container === host.shadowRoot || !document.hidden) reset();
      safeCheck();
    }
    function stop() {
      if (stopped) return;
      stopped = true;
      clearInterval(interval);
      clearTimeout(fallback);
      watch(null);
      health.get(lastConnection)?.pending?.delete(safeCheck);
      container.removeEventListener("camera-stream-status-changed", safeCheck, true);
      container.removeEventListener("load", safeCheck, true);
      lastConnection?.removeEventListener?.("disconnected", disconnected);
      document.removeEventListener("visibilitychange", resume);
      document.removeEventListener("fullscreenchange", safeCheck);
      window.removeEventListener("pageshow", resume);
      stillImage?.removeEventListener("load", loaded);
      stillBadge?.remove();
      progress.reset();
      mask.el.remove();
    }
    container.addEventListener("camera-stream-status-changed", safeCheck, true);
    container.addEventListener("load", safeCheck, true);
    document.addEventListener("visibilitychange", resume);
    document.addEventListener("fullscreenchange", safeCheck);
    window.addEventListener("pageshow", resume);
    interval = setInterval(safeCheck, 400);
    safeCheck();
    return stop;
  }

  window[Symbol.for("ramili.video.guard")] = {attach};
  window.dispatchEvent(new Event("ramili-video-guard-ready"));

  function replaceCamera(value, entity) {
    if (value === "@ramili_camera") return entity;
    if (Array.isArray(value)) return value.map(item => replaceCamera(item, entity));
    if (value && typeof value === "object") {
      return Object.fromEntries(Object.entries(value).map(([k,v]) => [k,replaceCamera(v, entity)]));
    }
    return value;
  }

  // A disabled ONVIF entry has no usable entity. This card is display-only:
  // never try a previously bound entity, a preview image or a PTZ script.
  class RamiliVideoDisabled extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"}).innerHTML = `
        <style>
          :host{display:block}
          ha-card{display:flex;align-items:center;gap:12px;padding:16px}
          ha-icon{color:var(--warning-color,#e99b2d);flex:none}
          div{min-width:0;overflow-wrap:anywhere;line-height:1.45}
          strong{font-weight:550;color:var(--primary-text-color)}
          small{display:block;color:var(--secondary-text-color);font-size:13px;margin-top:4px}
          [hidden]{display:none}
        </style>
        <ha-card role="status"><ha-icon icon="mdi:video-off-outline" aria-hidden="true"></ha-icon>
          <div><strong></strong><small></small></div></ha-card>`;
    }

    setConfig(config) {
      this.config = config;
      this.paint();
    }

    set hass(ha) {
      const en = !/^ru(?:-|$)/i.test(ha?.language || ha?.locale?.language || ha?.config?.language || "");
      const admin = ha?.user?.is_admin === true;
      if (this.en === en && this.admin === admin) return;
      this.en = en;
      this.admin = admin;
      this.paint();
    }

    paint() {
      if (!this.config || this.en === undefined) return;
      const {name, model, part} = this.config;
      const title = typeof name === "string" && name.trim() || model;
      const status = part === "ptz" ? (this.en ? "Pan and tilt unavailable" : "Поворот недоступен") :
        part === "timer" ? (this.en ? "Timer unavailable" : "Таймер недоступен") :
        (this.en ? "Video disabled in Home Assistant" : "Видео отключено в Home Assistant");
      this.shadowRoot.querySelector("strong").textContent = title + " · " + status;
      const hint = this.shadowRoot.querySelector("small");
      hint.hidden = part === "ptz";
      hint.textContent = this.admin
        ? (this.en ? "Open Settings → System → Repairs." : "Откройте Настройки → Система → Исправления.")
        : (this.en ? "Ask an administrator to enable video." : "Попросите администратора включить видео.");
    }
  }
  customElements.define("ramili-video-disabled", RamiliVideoDisabled);

  class RamiliVideoSource extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"});
      this.revision = 0;
      this.reload = () => this.renderSource();
      this.offline = () => {
        if (!this.stopGuard) this.clear();
      };
    }

    setConfig(config) {
      if (!/^(?:RV100|VRC400)(?:_(?:[2-9]|[1-9]\d+))?$/.test(config.model) ||
          !config.card?.type || config.card.type === "custom:ramili-video-source" ||
          !(config.card.type === "picture-elements" && /^camera\.[a-z0-9_]+$/.test(config.card.camera_image)) &&
          !JSON.stringify(config.card).includes('"@ramili_camera"')) {
        throw Error("Ramili · model + card (@ramili_camera)");
      }
      this.config = config;
      this.clear();
      this.renderSource();
    }

    getCardSize() { return this.childCard?.getCardSize?.() ?? 2; }
    getGridOptions() {
      return this.childCard?.getGridOptions?.() ?? {columns:"full", rows:"auto"};
    }

    set hass(value) {
      const userChanged = this.ha?.user?.id !== value?.user?.id;
      this.ha = value;
      if (!this.isConnected) return;
      if (userChanged || value.connection !== this.connection) this.connect();
      if (this.childCard) this.childCard.hass = value;
    }

    connectedCallback() {
      this.style.display = "block";
      this.style.position = "relative";
      this.style.borderRadius = "var(--ha-card-border-radius,12px)";
      this.connect();
    }

    disconnectedCallback() {
      this.disconnect();
      this.clear();
    }

    disconnect() {
      this.connection?.removeEventListener?.("ready", this.reload);
      this.connection?.removeEventListener?.("disconnected", this.offline);
      this.subscription?.then(stop => stop?.()).catch(() => {});
      this.subscription = this.connection = null;
    }

    connect() {
      this.disconnect();
      this.clear();
      const conn = this.connection = this.ha?.connection;
      if (!conn) return;
      conn.addEventListener?.("ready", this.reload);
      conn.addEventListener?.("disconnected", this.offline);
      this.subscription = conn.subscribeMessage(() => {
        if (this.connection === conn) this.renderSource();
      }, {type:"ramili_talk/subscribe_video"}).catch(() => undefined);
      this.renderSource();
    }

    clear() {
      ++this.revision;
      this.stopGuard?.();
      this.stopGuard = null;
      this.childCard = this.camera = null;
      this.shadowRoot.replaceChildren();
    }

    async renderSource() {
      if (!this.config || !this.isConnected || !this.connection || this.connection.connected === false) return;
      const revision = ++this.revision;
      try {
        const [panel,helpers] = await Promise.all([
          this.ha.callWS({type:"ramili_talk/panel"}), window.loadCardHelpers()
        ]);
        if (this.revision !== revision) return;
        const row = panel?.[this.config.model];
        if (row?.video_disabled === true) {
          this.clear();
          const card = this.childCard = document.createElement("ramili-video-disabled");
          const type = this.config.card.type;
          const part = type.startsWith("custom:ramili-ptz-") ? "ptz" :
            type === "custom:ramili-lullaby-timer" ? "timer" : "video";
          card.setConfig({model:this.config.model,name:row.name,part});
          card.hass = this.ha;
          this.shadowRoot.append(card);
          return;
        }
        const camera = row?.camera;
        if (!/^camera\.[a-z0-9_]+$/.test(camera)) throw Error("unavailable");
        if (this.camera === camera && this.childCard) return;
        const spec = replaceCamera(this.config.card, camera);
        if (spec.camera_image && spec.camera_image !== camera) throw Error("camera changed");
        const card = helpers.createCardElement(spec);
        card.hass = this.ha;
        this.stopGuard?.();
        this.stopGuard = null;
        this.camera = camera;
        this.childCard = card;
        this.shadowRoot.replaceChildren(card);
        if (spec.camera_image === camera || (spec.entity === camera && spec.type.startsWith("picture-"))) {
          this.stopGuard = attach({
            host:this, container:this.shadowRoot, camera, slot:this.config.model,
            name:panel[this.config.model].name, getHass:() => this.ha, still:spec.camera_view !== "live",
            onChange:status => { card.inert = status !== "live" && status !== "still"; },
            retry:() => { this.clear(); this.renderSource(); }
          });
        }
      } catch {
        if (this.revision !== revision) return;
        this.clear();
        const msg = document.createElement("ha-card");
        msg.textContent = this.ha.language?.startsWith("ru") ? "Камера недоступна" : "Camera unavailable";
        msg.style.cssText = "display:block;padding:16px;color:var(--secondary-text-color)";
        this.shadowRoot.append(msg);
      }
    }
  }
  customElements.define("ramili-video-source", RamiliVideoSource);
})();
