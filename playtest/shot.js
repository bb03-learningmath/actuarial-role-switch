// node playtest/shot.js <page.html> <out.png> desktop|phone  -- full-page screenshot plus simple layout checks
const { chromium } = require('playwright')
;(async () => {
  const [, , file, out, size] = process.argv
  const b = await chromium.launch()
  const p = await b.newPage({ viewport: size === 'phone' ? { width: 390, height: 844 } : { width: 1366, height: 768 } })
  const errs = []
  p.on('pageerror', (e) => errs.push(String(e)))
  await p.goto('file://' + file)
  const r = await p.evaluate(() => ({ w: document.documentElement.scrollWidth, v: innerWidth, h: document.documentElement.scrollHeight,
    small: [...document.querySelectorAll('svg text')].map((t) => t.getBoundingClientRect().height).filter((h) => h > 0 && h < 9).length }))
  await p.screenshot({ path: out, fullPage: true })
  console.log(`page ${r.w}x${r.h} in a ${r.v}px window${r.w > r.v ? ' (SCROLLS SIDEWAYS)' : ''}; drawing labels under 9px tall: ${r.small}; script errors: ${errs.length}`)
  await b.close()
})()
