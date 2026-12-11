// Makes one talking reel (AI voice + moving captions) from the Reel Studio Kit and posts it through the store.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
import { isCloth } from '../lib/cloth.mjs';
import { JOIN, detailLines, keywordHashtags, CTA, facts, lookNow, hookKeyword, ctaLines } from '../lib/caption.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.resolve(HERE, '../..');
const SITE = (process.env.SITE || 'https://alvaxpress.store').replace(/\/$/, ''), PW = process.env.ADMIN_PASSWORD || '';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const adm = async (b) => { let r; for (let k = 0; ; k++) { try { r = await fetch(SITE + '/api/admin', { method: 'POST', headers: { 'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github' }, body: JSON.stringify(b) }); break; } catch (e) { if (k >= 3) throw e; console.log('store connection dropped (' + String(e.cause && e.cause.code || e.message) + '), trying again'); await new Promise((z) => setTimeout(z, 5000 * (k + 1))); } } /* the AI clips take ~10 min, so the store closes the idle connection: retry on a fresh one */ const j = await r.json().catch(() => ({})); if (r.status === 423) { console.log('Emergency lock is ON - stopping.'); process.exit(0); } if (!r.ok) throw new Error((j.error || r.status) + ''); return j; };
let CUR = ''; const DRY = /^(1|yes|true)$/i.test(process.env.DRY || ''); // DRY: make the video only, post nothing, send no report email
const report = async (ok, err) => { if (DRY) return; try { await adm({ action: 'autoReport', ok, err, name: CUR, pid: prodPick ? prodPick.id : '', slot: SLOT }); } catch (e) { console.log('could not report', e.message); } };
process.on('uncaughtException', async (e) => { console.error(e); await report(false, String(e && e.message || e)); process.exit(1); });
process.on('unhandledRejection', async (e) => { console.error(e); await report(false, String(e && e.message || e)); process.exit(1); });
if (!PW) { console.error('ADMIN_PASSWORD secret is missing in GitHub.'); process.exit(1); }

const HR = new Date().getUTCHours();
const LG0 = ['hi', 'en'].includes(String(process.env.REEL_LANG || '').toLowerCase()) ? String(process.env.REEL_LANG).toLowerCase() : ['hi', 'en'][(Math.floor((Date.now() + 19800000) / 864e5) + (HR < 6 ? 0 : HR < 10 ? 1 : 2)) % 2]; // Hindi or English only (no Kannada), taking turns
let VN = process.env.KIND === 'verynice' || (process.env.EVENT === 'schedule' && HR >= 6 && HR < 10); // the 1:00 pm reel: VeryNice products only, with the offer price on the cover
const OFFER = process.env.KIND === 'offer'; // the festival / offer reel now only runs when started by hand; 9:00 am and 6:00 pm are SheScale / Alva Factory reels, 1:00 pm is the VeryNice reel
const isOff = (x) => /^Offer reel/.test(x.name || '');
if (process.env.EVENT === 'schedule') { // backup timers also fire: skip only if a reel of the same kind went out in the last 75 minutes (double-post guard)
  const q0 = (await adm({ action: 'socialGet' })).q || [];
  const hit = q0.find((x) => { const age = Date.now() - (x.done || x.at || 0); return x.kind === 'reel' && !/^(Story:|Carousel:|GSM tip:|Shop guide:)/.test(x.name || '') && isOff(x) === OFFER && (x.st === 'posted' || x.st === 'processing' || x.st === 'queued') && age >= 0 && age < 100 * 6e4; }); // only stops the backup timer (it fires about 40 minutes after the first one) from posting the same reel twice; nothing else blocks
  if (hit) { console.log('A reel was already posted recently - nothing to do.', JSON.stringify({ name: hit.name, st: hit.st, at: hit.at, done: hit.done })); process.exit(0); }
}
const SLOT = (OFFER || VN) ? 'v' : new Date().getUTCHours() < 8 ? 'm' : 'e';
const rupees = (n) => Number(n).toLocaleString('en-IN');
const dl = async (u) => { const r = await fetch(u.startsWith('/') ? SITE + u : u); if (!r.ok) throw new Error('HTTP ' + r.status); const ct = r.headers.get('content-type') || 'image/jpeg'; if (!/^image\//.test(ct)) throw new Error('not an image'); return 'data:' + ct + ';base64,' + Buffer.from(await r.arrayBuffer()).toString('base64'); };
const dims = (dataUri) => { try { const f = path.join(HERE, 'tmp_dim.img'); fs.writeFileSync(f, Buffer.from(dataUri.split(',')[1], 'base64')); const o = execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f]).toString().trim().split(','); fs.rmSync(f, { force: true }); return { w: +o[0], h: +o[1] }; } catch { return null; } };
let shadeMode = false, povMode = false, fullMode = false, hookKind = '', hookCap = '', t, prodPick = null, segOut = 'everyone', OFFER_CAP = '', OFFER_PID = '';
const TUNE = (() => { try { return JSON.parse(fs.readFileSync(path.join(HERE, 'tuning.json'), 'utf8')); } catch { return {}; } })(); // set by the stats check
const want = parseInt(process.env.TOPIC || '', 10), topics = JSON.parse(fs.readFileSync(path.join(HERE, 'topics.json'), 'utf8'));
if (want > 0 && want <= topics.length && !OFFER) { t = topics[want - 1]; CUR = t.topic; }
else if (OFFER) { // festival / offer reel: a few products from the store, shown clearly, with the offer
  const { plan, build } = await import('./offer.mjs'); const pl = plan(); console.log('Offer plan:', pl.theme, pl.ev ? pl.ev.en + ' in ' + pl.left + ' days' : '');
  const prods = await (await fetch(SITE + '/api/products')).json(); const list = Array.isArray(prods) ? prods : prods.items || [];
  const q = (await adm({ action: 'socialGet' })).q || []; const recent = new Set(q.filter((x) => x.pid).slice(-30).map((x) => x.pid));
  const EXT = /^https:\/\/(cdn\.shopify\.com|cdn\.shescale\.in|she-scale\.s3\.ap-south-1\.amazonaws\.com|dashboard\.getprintx\.com)\//; const usable = (u) => typeof u === 'string' && (u.startsWith('/') || EXT.test(u));
  const catsOf = (p) => p.cats || p.categories || [];
  const W_RE = /saree|sari|kurti|lehenga|gown|dress|anarkali|salwar|palazzo|dupatta|women|woman|ladies|lady|earring|necklace|bangle|jewel|handbag|skirt|blouse|shescale|leggings/, M_RE = /\bmen\b|\bmens\b|men's|shirt|trouser|jeans|wallet|\bbelt\b|sherwani|dhoti|gents/, K_RE = /\bkids?\b|\bbaby\b|infant|toddler|children|\bboys?\b|\bgirls?\b|frock|romper/;
  const segOf = (p) => { const h = (p.name + ' ' + JSON.stringify(catsOf(p))).toLowerCase(); return K_RE.test(h) ? 'kids' : W_RE.test(h) && !/\bmen\b|\bmens\b|gents/.test(h) ? 'women' : M_RE.test(h) && !/women|ladies/.test(h) ? 'men' : 'other'; };
  let pool = list.filter((p) => isCloth(p) && !p.isDig && !p.draft && p.images && usable(p.images[0]) && !(p.stock !== null && p.stock !== undefined && p.stock <= 0) && !catsOf(p).includes('digital'));
  const want2 = pl.ev && pl.ev.seg; if (want2) { const f = pool.filter((p) => segOf(p) === want2); if (f.length >= 3) pool = f; }
  const fresh = pool.filter((p) => !recent.has(p.id)); if (fresh.length >= 3) pool = fresh;
  for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
  if (!want2) { const seenSeg = new Set(), mix = []; for (const p of pool) { const s2 = segOf(p); if (!seenSeg.has(s2)) { seenSeg.add(s2); mix.push(p); } } pool = [...mix, ...pool.filter((p) => !mix.includes(p))]; } // a mix: women, men, kids...
  const picks = [], used = [];
  for (const p of pool) { if (picks.length >= 3) break; try { const nm0 = String(p.name).split(/[|–—]/)[0].replace(/\s+/g, ' ').trim().slice(0, 40).replace(/\s+\S*$/, (m) => (String(p.name).length > 40 ? '' : m)).trim(); { const src0 = await dl(p.images[0]), d0 = dims(src0); picks.push({ src: src0, label: '', name: nm0, ar: d0 ? d0.w / d0.h : 0.75 }); } used.push(p); } catch (e) { console.log('skipped', e.message); } }
  if (picks.length < 2) throw new Error('not enough products with usable pictures for the offer reel');
  let cb = null; try { cb = await (await fetch(SITE + '/api/cashback')).json(); } catch {}
  const o = build(pl, picks, cb, LG0); t = o.t; OFFER_CAP = o.cap; OFFER_PID = used[0].id; CUR = 'Offer reel: ' + t.topic;
}
else {
  const prods = await (await fetch(SITE + '/api/products')).json(); const list = Array.isArray(prods) ? prods : prods.items || [];
  const q = (await adm({ action: 'socialGet' })).q || []; const recent = new Set(q.filter((x) => x.pid).slice(-24).map((x) => x.pid));
  const EXT = /^https:\/\/(cdn\.shescale\.in|she-scale\.s3\.ap-south-1\.amazonaws\.com|dashboard\.getprintx\.com)\//;
  const usable = (u) => typeof u === 'string' && (u.startsWith('/') || EXT.test(u));
  const catsOf = (p) => p.cats || p.categories || [];
  const ok = list.filter((p) => isCloth(p) && !p.isDig && !p.draft && p.images && usable(p.images[0]) && !(p.stock !== null && p.stock !== undefined && p.stock <= 0) && !catsOf(p).includes('digital'));
  const vnSet = VN ? new Set(((await adm({ action: 'vnIds' })).ids) || []) : null;
  const isFav = (p) => VN ? vnSet.has(p.id) : !!(p.ss || p.hf || catsOf(p).includes('shescale') || catsOf(p).includes('hindustan')); // SheScale and Alva Factory products only (VeryNice only for the VeryNice reel)
  let allSS = ok.filter(isFav); if (VN && !allSS.length && process.env.KIND !== 'verynice') { console.log('No VeryNice products available - making a normal product reel instead'); VN = false; allSS = ok.filter(isFav); }
  let pool = allSS.filter((p) => !recent.has(p.id)); if (!pool.length) pool = allSS; // all recently used: start the SheScale list again
  if (!pool.length) throw new Error(VN ? 'no VeryNice products with usable pictures found' : 'no SheScale or Alva Factory products with usable pictures found');
  const WEAR_RE = /kurti|kurta|gown|anarkali|salwar|suit|saree|sari|lehenga|dress|co-ord/i; if (process.env.KIND === 'wear') { const wp = pool.filter((x) => WEAR_RE.test(x.name) && (process.env.WEAR_SEG === 'men' ? /\b(men|mens|men's|gents)\b/i.test(x.name + ' ' + JSON.stringify(catsOf(x))) : !/\b(men|mens|men's|gents|boys?|kids?)\b/i.test(x.name + ' ' + JSON.stringify(catsOf(x))))); if (wp.length) pool = wp; } /* wearing reels: clothes that are shown on a model */
  let p, pics = [];
  const NEED2 = process.env.KIND === 'full'; /* product-only reels need at least 2 good photos */
  for (let k = 0; k < 6 && pool.length && (!pics.length || (NEED2 && pics.length < 2 && k < 5)); k++) {
    pics = [];
    p = pool[Math.floor(Math.random() * pool.length)]; console.log('Product:', p.name);
    const seen = new Set(), cand = []; const add = (u, l) => { if (usable(u) && !seen.has(u)) { seen.add(u); cand.push({ u, l: l || '' }); } };
    add((p.images || [])[0]); Object.entries(p.colorImages || {}).forEach(([c, o]) => add(typeof o === 'string' ? o : o && (o.front || Object.values(o)[0]), c)); (p.images || []).slice(1, 3).forEach((u) => add(u)); // different colours first
    for (const c of cand) { if (pics.length >= 4) break; try { const src = await dl(c.u), d = dims(src); if (d && Math.min(d.w, d.h) < (k < 5 ? 800 : 480)) { console.log('skipped small picture', d.w + 'x' + d.h); continue; } /* HD only: small pictures look blurry when filled to 1080x1920; low-res only as a last resort */ pics.push({ src, label: c.l, ar: d ? d.w / d.h : 0.75 }); } catch (e) { console.log('skipped picture', e.message); } }
    if (!pics.length || (NEED2 && pics.length < 2)) pool = pool.filter((x) => x.id !== p.id);
  }
  if (!pics.length) throw new Error('no usable pictures found');
  prodPick = p; CUR = p.name;
  const nm = (String(p.name).split(/[|–—]/)[0].replace(/\s+/g, ' ').trim().replace(/\s+\S*$/, (m) => (String(p.name).split(/[|–—]/)[0].trim().length > 48 ? '' : m))).slice(0, 48).trim(), price = Number(p.price) > 0 ? '\u20b9' + rupees(p.price) : '';
  // who is it for? decided from the name and categories
  const hay = (p.name + ' ' + JSON.stringify(catsOf(p)) + ' ' + String(p.subcat || p.sub || '')).toLowerCase();
  const W_RE = /saree|sari|kurti|lehenga|gown|dress|anarkali|salwar|palazzo|dupatta|women|woman|ladies|lady|girl|earring|necklace|bangle|jewel|bindi|handbag|heels|skirt|blouse|shescale|top\b|leggings|churidar/, M_RE = /\bmen\b|\bmens\b|men's|boys?\b|shirt|trouser|jeans|beard|wallet|\bbelt\b|sherwani|dhoti|lungi|gents/;
  const K_RE = /\bkids?\b|\bbaby\b|\bbabies\b|infant|toddler|children|child\b|\bboys?\b|\bgirls?\b|frock|romper|onesie|newborn|junior|teen/;
  const kids = K_RE.test(hay), girlKid = kids && /\bgirls?\b|frock|princess|lehenga choli for kids/.test(hay) && !/\bboys?\b/.test(hay), boyKid = kids && !girlKid && /\bboys?\b/.test(hay);
  const woman = !kids && W_RE.test(hay) && !/\bmen\b|\bmens\b|men's|gents/.test(hay), man = !kids && !woman && M_RE.test(hay) && !/women|ladies/.test(hay);
  const femaleVoice = woman || (kids && Math.random() < 0.5); // women's and kids' products: a woman speaks about half of the time
  const seg = kids ? (girlKid ? 'girls' : boyKid ? 'boys' : 'kids') : woman ? 'women' : man ? 'men' : 'everyone';
  segOut = seg;
  console.log('For:', seg, '| voice:', femaleVoice ? 'female' : 'male');
  const who = { kids: 'बच्चों के लिए', girls: 'छोटी princess के लिए', boys: 'छोटे champ के लिए', women: 'ladies के लिए', men: 'men के लिए', everyone: 'आपके लिए' }[seg];
  const HOOK = { kids: 'Parents, ये देखो!', girls: 'Parents, ये देखो!', boys: 'Parents, ये देखो!', women: 'Ladies, ये देखो!', men: 'Men, ये देखो!', everyone: 'ये देखो!' }[seg];
  const MAIN = { kids: 'Kidswear', girls: 'Kidswear', boys: 'Kidswear', women: 'Collection', men: 'Arrivals', everyone: 'Arrivals' }[seg];
  const SCRIPT = { kids: 'for kids', girls: 'for girls', boys: 'for boys', women: 'for her', men: 'for him', everyone: 'just in' }[seg];
  const TAG = { kids: 'FOR KIDS', girls: 'FOR KIDS', boys: 'FOR KIDS', women: 'FOR HER', men: 'FOR HIM', everyone: 'NEW IN' }[seg];
  const L2 = { kids: 'आपके बच्चे को ये बहुत प्यारा लगेगा।', girls: 'छोटी princess पर ये बहुत प्यारा लगेगा।', boys: 'आपके छोटे champ पर ये बहुत smart लगेगा।', women: 'ये design हर ladies को पसंद आएगा।', men: 'ये style हर रोज के लिए एकदम बढ़िया है।', everyone: 'ये design सबको पसंद आएगा।' }[seg];
  const L3 = { kids: 'Party हो या रोज की मस्ती, हर मौके के लिए बढ़िया।', girls: 'Birthday हो या function, उसे सबसे अलग दिखाएगा।', boys: 'Birthday हो या रोज की मस्ती, हर मौके पर फिट।', women: 'Festival हो या function, ये आपको अलग दिखाएगा।', men: 'Office हो या outing, ये आपका look बढ़ाएगा।', everyone: 'हर मौके पर ये अच्छा लगेगा।' }[seg];
  const L4 = 'पसंद आया? तो देर मत करो।';
  // simple, clean reel: one whole photo per scene (never cropped), one big line, quick cuts, "SHOP NOW" at the end
  const fx0 = (() => { try { return facts(p); } catch { return {}; } })(), up = (x) => String(x || '').toUpperCase().slice(0, 22);
  const PI = (k) => pics[Math.min(k, pics.length - 1)], P = (k) => PI(k).src, A = (k) => PI(k).ar, LB = (k) => (pics.length > 1 && PI(k).label ? String(PI(k).label).slice(0, 18) : ''), MO = ['in', 'out', 'left', 'right'];
  const style = lookNow(); // looks taken from the reference reels; changes every hour so consecutive reels differ
  const sty = style === 'kinetic' ? undefined : style, isK = style === 'kinetic';
  // advertisement script: the 9 am reel is in Hindi and the 6 pm reel in English (the 12-hour clock flips between them); on-screen words stay English
  const LG = LG0;
  const HI = LG === 'hi', KN = LG === 'kn', L = (en, hi, kn) => (KN && kn !== undefined ? kn : HI ? hi : en); console.log('Voice language:', { hi: 'Hindi', en: 'English', kn: 'Kannada' }[LG]);
  const nmS = nm.split(/\s+/).slice(0, 5).join(' ');
  const feat = [];
  if (fx0.fabric) feat.push({ big: up(fx0.fabric), say: L(`Crafted in ${fx0.fabric}.`, `${fx0.fabric} में बना हुआ।`) });
  if (fx0.fit) feat.push({ big: up(fx0.fit) + ' FIT', say: L(`${fx0.fit} fit, made for easy everyday style.`, `${fx0.fit} fit, रोज के style के लिए।`) });
  if ((fx0.colors || []).length > 1) feat.push({ big: fx0.colors.length + ' COLOURS', say: L(`Available in ${fx0.colors.length} beautiful colours.`, `${fx0.colors.length} खूबसूरत colours में available।`) });
  if (!feat.length) feat.push({ big: 'BEST COLLECTION', say: L('A style that stands out in every crowd.', 'हर भीड़ में अलग दिखने वाला style।') });
  const isC = style === 'check';
  let sc = [{ type: 'clean', style: sty, ar: A(0), big: isK ? 'NEW ARRIVAL' : isC ? 'Check it out!' : 'New Arrival', sub: hookKeyword(p), image: P(0), motion: 'in', say: L('Meet your new favourite.', 'ये देखो! नया आ गया है।'), min_duration: 2.6 },
    { type: 'clean', style: sty, ar: A(1), big: isK ? up(nmS) : nmS, sub: LB(1), image: P(1), motion: 'out', say: `${nmS}.`, min_duration: 3 },
    { type: 'clean', style: sty, ar: A(2), big: feat[0].big, sub: LB(2), image: P(2), motion: 'left', say: feat[0].say, min_duration: 3.2 },
    { type: 'clean', style: sty, ar: A(0), detail: true, big: feat[1] ? feat[1].big : isK ? 'LOOK CLOSER' : 'Look closer', sub: '', image: P(0), motion: 'in', say: feat[1] ? feat[1].say : L('Look closer at the detail.', 'ज़रा detail देखो।'), min_duration: 3.2 },
    { type: 'clean', style: sty, ar: A(3), big: isK ? 'MADE TO BE NOTICED' : 'Made to be noticed', sub: LB(3), image: P(3), motion: 'right', say: L('Simple, stylish, and made to be noticed.', 'सिंपल, स्टाइलिश, और सबकी नज़र में आने वाला।'), min_duration: 3 },
    { type: 'clean', style: sty, end: true, big: isK ? 'SHOP NOW' : 'Shop Now', sub: '', image: P(0), say: L('Shop now at AlvaX. Discover. Shop. Enjoy.', 'अभी AlvaX पर shop करो। Discover. Shop. Enjoy.'), min_duration: 3.6 }];
  { // "pick your shade": when the product has 3 or more different colour pictures, sometimes ask the audience to choose one (more comments)
    const seenL = new Set(), shades = []; pics.forEach((x) => { if (x.label && !seenL.has(x.label)) { seenL.add(x.label); shades.push(x); } });
    if (!KN && !['angles', 'wear', 'full'].includes(process.env.KIND) && shades.length >= 3 && Math.random() < (Number.isFinite(TUNE.shadeChance) ? TUNE.shadeChance : 0.4)) {
      shadeMode = true; const S3 = shades.slice(0, 3), ord = L(['One.', 'Two.', 'Three.'], ['पहला।', 'दूसरा।', 'तीसरा।']); console.log('Pick your shade reel');
      sc = [{ type: 'angle', big: 'Which colour?', sub: L('Pick 1, 2 or 3', '1, 2 या 3?'), image: S3[0].src, motion: 'in', zoom: 1.03, say: L('Which colour is your pick?', 'कौन सा colour आपकी पसंद है?'), min_duration: 2.4 }];
      S3.forEach((x, k) => sc.push({ type: 'clean', style: sty, ar: x.ar, big: (k + 1) + ' \u2022 ' + up(x.label), sub: '', image: x.src, motion: MO[k + 1], say: ord[k], min_duration: 2.2 }));
      sc.push({ type: 'clean', style: sty, end: true, big: isK ? 'PICK ONE' : 'Pick one', sub: '', image: S3[0].src, say: L('Comment one, two or three. And shop now at AlvaX.', 'Comment में एक, दो या तीन लिखो। और AlvaX पर shop करो।'), min_duration: 3.4 });
    }
  }
  if (!shadeMode) { // "every angle" reel (like the reference): short labels on full photos, close-up last
    console.log('Angles reel');
    // dialogue is built from THIS product (type, fabric, colour, fit, occasion) and shuffled, so every reel says something different
    const shuf2 = (a) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
    const pick1 = (a) => a[Math.floor(Math.random() * a.length)];
    const kM = String(p.name || '').toLowerCase().match(/lehenga|saree|sari|kurti|kurta|hoodie|sweatshirt|t-?shirt|\btee\b|co-?ord|gown|anarkali|salwar|dress|shirt|jeans|frock|earrings?|necklace|bangles?|handbag|wallet|shoes?|sandals?|heels|watch|bag|top|set/), kind = kM ? kM[0] : '';
    const colL = (pics[0] && pics[0].label) || '' /* only the colour of the photo actually shown first, never another variant's */, fab = fx0.fabric ? String(fx0.fabric).slice(0, 16) : '';
    const OCC = { kids: ['Party ready', 'Birthday perfect', 'Cute and comfy'], girls: ['Princess ready', 'Birthday perfect', 'Party ready'], boys: ['Little champ', 'Birthday perfect', 'Smart and comfy'], women: ['Festival ready', 'Wedding season', 'Party perfect', 'Function ready'], men: ['Office ready', 'Outing perfect', 'Smart and sharp'], everyone: ['Everyday style', 'Gift perfect', 'Just in'] }[seg];
    const OCCH = { 'Party ready': 'Party ready', 'Birthday perfect': 'Birthday के लिए perfect', 'Cute and comfy': 'Cute और comfy', 'Princess ready': 'Princess ready', 'Little champ': 'Little champ', 'Smart and comfy': 'Smart और comfy', 'Festival ready': 'Festival ready', 'Wedding season': 'Wedding season', 'Party perfect': 'Party perfect', 'Function ready': 'Function ready', 'Office ready': 'Office ready', 'Outing perfect': 'Outing के लिए perfect', 'Smart and sharp': 'Smart और sharp', 'Everyday style': 'Everyday style', 'Gift perfect': 'Gift के लिए perfect', 'Just in': 'Just in' };
    const OCCK = { 'Party ready': 'Party ಗೆ ಸಿದ್ಧ', 'Birthday perfect': 'Birthday ಗೆ perfect', 'Cute and comfy': 'Cute ಮತ್ತು comfy', 'Princess ready': 'Princess ಸಿದ್ಧ', 'Little champ': 'Little champ', 'Smart and comfy': 'Smart ಮತ್ತು comfy', 'Festival ready': 'Festival ಗೆ ಸಿದ್ಧ', 'Wedding season': 'Wedding season', 'Party perfect': 'Party ಗೆ perfect', 'Function ready': 'Function ಗೆ ಸಿದ್ಧ', 'Office ready': 'Office ಗೆ ಸಿದ್ಧ', 'Outing perfect': 'Outing ಗೆ perfect', 'Smart and sharp': 'Smart ಮತ್ತು sharp', 'Everyday style': 'Everyday style', 'Gift perfect': 'Gift ಗೆ perfect', 'Just in': 'Just in' };
    const SUBS = L(['Stunning', 'Gorgeous', 'Beautiful', 'So elegant', 'Pure class', 'Loved by all', 'So stylish'], ['Stunning', 'Gorgeous', 'Beautiful', 'बहुत elegant', 'Pure class', 'सबकी पसंद', 'बहुत stylish'], ['ಅದ್ಭುತ', 'ಸುಂದರ', 'ಬಹಳ stylish', 'ಎಲ್ಲರ ಮೆಚ್ಚು', 'ಬಹಳ elegant', 'Pure class', 'ಅದ್ಭುತ look']);
    const sb = shuf2(SUBS); let si = 0; const nextSub = () => sb[si++ % sb.length];
    const nameS = (() => { const w = String(p.name || '').replace(/\([^)]*\)/g, ' ').replace(/[^\p{L}\p{N}\s&'-]/gu, ' ').replace(/^[A-Za-z]{1,4}[\s-]?\d+\s+/, '').trim().split(/\s+/).filter(Boolean); const i = kind ? w.findIndex((x) => x.toLowerCase().startsWith(kind)) : -1, end = i >= 0 ? i + 1 : Math.min(w.length, 3); return w.slice(Math.max(0, end - 3), end).join(' ') || 'this style'; })();
    const kd = kind || 'style', kd2 = kind || 'outfit';
    // every sentence below is spoken AND matches the words shown on screen; a different mix is chosen for every product
    const hooks = L([`Look at this ${nameS}!`, `Meet the ${nameS}. A total showstopper.`, `Wait till you see this ${kd}.`, `Your wardrobe needs this ${kd}.`, `Say hello to your next favourite ${kd2}.`],
      [`ये देखो, ${nameS}!`, `${nameS} आ गया है, एकदम showstopper।`, `ज़रा ये ${kd} तो देखो।`, `आपकी wardrobe में ये ${kd} ज़रूर होनी चाहिए।`, `मिलिए आपके नए favourite ${kd2} से।`],
      [`ಇದನ್ನು ನೋಡಿ, ${nameS}!`, `${nameS} ಬಂದಿದೆ, ಒಂದು showstopper.`, `ಈ ${kd} ಒಮ್ಮೆ ನೋಡಿ.`, `ನಿಮ್ಮ wardrobe ಗೆ ಈ ${kd} ಬೇಕೇಬೇಕು.`, `ನಿಮ್ಮ ಹೊಸ favourite ${kd2} ಇಲ್ಲಿದೆ.`]);
    const h0 = pick1(hooks), l0 = kind ? L(['This ' + kind, nextSub()], ['ये ' + kind, nextSub()], ['ಈ ' + kind, nextSub()]) : L(['The look', nextSub()], ['ये look', nextSub()], ['ಈ look', nextSub()]);
    const facts2 = [];
    if (fab) facts2.push({ lab: L([fab + ' fabric', 'So comfortable'], [fab + ' fabric', 'बहुत comfortable'], [fab + ' fabric', 'ಬಹಳ ಆರಾಮದಾಯಕ']), say: L(`Made in soft ${fab}, so comfortable to wear all day.`, `${fab} fabric, पहनने में बहुत आरामदायक।`, `${fab} fabric, ದಿನವಿಡೀ ಧರಿಸಲು ಆರಾಮದಾಯಕ.`) });
    if (colL) facts2.push({ lab: L(['In ' + colL.slice(0, 14), nextSub()], [colL.slice(0, 14) + ' colour', nextSub()], [colL.slice(0, 14) + ' ಬಣ್ಣ', nextSub()]), say: L(`That ${colL} colour looks absolutely gorgeous.`, `${colL} colour एकदम गज़ब लग रहा है।`, `${colL} ಬಣ್ಣ ತುಂಬಾ ಸುಂದರವಾಗಿದೆ.`) });
    if (fx0.fit) facts2.push({ lab: [fx0.fit + ' fit', nextSub()], say: L(`A ${fx0.fit} fit that suits everyone.`, `${fx0.fit} fit, सब पर जचेगा।`, `${fx0.fit} fit, ಎಲ್ಲರಿಗೂ ಹೊಂದುತ್ತದೆ.`) });
    facts2.push({ lab: L(['The details', nextSub()], ['ये details', nextSub()], ['ಈ details', nextSub()]), say: L('Every stitch is neat and every detail is on point.', 'हर stitch साफ़ है और हर detail परफेक्ट।', 'ಪ್ರತಿ stitch ಅಚ್ಚುಕಟ್ಟು, ಪ್ರತಿ detail ಪರ್ಫೆಕ್ಟ್.') });
    facts2.push({ lab: L(['The finish', nextSub()], ['ये finish', nextSub()], ['ಈ finish', nextSub()]), say: L('The finish on this one is really special.', 'इसका finish सच में खास है।', 'ಇದರ finish ನಿಜಕ್ಕೂ ವಿಶೇಷ.') });
    // features found in the product description (embroidery, sequins, dupatta, pockets...) come first, so the words on screen and the spoken line both come from the product itself
    const hayD = (String(p.description || p.desc || '') + ' ' + String(p.name || '')).toLowerCase();
    const FEAT = [[/embroider/, 'Embroidery', 'Beautiful embroidery work on every inch.', 'हर inch पर खूबसूरत embroidery work।', 'ಪ್ರತಿ ಇಂಚಿನಲ್ಲೂ ಸುಂದರ embroidery.'],
      [/hand ?work|hand-?embroid/, 'Hand work', 'Detailed hand work, made with care.', 'बारीक hand work, बड़े प्यार से बना।', 'ಕೈಯಿಂದ ಮಾಡಿದ ಸೂಕ್ಷ್ಮ hand work.'],
      [/sequin|sequence/, 'Sequin work', 'Sparkling sequin work that shines in every light.', 'चमकता sequin work, हर रोशनी में शानदार।', 'ಹೊಳೆಯುವ sequin work, ಪ್ರತಿ ಬೆಳಕಿನಲ್ಲೂ ಅದ್ಭುತ.'],
      [/mirror/, 'Mirror work', 'Pretty mirror work that catches every eye.', 'खूबसूरत mirror work, सबकी नज़र खींचे।', 'ಸುಂದರ mirror work, ಎಲ್ಲರ ಕಣ್ಣು ಸೆಳೆಯುತ್ತದೆ.'],
      [/zari|zardozi/, 'Zari work', 'Rich zari work for a royal look.', 'शानदार zari work, royal look के लिए।', 'ಶ್ರೀಮಂತ zari work, royal look ಗಾಗಿ.'],
      [/kalamkari|block print|bandhani|ajrakh|leheriya|floral|digital print|printed|\bprint\b/, 'Printed', 'A beautiful print that grabs every eye.', 'खूबसूरत print जो सबकी नज़र खींचे।', 'ಎಲ್ಲರ ಕಣ್ಣು ಸೆಳೆಯುವ ಸುಂದರ print.'],
      [/dupatta|duppata/, 'With dupatta', 'Comes with a matching dupatta.', 'Matching dupatta के साथ।', 'Matching dupatta ಜೊತೆಗೆ.'],
      [/blouse/, 'With blouse', 'Comes with a matching blouse.', 'Matching blouse के साथ।', 'Matching blouse ಜೊತೆಗೆ.'],
      [/pocket/, 'With pockets', 'Handy pockets, because style should be practical.', 'काम की pockets, style भी और सुविधा भी।', 'ಉಪಯುಕ್ತ pockets, style ಜೊತೆ ಸುಲಭ.'],
      [/stretch/, 'Stretchable', 'Stretchable and easy to move in.', 'Stretchable, पहनने में आसान।', 'Stretchable, ಧರಿಸಲು ಸುಲಭ.'],
      [/lining/, 'With lining', 'Soft lining for extra comfort.', 'Soft lining, extra comfort के लिए।', 'Soft lining, ಹೆಚ್ಚು comfort ಗಾಗಿ.'],
      [/handloom|handmade|hand made/, 'Handmade', 'Handmade with love and care.', 'प्यार से बना handmade।', 'ಪ್ರೀತಿಯಿಂದ ಮಾಡಿದ handmade.'],
      [/ready ?made|ready to wear|stitched/, 'Ready to wear', 'Ready to wear, no waiting for tailoring.', 'Ready to wear, tailoring का इंतज़ार नहीं।', 'Ready to wear, tailoring ಗೆ ಕಾಯಬೇಕಿಲ್ಲ.']];
    const featHit = FEAT.filter((f) => f[0].test(hayD)).map((f) => ({ lab: [f[1], nextSub()], say: L(f[2], f[3], f[4]) }));
    const fs2 = [...shuf2(featHit), ...shuf2(facts2)].slice(0, 2);
    const OCP = { kids: ['parties', 'birthdays', 'family functions', 'festivals'], girls: ['parties', 'birthdays', 'family functions', 'festivals'], boys: ['parties', 'birthdays', 'family functions', 'festivals'], women: ['festivals', 'weddings', 'parties', 'family functions'], men: ['office', 'outings', 'parties', 'festivals'], everyone: ['every day', 'gifting', 'parties', 'festivals'] }[seg];
    const [oa, ob] = shuf2(OCP), occ = pick1(OCC), l3 = L([occ, 'Made for it'], [OCCH[occ] || occ, 'बिल्कुल सही'], [OCCK[occ] || occ, 'ಸರಿಯಾದ ಆಯ್ಕೆ']);
    // first second = a short, true hook on screen and in the voice (price, guess the price, season, or stop scrolling); one per hour so reels differ
    const priceTxt = Number(p.price) > 0 ? '\u20b9' + rupees(p.price) : '', mon = new Date(Date.now() + 19800000).getUTCMonth();
    const season = (mon === 11 || mon === 0) ? (/hoodie|sweatshirt|jacket/.test(hayD) ? ['Winter ready?', 'Stay warm'] : seg === 'women' ? ['Wedding season?', 'Save this'] : ['Party season?', 'Save this']) : seg === 'women' ? ['Festive pick', 'Save this'] : ['New drop', 'Just in'];
    const HK = [];
    if (priceTxt) HK.push({ k: 'price', big: 'Only ' + priceTxt + '?', sub: L('Wait for it', 'देखते रहो'), say: L(`This ${kd} for only ${priceTxt}? Watch this.`, `ये ${kd} सिर्फ ${priceTxt} में? ये देखो।`), cap: `This ${kd} for only ${priceTxt}? 👀` });
    if (priceTxt) HK.push({ k: 'guess', big: L('Guess the price', 'Price guess करो'), sub: L('Comment below', 'Comment करो'), say: L(`Guess the price of this ${kd}. Comment below.`, `इस ${kd} का price guess करो। Comment में लिखो।`), cap: `Guess the price of this ${kd} 👇 (answer at the end)` });
    HK.push({ k: 'season', big: season[0], sub: season[1], say: L(`${season[0]} This ${kd} is the one.`, `${season[0]} ये ${kd} बिल्कुल सही है।`), cap: `${season[0]} This ${kd} is the one ✨` });
    HK.push({ k: 'stop', big: L('Stop scrolling', 'रुको!'), sub: L('Look at this', 'ये देखो'), say: h0, cap: `Stop scrolling. Look at this ${kd} 👀` });
    const W = (TUNE.hooks || {}), HKw = HK.flatMap((h) => Array(Math.max(0, Math.round(W[h.k] === undefined ? 1 : W[h.k]))).fill(h)), HKp = HKw.length ? HKw : HK; const hH = new Date().getUTCHours(), hk = HKp[(Math.floor(Date.now() / 864e5) * 3 + (hH < 8 ? 0 : hH < 12 ? 1 : 2)) % HKp.length]; /* each of the 3 daily slots gets the next hook in turn (the slots are 4 h apart, so an hour-based pick kept repeating one hook) */ hookKind = hk.k; hookCap = hk.cap; console.log('Hook:', hk.k, '|', hk.big);
    const says = [hk.say, fs2[0].say, L(`Perfect for ${oa} and ${ob}.`, `${oa} और ${ob} के लिए एकदम perfect।`, `${oa} ಮತ್ತು ${ob} ಗೆ ಪರ್ಫೆಕ್ಟ್.`)];
    const cap1 = (x) => x.charAt(0).toUpperCase() + x.slice(1), l3b = [cap1(oa) + ' & ' + cap1(ob), l3[1]];
    const lab = [[hk.big, hk.sub], fs2[0].lab, l3b]; // 3 scenes, not 4: shorter reels get watched to the end; // on-screen words come from the product, and match what is spoken
    const pp = pics.length ? pics : [{ src: P(0) }], MOs = shuf2(['in', 'left', 'out', 'right']);
    sc = lab.map((l, k) => ({ type: 'angle', big: l[0], sub: l[1], image: pp[k % pp.length].src, motion: k ? MOs[k] : 'in', ...(k ? {} : { zoom: 1.03 }), say: says[k], min_duration: k ? 2.3 : 1.8 }));
    const CU = L([['The close up', 'Look at the detail.'], ['Closer look', 'Every detail counts.'], ['The close up', 'See the finish.'], ['Up close', 'Pure quality.']], [['Close up', 'ज़रा detail देखो।'], ['Closer look', 'हर detail खास है।'], ['Close up', 'finish देखो।'], ['Up close', 'Quality देखो।']], [['Close up', 'ಡೀಟೈಲ್ ನೋಡಿ.'], ['ಹತ್ತಿರದ ನೋಟ', 'ಪ್ರತಿ detail ವಿಶೇಷ.'], ['Close up', 'finish ನೋಡಿ.'], ['Up close', 'quality ನೋಡಿ.']]), cu = pick1(CU);
    sc.push({ type: 'angle', big: L('The close up', 'Close up', 'Close up'), sub: 'Detailed', image: pp[0].src, motion: 'in', zoom: 1.1, say: cu[0] + '. ' + cu[1], min_duration: 2.6 });
    const CTAS = L(['Shop now at AlvaX. Discover. Shop. Enjoy.', 'Get yours now at AlvaX.', 'Order now. Only at AlvaX.', 'Tap shop now. AlvaX.', 'Make it yours. AlvaX.'], ['अभी AlvaX पर shop करो। Discover. Shop. Enjoy.', 'अपना अभी लो, AlvaX पर।', 'अभी order करो। सिर्फ AlvaX पर।', 'Shop now दबाओ। AlvaX।', 'इसे अपना बनाओ। AlvaX।'], ['ಈಗಲೇ AlvaX ನಲ್ಲಿ shop ಮಾಡಿ. Discover. Shop. Enjoy.', 'ನಿಮ್ಮದನ್ನು ಈಗಲೇ ಪಡೆಯಿರಿ, AlvaX ನಲ್ಲಿ.', 'ಈಗಲೇ order ಮಾಡಿ. AlvaX ನಲ್ಲಿ ಮಾತ್ರ.', 'Shop now ಒತ್ತಿ. AlvaX.', 'ಇದನ್ನು ನಿಮ್ಮದಾಗಿಸಿ. AlvaX.']);
    const doFull = () => { /* product-only reel: each photo fills the screen, spoken captions, no price, ends on "Visit alvax.in" */
      fullMode = true; hookKind = 'full'; console.log('Product-only full-screen reel');
      const FH = L([[`This ${kd} is a must have`, `Your next favourite ${kd}.`], ['Stop scrolling', `Stop scrolling, look at this ${kd}.`], [`Wedding season ready?`, `Wedding season? This ${kd} is ready.`]], [[`ये ${kd} देखो`, `ये ${kd} आपका next favourite है।`], ['रुको, ये देखो', `रुको, ये ${kd} देखो।`], ['Wedding season ready?', `Wedding season के लिए ये ${kd} perfect है।`]]), fh = pick1(FH), im = (k) => pp[k % pp.length].src;
      sc = [{ type: 'full', big: fh[0], image: im(0), motion: 'in', say: fh[1], min_duration: 2.4 },
        { type: 'full', big: fs2[0].lab[0], image: im(1), motion: 'left', say: fs2[0].say, min_duration: 2.4 },
        ...(fs2[1] ? [{ type: 'full', big: fs2[1].lab[0], image: im(2), motion: 'right', say: fs2[1].say, min_duration: 2.4 }] : []),
        { type: 'full', big: l3b[0], image: im(0), motion: 'out', say: says[2], min_duration: 2.4 },
        { type: 'clean', style: sty, end: true, big: 'Visit alvax.in', sub: 'Shop now', image: P(0), say: L('Visit alvax.in to shop now.', 'अभी shop करने के लिए alvax.in पर जाओ।'), min_duration: 3 }];
      hookCap = '✨ ' + fh[0];
    };
    if (process.env.KIND === 'full') doFull(); else {
    const ppAll = pp.slice(); /* all photos, kept for the full-screen fallback */
    let wearClips = []; /* free AI wearing reel: the store's own model photo, gently animated; the outfit stays the real one */
    if (process.env.KIND === 'wear' || (!process.env.KIND && seg === 'women' && WEAR_RE.test(p.name) && Math.random() < (Number.isFinite(TUNE.wearChance) ? TUNE.wearChance : 0))) {
      const wd = path.join(HERE, 'projects/wear'); fs.rmSync(wd, { recursive: true, force: true }); fs.mkdirSync(wd, { recursive: true });
      if (process.env.WEAR_FACE !== 'blank') pp.splice(1, pp.length, pp[0]); /* one photo, one AI face: both clips show the same (non-existent) person */
      for (let k = 0; k < Math.min(process.env.WEAR_FACE === 'blank' ? 2 : 1, pp.length); k++) { try { const m = /^data:[^;]+;base64,(.*)$/.exec(pp[k].src); if (!m) continue; const a = path.join(wd, 's' + k + '.img'), b = path.join(wd, 's' + k + '.jpg'); fs.writeFileSync(a, Buffer.from(m[1], 'base64')); execFileSync('python3', [path.join(HERE, process.env.WEAR_FACE === 'blank' ? 'scripts/faceblur.py' : 'scripts/aiface.py'), ...(process.env.WEAR_FACE === 'blank' ? ['still', a, b] : [a, b, '7'])], { stdio: 'inherit', timeout: 900000, env: { ...process.env, WEAR_FACE_REF: path.join(HERE, 'assets/faces', seg === 'men' ? 'man.jpg' : 'woman.jpg'), ...(seg === 'men' ? { WEAR_FACE_PROMPT: 'photo of a handsome young Indian man with a trimmed beard, natural face, warm smile, sharp eyes, looking at the camera, fashion catalogue photo, high detail, realistic' } : {}) } }); pp[k].src = 'data:image/jpeg;base64,' + fs.readFileSync(b).toString('base64'); } catch (e) { console.log('face blur failed', k, String(e.message).slice(0, 120)); } } /* no faces anywhere in a wearing reel: photos, close-up, end card and cover */
      if (process.env.SHOP_BG !== 'off') { try { const m = /^data:[^;]+;base64,(.*)$/.exec(pp[0].src); if (m) { const a = path.join(wd, 'bg_in.jpg'), b = path.join(wd, 'bg_out.jpg'); fs.writeFileSync(a, Buffer.from(m[1], 'base64')); execFileSync('python3', [path.join(HERE, 'scripts/shopbg.py'), a, b], { stdio: 'inherit', timeout: 600000 }); pp[0].src = 'data:image/jpeg;base64,' + fs.readFileSync(b).toString('base64'); } } catch (e) { console.log('shop background skipped:', String(e.message || e).slice(0, 120)); } } /* the model stands in a boutique, not wherever the supplier shot the photo */
      for (let k = 0; k < 1 && wearClips.length < 1; k++) { /* one AI clip per reel: the free daily video quota then covers all 3 posts */
        try { const m = /^data:[^;]+;base64,(.*)$/.exec(pp[k].src); const ph = path.join(wd, 'p' + k + '.img'); fs.writeFileSync(ph, m ? Buffer.from(m[1], 'base64') : fs.readFileSync(pp[k].src)); const od = path.join(wd, 'w' + k);
          execFileSync('python3', [path.join(HERE, 'scripts/wear.py'), ph, od], { stdio: 'inherit', timeout: 420000, env: { ...process.env, ...(k === 1 && process.env.WEAR_FACE !== 'blank' ? { WEAR_PROMPT: 'the camera slowly moves closer to the outfit, the woman stands still with a soft natural smile, the fabric moves gently, no turning, sharp focus, high detail' } : {}) } });
          const fr = fs.readdirSync(od).filter((f) => /^f_\d+\.jpg$/.test(f)).sort(); wearClips.push(fr.map((f) => 'file://' + path.join(od, f)));
        } catch (e) { console.log('wear clip', k, 'not made:', String(e.message || e).slice(0, 160)); }
      }
      console.log('Wear clips:', wearClips.length);
    }
    if (wearClips.length) {
      hookKind = 'wear'; fullMode = true; console.log('Wearing reel (AI model, full frame, no price)');
      const WH = L([[`This ${kd} on her`, `See how this ${kd} looks when worn.`], ['Stop scrolling', `Stop scrolling, look at this ${kd}.`], [`Wedding season ready?`, `Wedding season? This ${kd} is ready.`]], [[`ये ${kd} पहनकर देखो`, `देखो ये ${kd} पहनकर कैसा लगता है।`], ['रुको, ये देखो', `रुको, ये ${kd} देखो।`], ['Wedding season ready?', `Wedding season के लिए ये ${kd} perfect है।`]]);
      const wh = pick1(seg === 'men' ? WH.map((x) => x.map((y) => y.replace('on her', 'on him'))) : WH), im = (k) => pp[k % pp.length].src;
      sc = [{ type: 'wear', big: wh[0], frames: wearClips[0], image: im(0), say: wh[1], min_duration: wearClips[0].length / 30 },
        ...(wearClips[1] ? [{ type: 'wear', big: fs2[0].lab[0], frames: wearClips[1], image: im(0), say: fs2[0].say + ' ' + says[2], min_duration: wearClips[1].length / 30 }] : []),
        { type: 'clean', style: sty, end: true, big: 'Visit alvax.in', sub: 'Shop now', image: P(0), say: L('Visit alvax.in to shop now.', 'अभी shop करने के लिए alvax.in पर जाओ।'), min_duration: 3 }];
      hookCap = '✨ ' + wh[0] + '\n🤖 Shown on our AI model';
    } else if (process.env.KIND === 'wear') { console.log('No AI wearing clip today - full-screen photo reel instead'); pp.splice(0, pp.length, ...ppAll); doFull(); } else
    if (process.env.KIND === 'pov' || (process.env.KIND !== 'angles' && Math.random() < (Number.isFinite(TUNE.povChance) ? TUNE.povChance : 0))) { // faceless POV story: close-ups of the real photo + text, music only
      povMode = true; hookKind = 'pov'; console.log('POV reel');
      const POV = { women: [`POV: you found the ${kd} for the wedding`, `POV: your cousin asks where you got this ${kd}`, `POV: the ${kd} that gets all the compliments`], men: [`POV: you finally upgraded your ${kd2}`, `POV: the ${kd2} everyone asks about`], kids: [`POV: the cutest ${kd2} for the party`], girls: [`POV: her new favourite ${kd2}`], boys: [`POV: his new favourite ${kd2}`], everyone: [`POV: you found the perfect ${kd2}`] }[seg] || [`POV: you found the perfect ${kd2}`];
      const pv = pick1(POV), dTxt = fs2[0].lab[0], im = (k) => pp[k % pp.length].src;
      sc = [{ type: 'pov', big: pv, image: im(0), pos: '50% 35%', zoom: 1.45, motion: 'in', say: '', duration: 2.6, min_duration: 2.6 },
        { type: 'pov', big: (dTxt.length < 20 ? dTxt : 'The detail') + ', up close', image: im(0), pos: '35% 55%', zoom: 2.0, motion: 'left', say: '', duration: 2.2, min_duration: 2.2 },
        { type: 'pov', big: 'And this finish', image: im(1), pos: '65% 80%', zoom: 1.9, motion: 'right', say: '', duration: 2.0, min_duration: 2.0 },
        { type: 'angle', big: 'The full look', sub: l3b[0], image: im(0), motion: 'in', zoom: 1, say: '', duration: 2.6, min_duration: 2.6 },
        { type: 'clean', style: sty, end: true, big: priceTxt || 'Shop Now', sub: 'Comment SHOP', image: P(0), say: '', duration: 2.8, min_duration: 2.8 }];
      hookCap = pv + ' 👀';
    } else
    sc.push({ type: 'clean', style: sty, end: true, big: priceTxt && hk.k !== 'season' ? priceTxt : isK ? 'SHOP NOW' : 'Shop Now', sub: priceTxt && hk.k !== 'season' ? 'Comment SHOP' : '', image: P(0), say: (priceTxt && hk.k === 'guess' ? L(`It is just ${priceTxt}. `, `सिर्फ ${priceTxt}। `) : '') + pick1(CTAS), min_duration: 3 });
    }
  }
  sc.forEach((x) => { x.bg = 'light'; });
  const FX = ['clouds', 'petals', 'confetti', 'bokeh', 'glitter']; const fx = FX[Math.floor(Date.now() / 216e5) % FX.length]; // changes every 6 hours, so consecutive reels never share an effect; console.log('Effect:', fx);
  const rnd1 = (a) => a[Math.floor(Math.random() * a.length)];
  const hkW = String(prodPick ? prodPick.name : nm).replace(/\([^)]*\)/g, ' ').replace(/[^\p{L}\p{N}\s&'-]/gu, ' ').replace(/^[A-Za-z]{1,4}[\s-]?\d+\s+/, '').trim().split(/\s+/).filter(Boolean), hkI = hkW.findIndex((x) => /^(lehenga|saree|sari|kurti|gown|anarkali|salwar|dress|shirt|jeans|frock|earrings?|necklace|bangles?|handbag|wallet|shoes?|sandals?|heels|watch|bag|top|tops|set|suit|skirt|blouse|dupatta|palazzo|leggings|kurta|shorts|tshirt|t-shirt|hoodie|jacket|mug|cap)$/i.test(x)), hkEnd = hkI >= 0 ? hkI + 1 : Math.min(hkW.length, 3);
  let hk2 = (hkW[hkEnd - 1] || 'NEW STYLE').toUpperCase(), hk1 = hkW.slice(Math.max(0, hkEnd - 3), hkEnd - 1).join(' ').toUpperCase();
  while (hk1.length > 18 && hk1.includes(' ')) hk1 = hk1.replace(/^\S+\s+/, '');
  if (hk2.length > 16) hk2 = hk2.slice(0, 16);
  const shortTitle = (n) => { let s = String(n || '').split(/[|\u2013\u2014]/)[0].replace(/\([^)]*\)/g, ' ').replace(/[^\p{L}\p{N}\s&'-]/gu, ' ').replace(/^[A-Za-z]{1,4}[\s-]?\d+\s+/, '').replace(/\b(new|beautiful|gorgeous|most|ever|stylish|latest|trendy|designer|amazing|stunning|exclusive|collection|ladies|women'?s?)\b/gi, ' ').replace(/\s+/g, ' ').trim(); let w = s.split(' ').filter(Boolean).slice(0, 4); while (w.join(' ').length > 26 && w.length > 1) w.pop(); s = w.join(' ').replace(/\s+(with|and|for|of|in|set of)$/i, ''); if (s === s.toUpperCase()) s = s.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()); return s.slice(0, 26); };
  const cover_def = { type: 'bhook', bg: 'light', image: P(0), l1: hk1, l2: hk2, ttl: shortTitle(prodPick ? prodPick.name : nm), pal: Math.floor(Math.random() * 4), ...(VN ? { vn: rnd1(['PRICE DROP', 'SPECIAL OFFER', 'MEGA DISCOUNT', 'MEGA SALE']), offer: '\u20b9' + rupees(prodPick.price) } : {}), badge: VN ? 'OFFER \u20b9' + rupees(prodPick.price) : rnd1(['NEW ARRIVAL', 'JUST IN', 'TRENDING NOW', 'BEST SELLER', 'FESTIVE PICK', 'MUST HAVE', 'FRESH DROP']), rib: rnd1(['Order Now!', 'Shop the Look!', 'Grab Yours Today!', 'Shop Now!']) };
  t = { topic: nm, fx, tag: TAG, cover_def, voice: KN ? (femaleVoice ? 'kn-IN-SapnaNeural' : 'kn-IN-GaganNeural') : HI ? (femaleVoice ? 'hi-IN-SwaraNeural' : 'hi-IN-MadhurNeural') : (femaleVoice ? 'en-IN-NeerjaNeural' : 'en-IN-PrabhatNeural'), rate: KN ? '+10%' : HI ? '+18%' : '+12%', music_volume: povMode ? 0.55 : 0.15, no_wa: false, captions: true, cover_scene: 0, scenes: sc };
}
console.log('Reel:', CUR);

// music: pick a random track from /music and copy it where the kit looks for it
const mdir = path.join(HERE, 'assets/music'); fs.mkdirSync(mdir, { recursive: true });
const mus0 = fs.readdirSync(path.join(ROOT, 'music')).filter((f) => f.endsWith('.mp3')), musF = mus0.filter((f) => /^(ref-|mk-)/.test(f)), mus = musF.length ? musF : mus0; /* product reels: the reference tracks plus the newer upbeat tracks */ const pick = mus[Math.floor(Math.random() * mus.length)];
fs.copyFileSync(path.join(ROOT, 'music', pick), path.join(mdir, pick));
const credit = (() => { try { return JSON.parse(fs.readFileSync(path.join(ROOT, 'music/credits.json'), 'utf8'))[pick] || ''; } catch { return ''; } })(); // every credited track is listed in music/credits.json

const proj = path.join(HERE, 'projects/today'); fs.rmSync(proj, { recursive: true, force: true }); fs.mkdirSync(proj, { recursive: true });
const { cap: _c, id: _i, ...script } = t; { const sc2 = script.scenes || [], last = sc2[sc2.length - 1]; if (last && last.say) { last.min_duration = Math.max(Number(last.min_duration) || 0, 3); /* the spoken WhatsApp line made every reel 4 s longer; it stays in the caption */ } } script.music = pick; script.music_volume = t.music_volume || 0.07;
try { fs.cpSync(path.join(HERE, 'assets/fonts'), path.join(proj, 'fonts'), { recursive: true }); } catch {}
fs.writeFileSync(path.join(proj, 'script.json'), JSON.stringify(script, null, 1));
execFileSync('python3', [path.join(HERE, 'scripts/voiceover.py'), proj, ...(povMode ? ['--silent'] : [])], { stdio: 'inherit' });
execFileSync('node', [path.join(HERE, 'scripts/render.mjs'), proj, '--fps', '30'], { stdio: 'inherit' });
if (hookKind === 'wear') { try { execFileSync('python3', [path.join(ROOT, '.github/lipsync/apply.py'), proj], { stdio: 'inherit', timeout: 1500000 }); } catch (e) { console.log('lip-sync skipped:', String(e.message || e).slice(0, 200)); } } // free Wav2Lip: the AI model speaks the voiceover; the reel still posts if this fails
// shrink for upload: same picture quality to the eye, about 4 Mbit/s so a 45 s reel stays near 20 MB
execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', path.join(proj, 'reel_v1.mp4'), '-vf', 'unsharp=3:3:0.35', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-crf', '17', '-maxrate', '8M', '-bufsize', '16M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'copy', '-movflags', '+faststart', path.join(proj, 'reel_small.mp4')]);
const mp4 = fs.readFileSync(path.join(proj, 'reel_small.mp4')); console.log('Video bytes', mp4.length);
if (mp4.length > 28e6) throw new Error('video too big');

const shortTitle0 = (n) => { // drops supplier codes (KPW 440, PIYU P1012, JBC DAMINI 2) and filler words so the caption names the product plainly
  let w = String(n || '').split(/[|–—]/)[0].replace(/\([^)]*\)/g, ' ').replace(/[^\p{L}\p{N}\s&'-]/gu, ' ').trim().split(/\s+/).filter(Boolean);
  const d = w.slice(0, 3).findIndex((x) => /\d/.test(x)); if (d >= 0 && w.slice(0, d).every((x) => x === x.toUpperCase())) w = w.slice(d + 1); w = w.filter((x) => !/\d/.test(x));
  const FILL = /^(new|latest|beautiful|gorgeous|stunning|premium|elegance|elegant|designer|trending|trendy|exclusive|amazing|very|nice|most|ever|stylish|collection|special|ladies|women'?s?|ethic|comfort|wear)$/i;
  const w2 = w.filter((x) => !FILL.test(x)); if (w2.length >= 2) w = w2;
  const cut = w.findIndex((x, k) => k > 1 && /^(with|and|for|in)$/i.test(x)); if (cut > 0) w = w.slice(0, cut);
  let s = w.slice(0, 5).join(' '); if (s && s === s.toUpperCase()) s = s.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()); return s; };
const TAGS = { women: '#womenfashion #ethnicwear #sareesonline #kurti #indianfashion #ootd', men: '#mensfashion #menswear #mensstyle #gentlemen #ootdmen', kids: '#kidswear #kidsfashion #babyclothes #kidsstyle', girls: '#girlsfashion #kidswear #kidsfashion #babygirl', boys: '#boysfashion #kidswear #kidsfashion #boysclothes', everyone: '#newarrivals #trending #giftideas #fashionreels' };
const seg2 = segOut;
const dl2 = prodPick ? detailLines(prodPick).map((l) => l.replace(/Price:[^|\n]*\|?\s*/, '').replace(/^💰\s*$/, '')).filter((l) => l.trim()) : [];
// caption: a short hook line first (that is all Instagram shows before "more"), then the facts, ONE ask, and a few specific hashtags
const capTitle = prodPick ? (shortTitle0(prodPick.name) || t.topic) : t.topic;
const prodTags = prodPick ? (keywordHashtags(prodPick).split(/\s+/).filter(Boolean).slice(0, 3).join(' ') || (TAGS[seg2] || TAGS.everyone).split(' ').slice(0, 3).join(' ')) : '';
const cap0 = OFFER_CAP ? (OFFER_CAP + '\n\n' + credit).trim() : (prodPick ? [
  shadeMode ? 'Which colour would you pick: 1, 2 or 3? 👇' : (hookCap || ('✨ ' + capTitle)),
  '',
  `✨ ${capTitle}${Number(prodPick.price) > 0 && !fullMode ? ' | ₹' + rupees(prodPick.price) : ''}`,
  ...(VN && Number(prodPick.originalPrice) > Number(prodPick.price) ? ['🔥 Price drop: MRP ₹' + rupees(prodPick.originalPrice) + ', now ₹' + rupees(prodPick.price)] : []),
  ...dl2.slice(0, 3),
  '',
  ...(fullMode ? ['🛍️ Visit alvax.in to shop', '🎁 First order: code WELCOME10'] : ['💬 Comment SHOP and we will send you the link', '🛍️ alvax.in | 🎁 First order: code WELCOME10']),
  '',
  [...new Set(`${prodTags} ${(TAGS[seg2] || TAGS.everyone).split(' ').slice(0, 3).join(' ')} #alvaxpress`.split(/\s+/).filter(Boolean))].slice(0, 7).join(' '),
  '',
  credit].join('\n') : `💡 ${t.topic}\n\n🎁 Use code WELCOME10 for 10% OFF your first order\nFollow AlvaX for more tips.\n\n🛍️ alvax.in\n\n#alvax #shoppingtips #onlineshopping\n\n${credit}`).trim();
const cap = (cap0 + '\n\n' + JOIN).trim();
if (DRY) { fs.writeFileSync(path.join(proj, 'caption.txt'), cap); console.log('DRY run: video made, nothing posted.\n---\n' + cap); process.exit(0); }
const coverOf = (f) => { let b = fs.readFileSync(f); for (const q of [4, 7, 10, 14]) { if (b.length < 600000) break; execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', f, ...(q >= 10 ? ['-vf', 'scale=720:-2'] : []), '-q:v', String(q), f + '.s.jpg']); b = fs.readFileSync(f + '.s.jpg'); } return 'data:image/jpeg;base64,' + b.toString('base64'); }; // well under the store's 1 MB limit even after base64 (+33%)
const cover = coverOf(path.join(proj, 'cover.jpg'));
const add1 = await adm({ action: 'socialAdd', kind: 'reel', img: cover, cap, at: Date.now() - 1000, name: OFFER_CAP ? 'Offer reel: ' + t.topic : (prodPick ? '' : 'Voice reel: ') + t.topic, pid: OFFER_CAP ? OFFER_PID : prodPick ? prodPick.id : '' });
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
if (st === 'posted') await report(true, ''); else await report(false, 'Instagram was still processing the video. It will be published when ready, check Instagram.');
