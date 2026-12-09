// Daily fabric GSM tip reel: one topic a day from topics.mjs, English and Hindi voice on alternate days.
import path from 'node:path';
import { TOPICS } from './topics.mjs';
import { makeAndPost, alreadyPosted } from '../lib/postreel.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname);
const PREFIX = 'GSM tip: ';

if (await alreadyPosted(PREFIX, 600)) process.exit(0); // once a day: backup timers stop here

const day = Math.floor((Date.now() + 19800000) / 864e5); // India date
const want = parseInt(process.env.TOPIC || '', 10);
const t = want > 0 && want <= TOPICS.length ? TOPICS[want - 1] : TOPICS[day % TOPICS.length];
const lang = ['en', 'hi'].includes(process.env.REEL_LANG) ? process.env.REEL_LANG : day % 2 ? 'hi' : 'en'; // 25 topics, so each topic gets the other language next time round
const female = Math.floor(day / 2) % 2 === 0;
console.log('Topic:', t.title, '| language:', lang, '| voice:', female ? 'female' : 'male');

const scenes = t.scenes.map((s) => ({ ...s, say: s.say[lang] }));
const script = {
  topic: t.title, tag: 'FABRIC GSM', captions: true, cover_scene: 0,
  voice: lang === 'hi' ? (female ? 'hi-IN-SwaraNeural' : 'hi-IN-MadhurNeural') : (female ? 'en-IN-NeerjaNeural' : 'en-IN-PrabhatNeural'),
  rate: lang === 'hi' ? '+10%' : '+6%', music_volume: 0.1, scenes,
};
const cap = [
  `🧵 ${t.title} | Fabric GSM tip`,
  '',
  'GSM = grams per square metre, the weight of the fabric. It tells you how thick, warm and see-through a garment will be.',
  '',
  '👕 Our tees: 180 GSM | Oversized: 220 GSM | Hoodies: 320 GSM',
  '🛍️ Shop and design your own at alvax.in',
  '💬 Comment TIPS for more fabric tips',
  '',
  `${t.tags} #fabricweight #clothingtips #alvax #onlineshopping #customtshirt #shoppingtips #india`,
].join('\n');
await makeAndPost({ script, name: PREFIX + t.title, cap, work: path.join(HERE, 'work') });
