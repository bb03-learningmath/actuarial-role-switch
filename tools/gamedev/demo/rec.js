// node rec.js <html> <framesdir> [fps] [dur] [only-times...]
const { chromium } = require('playwright');
const [html, dir, fps = 30, dur = 20, ...only] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5 });
  await p.goto('file://' + html); await p.waitForTimeout(500);
  const times = only.length ? only.map(Number) : [...Array(Math.round(fps * dur)).keys()].map(i => i / fps);
  let i = 0;
  for (const t of times) {
    await p.evaluate(t => setTime(t), t);
    await p.waitForFunction(() => [...document.images].every(im => im.complete && im.naturalWidth));
    if (!i) await p.waitForTimeout(300);
    await p.screenshot({ path: `${dir}/f${String(i++).padStart(4, '0')}.png` });
  }
  await b.close();
})();
