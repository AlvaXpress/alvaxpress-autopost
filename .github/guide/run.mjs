// "How to shop on AlvaX" reel: real screenshots of the live shop in a phone frame, with taps, typing and an AI voice.
import path from 'node:path';
import { capture } from './capture.mjs';
import { makeAndPost, alreadyPosted, DRY } from '../lib/postreel.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname);
const PREFIX = 'Shop guide: ';
const SHOP = (process.env.SHOP_URL || 'https://alvax.in/').replace(/\/?$/, '/');

// GitHub timers fire hours late: a live guide only starts between 6:30 pm and 11:59 pm India (FORCE=yes overrides).
{ const t = new Date(Date.now() + 19800000), m = t.getUTCHours() * 60 + t.getUTCMinutes();
  if (!DRY && (process.env.FORCE || '').toLowerCase() !== 'yes') {
    if (m >= 14 * 60 && m < 20 * 60 + 15) { console.log('Waiting until 8:15 pm India to post.'); await new Promise(r => setTimeout(r, (20 * 60 + 15 - m) * 60000)); }
    else if (m < 18 * 60 + 30) { console.log('Outside the evening window - not posting now.'); process.exit(0); } } }
if (await alreadyPosted(PREFIX, 600)) process.exit(0);

const day = Math.floor((Date.now() + 19800000) / 864e5);
const lang = ['en', 'hi'].includes(process.env.REEL_LANG) ? process.env.REEL_LANG : Math.floor(day / 3.5) % 2 ? 'hi' : 'en'; // two posts a week: English and Hindi take turns
const female = Math.random() < 0.5;
const ALL = ['saree', 'kurti', 'gown', 'lehenga', 'anarkali', 'kurta set', 'salwar'];
const terms = [...ALL.slice(day % ALL.length), ...ALL.slice(0, day % ALL.length)];
const L = (en, hi) => (lang === 'hi' ? hi : en);

let c; try { c = await capture({ url: SHOP, terms, chrome: process.env.CHROME_PATH || '/usr/bin/google-chrome', debugDir: path.join(HERE, 'work/debug') }); }
catch (e) { console.error('Browsing the shop failed:', e.message); process.exit(DRY ? 0 : 1); } // a test run does not send a failure email
const S = c.steps, VH = 844;
const fit = (y, shot) => Math.max(0, Math.min(Math.round(y), (shot.h || VH) - VH));
const tap = (b, at) => (b ? [{ x: b.x, y: b.y, at }] : []);
const sc = [];
sc.push({ type: 'browse', step: '', label: 'How to shop on AlvaX', shot: S.home.shot, y0: 0, y1: fit(1300, S.home.shot), scroll_from: 0.12, scroll_to: 0.92,
  say: L('Shopping on AlvaX is super easy. Open alvax dot in on your phone.', 'AlvaX पर shopping बहुत आसान है। अपने phone पर alvax dot in खोलो।'), min_duration: 3.6 });
if (S.search) { const b = S.search.box; sc.push({ type: 'browse', step: '1', label: 'Search', shot: S.search.shot, y0: 0, y1: 0, taps: tap(b, 0.06),
  typing: { x: b.left + 2, y: b.top + 3, w: b.w - 6, h: b.h - 6, text: S.search.term, t0: 0.5, t1: 1.6 },
  say: L(`Tap search and type what you want, like ${S.search.term}.`, `Search पर tap करो और लिखो, जैसे ${S.search.term}।`), min_duration: 3.2 }); }
{ const r = S.results; sc.push({ type: 'browse', step: '2', label: 'Pick a style', shot: r.shot, y0: 0, y1: fit((r.card ? r.card.top : 600) - 230, r.shot), scroll_from: 0.08, scroll_to: 0.7, taps: tap(r.card, 0.86),
  say: L('Scroll through the styles and tap the one you love.', 'Styles देखो, और जो पसंद आए उस पर tap करो।'), min_duration: 3.4 }); }
{ const p = S.product, anchor = p.sizeBox || p.colorBox || p.addBox; sc.push({ type: 'browse', step: '3', label: p.sizeBox ? 'Choose your size' : 'Check the details', shot: p.shot, y0: 0, y1: fit((anchor ? anchor.top : 900) - 520, p.shot), scroll_from: 0.1, scroll_to: 0.7,
  taps: [...tap(p.colorBox, 0.74), ...tap(p.sizeBox, 0.88)],
  say: p.sizeBox ? L('See the photos and details, then pick your size.', 'Photos और details देखो, फिर अपना size चुनो।') : L('See the photos and all the details.', 'Photos और सारी details देखो।'), min_duration: 3.6 }); }
{ const k = S.picked, y = fit((k.addBox ? k.addBox.top : 900) - 560, k.shot); sc.push({ type: 'browse', step: '4', label: 'Add to cart', shot: k.shot, y0: y, y1: y, taps: tap(k.addBox, 0.4),
  say: S.cart.empty ? L('Tap add to cart, then check out and pay securely online.', 'Add to cart पर tap करो, फिर checkout करके safe तरीके से online pay करो।') : L('Tap add to cart.', 'Add to cart पर tap करो।'), min_duration: 2.4 }); }
if (!S.cart.empty) sc.push({ type: 'browse', step: '5', label: 'Checkout', shot: S.cart.shot, y0: 0, y1: fit((S.cart.goBox ? S.cart.goBox.y : 0) - 560, S.cart.shot), scroll_from: 0.1, scroll_to: 0.5, taps: tap(S.cart.goBox, 0.65),
  say: L('Open your cart, add your delivery details, and pay securely online.', 'Cart खोलो, delivery details भरो, और safe तरीके से online pay करो।'), min_duration: 3.4 });
let stepN = S.cart.empty ? 5 : 6;
if (S.checkout && S.checkout.shot && /checkout/i.test(S.checkout.url || '')) { const k = S.checkout; sc.push({ type: 'browse', step: String(stepN++), label: k.login ? 'Login with OTP' : 'Checkout', shot: k.shot, y0: 0, y1: 0, taps: tap(k.otpBox, 0.3),
  say: k.login ? L('Tap proceed to checkout, and log in with your mobile number. You get a one time code.', 'Proceed to checkout पर tap करो, और अपने mobile number से login करो। OTP आएगा।') : L('Tap proceed to checkout.', 'Proceed to checkout पर tap करो।'), min_duration: 3.4 }); }
if (S.cart.secBox) { const y = fit(S.cart.secBox.top - 560, S.cart.shot); sc.push({ type: 'browse', step: String(stepN++), label: 'Pay securely', shot: S.cart.shot, y0: y, y1: y, taps: tap(S.cart.secBox, 0.5),
  say: L('Add your address and pay securely online, with UPI, card or net banking.', 'Address भरो, और UPI, card या net banking से safe तरीके से online pay करो।'), min_duration: 3.6 }); }
sc.push({ type: 'clean', bg: 'light', end: true, big: 'Shop Now', sub: '', image: S.picked.shot.page,
  say: L('Delivery all over India. Shop now at alvax dot in, and follow us on Instagram!', 'पूरे India में delivery। अभी alvax dot in पर shop करो, और Instagram पर follow करो!'), min_duration: 4 });

const script = { topic: 'How to shop on AlvaX', tag: 'SHOP GUIDE', captions: true, cover_scene: 0,
  voice: lang === 'hi' ? (female ? 'hi-IN-SwaraNeural' : 'hi-IN-MadhurNeural') : (female ? 'en-IN-NeerjaNeural' : 'en-IN-PrabhatNeural'),
  rate: lang === 'hi' ? '+12%' : '+8%', music_volume: 0.1, scenes: sc };
console.log('Shop guide:', lang, '| searched:', S.search ? S.search.term : '-', '| product:', S.product.name, S.product.price, S.product.size || '');
const cap = [
  '🛍️ How to shop on AlvaX in 30 seconds',
  '',
  '1️⃣ Open alvax.in',
  '2️⃣ Search what you love',
  '3️⃣ Pick a style and your size',
  '4️⃣ Add to cart',
  '5️⃣ Add delivery details and pay securely online (UPI / card)',
  '',
  '🚚 Delivery all over India',
  '📸 Follow @alvax.in for a new product every day',
  '💬 Comment SHOP and we will send you the link',
  '',
  '#alvax #onlineshopping #shoponline #howtoshop #sarees #kurtis #ethnicwear #indianfashion #shoppingtips #udupi #india',
].join('\n');
await makeAndPost({ script, name: PREFIX + 'How to shop on AlvaX', cap, work: path.join(HERE, 'work') });
