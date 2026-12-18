/**
 * Lehrling voice client (Dev B).
 *
 * OrderDesk lesson mode:
 *   <script src="/static/voice.js" data-mode="lesson"></script>
 *
 * Coach mode:
 *   <script src="/static/voice.js" data-mode="coach"></script>
 */
(function () {
  const script = document.currentScript;
  const mode = (script && script.dataset.mode) || "coach";

  const state = {
    status: "idle", // listening | thinking | speaking | idle
    ws: null,
    audioCtx: null,
    worklet: null,
    mediaStream: null,
    ptt: false,
    playTime: 0,
    lessonChunks: [],
    fallback: false,
    recognition: null,
  };

  function setStatus(s) {
    state.status = s;
    document.querySelectorAll("[data-voice-status]").forEach((el) => {
      el.textContent = s;
      el.dataset.voiceStatus = s;
    });
    window.dispatchEvent(new CustomEvent("lehrling:voice-status", { detail: { status: s, mode } }));
  }

  function isTypingTarget(el) {
    if (!el) return false;
    const tag = (el.tagName || "").toLowerCase();
    return tag === "input" || tag === "select" || tag === "textarea" || el.isContentEditable;
  }

  function b64FromBuf(buf) {
    const bytes = new Uint8Array(buf);
    let s = "";
    for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
    return btoa(s);
  }

  function pcm16ToWav(int16Arr, sampleRate) {
    const dataSize = int16Arr.length * 2;
    const buf = new ArrayBuffer(44 + dataSize);
    const view = new DataView(buf);
    const writeStr = (o, str) => {
      for (let i = 0; i < str.length; i++) view.setUint8(o + i, str.charCodeAt(i));
    };
    writeStr(0, "RIFF");
    view.setUint32(4, 36 + dataSize, true);
    writeStr(8, "WAVE");
    writeStr(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeStr(36, "data");
    view.setUint32(40, dataSize, true);
    let off = 44;
    for (let i = 0; i < int16Arr.length; i++, off += 2) view.setInt16(off, int16Arr[i], true);
    return new Blob([buf], { type: "audio/wav" });
  }

  async function ensureAudio() {
    if (state.audioCtx) return;
    state.audioCtx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 24000 });
    await state.audioCtx.audioWorklet.addModule("/static/pcm-worklet.js");
    state.mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const src = state.audioCtx.createMediaStreamSource(state.mediaStream);
    state.worklet = new AudioWorkletNode(state.audioCtx, "pcm-capture");
    state.worklet.port.onmessage = (ev) => onPcm(ev.data);
    src.connect(state.worklet);
    // Do not connect worklet to destination (avoid mic monitor)
  }

  function onPcm(arrayBuffer) {
    if (!state.ptt) return;
    if (mode === "lesson") {
      state.lessonChunks.push(new Int16Array(arrayBuffer.slice(0)));
      return;
    }
    if (state.ws && state.ws.readyState === 1) {
      state.ws.send(JSON.stringify({ type: "audio", pcm16: b64FromBuf(arrayBuffer) }));
    }
  }

  function enqueuePcmPlayback(b64) {
    if (!state.audioCtx) return;
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const samples = new Int16Array(bytes.buffer);
    const f32 = new Float32Array(samples.length);
    for (let i = 0; i < samples.length; i++) f32[i] = samples[i] / 0x8000;
    const buf = state.audioCtx.createBuffer(1, f32.length, 24000);
    buf.copyToChannel(f32, 0);
    const src = state.audioCtx.createBufferSource();
    src.buffer = buf;
    src.connect(state.audioCtx.destination);
    const now = state.audioCtx.currentTime;
    const startAt = Math.max(now + 0.02, state.playTime || now);
    src.start(startAt);
    state.playTime = startAt + buf.duration;
    setStatus("speaking");
    src.onended = () => {
      if (state.audioCtx && state.audioCtx.currentTime >= state.playTime - 0.05) setStatus("idle");
    };
  }

  async function connectWs() {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    state.ws = new WebSocket(`${proto}://${location.host}/ws/voice`);
    state.ws.onmessage = (ev) => {
      let msg;
      try {
        msg = JSON.parse(ev.data);
      } catch {
        return;
      }
      if (msg.type === "audio" && msg.pcm16) enqueuePcmPlayback(msg.pcm16);
      if (msg.type === "agent_text") {
        window.dispatchEvent(new CustomEvent("lehrling:agent-text", { detail: msg }));
      }
      if (msg.type === "tool") {
        window.dispatchEvent(new CustomEvent("lehrling:tool", { detail: msg }));
      }
      if (msg.type === "error") {
        console.warn("voice error", msg.text);
        maybeFallback(msg.text);
      }
      if (msg.type === "status") {
        if (msg.speaking) setStatus("speaking");
      }
    };
    state.ws.onclose = () => {
      window.dispatchEvent(new CustomEvent("lehrling:voice-session", { detail: { session: "disconnected" } }));
    };
    await new Promise((resolve, reject) => {
      state.ws.onopen = resolve;
      state.ws.onerror = reject;
    });
    state.ws.send(JSON.stringify({ type: "start" }));
    window.dispatchEvent(new CustomEvent("lehrling:voice-session", { detail: { session: "connected" } }));
  }

  function maybeFallback(reason) {
    if (mode !== "coach" || state.fallback) return;
    state.fallback = true;
    setStatus("idle");
    console.warn("switching to Web Speech fallback", reason || "");
    window.dispatchEvent(new CustomEvent("lehrling:voice-fallback", { detail: { reason } }));
  }

  async function startVoice() {
    await ensureAudio();
    if (mode === "coach" && !state.fallback) {
      try {
        await connectWs();
      } catch (e) {
        maybeFallback(String(e));
      }
    }
    setStatus("idle");
  }

  async function pttDown() {
    if (isTypingTarget(document.activeElement)) return;
    state.ptt = true;
    state.lessonChunks = [];
    setStatus("listening");
    if (state.worklet) state.worklet.port.postMessage("arm");
    if (mode === "coach" && state.ws && state.ws.readyState === 1) {
      state.ws.send(JSON.stringify({ type: "ptt_down" }));
    }
    if (mode === "coach" && state.fallback) startWebSpeech();
  }

  async function pttUp() {
    if (!state.ptt) return;
    state.ptt = false;
    if (state.worklet) state.worklet.port.postMessage("disarm");
    setStatus("thinking");
    if (mode === "lesson") {
      await uploadLessonWav();
      setStatus("idle");
      return;
    }
    if (state.fallback) {
      // web speech handles result async
      return;
    }
    if (state.ws && state.ws.readyState === 1) {
      state.ws.send(JSON.stringify({ type: "ptt_up" }));
    }
  }

  async function uploadLessonWav() {
    if (!state.lessonChunks.length) return;
    let total = 0;
    state.lessonChunks.forEach((c) => (total += c.length));
    const merged = new Int16Array(total);
    let o = 0;
    state.lessonChunks.forEach((c) => {
      merged.set(c, o);
      o += c.length;
    });
    const wav = pcm16ToWav(merged, 24000);
    const fd = new FormData();
    fd.append("file", wav, "lesson.wav");
    try {
      const resp = await fetch("/api/voice/transcribe", { method: "POST", body: fd });
      const data = await resp.json();
      window.dispatchEvent(new CustomEvent("lehrling:lesson-say", { detail: data }));
    } catch (e) {
      console.warn("lesson transcribe failed", e);
    }
  }

  function startWebSpeech() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return;
    const rec = new SR();
    rec.lang = "en-US";
    rec.interimResults = false;
    rec.onresult = async (ev) => {
      const text = ev.results[0][0].transcript;
      setStatus("thinking");
      try {
        const resp = await fetch("/api/voice/fallback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text }),
        });
        const data = await resp.json();
        const say = data.say || "";
        window.dispatchEvent(new CustomEvent("lehrling:tool", { detail: data }));
        if (say) await speakSay(say);
      } catch (e) {
        console.warn(e);
      }
      setStatus("idle");
    };
    rec.onerror = () => setStatus("idle");
    state.recognition = rec;
    rec.start();
  }

  async function speakSay(text) {
    try {
      const resp = await fetch("/api/voice/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (!resp.ok) throw new Error("tts failed");
      const buf = await resp.arrayBuffer();
      const ctx = state.audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      state.audioCtx = ctx;
      const audioBuf = await ctx.decodeAudioData(buf.slice(0));
      const src = ctx.createBufferSource();
      src.buffer = audioBuf;
      src.connect(ctx.destination);
      setStatus("speaking");
      src.start();
      await new Promise((r) => (src.onended = r));
    } catch {
      if (window.speechSynthesis) {
        const u = new SpeechSynthesisUtterance(text);
        setStatus("speaking");
        window.speechSynthesis.speak(u);
      }
    }
  }

  function onKeyDown(ev) {
    if (ev.code !== "Space" && ev.key !== " ") return;
    if (isTypingTarget(document.activeElement)) return;
    if (ev.repeat) return;
    ev.preventDefault();
    pttDown();
  }
  function onKeyUp(ev) {
    if (ev.code !== "Space" && ev.key !== " ") return;
    if (isTypingTarget(document.activeElement)) return;
    ev.preventDefault();
    pttUp();
  }

  function mountChrome() {
    let bar = document.getElementById("lehrling-voice-bar");
    if (bar) return bar;
    bar = document.createElement("div");
    bar.id = "lehrling-voice-bar";
    bar.style.cssText =
      "position:fixed;right:12px;bottom:12px;z-index:9999;display:flex;gap:8px;align-items:center;font:12px sans-serif;background:#111;color:#eee;padding:8px 10px;border-radius:8px;opacity:0.92";
    if (mode === "coach") {
      const start = document.createElement("button");
      start.textContent = "Start voice";
      start.type = "button";
      start.onclick = () => startVoice();
      bar.appendChild(start);
    } else {
      // lesson: AudioContext still needs a gesture — mic button
      const mic = document.createElement("button");
      mic.type = "button";
      mic.textContent = "Mic";
      mic.title = "Hold SPACE and explain why";
      mic.onmousedown = () => {
        startVoice().then(pttDown);
      };
      mic.onmouseup = () => pttUp();
      mic.onmouseleave = () => pttUp();
      bar.appendChild(mic);
    }
    const ptt = document.createElement("button");
    ptt.type = "button";
    ptt.textContent = "PTT";
    ptt.onmousedown = () => pttDown();
    ptt.onmouseup = () => pttUp();
    bar.appendChild(ptt);
    const st = document.createElement("span");
    st.dataset.voiceStatus = "idle";
    st.textContent = "idle";
    bar.appendChild(st);
    document.body.appendChild(bar);
    return bar;
  }

  window.LehrlingVoice = {
    mode,
    start: startVoice,
    pttDown,
    pttUp,
    setStatus,
  };

  function boot() {
    mountChrome();
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
