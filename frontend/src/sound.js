/** Lightweight Web Audio API tactile UI sound synthesizer (hover ticks, click pops, completion chimes). */

let ctx = null;
let muted = false;
let lastHoverTs = 0;

function getCtx() {
  if (muted || typeof window === 'undefined') return null;
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (!AudioCtx) return null;
  if (!ctx) {
    ctx = new AudioCtx();
  }
  if (ctx.state === 'suspended') {
    ctx.resume().catch(() => {});
  }
  return ctx;
}

export function isSoundMuted() {
  return muted;
}

export function setSoundMuted(next) {
  muted = !!next;
  return muted;
}

export function playHoverSound() {
  const nowMs = performance.now();
  if (nowMs - lastHoverTs < 55) return;
  lastHoverTs = nowMs;

  const ac = getCtx();
  if (!ac || ac.state !== 'running') return;

  const t = ac.currentTime;
  const osc = ac.createOscillator();
  const gain = ac.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(980, t);
  osc.frequency.exponentialRampToValueAtTime(1420, t + 0.022);

  gain.gain.setValueAtTime(0.0001, t);
  gain.gain.linearRampToValueAtTime(0.022, t + 0.005);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.026);

  osc.connect(gain);
  gain.connect(ac.destination);
  osc.start(t);
  osc.stop(t + 0.03);
}

export function playClickSound() {
  const ac = getCtx();
  if (!ac) return;

  const t = ac.currentTime;
  const osc = ac.createOscillator();
  const gain = ac.createGain();
  osc.type = 'triangle';
  osc.frequency.setValueAtTime(320, t);
  osc.frequency.exponentialRampToValueAtTime(110, t + 0.045);

  gain.gain.setValueAtTime(0.0001, t);
  gain.gain.linearRampToValueAtTime(0.065, t + 0.004);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.05);

  osc.connect(gain);
  gain.connect(ac.destination);
  osc.start(t);
  osc.stop(t + 0.055);
}

export function playSuccessSound() {
  const ac = getCtx();
  if (!ac) return;

  const notes = [523.25, 659.25, 783.99]; // C5 - E5 - G5 soft chord arpeggio
  notes.forEach((freq, idx) => {
    const t = ac.currentTime + idx * 0.065;
    const osc = ac.createOscillator();
    const gain = ac.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(freq, t);

    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(0.055, t + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.24);

    osc.connect(gain);
    gain.connect(ac.destination);
    osc.start(t);
    osc.stop(t + 0.26);
  });
}
