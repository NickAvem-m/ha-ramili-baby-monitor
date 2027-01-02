(() => {
  const TAG = "ramili-talk";
  if (customElements.get(TAG)) return;
  const language = hass => /^ru(?:-|$)/i.test(hass?.language || hass?.locale?.language || hass?.config?.language || "") ? "ru" : "en";
  const appLanguage = () => language(document.querySelector("home-assistant")?.hass);
  const labels = {
    title: ["Ramili · Talk", "Ramili · Рация"],
    description: ["Talk, measure latency and play lullabies on an RV100 or VRC400.", "Рация, проверка задержки и колыбельные для выбранной видеоняни RV100 или VRC400."],
    camera: ["Camera", "Камера"],
    chooseCamera: ["Select a VRC400 or RV100.", "Выберите VRC400 или RV100."],
    talkTitle: ["Talk", "Рация"],
    talkBlocked: ["Talk unavailable", "Рация недоступна"],
    videoDisabled: ["Video is disabled in Home Assistant. Open Settings → System → Repairs.", "Видео отключено в Home Assistant. Откройте Настройки → Система → Исправления."],
    askVideoAdmin: ["Ask an administrator to enable video in Home Assistant.", "Попросите администратора включить видео в Home Assistant."],
    talkMusic: ["Talk and lullabies", "Рация и колыбельные"],
    speak: ["Talk", "Говорить"],
    stop: ["Stop", "Стоп"],
    busy: ["Busy", "Занято"],
    ending: ["Ending", "Завершаю"],
    refresh: ["Refresh", "Обновить"],
    retry: ["Retry", "Повторить"],
    cancel: ["Cancel", "Отмена"],
    speakNow: ["Speak now", "Говорите"],
    connecting: ["Connecting…", "Связь…"],
    settings: ["Audio settings", "Параметры звука"],
    duration: ["Packet duration", "Длительность пакета"],
    defaultPacket: ["20 ms · default", "20 мс · стандарт"],
    packet30: ["30 ms", "30 мс"],
    packet10: ["10 ms", "10 мс"],
    testInfo: ["Hold your phone close to the camera. The camera speaker will play two short beeps. The phone microphone is used only to measure latency.", "Поднесите телефон к камере. Динамик камеры издаст два коротких сигнала. Микрофон телефона используется только для замера."],
    measure: ["Measure latency", "Измерить задержку"],
    region: ["Smart Life region", "Регион Smart Life"],
    eu: ["Europe · EU", "Европа · EU"],
    we: ["Europe · WE", "Европа · WE"],
    qrAlt: ["Smart Life sign-in QR code", "QR-код входа в Smart Life"],
    lullaby: ["Lullaby", "Колыбельная"],
    speaker: ["Speaker", "Динамик"],
    play: ["Play", "Включить"],
    stopMusic: ["Stop", "Выключить"],
    melody: ["Melody", "Мелодия"],
    mode: ["Mode", "Режим"],
    volume: ["Volume", "Громкость"],
    playing: ["Playing", "Играет"],
    lullabyPlaying: ["Lullaby playing", "Играет колыбельная"],
    unavailable: ["Unavailable", "Недоступно"],
    notConfirmed: ["The camera did not confirm the change.", "Камера не подтвердила изменение."],
    settingsChanged: ["Settings changed. Check the selected camera.", "Настройки изменились. Проверьте выбранную камеру."],
    settingFailed: ["Could not change the setting. Try again.", "Не удалось изменить настройку. Попробуйте ещё раз."],
    offline: ["Lost connection to Home Assistant.", "Связь с Home Assistant потеряна."],
    waitingVideo: ["Camera unavailable. Retrying…", "Камера недоступна. Повторяю подключение…"],
    noVideo: ["Video unavailable. Check camera power and connection.", "Видео недоступно. Проверьте питание и связь с камерой."],
    checking: ["Checking status…", "Проверяю состояние…"],
    checkingAccess: ["Checking camera access…", "Проверяю доступ к камере…"],
    unavailableCamera: ["Camera unavailable. Refresh the dashboard and check your Ramili Baby Monitor settings and Home Assistant permissions.", "Камера недоступна. Обновите панель и проверьте настройки «Видеоняни Ramili» и права в Home Assistant."],
    localTalk: ["Talk is active on this device.", "Рация активна на этом устройстве."],
    anotherCamera: ["Another baby monitor is in use.", "Используется другая видеоняня."],
    restoring: ["The camera is returning to normal operation…", "Камера возвращается в обычный режим…"],
    talkBusy: ["Talk is in use. Tap Refresh when the conversation ends.", "Рация уже используется. После разговора нажмите «Обновить»."],
    instructions: ["Tap Talk and wait for the connection. Tap Stop to finish. Talk sessions last up to 25 seconds. Sensor updates may pause during the call.", "Нажмите «Говорить» и дождитесь подключения. «Стоп» завершит разговор. Лимит 25 секунд. Датчики могут временно не обновляться."],
    setup: ["Set up talk", "Настройте рацию"],
    setupHint: ["Open the Talk card and link the selected cameras to Smart Life.", "Откройте карточку «Рация» и свяжите выбранные камеры со Smart Life."],
    link: ["Link to Smart Life", "Связать со Smart Life"],
    linkHint: ["Choose the region of your Smart Life account and request a QR code for the selected cameras.", "Выберите регион аккаунта Smart Life и запросите QR-код для выбранных камер."],
    askAdmin: ["Ask an administrator to link the selected cameras to Smart Life.", "Попросите администратора связать выбранные камеры со Smart Life."],
    talkOffline: ["Talk unavailable. Check your connection to Home Assistant.", "Рация недоступна. Проверьте подключение к Home Assistant."],
    requestQR: ["Requesting a QR code from Tuya…", "Запрашиваю QR-код у Tuya…"],
    linkFailed: ["Could not link the cameras. Check the Smart Life region.", "Не удалось связать камеры. Проверьте регион Smart Life."],
    expired: ["Sign-in timed out. Request a new QR code.", "Время входа истекло. Запросите новый QR-код."],
    scanQR: ["In Smart Life, tap + → Scan and confirm sign-in. HA saves the connection settings for the selected cameras. The Smart Life session lasts only during setup.", "В Smart Life нажмите «+» → «Сканировать» и подтвердите вход. HA сохранит параметры связи выбранных камер. Сеанс Smart Life хранится только во время настройки."],
    accessChanged: ["The camera or your permissions changed. Reopen the card.", "Камера или права изменились. Откройте карточку заново."],
    https: ["Open Home Assistant over HTTPS to use the microphone.", "Для доступа к микрофону откройте Home Assistant по HTTPS."],
    micAccessFailed: ["Could not access the microphone.", "Не удалось получить доступ к микрофону."],
    micAccess: ["Requesting microphone access…", "Запрашиваю доступ к микрофону…"],
    micUnavailable: ["Microphone unavailable.", "Микрофон недоступен."],
    micOff: ["Microphone disconnected.", "Микрофон отключён."],
    cameraTimeout: ["The connection to the camera timed out.", "Истекло время подключения к камере."],
    connectingCamera: ["Connecting to the camera…", "Соединяюсь с камерой…"],
    retryCamera: ["Reconnecting to the camera…", "Повторяю соединение с камерой…"],
    directFailed: ["No direct connection. Check that your phone is on your home Wi-Fi.", "Нет прямой связи. Убедитесь, что телефон подключён к домашнему Wi-Fi."],
    waitForCall: ["Talk is in use. Wait for the call to end.", "Рация занята. Дождитесь окончания разговора."],
    micFailed: ["The microphone did not start transmitting.", "Микрофон не начал передачу."],
    speakerFailed: ["Could not activate the camera speaker.", "Не удалось включить динамик камеры."],
    noAnswer: ["The camera is not responding.", "Камера не отвечает."],
    cameraClosed: ["The camera closed the connection.", "Камера завершила соединение."],
    callTimeout: ["The camera did not answer the call.", "Камера не ответила на приглашение."],
    authFailed: ["The camera rejected the credentials.", "Камера отклонила авторизацию."],
    linkFirst: ["Link to Smart Life first.", "Требуется привязка Smart Life."],
    micPermission: ["Allow microphone access in the app and browser.", "Разрешите доступ к микрофону в приложении и браузере."],
    codecs: ["The browser lacks the required H.264 or PCMU codec.", "Браузер не поддерживает необходимые кодеки H.264 и PCMU."],
    connectionFailed: ["Could not connect to the camera. Check your home network.", "Не удалось соединиться с камерой. Проверьте домашнюю сеть."],
    disconnected: ["Lost connection to the camera.", "Связь с камерой прервана."],
    checkingAudio: ["Checking audio transmission…", "Проверяю передачу звука…"],
    measuring: ["Measuring latency. Hold your phone close to the camera speaker.", "Измеряю задержку. Держите телефон у динамика камеры."],
    testFailed: ["Could not detect both beeps. Move your phone closer and try again.", "Не удалось уверенно распознать оба сигнала. Поднесите телефон ближе и повторите."],
    live: ["Speak now. You have up to 25 seconds.", "Говорите. Передача до 25 секунд."],
    lastSample: ["Last measurement", "Последний замер"],
    fallback: ["Fallback mode", "Запасной режим"],
    audioOnly: ["Audio only", "Только звук"],
    packet: ["packet ≈", "пакет ≈"],
    queue: ["send queue", "очередь отправки"],
    rtt: ["network (RTT)", "сеть (RTT)"],
    jitter: ["camera jitter", "джиттер у камеры"],
    ms: ["ms", "мс"]
  };
  const text = (key, lang) => labels[key][lang === "ru" ? 1 : 0];

  // Tuya Local requires the original option value, including case, on write.
  const profileLabels = [
    ["Рапунцель", "Rapunzel"], ["Спокойных Снов", "Sweet dreams"], ["Белый шум", "White noise"],
    ["По кругу", "Repeat all"], ["Повтор одной", "Repeat one"], ["Вперемешку", "Shuffle"]
  ];
  const profileLabel = (value, lang) =>
    profileLabels.find(pair => pair.includes(value))?.[lang === "ru" ? 0 : 1] ?? value;

  const validSlot = slot => typeof slot === "string" &&
    /^(RV100|VRC400)(?:_(?:[2-9]|[1-9][0-9]+))?$/.test(slot);
  const modelLabel = (slot, name, lang) => typeof name === "string" && name.trim() && name !== slot
    ? name.trim() : slot.replace("_", lang === "ru" ? " №" : " #");
  const domains = { play: "switch", melody: "select", mode: "select", volume: "number" };

  // Only HA knows which models and controls the current user can access.
  // Never persist the list or use entity names supplied by a dashboard.
  async function targets(hass) {
    const result = {};
    if (!hass?.user?.id || !hass.connection || hass.connection.connected === false) return result;
    const entries = await hass.callWS({ type: "ramili_talk/targets" });
    const valid = (id, domain) => typeof id === "string" && id.startsWith(domain + ".") &&
      /^[a-z]+\.[a-z0-9_]+$/.test(id);
    for (const model of Object.keys(entries || {}).filter(validSlot)) {
      const row = entries?.[model];
      if (row?.video_disabled === true) {
        result[model] = {video_disabled:true,name:row.name};
        continue;
      }
      if (!valid(row?.camera, "camera")) continue;
      const ids = result[model] = { camera: row.camera };
      if (typeof row.name === "string") ids.name = row.name;
      // Tuya Local may briefly unload during speech. Preserve the authorized
      // controls and disable them until states return. ONVIF remains available.
      for (const [field, domain] of Object.entries(domains)) {
        if (valid(row[field], domain)) ids[field] = row[field];
      }
    }
    // A native dialog must correspond to exactly one physical camera.
    const cameras = Object.values(result).map(row => row.camera).filter(Boolean);
    if (new Set(cameras).size !== cameras.length) return {};
    return result;
  }

  function watchSource(connection, refresh) {
    let active = true;
    const subscription = connection?.subscribeMessage?.(() => {
      if (active && connection.connected !== false) refresh();
    }, {type:"ramili_talk/subscribe_video"}).catch(() => undefined);
    return () => {
      active = false;
      subscription?.then(stop => stop?.()).catch(() => {});
    };
  }

  function videoReady(state) {
    return !!state?.state && !state.attributes?.restored &&
      !["unknown", "unavailable", "off"].includes(state.state);
  }

  let localCall;
  let recoveringUntil = 0;
  const changed = "ramili-talk-status";
  const failed = ["closed", "failed"];
  const again = new Set(["timeout", "camera_offline", "direct", "profile", "invalid_audio", "audio_direction"]);
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

  function failure(code) {
    return Object.assign(new Error(code), { code });
  }

  // The receiving peer's audio ptime controls the sender's packet duration.
  // Never modify video, an explicit upper bound or the DTLS identity.
  function audioTiming(sdp, ms) {
    if (!ms) return sdp;
    return sdp.replace(/^m=audio [^\r\n]+(?:\r?\n(?!m=)[^\r\n]+)*/m, section => {
      const max = section.match(/^a=maxptime:(\d+)/m);
      if (max && Number(max[1]) < ms) return section;
      const value = "a=ptime:" + ms;
      return /^a=ptime:/m.test(section)
        ? section.replace(/^a=ptime:[^\r\n]*/m, value)
        : section + "\r\n" + value;
    });
  }

  function audioStats(stats, call) {
    let outgoing, pair;
    for (const item of stats.values()) {
      if (item.type === "outbound-rtp" && (item.kind || item.mediaType) === "audio") outgoing = item;
      if (item.type === "transport" && item.selectedCandidatePairId) pair = stats.get(item.selectedCandidatePairId);
    }
    if (!outgoing || !outgoing.packetsSent || !outgoing.bytesSent) return null;
    // Ignore RTP padding/probing during the initial congestion-control ramp.
    if (!call.live) return "";
    const previous = call.lastAudio;
    call.lastAudio = outgoing;
    if (!previous) return "";
    const count = outgoing.packetsSent - previous.packetsSent;
    if (count <= 0) return "";
    const packet = (outgoing.bytesSent - previous.bytesSent) / count / 8;
    const queue = 1000 * (outgoing.totalPacketSendDelay - previous.totalPacketSendDelay) / count;
    const rtt = 1000 * pair?.currentRoundTripTime;
    // Keep numbers only so changing the UI language never restarts a call.
    const remote = stats.get(outgoing.remoteId);
    return { withVideo: call.withVideo, packet, queue, rtt, jitter: remote?.jitter * 1000 };
  }

  function formatStats(stats, lang) {
    const values = [text(stats.withVideo ? "fallback" : "audioOnly", lang)];
    for (const key of ["packet", "queue", "rtt", "jitter"]) {
      if (Number.isFinite(stats[key])) {
        values.push(text(key, lang) + " " + Math.round(stats[key]) + " " + text("ms", lang));
      }
    }
    return values.join(" · ");
  }

  function chooseCodec(transceiver, kind, mimeType) {
    const source = kind === "video" ? RTCRtpReceiver : RTCRtpSender;
    const codecs = source.getCapabilities(kind).codecs.filter(codec =>
      codec.mimeType.toLowerCase() === mimeType && (kind === "video" || codec.clockRate === 8000)
    );
    if (!codecs.length || !transceiver.setCodecPreferences) throw Error("codec");
    // Keep the offer small for the camera's embedded SDP parser.
    const baseline = kind === "video" && codecs.find(codec =>
      /profile-level-id=42e01f/i.test(codec.sdpFmtpLine) && /packetization-mode=1/i.test(codec.sdpFmtpLine)
    );
    transceiver.setCodecPreferences(baseline ? [baseline] : codecs);
  }

  function gather(pc) {
    if (pc.iceGatheringState === "complete") return Promise.resolve();
    return new Promise(resolve => {
      const finish = () => {
        clearTimeout(timeout);
        pc.removeEventListener("icegatheringstatechange", check);
        resolve();
      };
      const check = () => {
        if (pc.iceGatheringState === "complete") finish();
      };
      const timeout = setTimeout(finish, 900);
      pc.addEventListener("icegatheringstatechange", check);
    });
  }

  function localSDP(sdp) {
    return sdp.split(/\r?\n/).filter(line => {
      if (!line.startsWith("a=candidate:")) return true;
      return / 1 udp \d+ \S+ \d+ typ host(?: |$)/i.test(line);
    }).join("\r\n");
  }

  function stopTracks(stream) {
    stream?.getTracks().forEach(track => {
      track.enabled = false;
      track.stop();
    });
  }

  // A synthetic track goes to the camera. The microphone terminates at the
  // analyser. Only per-tone scores are kept, never the microphone waveform.
  function createDelayTest() {
    const ctx = new AudioContext({ latencyHint: "interactive" });
    const output = ctx.createMediaStreamDestination();
    const silence = ctx.createConstantSource();
    silence.offset.value = 0;
    silence.connect(output);
    silence.start();
    ctx.resume().catch(() => {});

    const rate = ctx.sampleRate;
    const tick = Math.round(rate / 100); // 10 ms
    const notes = [800, 1200, 1600, 2000];
    const patterns = [[0, 2, 1, 3, 2], [3, 1, 0, 2, 3]];
    const coeff = notes.map(f => 2 * Math.cos(2 * Math.PI * f / rate));
    const sources = [];
    let closed = false, finish;

    function play(pattern, frame) {
      const length = 6 * tick;
      const buffer = ctx.createBuffer(1, pattern.length * length, rate);
      const data = buffer.getChannelData(0);
      pattern.forEach((note, index) => {
        const omega = 2 * Math.PI * notes[note] / rate;
        for (let i = 0; i < length; i++) {
          const edge = Math.min(tick, i, length - 1 - i) / tick;
          const fade = (1 - Math.cos(Math.PI * edge)) / 2;
          data[index * length + i] = 0.035 * fade * Math.sin(i * omega);
        }
      });
      const source = ctx.createBufferSource();
      sources.push(source);
      source.buffer = buffer;
      source.connect(output);
      source.start(frame / rate);
    }

    // Goertzel power for each tone in a 20 ms window, relative to total energy.
    function tones(block, offset) {
      const end = offset + 2 * tick;
      let energy = 0;
      for (let i = offset; i < end; i++) energy += block[i] * block[i];
      if (energy < 1e-9 * tick) return null;
      return coeff.map(c => {
        let a = 0, b = 0;
        for (let i = offset; i < end; i++) {
          const next = block[i] + c * a - b;
          b = a;
          a = next;
        }
        return (a * a + b * b - c * a * b) / (tick * energy);
      });
    }

    function locate(scores, pattern) {
      const peaks = [];
      for (let lag = 3; lag <= 300; lag++) {
        let sum = 0, matches = 0;
        for (let n = 0; n < pattern.length; n++) {
          const expected = pattern[n];
          let score = 0;
          for (let j = 2; j <= 4; j++) {
            const power = scores[lag + n * 6 + j];
            if (!power) continue;
            const other = Math.max(...power.filter((_, i) => i !== expected));
            score += (power[expected] - other) / 3;
          }
          if (score > 0.08) matches++;
          sum += score;
        }
        if (matches >= 4 && sum > 0.8) peaks.push({ lag, sum });
      }
      peaks.sort((a, b) => b.sum - a.sum);
      const best = peaks[0];
      if (!best || peaks.some(p => Math.abs(p.lag - best.lag) > 10 && p.sum > best.sum * 0.75)) return null;
      return Math.round(1000 * best.lag * tick / rate);
    }

    function run(micStream) {
      if (closed || finish || sources.length) return Promise.resolve(null);
      const mic = ctx.createMediaStreamSource(micStream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = Math.min(32768, 2 ** Math.ceil(Math.log2(rate * 0.16)));
      mic.connect(analyser);
      const block = new Float32Array(analyser.fftSize);
      const start = Math.round(ctx.currentTime * rate) + 45 * tick;
      const times = [start, start + 350 * tick];
      const scores = [[], []];
      patterns.forEach((pattern, i) => play(pattern, times[i]));

      return new Promise(resolve => {
        // Timers only read the analyser. The Web Audio sample clock is used for
        // both the scheduled signal and the return, even after a delayed poll.
        const timer = setInterval(() => {
          const now = Math.round(ctx.currentTime * rate);
          analyser.getFloatTimeDomainData(block);
          for (let i = 0; i < times.length; i++) {
            const row = scores[i];
            while (row.length < 330) {
              const pos = block.length + times[i] + (row.length - 1) * tick - now;
              if (pos + 2 * tick > block.length) break;
              row.push(pos < 0 ? null : tones(block, pos));
            }
          }
          block.fill(0);
          if (scores[1].length < 330) return;
          const [a, b] = scores.map((row, i) => locate(row, patterns[i]));
          const spread = Math.abs(a - b);
          finish(a !== null && b !== null && spread <= 150 ? { ms: Math.round((a + b) / 2), spread } : null);
        }, 30);
        const deadline = setTimeout(() => finish(null), 9000);
        finish = result => {
          clearInterval(timer);
          clearTimeout(deadline);
          mic.disconnect();
          analyser.disconnect();
          finish = null;
          resolve(result);
        };
      });
    }

    function close() {
      if (closed) return;
      closed = true;
      finish?.(null);
      for (const source of [silence, ...sources]) {
        source.stop();
        source.disconnect();
      }
      output.stream.getTracks().forEach(track => track.stop());
      ctx.close().catch(() => {});
    }
    return { stream: output.stream, run, close };
  }

  class RamiliTalkbackCard extends HTMLElement {
    static getConfigElement() { return document.createElement(TAG + "-editor"); }
    static getStubConfig() { return { model: "RV100" }; }
    getCardSize() { return this.panel.hidden ? 1 : 7; }
    getGridOptions() { return { columns: 12, rows: "auto" }; }

    constructor() {
      super();
      const root = this.attachShadow({ mode: "open" });
      root.innerHTML = `
        <style>
          [hidden] {display:none!important}
          :host {display:block}
          *, *::before, *::after {box-sizing:border-box}
          ha-card {
            display:block;overflow:hidden;color:var(--primary-text-color);
            --accent:var(--primary-color,#039be5);--muted:var(--secondary-text-color,#777);
            --soft:var(--secondary-background-color,#f3f5f7);--rule:var(--divider-color,#8883);
          }
          button,select,input {font:inherit;min-width:0;max-width:100%;margin:0;cursor:pointer}
          button,select {border:0;min-height:44px;touch-action:manipulation;color:inherit}
          button {
            display:flex;align-items:center;justify-content:center;gap:8px;
            padding:8px 18px;font-size:14px;font-weight:500;border-radius:22px;
            background:var(--accent);color:var(--text-primary-color,#fff);
          }
          button:disabled,select:disabled,input:disabled {opacity:.55;cursor:default}
          button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible {
            outline:2px solid var(--accent);outline-offset:-3px
          }
          ha-icon {flex:none;--mdc-icon-size:22px;color:var(--accent)}
          #expand {
            width:100%;min-height:54px;padding:8px 14px;gap:12px;justify-content:flex-start;
            color:inherit;border-radius:0;background:transparent;text-align:start;font-size:15px;
          }
          #expand:active {background:var(--soft)}
          #expand .badge {
            display:grid;place-items:center;flex:none;width:36px;height:36px;border-radius:50%;
            background:color-mix(in srgb,var(--accent) 12%,transparent)
          }
          #expand .caption {min-width:0;flex:1;line-height:1.28;overflow-wrap:anywhere}
          #playing {display:block;margin-top:3px;color:var(--accent);font-size:12px;overflow-wrap:anywhere}
          #arrow {color:var(--muted)}
          #expand[aria-expanded=true] #arrow {transform:rotate(180deg)}
          #panel {padding:0 16px 10px}
          .section {border-top:1px solid var(--rule);padding:11px 0}
          .row {display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
          strong {display:flex;align-items:center;gap:8px;font-size:15px;font-weight:500}
          #talk,#play {min-width:116px;max-width:100%;overflow-wrap:anywhere}
          #talk.stop {background:var(--error-color,#b3261e);color:white}
          #play,#measure {color:var(--accent);background:var(--soft)}
          #play[aria-pressed=true] {background:color-mix(in srgb,var(--accent) 15%,transparent)}
          #play ha-icon {--mdc-icon-size:18px;color:inherit}
          #status,#music-error {font-size:13px;line-height:1.4;margin-top:6px;color:var(--muted);white-space:pre-line}
          #status.live {color:var(--primary-text-color);font-weight:500}
          #music-error {color:var(--error-color,#b3261e)}
          details {color:var(--muted);font-size:13px;margin-top:6px}
          summary {cursor:pointer;padding:6px 0}
          label {display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
          select {
            background:var(--soft);border-radius:12px;padding:8px 10px;font-size:14px;
            text-overflow:ellipsis;white-space:nowrap;overflow:hidden
          }
          #region,#measure {margin-top:8px}
          #metrics {font-size:12px;line-height:1.45;margin-top:5px}
          #check {padding-top:10px;margin-top:8px;line-height:1.45;border-top:1px solid var(--rule)}
          #delay {display:block;margin-top:6px;color:var(--primary-text-color);font-weight:500}
          :host([compact]) {
            position:absolute;z-index:5;right:calc(18px + var(--safe-right,0px));top:50%;
            width:52px;height:52px;transform:translateY(-50%);pointer-events:none;
          }
          :host([compact]) ha-card,:host([compact]) #panel,:host([compact]) .section,:host([compact]) .row {
            display:contents
          }
          :host([compact]) #expand,:host([compact]) #music,:host([compact]) details,
          :host([compact]) strong,:host([compact]) #region,:host([compact]) img {display:none}
          :host([compact]) #talk {
            pointer-events:auto;width:52px;height:52px;min-width:0;border-radius:50%;
            padding:0;background:#112130c9;color:white;border:1px solid #ffffff50;
            box-shadow:0 2px 6px #0004;touch-action:manipulation;cursor:pointer
          }
          :host([compact]) #talk ha-icon {color:inherit;--mdc-icon-size:26px}
          :host([compact]) #talk.stop {background:#ca3434}
          :host([compact][calling]) {z-index:31}
          :host([compact]) #status {
            position:absolute;top:56px;left:50%;transform:translateX(-50%);
            margin:0;padding:3px 6px;color:white;background:#101b29db;
            font-size:11px;line-height:15px;border-radius:10px;white-space:nowrap
          }
          :host([compact]) #status:empty {display:none}
          :host([under]) #status {top:50%;left:-6px;transform:translate(-100%,-50%)}
          img {display:block;width:min(288px,100%);height:auto;margin:12px auto 0}
          #music {display:grid;gap:9px;padding-bottom:0}
          #music label {font-size:14px;color:var(--muted)}
          #music select {color:var(--primary-text-color);width:62%;min-width:min(138px,100%)}
          #music .volume {display:grid;grid-template-columns:auto minmax(60px,1fr) 24px;gap:12px}
          #volume {width:100%;height:44px;accent-color:var(--accent)}
          #level {font-weight:500;font-variant-numeric:tabular-nums;text-align:right;color:var(--primary-text-color)}
          @media (prefers-reduced-motion:no-preference) {#arrow {transition:transform .16s ease}}
        </style>
        <ha-card>
          <button type="button" id="expand" aria-controls="panel" aria-expanded="false">
            <span class="badge"><ha-icon icon="mdi:microphone-outline" aria-hidden="true"></ha-icon></span>
            <span class="caption"><span id="heading"></span><small id="playing" hidden></small></span>
            <ha-icon id="arrow" icon="mdi:chevron-down" aria-hidden="true"></ha-icon>
          </button>
          <div id="panel" hidden>
            <div class="section">
              <div class="row">
                <strong><ha-icon icon="mdi:radio-handheld"></ha-icon><span data-i18n="talkTitle"></span></strong>
                <button id="talk" type="button" disabled></button>
              </div>
              <div id="status" role="status" aria-live="polite"></div>
              <details hidden>
                <summary data-i18n="settings"></summary>
                <label><span data-i18n="duration"></span>
                  <select id="packet">
                    <option value="20" data-i18n="defaultPacket"></option>
                    <option value="30" data-i18n="packet30"></option>
                    <option value="10" data-i18n="packet10"></option>
                  </select>
                </label>
                <div id="metrics" hidden></div>
                <div id="check">
                  <span data-i18n="testInfo"></span>
                  <br><button id="measure" type="button" disabled data-i18n="measure"></button>
                  <output id="delay" aria-live="polite"></output>
                </div>
              </details>
              <select id="region" hidden>
                <option value="eu" data-i18n="eu"></option>
                <option value="we" data-i18n="we"></option>
              </select>
              <img hidden alt="">
            </div>
            <div class="section" id="music" hidden>
              <div class="row">
                <strong><ha-icon icon="mdi:music-note-outline"></ha-icon><span id="music-label"></span></strong>
                <button id="play" type="button" aria-pressed="false" disabled>
                  <ha-icon icon="mdi:play" aria-hidden="true"></ha-icon><span></span>
                </button>
              </div>
              <div id="sleep-timer" hidden></div>
              <label><span data-i18n="melody"></span><select id="melody" disabled></select></label>
              <label><span data-i18n="mode"></span><select id="mode" disabled></select></label>
              <label class="volume"><span data-i18n="volume"></span><input id="volume" type="range" min="1" max="10" step="1" disabled><output id="level" for="volume">—</output></label>
              <div id="music-error" role="alert" hidden></div>
            </div>
          </div>
        </ha-card>`;
      this.expand = root.querySelector("#expand");
      this.heading = root.querySelector("#heading");
      this.music = root.querySelector("#music");
      this.timerHost = root.querySelector("#sleep-timer");
      this.musicLabel = root.querySelector("#music-label");
      this.ids = {};
      this.panel = root.querySelector("#panel");
      this.playing = root.querySelector("#playing");
      this.play = root.querySelector("#play");
      this.playIcon = this.play.querySelector("ha-icon");
      this.playLabel = this.play.querySelector("span");
      this.melody = root.querySelector("#melody");
      this.mode = root.querySelector("#mode");
      this.volume = root.querySelector("#volume");
      this.level = root.querySelector("#level");
      this.musicError = root.querySelector("#music-error");
      this.button = root.querySelector("#talk");
      this.expand.onclick = () => this.setExpanded(this.panel.hidden);
      this.addEventListener("keydown", event => {
        if (event.key === "Escape" && !this.panel.hidden && !this.hasAttribute("compact")) {
          this.setExpanded(false);
          this.expand.focus();
        }
      });
      this.play.onclick = event => {
        if (!event.isTrusted) return;
        const on = this._hass?.states?.[this.ids.play]?.state;
        if (on === "on" || on === "off") this.setMusic("play", on === "on" ? "off" : "on");
      };
      this.melody.onchange = event => event.isTrusted && this.setMusic("melody", this.melody.value);
      this.mode.onchange = event => event.isTrusted && this.setMusic("mode", this.mode.value);
      this.volume.oninput = () => {
        this.adjusting = true;
        this.level.value = this.volume.value;
      };
      this.volume.onchange = event => {
        this.adjusting = false;
        if (event.isTrusted) this.setMusic("volume", this.volume.value);
      };
      this.volume.onpointercancel = this.volume.onblur = () => {
        this.adjusting = false;
        this.updateMusic();
      };
      this.status = root.querySelector("#status");
      this.metrics = root.querySelector("#metrics");
      this.details = root.querySelector("details");
      this.measureButton = root.querySelector("#measure");
      this.delayResult = root.querySelector("#delay");
      this.measureButton.onclick = event => this.start(event, true);
      this.packetSelect = root.querySelector("#packet");
      this.packetSelect.onchange = () => {
        this.packet = Number(this.packetSelect.value);
        this.metrics.hidden = true;
        this.delayResult.textContent = "";
      };
      this.region = root.querySelector("#region");
      this.qr = root.querySelector("img");
      this.revision = 0;
      this.button.onclick = event => {
        if (!event.isTrusted) return;
        if (this.call || this.pairing) this.stop();
        else if (this.sameCall()) localCall.stop();
        else if (this.busy) this.refresh();
        else if (this.paired) this.start(event);
        else if (this.paired === false && !this.hasAttribute("compact") && this._hass?.user?.is_admin) this.pair();
        else this.refresh();
      };
      this.hide = () => this.reset();
      this.visibility = () => document.hidden ? this.hide() : this.refresh();
      this.offline = () => this.reset("offline");
      this.refresh = () => this.readStatus();
      this.sync = event => { if (event.detail !== this) this.refresh(); };
      this.localize(appLanguage());
    }

    t(key) { return text(key, this.language); }

    localize(lang) {
      this.language = lang;
      for (const node of this.shadowRoot.querySelectorAll("[data-i18n]")) {
        node.textContent = this.t(node.dataset.i18n);
      }
      this.region.setAttribute("aria-label", this.t("region"));
      this.qr.alt = this.t("qrAlt");
      if (!this.lastStatus) this.button.textContent = this.t("speak");
      if (!this.metrics.hidden && this.lastStats) this.renderStats();
      if (this.delayResult.textContent) this.renderDelay();
    }

    renderStats() {
      this.metrics.textContent = this.t("lastSample") + " · " + formatStats(this.lastStats, this.language);
    }

    renderDelay() {
      const result = this.lastDelay;
      this.delayResult.textContent = !result ? this.t("testFailed")
        : this.language === "ru"
          ? "До микрофона телефона ≈ " + result.ms + " мс. Разница двух замеров " + result.spread + " мс."
          : "Latency to phone microphone ≈ " + result.ms + " ms. The two measurements differed by " + result.spread + " ms.";
    }

    setExpanded(open) {
      if (this.hasAttribute("compact")) open = true;
      this.panel.hidden = !open;
      this.expand.setAttribute("aria-expanded", String(open));
      if (open) {
        this.updateMusic();
        this.refresh();
      } else {
        this.timerCard?.remove();
        this.timerCard = this.timerKey = null;
        this.details.open = false;
        if (this.call || this.pairing) this.stop();
      }
    }

    updateChoices(select, entity, blocked) {
      const options = entity?.attributes?.options || [];
      const available = options.includes(entity?.state);
      const values = available ? options : [""];
      const label = value => available ? profileLabel(value, this.language) : this.t("unavailable");
      if (select.options.length !== values.length || values.some((value, i) =>
          select.options[i].value !== value || select.options[i].text !== label(value))) {
        select.replaceChildren(...values.map(value => new Option(label(value), value)));
      }
      const value = available ? entity.state : "";
      if (select.value !== value) select.value = value;
      select.disabled = blocked || !available;
    }

    updateMusic() {
      const states = this._hass?.states || {};
      const lullaby = !!(this.ids.play || this.ids.melody || this.ids.mode);
      const name = modelLabel(this.model || "Ramili", this.ids.name, this.language);
      this.heading.textContent = name + " · " + this.t(this.ids.video_disabled ? "talkBlocked" : lullaby ? "talkMusic" : "talkTitle");
      if (this.hasAttribute("compact")) this.setAttribute("aria-label", this.t("talkTitle") + " · " + name);
      this.musicLabel.textContent = this.t(lullaby ? "lullaby" : "speaker");
      this.music.hidden = !(lullaby || this.ids.volume);
      this.play.hidden = !this.ids.play;
      if (!this.panel.hidden && !this.hasAttribute("compact") && this.ids.play &&
          this.ids.camera && this.allowed(this.ids) && customElements.get("ramili-lullaby-timer")) {
        const key = [this.model, this.ids.camera, this.ids.play].join("/");
        if (this.timerKey !== key) {
          this.timerCard?.remove();
          this.timerCard = document.createElement("ramili-lullaby-timer");
          this.timerCard.setAttribute("inline", "");
          this.timerCard.setConfig({model:this.model, camera:this.ids.camera, entity:this.ids.play});
          this.timerKey = key;
          this.timerCard.onEditingChange = () => this.updateMusic();
          this.timerHost.replaceChildren(this.timerCard);
        }
        this.timerCard.hass = this._hass;
      } else {
        this.timerCard?.remove();
        this.timerCard = this.timerKey = null;
      }
      this.timerHost.hidden = !this.timerCard;
      for (const field of ["melody", "mode", "volume"]) {
        this[field].parentElement.hidden = !this.ids[field];
      }
      const pending = this.pending;
      if (pending && String(states[pending.id]?.state) === pending.expected) {
        clearTimeout(pending.timer);
        this.pending = null;
      }
      const blocked = !!(localCall || this.pending || this.busy || this.pairing || this._hass?.connection?.connected === false);
      const state = states[this.ids.play]?.state;
      const playing = state === "on";
      const melody = states[this.ids.melody];
      this.play.disabled = blocked || !["on", "off"].includes(state) ||
        (!playing && this.timerCard?.configuring);
      this.play.setAttribute("aria-pressed", String(playing));
      this.playLabel.textContent = this.t(playing ? "stopMusic" : "play");
      this.playIcon.setAttribute("icon", playing ? "mdi:stop" : "mdi:play");
      this.playing.hidden = !playing;
      this.playing.textContent = playing && melody?.attributes?.options?.includes(melody.state)
        ? this.t("playing") + " · " + profileLabel(melody.state, this.language) : this.t("lullabyPlaying");
      this.updateChoices(this.melody, melody, blocked);
      this.updateChoices(this.mode, states[this.ids.mode], blocked);
      const volume = states[this.ids.volume];
      const available = Number.isFinite(Number(volume?.state));
      this.volume.disabled = blocked || !available;
      if (!this.adjusting) {
        this.volume.min = volume?.attributes?.min ?? 1;
        this.volume.max = volume?.attributes?.max ?? 10;
        this.volume.step = volume?.attributes?.step ?? 1;
        if (available) this.volume.value = volume.state;
        this.level.value = available ? this.volume.value : "—";
      }
    }

    async setMusic(control, value) {
      if (!Object.hasOwn(domains, control) || this[control].disabled || this.panel.hidden ||
          this.hasAttribute("compact") || document.hidden || !this.isConnected || this.pending || localCall ||
          this.pairing || this.busy || !this.allowed(this.ids)) return;
      const id = this.ids[control];
      const entity = this._hass.states[id];
      if (!id || !entity || entity.state === value) return;
      const domain = domains[control];
      let service, data;
      if (domain === "select") {
        if (!entity.attributes?.options?.includes(value)) return;
        service = "select_option";
        data = { option: value };
      } else if (domain === "number") {
        if (!Number.isFinite(Number(value)) || Number(value) < Number(this.volume.min) ||
            Number(value) > Number(this.volume.max)) return;
        service = "set_value";
        data = { value: Number(value) };
      } else {
        if (value !== "on" && value !== "off") return;
        service = value === "on" ? "turn_on" : "turn_off";
        data = {};
      }
      this.musicError.hidden = true;
      const request = this.pending = { id, expected: value };
      const failed = message => {
        if (this.pending !== request) return;
        clearTimeout(request.timer);
        this.pending = null;
        this.musicError.dataset.i18n = message;
        this.musicError.textContent = this.t(message);
        this.musicError.hidden = false;
        this.updateMusic();
      };
      request.timer = setTimeout(() => failed("notConfirmed"), 8000);
      this.updateMusic();
      try {
        const ids = (await targets(this._hass))[this.model];
        if (this.pending !== request) return;
        if (!this.allowed(ids) || id !== ids[control] || ids.camera !== this.ids.camera ||
            this.panel.hidden || document.hidden || localCall || this.busy || this.pairing) {
          failed("settingsChanged");
          this.refresh();
          return;
        }
        await this._hass.callService(domain, service, data, { entity_id: id });
        this.updateMusic();
      } catch {
        failed("settingFailed");
      }
    }

    reset(message) {
      clearTimeout(this.pending?.timer);
      this.pending = null;
      this.waitingCamera = undefined;
      this.adjusting = false;
      this.ids = {};
      this.paired = undefined;
      this.busy = false;
      this.musicError.hidden = true;
      this.metrics.hidden = true;
      this.delayResult.textContent = "";
      this.stop(message, false);
    }

    setConfig(config) {
      if (!validSlot(config.model)) throw Error(this.t("chooseCamera"));
      if (this.model === config.model && this.configPacket === config.packet_ms && this.expectedCamera === config.camera) return;
      this.reset();
      this.model = config.model;
      this.expectedCamera = config.camera;
      this.configPacket = config.packet_ms;
      const packet = Number(config.packet_ms);
      this.packet = [10, 20, 30].includes(packet) ? packet : 20;
      this.packetSelect.value = String(this.packet);
      this.setExpanded(false);
      this.updateMusic();
      if (this.panel.hidden) this.refresh();
    }

    allowed(ids) {
      return !!(ids?.camera && this._hass?.states?.[ids.camera] &&
        this._hass.connection === this.connection && this.connection?.connected !== false &&
        this.userId && this.userId === this._hass.user?.id &&
        (!this.expectedCamera || this.expectedCamera === ids.camera) &&
        (!this.boundTo || this.boundTo(ids.camera)));
    }

    sameCall() {
      return !!(localCall && localCall.model === this.model && localCall.connection === this.connection &&
        localCall.userId === this.userId && this.ids.camera && localCall.ids.camera === this.ids.camera);
    }

    set hass(hass) {
      const previous = this._hass;
      this._hass = hass;
      const lang = language(hass);
      const languageChanged = this.language !== lang;
      if (languageChanged) this.localize(lang);
      const userChanged = this.userId !== hass?.user?.id || this.admin !== hass?.user?.is_admin;
      this.userId = hass?.user?.id;
      this.admin = hass?.user?.is_admin;
      if (previous?.connection !== hass?.connection || userChanged || (this.ids.camera && !this.allowed(this.ids))) {
        this.reset();
        this.listen();
        this.refresh();
      } else if (this.waitingCamera && hass?.states?.[this.waitingCamera]) {
        this.waitingCamera = undefined;
        this.refresh();
      } else if (languageChanged && this.lastStatus) {
        this.show(...this.lastStatus);
      } else if (languageChanged || Object.keys(domains).some(key => {
        const id = this.ids[key];
        return id && previous?.states?.[id] !== hass?.states?.[id];
      })) {
        this.updateMusic();
      }
    }

    listen() {
      this.connection?.removeEventListener("disconnected", this.offline);
      this.connection?.removeEventListener("ready", this.refresh);
      this.unwatchSource?.();
      this.connection = this.isConnected ? this._hass?.connection : null;
      this.connection?.addEventListener("disconnected", this.offline);
      this.connection?.addEventListener("ready", this.refresh);
      // The panel rebuilds bound controls. Only a standalone card needs its
      // own mapping refresh. Never interrupt a talk or pairing in progress.
      this.unwatchSource = this.connection && !this.expectedCamera && !this.boundTo
        ? watchSource(this.connection, this.refresh) : undefined;
    }

    connectedCallback() {
      if (this.relocating) return;
      this.updateMusic();
      this.listen();
      document.addEventListener("visibilitychange", this.visibility);
      window.addEventListener("pagehide", this.hide);
      window.addEventListener("pageshow", this.refresh);
      window.addEventListener("offline", this.offline);
      window.addEventListener(changed, this.sync);
      this.refresh();
    }

    disconnectedCallback() {
      if (this.relocating) return;
      if (this.restoreOverlay) {
        // Exiting fullscreen removes the maximized PTZ dock. Reattach
        // within this turn only if the same camera and player still exist.
        queueMicrotask(() => {
          if (!this.isConnected) this.restoreOverlay?.();
          if (!this.isConnected) this.detach();
        });
        return;
      }
      this.detach();
    }

    detach() {
      this.reset();
      this.listen();
      document.removeEventListener("visibilitychange", this.visibility);
      window.removeEventListener("pagehide", this.hide);
      window.removeEventListener("pageshow", this.refresh);
      window.removeEventListener("offline", this.offline);
      window.removeEventListener(changed, this.sync);
    }

    notifyOthers() {
      window.dispatchEvent(new CustomEvent(changed, { detail: this }));
    }

    show(action, status, enabled = true) {
      this.lastStatus = [action, status, enabled];
      const label = this.t(action);
      const message = typeof status === "string" ? this.t(status)
        : status.language === this.language ? status.message : this.t("linkFailed");
      const active = this.sameCall();
      this.button.disabled = !enabled;
      this.button.classList.toggle("stop", Boolean(active));
      if (this.hasAttribute("compact")) {
        this.toggleAttribute("calling", Boolean(active));
        const icon = document.createElement("ha-icon");
        icon.setAttribute("icon", active ? "mdi:stop" : "mdi:microphone");
        icon.setAttribute("aria-hidden", "true");
        this.button.replaceChildren(icon);
        this.button.setAttribute("aria-label", label);
        this.button.title = label + " · " + message;
        this.status.textContent = active ? this.t(localCall.call?.live ? "speakNow" : "connecting")
          : action === "speak" && enabled ? "" : label;
      } else {
        this.button.textContent = label;
        this.status.textContent = message;
      }
      this.status.classList.toggle("live", !!this.call?.live);
      this.details.hidden = this.paired !== true;
      this.measureButton.disabled = !!localCall || !enabled || !this.paired || this.busy;
      this.packetSelect.disabled = !!this.call;
      this.region.hidden = !(this.paired === false && this._hass?.user?.is_admin && !this.pairing);
      this.updateMusic();
    }

    async readStatus() {
      if (!this.isConnected || !this.model || !this._hass || document.hidden || this.call || this.pairing) return;
      const revision = ++this.revision;
      this.paired = undefined;
      this.show("speak", "checkingAccess", false);
      try {
        const ids = (await targets(this._hass))[this.model];
        if (this.revision !== revision) return;
        if (ids?.video_disabled) {
          this.reset();
          this.ids = ids;
          this.show("speak", this.admin ? "videoDisabled" : "askVideoAdmin", false);
          return;
        }
        if (!this.allowed(ids)) {
          this.reset("unavailableCamera");
          if (ids?.camera && !this._hass?.states?.[ids.camera]) this.waitingCamera = ids.camera;
          return;
        }
        this.waitingCamera = undefined;
        this.ids = ids;
        if (localCall) {
          if (this.sameCall()) {
            this.show("stop", "localTalk");
          } else {
            this.show("busy", "anotherCamera", false);
          }
          return;
        }
        const getStatus = () => this._hass.callWS({ type: "ramili_talk/status", model: this.model });
        let info = await getStatus();
        if (this.revision !== revision) return;
        // Close only signals the worker. Allow it to release the speaker and
        // restore the previous volume. Never poll an idle or remote session.
        for (const delay of [500, 1000, 1800]) {
          if (!info.busy || performance.now() >= recoveringUntil) break;
          this.busy = true;
          this.show("ending", "restoring", false);
          await wait(delay);
          if (this.revision !== revision) return;
          info = await getStatus();
          if (this.revision !== revision) return;
        }
        this.paired = info.paired === true;
        this.busy = !!info.busy;
        if (info.busy) {
          this.show("refresh", "talkBusy");
        } else if (this.paired) {
          this.show("speak", "instructions");
        } else if (this.hasAttribute("compact")) {
          this.show("setup", "setupHint", false);
          this.region.hidden = true;
        } else if (this._hass.user?.is_admin) {
          this.show("link", "linkHint");
        } else {
          this.show("speak", "askAdmin", false);
        }
      } catch {
        if (this.revision === revision) this.reset("talkOffline");
      }
    }

    async pair() {
      if (!this._hass?.user?.is_admin || this.paired !== false || this.busy || this.pairing ||
          localCall || !this.allowed(this.ids) || document.hidden || this.panel.hidden || !this.isConnected) return;
      const revision = ++this.revision;
      this.pairing = this._hass;
      this.show("cancel", "requestQR");
      const fail = (error, language) => {
        if (revision !== this.revision) return;
        this.stop(error?.code === "pairing_failed" && error.message
          ? { message: error.message, language } : "linkFailed");
      };
      const atEnd = () => this.stop("expired");
      this.limit = setTimeout(atEnd, 95000);
      const poll = async () => {
        if (revision !== this.revision) return;
        const lang = this.language;
        try {
          const result = await this._hass.callWS({ type: "ramili_talk/poll", language: lang });
          if (revision !== this.revision) return;
          if (!result.paired) {
            this.pollTimer = setTimeout(poll, 2000);
            return;
          }
          this.pairing = false;
          this.stop();
          this.notifyOthers();
        } catch (error) {
          fail(error, lang);
        }
      };
      const lang = this.language;
      try {
        const result = await this._hass.callWS({ type: "ramili_talk/qr", region: this.region.value, language: lang });
        if (revision !== this.revision) return;
        this.qr.src = "data:image/png;base64," + result.image;
        this.qr.hidden = false;
        this.show("cancel", "scanQR");
        this.pollTimer = setTimeout(poll, 2000);
      } catch (error) {
        fail(error, lang);
      }
    }

    async confirmTarget(call) {
      if (this.call !== call) return false;
      const current = (await targets(call.hass))[call.model];
      if (this.call !== call) return false;
      if (!this.isConnected || document.hidden || this.panel.hidden || !this.allowed(current) ||
          current.camera !== call.camera) {
        this.reset("accessChanged");
        return false;
      }
      return true;
    }

    async start(event, test = false) {
      const button = test ? this.measureButton : this.button;
      if (!event?.isTrusted || event.currentTarget !== button || button.disabled ||
          localCall || this.call || this.pairing || this.busy || !this.paired || !this.allowed(this.ids) ||
          this.panel.hidden || document.hidden || !this.isConnected) return;
      if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
        this.stop("https");
        return;
      }
      ++this.revision;
      const call = this.call = { hass: this._hass, model: this.model, camera: this.ids.camera };
      localCall = this;
      this.notifyOthers();
      this.metrics.hidden = true;
      this.show("stop", "checkingAccess");
      this.limit = setTimeout(() => this.stop("micAccessFailed"), 15000);
      try {
        if (!await this.confirmTarget(call)) return;
        this.show("stop", "micAccess");
        if (test) {
          this.delayResult.textContent = "";
          call.test = createDelayTest();
        }
        const microphone = await navigator.mediaDevices.getUserMedia({ audio: {
          channelCount: { ideal: 1 }, latency: { ideal: 0.01 },
          echoCancellation: !test, noiseSuppression: false, autoGainControl: false
        }, video: false });
        // In test mode only the generated tones are attached to WebRTC.
        // The microphone is connected solely to the local analyser.
        const stream = test ? call.test.stream : microphone;
        const [track] = stream.getAudioTracks();
        if (track) track.enabled = false;
        const micTrack = microphone.getAudioTracks()[0];
        if (this.call !== call || !track || !micTrack || document.hidden) {
          stopTracks(microphone);
          if (this.call === call) this.stop("micUnavailable");
          return;
        }
        clearTimeout(this.limit);
        call.microphone = microphone;
        call.stream = stream;
        track.onended = () => { if (this.call === call) this.stop("micOff"); };
        micTrack.onended = track.onended;
        this.limit = setTimeout(() => this.stop("cameraTimeout"), 32000);
        this.show("stop", "connectingCamera");
        try {
          await this.connect(call, track, false);
        } catch (error) {
          if (this.call !== call) return;
          if (call.opening || !again.has(error.code)) throw error;
          this.show("stop", "retryCamera");
          await this.releasePeer(call);
          for (const delay of [350, 400, 600, 800]) {
            if (this.call !== call) return;
            await wait(delay);
            if (this.call !== call) return;
            const info = await call.hass.callWS({ type: "ramili_talk/status", model: call.model });
            if (this.call !== call) return;
            if (!info.paired) throw failure("pair_first");
            if (!info.busy) {
              if (document.hidden || track.readyState !== "live") throw failure("mic");
              return await this.connect(call, track, true);
            }
          }
          throw failure("busy");
        }
      } catch (error) {
        if (this.call !== call) return;
        const messages = {
          direct: "directFailed",
          busy: "waitForCall",
          mic: "micFailed",
          speaker: "speakerFailed",
          camera_offline: "noAnswer",
          camera_closed: "cameraClosed",
          timeout: "callTimeout",
          authentication: "authFailed",
          pair_first: "linkFirst"
        };
        const status = error.name === "NotAllowedError" ? "micPermission"
          : error.message === "codec" ? "codecs"
          : Object.hasOwn(messages, error.code) ? messages[error.code] : "connectionFailed";
        this.stop(status);
      }
    }

    async connect(call, track, withVideo) {
      call.withVideo = withVideo;
      const pc = call.pc = new RTCPeerConnection({ iceServers: [] });
      pc.ontrack = event => { event.track.enabled = false; };
      if (withVideo) {
        const video = pc.addTransceiver("video", { direction: "recvonly" });
        chooseCodec(video, "video", "video/h264");
      }
      const audio = pc.addTransceiver(track, { direction: "sendrecv", streams: [call.stream] });
      chooseCodec(audio, "audio", "audio/pcmu");
      await pc.setLocalDescription(await pc.createOffer());
      // A disabled audio track can still send silence while HA opens the speaker.
      // Keep the negotiated SSRC but detach the source before applying the answer.
      await audio.sender.replaceTrack(null);
      await gather(pc);
      if (!await this.confirmTarget(call)) return;
      const sdp = localSDP(pc.localDescription.sdp);
      if (new TextEncoder().encode(sdp).length > 60000) throw Error("sdp");
      const result = await call.hass.callWS({ type: "ramili_talk/open", model: call.model, camera: call.camera, sdp });
      call.session = result.session;
      if (this.call !== call) {
        await this.closeSession(call);
        return;
      }
      this.notifyOthers();
      try {
        if (!withVideo && /^m=video /m.test(result.sdp)) throw failure("profile");
        await pc.setRemoteDescription({ type: "answer", sdp: audioTiming(result.sdp, this.packet) });
        if (this.call !== call) return;
        for (const candidate of result.candidates || []) {
          if (this.call !== call) return;
          await pc.addIceCandidate({ candidate, sdpMLineIndex: 0 });
        }
        await pc.addIceCandidate(null);
      } catch {
        throw failure("profile");
      }
      if (this.call !== call) return;
      await this.waitForConnection(call, pc, withVideo ? 8000 : 3500);
      if (this.call !== call) return;
      call.opening = true;
      const monitor = () => {
        if (this.call !== call || call.pc !== pc) return;
        const states = [pc.connectionState, pc.iceConnectionState];
        if (states.some(state => failed.includes(state) || state === "disconnected")) {
          this.stop("disconnected");
        }
      };
      pc.onconnectionstatechange = pc.oniceconnectionstatechange = monitor;
      if (!["sendonly", "sendrecv"].includes(audio.currentDirection)) throw failure("speaker");
      if (!await this.confirmTarget(call)) return;
      const reply = await call.hass.callWS({ type: "ramili_talk/speaker", session: call.session });
      if (this.call !== call) return;
      if (!reply.ok || document.hidden || pc.connectionState !== "connected") throw failure("speaker");
      await audio.sender.replaceTrack(track);
      if (this.call !== call) return;
      if (document.hidden || !this.isConnected || !this.allowed(this.ids) || track.readyState !== "live") throw failure("mic");
      track.enabled = true;
      clearTimeout(this.limit);
      this.limit = setTimeout(() => this.stop(), 25000);
      this.show("stop", "checkingAudio");
      for (let sample = 0; sample < 10; sample++) {
        await wait(sample ? 100 : 60);
        if (this.call !== call) return;
        const stats = await this.measure(call, pc);
        if (this.call !== call) return;
        if (!track.muted && stats !== null) {
          call.live = true;
          call.warmup = setTimeout(() => this.measure(call, pc), 350);
          call.sampleTimer = setInterval(() => this.measure(call, pc), 1000);
          if (call.test) {
            this.show("stop", "measuring");
            const result = await call.test.run(call.microphone);
            if (this.call !== call) return;
            this.lastDelay = result;
            this.renderDelay();
            this.stop();
          } else {
            this.show("stop", "live");
          }
          return;
        }
      }
      throw failure("mic");
    }

    waitForConnection(call, pc, timeout) {
      return new Promise((resolve, reject) => {
        const finish = error => {
          clearTimeout(timer);
          call.cancelWait = null;
          pc.onconnectionstatechange = pc.oniceconnectionstatechange = null;
          if (error) reject(error);
          else resolve();
        };
        const check = () => {
          if (this.call !== call || call.pc !== pc) return finish(failure("cancelled"));
          if (failed.includes(pc.connectionState) || failed.includes(pc.iceConnectionState)) {
            return finish(failure("direct"));
          }
          // ICE disconnected can recover during startup.
          if (pc.connectionState === "connected") finish();
        };
        const timer = setTimeout(() => finish(failure("direct")), timeout);
        call.cancelWait = () => finish(failure("cancelled"));
        pc.onconnectionstatechange = pc.oniceconnectionstatechange = check;
        check();
      });
    }

    async measure(call, pc) {
      if (typeof pc.getStats !== "function") return undefined;
      try {
        const metrics = audioStats(await pc.getStats(), call);
        if (metrics && this.call === call && call.pc === pc) {
          this.lastStats = metrics;
          this.renderStats();
          this.metrics.hidden = false;
        }
        return metrics;
      } catch {
        // A WebView without statistics can still send audio.
        return undefined;
      }
    }

    async releasePeer(call) {
      if (!call) return;
      clearTimeout(call.warmup);
      clearInterval(call.sampleTimer);
      call.cancelWait?.();
      const pc = call.pc;
      call.pc = null;
      if (pc) {
        pc.onconnectionstatechange = pc.oniceconnectionstatechange = null;
        pc.close();
      }
      await this.closeSession(call);
    }

    async closeSession(call) {
      if (!call.session) return;
      const session = call.session;
      call.session = null;
      recoveringUntil = performance.now() + 4000;
      try {
        await call.hass.callWS({ type: "ramili_talk/close", session });
      } catch {
        // The server also releases the session on WebSocket disconnect and expiry.
      }
      this.notifyOthers();
    }

    stop(error, refresh = true) {
      ++this.revision;
      clearTimeout(this.limit);
      clearTimeout(this.pollTimer);
      if (this.pairing) this.pairing.callWS({ type: "ramili_talk/cancel" }).catch(() => {});
      this.pairing = false;
      this.qr.hidden = true;
      this.qr.removeAttribute("src");
      const call = this.call;
      this.call = null;
      if (localCall === this) {
        localCall = undefined;
        this.notifyOthers();
      }
      stopTracks(call?.microphone);
      call?.test?.close();
      this.releasePeer(call);
      const retry = !!(call && error && this.paired && this._hass?.connection?.connected !== false);
      if (!retry) this.paired = undefined;
      this.show(error ? (retry ? "retry" : "refresh") : "speak", error || "checking", !!error);
      if (refresh && !error && this.isConnected && !document.hidden) this.refresh();
    }
  }

  class RamiliEditor extends HTMLElement {
    paint() {
      if (!this.select) return;
      const keys = new Set(this.keys || []);
      if (validSlot(this.config?.model)) keys.add(this.config.model);
      this.querySelector("span").textContent = text("camera", this.language ?? appLanguage());
      this.select.replaceChildren(...[...keys].map(slot => new Option(modelLabel(slot, this.rows?.[slot]?.name, this.language), slot)));
      this.select.value = this.config.model;
    }
    set hass(ha) {
      const lang = language(ha);
      const changed = this.language !== lang;
      this.language = lang;
      if (this.conn === ha?.connection && this.user === ha?.user?.id) {
        if (changed) this.paint();
        return;
      }
      this.conn = ha?.connection;
      this.user = ha?.user?.id;
      this.keys = [];
      this.rows = {};
      this.paint();
      const seq = this.seq = (this.seq || 0) + 1;
      targets(ha).then(rows => {
        if (seq !== this.seq) return;
        this.rows = rows;
        this.keys = Object.keys(rows);
        this.paint();
      }).catch(() => {});
    }
    setConfig(config) {
      this.config = config;
      if (!this.select) {
        this.innerHTML = '<label><span></span> <select></select></label>';
        this.select = this.querySelector("select");
        this.paint();
        this.select.onchange = () => this.dispatchEvent(new CustomEvent("config-changed", {
          detail: { config: { ...this.config, model: this.select.value } }, bubbles: true, composed: true
        }));
      }
      this.paint();
    }
  }

  customElements.define(TAG + "-editor", RamiliEditor);
  customElements.define(TAG, RamiliTalkbackCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: TAG,
    get name() { return text("title", appLanguage()); },
    get description() { return text("description", appLanguage()); }
  });

  // The PiP module and the dashboard can finish loading in either order.
  // Hand off one short-lived request, bound to this viewer and HA login.
  const pipRequest = Symbol.for("ramili.android.pip.request");
  const videoGuard = Symbol.for("ramili.video.guard");
  const videoStatus = Symbol.for("ramili.video.status");
  function armPip(slot, id, user, connection, event) {
    const lifecycle = new AbortController();
    const options = {capture:true, signal:lifecycle.signal};
    const expires = Date.now() + 12000;
    const request = window[pipRequest] = {
      slot, id, user, connection, expires, path:new URL(location.href).pathname,
      signal:lifecycle.signal,
      cancel() {
        if (window[pipRequest] === request) delete window[pipRequest];
        clearTimeout(timeout);
        lifecycle.abort();
      }
    };
    const timeout = setTimeout(request.cancel, 12000);
    // Revalidate a pending PiP launch if ONVIF reconnects while the native
    // player is loading. Do not leave HA on behalf of an obsolete camera.
    const unwatch = watchSource(connection, async () => {
      const hass = document.querySelector("home-assistant")?.hass;
      if (hass?.connection !== connection || hass.user?.id !== user) return request.cancel();
      try {
        if ((await targets(hass))[slot]?.camera !== id) request.cancel();
      } catch { request.cancel(); }
    });
    lifecycle.signal.addEventListener("abort", unwatch, {once:true});
    for (const name of ["pagehide","pointerdown","keydown"]) window.addEventListener(name, request.cancel, options);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) request.cancel();
    }, options);
    window.addEventListener("hass-more-info", e => {
      if (e !== event) request.cancel();
    }, options);
  }

  // Resolve the slot under the signed-in user's HA permissions, including on a cold start.
  let opening;
  function openFromNotification() {
    const url = new URL(location.href);
    const values = url.searchParams.getAll("ramili-view");
    const previous = window[pipRequest];
    if (previous && (values.length || previous.path !== url.pathname)) previous.cancel();
    if (values.length !== 1 || !validSlot(values[0])) {
      opening = undefined;
      return;
    }
    if (opening?.url === url.href) return;
    const markers = url.searchParams.getAll("ramili-pip");
    const wantsPip = markers.length === 1 && markers[0] === "1" && /Android/i.test(navigator.userAgent);
    const pending = opening = { url: url.href };
    const current = () => opening === pending && location.href === pending.url;
    const finish = () => {
      if (!current()) return;
      // Preserve HA's history state and the dashboard's other parameters.
      // Consume before dispatch so closing the dialog cannot reopen it.
      url.searchParams.delete("ramili-view");
      url.searchParams.delete("ramili-pip");
      history.replaceState(history.state, "", url);
      opening = undefined;
    };
    (async () => {
      const deadline = Date.now() + 30000;
      let nextLookup = 0, camera, connection, account, warned, unavailableSince;
      const notice = key => {
        const app = document.querySelector("home-assistant");
        if (!current() || document.hidden || !app || app.hass?.user?.id !== account ||
            app.hass?.connection !== connection) return;
        app.dispatchEvent(new CustomEvent("hass-notification", {
          bubbles:true, composed:true, detail:{message:text(key,language(app.hass))}
        }));
      };
      while (current() && Date.now() < deadline) {
        const app = document.querySelector("home-assistant");
        const main = app?.shadowRoot?.querySelector("home-assistant-main");
        const hass = app?.hass;
        if (main && hass?.user && hass.connection?.connected !== false &&
            hass.connection && hass.states && !document.hidden) {
          if (connection !== hass.connection || account !== hass.user.id) {
            connection = hass.connection;
            account = hass.user.id;
            camera = undefined;
            warned = false;
            unavailableSince = null;
            nextLookup = 0;
          }
          if (!camera && Date.now() >= nextLookup) {
            nextLookup = Date.now() + 1500;
            try {
              const target = (await targets(hass))[values[0]];
              if (target?.video_disabled && app.hass?.user?.id === account && app.hass?.connection === connection) {
                notice(hass.user.is_admin ? "videoDisabled" : "askVideoAdmin");
                finish();
                return;
              }
              camera = target?.camera;
            } catch {
              // On startup the integration can register after the frontend.
            }
            continue;
          }
          // HA restores old entity IDs before the integration is loaded. A
          // state object alone is not a live binding. Resolve the logical
          // slot again on the existing bounded cold-start retry schedule.
          if (camera && !videoReady(hass.states[camera])) {
            // A cold-start restored state alone is not a confirmed outage.
            unavailableSince ??= Date.now();
            if (!warned && Date.now() - unavailableSince >= 1500 &&
                ["off","unavailable"].includes(hass.states[camera]?.state)) {
              warned = true;
              notice("waitingVideo");
            }
            camera = undefined;
          }
          if (camera) {
            finish();
            const event = new CustomEvent("hass-more-info", {
              bubbles: true, composed: true, detail: { entityId: camera, large: true }
            });
            if (wantsPip && !localCall) armPip(values[0], camera, account, connection, event);
            main.dispatchEvent(event);
            // HA may reuse the already open dialog without a new stream event.
            if (window[pipRequest]) window.dispatchEvent(new CustomEvent("ramili-notification-pip"));
            return;
          }
        }
        await wait(150);
      }
      notice("noVideo");
      finish();
    })();
  }
  for (const event of ["location-changed", "popstate", "pageshow"]) {
    window.addEventListener(event, openFromNotification);
  }
  openFromNotification();

  // The native camera control is lazy-loaded. Attach on its Lit lifecycle
  // and also cover dialogs opened from a notification before this module loaded.
  const bound = new WeakSet();
  let closeCurrent;

  function bindCamera(host) {
    if (!host || bound.has(host)) return;
    bound.add(host);
    let panel, player, layoutFrame, changes, resize, controller, view;
    let observed = [], shifted;
    const currentHass = () => host.hass ?? host.getRootNode()?.host?.hass ??
      document.querySelector("home-assistant")?.hass;
    const currentPlayer = () => host.shadowRoot?.querySelector("ha-camera-player");
    const sameView = camera => host.isConnected && !!view && view.camera === camera &&
      host.stateObj?.entity_id === camera && view.player === currentPlayer() &&
      view.connection === currentHass()?.connection && view.user === currentHass()?.user?.id &&
      view.admin === currentHass()?.user?.is_admin;

    function reload() {
      if (view && sameView(view.camera)) view.check();
      else render();
    }

    function movePad(node, x = 0, y = 0) {
      if (shifted && shifted !== node) shifted.style.removeProperty("translate");
      shifted = node;
      if (node) node.style.translate = x + "px " + y + "px";
    }

    function removeTalk() {
      cancelAnimationFrame(layoutFrame);
      changes?.disconnect();
      resize?.disconnect();
      observed = [];
      movePad(null);
      controller?.abort();
      if (panel) {
        panel.restoreOverlay = null;
        panel.remove();
      }
      panel = player = undefined;
    }

    function remove() {
      view?.connection.removeEventListener("ready", reload);
      window.removeEventListener("ramili-video-guard-ready", guardPlayer);
      view?.unwatchSource?.();
      view?.stopGuard?.();
      view = undefined;
      if (closeCurrent === remove) closeCurrent = undefined;
      removeTalk();
    }

    // Keep the guard on the actual fullscreen element, including on desktop
    // where the Companion PiP module does not run. Never trust a retained
    // native "Live" badge after a lost stream or a switch of ONVIF profile.
    function guardPlayer() {
      const api = window[videoGuard], request = view;
      if (!api || !request?.model || !sameView(request.camera)) return;
      const {player:hostPlayer, camera, model:slot} = request;
      const frame = hostPlayer.shadowRoot?.querySelector(".player");
      if (!frame || (request.guarded === frame && frame[videoStatus]?.slot === slot)) return;
      request.stopGuard?.();
      request.guarded = frame;
      const state = frame[videoStatus] = {camera, slot, status:"checking"};
      const style = document.createElement("style");
      style.textContent = `
        .player[data-ramili-blocked] > .overlay {z-index:31;pointer-events:none}
        .player[data-ramili-blocked] > .overlay > .row:first-child,
        .player[data-ramili-blocked] > .overlay > .row:last-child > .group:last-child {
          visibility:hidden!important
        }
        .player[data-ramili-blocked] > .overlay > .row:last-child > .group:first-child > .control:not(.pinned) {
          opacity:1;pointer-events:auto
        }
        .player[data-ramili-blocked] > .overlay .control.pinned {visibility:hidden}
      `;
      hostPlayer.shadowRoot.append(style);
      function onChange(status) {
        if (frame[videoStatus] !== state) return;
        state.status = status;
        frame.toggleAttribute("data-ramili-blocked", status !== "live");
        // A native video-only PiP or iPhone fullscreen surface sits above
        // HTML. Leave only this player's surface when evidence of life ends.
        if (status !== "live") {
          const video = frame.querySelector("ha-camera-stream")?.videoElement ?? hostPlayer._video;
          if (video && video.getRootNode?.()?.pictureInPictureElement === video)
            document.exitPictureInPicture?.().catch(() => {});
          try {
            if (video?.webkitDisplayingFullscreen) video.webkitExitFullscreen?.();
            if (video?.webkitPresentationMode === "picture-in-picture") video.webkitSetPresentationMode?.("inline");
          } catch { /* The app may have already left the native surface. */ }
        }
        schedule();
      }
      onChange("checking");
      // One media-only reconnect when HA has new segments but the local
      // player never resumed. Preserve the frame, fullscreen and controls.
      function retry() {
        if (!sameView(camera) || view.model !== slot || !frame.isConnected ||
            localCall || hostPlayer.microphoneTrack || hostPlayer._status?.inApp) return;
        const stream = frame.querySelector("ha-camera-stream");
        if (!stream || stream.stateObj?.entity_id !== camera) return;
        const parent = stream.parentNode, next = stream.nextSibling;
        stream.remove();
        parent.insertBefore(stream, next);
      }
      const stop = api.attach({host:hostPlayer, container:frame, camera, slot, getHass:currentHass, onChange, retry});
      request.stopGuard = () => {
        if (frame[videoStatus] === state) {
          delete frame[videoStatus];
          frame.removeAttribute("data-ramili-blocked");
        }
        style.remove();
        stop();
      };
    }

    function schedule() {
      cancelAnimationFrame(layoutFrame);
      layoutFrame = requestAnimationFrame(place);
    }

    function place() {
      if (!panel || !host.isConnected || !player?.isConnected) return;
      if (!sameView(view?.camera) || view.model !== panel.model) return remove();
      const frame = player.shadowRoot?.querySelector(".player");
      if (!frame) {
        if (player.shadowRoot) changes.observe(player.shadowRoot, { childList: true });
        return;
      }
      guardPlayer();
      const full = frame.matches(":fullscreen") || frame.classList.contains("fullscreen");
      const floating = frame.querySelector("ramili-ptz-dock[floating]");
      const dock = full ? frame.querySelector("ramili-ptz-dock[maximized]")
        : host.shadowRoot.querySelector("ramili-ptz-dock:not([parked])");
      const disk = dock?.shadowRoot?.getElementById("disk");
      // Share the existing PTZ space without changing the height of the player.
      let target = frame;
      const pad = frame.hasAttribute("data-ramili-blocked") ? null :
        floating?.offsetWidth ? floating : disk?.offsetWidth ? disk : null;
      panel.toggleAttribute("under", !!pad);
      if (pad === floating && pad) {
        const height = frame.clientHeight;
        const size = pad.offsetHeight;
        // On very short screens clear the bottom-right fullscreen button.
        const left = height < size + 136 ? 58 : 0;
        const top = pad.offsetTop + size / 2 + 10;
        const mic = Math.min(top, height - (left ? 60 : 112));
        movePad(pad, -left, mic - top);
        panel.style.right = frame.clientWidth - pad.offsetLeft - pad.offsetWidth / 2 - 26 + left + "px";
        panel.style.top = mic + 26 + "px";
      } else if (pad) {
        target = dock.shadowRoot;
        const mic = dock.clientHeight - 60;
        movePad(pad, 0, mic - 10 - pad.offsetTop - pad.offsetHeight);
        panel.style.right = "calc(50% - 26px)";
        panel.style.top = mic + 26 + "px";
      } else {
        movePad(null);
        panel.style.removeProperty("right");
        panel.style.removeProperty("top");
      }
      if (panel.parentNode !== target) {
        panel.relocating = panel.isConnected;
        try { target.appendChild(panel); }
        finally { panel.relocating = false; }
      }
      // Only observe the active player and its dock. The DOM changes on
      // rotation and when HA promotes the player to fullscreen.
      changes.disconnect();
      changes.observe(host.shadowRoot, { childList: true });
      changes.observe(player.shadowRoot, { childList: true });
      changes.observe(frame, { childList: true, attributes: true, attributeFilter: ["class"] });
      for (const control of [dock, floating]) {
        if (control) changes.observe(control, { attributes: true, attributeFilter: ["parked","folded","style"] });
      }
      const next = [frame, dock, floating].filter(Boolean);
      for (const old of observed) if (!next.includes(old)) resize.unobserve(old);
      for (const el of next) if (!observed.includes(el)) resize.observe(el);
      observed = next;
    }

    function render() {
      const camera = host.stateObj?.entity_id;
      const nextPlayer = currentPlayer();
      const hass = currentHass();
      if (!host.isConnected || !nextPlayer || !hass?.connection || !hass.user?.id ||
          !camera?.startsWith("camera.")) return remove();
      if (!hass.states?.[camera]) {
        if (sameView(camera)) return removeTalk();
        return remove();
      }
      if (!sameView(camera)) {
        remove();
        const request = view = { camera, player: nextPlayer, connection: hass.connection,
          user: hass.user.id, admin: hass.user.is_admin };
        closeCurrent = remove;
        hass.connection.addEventListener("ready", reload);
        window.addEventListener("ramili-video-guard-ready", guardPlayer);
        // A native dialog stays tied to its own camera. Drop stale overlays
        // without tearing down a healthy call on an unrelated camera.
        let revision = 0;
        const check = request.check = async () => {
          const id = ++revision;
          const entries = await targets(currentHass()).catch(() => ({}));
          if (request !== view || id !== revision || !sameView(camera)) return;
          const model = Object.keys(entries).find(key => entries[key].camera === camera);
          if (request.model === model) return;
          // Keep the warning on the old dialog while the slot points to
          // another camera. Do not leave its old talk button operational.
          if (request.model) removeTalk();
          request.model = model;
          render();
        };
        request.unwatchSource = watchSource(hass.connection, check);
        check();
        return;
      }
      const model = view.model;
      if (!model) return;
      guardPlayer();
      if (!panel) {
        player = nextPlayer;
        panel = document.createElement(TAG);
        panel.boundTo = id => sameView(id) && view.model === model;
        panel.restoreOverlay = place;
        panel.setAttribute("compact", "");
        panel.setConfig({ model });
        controller = new AbortController();
        const options = { signal: controller.signal };
        changes = new MutationObserver(schedule);
        resize = new ResizeObserver(schedule);
        resize.observe(player);
        window.addEventListener("resize", schedule, options);
        document.addEventListener("fullscreenchange", schedule, options);
        document.addEventListener("webkitfullscreenchange", schedule, options);
        player.updateComplete?.then(schedule);
      }
      panel.hass = hass;
      schedule();
    }

    host.addController?.({ hostUpdated: render, hostDisconnected: remove });
    if (host.isConnected) render();
  }

  for (const name of ["camera-aspect-ratio-changed", "camera-controls-height-changed", "camera-stream-status-changed"]) {
    window.addEventListener(name, event => {
      const host = event.composedPath().find(node => node.localName === "more-info-camera");
      if (host) bindCamera(host);
    }, true);
  }
  window.addEventListener("dialog-closed", event => {
    if (event.detail?.dialog === "ha-more-info-dialog") closeCurrent?.();
  }, true);
  customElements.whenDefined("more-info-camera").then(Camera => {
    Camera?.addInitializer?.(bindCamera);
    // Cover a dialog already open when this resource finished loading.
    function findOpenDialog(root) {
      for (const element of root.querySelectorAll("home-assistant, home-assistant-main, ha-more-info-dialog, ha-dialog, more-info-camera")) {
        if (element.localName === "more-info-camera") bindCamera(element);
        else if (element.shadowRoot) findOpenDialog(element.shadowRoot);
      }
    }
    findOpenDialog(document);
  });
})();

