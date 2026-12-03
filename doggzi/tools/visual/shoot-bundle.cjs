// One-off capture for the Christmas Bundle + Style A illustrations review (not part of the regular
// shoot.cjs PAGES loop, since these need interaction: opening the bundle modal and the booking
// drawer). Usage: node shoot-bundle.cjs <baseUrl> <outDir> [widths=360,390,1366,1920]
//
// Known Playwright/headless-Chromium quirk: when a page embeds many clip-path-heavy SVG <img>s at
// once (the Style A illustration grid), a single whole-page screenshot occasionally rasterizes a
// few of them as a hollow/broken shape — even though the SVG file itself and the live DOM paint are
// both correct (verified: opening the SVG standalone, and screenshotting any one <img> element on
// its own, both always render correctly). Capturing many of them together in one screenshot call is
// what triggers it, regardless of fullPage/scroll/GPU settings. Workaround: screenshot each
// illustration element individually (always correct) and composite those patches over the full-page
// capture at their real DOM position.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

/** Collect (position, pixels) for every illustration BEFORE the fullPage screenshot. Two passes on
 * purpose: elementHandle.screenshot() auto-scrolls its target into view, which would shift scrollY
 * out from under any boundingBox() read for a later element in the same loop — so every position is
 * read first (scroll pinned at 0,0), then every pixel buffer is captured in a second pass. */
async function collectIllustrationPatches(page, scope = '') {
  await page.evaluate(() => window.scrollTo(0, 0));
  const imgs = await page.$$(`${scope} img[src*="/style-a/"]`);
  const boxes = [];
  for (const img of imgs) {
    const box = await img.boundingBox();
    if (box && box.width >= 1 && box.height >= 1) boxes.push({ img, box });
  }
  const composites = [];
  for (const { img, box } of boxes) {
    const buf = await img.screenshot();
    composites.push({ input: buf, left: Math.round(box.x), top: Math.round(box.y) });
  }
  await page.evaluate(() => new Promise((r) => { window.scrollTo(0, 0); requestAnimationFrame(() => requestAnimationFrame(r)); }));
  return composites;
}

async function applyPatches(screenshotPath, composites) {
  if (!composites.length) return;
  const tmp = screenshotPath + '.tmp.png';
  await sharp(screenshotPath).composite(composites).toFile(tmp);
  fs.renameSync(tmp, screenshotPath);
}

(async () => {
  const [base, out, w = '360,390,1366,1920'] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  for (const width of w.split(',').map(Number)) {
    const ctx = await b.newContext({ viewport: { width, height: 900 }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
    await ctx.addInitScript(`
      localStorage.setItem('dz.tweaks', JSON.stringify({ forceReducedMotion: true, device: 'Desktop' }));
      localStorage.setItem('dz.passport', JSON.stringify({ name: 'Bruno', type: 'dog', breed: 'Labrador Retriever', created_at: '' }));
      Math.random = () => 0.42;
    `);
    const p = await ctx.newPage();

    // 1. Landing — strip visible.
    await p.goto(base + '/', { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    await p.waitForSelector('button[aria-haspopup="dialog"][aria-label*="Christmas Bundle"]', { timeout: 10000 });
    await p.waitForTimeout(300);
    await p.screenshot({ path: path.join(out, `landing-strip@${width}.png`), fullPage: false });

    // 2. Landing — bundle modal open.
    await p.click('button[aria-haspopup="dialog"][aria-label*="Christmas Bundle"]');
    await p.waitForSelector('[role="dialog"][aria-label="Christmas Bundle"]', { timeout: 10000 });
    await p.waitForTimeout(400);
    await p.screenshot({ path: path.join(out, `landing-bundle-modal@${width}.png`), fullPage: false });
    await p.keyboard.press('Escape');

    // 3. Services page. No manual scroll (keeps scrollY=0 so boundingBox() maps 1:1 onto the
    // fullPage screenshot's pixel coordinates for the composite patch below).
    await p.goto(base + '/services', { waitUntil: 'networkidle' });
    await p.evaluate(async () => {
      await document.fonts.ready;
      document.querySelectorAll('img').forEach((i) => { i.loading = 'eager'; });
      await Promise.all([...document.images].map((img) => img.decode().catch(() => undefined)));
    });
    await p.waitForTimeout(300);
    const servicesPatches = await collectIllustrationPatches(p);
    const servicesPath = path.join(out, `services@${width}.png`);
    await p.screenshot({ path: servicesPath, fullPage: true });
    await applyPatches(servicesPath, servicesPatches);

    // 4. Booking drawer — add a package to cart, then open the drawer.
    const addBtn = p.locator('button:has-text("Add +")').first();
    if (await addBtn.count()) {
      await addBtn.click();
      await p.waitForTimeout(400);
      const pill = p.locator('button[aria-label^="Open cart"]').first();
      if (await pill.count()) {
        await pill.click();
        await p.waitForSelector('[role="dialog"][aria-labelledby="bk-title"]', { timeout: 10000 });
        await p.waitForTimeout(400);
        // Only patch illustrations inside the drawer panel itself — ones sitting under the dimming
        // backdrop would need to be patched un-dimmed (visually inconsistent with the real capture)
        // to dodge the same raster bug, and the drawer's own content is what this shot is really for.
        const drawerPatches = await collectIllustrationPatches(p, '[role="dialog"]');
        const drawerPath = path.join(out, `booking-drawer@${width}.png`);
        await p.screenshot({ path: drawerPath, fullPage: false });
        await applyPatches(drawerPath, drawerPatches);
      }
    }

    await ctx.close();
  }
  await b.close();
  console.log('captured', fs.readdirSync(out).filter((f) => f.endsWith('.png')).length, 'screenshots in', out);
})();
