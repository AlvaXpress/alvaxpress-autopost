# Daily carousel post for @alvax.in (desmon 20 Dec 2026: "any idea, put it live"). Instagram shows a carousel again with
# its 2nd slide to people who scrolled past, so it gets a second chance in the feed. One alvax.in product, 3-6 of the
# shop's own photos (untouched, faces never changed), a bold "Which one? 1, 2 or 3" cover slide, keyword caption,
# 5 hashtags. ~11 am India. DRY=yes renders only (slides pushed to branch carousel-preview by the workflow).
import os, sys, json, random, urllib.request, io, re, html, time, base64, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
FONTS = os.path.join(ROOT, '.github/challenge/fonts')
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
DRY = (os.environ.get('DRY') or '').lower() in ('1', 'yes', 'true'); FORCE = (os.environ.get('FORCE') or '').lower() == 'yes'
SITE = 'https://alvaxpress.store'; PW = os.environ.get('ADMIN_PASSWORD') or ''; SHOP = 'https://alvax.in'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
DAY = int((time.time() + 19800) // 86400); W, H = 1080, 1350
# desmon 20 Dec: every post must look different -> palette, headline and fonts rotate daily
_PAL = [((250, 244, 236), (128, 0, 32)), ((255, 243, 247), (190, 30, 90)), ((240, 250, 245), (20, 110, 80)), ((255, 248, 235), (200, 90, 20)),
        ((245, 242, 255), (90, 50, 170)), ((20, 20, 24), (230, 180, 60)), ((235, 245, 255), (20, 70, 150))]
BG, ACC = _PAL[DAY % len(_PAL)]; TXT = (240, 240, 240) if sum(BG) < 200 else (40, 40, 40)
HEADS = ['WHICH ONE IS YOURS?', 'PICK YOUR FAVOURITE', 'SHAADI LOOK: KAUNSA?', 'SIRF EK CHUNO!', 'YOUR VIBE: 1 TO {N}?', 'BESTIE KE LIYE KAUNSA?', 'WEDDING SEASON PICKS']
HEAD = HEADS[DAY % len(HEADS)]
TFONTS = ['LuckiestGuy-Regular.ttf', 'TitanOne-Regular.ttf', 'LilitaOne-Regular.ttf', 'Chewy-Regular.ttf']; TF = TFONTS[DAY % len(TFONTS)]
def log(*a): print(*a, flush=True)
if not DRY and not FORCE:  # GitHub timers fire late: wait for 11 am India, post only 11 am - 12:30 pm
    m = int((time.time() + 19800) % 86400 // 60)
    if 5 * 60 + 30 <= m < 11 * 60: log(f'Waiting {11 * 60 - m} min for 11 am India.'); time.sleep((11 * 60 - m) * 60)
    elif not (11 * 60 <= m < 12 * 60 + 30): log('Outside the 11 am India slot - nothing to do.'); sys.exit(0)
def get(u, binary=False):
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
    return r if binary else r.decode('utf-8', 'replace')
def adm(body):
    for k in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(SITE + '/api/admin', data=json.dumps(body).encode(), headers={'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github', **UA}), timeout=120)
            return json.loads(r.read().decode() or '{}')
        except Exception as e:
            if k == 3: raise
            log('store call retry', str(e)[:120]); time.sleep(5)
q = (adm({'action': 'socialGet'}).get('q') or []) if PW else []
if not DRY and not FORCE and any((x.get('name') or '').startswith('Carousel: ') and x.get('st') in ('posted', 'queued') and time.time() * 1000 - (x.get('done') or x.get('at') or 0) < 20 * 3600e3 for x in q):
    log('Carousel already posted today.'); sys.exit(0)
recent = set(x.get('pid') for x in q[-80:] if x.get('pid'))

def product(slug):
    t = get(f'{SHOP}/product/{slug}')
    for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S):
        try: data = json.loads(m)
        except Exception: continue
        for d in (data if isinstance(data, list) else [data]):
            if isinstance(d, dict) and d.get('@type') == 'Product':
                off = d.get('offers') or {}; off = off[0] if isinstance(off, list) and off else off
                if 'OutOfStock' in str(off.get('availability', '')): return None
                imgs = d.get('image') or []; imgs = [imgs] if isinstance(imgs, str) else imgs
                return {'id': slug, 'name': html.unescape(d.get('name') or slug), 'images': [i for i in imgs if str(i).startswith('https://')], 'url': f'alvax.in/product/{slug}'}
    return None
sm = get(SHOP + '/sitemap.xml')
slugs = list(dict.fromkeys(re.findall(r'<loc>https://alvax\.in/product/([^<]+)</loc>', sm)))
slugs = [s for s in slugs if not re.search(r'(^|-)(men|mens|boys?|kids?|baby)(-|$)', s)]
random.Random(DAY * 17 + int(os.environ.get('SEED') or 0)).shuffle(slugs); slugs.sort(key=lambda s: s in recent)
P, photos = None, []
for slug in slugs[:60]:
    try: p = product(slug)
    except Exception as e: log('skip', slug, str(e)[:80]); continue
    if not p or len(p['images']) < 3: continue
    if not re.search(r'saree|lehenga|anarkali|gown|kurta|kurti|suit|sharara|salwar|choli|dupatta|ethnic', p['name'].lower()): continue  # women's ethnic focus (no bags etc.)
    ph = []
    for u in p['images'][:8]:
        try:
            im = Image.open(io.BytesIO(get(u, True))).convert('RGB')
            if min(im.size) >= 700 and im.height >= im.width: ph.append(im)  # portrait photos only
        except Exception: pass
    if len(ph) >= 3: P, photos = p, ph[:5]; break
if not P: log('no product with 3+ good photos - nothing posted'); sys.exit(0)
name = re.sub(r'\s+', ' ', re.sub(r'[^\w\s&\'-]', ' ', P['name'].split('|')[0])).strip(); name = name.title() if name.isupper() else name
low = name.lower(); kind = next((k for k in ['saree', 'lehenga', 'anarkali', 'gown', 'kurta set', 'kurti', 'kurta', 'suit', 'co-ord', 'dress'] if k in low), 'outfit')
log('Product:', name, '|', len(photos), 'photos')

def fit(im):  # whole photo, nothing cut, on a soft blurred copy of itself (4:5 feed size)
    bg = im.resize((W, round(im.height * W / im.width))).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(28))
    bg = Image.blend(bg, Image.new('RGB', (W, H), BG), 0.35)
    s = min(W / im.width, H / im.height); fg = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2)); return bg
def F(n, s): return ImageFont.truetype(os.path.join(FONTS, n), s)
def pill(d, xy, text, font, fill, bg):
    x, y = xy; tw = d.textlength(text, font=font); d.rounded_rectangle((x - tw / 2 - 28, y - 44, x + tw / 2 + 28, y + 44), radius=44, fill=bg); d.text((x, y), text, font=font, fill=fill, anchor='mm')
N = len(photos); nums = ', '.join(str(i + 1) for i in range(N - 1)) + f' ya {N}'
# slide 1: a grid of all the looks with numbers + the question
c = Image.new('RGB', (W, H), BG); cols = 2 if N <= 4 else 3; rows = math.ceil(N / cols); gw = (W - 60 - 20 * (cols - 1)) // cols; gh = (H - 330 - 20 * (rows - 1)) // rows
d = ImageDraw.Draw(c)
for i, im in enumerate(photos):
    s = max(gw / im.width, gh / im.height); t = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS); t = t.crop(((t.width - gw) // 2, 0, (t.width - gw) // 2 + gw, gh))  # keep the top (face) in view
    x = 30 + (i % cols) * (gw + 20); y = 250 + (i // cols) * (gh + 20); c.paste(t, (x, y)); d.ellipse((x + 14, y + 14, x + 84, y + 84), fill=ACC); d.text((x + 49, y + 49), str(i + 1), font=F('LilitaOne-Regular.ttf', 46), fill='white', anchor='mm')
_hf = F(TF, 84)
while d.textlength(HEAD.replace('{N}', str(N)), font=_hf) > W - 60: _hf = F(TF, _hf.size - 4)
d.text((W // 2, 92), HEAD.replace('{N}', str(N)), font=_hf, fill=ACC, anchor='mm')
d.text((W // 2, 180), f'Comment {nums} 👇'.replace(' 👇', ''), font=F('LilitaOne-Regular.ttf', 54), fill=TXT, anchor='mm')
pill(d, (W // 2, H - 52), 'Swipe for every look  →', F('LilitaOne-Regular.ttf', 40), 'white', ACC)
slides = [c]
for i, im in enumerate(photos):
    s_ = fit(im); dd = ImageDraw.Draw(s_); pill(dd, (W // 2, H - 70), f'Look {i + 1} of {N}', F('LilitaOne-Regular.ttf', 44), 'white', ACC); slides.append(s_)
e = Image.new('RGB', (W, H), ACC); d = ImageDraw.Draw(e)
for y, t, f in [(470, 'Liked it?', F('LuckiestGuy-Regular.ttf', 110)), (640, 'Shop at alvax.in', F('LilitaOne-Regular.ttf', 84)), (780, 'Delivery all over India', F('LilitaOne-Regular.ttf', 54)), (900, 'Follow @alvax.in', F('LilitaOne-Regular.ttf', 64)), (1060, 'Send this to a friend', F('LilitaOne-Regular.ttf', 54))]:
    d.text((W // 2, y), t, font=f, fill='white', anchor='mm')
slides.append(e)
urls = []
for i, s_ in enumerate(slides[:8]):
    fn = os.path.join(OUT, f'slide{i + 1}.jpg'); q_ = 92
    while True:
        s_.save(fn, quality=q_); b = open(fn, 'rb').read()
        if len(base64.b64encode(b)) < 1350000 or q_ < 60: break
        q_ -= 6
    urls.append('data:image/jpeg;base64,' + base64.b64encode(b).decode())
TAGS = {'saree': '#saree #sareelove', 'lehenga': '#lehenga #lehengacholi', 'anarkali': '#anarkali #anarkalisuit', 'gown': '#ethnicgown #partywear'}.get(kind, '#kurtaset #kurti')
cap = '\n'.join([f'{name}: which look is yours? 1 to {N} 👇', '', f'Swipe to see all {N} looks, then comment your number.', '💌 Send this to the friend you shop with for the wedding season', '',
                 f'🛍️ Shop: {P["url"]}', '📲 WhatsApp: +91 89715 92040', '🚚 Delivery all over India', '📸 Follow @alvax.in for new arrivals every day', '',
                 f'{TAGS} #ethnicwear #onlineshopping #alvax'])
open(os.path.join(OUT, 'caption.txt'), 'w').write(cap)
if DRY or not PW: log('DRY: slides made, nothing posted.\n' + cap); sys.exit(0)
r = adm({'action': 'socialAdd', 'kind': 'car', 'imgs': urls, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': 'Carousel: ' + name[:70], 'pid': P['id']})
log('Queued:', r)
if not r.get('ok'): sys.exit(1)
r2 = adm({'action': 'socialNow', 'id': r.get('id')})  # post it now (a carousel needs no video processing)
log('Posted:', r2)
if not r2.get('ok'): sys.exit(1)
