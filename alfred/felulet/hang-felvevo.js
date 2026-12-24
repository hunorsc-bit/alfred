// A mikrofon mintáit adja tovább, kb. 20 ezredmásodperces darabokban.
class Felvevo extends AudioWorkletProcessor {
  constructor() { super(); this.uj(); }
  uj() { this.t = new Float32Array(Math.round(sampleRate / 50)); this.n = 0; }
  process(be) {
    for (const v of be[0][0] || []) { this.t[this.n++] = v; if (this.n === this.t.length) { this.port.postMessage(this.t, [this.t.buffer]); this.uj(); } }
    return true;
  }
}
registerProcessor('felvevo', Felvevo);
