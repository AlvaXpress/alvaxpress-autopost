# "Clothing Business Challenge, Day N/365" (desmon, 13 Dec 2026): one reel a day, one new alvax.in product each day.
#  0-4 s   hook: "Dost, maine ek challenge start kiya hai: 1 saal mein 1 profitable clothing business. Aaj Day N."
#  then    today's product: what it is, its fabric (from the product page), price
#  then    its colours (from the shop's own variant list), one shot per colour where a matching photo exists
#  end     "Kaunsa colour pasand aaya? Comment karo", WhatsApp, alvax.in, "Kal Day N+1"
# Free male voice (Microsoft Madhur, Hindi, via edge-tts), Hinglish typed captions, AlvaX badge, cover "DAY N/365".
# The day number counts up by itself from CHALLENGE_START (India date). DRY=yes makes the video only (posts nothing).
import os, sys, json, random, subprocess, urllib.request, io, shutil, asyncio, base64, time, re, html, datetime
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
SITE = (os.environ.get('SITE') or 'https://alvaxpress.store').rstrip('/'); PW = os.environ.get('ADMIN_PASSWORD') or ''
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
WA = '+91 89715 92040'; SHOP = 'https://alvax.in'
VOICE_NAME = os.environ.get('VOICE_NAME') or 'hi-IN-MadhurNeural'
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
def dE(a, b):
    a = np.array([a[0] * 100 / 255, a[1] - 128, a[2] - 128]); b = np.array([b[0] * 100 / 255, b[1] - 128, b[2] - 128])
    return float(np.sqrt(0.5 * (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2))

P = None
PREFER_VIDEO = (os.environ.get('PREFER_VIDEO') or '').lower() == 'yes'
_seen = {}
def cands():
    if PREFER_VIDEO:  # sample runs: look for a product that has its own video first
        for s_ in slugs[:60]:
            try: _seen[s_] = product(s_)
            except Exception as e: log('skip', s_, str(e)[:80]); _seen[s_] = None
            if _seen[s_] and _seen[s_].get('videos'): yield s_
    yield from slugs[:300]
for slug in cands():
    try: p = _seen[slug] if slug in _seen else product(slug)
    except Exception as e: log('skip', slug, str(e)[:80]); continue
    if not p or len(p['images']) < 2: continue
    photos = []  # (file, face or None, garment colour or None)
    for i, u in enumerate([x for x in p['images'][:12] if str(x).startswith('https://')]):
        try:
            im = Image.open(io.BytesIO(get(u, True))).convert('RGB')
            if min(im.size) < 700: continue
            fn = os.path.join(W, f'src_{slug[:20]}_{i}.jpg'); im.save(fn, quality=97)
            fs = faceblur.faces(cv2.imread(fn))
            # model photos only: flat-lays from suppliers often carry their own printed colour labels, which can
            # contradict our colour chips, so they are never used
            if len(fs) != 1: continue
            face = fs[0]
            if face[3] > 0.2 * im.height or face[1] > 0.35 * im.height or not full_body(im, face): continue
            photos.append((fn, face, garment_lab(im, face)))
        except Exception as e: log('photo skip', str(e)[:100])
    if len(photos) < 2: log('not enough clean model photos:', p['name']); continue
    P = p; break
if not P: log('no usable product today - nothing posted'); sys.exit(0)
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
FABRICS = [('pure cotton', 'Pure Cotton', 'प्योर कॉटन'), ('cotton blend', 'Cotton Blend', 'कॉटन ब्लेंड'), ('muslin', 'Muslin', 'मलमल'),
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
log('Facts:', kind_en, fab, feat, price)

# 3) photos: AlvaX AI face on model photos (same person every day), colours matched to photos by garment colour
men = bool(re.search(r'(^|[^a-z])(men|mens|man|boys?)([^a-z]|$)', nlow))
env = dict(os.environ, WEAR_FACE_REF=os.path.join(VR, 'assets/faces', 'man.jpg' if men else 'woman.jpg'))
_done = {}
def ai(fn, face):
    if face is None: return fn
    if fn in _done: return _done[fn]
    dst = fn.replace('.jpg', '_ai.jpg')
    r = subprocess.run([sys.executable, os.path.join(VR, 'scripts/aiface.py'), fn, dst, '9'], env=env)
    _done[fn] = dst if r.returncode == 0 and os.path.exists(dst) else None
    return _done[fn]
cols = P['colors']
pairs = sorted((dE(ph[2], hex_lab(hx)), pi, nm) for pi, ph in enumerate(photos) if ph[2] is not None for nm, hx in cols.items())
uc, un, cshots = set(), set(), []
for d, pi, nm in pairs:
    if d > 26 or pi in uc or nm in un: continue
    uc.add(pi); un.add(nm); cshots.append((nm, cols[nm], pi))
order = list(cols); cshots.sort(key=lambda g: order.index(g[0])); cshots = cshots[:4]
if len(cshots) < 2: cshots = []  # one matched colour says nothing: show the swatches instead
rest = [i for i in range(len(photos)) if i not in {c[2] for c in cshots}] + [c[2] for c in cshots]
hook_i, prod_i = rest[0], rest[1]
sw_i = rest[2] if len(rest) > 2 else rest[0]
log('Colour shots:', [(c[0], os.path.basename(photos[c[2]][0])) for c in cshots])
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
def frame(src, dst, fill=False, low=False):
    # default: the full outfit fitted, blurred copy behind. low=True (hook): the whole outfit in the lower 60 %, so the
    # DAY N/365 banner and the hook caption sit above her head and never cover the outfit
    im = Image.open(src).convert('RGB')
    if im.width < HW: im = Image.fromarray(cv2.cvtColor(esr(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR), HW), cv2.COLOR_BGR2RGB))
    bs = max(HW / im.width, HH / im.height); bg = im.resize((round(im.width * bs) + 2, round(im.height * bs) + 2), Image.LANCZOS)
    top = 0 if fill else (bg.height - HH) // 2
    bg = bg.crop(((bg.width - HW) // 2, top, (bg.width - HW) // 2 + HW, top + HH))
    if low:
        bg = Image.blend(bg.filter(ImageFilter.GaussianBlur(44)), Image.new('RGB', bg.size, (16, 12, 14)), 0.55)
        s = min(HW / im.width, 1680 / im.height); fg = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        bg.paste(fg, ((HW - fg.width) // 2, HH - fg.height)); bg.save(dst, quality=97); return dst
    if not fill:
        bg = Image.blend(bg.filter(ImageFilter.GaussianBlur(40)), Image.new('RGB', bg.size, (20, 16, 18)), 0.35)
        s = min(HW / im.width, (HH - 300) / im.height); fg = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        bg.paste(fg, ((HW - fg.width) // 2, max(150, (HH - fg.height) // 2 - 60)))
    bg.save(dst, quality=97); return dst

# 4) words. Voice: Devanagari so the Hindi voice pronounces it right; captions on screen: Hinglish (Roman)
fab_hi = fab[1] if fab else ''; fab_en = fab[0] if fab else ''
nc = len(cols)
cnames = list(cols)[:6]
HOOKS_HI = [f'दोस्त, मैंने चैलेंज लिया है: एक साल में प्रॉफ़िटेबल क्लोदिंग बिज़नेस! आज डे {N}।',
            f'एक साल, एक प्रॉफ़िटेबल क्लोदिंग बिज़नेस। ये मेरा चैलेंज है, आज डे {N}!',
            f'क्लोदिंग बिज़नेस चैलेंज, डे {N}। रोज़ एक नया प्रोडक्ट!']
HOOKS_EN = [f'Dost, maine challenge liya hai: 1 saal mein profitable clothing business! Aaj Day {N}.',
            f'1 saal, 1 profitable clothing business. Yeh mera challenge hai, aaj Day {N}!',
            f'Clothing business challenge, Day {N}. Roz ek naya product!']
hk = 0 if N <= 3 else N % len(HOOKS_HI)
lines_hi, lines_en = [HOOKS_HI[hk]], [HOOKS_EN[hk]]
p_hi = f'आज का प्रोडक्ट: {fab_hi + " " if fab else ""}{kind_hi}' + (f', {feat[1]} के साथ' if feat else '') + '।' + (f' कीमत सिर्फ़ {price} रुपये!' if price else '')
p_en = f'Aaj ka product: {fab_en + " " if fab else ""}{kind_en}' + (f', {feat[0]} ke saath' if feat else '') + '.' + (f' Sirf ₹{price}!' if price else '')
lines_hi.append(p_hi); lines_en.append(p_en)
if nc >= 2:
    lines_hi.append(f'{nc} कलर्स में मिलता है।' if nc <= 3 else f'पूरे {nc} कलर्स में!'); lines_en.append(f'{nc} colours mein available!')
elif nc == 1:
    lines_hi.append(f'कलर है {cnames[0]}।'); lines_en.append(f'Colour: {cnames[0].title()}.')
lines_hi.append(f'कौन सा कलर पसंद आया? कमेंट करो! ऑर्डर: alvax डॉट इन। कल मिलते हैं, डे {N + 1}!')
lines_en.append(f'Kaunsa colour pasand aaya? Comment karo! Kal milte hain, Day {N + 1}!')
def dur(f): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
def voices(rate):
    out = []
    for i, t in enumerate(lines_hi):
        f = os.path.join(W, f'v{i}.mp3')
        for k in range(4):
            try: asyncio.run(edge_tts.Communicate(t, VOICE_NAME, rate=rate).save(f)); break
            except Exception as e:
                if k == 3: raise
                log('voice retry', str(e)[:100]); time.sleep(8)
        out.append(dur(f))
    return out
RATE = '+8%'; vd = voices(RATE)
if sum(vd) > 24: RATE = '+15%'; vd = voices(RATE)
log('Voice', VOICE_NAME, RATE, [round(x, 2) for x in vd])

# 5) scenes. Each scene lasts as long as its line (+ a breath); the whole reel lands in 20-30 s
XF = 0.3
sc = []  # (kind, durations)
d_hook = max(3.6, vd[0] + 0.45); d_prod = max(4.0, vd[1] + 0.5)
ci = 2 if nc >= 1 else None
d_col = (max(vd[2] + 0.5, 1.6 * max(1, len(cshots))) if ci is not None else 0)
d_end = max(3.2, vd[-1] + 0.7)
total = d_hook + d_prod + d_col + d_end
if total < 20.5: d_prod += (20.5 - total) * 0.5; d_col += (20.5 - total) * 0.5 if ci is not None else 0; d_end += (20.5 - total) * (0.5 if ci is None else 0)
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

def day_banner(path, big=True):
    # the series mark: "CLOTHING BUSINESS CHALLENGE" pill + "DAY N/365"; small version stays in the corner on later scenes
    img = Image.new('RGBA', (1080, 440 if big else 150), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    if big:
        t = 'CLOTHING BUSINESS CHALLENGE'; ft = F(FB, 46); tw = d.textlength(t, font=ft)
        d.rounded_rectangle(((1080 - tw) / 2 - 34, 20, (1080 + tw) / 2 + 34, 100), radius=40, fill=(230, 30, 50, 245))
        d.text((540, 60), t, font=ft, fill='white', anchor='mm')
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        big_t = f'DAY {N}'; fb = F(FB, 220); sm_t = '/365'; fs_ = F(FB, 100)
        bw = ld.textlength(big_t, font=fb); sw_ = ld.textlength(sm_t, font=fs_); x0 = (1080 - bw - sw_ - 10) / 2
        for dd in ((0, 8),): ld.text((x0 + dd[0], 120 + dd[1]), big_t, font=fb, fill=(0, 0, 0, 200)); ld.text((x0 + bw + 10, 222 + dd[1]), sm_t, font=fs_, fill=(0, 0, 0, 200))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))
        d.text((x0, 120), big_t, font=fb, fill=GOLD, stroke_width=6, stroke_fill=(20, 12, 10))
        d.text((x0 + bw + 10, 222), sm_t, font=fs_, fill='white', stroke_width=5, stroke_fill=(20, 12, 10))
        # progress bar: how far into the year
        bx0, bx1, by = 240, 840, 390; d.rounded_rectangle((bx0, by, bx1, by + 24), radius=12, fill=(255, 255, 255, 110))
        d.rounded_rectangle((bx0, by, bx0 + max(24, int((bx1 - bx0) * N / 365)), by + 24), radius=12, fill=GOLD)
    else:
        t = f'DAY {N}/365'; ft = F(FB, 50); tw = d.textlength(t, font=ft)
        d.rounded_rectangle((44, 30, 44 + tw + 56, 120), radius=45, fill=(230, 30, 50, 240)); d.text((72, 75), t, font=ft, fill='white', anchor='lm')
    img.save(path)
day_banner(os.path.join(W, 'banner.png'), True); day_banner(os.path.join(W, 'tag.png'), False)

def info_card(path):
    # today's product facts, all from the product page
    # a compact strip: "AAJ KA PRODUCT", then the facts as 2 x 2 tiles, so most of the outfit stays visible
    rows = [('Type', kind_en)] + ([('Fabric', fab_en)] if fab else []) + ([('Colours', f'{nc} options')] if nc >= 2 else ([('Detail', feat[0])] if feat else [])) + ([('Price', f'₹{price}')] if price else [])
    rows = rows[:4]; nr = (len(rows) + 1) // 2; h = 84 + 104 * nr; img = Image.new('RGBA', (1080, h + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((50, 0, 1030, h), radius=34, fill=(255, 255, 255, 232))
    d.rounded_rectangle((50, 0, 1030, 70), radius=34, fill=(230, 30, 50)); d.rectangle((50, 40, 1030, 70), fill=(230, 30, 50))
    d.text((540, 36), 'AAJ KA PRODUCT', font=F(FB, 40), fill='white', anchor='mm')
    for i, (k, v) in enumerate(rows):
        cx = 80 + (i % 2) * 480; cy = 84 + (i // 2) * 104
        d.text((cx, cy + 22), k.upper(), font=F(FM, 28), fill=(130, 130, 130), anchor='lm')
        ft_v = F(FB, 50)
        while d.textlength(v, font=ft_v) > 440 and ft_v.size > 30: ft_v = F(FB, ft_v.size - 2)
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
hd_hook = frame(shot(hook_i), os.path.join(W, 'hd_hook.jpg'), low=True)
end = Image.open(hd_hook).convert('RGB').resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(24))
end = Image.blend(end, Image.new('RGB', end.size, (25, 18, 22)), 0.5); d = ImageDraw.Draw(end)
lg = Image.open(os.path.join(FA, 'alvax-logo-clean.png')).convert('RGBA'); lg = lg.resize((460, round(lg.height * 460 / lg.width)), Image.LANCZOS)
end.paste(lg, ((1080 - lg.width) // 2, 200), lg)
y0 = 200 + lg.height + 70
d.text((540, y0), 'Kaunsa colour pasand aaya?', font=F(FS, 84), fill='white', anchor='mm')
d.text((540, y0 + 105), 'Comment karo 👇'.replace(' 👇', ''), font=F(FB, 64), fill=GOLD, anchor='mm')
d.text((540, y0 + 250), 'alvax.in', font=F(FB, 140), fill=GOLD, anchor='mm')
d.line((380, y0 + 345, 700, y0 + 345), fill=GOLD, width=4)
d.rounded_rectangle((250, y0 + 395, 830, y0 + 490), radius=46, fill=(230, 30, 50))
d.text((540, y0 + 442), f'Kal: Day {N + 1}/365', font=F(FB, 52), fill='white', anchor='mm')
d.text((540, y0 + 560), 'Follow @alvax.in', font=F(FB, 56), fill='white', anchor='mm')
end.save(os.path.join(W, 'end.png'))

# product video: first usable clip (HD enough), used under the product facts
VID = None
for vu in P.get('videos') or []:
    if len(VSEEN.get(vu, ())) > 1: log('site-wide video skipped', vu); continue
    try:
        vf = os.path.join(W, 'pv' + os.path.splitext(vu.split('?')[0])[1]); open(vf, 'wb').write(get(vu, True))
        wh = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', vf]).decode().strip().split(',')
        vw, vh = int(wh[0]), int(wh[1]); vl = dur(vf); log('Video', vu, vw, vh, round(vl, 1))
        if min(vw, vh) >= 700 and vl >= 2.5: VID = (vf, vw, vh, vl); break
    except Exception as e: log('video skip', str(e)[:120])
if VID: d_prod = max(d_prod, min(7.0, VID[3] - 0.3))

# 6) render each scene, then join with quick transitions
MOVES = [(1.00, 1.08, 0.5, 0.5, 0.30, 0.40), (1.08, 1.00, 0.5, 0.5, 0.45, 0.35), (1.05, 1.05, 0.40, 0.60, 0.40, 0.40), (1.03, 1.10, 0.5, 0.5, 0.55, 0.45)]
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
        z0, z1, xa, xb, ya, yb = MOVES[mv % len(MOVES)]; E = f'(0.5-0.5*cos(PI*min(1,t/{T:.2f})))'; Z = f'({z0}+({z1 - z0:.3f})*{E})'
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
segs, durs, vstart = [], [], []
LOGO = (os.path.join(W, 'logo.png'), LX, LY, None); LOGO_HOOK = (os.path.join(W, 'logo.png'), LX, 1920 - 260, None); WAP = (os.path.join(W, 'wa.png'), 0, 1660, 0.2); TAGO = (os.path.join(W, 'tag.png'), 0, 160, None)
# hook: full-screen photo, big DAY banner, typed hook caption
ty = typed_frames('ty0', lines_en[0], d_hook, min(d_hook - 0.6, vd[0] * 0.85), 50)
segs.append(seg(os.path.join(W, 's0.mp4'), hd_hook, d_hook, [(os.path.join(W, 'banner.png'), 0, 150, None), LOGO_HOOK], (ty[0], 600), 3)); durs.append(d_hook)
# product facts
hh = info_card(os.path.join(W, 'info.png'))
hd_p = None if VID else frame(shot(prod_i), os.path.join(W, 'hd_prod.jpg'))
segs.append(seg(os.path.join(W, 's1.mp4'), hd_p, d_prod, [TAGO, LOGO, (os.path.join(W, 'info.png'), 0, 1650 - hh, 0.8 if VID else 0.25)], None, 1 + N, video=VID)); durs.append(d_prod)
# colours
if ci is not None:
    ty2 = typed_frames('ty2', lines_en[2], d_col, min(d_col - 0.6, vd[2] * 0.85), 50)
    if cshots:
        each = d_col / len(cshots)
        for k, (nm, hx, pi) in enumerate(cshots):
            chip(os.path.join(W, f'chip{k}.png'), k, nm, hx, len(cshots)); hd_c = frame(shot(pi), os.path.join(W, f'hd_c{k}.jpg'))
            # the typed line runs across all colour shots: each shot shows the frames from its own start time
            tdir = os.path.join(W, f'ty2_{k}'); os.makedirs(tdir, exist_ok=True); off = int(k * each * 30)
            fl = sorted(os.listdir(ty2[0]))
            for j in range(int(each * 30) + 2): shutil.copy(os.path.join(ty2[0], fl[min(len(fl) - 1, off + j)]), os.path.join(tdir, f'h_{j:03d}.png'))
            segs.append(seg(os.path.join(W, f's2_{k}.mp4'), hd_c, each + (XF if k < len(cshots) - 1 else 0), [TAGO, LOGO, (os.path.join(W, f'chip{k}.png'), 0, 330, 0.1)], (tdir, 1360), 2 + k + N))
            durs.append(each + (XF if k < len(cshots) - 1 else 0))
    else:
        swatches(os.path.join(W, 'sw.png')); hd_s = frame(shot(sw_i), os.path.join(W, 'hd_sw.jpg'))
        segs.append(seg(os.path.join(W, 's2.mp4'), hd_s, d_col, [TAGO, LOGO, (os.path.join(W, 'sw.png'), 0, 1300, 0.2)], (ty2[0], 330), 2 + N)); durs.append(d_col)
# end card
segs.append(seg(os.path.join(W, 's9.mp4'), os.path.join(W, 'end.png'), d_end, [WAP], None, still=True)); durs.append(d_end)

# join: xfade between scenes (colour shots cut hard into each other, flash-cut style)
ins = sum([['-i', s] for s in segs], []); fc = ''; cur = '0:v'; off = durs[0]; starts = [0.0]
kinds = ['hook', 'prod'] + (['col'] * (len(cshots) if cshots else 1) if ci is not None else []) + ['end']
TR = ['slideleft', 'smoothup', 'wipeleft', 'circleopen', 'slideup', 'smoothleft']
for i in range(1, len(segs)):
    hard = kinds[i] == 'col' and kinds[i - 1] == 'col'
    x_ = 0.08 if hard else XF; tr = 'fadewhite' if hard else ('fade' if kinds[i] == 'end' else TR[(i + N) % len(TR)])
    fc += f'[{cur}][{i}:v]xfade=transition={tr}:duration={x_}:offset={off - x_:.2f}[x{i}];'; cur = f'x{i}'
    starts.append(off - x_); off = off - x_ + durs[i]
total = off
# voice lines start with their scenes
col_start = starts[2] if ci is not None else None
vstarts = [0.15, starts[1] + 0.2] + ([col_start + 0.15] if ci is not None else []) + [starts[-1] + 0.25]
nv = len(lines_hi); VI0 = len(segs)
for i in range(nv): ins += ['-i', os.path.join(W, f'v{i}.mp3')]
credits = json.load(open(os.path.join(ROOT, 'music/credits.json')))
MUS = [m for m in json.load(open(os.path.join(CO, 'music.json'))) if os.path.exists(os.path.join(ROOT, 'music', m))]
mus = os.environ.get('MUSIC') or MUS[(N * 3) % len(MUS)]
ins += ['-stream_loop', '-1', '-i', os.path.join(ROOT, 'music', mus)]; MI = VI0 + nv
for i in range(nv): fc += f'[{VI0 + i}:a]adelay={int(vstarts[i] * 1000)}|{int(vstarts[i] * 1000)},aformat=channel_layouts=stereo[va{i}];'
fc += ''.join(f'[va{i}]' for i in range(nv)) + f'amix=inputs={nv}:duration=longest:normalize=0,volume=1.25,'
fc += 'highpass=f=70,equalizer=f=3000:t=q:w=1.2:g=2.5,acompressor=threshold=0.12:ratio=3:attack=5:release=120,asplit[vo][sc];'  # crisp, clear voice
fc += f'[{MI}:a]volume=0.32,afade=t=in:d=0.2,afade=t=out:st={total - 1.5:.2f}:d=1.5[m0];[m0][sc]sidechaincompress=threshold=0.02:ratio=5:attack=20:release=350[m];'
fc += '[vo][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]'
sh('ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', fc, '-map', f'[{cur}]' if cur != '0:v' else '0:v', '-map', '[a]', '-t', f'{total:.2f}',
   '-c:v', 'libx264', '-preset', 'slow', '-tune', 'film', '-crf', '16', '-maxrate', '9M', '-bufsize', '18M', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
   '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', os.path.join(OUT, 'reel.mp4'))
if os.path.getsize(os.path.join(OUT, 'reel.mp4')) > 19_500_000:
    sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', os.path.join(W, 'small.mp4'))
    shutil.move(os.path.join(W, 'small.mp4'), os.path.join(OUT, 'reel.mp4'))
sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-vf', 'fps=1,scale=360:640,tile=6x5', '-frames:v', '1', os.path.join(OUT, 'frames.jpg'))
for t_ in (1.0, starts[1] + 1.5, (starts[2] + 1.0) if ci is not None else 5, total - 1.0):
    sh('ffmpeg', '-y', '-v', 'error', '-ss', f'{t_:.2f}', '-i', os.path.join(OUT, 'reel.mp4'), '-frames:v', '1', '-q:v', '2', os.path.join(OUT, f'still_{t_:05.1f}.jpg'))
log('Reel', f'{total:.1f}s', round(os.path.getsize(os.path.join(OUT, 'reel.mp4')) / 1e6, 1), 'MB, music', mus, '| scenes', [round(x, 2) for x in durs])

# 7) caption + cover (same cover look every day, so the grid reads as a series)
title = re.sub(r'\s+', ' ', re.sub(r'[^\w\s&\'-]', ' ', name.split('|')[0], flags=re.U)).strip(); title = title.title() if title.isupper() else title
TAGS = {'Saree': '#saree #sareelove', 'Anarkali': '#anarkali #anarkalisuit', 'Gown': '#ethnicgown #partywear', 'Lehenga': '#lehenga #lehengacholi',
        'Hoodie': '#hoodie #streetwear', 'Oversized T-shirt': '#oversizedtshirt #streetwear', 'T-shirt': '#tshirt #casualwear'}.get(kind_en, '#kurtaset #ethnicwear')
cap = '\n'.join([f'Clothing Business Challenge: Day {N}/365 🚀',
                 'Dost, maine challenge liya hai: 1 saal mein ek profitable clothing business banana. Roz ek naya product, roz ek update.' if N <= 7 else 'Roz ek naya product, 1 saal tak. Saath chalo! 🙌', '',
                 f'Aaj ka product: {title}', *([f'🧵 Fabric: {fab_en}'] if fab else []), *([f'✨ {feat[0]}'] if feat else []),
                 *([f'🎨 Colours: ' + ', '.join(c.title() for c in cnames)] if nc else []), *([f'💰 Price: ₹{price}'] if price else []), '',
                 '👇 Comment karo kaunsa colour pasand aaya', f'🔔 Follow karo, kal Day {N + 1}', f'🛍️ Shop: {P["url"]}', f'📲 WhatsApp: {WA}', '🚚 Delivery poore India mein',
                 *(['🤖 Shown on our AI model'] if AI_USED else []), '',
                 ' '.join(['#clothingbusiness', '#365daychallenge', '#businesschallenge', '#smallbusinessindia', '#startupindia', *TAGS.split(), '#alvax']), '', credits.get(mus, '')]).strip()
open(os.path.join(OUT, 'caption.txt'), 'w').write(cap)
try:
    cv_ = Image.open(hd_hook).convert('RGB').resize((1080, 1920), Image.LANCZOS).convert('RGBA')
    cv_.alpha_composite(Image.open(os.path.join(W, 'banner.png')).convert('RGBA'), (0, 250))  # inside the 3:4 grid crop
    cv_.convert('RGB').save(os.path.join(OUT, 'cover.jpg'), quality=90)
except Exception as e:
    log('cover failed, plain cover:', str(e)[:150]); Image.open(hd_hook).convert('RGB').resize((1080, 1920), Image.LANCZOS).save(os.path.join(OUT, 'cover.jpg'), quality=88)
if DRY or not PW: log('DRY run: video made, nothing posted.\n---\n' + cap); sys.exit(0)

# 8) post through the store (same path as the other reels)
cov = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(OUT, 'cover.jpg'), 'rb').read()).decode()
mp4 = open(os.path.join(OUT, 'reel.mp4'), 'rb').read()
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cov, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': TAG + name[:80], 'pid': P['id']})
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
