// Opens the live shop on a phone-sized screen like a shopper and takes a screenshot at every step:
// home, search (with suggestions), results, product, size, add to cart, cart. Nothing is ordered.
// Visitor analytics calls are blocked so this visit does not count in the shop's stats.
import { chromium } from 'playwright-core';

const VW = 390, VH = 844;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function capture({ url, terms, chrome, debugDir }) {
  const browser = await chromium.launch({ executablePath: chrome, args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const ctx = await browser.newContext({ viewport: { width: VW, height: VH }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: 'en-IN', userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 AlvaXGuideReel' });
  await ctx.route(/\/api\/ev\b|google-analytics|googletagmanager|facebook\.net|connect\.facebook|clarity\.ms|doubleclick/, (r) => r.abort());
  const page = await ctx.newPage();
  const out = { steps: {} };
  const settle = async (ms = 1500) => { await page.waitForLoadState('networkidle', { timeout: 15000 }).catch(() => {}); await sleep(ms); };
  const vis = async (sel) => { const l = page.locator(sel).first(); return (await l.count()) && (await l.isVisible().catch(() => false)) ? l : null; };
  const dismiss = async () => { for (const s of ['#ckRej', '#annx', '#cbX', '#close']) { const l = await vis(s); if (l && s !== '#close') await l.click({ timeout: 2000 }).catch(() => {}); } await page.keyboard.press('Escape').catch(() => {}); await sleep(300); };
  const box = async (loc) => { const b = await loc.boundingBox(); const sy = await page.evaluate(() => scrollY); return b ? { x: b.x + b.width / 2, y: b.y + sy + b.height / 2, top: b.y + sy, left: b.x, w: b.width, h: b.height } : null; };
  const jpg = (buf) => 'data:image/jpeg;base64,' + buf.toString('base64');
  // fixed header and bottom bar are captured once and laid over the scrolling page, like a real phone
  async function shoot({ full = true, maxH = 5200 } = {}) {
    await page.evaluate(() => scrollTo(0, 0)); await sleep(500);
    if (!full) return { page: jpg(await page.screenshot({ type: 'jpeg', quality: 82 })), h: VH };
    const f = await page.evaluate((vh) => {
      let top = 0, bot = 0; const els = [];
      for (const e of document.querySelectorAll('body *')) { const cs = getComputedStyle(e); if (cs.position !== 'fixed' && cs.position !== 'sticky') continue; if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) continue; const r = e.getBoundingClientRect(); if (r.width < 200 || r.height < 8 || r.height > 260) continue;
        if (r.top <= 2 && r.bottom > 0) { top = Math.max(top, r.bottom); els.push(e); } else if (r.bottom >= vh - 2 && r.top < vh) { bot = Math.max(bot, vh - r.top); els.push(e); } }
      window.__fx = els; return { top: Math.ceil(top), bot: Math.ceil(bot), h: document.documentElement.scrollHeight };
    }, VH);
    const topImg = f.top ? jpg(await page.screenshot({ type: 'jpeg', quality: 85, clip: { x: 0, y: 0, width: VW, height: f.top } })) : null;
    const botImg = f.bot ? jpg(await page.screenshot({ type: 'jpeg', quality: 85, clip: { x: 0, y: VH - f.bot, width: VW, height: f.bot } })) : null;
    await page.evaluate(() => window.__fx.forEach((e) => { e.dataset.gv = e.style.visibility; e.style.visibility = 'hidden'; }));
    const h = Math.min(f.h, maxH);
    const pg = jpg(await page.screenshot({ type: 'jpeg', quality: 80, fullPage: true, clip: { x: 0, y: 0, width: VW, height: h } }));
    await page.evaluate(() => window.__fx.forEach((e) => { e.style.visibility = e.dataset.gv || ''; }));
    return { page: pg, top: topImg, bot: botImg, h, topH: f.top, botH: f.bot };
  }

  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 }); await settle(3000); await dismiss();
    out.steps.home = { shot: await shoot() };

    // search: tap the box, type, see suggestions, then see all results
    let term = '', q = await vis('#q') || await vis('input[type=search]');
    for (const t of terms) {
      if (q) { await q.click().catch(() => {}); await q.fill(''); await q.type(t, { delay: 60 }); await sleep(1200); }
      const n = await page.locator('#sug a[href*="/p/"], #sug a[href*="/product/"]').count().catch(() => 0);
      if (n >= 2 || !q) { term = t; break; }
    }
    if (!term) term = terms[0];
    if (q) {
      const qb = await box(q);
      out.steps.search = { box: qb, term, shot: { page: jpg(await page.screenshot({ type: 'jpeg', quality: 82 })), h: VH } };
      await q.press('Enter').catch(() => {}); await settle(2000);
    }
    if (!/shop\?q=|search/.test(page.url())) { await page.goto(new URL('/#/shop?q=' + encodeURIComponent(term), url).href); await settle(2500); }
    await dismiss();

    // results: pick an in-stock product among the first few and open it
    const cards = page.locator('article.pc'); const nC = await cards.count();
    if (!nC) throw new Error('no products in the search results');
    const idx = []; for (let i = 0; i < Math.min(nC, 8); i++) { if (!(await cards.nth(i).locator('button[disabled]').count())) idx.push(i); }
    if (!idx.length) idx.push(0);
    for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
    const resShot = await shoot({ maxH: 3600 });
    let opened = false;
    for (const i of idx.slice(0, 4)) {
      const pic = cards.nth(i).locator('a.pic, a').first(); await pic.scrollIntoViewIfNeeded().catch(() => {}); const pb = await box(pic);
      await pic.click().catch(() => {}); await settle(2500); await dismiss();
      const add = await vis('button[data-act="add"]');
      if (add) { out.steps.results = { shot: resShot, card: pb }; opened = true; break; }
      await page.goBack().catch(() => {}); await settle(1500);
    }
    if (!opened) throw new Error('could not open a product that can be added to the cart');
    out.steps.product = { name: (await page.locator('.pd h1').first().textContent().catch(() => '') || '').trim(), price: (await page.locator('#pdPr b').first().textContent().catch(() => '') || '').trim() };

    // product page: look at photos and details, choose a size (and colour) and add to cart
    const prodShot = await shoot();
    const size = page.locator('.pills[data-opt="size"] .pill:not([disabled])'), col = page.locator('.pills[data-opt="color"] .pill:not([disabled])');
    let sb = null, cb = null;
    if (await col.count()) { const c = col.first(); cb = await box(c); await c.click().catch(() => {}); await sleep(500); }
    if (await size.count()) { const n = await size.count(), s = size.nth(Math.min(1, n - 1)); sb = await box(s); out.steps.product.size = ((await s.textContent()) || '').trim(); await s.click().catch(() => {}); await sleep(500); }
    const addL = page.locator('button[data-act="add"]').first(), ab = await box(addL);
    out.steps.product = { ...out.steps.product, shot: prodShot, size: out.steps.product.size || '', sizeBox: sb, colorBox: cb, addBox: ab };
    out.steps.picked = { shot: await shoot(), addBox: ab, sizeBox: sb };
    await addL.click().catch(() => {}); await sleep(1500);
    if (!(await vis('#panel #lines'))) { const c = await vis('#cartBtn'); if (c) { await c.click().catch(() => {}); await sleep(1500); } }
    const go = await vis('#toDetails');
    out.steps.cart = { shot: { page: jpg(await page.screenshot({ type: 'jpeg', quality: 82 })), h: VH }, goBox: go ? await page.evaluate((b) => b, await go.boundingBox()) : null };
    if (out.steps.cart.goBox) { const g = out.steps.cart.goBox; out.steps.cart.goBox = { x: g.x + g.width / 2, y: g.y + g.height / 2 }; }
  } catch (e) {
    if (debugDir) { try { const fs = await import('node:fs'); fs.mkdirSync(debugDir, { recursive: true }); fs.writeFileSync(debugDir + '/page.html', await page.content()); fs.writeFileSync(debugDir + '/url.txt', page.url()); await page.screenshot({ path: debugDir + '/page.png', fullPage: true }); } catch {} }
    throw e;
  } finally {
    // leave the cart empty again (the cart lives only in this throwaway browser anyway)
    await browser.close().catch(() => {});
  }
  return out;
}
