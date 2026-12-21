// node parts.js <capdir> : element screenshots of office snapshots for the video
const { chromium } = require('playwright');
const dir = process.argv[2], key = process.argv[3] || 'Pricing · A1';
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1120, height: 900 }, deviceScaleFactor: 2 });
  const shot = async (html, sel, out) => {
    await p.goto('file://' + dir + '/' + html);
    const el = p.locator(sel).first();
    await el.screenshot({ path: dir + '/' + out });
  };
  const card = h => `.card:has(h2:text-is("${h}"))`;
  await shot('o1.html', 'svg.building', 'img_building0.png');
  await shot('o2.html', 'svg.plan', 'img_plan2.png');
  await shot('o4.html', card('Latest comic'), 'img_comic4.png');
  await shot('o4.html', 'svg.building', 'img_building4.png');
  await shot('office_A.html', 'svg.building', 'img_buildingA.png');
  await shot('office_B.html', 'svg.building', 'img_buildingB.png');
  await shot('office_B.html', card('Latest comic'), 'img_comicB.png');
  await shot('office_B.html', card('Staff ID, stickers and passport'), 'img_passport.png');
  await shot('office_B.html', card('Inbox'), 'img_inboxB.png');
  await p.goto('file://' + dir + '/g4.html');
  await p.locator('figure.strip').filter({ hasText: key + ' begins' }).first().screenshot({ path: dir + '/img_strip0.png' });
  await p.locator('figure.strip').filter({ hasText: key + ' cleared' }).first().screenshot({ path: dir + '/img_strip1.png' });
  await p.goto('file://' + dir + '/office_B.html');
  await p.locator('figure.strip').first().screenshot({ path: dir + '/img_stripB.png' });
  await p.screenshot({ path: dir + '/img_officeB_full.png', fullPage: true });
  await b.close();
})();
