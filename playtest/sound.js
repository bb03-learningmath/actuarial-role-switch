// node playtest/sound.js <office.html> [folder for .wav files]  -- renders every tune and effect in the real page and measures it
const { chromium } = require('playwright'), fs = require('fs'), path = require('path')
;(async () => {
  const [, , file, out] = process.argv, b = await chromium.launch(), p = await b.newPage(); let bad = 0
  p.on('pageerror', (e) => { bad++; console.log('ERROR', e) })
  await p.goto('file://' + path.resolve(file))
  const names = await p.evaluate(() => ({ t: Object.keys(officeSound.TRACKS), f: Object.keys(officeSound.FX) }))
  for (const [kind, k] of [...names.t.map((k) => ['tune', k]), ...names.f.map((k) => ['effect', k])]) {
    const r = await p.evaluate(async ([kind, k]) => {
      const t0 = performance.now(), buf = kind === 'tune' ? await officeSound.loop(k) : await officeSound.effect(k), L = buf.getChannelData(0), R = buf.getChannelData(1)
      let peak = 0, sum = 0, nan = 0, step = 0, end = 0
      for (let i = 0; i < L.length; i++) { const m = Math.max(Math.abs(L[i]), Math.abs(R[i])); if (!(m < 9)) nan++; if (m > 0.003) end = i; peak = Math.max(peak, m); sum += L[i] * L[i] + R[i] * R[i]; if (i) step = Math.max(step, Math.abs(L[i] - L[i - 1])) }
      const i16 = new Int16Array(L.length * 2); for (let i = 0; i < L.length; i++) { i16[2 * i] = 32767 * Math.max(-1, Math.min(1, L[i])); i16[2 * i + 1] = 32767 * Math.max(-1, Math.min(1, R[i])) }
      const u = new Uint8Array(i16.buffer); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768))
      return { rate: buf.sampleRate, secs: (kind === 'tune' ? L.length : end) / buf.sampleRate, peak, rms: Math.sqrt(sum / 2 / L.length), nan, seam: Math.abs(L[0] - L[L.length - 1]), step, ms: performance.now() - t0, pcm: btoa(s) }
    }, [kind, k])
    const ok = !r.nan && r.peak > 0.02 && r.peak < 1 && (kind === 'effect' || r.seam <= r.step); if (!ok) bad++
    console.log(`${ok ? 'ok ' : 'BAD'} ${kind} ${k.padEnd(12)} ${r.secs.toFixed(1)}s peak ${r.peak.toFixed(2)} rms ${r.rms.toFixed(3)} seam ${r.seam.toFixed(4)} (largest step ${r.step.toFixed(3)}) made in ${r.ms.toFixed(0)} ms`)
    if (out) {
      const d = Buffer.from(r.pcm, 'base64'), h = Buffer.alloc(44); h.write('RIFF'); h.writeUInt32LE(36 + d.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22)
      h.writeUInt32LE(r.rate, 24); h.writeUInt32LE(r.rate * 4, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(d.length, 40)
      fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(path.join(out, `${kind}_${k}.wav`), Buffer.concat([h, d]))
    }
  }
  await b.close(); process.exit(bad ? 1 : 0)
})()
