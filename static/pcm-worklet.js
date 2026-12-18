/**
 * AudioWorklet: capture Float32 mic → PCM16 24 kHz frames for Lehrling voice.js
 */
class PcmCaptureProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    this._ratio = sampleRate / 24000;
    this._acc = [];
    this._accLen = 0;
    this._target = Math.floor(24000 * 0.1); // ~100ms
    this._armed = false;
    this.port.onmessage = (ev) => {
      if (ev.data === "arm") this._armed = true;
      if (ev.data === "disarm") this._armed = false;
    };
  }

  process(inputs) {
    const input = inputs[0];
    if (!this._armed || !input || !input[0]) return true;
    const channel = input[0];
    // Decimate / resample roughly to 24 kHz
    for (let i = 0; i < channel.length; i += this._ratio) {
      const s = channel[Math.floor(i)] || 0;
      const clamped = Math.max(-1, Math.min(1, s));
      this._acc.push(clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff);
      this._accLen++;
      if (this._accLen >= this._target) {
        const pcm = new Int16Array(this._acc);
        this.port.postMessage(pcm.buffer, [pcm.buffer]);
        this._acc = [];
        this._accLen = 0;
      }
    }
    return true;
  }
}

registerProcessor("pcm-capture", PcmCaptureProcessor);
