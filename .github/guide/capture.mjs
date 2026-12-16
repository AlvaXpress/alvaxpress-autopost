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

    const info = async (tag) => { try { console.log('STEP', tag, page.url(), JSON.stringify(await page.evaluate(() => ({ btn: [...document.querySelectorAll('button, [role=button], label, [role=radio]')].map((e) => { const r = e.getBoundingClientRect(); return (e.innerText || e.getAttribute('aria-label') || '').trim().slice(0, 24) + '@' + Math.round(r.y + scrollY) + (getComputedStyle(e).position === 'fixed' ? 'F' : '') + (e.disabled ? 'D' : '') + (e.getAttribute('aria-pressed') ? 'p' + e.getAttribute('aria-pressed') : ''); }).filter((x) => !/^@/.test(x)).slice(0, 34), html: (() => { const b = [...document.querySelectorAll('button')].find((e) => /onion pink|yellow/i.test(e.innerText || e.getAttribute('aria-label') || '')); return b ? b.parentElement.parentElement.outerHTML.slice(0, 1500) : ''; })(), add: (() => { const b = [...document.querySelectorAll('button')].find((e) => /add to (cart|bag)/i.test(e.innerText)); return b ? b.outerHTML.slice(0, 400) + ' parentpos=' + getComputedStyle(b.parentElement).position : 'none'; })() })))); } catch {} };
    const byText = (re, sel = 'button, a, [role=button], label') => page.locator(sel).filter({ hasText: re });
    const firstVis = async (loc) => { const n = Math.min(await loc.count(), 30); for (let i = 0; i < n; i++) { const l = loc.nth(i); if (await l.isVisible().catch(() => false)) return l; } return null; };

    // search: tap the box, type, then see the results
    let term = terms[0]; const q = await firstVis(page.locator('input[type=search], input[name=q], input[placeholder*="earch"]'));
    if (q) {
      await q.click().catch(() => {}); await q.fill(''); await q.type(term, { delay: 70 }); await sleep(1500);
      out.steps.search = { box: await box(q), term, shot: { page: jpg(await page.screenshot({ type: 'jpeg', quality: 82 })), h: VH } };
      await q.press('Enter').catch(() => {}); await settle(2500);
    }
    const PL = 'a[href*="/product/"]';
    const countP = async () => page.locator(PL + ' img').count();
    if ((await countP()) < 2) { for (const t of terms) { await page.goto(new URL('/search?q=' + encodeURIComponent(t), url).href).catch(() => {}); await settle(2500); if ((await countP()) >= 2) { term = t; break; } } if (out.steps.search) out.steps.search.term = term; }
    if ((await countP()) < 2) { await page.goto(new URL('/products', url).href); await settle(2500); }
    await dismiss(); await info('results');

    // results: pick a product with a picture among the first few and open it
    const cards = page.locator(PL).filter({ has: page.locator('img') }); const nC = await cards.count();
    if (!nC) throw new Error('no products in the search results');
    const idx = [...Array(Math.min(nC, 8)).keys()];
    for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
    const resShot = await shoot({ maxH: 3600 });
    const ADD = /add to (cart|bag)/i;
    let opened = false;
    for (const i of idx.slice(0, 4)) {
      const pic = cards.nth(i); const pb = await box(pic);
      await pic.click().catch(() => {}); await settle(2500); await dismiss();
      if (/\/product\//.test(page.url()) && await firstVis(byText(ADD, 'button'))) { out.steps.results = { shot: resShot, card: pb }; opened = true; break; }
      await page.goBack().catch(() => {}); await settle(1500);
    }
    if (!opened) throw new Error('could not open a product that can be added to the cart');
    await info('product');
    out.steps.product = { name: ((await page.locator('h1').first().textContent().catch(() => '')) || '').trim() };

    // product page: look at photos and details, choose a size (and colour) and add to cart
    await page.evaluate(() => document.querySelectorAll('button').forEach((b) => { if (/add to (cart|bag)|buy now/i.test(b.innerText)) b.style.opacity = '1'; })); // the shop greys these out for automated browsers only
    const prodShot = await shoot();
    const SZ = /^\s*(XXS|XS|S|M|L|XL|XXL|XXXL|[2-6]XL|Free ?Size|\d{2})\s*$/i;
    const sizeL = await firstVis(page.locator('button:not([disabled]), label, [role=radio]').filter({ hasText: SZ }).nth(1)) || await firstVis(page.locator('button:not([disabled]), label, [role=radio]').filter({ hasText: SZ }));
    let sb = null;
    if (sizeL) { await sizeL.scrollIntoViewIfNeeded().catch(() => {}); sb = await box(sizeL); out.steps.product.size = ((await sizeL.textContent()) || '').trim(); await sizeL.click().catch(() => {}); await sleep(600); }
    console.log('DEBUG colour:', await page.evaluate(() => { const t = [...document.querySelectorAll('*')].find((e) => e.children.length < 3 && /^\s*Colou?r\s*:/i.test(e.textContent || '')); return t ? t.parentElement.outerHTML.replace(/srcset="[^"]*"/g, '').slice(0, 2500) : 'none'; }));
    console.log('DEBUG adds:', JSON.stringify(await page.evaluate(() => [...document.querySelectorAll('button')].filter((b) => /add to (cart|bag)|buy now/i.test(b.innerText)).map((b) => [b.innerText.trim(), Math.round(b.getBoundingClientRect().y + scrollY), b.disabled, getComputedStyle(b).opacity]).slice(0, 6))));
    const sg = await firstVis(page.locator('[role=group][aria-label*="size" i] button:not([disabled]), [role=radiogroup][aria-label*="size" i] [role=radio]'));
    if (sg) { await sg.scrollIntoViewIfNeeded().catch(() => {}); sb = await box(sg); out.steps.product.size = ((await sg.textContent()) || '').trim(); await sg.click().catch(() => {}); await sleep(700); }
    console.log('DEBUG groups:', JSON.stringify(await page.evaluate(() => [...document.querySelectorAll('[role=group],[role=radiogroup]')].map((g) => (g.getAttribute('aria-label') || '') + ':' + g.querySelectorAll('button,[role=radio]').length))));
    const free = await firstVis(byText(/^\s*free ?size\s*$/i, 'button, label, [role=radio]')); if (free) { sb = sb || await box(free); await free.click().catch(() => {}); await sleep(500); }
    await page.waitForFunction(() => [...document.querySelectorAll('button')].some((b) => /add to (cart|bag)/i.test(b.innerText) && !b.disabled && getComputedStyle(b).opacity !== '0.5'), null, { timeout: 8000 }).catch(() => console.log('DEBUG add stays disabled'));
    const addL = await firstVis(page.locator('button:not([disabled])').filter({ hasText: ADD })) || await firstVis(byText(ADD, 'button')); await addL.scrollIntoViewIfNeeded().catch(() => {}); const ab = await box(addL);
    out.steps.product = { ...out.steps.product, shot: prodShot, sizeBox: sb, colorBox: null, addBox: ab };
    out.steps.picked = { shot: await shoot(), addBox: ab, sizeBox: sb };
    await addL.click().catch(() => {}); await sleep(2000); await info('after add');
    await page.goto(new URL('/cart', url).href); await settle(2500); await dismiss(); await info('cart');
    const empty = await page.getByText(/bag is empty|cart is empty/i).count().catch(() => 0); console.log('DEBUG cart empty:', !!empty);
    const go = empty ? null : await firstVis(byText(/check ?out|proceed|place order|continue/i, 'button, a'));
    const gb = go ? await go.boundingBox() : null;
    const sec = await firstVis(page.getByText(/100% Secure Checkout/i)); const secBox = sec ? await box(sec) : null;  // footer: UPI / VISA / Mastercard / RuPay / PayU badges
    out.steps.cart = { shot: await shoot({ maxH: secBox ? Math.max(2400, Math.ceil(secBox.top + 400)) : 2400 }), goBox: null, empty: !!empty, secBox };
    if (gb) { const sy = 0; out.steps.cart.goBox = { x: gb.x + gb.width / 2, y: gb.y + sy + gb.height / 2, top: gb.y }; }
    // desmon, 16 Dec 2026: the shop now takes online payment. Open checkout (never submit anything: no order, no details typed)
    // and capture the delivery + payment page, so the reel can show the real checkout and payment step.
    try {
      if (go) { await go.click().catch(() => {}); await settle(3000); }
      if (!/checkout/i.test(page.url())) { await page.goto(new URL('/checkout', url).href).catch(() => {}); await settle(3000); }
      await dismiss(); await info('checkout');
      console.log('DEBUG checkout text:', JSON.stringify((await page.evaluate(() => document.body.innerText)).slice(0, 1500)));
      const otp = await firstVis(page.locator('input[type=tel], input[placeholder*="mobile" i]'));
      out.steps.checkout = { url: page.url(), shot: await shoot({ full: false }), otpBox: otp ? await box(otp) : null, login: /log ?in/i.test(await page.evaluate(() => document.body.innerText)) };
    } catch (e) { console.log('DEBUG checkout failed:', String(e.message).slice(0, 200)); }
  } catch (e) {
    try { console.log('DEBUG url:', page.url(), '| title:', await page.title()); console.log('DEBUG info:', JSON.stringify(await page.evaluate(() => ({ pc: document.querySelectorAll('article.pc').length, q: !!document.querySelector('#q'), inputs: [...document.querySelectorAll('input')].map((i) => [i.id, i.type, i.placeholder, i.className].join('|')).slice(0, 8), links: [...new Set([...document.querySelectorAll('a[href]')].map((a) => a.getAttribute('href')))].slice(0, 40), classes: [...new Set([...document.querySelectorAll('main *, #app *, body > div *')].map((e) => e.tagName.toLowerCase() + '.' + String(e.className).split(' ')[0]))].slice(0, 80), text: document.body.innerText.slice(0, 1200) })))); } catch {}
    if (debugDir) { try { const fs = await import('node:fs'); fs.mkdirSync(debugDir, { recursive: true }); fs.writeFileSync(debugDir + '/page.html', await page.content()); fs.writeFileSync(debugDir + '/url.txt', page.url()); await page.screenshot({ path: debugDir + '/page.png', fullPage: true }); } catch {} }
    throw e;
  } finally {
    // leave the cart empty again (the cart lives only in this throwaway browser anyway)
    await browser.close().catch(() => {});
  }
  return out;
}
