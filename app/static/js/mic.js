/**
 * Browser microphone capture using MediaRecorder + AnalyserNode level metering.
 * Audio chunks are kept strictly in memory and sent to POST /api/stt/chunk.
 */
export class MicCapture {
  constructor({ onLevel, onChunk, onError }) {
    this.onLevel = onLevel;
    this.onChunk = onChunk;
    this.onError = onError;
    this.stream = null;
    this.recorder = null;
    this.audioCtx = null;
    this.analyser = null;
    this.rafId = null;
    this.active = false;
  }

  async start() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      this.onError?.("Microphone not supported in this browser. Use typing or sample consultation.");
      return false;
    }

    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      this.onError?.("Microphone permission blocked. You can type the number or use sample consultation.");
      return false;
    }

    this.active = true;
    this._startMeter();

    if (typeof MediaRecorder !== "undefined") {
      const mimeType = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
      this.recorder = mimeType
        ? new MediaRecorder(this.stream, { mimeType })
        : new MediaRecorder(this.stream);

      this.recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0 && this.active) {
          this.onChunk?.(ev.data);
        }
      };
      this.recorder.start(3000);
    }
    return true;
  }

  stop() {
    this.active = false;
    if (this.rafId) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
    if (this.recorder && this.recorder.state !== "inactive") {
      try {
        this.recorder.stop();
      } catch {
        // ignore stop errors
      }
    }
    if (this.stream) {
      this.stream.getTracks().forEach((t) => t.stop());
      this.stream = null;
    }
    if (this.audioCtx) {
      this.audioCtx.close().catch(() => {});
      this.audioCtx = null;
    }
    this.onLevel?.(0);
  }

  _startMeter() {
    const AudioContextCtor = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextCtor || !this.stream) return;

    this.audioCtx = new AudioContextCtor();
    const source = this.audioCtx.createMediaStreamSource(this.stream);
    this.analyser = this.audioCtx.createAnalyser();
    this.analyser.fftSize = 256;
    source.connect(this.analyser);

    const data = new Uint8Array(this.analyser.frequencyBinCount);
    const tick = () => {
      if (!this.active || !this.analyser) return;
      this.analyser.getByteFrequencyData(data);
      let sum = 0;
      for (let i = 0; i < data.length; i++) sum += data[i];
      const avg = sum / data.length / 255;
      this.onLevel?.(avg);
      this.rafId = requestAnimationFrame(tick);
    };
    this.rafId = requestAnimationFrame(tick);
  }
}
