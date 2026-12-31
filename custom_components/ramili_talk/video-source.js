// Resolve one user-selected Ramili slot for an existing Lovelace card.
// No URLs, thumbnails or video frames are cached by the wrapper.
(() => {
  if (customElements.get("ramili-video-source")) return;

  function replaceCamera(value, entity) {
    if (value === "@ramili_camera") return entity;
    if (Array.isArray(value)) return value.map(item => replaceCamera(item, entity));
    if (value && typeof value === "object") {
      return Object.fromEntries(Object.entries(value).map(([k,v]) => [k,replaceCamera(v, entity)]));
    }
    return value;
  }

  class RamiliVideoSource extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"});
      this.revision = 0;
      this.reload = () => this.renderSource();
      this.offline = () => this.clear();
    }

    setConfig(config) {
      if (!/^(?:RV100|VRC400)(?:_(?:[2-9]|[1-9]\d+))?$/.test(config.model) ||
          !config.card?.type || config.card.type === "custom:ramili-video-source" ||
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
        const camera = panel?.[this.config.model]?.camera;
        if (!/^camera\.[a-z0-9_]+$/.test(camera)) throw Error("unavailable");
        if (this.camera === camera && this.childCard) return;
        const card = helpers.createCardElement(replaceCamera(this.config.card, camera));
        card.hass = this.ha;
        this.camera = camera;
        this.childCard = card;
        this.shadowRoot.replaceChildren(card);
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
