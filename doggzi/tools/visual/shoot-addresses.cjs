// Phase C verification: saved-addresses + map + PIN serviceability, on Marketplace checkout and
// Services booking. Usage: node shoot-addresses.cjs <baseUrl> <outDir> [widths=375,1440]
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const INIT = `
  localStorage.setItem('dz.tweaks', JSON.stringify({ forceReducedMotion: true, device: 'Desktop' }));
  localStorage.setItem('dz.passport', JSON.stringify({ name: 'Bruno', type: 'dog', breed: 'Labrador Retriever', created_at: '' }));
  localStorage.setItem('dz_consent', JSON.stringify({ v: 1, analytics: false, marketing: false, ts: Date.now() }));
`;

async function shootMarketplace(ctx, out, width) {
  const p = await ctx.newPage();
  await p.goto(ctx._base + '/marketplace', { waitUntil: 'networkidle' });
  await p.waitForTimeout(500);
  const add = p.locator('button:has-text("Add +")').first();
  await add.waitFor({ state: 'visible', timeout: 15000 });
  await add.click();
  await p.locator('button[aria-label^="Open cart"]').click();
  await p.waitForTimeout(300);
  await p.locator('button:has-text("Checkout")').click();
  await p.waitForTimeout(300);
  // Exercise the pincode-serviceability check (blurs the field, calls the geo service).
  const pin = p.locator('label:has-text("Pincode") input');
  await pin.fill('122002');
  await pin.blur();
  await p.waitForTimeout(600);
  await p.locator('label:has-text("House") input').fill('12 Sushant Lok Phase 1');
  await p.locator('label:has-text("Area") input').fill('Sushant Lok');
  await p.waitForTimeout(300);
  await p.screenshot({ path: path.join(out, `marketplace-address@${width}.png`) });
  await p.close();
}

async function shootBooking(ctx, out, width) {
  const p = await ctx.newPage();
  await p.goto(ctx._base + '/services', { waitUntil: 'networkidle' });
  await p.waitForTimeout(500);
  const add = p.locator('button:has-text("Add +")').first();
  await add.waitFor({ state: 'visible', timeout: 15000 });
  await add.click();
  await p.locator('button[aria-label^="Open cart"]').click();
  await p.waitForTimeout(300);
  await p.locator('button:has-text("Choose a slot")').click(); // cart -> slot
  await p.waitForTimeout(400);
  await p.locator('[role="group"][aria-label="Date"] button').first().click();
  await p.waitForTimeout(400);
  await p.locator('[role="group"][aria-label="Time"] button:not([disabled])').first().click();
  await p.locator('button:has-text("Continue")').click(); // slot -> address
  await p.waitForTimeout(300);
  const pin = p.locator('label:has-text("Pincode") input').first();
  await pin.fill('122002');
  await pin.blur();
  await p.waitForTimeout(600);
  await p.locator('label:has-text("House") input').first().fill('45 DLF Phase 3');
  await p.waitForTimeout(300);
  await p.screenshot({ path: path.join(out, `services-booking@${width}.png`) });
  await p.close();
}

(async () => {
  const [base, out, w = '375,1440'] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  for (const width of w.split(',').map(Number)) {
    const ctx = await b.newContext({ viewport: { width, height: width <= 500 ? 900 : 1000 }, deviceScaleFactor: 1, reducedMotion: 'reduce', geolocation: { latitude: 28.4595, longitude: 77.0266 }, permissions: ['geolocation'] });
    ctx._base = base;
    await ctx.addInitScript(INIT);
    try {
      await shootMarketplace(ctx, out, width);
    } catch (e) {
      console.error('marketplace flow failed at', width, e.message);
    }
    try {
      await shootBooking(ctx, out, width);
    } catch (e) {
      console.error('booking flow failed at', width, e.message);
    }
    await ctx.close();
  }
  await b.close();
  console.log('captured', fs.readdirSync(out).length, 'screenshots in', out);
})();
