// Visual-diff capture for apps/web. Usage:
//   NODE_PATH=$(npm root -g) node shoot.cjs <baseUrl> <outDir> [widths=375,390,768,1440,1920]
// Deterministic: reduced motion forced, fixed demo passport, cookie choice saved, desktop device, fonts awaited, scroll pass for reveals.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PAGES = [
  ['landing-guest', '/', false],
  ['landing-withpet', '/', true],
  ['explore', '/explore', true],
  ['fresh-food', '/fresh-food', true],
  ['services', '/services', true],
  ['marketplace', '/marketplace', true],
  ['order', '/orders/00000000-0000-0000-0000-000000000000', true],
  ['not-found', '/nope', true],
];

(async () => {
  const [base, out, w = '360,375,390,768,1366,1440,1920'] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  for (const width of w.split(',').map(Number)) {
    for (const [name, url, withPet] of PAGES) {
      const ctx = await b.newContext({ viewport: { width, height: 900 }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
      await ctx.addInitScript(`
        localStorage.setItem('dz.tweaks', JSON.stringify({ forceReducedMotion: true, device: 'Desktop' }));
        ${withPet ? `localStorage.setItem('dz.passport', JSON.stringify({ name: 'Bruno', type: 'dog', breed: 'Labrador Retriever', created_at: '' }));` : ''}
        // A saved cookie choice (all optional categories off) so the consent banner stays out of the baselines.
        localStorage.setItem('dz_consent', JSON.stringify({ v: 1, analytics: false, marketing: false, ts: Date.now() }));
        Math.random = () => 0.42;
        // Full-page capture makes Chrome fire a transient resize with innerWidth = 1 before restoring the width.
        // Width-driven layouts (useNarrow's hysteresis, header measurements) would react to it mid-capture and
        // flake (768 footer turning into the phone accordion, 1920 header offset), so the capture ignores it.
        addEventListener('resize', (e) => { if (innerWidth < 50) e.stopImmediatePropagation(); }, true);
      `);
      const p = await ctx.newPage();
      await p.route(/i\.ytimg\.com|youtube/, (r) => r.abort());
      await p.goto(base + url, { waitUntil: 'networkidle' });
      await p.evaluate(async () => {
        await document.fonts.ready;
        for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 30)); }
        window.scrollTo(0, 0);
        document.querySelectorAll('[aria-label="Preview tweaks"], button').forEach((el) => { if (el.textContent === 'Tweaks') el.style.visibility = 'hidden'; });
        document.querySelectorAll('img').forEach((i) => { i.loading = 'eager'; });
      });
      // Full-page captures don't paint content-visibility:auto blocks far from the viewport (real visitors get them
      // painted as they scroll near), so deferred blocks are forced visible for the capture only.
      await p.addStyleTag({ content: '.dz-defer, .dz-defer-card { content-visibility: visible !important; }' });
      await p.waitForLoadState('networkidle');
      await p.waitForTimeout(700);
      await p.screenshot({ path: path.join(out, `${name}@${width}.png`), fullPage: true });
      await ctx.close();
    }
  }
  await b.close();
  console.log('captured', fs.readdirSync(out).length, 'screenshots in', out);
})();
