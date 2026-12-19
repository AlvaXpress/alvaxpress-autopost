// Daily style-tip reel for @alvax.in (desmon 19 Dec 2026: target 2,000 followers, "do whatever you want"): original,
// saveable how-to content in the 5 pm India slot. English and Hindi voice on alternate days. Free tools only.
import path from 'node:path';
import { TOPICS } from './topics.mjs';
import { makeAndPost, alreadyPosted, DRY } from '../lib/postreel.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname);
const PREFIX = 'Style tip: ';
// GitHub timers fire late: a run that starts in the afternoon waits until 5 pm India, then posts (FORCE=yes skips this)
{ const t = new Date(Date.now() + 19800000), m = t.getUTCHours() * 60 + t.getUTCMinutes();
  if (!DRY && (process.env.FORCE || '').toLowerCase() !== 'yes') {
    if (m >= 11 * 60 + 30 && m < 17 * 60) { console.log('Waiting until 5 pm India to post.'); await new Promise((r) => setTimeout(r, (17 * 60 - m) * 60000)); }
    else if (m < 17 * 60 || m >= 19 * 60) { console.log('Outside the 5-7 pm India window - not posting now.'); process.exit(0); } } }
if (await alreadyPosted(PREFIX, 600)) process.exit(0);

const day = Math.floor((Date.now() + 19800000) / 864e5);
const want = parseInt(process.env.TOPIC || '', 10);
const t = want > 0 && want <= TOPICS.length ? TOPICS[want - 1] : TOPICS[day % TOPICS.length];
const lang = ['en', 'hi'].includes(process.env.REEL_LANG) ? process.env.REEL_LANG : Math.floor(day / TOPICS.length) % 2 ? 'hi' : 'en';
console.log('Topic:', t.title, '| language:', lang);
const scenes = t.scenes.map((s) => ({ ...s, say: s.say[lang] }));
const script = { topic: t.title, tag: 'STYLE TIP', captions: true, cover_scene: 0,
  first_comment: 'Kaunsi tip sabse useful lagi? Aur kis topic pe tip chahiye? Comment karo 👇', voice: lang === 'hi' ? 'hi-IN-SwaraNeural' : 'en-IN-NeerjaNeural', rate: lang === 'hi' ? '+10%' : '+8%', music_volume: 0.1, scenes };
const cap = [
  `✨ ${t.title} | Style tip`, '',
  '📌 Save this for your next function',
  '💌 Send it to the friend who needs it',
  '💬 Comment TIPS for more',
  '📸 Follow @alvax.in for a new style tip every day',
  '🛍️ Shop sarees, kurta sets and lehengas at alvax.in',
  '🚚 Delivery all over India', '',
  `${t.tags} #styletips #alvax`,
].join('\n');
await makeAndPost({ script, name: PREFIX + t.title, cap, work: path.join(HERE, 'work') });
