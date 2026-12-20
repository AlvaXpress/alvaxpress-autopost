# "Clothing Business Challenge, Day N/365" (desmon, 13 Dec 2026): one reel a day, one new alvax.in product each day.
#  0-4 s   hook: "Dost, maine ek challenge start kiya hai: 1 saal mein 1 profitable clothing business. Aaj Day N."
#  then    today's product: what it is, its fabric (from the product page), price
#  then    its colours (from the shop's own variant list), one shot per colour where a matching photo exists
#  end     "Kaunsa colour pasand aaya? Comment karo", WhatsApp, alvax.in, "Kal Day N+1"
# Free male voice (Microsoft Madhur, Hindi, via edge-tts), Hinglish typed captions, AlvaX badge, cover "DAY N/365".
# The day number counts up by itself from CHALLENGE_START (India date). DRY=yes makes the video only (posts nothing).
import os, sys, json, math, random, subprocess, urllib.request, io, shutil, asyncio, base64, time, re, html, datetime
def sh(*a): subprocess.run(list(a), check=True)
def log(*a): print(*a, flush=True)
sh(sys.executable, '-m', 'pip', 'install', '-q', 'rembg', 'onnxruntime', 'numpy<2', 'pillow', 'edge-tts')
subprocess.run([sys.executable, '-m', 'pip', 'uninstall', '-y', '-q', 'opencv-python-headless', 'opencv-python'])
sh(sys.executable, '-m', 'pip', 'install', '-q', '--force-reinstall', '--no-deps', 'opencv-contrib-python-headless==4.10.0.84')
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import edge_tts, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
FA = os.path.join(ROOT, '.github/fashion'); VR = os.path.join(ROOT, '.github/voicereel'); CO = os.path.join(ROOT, '.github/colour')
OUT = 'out'; os.makedirs(OUT, exist_ok=True); W = 'work'; os.makedirs(W, exist_ok=True)
DRY = (os.environ.get('DRY') or '').lower() in ('1', 'yes', 'true')
# GitHub timers have fired up to 8 h late (Day 3 posted 1:13 pm, Day 4 at 3:40 am India). desmon's schedule is ~8 pm India,
# so a live post only starts between 6:30 pm and 11:59 pm India; FORCE=yes (manual) overrides.
# Extra early timers (9:07/11:07 UTC) start a run in the afternoon; it WAITS until 7:40 pm India and then makes + posts the reel,
# so a late GitHub timer still gives an on-time post (public repo: waiting minutes are free).
_ist = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
_m = _ist.hour * 60 + _ist.minute
if not DRY and (os.environ.get('FORCE') or '').lower() != 'yes':
    if 14 * 60 <= _m < 19 * 60 + 40:
        print(f'{_ist:%H:%M} India: waiting until 7:40 pm to post.', flush=True); time.sleep((19 * 60 + 40 - _m) * 60)
    elif _m < 18 * 60 + 30:
        print(f'Outside the evening window ({_ist:%H:%M} India) - not posting now.', flush=True); sys.exit(0)
SITE = (os.environ.get('SITE') or 'https://alvaxpress.store').rstrip('/'); PW = os.environ.get('ADMIN_PASSWORD') or ''
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
WA = '+91 89715 92040'; SHOP = 'https://alvax.in'
# desmon, 14 Dec 2026: Prabhat (Indian English male), fast and confident. An en-* voice reads the Roman Hinglish script
VOICE_NAME = os.environ.get('VOICE_NAME') or 'en-IN-PrabhatNeural'
VOICE_PITCH = os.environ.get('VOICE_PITCH') or '+0Hz'
VOICE_RATE = os.environ.get('VOICE_RATE') or '+18%'
TODAY = datetime.datetime.utcfromtimestamp(time.time() + 19800).date()
START = datetime.date.fromisoformat(os.environ.get('CHALLENGE_START') or '2026-12-14')
N = int(os.environ.get('DAYNO') or 0) or (TODAY - START).days + 1
if N < 1: log('Challenge has not started yet (starts', START, ') - nothing to do.'); sys.exit(0)
if N > 365: log('Challenge finished (Day 365 done).'); sys.exit(0)
log('Challenge day', N)
sys.path.insert(0, os.path.join(VR, 'scripts')); import faceblur, cv2
from rembg import remove, new_session
RS = new_session('isnet-general-use')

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
TAG = f'Challenge Day {N}: '
q = (adm({'action': 'socialGet'}).get('q') or []) if PW else []
if not DRY and any((x.get('name') or '').startswith(TAG) and x.get('st') in ('posted', 'processing', 'queued') for x in q):
    log(f'Day {N} already posted - nothing to do.'); sys.exit(0)
used = set(x.get('pid') for x in q if x.get('pid') and (x.get('name') or '').startswith('Challenge Day '))

# 1) today's product: a fixed shuffle of the whole shop, walked one step a day, never repeating a challenge product
_dbg = []; PREFER_VIDEO = (os.environ.get('PREFER_VIDEO') or '').lower() == 'yes'
VSEEN = {}  # a video found on 2+ different products is a site-wide clip, not the product's own
def product(slug):
    t = get(f'{SHOP}/product/{slug}'); p = None
    for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S):
        try: data = json.loads(m)
        except Exception: continue
        for d in (data if isinstance(data, list) else [data]):
            if isinstance(d, dict) and d.get('@type') == 'Product':
                off = d.get('offers') or {}; off = off[0] if isinstance(off, list) and off else off
                if 'OutOfStock' in str(off.get('availability', '')): return None
                imgs = d.get('image') or []; imgs = [imgs] if isinstance(imgs, str) else imgs
                p = {'id': slug, 'sku': d.get('sku') or '', 'name': html.unescape(d.get('name') or slug), 'images': imgs,
                     'desc': re.sub(r'<[^>]+>', ' ', html.unescape(d.get('description') or '')), 'url': f'alvax.in/product/{slug}',
                     'price': off.get('price') or off.get('lowPrice') or ''}
    if not p: return None
    u = t.replace('\\"', '"'); cols = {}
    for m in re.finditer(r'"productId":"([^"]+)","size":"[^"]*","color":"([^"]+)","colorHex":"(#[0-9a-fA-F]{6})"(.{0,400}?)"markedUnavailable":(true|false)', u):
        if m.group(1) == p['sku'] and '"isActive":true' in m.group(4) and m.group(5) == 'false': cols.setdefault(m.group(2).strip(), m.group(3))
    p['colors'] = cols
    # product videos on the page (desmon, 13 Dec 2026: "some products already have a video, use that too")
    u = u.replace('\\u002F', '/').replace('\\/', '/')
    vids = [SHOP + v for v in re.findall(r'["\'(](/[^"\'\s<>()]+?\.(?:mp4|webm|mov))', u)]
    vids += re.findall(r'https?://[^"\'\s<>\\]+?\.(?:mp4|webm|mov)(?:\?[^"\'\s<>\\]*)?', u)
    p['videos'] = list(dict.fromkeys(v for v in vids if not re.search(r'logo|banner|hero|background|/bg', v.lower())))[:3]
    for v in p['videos']: VSEEN.setdefault(v, set()).add(slug)
    if p['videos']: log('Videos on page:', p['videos'])
    elif PREFER_VIDEO and len(VSEEN) == 0 and len(_dbg) < 3:  # sample runs: show how the page mentions video, once
        _dbg.append(1); log('video mentions:', re.findall(r'"[A-Za-z_]*[Vv]ideo[A-Za-z_]*"\s*:\s*[^,}]{0,160}', u)[:6], re.findall(r'[^"\s]*(?:youtu|vimeo|\.m3u8|stream)[^"\s]{0,120}', u)[:6])
    return p
want = (os.environ.get('PRODUCT') or '').lower().replace(' ', '-')
sm = get(SHOP + '/sitemap.xml')
allslugs = sorted(set(re.findall(r'<loc>https://alvax\.in/product/([^<]+)</loc>', sm)))
random.Random(365).shuffle(allslugs)
k0 = ((N - 1) * 7 + int(os.environ.get('SEED') or 0)) % max(1, len(allslugs))
slugs = allslugs[k0:] + allslugs[:k0]
slugs = [s for s in slugs if want in s] if want else [s for s in slugs if s not in used] + [s for s in slugs if s in used]

def garment_lab(im, face):
    sm_ = im.resize((im.width * 360 // im.height, 360)) if im.height > 360 else im
    k = sm_.height / im.height
    m = np.array(remove(sm_, session=RS, only_mask=True)) > 128
    a = np.array(sm_.convert('RGB')); fx, fy, fw, fh = [int(v * k) for v in face]
    m[:max(0, fy + int(fh * 1.25))] = False
    m[fy + int(fh * 4.5):] = False  # torso only: a white palazzo/dupatta below must not decide the colour (16 Dec: wine top read as Lavender)
    ycc = cv2.cvtColor(a, cv2.COLOR_RGB2YCrCb); skin = (ycc[..., 1] > 135) & (ycc[..., 1] < 175) & (ycc[..., 2] > 85) & (ycc[..., 2] < 130)
    px = cv2.cvtColor(a, cv2.COLOR_RGB2LAB)[m & ~skin].reshape(-1, 3).astype(np.float32)
    if len(px) < 500: return None
    _, lab_, cen = cv2.kmeans(px, 3, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    return cen[np.bincount(lab_.ravel()).argmax()]
def full_body(img, face):
    # (from the fashion reel) the whole model in frame, face at the top of a standing figure: rejects collages,
    # flat-lays with a small inset model, and mirror selfies
    m = np.array(remove(img.resize((img.width // 4, img.height // 4)), session=RS, only_mask=True)) > 128
    h, w = m.shape; rows = np.where(m.any(axis=1))[0]
    if not len(rows): return False
    if not (m[-max(2, h // 80):].mean() < 0.01 and rows[0] > 2): return False
    fx, fy, fw, fh = [v // 4 for v in face]
    hh = rows[-1] - rows[0] + 1
    if fy - rows[0] > 0.22 * hh or fh < 0.05 * hh or fh > 0.2 * hh: return False
    widths = [np.ptp(np.where(m[r])[0]) for r in range(fy + fh // 4, min(h, fy + fh)) if m[r].any()]
    if widths and max(widths) > 2.3 * fw: return False
    return True
def hex_lab(h):
    rgb = np.uint8([[[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)]]]); return cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)
def hue_ok(a, b):  # 20 Dec: a mint photo was labelled "Beige" (dE 20). Coloured garments must also agree on hue.
    import math as _m
    ca, cb = (float(a[1]) - 128, float(a[2]) - 128), (float(b[1]) - 128, float(b[2]) - 128)
    ka, kb = _m.hypot(*ca), _m.hypot(*cb)
    if ka < 9 or kb < 9: return abs(ka - kb) < 12  # greys/whites/blacks: both must be near neutral
    d = abs(_m.degrees(_m.atan2(ca[1], ca[0]) - _m.atan2(cb[1], cb[0]))) % 360
    return min(d, 360 - d) <= 30

def dE(a, b):
    a = np.array([a[0] * 100 / 255, a[1] - 128, a[2] - 128]); b = np.array([b[0] * 100 / 255, b[1] - 128, b[2] - 128])
    return float(np.sqrt(0.5 * (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2))

# Product pick: every colour gets its own shot (desmon, 14 Dec 2026: "all colour product one by one"), so among the next
# few products in today's order, take the first whose model photos cover most of its colours
MATCH_MAX = 24
def model_photos(p, slug):
    photos = []  # (file, face, garment colour) - full-body single-model photos only (supplier flat-lays carry printed labels)
    for i, u in enumerate([x for x in p['images'][:20] if str(x).startswith('https://')]):
        try:
            im = Image.open(io.BytesIO(get(u, True))).convert('RGB')
            if min(im.size) < 700: continue
            fn = os.path.join(W, f'src_{slug[:20]}_{i}.jpg'); im.save(fn, quality=97)
            fs = faceblur.faces(cv2.imread(fn))
            if len(fs) != 1: continue
            face = fs[0]
            if face[3] > 0.2 * im.height or face[1] > 0.35 * im.height: continue
            fx, fy, fw, fh = face; crop = cv2.cvtColor(np.array(im.crop((fx, fy, fx + fw, fy + fh)).convert('RGB')), cv2.COLOR_RGB2YCrCb)
            skin = ((crop[..., 1] > 135) & (crop[..., 1] < 175) & (crop[..., 2] > 85) & (crop[..., 2] < 130)).mean()
            if skin < 0.3: continue  # a "face" found in flowers or prints on a flat-lay
            if not full_body(im, face): continue
            photos.append((fn, face, garment_lab(im, face)))
        except Exception as e: log('photo skip', str(e)[:100])
    return photos
def match(cols, photos):
    # a photo is labelled with a colour only when it is clearly that colour: close to it AND clearly closer to it than to
    # any other colour of this product (first sample labelled a rust photo "Maroon"). Otherwise that colour gets a colour card.
    pairs = []
    for pi, ph in enumerate(photos):
        if ph[2] is None: continue
        ds = sorted((dE(ph[2], hex_lab(hx)), nm) for nm, hx in cols.items())
        if ds[0][0] <= MATCH_MAX and (len(ds) == 1 or ds[1][0] - ds[0][0] >= 8) and hue_ok(ph[2], hex_lab(cols[ds[0][1]])): pairs.append((ds[0][0], pi, ds[0][1]))
    uc, un, got = set(), set(), {}
    for d, pi, nm in sorted(pairs):
        if pi in uc or nm in un: continue
        uc.add(pi); un.add(nm); got[nm] = pi
    return got
P = None
PREFER_VIDEO = (os.environ.get('PREFER_VIDEO') or '').lower() == 'yes'
best, tried = None, 0
for slug in slugs[:300]:
    try: p = product(slug)
    except Exception as e: log('skip', slug, str(e)[:80]); continue
    if not p or len(p['images']) < 2: continue
    ph = model_photos(p, slug)
    if len(ph) < 2: log('not enough clean model photos:', p['name'][:60]); continue
    cl = dict(list(p['colors'].items())[:8]); m = match(cl, ph); tried += 1
    log(f'Candidate {p["name"][:60]} | {len(cl)} colours, {len(m)} with their own photo')
    sc = (len(m) >= 2, len(m) / max(1, len(cl)), len(m))
    if best is None or sc > best[0]: best = (sc, p, ph, m)
    if (len(cl) >= 2 and len(m) >= max(2, -(-len(cl) * 8 // 10))) or tried >= 8: break
if not best: log('no usable product today - nothing posted'); sys.exit(0)
_, P, photos, cmatch = best
name = P['name']; low = (name + ' ' + P['desc']).lower(); nlow = name.lower()
log('Product:', name, '| colours:', list(P['colors']), '| photos', len(photos), '| price', P['price'])
log('Description:', P['desc'][:400])

# 2) facts from the product page: type, fabric, a feature, price
KINDS = [('anarkali', 'Anarkali', 'अनारकली'), ('gown', 'Gown', 'गाउन'), ('lehenga', 'Lehenga', 'लहंगा'), ('saree', 'Saree', 'साड़ी'),
         ('co-ord', 'Co-ord Set', 'को-ऑर्ड सेट'), ('kurta set', 'Kurta Set', 'कुर्ता सेट'), ('kurti set', 'Kurti Set', 'कुर्ती सेट'),
         ('palazzo', 'Kurta Palazzo Set', 'कुर्ता पलाज़ो सेट'), ('kurta', 'Kurta', 'कुर्ता'), ('kurti', 'Kurti', 'कुर्ती'), ('suit', 'Suit', 'सूट'),
         ('hoodie', 'Hoodie', 'हुडी'), ('sweatshirt', 'Sweatshirt', 'स्वेटशर्ट'), ('oversized', 'Oversized T-shirt', 'ओवरसाइज़्ड टी-शर्ट'),
         ('t-shirt', 'T-shirt', 'टी-शर्ट'), ('tshirt', 'T-shirt', 'टी-शर्ट'), ('shirt', 'Shirt', 'शर्ट'), ('jacket', 'Jacket', 'जैकेट'),
         ('dress', 'Dress', 'ड्रेस'), ('top', 'Top', 'टॉप')]
kind_en, kind_hi = next(((e, h) for k, e, h in KINDS if k in nlow), next(((e, h) for k, e, h in KINDS if k in low), ('Outfit', 'आउटफ़िट')))
FABRICS = [('chinon', 'Chinon', 'चिनॉन'), ('pure cotton', 'Pure Cotton', 'प्योर कॉटन'), ('cotton blend', 'Cotton Blend', 'कॉटन ब्लेंड'), ('muslin', 'Muslin', 'मलमल'),
           ('chanderi', 'Chanderi', 'चंदेरी'), ('georgette', 'Georgette', 'जॉर्जेट'), ('chiffon', 'Chiffon', 'शिफ़ॉन'), ('organza', 'Organza', 'ऑर्गेंज़ा'),
           ('crepe', 'Crepe', 'क्रेप'), ('rayon', 'Rayon', 'रेयॉन'), ('viscose', 'Viscose', 'विस्कोस'), ('satin', 'Satin', 'सैटिन'),
           ('velvet', 'Velvet', 'वेलवेट'), ('linen', 'Linen', 'लिनन'), ('art silk', 'Art Silk', 'आर्ट सिल्क'), ('silk', 'Silk', 'सिल्क'),
           ('net', 'Net', 'नेट'), ('fleece', 'Fleece', 'फ़्लीस'), ('lycra', 'Lycra', 'लाइक्रा'), ('polyester', 'Polyester', 'पॉलिएस्टर'),
           ('cotton', 'Cotton', 'कॉटन'), ('denim', 'Denim', 'डेनिम')]
fab = next(((e, h) for k, e, h in FABRICS if re.search(r'\b' + re.escape(k) + r'\b', nlow)), None) or \
      next(((e, h) for k, e, h in FABRICS if re.search(r'\b' + re.escape(k) + r'\b', low)), None)
FEATS = [('mirror work', 'Mirror Work', 'मिरर वर्क'), ('sequin', 'Sequin Work', 'सीक्वेन्स वर्क'), ('zari', 'Zari Work', 'ज़री वर्क'),
         ('embroider', 'Embroidery', 'एम्ब्रॉयडरी'), ('foil print', 'Foil Print', 'फ़ॉइल प्रिंट'), ('block print', 'Block Print', 'ब्लॉक प्रिंट'),
         ('floral', 'Floral Print', 'फ़्लोरल प्रिंट'), ('bandhani', 'Bandhani', 'बांधनी'), ('lace', 'Lace Detail', 'लेस डिटेल'),
         ('pocket', 'With Pockets', 'पॉकेट्स के साथ'), ('dupatta', 'With Dupatta', 'दुपट्टे के साथ'), ('print', 'Printed', 'प्रिंटेड')]
feat = next(((e, h) for k, e, h in FEATS if k in low), None)
try: price = int(float(str(P['price']).replace(',', ''))) if P['price'] else 0
except Exception: price = 0
price = 0  # desmon, 14 Dec 2026: never mention the price (voice, screen, caption)
log('Facts:', kind_en, fab, feat)

# 3) photos: the shop's own model photos, face untouched; colours matched to photos by garment colour
men = bool(re.search(r'(^|[^a-z])(men|mens|man|boys?)([^a-z]|$)', nlow))
env = dict(os.environ, WEAR_FACE_REF=os.path.join(VR, 'assets/faces', 'man.jpg' if men else 'woman.jpg'))
_done = {}
def ai(fn, face):
    # desmon, 16 Dec 2026: "no need to change face, keep as it is product" - the shop's photo is used exactly as it is,
    # no AI face, no mask, no face edit. Never turn this back on without desmon's own words.
    return fn
    if fn in _done: return _done[fn]
    dst = fn.replace('.jpg', '_ai.jpg')
    r = subprocess.run([sys.executable, os.path.join(VR, 'scripts/aiface.py'), fn, dst, '9'], env=env)
    _done[fn] = dst if r.returncode == 0 and os.path.exists(dst) else None
    return _done[fn]
cols = dict(list(P['colors'].items())[:8])
# every colour in the shop's order: its own model photo when one matches, else a colour card (never a wrong photo)
cseq = [(nm, hx, cmatch.get(nm)) for nm, hx in cols.items()]
# desmon, 19 Dec 2026: "show all colour product picture" - no round colour cards. Only colours with their own real photo are
# shown (full frame); the others are only listed in the caption. The info card still counts every colour the shop has.
cols_all = cols
cseq = [c for c in cseq if c[2] is not None]
cols = {c[0]: c[1] for c in cseq}
used_c = set(cmatch.values())
rest = [i for i in range(len(photos)) if i not in used_c] + list(used_c)
hook_i = rest[0]; prod_i = rest[1] if len(rest) > 1 else rest[0]
log('Colours one by one:', [(c[0], os.path.basename(photos[c[2]][0]) if c[2] is not None else 'colour card') for c in cseq])
AI_USED = False
def shot(i):
    global AI_USED
    f = ai(photos[i][0], photos[i][1])
    if f and f != photos[i][0]: AI_USED = True
    return f or photos[i][0]

_ESR = {}
def esr(bgr, out_w):
    try:
        if 'm' not in _ESR:
            sh(sys.executable, '-m', 'pip', 'install', '-q', 'torch', 'torchvision', '--index-url', 'https://download.pytorch.org/whl/cpu')
            sh(sys.executable, '-m', 'pip', 'install', '-q', 'setuptools', 'basicsr', 'realesrgan', 'numpy<2')
            import setuptools, importlib.util  # noqa
            dp = os.path.join(os.path.dirname(importlib.util.find_spec('basicsr').origin), 'data', 'degradations.py')
            s_ = open(dp).read(); open(dp, 'w').write(s_.replace('torchvision.transforms.functional_tensor', 'torchvision.transforms.functional'))
            import torch; torch.set_num_threads(os.cpu_count() or 4)
            from realesrgan import RealESRGANer
            from realesrgan.archs.srvgg_arch import SRVGGNetCompact
            net = SRVGGNetCompact(num_in_ch=3, num_out_ch=3, num_feat=64, num_conv=32, upscale=4, act_type='prelu')
            _ESR['m'] = RealESRGANer(scale=4, model_path='https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth', model=net, tile=0, half=False)
        out, _ = _ESR['m'].enhance(bgr, outscale=out_w / bgr.shape[1]); return out
    except Exception as e:
        log('Real-ESRGAN unavailable, Lanczos instead:', str(e)[:200]); return cv2.resize(bgr, (out_w, round(bgr.shape[0] * out_w / bgr.shape[1])), interpolation=cv2.INTER_LANCZOS4)
HW, HH = 1620, 2880
def fill_box(w0, h0, face=None):
    # desmon, 14 Dec 2026: "product full frame, no box". The photo fills the whole 9:16 screen: scaled to cover it, cut
    # only at the sides (centred on her face), never at the top or bottom, so she stays head to toe
    sc = max(HW / w0, HH / h0); cx = (face[0] + face[2] / 2) * sc if face is not None else w0 * sc / 2
    x0 = int(min(max(0, cx - HW / 2), w0 * sc - HW)); y0 = int(max(0, min((h0 * sc - HH) * 0.3, h0 * sc - HH)))
    return sc, x0, y0
# desmon, 15 Dec 2026: the model wears a fabric face mask in the dress's own colour (his reference photo). MASK=yes or
# tuning.json "mask": true turns it on; drawn in the photo's own pixels before upscaling, so it moves with every shot.
MASK_ON = (os.environ.get('MASK') or '').lower() in ('yes', '1', 'true')
def add_mask(im, face):
    fx, fy, fw, fh = [float(v) for v in face]
    a = np.array(im).astype(np.float32); H_, W_ = a.shape[:2]
    # colour: the dress just below her chin (median of the torso band), a touch darker like dyed cloth
    tb = a[int(min(H_ - 2, fy + fh * 1.6)):int(min(H_ - 1, fy + fh * 2.6)), int(max(0, fx + fw * 0.1)):int(min(W_, fx + fw * 0.9))].reshape(-1, 3)
    col = np.median(tb, axis=0) * 0.9 if tb.size else np.array([110, 40, 120], np.float32)
    cx = fx + fw / 2
    # smooth outline (YuNet box = brows to chin): over the nose bridge, out to the cheeks, round under the chin
    ctrl = [(cx, fy + fh * 0.50), (fx + fw * 0.80, fy + fh * 0.545), (fx + fw * 1.00, fy + fh * 0.60), (fx + fw * 1.01, fy + fh * 0.76),
            (fx + fw * 0.90, fy + fh * 0.95), (fx + fw * 0.70, fy + fh * 1.07), (cx, fy + fh * 1.12), (fx + fw * 0.30, fy + fh * 1.07),
            (fx + fw * 0.10, fy + fh * 0.95), (fx - fw * 0.01, fy + fh * 0.76), (fx + fw * 0.00, fy + fh * 0.60), (fx + fw * 0.20, fy + fh * 0.545)]
    pts = []
    for k in range(len(ctrl)):  # Catmull-Rom spline through the points
        p0, p1, p2, p3 = (np.array(ctrl[(k + o) % len(ctrl)]) for o in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, 12, endpoint=False):
            pts.append(tuple(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)))
    x0_, y0_ = int(max(0, fx - fw * 0.25)), int(max(0, fy + fh * 0.3)); x1_, y1_ = int(min(W_, fx + fw * 1.25)), int(min(H_, fy + fh * 1.35))
    bw, bh = x1_ - x0_, y1_ - y0_
    if bw < 10 or bh < 10: return im
    S = 4; mk = Image.new('L', (bw * S, bh * S), 0); ImageDraw.Draw(mk).polygon([((x - x0_) * S, (y - y0_) * S) for x, y in pts], fill=255)
    mk = mk.resize((bw, bh), Image.LANCZOS).filter(ImageFilter.GaussianBlur(max(0.5, fw / 260)))
    m = np.array(mk).astype(np.float32)[..., None] / 255
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u = (xx + x0_ - cx) / (fw * 0.52); v = (yy + y0_ - (fy + fh * 0.80)) / (fh * 0.32)
    # rounded cloth over nose and chin: darker toward the cheeks and under the chin, soft highlight on the nose
    shade = 1.06 - 0.42 * np.clip(u * u, 0, 1) ** 1.3 - 0.16 * np.clip(v, 0, 1.2) ** 2 + 0.10 * np.exp(-((u + 0.12) ** 2 * 6 + (v + 0.55) ** 2 * 4))
    shade -= 0.03 * np.exp(-((v + 0.05) / 0.08) ** 2) * (np.abs(u) < 0.85)  # a faint fold across the middle
    seam = 0.10 * np.exp(-((xx + x0_ - cx) / max(1.0, fw * 0.010)) ** 2) * (v > -0.95)
    crop = a[y0_:y1_, x0_:x1_]
    lum = cv2.GaussianBlur(cv2.cvtColor(crop.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), fw / 5)  # only the broad light, no features
    light = np.clip(lum / max(1.0, float(np.median(lum))), 0.85, 1.12)
    tex = 1 + np.random.default_rng(7).normal(0, 0.02, (bh, bw)).astype(np.float32)  # fine cloth grain
    cloth = np.clip(col * ((shade * light * tex) * (1 - seam))[..., None], 0, 255)
    sh_ = np.array(Image.fromarray((m[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(fw / 25))).astype(np.float32)[..., None] / 255
    sh_ = np.roll(sh_, int(fh * 0.04), axis=0) * (1 - m) * 0.30  # soft shadow on the skin under the edge
    a[y0_:y1_, x0_:x1_] = crop * (1 - sh_) * (1 - m) + cloth * m
    im2 = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d2 = ImageDraw.Draw(im2)
    lw = max(1, int(fw / 90)); lc = tuple(int(min(255, c * 1.05)) for c in col)
    for sx, ex in ((fx + fw * 0.02, fx - fw * 0.05), (fx + fw * 0.98, fx + fw * 1.05)):  # thin elastic loop back to each ear
        d2.line([(sx, fy + fh * 0.64), ((sx + ex) / 2, fy + fh * 0.57), (ex, fy + fh * 0.55)], fill=lc, width=lw, joint='curve')
    return im2
def frame(src, dst, face=None):
    im = Image.open(src).convert('RGB'); w0, h0 = im.size; sc, x0, y0 = fill_box(w0, h0, face)
    if False and face is not None and (MASK_ON or TUNE.get('mask')):  # desmon 15+16 Dec: never change the face
        try:
            ff = faceblur.faces(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR))  # the face in THIS image (an AI-cleaned shot may differ)
            fb = max(ff, key=lambda b: b[2] * b[3]) if ff else face
            im = add_mask(im, fb)
        except Exception as e: log('mask skipped:', str(e)[:120])
    tw = round(w0 * sc)
    if im.width < tw: im = Image.fromarray(cv2.cvtColor(esr(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR), tw), cv2.COLOR_BGR2RGB))
    im = im.resize((tw, round(h0 * sc)), Image.LANCZOS).crop((x0, y0, x0 + HW, y0 + HH))
    im.save(dst, quality=97); return dst

# 4) words. Voice: Devanagari so the Hindi voice pronounces it right; captions on screen: Hinglish (Roman)
fab_hi = fab[1] if fab else ''; fab_en = fab[0] if fab else ''
nc = len(cols)
cnames = list(cols)
# desmon, 14 Dec 2026: chatty first-person diary voice like his reference vlog (male voice), 40-50 s is fine
HOOKS_HI = [f'दोस्तों, आज है डे {N}! मैंने एक चैलेंज लिया है, एक साल में अपना प्रॉफ़िटेबल क्लोदिंग बिज़नेस खड़ा करना। और ये है मेरी जर्नी!',
            f'डे {N}! एक साल, एक प्रॉफ़िटेबल क्लोदिंग बिज़नेस, यही मेरा चैलेंज है। तो चलो, आज का प्रोडक्ट देखते हैं!',
            f'क्लोदिंग बिज़नेस चैलेंज का डे {N}! रोज़ एक नया प्रोडक्ट, पूरे एक साल तक। आज क्या लाया हूँ, देखो!']
# desmon, 14 Dec 2026: "daily change dialogue, caption and special keywords". Each of the 3 hook styles (the growth job
# weights them, keep 3) has several phrasings; every line of the voice, the caption and the hashtags rotate by day, so no
# two days in a row read the same. Day 1 = the approved version (index 0 everywhere).
def pick(pool, salt=0): return pool[(N - 1) % len(pool)]  # day 1 = index 0 (approved); next day always differs
HOOK_POOLS = [
    [f'Dosto, aaj hai Day {N}! Maine challenge liya hai: 1 saal mein apna profitable clothing business khada karna. Yeh meri journey hai!',
     f'Dosto, Day {N} aa gaya! 1 saal mein profitable clothing business banana hai, aur main roz update de raha hoon. Chalo shuru karte hain!',
     f'Welcome back dosto, yeh hai Day {N}! Mera mission: 365 din, ek profitable clothing brand. Aaj ka update dekho!',
     f'Day {N} of my clothing business challenge! Zero se ek brand bana raha hoon, roz ek naya product. Aaj kya hai? Dekho!',
     f'Dosto, challenge ka Day {N}! Har din ek step, 1 saal mein ek profitable clothing business. Aaj ka step yeh hai!'],
    [f'Day {N}! 1 saal, 1 profitable clothing business, yahi mera challenge hai. Chalo, aaj ka product dekhte hain!',
     f'Day {N} hai, aur challenge abhi bhi on hai! Aaj ka product aapko pakka pasand aayega.',
     f'Day {N}! Roz ek naya design, roz ek naya lesson. Aaj ka product dekho!',
     f'Day {N} reporting! Clothing business ka safar jaari hai. Aaj kya laaya hoon, batata hoon!'],
    [f'Clothing business challenge ka Day {N}! Roz ek naya product, poore 1 saal tak. Aaj kya laaya hoon, dekho!',
     f'Clothing business challenge, Day {N}! Aaj ka pick special hai, end tak dekhna!',
     f'Day {N} of 365! Aaj ka product dekh ke batana, kaisa laga!',
     f'Business challenge Day {N}! Aaj ek naya outfit laaya hoon, ek-ek detail dekho!']]
HOOKS_EN = [pick(pl, i) for i, pl in enumerate(HOOK_POOLS)]
hk = 0 if N <= 3 else N % len(HOOKS_HI)
# Daily growth job (growth-stats.yml) may write .github/challenge/tuning.json from @alvax.in's numbers: hook weights,
# which caption looks stay in the rotation, music to skip. Missing or broken file = the default rotation above.
try: TUNE = json.load(open(os.path.join(ROOT, '.github/challenge/tuning.json')))
except Exception: TUNE = {}
_hw = TUNE.get('hook_weights') or []
if N > 3 and len(_hw) == len(HOOKS_HI) and sum(_hw) > 0: hk = random.Random(N * 7919).choices(range(len(HOOKS_HI)), weights=_hw)[0]
lines_hi, lines_en = [HOOKS_HI[hk]], [HOOKS_EN[hk]]
p_hi = f'तो आज का प्रोडक्ट है ये {fab_hi + " " if fab else ""}{kind_hi}' + (f', {feat[1]} के साथ' if feat else '') + '। देखो, कितना सुंदर लग रहा है!' + (f' कीमत सिर्फ़ {price} रुपये!' if price else '')
_pn = f'{fab_en + " " if fab else ""}{kind_en}' + (f', {feat[0]} ke saath' if feat else '')
p_en = pick([f'Toh aaj ka product: {_pn}. Dekho, kitna sundar lag raha hai!', f'Aaj ka pick hai {_pn}. Look dekho, ekdum classy!',
             f'Yeh hai aaj ka star: {_pn}. Dekh ke batao, kaisa laga?', f'Aaj main dikha raha hoon {_pn}. Details pe dhyan do!',
             f'Toh aaj ka product hai {_pn}. Simple, stylish, aur ekdum alag!'], 1)
lines_hi.append(p_hi); lines_en.append(p_en)
NUM_HI = ['पहला', 'दूसरा', 'तीसरा', 'चौथा', 'पाँचवाँ', 'छठा', 'सातवाँ', 'आठवाँ']
for k, nm in enumerate(cnames):  # one short line per colour
    pre = ('अब कलर्स देखो, एक-एक करके। ' if k == 0 and nc > 1 else '')
    lines_hi.append(pre + (f'{NUM_HI[k]} कलर: {nm}!' if nc > 1 else f'कलर: {nm}!'))
    lines_en.append(f'Colour {k + 1}: {nm.title()}')
lines_hi.append(f'कौन सा कलर पसंद आया? कमेंट करो! इंस्टाग्राम पर फ़ॉलो करो, और विज़िट करो alvax डॉट इन। कल मिलते हैं, डे {N + 1} में, बाय!')
lines_en.append(f'Kaunsa colour pasand aaya? Comment karo! Instagram pe follow karo aur visit karo alvax.in. Kal milte hain Day {N + 1} mein, bye!')
NUM_EN = ['Pehla', 'Doosra', 'Teesra', 'Chautha', 'Paanchva', 'Chhatha', 'Saatva', 'Aathva']
lines_vo = [HOOKS_EN[hk], p_en]
for k, nm in enumerate(cnames):
    pre = (pick(['Ab colours dekho, ek-ek karke. ', 'Chalo colours dekhte hain. ', 'Ab dekho alag-alag colours, ek-ek karke. ', 'Colours ki baat karein toh, yeh dekho. '], 2) if k == 0 and nc > 1 else '')
    lines_vo.append(pre + (f'{NUM_EN[k]} colour: {nm}!' if nc > 1 and k < len(NUM_EN) else f'Colour {k + 1}: {nm}!'))
lines_vo.append(pick([f'Kaunsa colour pasand aaya? Comment karo! Instagram pe follow karo, aur visit karo alvax dot in. Kal milte hain, Day {N + 1} mein, bye!',
                      f'Aapka favourite colour kaunsa hai? Comment mein batao! Instagram pe follow karo, aur visit karo alvax dot in. Day {N + 1} mein milte hain!',
                      f'Kaunsa colour lena chahoge? Comment karo! Instagram pe alvax dot in ko follow karo, aur website visit karo, alvax dot in. Kal phir milte hain!',
                      f'Batao kaunsa colour best hai? Comment karo! Instagram pe follow karo, aur shop karo alvax dot in pe. Kal Day {N + 1}, bye!'], 3))
VO = lines_vo if VOICE_NAME.startswith('en-') else lines_hi
def dur(f): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
def voices(rate):
    out = []
    for i, t in enumerate(VO):
        f = os.path.join(W, f'v{i}.mp3')
        for k in range(9):  # the free voice service sometimes drops calls for a few minutes (14 Dec: Day 1 failed after 4 quick tries)
            try: asyncio.run(edge_tts.Communicate(t, VOICE_NAME, rate=rate, pitch=VOICE_PITCH).save(f)); break
            except Exception as e:
                if k == 8: raise
                log('voice retry', k + 1, str(e)[:100]); time.sleep(min(90, 10 * (k + 1)))
        out.append(dur(f))
    return out
RATE = VOICE_RATE; vd = voices(RATE)
log('Voice', VOICE_NAME, RATE, [round(x, 2) for x in vd])

# 5) scenes: each lasts as long as its line (+ a breath). Longer than 30 s is fine (desmon, 14 Dec 2026)
XF = 0.3
d_hook = max(3.6, vd[0] + 0.45); d_prod = max(4.0, vd[1] + 0.5)
d_cols = [max(2.3, v + 0.55) for v in vd[2:2 + nc]]
d_end = max(3.2, vd[-1] + 0.7)
FD = os.path.join(FA, 'fonts'); FB = os.path.join(FD, 'Poppins-SemiBold.ttf'); FM = os.path.join(FD, 'Poppins-Medium.ttf'); FS = os.path.join(FD, 'DMSerifDisplay-Italic.ttf')
GOLD = (255, 214, 120); PAL = [(255, 214, 120), (255, 105, 180), (95, 225, 255), (180, 255, 120), (255, 160, 80), (200, 160, 255)]
def F(p, s): return ImageFont.truetype(p, s)

def typed_frames(name_, text, secs, type_secs, y_box_size=56, maxw=900):
    # Hinglish caption that types itself out, each word in its own bright colour (desmon liked this in the references)
    ft = F(FB, y_box_size); d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8))); lines = [[]]
    for w_ in text.split():
        if d0.textlength(' '.join(lines[-1] + [w_]), font=ft) > maxw and lines[-1]: lines.append([w_])
        else: lines[-1].append(w_)
    lw = max(d0.textlength(' '.join(l), font=ft) for l in lines); lh = int(y_box_size * 1.3); hgt = lh * len(lines) + 40; x = (1080 - lw - 56) / 2
    words = [(li, wi, w_) for li, l in enumerate(lines) for wi, w_ in enumerate(l)]; total_c = len(text)
    hd = os.path.join(W, name_); os.makedirs(hd, exist_ok=True); frames = int(secs * 30) + 2
    for f in range(frames):
        shown = int(total_c * min(1, f / max(1, type_secs * 30))); img = Image.new('RGBA', (1080, hgt + 6), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.rounded_rectangle((x, 0, x + lw + 56, hgt), radius=28, fill=(12, 10, 14, 175))
        c = 0; cur = None
        for k, (li, wi, w_) in enumerate(words):
            px = x + 28 + d.textlength(' '.join(lines[li][:wi]) + (' ' if wi else ''), font=ft); py = 20 + lh * li
            part = w_[:max(0, shown - c)]; c += len(w_) + 1
            if part: d.text((px, py), part, font=ft, fill=PAL[k % len(PAL)], stroke_width=3, stroke_fill=(0, 0, 0)); cur = (px + d.textlength(part, font=ft), py)
        if shown < total_c and cur and (f // 4) % 2 == 0: d.rectangle((cur[0] + 4, cur[1] + 8, cur[0] + 10, cur[1] + y_box_size + 4), fill='white')
        img.save(os.path.join(hd, f'h_{f:03d}.png'))
    return hd, hgt

# fonts: Anton (big titles) + Montserrat Black (captions), both OFL, kept in .github/challenge/fonts
CF = os.path.join(HERE, 'fonts'); FA_T = os.path.join(CF, 'Anton-Regular.ttf'); FMV = os.path.join(CF, 'Montserrat-VF.ttf')
def MB(s, weight=b'Black'):
    f = ImageFont.truetype(FMV, s)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f
YEL = (255, 222, 0)
def karaoke_frames(name_, text, secs, start, speak):
    # desmon, 14 Dec 2026: new caption style. Big bold captions, 1-3 words at a time, the word being spoken lights up
    # yellow, each new group pops in. Timing follows the voice line (words spread by their length).
    words = text.split(); lens = [len(w) + 1 for w in words]; tot = sum(lens); t = start; times = []
    for L in lens: times.append(t); t += speak * L / tot
    groups, cur = [], []
    for i, w in enumerate(words):
        if cur and (len(cur) >= 3 or sum(len(words[j]) for j in cur) + len(w) > 15): groups.append(cur); cur = []
        cur.append(i)
        if w[-1] in '.,!?:': groups.append(cur); cur = []
    if cur: groups.append(cur)
    ft = CFT(92); d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    hd = os.path.join(W, name_); os.makedirs(hd, exist_ok=True); frames = int(secs * 30) + 2; H_ = 260
    for f in range(frames):
        tt = f / 30; img = Image.new('RGBA', (1080, H_), (0, 0, 0, 0))
        gi = max([k for k, g in enumerate(groups) if times[g[0]] <= tt] or [-1])
        if gi >= 0:
            g = groups[gi]; ws = [words[j].upper() for j in g]
            spw = d0.textlength(' ', font=ft); widths = [d0.textlength(w, font=ft) for w in ws]; total = sum(widths) + spw * (len(ws) - 1)
            ft_ = ft
            if total > 1000: ft_ = CFT(int(92 * 1000 / total)); widths = [d0.textlength(w, font=ft_) for w in ws]; spw = d0.textlength(' ', font=ft_); total = sum(widths) + spw * (len(ws) - 1)
            lay = Image.new('RGBA', (1080, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); x = (1080 - total) / 2
            for j, w in zip(g, ws):
                active = times[j] <= tt < (times[j + 1] if j + 1 < len(times) else 99)
                d.text((x, H_ / 2), w, font=ft_, fill=ACC if active else 'white', anchor='lm', stroke_width=9, stroke_fill=(0, 0, 0))
                x += d0.textlength(w, font=ft_) + spw
            age = tt - times[g[0]]; sc = 0.78 + 0.22 * min(1, age / 0.12) + 0.04 * max(0, 1 - abs(age - 0.14) / 0.08)  # pop with a tiny overshoot
            sh_ = lay.filter(ImageFilter.GaussianBlur(10)); sh_ = Image.composite(Image.new('RGBA', lay.size, (0, 0, 0, 140)), Image.new('RGBA', lay.size, (0, 0, 0, 0)), sh_.split()[3])
            img.alpha_composite(sh_, (0, 6)); img.alpha_composite(lay)
            if abs(sc - 1) > 0.01:
                big = img.resize((round(1080 * sc), round(H_ * sc)), Image.LANCZOS); img = Image.new('RGBA', (1080, H_), (0, 0, 0, 0))
                img.alpha_composite(big.crop((max(0, (big.width - 1080) // 2), max(0, (big.height - H_) // 2), max(0, (big.width - 1080) // 2) + min(1080, big.width), max(0, (big.height - H_) // 2) + min(H_, big.height))),
                                    (max(0, (1080 - big.width) // 2), max(0, (H_ - big.height) // 2)))
        img.save(os.path.join(hd, f'h_{f:03d}.png'))
    return hd, H_
def colour_title(path, k, nm, hx, n_):
    # one colour at a time: "COLOUR 2/5" pill, a swatch dot and the colour name big in Anton
    img = Image.new('RGBA', (1080, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    pill = f'COLOUR {k + 1}/{n_}'; fp = MB(40); pw = d.textlength(pill, font=fp)
    d.rounded_rectangle(((1080 - pw) / 2 - 30, 0, (1080 + pw) / 2 + 30, 64), radius=32, fill=(230, 30, 50)); d.text((540, 32), pill, font=fp, fill='white', anchor='mm')
    t = nm.upper(); ft = ImageFont.truetype(FA_T, 150)
    while d.textlength(t, font=ft) > 860 and ft.size > 70: ft = ImageFont.truetype(FA_T, ft.size - 6)
    tw = d.textlength(t, font=ft); x0 = (1080 - tw - 110) / 2
    d.ellipse((x0, 120, x0 + 90, 210), fill=hx, outline='white', width=6)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text((x0 + 112, 170 + 6), t, font=ft, fill=(0, 0, 0, 170), anchor='lm')
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8)))
    d.text((x0 + 110, 170), t, font=ft, fill='white', anchor='lm', stroke_width=5, stroke_fill=(0, 0, 0))
    img.save(path)
def colour_card(path, nm, hx, bg_src):
    # a colour without its own photo: a clean card in the shop's colour (we never show a photo of a different colour)
    bg = Image.open(bg_src).convert('RGB').resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(30))
    bg = Image.blend(bg, Image.new('RGB', bg.size, (20, 16, 18)), 0.55); d = ImageDraw.Draw(bg)
    d.ellipse((290, 560, 790, 1060), fill=hx, outline='white', width=10)
    d.text((540, 1140), 'Is colour mein bhi available', font=MB(50, b'Bold'), fill='white', anchor='mm')
    bg.save(path, quality=96); return path
# desmon, 14 Dec 2026: curved captions that wrap around the model (his reference: "How To Add Curved Text"), chunky
# rounded fonts, white + one accent colour, soft shadow, and a different look every reel. The look of the day rotates
# through font x accent colour x curve strength; the same look is used by every caption in that reel.
LOOKS = [('LuckiestGuy-Regular.ttf', (255, 222, 0)), ('LilitaOne-Regular.ttf', (255, 92, 170)), ('TitanOne-Regular.ttf', (90, 225, 255)),
         ('Chewy-Regular.ttf', (170, 255, 90)), ('LuckiestGuy-Regular.ttf', (255, 150, 50)), ('LilitaOne-Regular.ttf', (255, 222, 0)),
         ('TitanOne-Regular.ttf', (255, 92, 170)), ('Chewy-Regular.ttf', (90, 225, 255))]
_li = (N - 1 + int(os.environ.get('SEED') or 0)) % len(LOOKS)
_lk = [i for i in (TUNE.get('looks') or []) if isinstance(i, int) and 0 <= i < len(LOOKS)]
if _lk: _li = _lk[(N - 1 + int(os.environ.get('SEED') or 0)) % len(_lk)]
CAP_FONT, ACC = os.path.join(CF, LOOKS[_li][0]), LOOKS[_li][1]
BEND = [0.9, 1.15, 0.75, 1.0][(N - 1) % 4]  # how strongly the lines curve
log('Caption look:', LOOKS[_li][0], ACC, 'bend', BEND)
def CFT(s): return ImageFont.truetype(CAP_FONT, s)
def _word_layer(word, ft, fill):
    # one glyph on a tile whose centre is the middle of the text line (baseline-aligned, so ',' and ':' sit low)
    d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8))); asc, desc = ft.getmetrics(); cap = d0.textbbox((0, 0), 'H', font=ft, anchor='ls')
    w = int(d0.textlength(word, font=ft)) + 44; h = int((asc + desc) * 1.5) + 30; base = h / 2 - (cap[1]) / 2  # cap[1] is negative (cap height)
    t = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((w / 2, base), word, font=ft, fill=fill, stroke_width=7, stroke_fill=(25, 18, 10), anchor='ms')
    return t
def _arc_metrics(words, size):
    ft = CFT(size); d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8))); sp = d0.textlength(' ', font=ft) * 1.3 + size * 0.3
    widths = [[d0.textlength(c, font=ft) + 4 for c in w] for w in words]
    return widths, sp, sum(sum(ws) for ws in widths) + sp * (len(words) - 1)
def _arc_words(words, colours, cx, y, size, R, smile):
    # lays words along an arc: smile=False is a rainbow (top point at y), True a smile (lowest point at y).
    # Returns one tile per word: (image, x, y) - each letter rotated to follow the curve
    widths, sp, total = _arc_metrics(words, size); ang = -total / R / 2; ft = CFT(size)
    cy = y + R if not smile else y - R; out = []
    for w, ws, col in zip(words, widths, colours):
        pieces = []
        for c, cw in zip(w, ws):
            a = ang + cw / 2 / R
            px, py = (cx + R * math.sin(a), cy - R * math.cos(a)) if not smile else (cx + R * math.sin(a), cy + R * math.cos(a))
            g = _word_layer(c, ft, col).rotate(-math.degrees(a) if not smile else math.degrees(a), resample=Image.BICUBIC, expand=True)
            pieces.append((g, px - g.width / 2, py - g.height / 2)); ang += cw / R
        ang += sp / R
        x0 = min(p[1] for p in pieces); y0 = min(p[2] for p in pieces); x1 = max(p[1] + p[0].width for p in pieces); y1 = max(p[2] + p[0].height for p in pieces)
        tile = Image.new('RGBA', (int(x1 - x0) + 2, int(y1 - y0) + 2), (0, 0, 0, 0))
        for g, px, py in pieces: tile.alpha_composite(g, (int(px - x0), int(py - y0)))
        out.append((tile, int(x0), int(y0)))
    return out
def _split(text, n):
    words = text.split(); tot = sum(len(w) + 1 for w in words); lines, cur, acc = [], [], 0
    for w in words:
        if cur and acc >= tot * (len(lines) + 1) / n and len(lines) < n - 1: lines.append(cur); cur = []
        cur.append(w); acc += len(w) + 1
    lines.append(cur); return lines
def _paste(img, tile, x, y):  # alpha paste that also works when the tile pokes out past an edge
    x, y = int(x), int(y); cx0, cy0 = max(0, -x), max(0, -y)
    cx1, cy1 = min(tile.width, img.width - x), min(tile.height, img.height - y)
    if cx1 > cx0 and cy1 > cy0: img.alpha_composite(tile.crop((cx0, cy0, cx1, cy1)), (x + cx0, y + cy0))
def curved_frames(name_, text, secs, start, speak, face, top_limit, bottom_limit=1640):
    # face = (x, y, w, h) of her face on screen. Lines above her head bend like a rainbow, lines below her waist like a
    # smile, wrapping around her. Words pop in one by one as the voice says them; every other line in the accent colour.
    fx, fy, fw, fh = face; cx = fx + fw / 2; head_top = fy - 0.55 * fh
    room = head_top - 30 - top_limit; size = 112; lh = int(size * 1.25)
    n_up = 2 if room >= 2 * lh + 40 else (1 if room >= lh + 20 else 0)
    # long hooks are shown in pages of <= 44 characters, so every line fits on screen; a page clears when the next starts
    pages, cur = [], ''
    for w in text.upper().split():
        if cur and len(cur) + 1 + len(w) > 44: pages.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    if cur: pages.append(cur)
    ptot = sum(len(pg) + 1 for pg in pages); tiles, times, ends = [], [], []; t = start
    for pi, pg in enumerate(pages):
        pdur = speak * (len(pg) + 1) / ptot; pend = t + pdur if pi < len(pages) - 1 else 1e9
        lines = _split(pg, 3 if len(pg) > 26 else 2); nu = min(n_up, len(lines) - 1) if len(lines) > 1 else n_up
        up, down = lines[:nu], lines[nu:]
        placed = []; R0 = 900 / BEND
        for i, ln in enumerate(up):  # nearest line hugs the head; one above it is flatter
            k = len(up) - 1 - i; y = head_top - 30 - lh * (k + 1) + (0 if k else 20)
            placed.append((ln, y, R0 * (1.6 if k else 1.0), False))
        waist = min(bottom_limit - lh * len(down), fy + 3.3 * fh)
        for i, ln in enumerate(down): placed.append((ln, waist + lh * i, R0 * (1.0 if i == 0 else 1.5), True))
        words_all = []
        for li, (ln, y, R, smile) in enumerate(placed):
            s_ = size
            while _arc_metrics(ln, s_)[2] > 960 and s_ > 64: s_ -= 4
            half = _arc_metrics(ln, s_)[2] / 2 + 40; ccx = min(max(cx, half + 20), 1060 - half)
            col = ACC if li % 2 == 1 else (255, 255, 255)
            tiles += _arc_words(ln, [col] * len(ln), ccx, y, s_, R, smile); words_all += ln
        lens = [len(w) + 1 for w in words_all]; tot = sum(lens); tw_ = t
        for L in lens: times.append(tw_); ends.append(pend); tw_ += pdur * 0.85 * L / tot
        t += pdur
    hd = os.path.join(W, name_); os.makedirs(hd, exist_ok=True)
    shadows = []
    for tile, x, y in tiles:
        a = tile.split()[3].filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.45)); s = Image.new('RGBA', tile.size, (0, 0, 0, 0)); s.putalpha(a); shadows.append(s)
    for f in range(int(secs * 30) + 2):
        tt = f / 30; img = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
        for (tile, x, y), shd, t0, t1 in zip(tiles, shadows, times, ends):
            if tt < t0 or tt >= t1: continue
            age = tt - t0; sc = min(1.0, 0.6 + 0.4 * age / 0.1) + 0.08 * max(0.0, 1 - abs(age - 0.13) / 0.07)
            if abs(sc - 1) > 0.01:
                tl = tile.resize((max(1, int(tile.width * sc)), max(1, int(tile.height * sc))), Image.BICUBIC); sd = shd.resize(tl.size)
                ox, oy = x + (tile.width - tl.width) // 2, y + (tile.height - tl.height) // 2
            else: tl, sd, ox, oy = tile, shd, x, y
            _paste(img, sd, ox + 4, oy + 10); _paste(img, tl, ox, oy)
        img.save(os.path.join(hd, f'h_{f:03d}.png'))
    return hd
def day_banner(path, big=True):
    # the series mark: "CLOTHING BUSINESS CHALLENGE" pill + "DAY N/365"; small version stays in the corner on later scenes
    img = Image.new('RGBA', (1080, 450 if big else 150), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    if big:
        t = 'CLOTHING BUSINESS CHALLENGE'; ft = MB(42); tw = d.textlength(t, font=ft)
        d.rounded_rectangle(((1080 - tw) / 2 - 34, 20, (1080 + tw) / 2 + 34, 100), radius=40, fill=(230, 30, 50, 245))
        d.text((540, 60), t, font=ft, fill='white', anchor='mm')
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        big_t = f'DAY {N}'; fb = ImageFont.truetype(FA_T, 230); sm_t = '/365'; fs_ = ImageFont.truetype(FA_T, 110)
        bw = ld.textlength(big_t, font=fb); sw_ = ld.textlength(sm_t, font=fs_); x0 = (1080 - bw - sw_ - 14) / 2; BL = 370  # common baseline
        ld.text((x0, BL + 8), big_t, font=fb, fill=(0, 0, 0, 200), anchor='ls'); ld.text((x0 + bw + 14, BL + 8), sm_t, font=fs_, fill=(0, 0, 0, 200), anchor='ls')
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))
        d.text((x0, BL), big_t, font=fb, fill=YEL, stroke_width=7, stroke_fill=(15, 10, 8), anchor='ls')
        d.text((x0 + bw + 14, BL), sm_t, font=fs_, fill='white', stroke_width=5, stroke_fill=(15, 10, 8), anchor='ls')
        # progress bar: how far into the year
        bx0, bx1, by = 240, 840, 410; d.rounded_rectangle((bx0, by, bx1, by + 22), radius=11, fill=(255, 255, 255, 110))
        d.rounded_rectangle((bx0, by, bx0 + max(22, int((bx1 - bx0) * N / 365)), by + 22), radius=11, fill=YEL)
    else:
        t = f'DAY {N}/365'; ft = MB(46); tw = d.textlength(t, font=ft)
        d.rounded_rectangle((44, 30, 44 + tw + 56, 120), radius=45, fill=(230, 30, 50, 240)); d.text((72, 75), t, font=ft, fill='white', anchor='lm')
    img.save(path)
day_banner(os.path.join(W, 'banner.png'), True); day_banner(os.path.join(W, 'tag.png'), False)

def info_card(path):
    # today's product facts, all from the product page
    # a compact strip: "AAJ KA PRODUCT", then the facts as 2 x 2 tiles, so most of the outfit stays visible
    rows = [('Type', kind_en)] + ([('Fabric', fab_en)] if fab else []) + ([('Colours', f'{len(cols_all)} options')] if len(cols_all) >= 2 else []) + ([('Detail', feat[0])] if feat else [])
    rows = rows[:4]; nr = (len(rows) + 1) // 2; h = 84 + 104 * nr; img = Image.new('RGBA', (1080, h + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((50, 0, 1030, h), radius=34, fill=(255, 255, 255, 232))
    d.rounded_rectangle((50, 0, 1030, 70), radius=34, fill=(230, 30, 50)); d.rectangle((50, 40, 1030, 70), fill=(230, 30, 50))
    d.text((540, 36), 'AAJ KA PRODUCT', font=MB(38), fill='white', anchor='mm')
    for i, (k, v) in enumerate(rows):
        cx = 80 + (i % 2) * 480; cy = 84 + (i // 2) * 104
        d.text((cx, cy + 22), k.upper(), font=MB(26, b'Bold'), fill=(130, 130, 130), anchor='lm')
        ft_v = MB(50, b'ExtraBold')
        while d.textlength(v, font=ft_v) > 440 and ft_v.size > 30: ft_v = MB(ft_v.size - 2, b'ExtraBold')
        d.text((cx, cy + 66), v, font=ft_v, fill=(20, 20, 20), anchor='lm')
    img.save(path); return h
def chip(path, k, nm, hx, n_):
    ft = F(FB, 62); fs_ = F(FM, 40); img = Image.new('RGBA', (1080, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    t = nm.title(); c_ = f'{k + 1}/{n_}'; tw = d.textlength(t, font=ft) + d.textlength(c_, font=fs_) + 40
    x1 = int((1080 - tw - 140) / 2); d.rounded_rectangle((x1, 10, x1 + int(tw) + 140, 130), radius=60, fill=(255, 255, 255, 240))
    d.ellipse((x1 + 22, 28, x1 + 106, 112), fill=hx, outline=(30, 30, 30), width=3)
    d.text((x1 + 126, 70), t, font=ft, fill=(20, 20, 20), anchor='lm'); d.text((x1 + 126 + d.textlength(t, font=ft) + 24, 74), c_, font=fs_, fill=(120, 120, 120), anchor='lm'); img.save(path)
def swatches(path):
    items = list(cols.items())[:6]; ft = F(FM, 36); img = Image.new('RGBA', (1080, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    per = 1080 // max(3, len(items))
    d.rounded_rectangle((40, 0, 1040, 290), radius=36, fill=(255, 255, 255, 236))
    for i, (nm, hx) in enumerate(items):
        cx = (1080 - per * len(items)) // 2 + per * i + per // 2
        d.ellipse((cx - 62, 40, cx + 62, 164), fill=hx, outline=(30, 30, 30), width=3)
        t = nm.title(); f_ = ft
        while d.textlength(t, font=f_) > per - 16 and f_.size > 22: f_ = F(FM, f_.size - 2)
        d.text((cx, 220), t, font=f_, fill=(20, 20, 20), anchor='mm')
    img.save(path)
def wa_pill(path):
    img = Image.new('RGBA', (1080, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(img); ft = F(FB, 50)
    t2 = d.textlength(WA, font=ft); x1 = int((1080 - t2 - 124) / 2)
    d.rounded_rectangle((x1, 15, x1 + int(t2) + 124, 115), radius=50, fill=(255, 255, 255, 242))
    ic = Image.open(os.path.join(FA, 'whatsapp-logo.png')).convert('RGBA').resize((74, 74), Image.LANCZOS); img.alpha_composite(ic, (x1 + 20, 28))
    d.text((x1 + 108, 65), WA, font=ft, fill=(20, 20, 20, 255), anchor='lm'); img.save(path)
wa_pill(os.path.join(W, 'wa.png'))
def logo_mark(path, size=170):
    b = Image.open(os.path.join(FA, 'alvax-logo-badge.png')).convert('RGBA').resize((size, size), Image.LANCZOS)
    pad = 24; img = Image.new('RGBA', (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    s_ = Image.new('L', img.size, 0); ImageDraw.Draw(s_).ellipse((pad, pad + 6, pad + size, pad + size + 6), fill=110)
    img.paste((0, 0, 0, 255), (0, 0), s_.filter(ImageFilter.GaussianBlur(9))); img.alpha_composite(b, (pad, pad)); img.save(path); return pad
LPAD = logo_mark(os.path.join(W, 'logo.png')); LX, LY = 1080 - 170 - 40 - LPAD, 190 - LPAD

# end card
hd_hook = frame(shot(hook_i), os.path.join(W, 'hd_hook.jpg'), photos[hook_i][1])
end = Image.open(hd_hook).convert('RGB').resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(24))
end = Image.blend(end, Image.new('RGB', end.size, (25, 18, 22)), 0.5); d = ImageDraw.Draw(end)
lg = Image.open(os.path.join(FA, 'alvax-logo-clean.png')).convert('RGBA'); lg = lg.resize((460, round(lg.height * 460 / lg.width)), Image.LANCZOS)
end.paste(lg, ((1080 - lg.width) // 2, 200), lg)
y0 = 200 + lg.height + 70
d.text((540, y0), 'KAUNSA COLOUR PASAND AAYA?', font=ImageFont.truetype(FA_T, 92), fill='white', anchor='mm')
d.text((540, y0 + 110), 'Comment mein number likho', font=MB(52, b'ExtraBold'), fill=YEL, anchor='mm')
d.text((540, y0 + 200), 'Visit our website', font=MB(44, b'Bold'), fill='white', anchor='mm')
d.text((540, y0 + 275), 'alvax.in', font=MB(126, b'Black'), fill=YEL, anchor='mm')
d.line((380, y0 + 345, 700, y0 + 345), fill=YEL, width=4)
d.rounded_rectangle((250, y0 + 395, 830, y0 + 490), radius=46, fill=(230, 30, 50))
d.text((540, y0 + 442), f'Kal: Day {N + 1}/365', font=MB(50, b'ExtraBold'), fill='white', anchor='mm')
d.text((540, y0 + 560), 'Follow us on Instagram', font=MB(44, b'Bold'), fill='white', anchor='mm')
d.text((540, y0 + 630), '@alvax.in', font=MB(70, b'Black'), fill=YEL, anchor='mm')
end.save(os.path.join(W, 'end.png'))

VID = None  # alvax.in product videos are YouTube links, which GitHub servers cannot download

# 6) render each scene, then join with quick transitions
MOVES = [(1.00, 1.08, 0.5, 0.5, 0.30, 0.40), (1.08, 1.00, 0.5, 0.5, 0.45, 0.35), (1.05, 1.05, 0.40, 0.60, 0.40, 0.40), (1.03, 1.10, 0.5, 0.5, 0.55, 0.45)]
HOOK_MOVE = (1.00, 1.025, 0.5, 0.5, 0.5, 0.5)  # hook: almost still, so the curved words stay wrapped around her
def seg(out, img, T, overlays, typed=None, mv=0, still=False, video=None):
    ins = ['-loop', '1', '-framerate', '30', '-t', f'{T:.2f}', '-i', img] if not video else ['-ss', f'{max(0.0, min(0.5, video[3] - T)):.2f}', '-stream_loop', '-1', '-i', video[0]]
    if video:  # fills the screen (no bars); a portrait video stays whole, a landscape one sits on its own blurred copy
        if video[2] >= video[1]:
            fc = '[0:v]fps=30,setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,format=yuv420p[b];'
        else:
            fc = ('[0:v]fps=30,setpts=PTS-STARTPTS,split[a1][a2];[a1]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.08[bg];'
                  '[a2]scale=1080:-2:flags=lanczos[fg];[bg][fg]overlay=0:(H-h)/2-120,setsar=1,format=yuv420p[b];')
    elif still: fc = '[0:v]fps=30,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p[b];'
    else:
        z0, z1, xa, xb, ya, yb = HOOK_MOVE if mv == 'hook' else MOVES[mv % len(MOVES)]; E = f'(0.5-0.5*cos(PI*min(1,t/{T:.2f})))'; Z = f'({z0}+({z1 - z0:.3f})*{E})'
        fc = (f"[0:v]fps=30,setpts=PTS-STARTPTS,scale=w='2*trunc(540*{Z})':h='2*trunc(960*{Z})':eval=frame:flags=lanczos,"
              f"crop=1080:1920:x='(iw-1080)*({xa}+({xb - xa:.3f})*{E})':y='(ih-1920)*({ya}+({yb - ya:.3f})*{E})',setsar=1,format=yuv420p[b];")
    cur = 'b'
    for i, (png, x, y, fi) in enumerate(overlays):
        ins += ['-loop', '1', '-t', f'{T:.2f}', '-i', png]
        fc += f'[{i + 1}:v]format=rgba' + (f',fade=t=in:st={fi:.2f}:d=0.25:alpha=1' if fi is not None else '') + f'[o{i}];[{cur}][o{i}]overlay={x}:{y}:format=auto[c{i}];'; cur = f'c{i}'
    if typed:
        ins += ['-framerate', '30', '-i', os.path.join(typed[0], 'h_%03d.png')]
        fc += f'[{len(overlays) + 1}:v]format=rgba[ty];[{cur}][ty]overlay=0:{typed[1]}:format=auto[ct];'; cur = 'ct'
    fc += f'[{cur}]cas=0.35,format=yuv420p[v]'
    sh('ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', fc, '-map', '[v]', '-t', f'{T:.2f}', '-r', '30', '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', out)
    return out
segs, durs, kinds, vlines = [], [], [], []  # vlines: which voice line plays in each scene
LOGO = (os.path.join(W, 'logo.png'), LX, LY, None); LOGO_HOOK = (os.path.join(W, 'logo.png'), LX, 1920 - 260, None); WAP = (os.path.join(W, 'wa.png'), 0, 1660, 0.2); TAGO = (os.path.join(W, 'tag.png'), 0, 160, None)
# hook: DAY banner above the whole outfit, bold word-by-word caption
# where her face lands on screen in the hook layout (frame(low=True): photo fitted into the lower 1680/2880, centred)
_w0, _h0 = Image.open(photos[hook_i][0]).size; _s, _ox, _oy = fill_box(_w0, _h0, photos[hook_i][1])
_fx, _fy, _fw, _fh = photos[hook_i][1]; FACE = ((_fx * _s - _ox) / 1.5, (_fy * _s - _oy) / 1.5, _fw * _s / 1.5, _fh * _s / 1.5)
BANNER_Y = 1920 - 450 - 140  # the DAY N/365 banner sits low, over the hem, so her face stays clear
ty = curved_frames('ty0', re.sub(r'(?i)[,.]?\s*aaj Day \d+[.!]?$', '', lines_en[0]), d_hook, 0.15, vd[0] * 0.85, FACE, 60, BANNER_Y)
segs.append(seg(os.path.join(W, 's0.mp4'), hd_hook, d_hook, [(os.path.join(W, 'banner.png'), 0, BANNER_Y, None), LOGO], (ty, 0), 'hook')); durs.append(d_hook); kinds.append('hook'); vlines.append(0)
# product facts
hh = info_card(os.path.join(W, 'info.png'))
ty1 = karaoke_frames('ty1', lines_en[1], d_prod, 0.2, vd[1])
hd_p = frame(shot(prod_i), os.path.join(W, 'hd_prod.jpg'), photos[prod_i][1])
segs.append(seg(os.path.join(W, 's1.mp4'), hd_p, d_prod, [TAGO, LOGO, (os.path.join(W, 'info.png'), 0, 1650 - hh, 0.25)], (ty1[0], 1650 - hh - 270), 1 + N)); durs.append(d_prod); kinds.append('prod'); vlines.append(1)
# every colour, one by one
for k, (nm, hx, pi) in enumerate(cseq):
    colour_title(os.path.join(W, f'ct{k}.png'), k, nm, hx, nc)
    src = frame(shot(pi), os.path.join(W, f'hd_c{k}.jpg'), photos[pi][1]) if pi is not None else colour_card(os.path.join(W, f'cc{k}.jpg'), nm, hx, hd_hook)
    ov = [TAGO, LOGO, (os.path.join(W, f'ct{k}.png'), 0, 1330 if pi is not None else 1240, 0.05)]
    segs.append(seg(os.path.join(W, f's2_{k}.mp4'), src, d_cols[k], ov, None, 2 + k + N, still=pi is None)); durs.append(d_cols[k]); kinds.append('col'); vlines.append(2 + k)
# end card
segs.append(seg(os.path.join(W, 's9.mp4'), os.path.join(W, 'end.png'), d_end, [WAP], None, still=True)); durs.append(d_end); kinds.append('end'); vlines.append(len(lines_hi) - 1)

# join: slides between sections, quick white flash cuts between the colours
ins = sum([['-i', s] for s in segs], []); fc = ''; cur = '0:v'; off = durs[0]; starts = [0.0]
TR = ['radial', 'zoomin', 'circleopen', 'slideleft', 'pixelize', 'smoothup', 'hblur', 'circlecrop', 'squeezeh', 'diagtl', 'wipeleft', 'rectcrop']  # CapCut-style variety (desmon 19 Dec: orbit, splash...)
for i in range(1, len(segs)):
    hard = kinds[i] == 'col' and kinds[i - 1] == 'col'
    x_ = 0.12 if hard else XF; tr = 'fadewhite' if hard else ('fade' if kinds[i] == 'end' else TR[(i + N) % len(TR)])
    fc += f'[{cur}][{i}:v]xfade=transition={tr}:duration={x_}:offset={off - x_:.2f}[x{i}];'; cur = f'x{i}'
    starts.append(off - x_); off = off - x_ + durs[i]
total = off
vstarts = [0.15 if i == 0 else starts[i] + 0.2 for i in range(len(segs))]
nv = len(segs); VI0 = len(segs)
for i in range(nv): ins += ['-i', os.path.join(W, f'v{vlines[i]}.mp3')]
credits = json.load(open(os.path.join(ROOT, 'music/credits.json')))
MUS = [m for m in json.load(open(os.path.join(CO, 'music.json'))) if os.path.exists(os.path.join(ROOT, 'music', m))]
MUS = [m for m in MUS if m not in (TUNE.get('music_avoid') or [])] or MUS
mus = os.environ.get('MUSIC') or MUS[(N * 3) % len(MUS)]
ins += ['-stream_loop', '-1', '-i', os.path.join(ROOT, 'music', mus)]; MI = VI0 + nv
for i in range(nv): fc += f'[{VI0 + i}:a]adelay={int(vstarts[i] * 1000)}|{int(vstarts[i] * 1000)},aformat=channel_layouts=stereo[va{i}];'
fc += ''.join(f'[va{i}]' for i in range(nv)) + f'amix=inputs={nv}:duration=longest:normalize=0,volume=1.25,'
fc += 'highpass=f=70,equalizer=f=3000:t=q:w=1.2:g=2.5,acompressor=threshold=0.12:ratio=3:attack=5:release=120,asplit[vo][sc];'  # crisp, clear voice
fc += f'[{MI}:a]volume=0.32,afade=t=in:d=0.2,afade=t=out:st={total - 1.5:.2f}:d=1.5[m0];[m0][sc]sidechaincompress=threshold=0.02:ratio=5:attack=20:release=350[m];'
fc += '[vo][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]'
# desmon 20 Dec: "make every reel look different". A different first-second effect each day on top of the rotating looks/fonts/transitions
OPEN_FX = os.environ.get('OPEN_FX') or ['punch', 'flash', 'shake', 'spin', 'punch', 'flash', 'shake'][N % 7]
_fx = {'punch': "scale=w='iw*(1+0.3*max(0,1-t/0.5))':h='ih*(1+0.3*max(0,1-t/0.5))':eval=frame,crop=1080:1920",
       'flash': 'fade=t=in:st=0:d=0.35:color=white',
       'shake': "scale=1166:2074,crop=1080:1920:x='43+30*sin(70*t)*max(0,1-t/0.7)':y='77+30*cos(55*t)*max(0,1-t/0.7)'",
       'spin': "scale=w='iw*(1+0.35*max(0,1-t/0.6))':h='ih*(1+0.35*max(0,1-t/0.6))':eval=frame,rotate='0.35*max(0,1-t/0.6)^2':ow=1080:oh=1920"}[OPEN_FX]
fc += f';[{cur}]{_fx},setsar=1[vfx]'; cur = 'vfx'; log('Opening effect:', OPEN_FX)
sh('ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', fc, '-map', f'[{cur}]', '-map', '[a]', '-t', f'{total:.2f}',
   '-c:v', 'libx264', '-preset', 'slow', '-tune', 'film', '-crf', '16', '-maxrate', '9M', '-bufsize', '18M', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
   '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', os.path.join(OUT, 'reel.mp4'))
# store limit: 40 upload pieces of 525k base64 chars (~15.7 MB). 20 Dec Day 7 came out 24.2 MB after the old shrink and the upload was refused.
for kb in (0.85, 0.7, 0.55):
    if os.path.getsize(os.path.join(OUT, 'reel.mp4')) <= 15_000_000: break
    vb = int((15_000_000 * 8 / total - 200_000) * kb)
    sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-c:v', 'libx264', '-preset', 'slow', '-b:v', str(vb), '-maxrate', str(int(vb * 1.3)), '-bufsize', str(vb * 2), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', os.path.join(W, 'small.mp4'))
    shutil.move(os.path.join(W, 'small.mp4'), os.path.join(OUT, 'reel.mp4'))
sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-vf', 'fps=1,scale=270:480,tile=10x5', '-frames:v', '1', os.path.join(OUT, 'frames.jpg'))
log('Reel', f'{total:.1f}s', round(os.path.getsize(os.path.join(OUT, 'reel.mp4')) / 1e6, 1), 'MB, music', mus, '| scenes', [round(x, 2) for x in durs])

# 7) caption + cover (same cover look every day, so the grid reads as a series)
title = re.sub(r'\s+', ' ', re.sub(r'[^\w\s&\'-]', ' ', name.split('|')[0], flags=re.U)).strip(); title = title.title() if title.isupper() else title
TAGS = {'Saree': '#saree #sareelove', 'Anarkali': '#anarkali #anarkalisuit', 'Gown': '#ethnicgown #partywear', 'Lehenga': '#lehenga #lehengacholi',
        'Hoodie': '#hoodie #streetwear', 'Oversized T-shirt': '#oversizedtshirt #streetwear', 'T-shirt': '#tshirt #casualwear'}.get(kind_en, '#kurtaset #ethnicwear')
# special keywords (Instagram search reads captions) + hashtags: product, fabric and colour words, plus a daily rotation
_k = kind_en.lower(); _f = fab_en.lower() if fab else ''
KEYWORDS = [x for x in [f'{_f} {_k}'.strip(), *[f'{c.lower()} {_k}' for c in cnames[:3]], f'{_k} online India', pick(['new collection', 'ethnic wear online', 'trending outfit', 'festive wear', 'Indian fashion'], 6), 'alvax.in'] if x]
_tag = lambda t: '#' + re.sub(r'[^a-z0-9]', '', t.lower())
_pool = ['#businesschallenge', '#smallbusinessindia', '#startupindia', '#indianfashion', '#fashionreels', '#onlineshopping', '#shoponline', '#madeinindia',
         '#newcollection', '#ootd', '#fashionbusiness', '#entrepreneurlife', '#clothingbrand', '#reelsindia', '#trendingreels', '#indianwear', '#explorepage',
         '#dailychallenge', '#brandbuilding', '#smallbusiness', '#fashionstartup', '#ethnicfashion', '#styleinspo', '#shopindia']
# Instagram allows at most 5 hashtags a post (since Dec 2025): the most searchable ones first (product, colour, fabric),
# then the challenge tag and one rotating tag. Discovery now comes mostly from the keywords line and the first caption line.
HASHTAGS = list(dict.fromkeys([*TAGS.split()[:2], *[_tag(c + kind_en) for c in cnames[:1]], *([_tag(fab_en + kind_en)] if fab else []),
                               '#clothingbusiness', random.Random(N * 31).choice(_pool)]))[:5]
cap = '\n'.join([f'{title} 👗 | Clothing Business Challenge Day {N}/365 🚀',
                 pick(['Dost, maine challenge liya hai: 1 saal mein ek profitable clothing business banana. Roz ek naya product, roz ek update.',
                       'Roz ek naya product, 1 saal tak. Saath chalo! 🙌', 'Har din ek step closer to a profitable brand. 💪',
                       'Zero se brand banane ka safar, live! 🔥', 'Ek saal, 365 products, ek sapna. ✨', 'Challenge on hai, aur aap is journey ka hissa ho! 🙏'], 4), '',
                 f'Aaj ka product: {title}', *([f'🧵 Fabric: {fab_en}'] if fab else []), *([f'✨ {feat[0]}'] if feat else []),
                 *([f'🎨 Colours: ' + ', '.join(c.title() for c in cols_all)] if cols_all else []), *([f'💰 Price: ₹{price}'] if price else []), '',
                 pick(['👇 Comment karo kaunsa colour pasand aaya', '👇 Apna favourite colour comment mein likho', '👇 Kaunsa colour lena chahoge? Comment karo',
                       '👇 Colour number comment karo (1, 2, 3...)'], 5),
                 pick(['💌 Ye us friend ko bhejo jise shaadi season ke liye outfit chahiye', '💌 Apni bestie ko send karo, dono milke choose karo', '💌 Mummy ya behen ko bhejo, unka favourite poochho'], 3), f'🔔 Kal Day {N + 1}, miss mat karna!', '📸 Follow us on Instagram: @alvax.in', '🌐 Visit our website: alvax.in', f'🛍️ Shop: {P["url"]}', f'📲 WhatsApp: {WA}', '🚚 Delivery poore India mein',
                 *(['🤖 Shown on our AI model'] if AI_USED else []), '',
                 '🔎 ' + ', '.join(KEYWORDS), '', ' '.join(HASHTAGS), '', credits.get(mus, '')]).strip()
open(os.path.join(OUT, 'caption.txt'), 'w').write(cap)
try:
    cv_ = Image.open(hd_hook).convert('RGB').resize((1080, 1920), Image.LANCZOS).convert('RGBA')
    cv_.alpha_composite(Image.open(os.path.join(W, 'banner.png')).convert('RGBA'), (0, 1680 - 450))  # low, inside the 3:4 grid crop, face clear
    cv_.convert('RGB').save(os.path.join(OUT, 'cover.jpg'), quality=90)
except Exception as e:
    log('cover failed, plain cover:', str(e)[:150]); Image.open(hd_hook).convert('RGB').resize((1080, 1920), Image.LANCZOS).save(os.path.join(OUT, 'cover.jpg'), quality=88)
json.dump({'day': N, 'date': str(TODAY), 'name': TAG + name[:80], 'hook': hk, 'look': _li, 'font': LOOKS[_li][0], 'music': mus, 'secs': round(total, 1), 'colours': nc}, open(os.path.join(OUT, 'meta.json'), 'w'))
if DRY or not PW: log('DRY run: video made, nothing posted.\n---\n' + cap); sys.exit(0)

# 8) post through the store (same path as the other reels)
cov = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(OUT, 'cover.jpg'), 'rb').read()).decode()
mp4 = open(os.path.join(OUT, 'reel.mp4'), 'rb').read()
FC = pick([f'Day {N} done! Kaunsa colour lena chahoge? Number comment karo 👇', f'Honest rating do, 1 se 10? Day {N} ka product kaisa laga? 👇', 'Kal kaunsa product dikhaun? Saree, kurta set ya lehenga? Comment karo 👇', f'Is product ke liye kaunsa function perfect hai? Shaadi, party ya office? 👇', 'Kisko gift karoge ye? Us friend ko tag karo 👇'], 8)  # our own first comment
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cov, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': TAG + name[:80], 'pid': P['id'], 'fc': FC})
CH = 525000; n = (len(mp4) + CH - 1) // CH
for i in range(n): adm({'action': 'socialVidPut', 'id': a['id'], 'i': i, 'data': base64.b64encode(mp4[i * CH:(i + 1) * CH]).decode()})
adm({'action': 'socialVidDone', 'id': a['id'], 'n': n}); log('Uploaded', a['id'], n, 'pieces')
st = ''
for k in range(14):
    try: urllib.request.urlopen(urllib.request.Request(SITE + '/api/socialrun', data=b'', method='POST', headers=UA), timeout=120)
    except Exception: pass
    time.sleep(5 if k < 1 else 30)
    x = next((y for y in (adm({'action': 'socialGet'}).get('q') or []) if y.get('id') == a['id']), None); st = x.get('st') if x else 'gone'; log('status', st, (x or {}).get('err', ''))
    if st == 'posted': break
    if st in ('failed', 'missed'): sys.exit('post failed: ' + str((x or {}).get('err')))
log('final status', st)
