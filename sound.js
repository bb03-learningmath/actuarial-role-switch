// Sound effects and music for office.html and gallery.html. Everything is synthesised here: no audio files, no internet.
// office.py puts this file inside both pages. window.SOUND = {scene, cue, live} says where the player is and what just happened.
(() => {
'use strict'
const RATE = 32000

// ------------------------------------------------------------------ notes and instruments
const STEP = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }
const midi = (n) => { const m = /^([A-G])([#b]?)(\d)$/.exec(n); return 12 * (+m[3] + 1) + STEP[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) }
const hz = (m) => 440 * 2 ** ((m - 69) / 12)
const KIND = { maj7: [0, 4, 7, 11], m7: [0, 3, 7, 10], 7: [0, 4, 7, 10], m9: [0, 3, 10, 14], sus: [0, 5, 7, 10], 6: [0, 4, 7, 9], m6: [0, 3, 7, 9], add9: [0, 4, 7, 14], m: [0, 3, 7, 12], '': [0, 4, 7, 12] }
const chord = (name) => { const m = /^([A-G][#b]?)(.*)$/.exec(name); const root = midi(m[1] + '3') % 12; return { root, notes: KIND[m[2]].map((i) => root + i) } }
const voiced = (c, low) => c.notes.map((n) => { let x = n; while (x < low) x += 12; while (x >= low + 12) x -= 12; return x }).sort((a, b) => a - b)

const env = (c, out, t, peak, attack, hold, release, pan = 0) => {
  const g = c.createGain(), p = c.createStereoPanner()
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(peak, t + attack)
  g.gain.setValueAtTime(peak, t + attack + hold); g.gain.exponentialRampToValueAtTime(0.0001, t + attack + hold + release)
  p.pan.value = pan; g.connect(p).connect(out); return g
}
const osc = (c, type, f, t, end, to) => { const o = c.createOscillator(); o.type = type; o.frequency.setValueAtTime(f, t); o.connect(to); o.start(t); o.stop(end); return o }
const fm = (c, f, ratio, depth, fall, t, end, to) => { // one sine bending another: electric piano and bells
  const g = c.createGain(); g.gain.setValueAtTime(f * depth, t); g.gain.exponentialRampToValueAtTime(f * depth * 0.02 + 0.001, t + fall)
  const car = osc(c, 'sine', f, t, end, to); osc(c, 'sine', f * ratio, t, end, g); g.connect(car.frequency)
}
let noiseBuf
const noise = (c, t, len, to) => {
  if (!noiseBuf || noiseBuf.sampleRate !== c.sampleRate) { // fixed seed, so every render is the same
    noiseBuf = c.createBuffer(1, c.sampleRate, c.sampleRate); let s = 7; const d = noiseBuf.getChannelData(0)
    for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = s / 1073741823.5 - 1 }
  }
  const n = c.createBufferSource(); n.buffer = noiseBuf; n.loop = true; n.connect(to); n.start(t); n.stop(t + len)
}
const filt = (c, type, f, q, to) => { const b = c.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; b.connect(to); return b }

const I = { // instrument(context, output, midi note, start, seconds held, loudness, pan)
  keys(c, o, m, t, d, v, p) { const e = env(c, o, t, v, 0.006, d * 0.35, 0.5 + d * 0.8, p), end = t + d * 1.2 + 0.6; fm(c, hz(m), 1, 0.9, 0.5, t, end, e); osc(c, 'sine', hz(m) * 2.001, t, end, filt(c, 'lowpass', 1800, 0.3, e)) },
  pad(c, o, m, t, d, v, p) { const e = env(c, o, t, v, Math.min(0.9, d * 0.4), d * 0.5, d * 0.7, p), end = t + d * 1.7, l = filt(c, 'lowpass', 900, 0.4, e); osc(c, 'triangle', hz(m) * 1.003, t, end, l); osc(c, 'sawtooth', hz(m) * 0.997, t, end, filt(c, 'lowpass', 500, 0.2, l)) },
  bass(c, o, m, t, d, v) { const e = env(c, o, t, v, 0.012, d * 0.55, 0.22), end = t + d * 0.6 + 0.3; osc(c, 'sine', hz(m), t, end, e); osc(c, 'triangle', hz(m) * 2, t, end, filt(c, 'lowpass', 420, 0.3, e)) },
  wood(c, o, m, t, d, v, p) { const e = env(c, o, t, v, 0.003, 0, 0.42, p); osc(c, 'sine', hz(m), t, t + 0.5, e); osc(c, 'sine', hz(m) * 3.93, t, t + 0.1, env(c, o, t, v * 0.35, 0.002, 0, 0.07, p)) },
  pluck(c, o, m, t, d, v, p) { const e = env(c, o, t, v, 0.004, 0, 0.3, p); osc(c, 'triangle', hz(m), t, t + 0.35, filt(c, 'lowpass', 1500, 0.6, e)) },
  harp(c, o, m, t, d, v, p) { const e = env(c, o, t, v, 0.004, 0.05, 1.3, p); osc(c, 'triangle', hz(m), t, t + 1.4, filt(c, 'lowpass', 2200, 0.3, e)) },
  bell(c, o, m, t, d, v, p) { fm(c, hz(m), 3.5, 0.8, 0.6, t, t + 2.3, env(c, o, t, v, 0.003, 0.02, 2.2, p)) },
  kick(c, o, m, t, d, v) { const e = env(c, o, t, v, 0.003, 0.02, 0.16); osc(c, 'sine', 95, t, t + 0.2, e).frequency.exponentialRampToValueAtTime(46, t + 0.09) },
  brush(c, o, m, t, d, v, p) { noise(c, t, 0.14, filt(c, 'bandpass', 5200, 0.7, env(c, o, t, v, 0.012, 0, 0.11, p))) },
  tock(c, o, m, t, d, v, p) { noise(c, t, 0.05, filt(c, 'bandpass', m ? 2600 : 1900, 7, env(c, o, t, v * 3, 0.001, 0, 0.035, p))) },
}

// ------------------------------------------------------------------ music: one loop for each scene
// tune: "note:beats" and "-:beats" for a rest; bars split by |. band(bar) adds the accompaniment for that bar's chord.
const TRACKS = {
  pricing: { name: 'Ground Floor', where: 'Pricing floor', bpm: 84, beats: 4, lead: ['keys', 0.13, 0.15],
    chords: 'Cmaj7 Am7 Dm7 Gsus Em7 Am7 Fmaj7 Gsus Fmaj7 Em7 Dm7 Cmaj7 Fmaj7 Fm6 Cmaj7 Gsus',
    tune: 'E5:1.5 G5:.5 B4:2 | C5:1.5 E5:.5 A4:2 | F5:1 E5:1 D5:1 A4:1 | C5:1 D5:2 -:1 | G5:1.5 B5:.5 E5:2 | C5:1 D5:1 E5:2 | A5:1.5 G5:.5 E5:1 C5:1 | D5:3 -:1 | -:2 A4:1 C5:1 | B4:3 -:1 | -:2 F4:1 A4:1 | G4:3 -:1 | A4:1 C5:1 E5:2 | D5:1 C5:1 Ab4:2 | G4:1 E5:1 D5:1 C5:1 | D5:2 -:2',
    band(add, c) { voiced(c, 52).forEach((n, i) => { add('keys', n, 0, 1.6, 0.05, i * 0.2 - 0.3); add('keys', n, 2.5, 1.2, 0.038, i * 0.2 - 0.3) }); add('bass', c.root + 36, 0, 1.8, 0.2); add('bass', c.root + 36 + (c.root > 5 ? -5 : 7), 2.5, 1.2, 0.13); add('kick', 0, 0, 0, 0.16); add('kick', 0, 2.5, 0, 0.1); add('brush', 0, 1, 0, 0.05, 0.2); add('brush', 0, 3, 0, 0.06, 0.2) } },
  claims: { name: 'Case Files', where: 'Claims analytics floor', bpm: 96, beats: 4, swing: 0.12, lead: ['wood', 0.2, 0.2],
    chords: 'Am7 D7 Am7 D7 Fmaj7 E7 Am7 E7 Dm7 G7 Cmaj7 Fmaj7 Dm7 E7 Am7 E7',
    tune: '-:1 A4:.5 C5:.5 E5:1 D5:1 | -:1 F#4:.5 A4:.5 C5:2 | -:1 A4:.5 C5:.5 E5:.5 G5:.5 E5:1 | D5:1.5 C5:.5 A4:2 | -:1 C5:1 A4:1 F4:1 | -:1 B4:1 G#4:1 E4:1 | A4:1 C5:.5 A4:.5 G4:2 | -:4 | -:1 D5:.5 F5:.5 A5:1 F5:1 | -:1 B4:.5 D5:.5 F5:2 | -:1 C5:.5 E5:.5 G5:1 E5:1 | A4:1 C5:1 E5:2 | -:1 F5:.5 E5:.5 D5:1 A4:1 | G#4:1 B4:1 D5:2 | C5:1 A4:1 E4:2 | -:4',
    band(add, c, next) { const r = c.root + 36, n = c.notes; [r, n[1] + 36, n[2] + 36, next.root + 36 + (next.root + 1 > 11 ? -1 : 1)].forEach((x, i) => add('bass', x > 50 ? x - 12 : x, i, 0.9, 0.17)); voiced(c, 55).forEach((x, i) => { add('pluck', x, 1.5, 0.3, 0.055, i * 0.2 - 0.4); add('pluck', x, 3.5, 0.3, 0.04, i * 0.2 - 0.4) }); [1, 3].forEach((b) => add('brush', 0, b, 0, 0.07, -0.2)); [0.5, 1.5, 2.5, 3.5].forEach((b) => add('brush', 0, b, 0, 0.025, 0.3)) } },
  reinsurance: { name: 'Above the Weather', where: 'Reinsurance floor', bpm: 78, beats: 3, lead: ['bell', 0.055, 0.25],
    chords: 'Fmaj7 G6 Fmaj7 G6 Em7 Am7 Dm7 Gsus Fmaj7 G6 Am7 Em7 Fmaj7 Em7 Dm7 Gsus',
    tune: 'A4:2 C5:1 | B4:3 | E5:2 C5:1 | D5:3 | G5:2 E5:1 | C5:3 | A4:2 F5:1 | D5:3 | E5:3 | D5:2 B4:1 | C5:3 | B4:3 | A4:1 C5:1 E5:1 | G5:3 | F5:2 D5:1 | C5:3',
    band(add, c) { voiced(c, 50).forEach((n, i) => add('pad', n, 0, 3, 0.05, i * 0.3 - 0.45)); add('bass', c.root + 36, 0, 2.6, 0.15); const v = voiced(c, 60); [0, 1, 2, 3, 2, 1].forEach((k, i) => add('harp', v[k], i * 0.5, 0.5, 0.05, k * 0.25 - 0.4)) } },
  capital: { name: 'Top Floor', where: 'Capital floor', bpm: 66, beats: 4, lead: ['bell', 0.05, -0.2],
    chords: 'Dm9 Bbmaj7 Gm9 Asus Dm9 Fmaj7 Bbmaj7 A7 Gm9 Bbmaj7 C6 Asus',
    tune: 'A5:3 F5:1 | D5:4 | -:2 Bb4:1 D5:1 | E5:4 | F5:2 E5:1 D5:1 | C5:4 | -:2 D5:1 F5:1 | E5:2 C#5:2 | -:2 D5:1 Bb4:1 | A4:4 | G4:2 C5:1 E5:1 | D5:4',
    band(add, c) { voiced(c, 48).forEach((n, i) => add('pad', n, 0, 4, 0.065, i * 0.3 - 0.45)); add('bass', c.root + (c.root > 7 ? 24 : 36), 0, 3.4, 0.2); add('kick', 0, 0, 0, 0.13); add('kick', 0, 0.5, 0, 0.07); add('keys', voiced(c, 57)[2], 2, 1.6, 0.045, 0.3) } },
  boss: { name: 'Ten Minutes to the Meeting', where: 'any boss', bpm: 108, beats: 4, lead: ['keys', 0.085, 0.2],
    chords: 'Em7 Em7 Cmaj7 D6 Em7 Em7 Am7 B7 Cmaj7 D6 Em7 Em7 Am7 Am7 B7 B7',
    tune: '-:4 | -:4 | -:4 | -:4 | -:2 B4:1 D5:1 | E5:3 -:1 | -:2 C5:1 E5:1 | D#5:3 -:1 | -:4 | -:2 F#4:1 A4:1 | G4:3 -:1 | -:4 | -:2 A4:1 C5:1 | E5:2 C5:2 | B4:3 -:1 | -:4',
    band(add, c) { const v = voiced(c, 52); [0, 2, 1, 2, 0, 2, 3, 2].forEach((k, i) => add('pluck', v[k], i * 0.5, 0.3, i % 4 ? 0.075 : 0.11, k * 0.2 - 0.3)); add('bass', c.root + (c.root > 7 ? 24 : 36), 0, 1.4, 0.2); add('bass', c.root + (c.root > 7 ? 24 : 36), 2, 0.6, 0.14); add('bass', c.root + (c.root > 7 ? 24 : 36), 3, 0.6, 0.14); [0, 2].forEach((b) => add('kick', 0, b, 0, 0.2)); [0, 1, 2, 3].forEach((b) => add('tock', b % 2 ? 0 : 1, b, 0, 0.05, 0.35)) } },
  signoff: { name: 'Signed and Stamped', where: 'a finished level', bpm: 100, beats: 4, lead: ['keys', 0.13, 0.1],
    chords: 'Gmaj7 Cadd9 Em7 D Gmaj7 Cadd9 Am7 Dsus Em7 Cadd9 Gmaj7 D Cadd9 Bm7 Am7 D7',
    tune: 'B4:1 D5:1 G5:2 | E5:1.5 D5:.5 C5:2 | B4:1 E5:1 G5:2 | F#5:3 -:1 | G5:1 F#5:1 D5:2 | E5:1 G5:1 E5:2 | C5:1 E5:1 A5:2 | G5:3 -:1 | -:1 G5:1 E5:1 B4:1 | C5:2 E5:2 | D5:1 B4:1 G4:2 | A4:3 -:1 | E5:1.5 G5:.5 E5:2 | D5:2 F#5:2 | E5:1 C5:1 A4:2 | A4:1 C5:1 D5:2',
    band(add, c) { const v = voiced(c, 55); v.forEach((n, i) => { [0, 1.5, 3].forEach((b) => add('keys', n, b, 0.8, 0.04, i * 0.2 - 0.3)) }); [0, 1, 2, 3].forEach((b) => add('harp', v[b] + 12, b + 0.5, 0.4, 0.03, 0.35)); add('bass', c.root + (c.root > 9 ? 24 : 36), 0, 1.3, 0.2); add('bass', c.root + (c.root > 9 ? 24 : 36), 2, 1.3, 0.16); add('kick', 0, 0, 0, 0.17); add('kick', 0, 2, 0, 0.13); [1, 3].forEach((b) => add('brush', 0, b, 0, 0.07, 0.2)) } },
  gallery: { name: 'Four Panels', where: 'comic gallery', bpm: 118, beats: 4, swing: 0.16, lead: ['wood', 0.2, 0.15],
    chords: 'Bb6 Bb6 Gm7 Gm7 Cm7 F7 Bb6 F7 Eb6 Eb6 Bb6 Gm7 C7 C7 F7 F7',
    tune: 'D5:.5 F5:.5 G5:1 F5:1 D5:1 | Bb4:1 -:1 D5:1 -:1 | D5:.5 F5:.5 G5:1 Bb5:1 G5:1 | F5:1 -:3 | G5:.5 F5:.5 Eb5:1 C5:1 G4:1 | A4:1 C5:1 Eb5:1 -:1 | D5:1 Bb4:1 G4:1 F4:1 | -:4 | G5:1 -:.5 G5:.5 Eb5:1 C5:1 | Bb4:1 -:1 C5:1 -:1 | D5:1 -:.5 D5:.5 Bb4:1 F4:1 | G4:1 -:1 Bb4:1 -:1 | E5:.5 C5:.5 G4:1 Bb4:1 E5:1 | G5:1 -:3 | F5:1 Eb5:1 C5:1 A4:1 | F4:1 -:3',
    band(add, c) { const r = c.root + (c.root > 7 ? 24 : 36); add('bass', r, 0, 0.5, 0.2); add('bass', r + 7, 2, 0.5, 0.17); voiced(c, 55).forEach((n, i) => [1, 3].forEach((b) => add('pluck', n, b, 0.2, 0.06, i * 0.2 - 0.3))); [1, 3].forEach((b) => add('brush', 0, b, 0, 0.05, -0.2)) } },
}

function score(tr) { // -> [[instrument, midi, beat, beats held, loudness, pan], ...]
  const out = [], cs = tr.chords.split(' ').map(chord), bars = tr.tune.split('|')
  if (cs.length !== bars.length) throw new Error(`${tr.name}: ${cs.length} chords, ${bars.length} bars of tune`)
  cs.forEach((c, i) => {
    const at = i * tr.beats, late = (b) => (tr.swing && b % 1 === 0.5 ? b + tr.swing : b)
    tr.band((ins, m, b, d, v, p) => out.push([ins, m, at + late(b), d, v, p || 0]), c, cs[(i + 1) % cs.length])
    let b = 0
    for (const tok of bars[i].trim().split(/\s+/)) {
      const [n, len] = tok.split(':'); if (n !== '-') out.push([tr.lead[0], midi(n), at + late(b), +len, tr.lead[1], tr.lead[2]]); b += +len
    }
    if (b !== tr.beats) throw new Error(`${tr.name}, bar ${i + 1}: ${b} beats`)
  })
  return out
}

const loops = new Map()
async function loop(key) { // render once, fold the ringing tail back onto the start, and bring every track to the same loudness
  if (loops.has(key)) return loops.get(key)
  const tr = TRACKS[key], spb = 60 / tr.bpm, notes = score(tr), secs = tr.chords.split(' ').length * tr.beats * spb, tail = 4
  const c = new OfflineAudioContext(2, Math.ceil((secs + tail) * RATE), RATE)
  const part = new Map() // add the notes a bar at a time while rendering: all at once is several times slower
  for (const x of notes) { const k = Math.floor(x[2] / tr.beats); part.set(k, [...(part.get(k) || []), x]) }
  const add = (k) => { for (const [ins, m, b, d, v, p] of part.get(k) || []) I[ins](c, c.destination, m, b * spb, d * spb, v, p) }
  add(0); for (const k of part.keys()) if (k) c.suspend(k * tr.beats * spb - 0.1).then(() => { add(k); c.resume() })
  const full = await c.startRendering(), n = Math.round(secs * RATE), buf = c.createBuffer(2, n, RATE); let sum = 0, peak = 0
  for (const ch of [0, 1]) {
    const a = full.getChannelData(ch), o = buf.getChannelData(ch); o.set(a.subarray(0, n))
    for (let i = n; i < a.length; i++) o[i - n] += a[i]
    for (let i = 0; i < n; i++) { sum += o[i] * o[i]; peak = Math.max(peak, Math.abs(o[i])) }
  }
  const k = Math.min(0.1 / Math.sqrt(sum / (2 * n)), 0.8 / peak)
  for (const ch of [0, 1]) { const o = buf.getChannelData(ch); for (let i = 0; i < n; i++) o[i] *= k }
  loops.set(key, buf); if (loops.size > 2) loops.delete(loops.keys().next().value)
  return buf
}

// ------------------------------------------------------------------ sound effects: [what it is for, seconds until the next may start, how to play it]
const run = (ins, notes, gap, v, d = 0.3) => (c, o, t) => notes.forEach((n, i) => I[ins](c, o, midi(n), t + i * gap, d, v, 0))
const thud = (c, o, t, v = 0.5) => { I.kick(c, o, 0, t, 0, v); noise(c, t, 0.09, filt(c, 'lowpass', 1100, 0.5, env(c, o, t, v * 0.7, 0.002, 0.01, 0.07))) }
const sweep = (from, to, len, v) => (c, o, t) => { const f = filt(c, 'bandpass', from, 1.2, env(c, o, t, v, len * 0.4, 0, len * 0.6)); f.frequency.setValueAtTime(from, t); f.frequency.exponentialRampToValueAtTime(to, t + len); noise(c, t, len + 0.05, f) }
const FX = {
  click: ['Any button or link', 0.05, (c, o, t) => { I.tock(c, o, 1, t, 0, 0.16, 0); osc(c, 'sine', 900, t, t + 0.04, env(c, o, t, 0.07, 0.001, 0, 0.03)) }],
  fold: ['Opening or closing a folded list', 0.1, sweep(900, 2600, 0.12, 0.35)],
  copy: ['Copying the command', 0.1, run('wood', ['E5', 'A5'], 0.07, 0.22)],
  page: ['Going to or from the comic gallery', 0.2, sweep(3200, 1100, 0.26, 0.4)],
  tick: ['Mission done', 0.17, run('wood', ['G5', 'C6'], 0.07, 0.3)],
  enter: ['A boss is next', 0.7, (c, o, t) => { I.kick(c, o, 0, t, 0, 0.4); I.kick(c, o, 0, t + 0.3, 0, 0.4); run('pad', ['E3', 'B3', 'E4'], 0, 0.1, 0.6)(c, o, t) }],
  boss: ['Boss cleared', 0.75, (c, o, t) => { run('keys', ['G4', 'C5', 'E5'], 0.1, 0.2)(c, o, t); run('keys', ['C4', 'G4', 'C5', 'G5'], 0, 0.13, 0.7)(c, o, t + 0.32) }],
  levelup: ['Level up: promoted', 0.95, (c, o, t) => { run('harp', ['C5', 'D5', 'E5', 'G5', 'A5', 'C6'], 0.075, 0.2)(c, o, t); run('bell', ['C6', 'E6', 'G6'], 0, 0.06)(c, o, t + 0.48) }],
  hold: ['Boss cleared, promotion on hold', 0.6, run('keys', ['E5', 'D5', 'D5'], 0.16, 0.16, 0.25)],
  again: ['Checked, with something still to fix', 0.4, run('keys', ['E4', 'D4'], 0.16, 0.17, 0.25)],
  ask: ['Your decision card is waiting', 0.5, run('keys', ['D5', 'A5'], 0.17, 0.16, 0.35)],
  card: ['Decision card played', 0.3, (c, o, t) => { sweep(1500, 3800, 0.1, 0.4)(c, o, t); thud(c, o, t + 0.11, 0.25) }],
  lock: ['Call locked, and the files disagree with it', 0.4, (c, o, t) => { I.tock(c, o, 0, t, 0, 0.3, 0); I.tock(c, o, 0, t + 0.11, 0, 0.4, 0); run('keys', ['A3', 'E4'], 0, 0.12)(c, o, t + 0.13) }],
  hint: ['Hint opened', 0.4, run('bell', ['B5', 'E6'], 0.12, 0.14)],
  stamp: ['Core or Advanced signed off', 0.9, (c, o, t) => { thud(c, o, t, 0.7); run('keys', ['G4', 'B4', 'D5', 'G5'], 0.05, 0.15, 0.7)(c, o, t + 0.2) }],
  passport: ['Passport stamped: the whole floor is finished', 1.6, (c, o, t) => { thud(c, o, t, 0.8); run('keys', ['C5', 'C5', 'C5', 'E5'], 0.13, 0.18, 0.2)(c, o, t + 0.25); run('keys', ['C4', 'G4', 'E5', 'G5', 'C6'], 0, 0.13, 1)(c, o, t + 0.82); run('bell', ['G6', 'C7'], 0.12, 0.04)(c, o, t + 0.9) }],
  plan: ['Review not passed yet', 0.7, run('keys', ['G4', 'E4', 'F4'], 0.18, 0.16, 0.3)],
  lift: ['Lift to another floor', 0.8, (c, o, t) => { run('bell', ['A5', 'F5'], 0.28, 0.18)(c, o, t) }],
  shuffle: ['Problem or floor cleared to start again', 0.45, (c, o, t) => { [0, 0.11, 0.22].forEach((x, i) => sweep(1400 + 500 * i, 2800 + 500 * i, 0.12, 0.35)(c, o, t + x)) }],
  rewind: ['Undo', 0.4, run('wood', ['C6', 'G5', 'E5', 'C5'], 0.06, 0.24)],
}

// ------------------------------------------------------------------ settings: kept in the browser
const mem = {}
const get = (k, d) => { try { return localStorage.getItem('ars.' + k) ?? d } catch { return mem[k] ?? d } }
const set = (k, v) => { mem[k] = String(v); try { localStorage.setItem('ars.' + k, v) } catch { /* private window: this visit only */ } }
const cfg = window.SOUND || {}
const st = { fx: get('fx', '1') === '1', music: get('music', '0') === '1', fxVol: +get('fxVol', 60), musicVol: +get('musicVol', 40), scene: cfg.scene, trial: null }
const me = Math.random().toString(36).slice(2)
const mine = () => get('tab', me) === me // with two office tabs open, only the one used last makes sound

let ctx, fxBus, musicBus, loading = false, playing = null, wanted = 0, waiting = null
const curve = (v) => (v / 100) ** 1.6
function engine() {
  if (ctx) return ctx
  ctx = new AudioContext(); const lim = ctx.createDynamicsCompressor(); lim.threshold.value = -8; lim.ratio.value = 12; lim.connect(ctx.destination)
  fxBus = ctx.createGain(); musicBus = ctx.createGain(); fxBus.connect(lim); musicBus.connect(lim); levels()
  ctx.onstatechange = () => { if (ctx.state === 'running' && waiting) { const w = waiting; waiting = null; cues(w) } paint() }
  return ctx
}
function levels() { if (!ctx) return; fxBus.gain.value = 1.4 * curve(st.fxVol); musicBus.gain.setTargetAtTime(1.6 * curve(st.musicVol), ctx.currentTime, 0.05) }
function play(name, when = 0) { FX[name][2](engine(), fxBus, ctx.currentTime + 0.03 + when) }
function ui(name) { if (st.fx) { engine(); if (ctx.state === 'running') play(name); else ctx.resume().then(() => play(name)) } }
function cues(names) {
  if (!st.fx) return
  engine(); if (ctx.state !== 'running') { waiting = names; return } // the browser wants a click first
  let t = 0, ticks = 0
  for (const n of names) { if (!FX[n] || (n === 'tick' && ++ticks > 3)) continue; play(n, t); t += FX[n][1] }
  if (playing) { const g = playing.gain.gain, now = ctx.currentTime; g.cancelScheduledValues(now); g.setTargetAtTime(0.4, now, 0.05); g.setTargetAtTime(1, now + t, 0.5) } // music steps back
}
async function music() { // make what is playing match the scene, fading from one to the other
  const key = st.trial || (st.music && mine() ? st.scene : null), turn = ++wanted
  if (playing && playing.key === key) return
  let buf = null
  if (key && TRACKS[key]) { engine(); loading = true; try { buf = await loop(key) } catch (e) { console.error(e) } if (turn !== wanted) return; loading = false }
  if (playing) { const p = playing, now = ctx.currentTime; p.gain.gain.cancelScheduledValues(now); p.gain.gain.setTargetAtTime(0, now, 0.4); p.src.stop(now + 2.5); playing = null }
  if (buf) {
    const src = ctx.createBufferSource(), gain = ctx.createGain(); src.buffer = buf; src.loop = true
    gain.gain.setValueAtTime(0, ctx.currentTime); gain.gain.setTargetAtTime(1, ctx.currentTime + 0.3, 0.5)
    src.connect(gain).connect(musicBus); src.start(); playing = { key, src, gain }
  }
  paint()
}

// ------------------------------------------------------------------ the button and its panel
const box = document.createElement('div'); box.id = 'sound'
box.innerHTML = `<style>
#sound{position:fixed;right:14px;bottom:14px;z-index:20;font:14px/1.4 var(--font);display:flex;flex-direction:column;align-items:flex-end;gap:8px}
#sound button{font:600 14px var(--font);cursor:pointer;border-radius:8px;border:1px solid #1f4e79;background:#fff;color:#163a5a;padding:0 12px;min-height:40px}
#sound button[aria-pressed=true],#sound .pill{background:#163a5a;color:#fff}#sound button:focus-visible{outline:3px solid #d8a800;outline-offset:2px}
#sound .panel-s{width:min(340px,calc(100vw - 28px));max-height:70vh;overflow:auto;background:#fff;border:1px solid #c4ccd6;border-radius:10px;padding:14px;box-shadow:0 6px 24px rgba(16,24,40,.2)}
#sound .panel-s[hidden]{display:none}#sound .r{display:grid;grid-template-columns:112px 1fr;gap:12px;align-items:center;margin-bottom:10px}#sound input{width:100%;accent-color:#1f6fb2;min-height:28px}
#sound p{margin:0 0 10px;color:#5d6877;font-size:13px}#sound summary{cursor:pointer;font-weight:600;color:#1f6fb2;padding:6px 0}
#sound ul{list-style:none;margin:0;padding:0}#sound li{margin:0 0 6px}#sound li button{width:100%;text-align:left;font-weight:400;padding:6px 10px}
@media print{#sound{display:none}}</style>
<div class="panel-s" id="sound-panel" hidden><p id="sound-now" aria-live="polite"></p>
<div class="r"><button type="button" data-s="music">Music</button><input type="range" min="0" max="100" data-v="musicVol" aria-label="Music volume"></div>
<div class="r"><button type="button" data-s="fx">Effects</button><input type="range" min="0" max="100" data-v="fxVol" aria-label="Effects volume"></div>
<details><summary>Hear every tune</summary><ul>${Object.entries(TRACKS).map(([k, t]) => `<li><button type="button" data-t="${k}">${t.name}: ${t.where}</button></li>`).join('')}</ul></details>
<details><summary>Hear every effect</summary><ul>${Object.entries(FX).map(([k, f]) => `<li><button type="button" data-f="${k}">${f[0]}</button></li>`).join('')}</ul></details></div>
<button type="button" class="pill" id="sound-pill" aria-expanded="false" aria-controls="sound-panel">♪ Sound</button>`
const $ = (q) => box.querySelector(q)
function paint() {
  const off = ctx && ctx.state !== 'running', t = TRACKS[st.trial || st.scene]
  $('#sound-pill').textContent = st.music && (!ctx || off) ? '♪ Click to start' : st.music || st.trial ? `♪ ${t ? t.name : 'Sound'}` : st.fx ? '♪ Sound' : '♪ Sound off'
  $('#sound-now').textContent = st.trial ? `Trying: ${t.name}. Press it again to stop.` : st.music && !mine() ? 'Music is playing in another office tab.' : st.music && t ? `Now: ${t.name} (${t.where}). It changes with the scene.` : 'Music is off. It changes with the scene when you turn it on.'
  for (const k of ['music', 'fx']) { const b = $(`[data-s=${k}]`); b.setAttribute('aria-pressed', st[k]); b.textContent = `${k === 'fx' ? 'Effects' : 'Music'}: ${st[k] ? 'on' : 'off'}` }
  for (const i of box.querySelectorAll('[data-v]')) i.value = st[i.dataset.v]
  for (const b of box.querySelectorAll('[data-t]')) b.setAttribute('aria-pressed', b.dataset.t === st.trial)
}
box.addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return
  const d = b.dataset
  if (b.id === 'sound-pill') { const p = $('#sound-panel'); p.hidden = !p.hidden; b.setAttribute('aria-expanded', !p.hidden) }
  else if (d.s) { st[d.s] = !st[d.s]; set(d.s, st[d.s] ? 1 : 0); if (d.s === 'music') { st.trial = null; music() } }
  else if (d.t) { st.trial = st.trial === d.t ? null : d.t; music() }
  else if (d.f) { engine(); ctx.resume().then(() => play(d.f)) }
  paint()
})
box.addEventListener('input', (e) => { const k = e.target.dataset.v; if (k) { st[k] = +e.target.value; set(k, st[k]); levels() } })
document.body.append(box)

addEventListener('pointerdown', wake, true); addEventListener('keydown', wake, true)
function wake() { // a click is what lets a browser make sound
  if (get('tab') !== me) { set('tab', me); music() }
  if ((st.music || waiting) && (!ctx || ctx.state !== 'running')) { engine(); ctx.resume(); music() }
}
document.addEventListener('click', (e) => {
  const x = e.target.closest('button,a,summary'); if (!x || x.dataset.f) return
  const to = x.tagName === 'A' ? x.getAttribute('href') : ''
  if (/^(gallery|office)\.html$/.test(to || '') && st.fx && !(e.ctrlKey || e.metaKey || e.shiftKey)) { e.preventDefault(); ui('page'); setTimeout(() => { location.href = to }, 220); return } // let it be heard
  ui(x.tagName === 'SUMMARY' ? 'fold' : x.id === 'copy' ? 'copy' : 'click')
})

// ------------------------------------------------------------------ what just happened, and the page keeping itself up to date
function heard(cue) { // play each batch once, and not if it is old news
  if (!cue || !cue.names.length || get('cue') === cue.id || !mine()) return
  set('cue', cue.id); if (Date.now() - cue.at < 30 * 60e3) cues(cue.names)
}
let version = cfg.v
window.officeLive = (d) => { // called by office_live.js, which play.py writes after each command
  if (d.v !== version) {
    version = d.v; const page = document.getElementById('page')
    if (page && d.page) {
      const label = (x) => x.querySelector('summary').textContent.replace(/\d+/g, ''), open = new Set([...page.querySelectorAll('details[open]')].map(label))
      page.innerHTML = d.page; for (const x of page.querySelectorAll('details')) x.open = open.has(label(x))
    }
    st.scene = d.scene; music()
  }
  heard(d.cue); paint()
}
if (cfg.live) setInterval(() => { // a script tag, because a page opened from disk may not fetch()
  const s = document.createElement('script'); s.src = 'office_live.js?' + Date.now(); s.onload = s.onerror = () => s.remove(); document.head.append(s)
}, 2000)
setInterval(() => { // another office tab was opened or closed
  if (!get('tab', '')) set('tab', me)
  if (st.music && !st.trial && !loading && !!playing !== mine() && ctx && ctx.state === 'running') music()
}, 1500)
addEventListener('pagehide', () => { if (get('tab') === me) try { localStorage.removeItem('ars.tab') } catch { /* nothing to clear */ } })
set('tab', me); heard(cfg.cue); if (st.music) music(); paint()
window.officeSound = { TRACKS, FX, score, loop, state: () => ({ ...st, playing: playing && playing.key, ctx: ctx && ctx.state, waiting }),
  async effect(k) { const c = new OfflineAudioContext(2, RATE * 3, RATE); FX[k][2](c, c.destination, 0.01); return c.startRendering() } }
})()
