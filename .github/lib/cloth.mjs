// Only clothing is used for autoposted reels, stories and carousels (no jewellery, shoes, bags, gifts or accessories).
const NOT = /jewel|necklace|earring|bangle|mangalsutra|mangal|chain\b|pendant|bracelet|ring\b|anklet|bindi|shoe|sandal|slipper|sneaker|heels|footwear|flip.?flop|loafer|boot|bag\b|bags\b|handbag|purse|wallet|backpack|clutch|watch|belt|cap\b|mug|gift|bottle|keychain|accessor|cosmetic|perfume|sunglass|goggle|hair|clip|scrunch|socks?\b/;
const YES = /saree|sari|kurti|kurta|lehenga|gown|dress|anarkali|salwar|palazzo|dupatta|co-?ord|top\b|tops\b|shirt|t-?shirt|tee\b|hoodie|jacket|jeans|trouser|pant|skirt|blouse|leggings|churidar|night.?suit|nighty|kaftan|tunic|shrug|suit\b|jogger|short|sweat|frock|set\b/;
export const isCloth = (p) => {
  const cats = (p.cats || p.categories || []).map(String).join(' '), h = (p.name + ' ' + cats + ' ' + String(p.subcat || p.sub || '') + ' ' + String(p.type || '')).toLowerCase();
  if (/jewellery|accessories|gifts|footwear|bags/.test(cats.toLowerCase())) return false;
  if (NOT.test(h) && !YES.test(h)) return false;
  if (NOT.test(String(p.name).toLowerCase()) && !/saree|sari|kurti|gown|dress|top\b|shirt|suit|set\b/.test(String(p.name).toLowerCase())) return false;
  return YES.test(h) || /men|women|kids|sarees|shescale|hindustan/.test(cats.toLowerCase());
};
