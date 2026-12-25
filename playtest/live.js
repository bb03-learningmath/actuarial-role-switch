// node playtest/live.js <rig base> <new game name>  -- keeps one office tab open while the rig plays, and checks music, effects and page updates
const { chromium } = require('playwright'), { execFileSync } = require('child_process'), path = require('path')
;(async () => {
  const [, , base, name] = process.argv, rig = (...a) => execFileSync('python', [path.join(__dirname, 'rig.py'), base, name, ...a], { encoding: 'utf8' })
  const shots = process.argv[4]; let bad = 0
  const ok = (what, cond, more = '') => { if (!cond) bad++; console.log(cond ? 'ok ' : 'BAD', what, more) }
  rig('new', '5'); rig('play')
  const b = await chromium.launch({ args: ['--autoplay-policy=user-gesture-required'], ignoreDefaultArgs: ['--mute-audio'] })
  const cx = await b.newContext({ viewport: { width: 1366, height: 768 } }), p = await cx.newPage(), url = 'file://' + path.resolve(base, 'games', name, 'office.html')
  p.on('pageerror', (e) => ok('script error', false, String(e)))
  const spy = (q) => q.evaluate(() => { window.log = []; for (const [k, f] of Object.entries(officeSound.FX)) { const g = f[2]; f[2] = (...a) => { log.push(k); g(...a) } } })
  const state = (q = p) => q.evaluate(() => officeSound.state()), took = (q = p) => q.evaluate(() => log.splice(0).join(' '))
  const until = async (f, ms = 12000) => { const t = Date.now(); while (Date.now() - t < ms) { if (await f()) return true; await p.waitForTimeout(150) } return false }
  await p.goto(url); await spy(p)
  ok('silent until a click', (await state()).ctx !== 'running' && !(await state()).playing)
  await p.click('#sound-pill'); await p.click('[data-s=music]'); ok('music starts on the floor tune', await until(async () => (await state()).playing === 'pricing')); await took()
  if (shots) await p.screenshot({ path: shots + '/sound_desktop.png' })
  await p.click('.words summary').catch(() => {}); ok('folding makes a sound', (await took()).includes('fold'))
  const step = async (cmds, scene, fx) => { rig(...cmds); let got = ''; const s = await until(async () => { got += ' ' + (await took()); return (await state()).playing === scene && fx.every((f) => got.includes(f)) }); ok(`${cmds.join(', ')} -> ${scene}`, s, `heard:${got} playing: ${(await state()).playing}`) }
  await step(['play'], 'pricing', ['again'])
  await step(['work next', 'play'], 'pricing', ['tick'])
  await step(['hint'], 'pricing', ['hint'])
  for (let i = 0; i < 6 && (await state()).playing !== 'boss'; i++) { rig('work next', 'play'); await until(async () => (await state()).playing === 'boss', 5000) }
  ok('boss tune when the boss is next', (await state()).playing === 'boss', await took())
  ok('the page followed without a reload', (await p.textContent('#page')).includes('BOSS') && (await p.evaluate(() => Array.isArray(log))))
  await step(['work all', 'play'], 'boss', ['ask'])
  await step(['card 1'], 'boss', ['card'])
  await step(['play'], 'pricing', ['boss', 'levelup'])
  await step(['skip 4'], 'signoff', []); await took()
  await step(['review'], 'pricing', ['stamp'])
  await step(['switch claims'], 'claims', ['lift'])
  await p.click('.gallery-link').catch(() => rig('play')); await p.waitForURL('**/gallery.html', { timeout: 4000 }).catch(() => {})
  if (!p.url().includes('gallery')) await p.goto(url.replace('office', 'gallery'))
  const g0 = (await state()).playing; await p.mouse.click(5, 300); ok('gallery tune', await until(async () => (await state()).playing === 'gallery'), g0 ? 'without a click' : 'after a click')
  await p.click('a.next'); await p.waitForURL('**/office.html'); await p.mouse.click(5, 400); ok('back on the floor', await until(async () => (await state()).playing === 'claims'))
  await spy(p); const q = await cx.newPage(); await q.goto(url); await spy(q); await q.mouse.click(5, 400)
  ok('a second tab takes over', await until(async () => (await state(q)).playing === 'claims' && !(await state(p)).playing))
  await q.close(); await p.mouse.click(5, 400); ok('and hands back', await until(async () => (await state()).playing === 'claims')); await took()
  await p.click('#sound-pill'); await p.click('[data-s=music]'); ok('music off', await until(async () => !(await state()).playing))
  await p.click('[data-s=fx]'); await p.waitForTimeout(100); await took(); rig('play'); await p.waitForTimeout(3000); ok('effects off means silent', !(await took()))
  if (shots) { await p.setViewportSize({ width: 390, height: 844 }); await p.screenshot({ path: shots + '/sound_phone.png' }) }
  await b.close(); console.log(bad ? `${bad} BAD` : 'all ok'); process.exit(bad ? 1 : 0)
})()
