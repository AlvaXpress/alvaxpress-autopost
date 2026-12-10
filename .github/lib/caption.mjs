// Shared by the reel, story and carousel posters: product details and search words for the Instagram caption.
const clean = (s) => String(s || '').replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&#x27;?|&#39;?|&apos;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, ' ').trim();
export const rupees = (n) => Number(n).toLocaleString('en-IN');

export function facts(p) {
  const desc = clean(p.description || p.desc), hay = desc + ' ' + clean(p.name);
  const sizes = (Array.isArray(p.sizes) ? p.sizes : []).map(String).filter(Boolean).slice(0, 8);
  const colors = (Array.isArray(p.colors) ? p.colors : []).map(String).filter(Boolean).slice(0, 5);
  const fabric = (hay.match(/\b(100% ?cotton|pure cotton|poly[- ]?cotton|cotton|polyester|dri-?fit|fleece|denim|linen|silk|georgette|chiffon|rayon|viscose|terry|bio-?wash(?:ed)?)\b/i) || [])[0] || '';
  const fit = (hay.match(/\b(oversized|regular fit|slim fit|relaxed fit|loose fit|boxy fit|boxy)\b/i) || [])[0] || '';
  const features = desc.split(/(?<!\d)\.(?!\d)|[\n•|;]+|\s-\s/).map((x) => x.trim()).filter((x) => x.length >= 12 && x.length <= 70 && !/https?:|www\.|order|whatsapp|call|₹|rs\.?\s?\d/i.test(x)).slice(0, 3);
  return { price: Number(p.price) > 0 ? '₹' + rupees(p.price) : '', sizes, colors, fabric, fit, features };
}

// lines that tell the buyer what they need before they ask: price, sizes, fabric, fit, features
export function detailLines(p) {
  const f = facts(p), L = [];
  if (f.price || f.sizes.length) L.push(['💰 ' + (f.price ? 'Price: ' + f.price : ''), f.sizes.length ? 'Sizes: ' + f.sizes.join(', ') : ''].filter((x) => x.trim().length > 3).join(' | '));
  if (f.fabric || f.fit) L.push('🧵 ' + [f.fabric && 'Fabric: ' + f.fabric, f.fit && 'Fit: ' + f.fit].filter(Boolean).join(' | '));
  if (f.colors.length > 1) L.push('🎨 Colours: ' + f.colors.join(', '));
  if (f.features.length) L.push('✅ ' + f.features.join('\n✅ '));
  return L;
}

// natural search words for the product type, so the post is found in Instagram search
export function keywordHashtags(p) {
  const hay = (clean(p.name) + ' ' + JSON.stringify(p.cats || p.categories || []) + ' ' + clean(p.sub)).toLowerCase(), t = [];
  if (/t-?shirt|\btee\b|\btees\b/.test(hay)) t.push('#tshirt #tshirtsonline #customtshirt #printedtshirt');
  if (/hoodie|sweatshirt/.test(hay)) t.push('#hoodie #hoodies #hoodiesforwomen #hoodiesformen');
  if (/\bpolo\b/.test(hay)) t.push('#polotshirt #polotshirts #poloshirtmen');
  if (/saree|sari/.test(hay)) t.push('#saree #sareelove #sareesonline');
  if (/kurti|kurta/.test(hay)) t.push('#kurti #kurtiset #ethnicwear');
  if (/jewel|earring|necklace|bangle/.test(hay)) t.push('#jewellery #fashionjewellery #earrings');
  if (/hair|clip|scrunchie/.test(hay)) t.push('#hairaccessories #hairclips');
  return t.join(' ');
}

export const CTA = ['🎨 Want it customised? Comment CUSTOM','🎁 First order? Use code WELCOME10 for 10% OFF', '🛍️ Shop now at alvax.in (link in bio)', '💬 Comment SHOP to get the link'];

// the four reel looks; one is used per hour so consecutive reels differ
export const LOOKS = ['frame', 'launch', 'kinetic', 'check'];
export const lookNow = () => LOOKS[Math.floor(Date.now() / 36e5) % LOOKS.length];

// short searchable phrase for the first 3 seconds of a reel
export function hookKeyword(p) {
  const hay = (clean(p.name) + ' ' + JSON.stringify(p.cats || p.categories || []) + ' ' + clean(p.sub)).toLowerCase();
  if (/hoodie|sweatshirt/.test(hay)) return 'Custom Hoodies India';
  if (/t-?shirt|\btee\b|\btees\b/.test(hay)) return 'Custom T-Shirts India';
  if (/\bpolo\b/.test(hay)) return 'Polo T-Shirts India';
  if (/saree|sari/.test(hay)) return 'Festive Sarees India';
  if (/kurti|kurta|salwar|anarkali|suit/.test(hay)) return 'Ethnic Wear Online India';
  if (/jewel|earring|necklace|bangle/.test(hay)) return 'Jewellery Online India';
  if (/bag|purse/.test(hay)) return 'Handbags Online India';
  return 'Fashion Online India';
}

// the closing lines of a caption: one engagement line that changes (save / share / DM / comment), then the shop lines
const ENG = [
  '📌 Save this for your next shopping list',
  '👭 Share this with someone who would love it',
  '💬 DM us "CUSTOM" to make it your own',
  '❤️ Tell us in the comments: would you wear this?',
  '📌 Save this code: WELCOME10 = 10% OFF',
  '👀 Tag a friend who needs this',
];
export function ctaLines() {
  return [ENG[Math.floor(Date.now() / 36e5) % ENG.length], '🛍️ Shop now at alvax.in (link in bio)', '💬 Comment SHOP to get the link', '🎁 First order? Code WELCOME10 = 10% OFF'];
}

// added to the end of every reel caption: WhatsApp community and contact number
export const JOIN = ['⠀', '━━━━━━━━━━', '⠀', '📲 JOIN OUR WHATSAPP COMMUNITY', 'For offers and updates (link in bio)', '⠀', '💬 WhatsApp us: +91 89715 92040', '⠀', '━━━━━━━━━━', '⠀'].join('\n'); // blank-looking lines keep the gaps on Instagram
