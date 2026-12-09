// Plans the daily festival / offer reel: which Indian or UAE date is coming, or an evergreen offer when none is near.
import fs from 'node:fs'; import path from 'node:path'; import { lookNow } from '../lib/caption.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname);
export function plan(now = new Date()) {
  const cal = JSON.parse(fs.readFileSync(path.join(HERE, 'calendar.json'), 'utf8'));
  const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()) + 5.5 * 36e5 > 0 ? Date.UTC(...new Date(now.getTime() + 5.5 * 36e5).toISOString().slice(0, 10).split('-').map((v, i) => i === 1 ? +v - 1 : +v)) : 0; // today's date in India
  let best = null;
  for (const e of cal) { const [y, m, d] = e.d.split('-').map(Number); const left = Math.round((Date.UTC(y, m - 1, d) - today) / 864e5); if (left >= 0 && left <= e.win && (!best || left < best.left)) best = { ev: e, left }; }
  const doy = Math.floor(today / 864e5);
  return { ...(best || {}), theme: best ? 'event' : ['welcome', 'cashback', 'gifts', 'easy'][doy % 4], voiceFemale: doy % 2 === 1 };
}
export function build(pl, picks, cb, lg = 'hi') {
  const HI = lg === 'hi', KN = lg === 'kn', T = (en, hi, kn) => (KN ? kn : HI ? hi : en); // one language per reel // picks: [{src,label,name}], cb: public cashback settings {on,type,value}
  const cbTxt = cb && cb.on ? (cb.type === 'fixed' ? `repeat customers को हर अगले order पर ${cb.value} रुपये cashback` : `repeat customers को हर अगले order पर ${cb.value} परसेंट cashback`) : '';
  const cbSay = cb && cb.on ? T(cb.type === 'fixed' ? `Rs ${cb.value} cashback on every next order for repeat customers` : `${cb.value} percent cashback on every next order for repeat customers`, cbTxt, cb.type === 'fixed' ? `ಮರುಖರೀದಿ ಗ್ರಾಹಕರಿಗೆ ಪ್ರತಿ ಮುಂದಿನ ಆರ್ಡರ್‌ಗೆ ${cb.value} ರೂಪಾಯಿ ಕ್ಯಾಶ್‌ಬ್ಯಾಕ್` : `ಮರುಖರೀದಿ ಗ್ರಾಹಕರಿಗೆ ಪ್ರತಿ ಮುಂದಿನ ಆರ್ಡರ್‌ಗೆ ${cb.value} ಶೇಕಡಾ ಕ್ಯಾಶ್‌ಬ್ಯಾಕ್`) : '';
  const cbEn = cb && cb.on ? (cb.type === 'fixed' ? `Rs ${cb.value} CASHBACK` : `${cb.value}% CASHBACK`) : '';
  let topic, pre, main, script, ribbon, ribsub, open, tail, tag;
  if (pl.theme === 'event') {
    const e = pl.ev; topic = e.en + ' offer'; pre = 'FESTIVE'; main = e.short; script = 'special offer'; ribbon = 'FESTIVE OFFER'; ribsub = 'CODE WELCOME10 = 10% OFF'; tag = e.en.toUpperCase().slice(0, 18);
    open = (pl.left === 0 ? T(`Happy ${e.en}!`, e.wish, `${e.en} ಶುಭಾಶಯಗಳು!`) : T(`${e.en} is ${pl.left === 1 ? 'tomorrow' : `only ${pl.left} days away`}! See special offers for your loved ones.`, `${e.en} ${pl.left === 1 ? 'कल है' : `सिर्फ ${pl.left} दिन दूर है`}! अपनों के लिए खास offer देखो।`, `${e.en} ${pl.left === 1 ? 'ನಾಳೆ' : `ಇನ್ನು ${pl.left} ದಿನ ಮಾತ್ರ`}! ನಿಮ್ಮವರಿಗಾಗಿ ವಿಶೇಷ ಆಫರ್ ನೋಡಿ.`)) + ' ' + (cbSay ? cbSay + T(' and ', ' और ', ' ಮತ್ತು ') : '') + T('ten percent off on your first order.', 'पहले order पर दस परसेंट छूट।', 'ಮೊದಲ ಆರ್ಡರ್‌ಗೆ ಹತ್ತು ಶೇಕಡಾ ರಿಯಾಯಿತಿ.');
  } else if (pl.theme === 'welcome') {
    topic = 'First order 10% OFF'; pre = 'WELCOME'; main = '10% OFF'; script = 'your first order'; ribbon = 'CODE WELCOME10'; ribsub = 'ON YOUR FIRST ORDER'; tag = 'WELCOME OFFER';
    open = T('Shopping for the first time? Enter code WELCOME10 and get ten percent off.', 'पहली बार shopping कर रहे हो? WELCOME10 code डालो और पाओ दस परसेंट छूट।', 'ಮೊದಲ ಬಾರಿ ಶಾಪಿಂಗ್ ಮಾಡುತ್ತಿದ್ದೀರಾ? WELCOME10 ಕೋಡ್ ಹಾಕಿ, ಹತ್ತು ಶೇಕಡಾ ರಿಯಾಯಿತಿ ಪಡೆಯಿರಿ.');
  } else if (pl.theme === 'cashback') {
    topic = (cbEn || 'Cashback') + ' for repeat customers'; pre = 'REPEAT CUSTOMERS'; main = 'Cashback'; script = 'in your wallet'; ribbon = cbEn || 'WALLET CASHBACK'; ribsub = 'USE IT ON YOUR NEXT ORDER'; tag = 'CASHBACK';
    open = (cbSay ? cbSay + T('.', ' पाओ।', ' ಪಡೆಯಿರಿ.') : T('Repeat customers get wallet cashback.', 'repeat customers को wallet cashback मिलता है।', 'ಮರುಖರೀದಿ ಗ್ರಾಹಕರಿಗೆ ವಾಲೆಟ್ ಕ್ಯಾಶ್‌ಬ್ಯಾಕ್ ಸಿಗುತ್ತದೆ.')) + ' ' + T('That money works automatically on your next order.', 'वो पैसे अगले order में अपने आप काम आते हैं।', 'ಆ ಹಣ ನಿಮ್ಮ ಮುಂದಿನ ಆರ್ಡರ್‌ನಲ್ಲಿ ತಾನಾಗಿ ಬಳಕೆಯಾಗುತ್ತದೆ.');
  } else if (pl.theme === 'gifts') {
    topic = 'Gift ideas for your family'; pre = 'GIFT IDEAS'; main = 'For Everyone'; script = 'under one roof'; ribbon = 'SHOP THE LATEST'; ribsub = 'CODE WELCOME10 = 10% OFF'; tag = 'GIFT IDEAS';
    open = T('Looking for a gift for your loved ones? Have a look, something special for everyone.', 'अपनों के लिए gift ढूंढ रहे हो? ये देखो, हर किसी के लिए कुछ खास।', 'ನಿಮ್ಮವರಿಗೆ ಉಡುಗೊರೆ ಹುಡುಕುತ್ತಿದ್ದೀರಾ? ಇದನ್ನು ನೋಡಿ, ಎಲ್ಲರಿಗೂ ಏನಾದರೂ ವಿಶೇಷ.');
  } else {
    topic = 'Order in 3 easy steps'; pre = 'SO EASY'; main = 'Shop Online'; script = 'in 3 steps'; ribbon = 'ALVAX.IN'; ribsub = 'CODE WELCOME10 = 10% OFF'; tag = 'EASY ORDER';
    open = T('Shopping from home is easy now. Let us see how.', 'घर बैठे shopping करना अब आसान है। चलो देखते हैं, कैसे।', 'ಮನೆಯಲ್ಲೇ ಕುಳಿತು ಶಾಪಿಂಗ್ ಮಾಡುವುದು ಈಗ ಸುಲಭ. ಹೇಗೆಂದು ನೋಡೋಣ.');
  }
  const lines = [T('You will find this at our store.', 'ये सब हमारे store पर मिलेगा।', 'ಇದೆಲ್ಲ ನಮ್ಮ ಸ್ಟೋರ್‌ನಲ್ಲಿ ಸಿಗುತ್ತದೆ.'), T('There is a lot more like this.', 'ऐसे और भी बहुत कुछ है।', 'ಇಂತಹದ್ದು ಇನ್ನೂ ಬಹಳಷ್ಟಿದೆ.'), T('Quality and style, both in one place.', 'Quality और style, दोनों एक जगह।', 'ಗುಣಮಟ್ಟ ಮತ್ತು ಸ್ಟೈಲ್, ಎರಡೂ ಒಂದೇ ಕಡೆ.')];
  const bd = pl.theme === 'cashback' && cb && cb.on && cb.type !== 'fixed' ? [cb.value + '%', 'CASHBACK'] : ['10%', 'OFF'];
  // same clean looks as the product reels: one whole photo per cut, one big line, SHOP NOW at the end
  const style = lookNow(), sty = style === 'kinetic' ? undefined : style, isK = style === 'kinetic', MO = ['in', 'out', 'left', 'right'];
  const short = (n) => String(n || '').split(/\s+/).slice(0, 3).join(' ').slice(0, 22);
  // same pattern as the approved product reels: full-screen photos, labelled scenes, close up, Shop Now end
  const MOs2 = ['in', 'left', 'out', 'right'].sort(() => Math.random() - 0.5);
  const sc = [{ type: 'angle', big: main, sub: ribbon, image: picks[0].src, motion: MOs2[0], say: open, min_duration: 3.2 }];
  picks.slice(0, 3).forEach((p, k) => sc.push({ type: 'angle', big: short(p.name), sub: ['Just in', 'Top pick', 'Must have'][k % 3], image: p.src, motion: MOs2[(k + 1) % 4], say: `${p.name}. ${lines[k % 3]}`, min_duration: 2.4 }));
  sc.push({ type: 'angle', big: 'Close up', sub: 'Detailed', image: picks[0].src, motion: 'in', zoom: 1.1, say: T('Look at the detail. Every piece has quality.', 'ज़रा detail देखो। हर piece में quality है।', 'ವಿವರ ನೋಡಿ. ಪ್ರತಿ ಉಡುಪಿನಲ್ಲೂ ಗುಣಮಟ್ಟ ಇದೆ.'), min_duration: 2.6 });
  sc.push({ type: 'clean', style: sty, end: true, big: isK ? 'SHOP NOW' : 'Shop Now', sub: '', image: picks[0].src, say: T('Getting the offer is easy. Open the website, enter WELCOME10. Tap shop now, AlvaX.', 'Offer पाना आसान है। website खोलो, WELCOME10 डालो। Shop now दबाओ, AlvaX।', 'ಆಫರ್ ಪಡೆಯುವುದು ಸುಲಭ. ವೆಬ್‌ಸೈಟ್ ತೆರೆಯಿರಿ, WELCOME10 ಹಾಕಿ. ಶಾಪ್ ನೌ ಒತ್ತಿ, ಆಲ್ವಾಎಕ್ಸ್‌ಪ್ರೆಸ್.'), min_duration: 3.4 });
  const cover_def = { type: 'bhook', bg: 'light', image: picks[0].src, l1: String(pre).toUpperCase(), l2: String(main).toUpperCase().slice(0, 16), ttl: String(main).slice(0, 22), pal: Math.floor(Math.random() * 4), badge: String(ribbon).toUpperCase().slice(0, 18), rib: 'Shop Now!' };
  sc.forEach((x) => { x.bg = 'light'; });
  const FX = pl.theme === 'event' ? ['confetti', 'glitter', 'petals', 'bokeh'] : ['bokeh', 'confetti', 'glitter', 'clouds', 'petals'];
  const fx = FX[Math.floor(Date.now() / 864e5) % FX.length];
  const t = { topic, fx, tag, cover_def, voice: (pl.voiceFemale || (pl.ev && pl.ev.seg === 'women')) ? (KN ? 'kn-IN-SapnaNeural' : HI ? 'hi-IN-SwaraNeural' : 'en-IN-NeerjaNeural') : (KN ? 'kn-IN-GaganNeural' : HI ? 'hi-IN-MadhurNeural' : 'en-IN-PrabhatNeural'), rate: KN ? '+10%' : HI ? '+18%' : '+12%', music_volume: 0.15, captions: true, cover_scene: 0, scenes: sc };
  const evTags = pl.ev ? '#' + pl.ev.en.replace(/[^A-Za-z]/g, '').toLowerCase() + ' #festivaloffer ' : '';
  const cap = `🎉 ${topic}\n\n🎁 Use code WELCOME10 for 10% OFF${cbEn ? '\n💰 ' + cbEn + ' in your wallet for repeat customers (2nd order onwards)' : ''}\n💬 Comment SHOP and we will send you the link\n🛍️ alvax.in (link in bio)\n\n${evTags}#alvax #offers #onlineshopping #sale #reels #udupi #india`;
  return { t, cap };
}
