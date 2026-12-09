// Makes one product reel (colourful transitions, hook, price, music) and publishes it through the store.
// Runs on GitHub Actions twice a day. Needs: SITE, ADMIN_PASSWORD, SLOT (m|e), Playwright + ffmpeg.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { createRequire } from 'node:module';
const require = createRequire(import.meta.url); const { chromium } = require('playwright');
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.resolve(HERE, '../..');
const SITE = (process.env.SITE || 'https://alvaxpress.store').replace(/\/$/, ''), PW = process.env.ADMIN_PASSWORD || '';
const SLOT = process.env.SLOT === 'e' ? 'e' : process.env.SLOT === 'm' ? 'm' : (new Date().getUTCHours() < 8 ? 'm' : 'e');
const FPS = 30, W = (process.env.WORK || '/tmp/reel-work');
const TRACKS = [["funk-it-up","Music: Funk It Up by Agus Alvarez (freetouse.com)"],["happy-avanti","Music: Happy by Avanti (freetouse.com)"],["eastbound","Music: Eastbound by Burgundy X (freetouse.com)"],["journey","Music: Journey by Roa (chosic.com)"],["happy-and-fun","Music: Happy and Fun by Alex-Productions (chosic.com)"],["happy-clappy-ukulele","Music: Happy Clappy Ukulele by Shane Ivers (silvermansound.com)"],["summer-madness","Music: Summer Madness by ROA (chosic.com)"]];
const adm = async (b) => { const r = await fetch(SITE + '/api/admin', { method: 'POST', headers: { 'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github' }, body: JSON.stringify(b) }); const j = await r.json().catch(() => ({})); if (r.status === 423) { console.log('Emergency lock is ON - stopping.'); process.exit(0); } if (!r.ok) throw new Error((j.error || r.status) + ''); return j; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let CUR = { name: '', pid: '' };
const report = async (ok, err) => { try { await adm({ action: 'autoReport', ok, err, name: CUR.name, pid: CUR.pid, slot: SLOT }); } catch (e) { console.log('could not report', e.message); } };
process.on('uncaughtException', async (e) => { console.error(e); await report(false, String(e && e.message || e)); process.exit(1); });
process.on('unhandledRejection', async (e) => { console.error(e); await report(false, String(e && e.message || e)); process.exit(1); });
if (!PW) { console.error('ADMIN_PASSWORD secret is missing in GitHub (Settings, Secrets and variables, Actions).'); process.exit(1); }

// 1. choose a product that was not posted recently
const prods = await (await fetch(SITE + '/api/products')).json(); const list = Array.isArray(prods) ? prods : prods.items || [];
const q = (await adm({ action: 'socialGet' })).q || []; const recent = new Set(q.filter((x) => x.pid).slice(-24).map((x) => x.pid));
const EXT = /^https:\/\/(cdn\.shescale\.in|she-scale\.s3\.ap-south-1\.amazonaws\.com|dashboard\.getprintx\.com)\//; // supplier pictures that are safe to download
const usable = (u) => typeof u === 'string' && (u.startsWith('/') || EXT.test(u));
const catsOf = (p) => p.cats || p.categories || [];
const ok = list.filter((p) => !p.isDig && !p.draft && p.images && usable(p.images[0]) && !(p.stock !== null && p.stock !== undefined && p.stock <= 0) && !catsOf(p).includes('digital'));
const isFav = (p) => !!(p.ss || p.gpxp || catsOf(p).includes('shescale')); // SheScale and GetPrintX: many colours and products
if (!ok.length) { console.error('No products with stored pictures.'); process.exit(1); }
let pool = ok.filter((p) => !recent.has(p.id)); if (!pool.length) pool = ok;
const fav = pool.filter(isFav); if (fav.length && Math.random() < 0.8) pool = fav; // most posts come from SheScale and GetPrintX
let p, slides6 = [];
for (let tries = 0; tries < 6 && !slides6.length; tries++) {
  p = pool[Math.floor(Math.random() * pool.length)];
  CUR = { name: p.name, pid: p.id };
  console.log('Product:', p.name, '| slot', SLOT, isFav(p) ? '| SheScale/GetPrintX' : '');
  // 2. every picture and colour of that product
  const seen = new Set(), slides = []; const add = (src, label, hex) => { if (!usable(src) || seen.has(src)) return; seen.add(src); slides.push({ src, label: label || '', hex: hex || '' }); };
  (p.images || []).slice(0, 3).forEach((u) => add(u)); Object.entries(p.colorImages || {}).forEach(([c, o]) => add(typeof o === 'string' ? o : o && (o.front || Object.values(o)[0]), c, (p.colorHex || {})[c])); (p.images || []).slice(3, 6).forEach((u) => add(u));
  for (const s of slides) { if (slides6.length >= 6) break; try { const r = await fetch(s.src.startsWith('/') ? SITE + s.src : s.src); if (!r.ok) throw new Error('HTTP ' + r.status); const ct = r.headers.get('content-type') || 'image/jpeg'; if (!/^image\//.test(ct)) throw new Error('not an image'); s.src = 'data:' + ct + ';base64,' + Buffer.from(await r.arrayBuffer()).toString('base64'); slides6.push(s); } catch (e) { console.log('skipped picture', String(s.src).slice(0, 80), String(e.message || e)); } }
  if (!slides6.length) { console.log('no usable pictures for', p.name, ', trying another product'); pool = pool.filter((x) => x.id !== p.id); if (!pool.length) pool = ok; }
}
if (!slides6.length) throw new Error('no usable pictures found');
const logo = 'data:image/png;base64,' + fs.readFileSync(path.join(ROOT, 'app-192.png')).toString('base64');
const [tid, credit] = TRACKS[Math.floor(Math.random() * TRACKS.length)];

// 3. draw every frame in a browser, then encode with ffmpeg (H.264 + AAC, which Instagram accepts)
fs.rmSync(W, { recursive: true, force: true }); fs.mkdirSync(W + '/fr', { recursive: true });
const br = await chromium.launch(); const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } }); pg.on('pageerror', (e) => console.log('PAGEERR', e));
await pg.goto('file://' + path.join(HERE, 'reel_page.html'));
const g = await pg.evaluate(([pr, slot, cr]) => window.gen(pr, slot, cr), [p, SLOT, credit]);
const T = await pg.evaluate((d) => window.setup(d), { slides: slides6, logo, hook: g.hook, name: p.name, price: '₹' + Number(p.price).toLocaleString('en-IN'), pal: g.pal, tr: g.tr });
const N = Math.round(T * FPS); console.log('Frames', N, 'seconds', T.toFixed(1));
for (let i = 0; i < N; i++) { await pg.evaluate((t) => window.frame(t), i / FPS); await pg.screenshot({ path: `${W}/fr/f${String(i).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 90 }); }
await pg.evaluate(() => window.cover()); await pg.screenshot({ path: W + '/cover.jpg', type: 'jpeg', quality: 92 });
await br.close();
const dur = 80, off = Math.floor(Math.random() * Math.max(1, dur - T - 2));
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', W + '/fr/f%04d.jpg', '-ss', String(off), '-i', path.join(ROOT, 'music', tid + '.mp3'), '-t', String(T), '-af', `afade=t=in:st=0:d=0.6,afade=t=out:st=${(T - 1.6).toFixed(2)}:d=1.6,volume=0.85`, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-r', String(FPS), '-c:a', 'aac', '-b:a', '128k', '-ar', '44100', '-shortest', '-movflags', '+faststart', W + '/reel.mp4']);
const mp4 = fs.readFileSync(W + '/reel.mp4'); console.log('Video bytes', mp4.length);
if (mp4.length > 28e6) throw new Error('video too big');

// 4. hand it to the store and let it publish
const cover = 'data:image/jpeg;base64,' + fs.readFileSync(W + '/cover.jpg').toString('base64');
const add1 = await adm({ action: 'socialAdd', kind: 'reel', img: cover, cap: g.cap, at: Date.now() - 1000, name: p.name, pid: p.id });
const CH = 525000, n = Math.ceil(mp4.length / CH);
for (let i = 0; i < n; i++) await adm({ action: 'socialVidPut', id: add1.id, i, data: mp4.subarray(i * CH, (i + 1) * CH).toString('base64') });
await adm({ action: 'socialVidDone', id: add1.id, n });
console.log('Uploaded', add1.id, 'in', n, 'pieces');
let st = '';
for (let k = 0; k < 14; k++) {
  await fetch(SITE + '/api/socialrun', { method: 'POST' }).catch(() => null); await sleep(k < 1 ? 5000 : 30000);
  const x = ((await adm({ action: 'socialGet' })).q || []).find((y) => y.id === add1.id); st = x ? x.st : 'gone'; console.log('status', st, x && x.err ? x.err : '');
  if (st === 'posted') break; if (st === 'failed' || st === 'missed') { console.error('FAILED:', x.err); await report(false, x.err || st); process.exit(2); }
}
if (st === 'posted') await report(true, ''); else { console.error('Not finished in time; the next scheduled run will keep trying.'); await report(false, 'Instagram was still processing the video after 7 minutes. It will be published when ready, check Instagram.'); }
