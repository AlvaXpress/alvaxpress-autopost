# Colour reel (desmon, 13 Dec 2026): ONE alvax.in product that comes in several colours, shown colour by colour.
# The product and its colour names come from the live shop: every product page lists its variants (colour name + hex).
# Each colour is matched to the product photo whose outfit is closest to that colour, the model gets the AlvaX AI face
# (a person who does not exist; the outfit is never touched), and the reel cuts through the colours on an upbeat
# royalty-free track with a short Hindi voice over, the AlvaX corner badge, the WhatsApp number and the logo end card.
# DRY=yes makes the video only (posts nothing). Runs on GitHub alone, free tools only.
import os, sys, json, random, subprocess, urllib.request, io, shutil, asyncio, base64, time, re, html
def sh(*a): subprocess.run(list(a), check=True)
def log(*a): print(*a, flush=True)
sh(sys.executable, '-m', 'pip', 'install', '-q', 'rembg', 'onnxruntime', 'numpy<2', 'pillow', 'edge-tts')
subprocess.run([sys.executable, '-m', 'pip', 'uninstall', '-y', '-q', 'opencv-python-headless', 'opencv-python'])
sh(sys.executable, '-m', 'pip', 'install', '-q', '--force-reinstall', '--no-deps', 'opencv-contrib-python-headless==4.10.0.84')
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import edge_tts, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
FA = os.path.join(ROOT, '.github/fashion'); VR = os.path.join(ROOT, '.github/voicereel')
OUT = 'out'; os.makedirs(OUT, exist_ok=True); W = 'work'; os.makedirs(W, exist_ok=True)
DRY = (os.environ.get('DRY') or '').lower() in ('1', 'yes', 'true')
SITE = (os.environ.get('SITE') or 'https://alvaxpress.store').rstrip('/'); PW = os.environ.get('ADMIN_PASSWORD') or ''
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
WA = '+91 89715 92040'; SHOP = 'https://alvax.in'
DAY = int((time.time() + 19800) // 86400)
_WD = time.gmtime(time.time() + 19800).tm_wday
# Tuesday = "This or That" (desmon 20 Dec: a different format each day): two different products, comment 1 or 2
# Thursday = one look per function (Haldi / Mehendi / Sangeet), Saturday = 3 budget-friendly picks (no price shown)
# desmon 27 Dec 2026: "set one morning as well". SLOT=morning = an 11 am India reel whose type differs from the same day's
# 5 pm one: Mon unroll, Tue guess, Wed This-or-That, Thu flip, Fri studio, Sat Haldi/Mehendi, Sun budget picks (no price).
SLOT = (os.environ.get('SLOT') or '').lower()
if SLOT == 'morning' and not os.environ.get('OPENER'):
    os.environ['OPENER'] = ['unroll', 'guess', 'tot', 'flip', 'studio', 'func', 'budget'][_WD]
MODE = os.environ.get('OPENER') or ({1: 'tot', 3: 'func', 5: 'budget'}.get(_WD, '') if (os.environ.get('FORMAT') or 'loop') == 'loop' else '')
MULTI = {'tot': 2, 'func': 3, 'budget': 3}.get(MODE, 0); TOT = MULTI > 0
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
# desmon, 19 Dec 2026 (goal: 2,000 followers): 2 extra free reels a day, about 1 pm and 5 pm India. GitHub timers fire hours
# late or not at all, so hourly starters run all morning: a run WAITS in the job until the next slot, then posts.
FORCE = (os.environ.get('FORCE') or '').lower() == 'yes'
def _slot_taken():
    """desmon 27 Dec 2026: the realistic reels (untold-india-shorts releases alvaxfacts-<India date>-am-/-pm-<id>) own the
    11 am and 5 pm slots; this reel is only the backup. Never two reels in one slot. Checked before rendering and again before posting."""
    if DRY or FORCE: return
    try:
        _rel = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/AlvaXpress/untold-india-shorts/releases?per_page=40', headers={'User-Agent': 'alvax'}), timeout=30).read())
        _d = time.strftime('%Y%m%d', time.gmtime(time.time() + 19800))
        _a = (f'alvaxfacts-{_d}-am-', f'alvaxreal-{_d}-am-')
        _ok = (lambda t: t.startswith(_a)) if SLOT == 'morning' else (lambda t: (t.startswith(f'alvaxfacts-{_d}-') or t.startswith(f'alvaxreal-{_d}-pm-')) and not t.startswith(_a))
        if any(_ok(r.get('tag_name', '')) for r in _rel): log('A realistic / story reel has this slot today - the colour reel skips.'); sys.exit(0)
    except SystemExit: raise
    except Exception as e: log('release check skipped:', str(e)[:100])
if not DRY and not FORCE:
    # desmon 26 Dec 2026: "change format every day, completely different". The 5 pm slot rotates by India weekday:
    # Mon flip, Tue This-or-That, Wed product story, Thu Haldi/Mehendi/Sangeet, Fri guess the colour, Sat product story,
    # Sun studio. Wed + Sat belong to the product-story reel (untold-india-shorts alvax-facts.yml), so this reel skips them.
    # (28 Dec: the Wed/Sat story crons are off, so the colour reel is the 5 pm backup every day)
    _m = int((time.time() + 19800) % 86400 // 60); SLOTS = [(11 * 60, 12 * 60 + 30)] if SLOT == 'morning' else [(17 * 60, 18 * 60 + 45)]  # 11 am (27 Dec) / 5 pm slot
    if not any(a <= _m < b for a, b in SLOTS):
        nxt = next((a for a, b in SLOTS if _m < a and a - _m <= 330), None)
        if nxt is None: log('Outside the 1 pm / 5 pm India slots - nothing to do.'); sys.exit(0)
        log(f'Waiting {nxt - _m} min for the {nxt // 60}:00 India slot.'); time.sleep((nxt - _m) * 60)
    _slot_taken()
q = (adm({'action': 'socialGet'}).get('q') or []) if PW else []
if not DRY and not FORCE and any((x.get('name') or '').startswith('Colours: ') and x.get('st') in ('posted', 'processing', 'queued') and time.time() * 1000 - (x.get('done') or x.get('at') or 0) < 1.5 * 3600e3 for x in q):
    log('Colour reel already posted for this slot - nothing to do.'); sys.exit(0)
recent = set(x.get('pid') for x in q[-80:] if x.get('pid') and (x.get('name') or '').startswith(('Colours: ', 'Challenge Day ')))

# 1) a product with 3+ colours (from the shop's own variant list), not shown in a colour reel recently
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
                try: _pr = float(off.get('price') or 0)
                except Exception: _pr = 0
                p = {'price': _pr, 'id': slug, 'sku': d.get('sku') or '', 'name': html.unescape(d.get('name') or slug), 'images': imgs, 'desc': html.unescape(d.get('description') or ''), 'url': f'alvax.in/product/{slug}'}
    if not p: return None
    u = t.replace('\\"', '"'); cols = {}
    for m in re.finditer(r'"productId":"([^"]+)","size":"[^"]*","color":"([^"]+)","colorHex":"(#[0-9a-fA-F]{6})"(.{0,400}?)"markedUnavailable":(true|false)', u):
        if m.group(1) == p['sku'] and '"isActive":true' in m.group(4) and m.group(5) == 'false': cols.setdefault(m.group(2).strip(), m.group(3))
    p['colors'] = cols; return p
want = (os.environ.get('PRODUCT') or '').lower().replace(' ', '-')
sm = get(SHOP + '/sitemap.xml')
slugs = list(dict.fromkeys(re.findall(r'<loc>https://alvax\.in/product/([^<]+)</loc>', sm)))
slugs = [x for x in slugs if (want in x if want else not re.search(r'(^|-)(men|mens|boys?|kids?|baby)(-|$)', x))]
rnd = random.Random(DAY * 11 + int(os.environ.get('SEED') or 0)); rnd.shuffle(slugs)
slugs.sort(key=lambda s: s in recent)

def garment_lab(im, face):
    # the outfit's main colour: model cut out, face/skin/hair dropped, biggest colour cluster (in Lab)
    sm_ = im.resize((im.width * 360 // im.height, 360)) if im.height > 360 else im
    k = sm_.height / im.height
    m = np.array(remove(sm_, session=RS, only_mask=True)) > 128
    a = np.array(sm_.convert('RGB')); fx, fy, fw, fh = [int(v * k) for v in face]
    m[:max(0, fy + int(fh * 1.25))] = False  # everything above the chin
    m[fy + int(fh * 4.5):] = False  # torso only (a white bottom must not decide the colour)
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
def dE(a, b):  # OpenCV 8-bit Lab -> CIE scale, then a plain distance with lightness weighted down (photo lighting varies)
    a = np.array([a[0] * 100 / 255, a[1] - 128, a[2] - 128]); b = np.array([b[0] * 100 / 255, b[1] - 128, b[2] - 128])
    return float(np.sqrt(0.5 * (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2))

def face_visible(im, face):  # enough skin inside the face box (a phone held over the face fails this)
    x, y, w, h = [int(v) for v in face]; a = np.array(im.convert('RGB').crop((x, y, x + w, y + h)).resize((48, 48)))
    ycc = cv2.cvtColor(a, cv2.COLOR_RGB2YCrCb); sk = (ycc[..., 1] > 135) & (ycc[..., 1] < 175) & (ycc[..., 2] > 85) & (ycc[..., 2] < 130)
    dark = (a.max(axis=2) < 50).mean()  # a phone in front of the face is a dark block
    return sk.mean() > 0.35 and dark < 0.12
def func_role(g):
    import math as _m
    A, B = float(g[1]) - 128, float(g[2]) - 128; k = _m.hypot(A, B); hdeg = _m.degrees(_m.atan2(B, A)) % 360
    if k < 18: return None
    if 70 <= hdeg <= 105: return 'Haldi'
    if 110 <= hdeg <= 200 and A < -8: return 'Mehendi'
    return None
def hue_ok(a, b):  # 20 Dec: a mint photo was labelled "Beige" (dE 20). Coloured garments must also agree on hue.
    import math as _m
    ca, cb = (float(a[1]) - 128, float(a[2]) - 128), (float(b[1]) - 128, float(b[2]) - 128)
    ka, kb = _m.hypot(*ca), _m.hypot(*cb)
    if ka < 9 or kb < 9: return abs(ka - kb) < 12  # greys/whites/blacks: both must be near neutral
    d = abs(_m.degrees(_m.atan2(ca[1], ca[0]) - _m.atan2(cb[1], cb[0]))) % 360
    return min(d, 360 - d) <= 30

P = None; picks = []
for slug in slugs[:400]:
    try: p = product(slug)
    except Exception as e: log('skip', slug, str(e)[:80]); continue
    if not p or len(p['colors']) < 2 or len(p['images']) < 2: continue
    log('Candidate:', p['name'], '|', ', '.join(p['colors']), '|', len(p['images']), 'photos')
    cands = []
    for i, u in enumerate([x for x in p['images'][:20] if str(x).startswith('https://')]):
        try:
            im = Image.open(io.BytesIO(get(u, True))).convert('RGB')
            if min(im.size) < 700: continue
            fn = os.path.join(W, f'src{i}.jpg'); im.save(fn, quality=97)
            fs = faceblur.faces(cv2.imread(fn))
            if len(fs) != 1: continue  # one model only (no collages / two-up photos)
            face = fs[0]
            if face[3] > 0.2 * im.height or face[1] > 0.35 * im.height: continue  # a head-and-shoulders crop or a face too low
            if not full_body(im, face): continue  # whole model, no collages (19 Dec sample had a 2-up photo)
            g = garment_lab(im, face)
            if g is not None: cands.append((fn, face, g, im.size))
        except Exception as e: log('photo skip', str(e)[:100])
    # each colour gets the closest photo (each photo used once), only when it is a real match
    # clear matches only (same rule as the challenge reel): close, and clearly closer than to any other colour
    pairs = []
    for ci, c in enumerate(cands):
        ds = sorted((dE(c[2], hex_lab(hx)), nm) for nm, hx in p['colors'].items())
        if ds[0][0] <= 20 and (len(ds) == 1 or ds[1][0] - ds[0][0] >= 8) and hue_ok(c[2], hex_lab(p['colors'][ds[0][1]])): pairs.append((ds[0][0], ci, ds[0][1]))
    pairs.sort()
    used_c, used_n, got = set(), set(), []
    for d, ci, nm in pairs:
        if d > 38 or ci in used_c or nm in used_n: continue
        used_c.add(ci); used_n.add(nm); got.append((nm, p['colors'][nm], cands[ci], round(d, 1)))
    log('Matched:', [(g[0], g[3], os.path.basename(g[2][0])) for g in got])
    if len(got) >= 2:
        order = list(p['colors']); got.sort(key=lambda g: order.index(g[0])); P, picks = p, got[:6]; break
if not P: log('no product with 2+ matching colour photos - nothing posted'); sys.exit(0)
P2 = None; MORE = []
if TOT:
    KINDS = ['anarkali', 'gown', 'lehenga', 'saree', 'kurta set', 'kurti set', 'kurta', 'kurti', 'suit', 'co-ord', 'dress', 'top']
    kof = lambda n: next((k for k in KINDS if k in n.lower()), 'outfit')
    k1 = kof(P['name']); NEED = MULTI if MODE == 'budget' else MULTI - 1  # budget: 3 new products (the colour pick may not be budget)
    for slug in slugs[slugs.index(P['id']) + 1:][:(400 if MODE == 'func' else 250)]:
        if len(MORE) >= NEED: break
        try: p2 = product(slug)
        except Exception: continue
        if not p2 or p2['id'] in recent: continue
        if MODE == 'tot' and kof(p2['name']) != k1: continue  # same kind, fair vote
        if MODE == 'budget' and not (0 < p2['price'] <= 1999): continue
        for i, u in enumerate([x for x in p2['images'][:8] if str(x).startswith('https://')]):
            try:
                im = Image.open(io.BytesIO(get(u, True))).convert('RGB')
                if min(im.size) < 700: continue
                fn = os.path.join(W, f'more{len(MORE)}_{i}.jpg'); im.save(fn, quality=97); fs = faceblur.faces(cv2.imread(fn))
                if len(fs) != 1 or fs[0][3] > 0.2 * im.height or fs[0][1] > 0.35 * im.height or not full_body(im, fs[0]): continue
                if not face_visible(im, fs[0]): continue  # mirror selfie with the phone over the face
                if MODE == 'func':  # Haldi = yellow, Mehendi = green (the colours people actually wear); Sangeet = the first product
                    g_ = garment_lab(im, fs[0]); role = func_role(g_) if g_ is not None else None
                    if role is None or any(m[2] == role for m in MORE): continue
                    MORE.append((p2, fn, role)); break
                MORE.append((p2, fn, None)); break
            except Exception as e: log('photo skip', str(e)[:80])
    if len(MORE) < NEED: log(MODE, ': not enough products, normal colour reel instead'); TOT = False; MODE = ''
    else: P2 = MORE[0]; log('Multi', MODE, ':', P['name'], '|', ' | '.join(m[0]['name'] for m in MORE))
name = P['name']; low = name.lower(); N = len(picks)
kind = next((k for k in ['anarkali', 'gown', 'lehenga', 'saree', 'kurta set', 'kurti set', 'kurta', 'kurti', 'suit', 'co-ord', 'dress', 'top'] if k in low), 'outfit')
log('Product:', name, '| colours:', [g[0] for g in picks])

# 2) the shop's own photos exactly as they are (desmon 16 Dec 2026: never change the face)
shots = [(nm, hx, c[0]) for (nm, hx, c, d) in picks]
if TOT:
    if MODE == 'func':  # order Haldi, Mehendi, Sangeet (the first product is the Sangeet look)
        MORE.sort(key=lambda m: ['Haldi', 'Mehendi'].index(m[2]))
        shots = [('Haldi', '#f2c200', MORE[0][1]), ('Mehendi', '#2e7d32', MORE[1][1]), ('Sangeet', shots[0][1], shots[0][2])]
        LBL = ['Haldi', 'Mehendi', 'Sangeet']
    else:
        LBL = [f'Look {i + 1}' for i in range(MULTI)]
        if MODE == 'budget': shots = [(LBL[i], '#ffffff', m[1]) for i, m in enumerate(MORE)]
        else: shots = [(LBL[0], shots[0][1], shots[0][2])] + [(LBL[i + 1], '#ffffff', m[1]) for i, m in enumerate(MORE)]
if len(shots) < 2: log('fewer than 2 colours left - nothing posted'); sys.exit(0)
N = len(shots)

# 3) HD frames: Real-ESRGAN (free, BSD-3, CPU) when the photo is small; photo fitted to the width, blurred copy behind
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
HW, HH = 1620, 2880  # frames are made at 1.5x and scaled down while the camera moves, so every frame stays sharp
def frame(src, dst):
    im = Image.open(src).convert('RGB')
    if im.width < HW: im = Image.fromarray(cv2.cvtColor(esr(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR), HW), cv2.COLOR_BGR2RGB))
    s = min(HW / im.width, (HH - 300) / im.height); fg = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    bs = max(HW / im.width, HH / im.height); bg = im.resize((round(im.width * bs) + 2, round(im.height * bs) + 2), Image.LANCZOS)
    bg = bg.crop(((bg.width - HW) // 2, (bg.height - HH) // 2, (bg.width - HW) // 2 + HW, (bg.height - HH) // 2 + HH)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new('RGB', bg.size, (20, 16, 18)), 0.35)
    y = max(150, (HH - fg.height) // 2 - 120)
    bg.paste(fg, ((HW - fg.width) // 2, y)); bg.save(dst, quality=97)
for k, (nm, hx, src) in enumerate(shots): frame(src, os.path.join(W, f'hd{k}.jpg'))
log('HD frames ready')

# 4) words: Hindi voice over, colour labels, hook
FD = os.path.join(FA, 'fonts'); FB = os.path.join(FD, 'Poppins-SemiBold.ttf'); FM = os.path.join(FD, 'Poppins-Medium.ttf'); FS = os.path.join(FD, 'DMSerifDisplay-Italic.ttf')
NUMH = ['', 'ek', 'do', 'teen', 'chaar', 'paanch', 'chhe']
names = [s[0] for s in shots]
say = (f'Ek {kind}, {NUMH[N]} khoobsurat colours. ' + ', '.join(names) + '. Aapka favourite kaunsa hai? Comment mein number likhiye. '
       'Order ke liye WhatsApp kijiye. Shop with us, alvax dot in.')
asyncio.run(edge_tts.Communicate(say, 'hi-IN-SwaraNeural', rate='+2%', pitch='+6Hz').save(os.path.join(W, 'voice.mp3')))
def dur(f): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
vd = dur(os.path.join(W, 'voice.mp3'))
HOOKS = [f'1 {kind}, {N} colours. Which one is yours?', f'Same {kind}, {N} different vibes', f'Pick your colour: 1 to {N}', f'{N} colours. Only 1 favourite?']
hook = HOOKS[DAY % len(HOOKS)]
def card(path, text, size=60, maxw=780, x=44):
    ft = ImageFont.truetype(FB, size); img = Image.new('RGBA', (1080, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(img); lines = ['']
    for w_ in text.split():
        if d.textlength((lines[-1] + ' ' + w_).strip(), font=ft) > maxw: lines.append(w_)
        else: lines[-1] = (lines[-1] + ' ' + w_).strip()
    lw = max(d.textlength(l, font=ft) for l in lines); lh = int(size * 1.3); hgt = lh * len(lines) + 40
    d.rounded_rectangle((x, 0, x + lw + 56, hgt), radius=26, fill=(15, 12, 14, 180))
    for i, l in enumerate(lines): d.text((x + 28, 20 + lh * i), l, font=ft, fill='white')
    img.crop((0, 0, 1080, hgt + 4)).save(path)
# desmon, 13 Dec 2026: the opening caption types itself out (running text) and every word has its own bright colour
PAL = [(255, 214, 120), (255, 105, 180), (95, 225, 255), (180, 255, 120), (255, 160, 80), (200, 160, 255)]
def typed_hook(text, size=66, maxw=800, x=44, frames=84, cps=32):
    ft = ImageFont.truetype(FB, size); d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8))); lines = [[]]
    for w_ in text.split():
        if d0.textlength(' '.join(lines[-1] + [w_]), font=ft) > maxw and lines[-1]: lines.append([w_])
        else: lines[-1].append(w_)
    lw = max(d0.textlength(' '.join(l), font=ft) for l in lines); lh = int(size * 1.32); hgt = lh * len(lines) + 44
    words = [(li, wi, w_) for li, l in enumerate(lines) for wi, w_ in enumerate(l)]; total_c = len(text)
    hd = os.path.join(W, 'hook'); os.makedirs(hd, exist_ok=True)
    for f in range(frames):
        shown = int(f * cps / 30); img = Image.new('RGBA', (1080, hgt + 6), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.rounded_rectangle((x, 0, x + lw + 60, hgt), radius=28, fill=(12, 10, 14, 190))
        c = 0; cur = None
        for k, (li, wi, w_) in enumerate(words):
            px = x + 30 + d.textlength(' '.join(lines[li][:wi]) + (' ' if wi else ''), font=ft); py = 22 + lh * li
            part = w_[:max(0, shown - c)]; c += len(w_) + 1
            if part: d.text((px, py), part, font=ft, fill=PAL[k % len(PAL)], stroke_width=3, stroke_fill=(0, 0, 0)); cur = (px + d.textlength(part, font=ft), py)
        if shown < total_c and cur and (f // 4) % 2 == 0: d.rectangle((cur[0] + 4, cur[1] + 8, cur[0] + 10, cur[1] + size + 4), fill='white')
        img.save(os.path.join(hd, f'h_{f:03d}.png'))
typed_hook(re.sub(r'[^\w\s,.!?:\'&-]', '', hook, flags=re.U).strip())
def label(path, k, nm, hx):
    # colour chip: a round swatch in the shop's own colour + the colour name + "2/5"
    ft = ImageFont.truetype(FB, 62); fs_ = ImageFont.truetype(FM, 40); img = Image.new('RGBA', (1080, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    t = nm.title(); n_ = f'{k + 1}/{N}'; tw = d.textlength(t, font=ft) + d.textlength(n_, font=fs_) + 40
    x1 = int((1080 - tw - 140) / 2); d.rounded_rectangle((x1, 10, x1 + int(tw) + 140, 130), radius=60, fill=(255, 255, 255, 240))
    d.ellipse((x1 + 22, 28, x1 + 106, 112), fill=hx, outline=(30, 30, 30), width=3)
    d.text((x1 + 126, 70), t, font=ft, fill=(20, 20, 20), anchor='lm')
    d.text((x1 + 126 + d.textlength(t, font=ft) + 24, 74), n_, font=fs_, fill=(120, 120, 120), anchor='lm'); img.save(path)
for k, (nm, hx, _) in enumerate(shots): label(os.path.join(W, f'lab{k}.png'), k, nm, hx)
def wa_pill(path):
    img = Image.new('RGBA', (1080, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(img); ft = ImageFont.truetype(FB, 50)
    t2 = d.textlength(WA, font=ft); x1 = int((1080 - t2 - 124) / 2)
    d.rounded_rectangle((x1, 15, x1 + int(t2) + 124, 115), radius=50, fill=(255, 255, 255, 242))
    ic = Image.open(os.path.join(FA, 'whatsapp-logo.png')).convert('RGBA').resize((74, 74), Image.LANCZOS); img.alpha_composite(ic, (x1 + 20, 28))
    d.text((x1 + 108, 65), WA, font=ft, fill=(20, 20, 20, 255), anchor='lm'); img.save(path)
wa_pill(os.path.join(W, 'wa.png'))
def logo_mark(path, size=184):
    b = Image.open(os.path.join(FA, 'alvax-logo-badge.png')).convert('RGBA').resize((size, size), Image.LANCZOS)
    pad = 24; img = Image.new('RGBA', (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    sh_ = Image.new('L', img.size, 0); ImageDraw.Draw(sh_).ellipse((pad, pad + 6, pad + size, pad + size + 6), fill=110)
    img.paste((0, 0, 0, 255), (0, 0), sh_.filter(ImageFilter.GaussianBlur(9))); img.alpha_composite(b, (pad, pad)); img.save(path); return pad
LPAD = logo_mark(os.path.join(W, 'logo.png')); LX, LY = 1080 - 184 - 40 - LPAD, 200 - LPAD
# the "pick one" grid: every colour side by side with its number
cols_ = 2 if N <= 4 else 3; rows_ = (N + cols_ - 1) // cols_; tw_, th_ = 1080 // cols_, 1160 // rows_  # tiles end above the WhatsApp pill
grid = Image.new('RGB', (1080, 1920), (24, 18, 22)); gd = ImageDraw.Draw(grid)
gd.text((540, 300), 'Which colour is yours?', font=ImageFont.truetype(FS, 84), fill='white', anchor='mm')
gd.text((540, 395), f'Comment 1 to {N}', font=ImageFont.truetype(FB, 54), fill=(255, 214, 120), anchor='mm')
for k, (nm, hx, src) in enumerate(shots):
    im = Image.open(src).convert('RGB'); s = max(tw_ / im.width, th_ / im.height); im = im.resize((round(im.width * s) + 1, round(im.height * s) + 1), Image.LANCZOS)
    im = im.crop(((im.width - tw_) // 2, int((im.height - th_) * 0.25), (im.width - tw_) // 2 + tw_ - 8, int((im.height - th_) * 0.25) + th_ - 8))
    r_, c_ = divmod(k, cols_); x = c_ * tw_ + 4 + (1080 - cols_ * tw_) // 2; y = 470 + r_ * th_
    if r_ == rows_ - 1 and N % cols_: x += (cols_ - N % cols_) * tw_ // 2  # centre a short last row
    grid.paste(im, (x, y)); gd.ellipse((x + 14, y + 14, x + 94, y + 94), fill=(255, 255, 255)); gd.text((x + 54, y + 54), str(k + 1), font=ImageFont.truetype(FB, 50), fill=(20, 20, 20), anchor='mm')
    gd.rounded_rectangle((x + 14, y + th_ - 70, x + 14 + gd.textlength(nm.title(), font=ImageFont.truetype(FM, 36)) + 30, y + th_ - 22), radius=22, fill=(255, 255, 255))
    gd.text((x + 29, y + th_ - 46), nm.title(), font=ImageFont.truetype(FM, 36), fill=(20, 20, 20), anchor='lm')
grid.save(os.path.join(W, 'grid.png'))
end = Image.open(os.path.join(W, 'hd0.jpg')).convert('RGB').resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(22))
end = Image.blend(end, Image.new('RGB', end.size, (25, 18, 22)), 0.45); d = ImageDraw.Draw(end)
lg = Image.open(os.path.join(FA, 'alvax-logo-clean.png')).convert('RGBA'); lg = lg.resize((560, round(lg.height * 560 / lg.width)), Image.LANCZOS)
end.paste(lg, ((1080 - lg.width) // 2, 250), lg)
d.text((540, 930), 'Shop with us', font=ImageFont.truetype(FS, 112), fill='white', anchor='mm')
d.text((540, 1065), 'alvax.in', font=ImageFont.truetype(FB, 150), fill=(255, 214, 120), anchor='mm')
d.line((380, 1175, 700, 1175), fill=(255, 214, 120), width=4)
d.text((540, 1240), f'{N} colours available', font=ImageFont.truetype(FM, 50), fill='white', anchor='mm')
d.text((540, 1340), 'Follow @alvax.in', font=ImageFont.truetype(FB, 58), fill=(255, 214, 120), anchor='mm')
end.save(os.path.join(W, 'end.png'))

STYLE = (os.environ.get('STYLE') or 'edit').lower()
if STYLE == 'edit':  # desmon's 13 Dec references (CapCut-style editing), drawn frame by frame in edit.py
    sys.path.insert(0, HERE); import edit
    # a different look every day, rotating through desmon's 12 references (intro x cut style)
    LOOKS = ['grid', 'bigword', 'kinetic', 'bw', 'collage']; CUTS = ['orbit', 'zoom', 'splash', 'glitch', 'leak']
    LOOK = os.environ.get('LOOK') or LOOKS[DAY % len(LOOKS)]; CUT = os.environ.get('CUT') or CUTS[(DAY // len(LOOKS) + DAY) % len(CUTS)]
    # voice over on 2 reels a week (Wed + Sun India), music only on the other days, like the references (desmon, 13 Dec 2026)
    WDAY = time.gmtime(time.time() + 19800).tm_wday
    VOICE = (os.environ.get('VOICE') or ('yes' if WDAY in (2, 6) else 'no')).lower() == 'yes'
    LOOP = (os.environ.get('FORMAT') or 'loop').lower() == 'loop'  # 20 Dec: avg watch 2.2 s on the 16 s version -> short loop by default
    if LOOP: VOICE = False
    # desmon 20 Dec: "same format every day, people don't like it" -> weekly rotation (India weekday). Multi-product days
    # (Tue this-or-that, Thu functions, Sat budget picks) fall back to these openers until those formats are built.
    OPENER = os.environ.get('OPENER') or ['flip', 'guess', 'unroll', 'flip', 'guess', 'unroll', 'studio'][WDAY]
    # Mosseri: sends per reach is the top signal for reaching non-followers -> every other day the line asks for a send.
    # Dec-Feb is wedding season in India, so half the hooks are shaadi hooks.
    LOOP_HOOKS = [('KAUNSA COLOUR AAPKA?', 'Comment 1 se {N}'), ('SHAADI KE LIYE KAUNSA?', 'Bestie ko bhejo, woh choose kare'),
                  ('SIRF 1 CHUNNA HAI!', 'Comment 1 se {N}'), ('WEDDING SEASON LOOK?', 'Us friend ko send karo jise chahiye'),
                  ('MUMMY KAUNSA LENGI?', 'Mummy ko bhejo, poochho')]
    if MODE == 'func': OPENER = 'tot'; LOOP_HOOKS = [('HALDI, MEHENDI, SANGEET?', 'Kaunsa kis function ke liye? Comment'), ('1 SHAADI, 3 FUNCTIONS', 'Bestie ko bhejo, plan karo')]
    elif MODE == 'budget': OPENER = 'tot'; LOOP_HOOKS = [('BUDGET MEIN SHAADI LOOK!', 'Comment 1, 2 ya 3'), ('3 LOOKS, BUDGET FRIENDLY', 'Kaunsa lena hai? Comment')]
    elif TOT: OPENER = 'tot'; LOOP_HOOKS = [('THIS OR THAT?', 'Comment 1 ya 2'), ('1 YA 2? SIRF EK!', 'Comment karo'), ('SHAADI KE LIYE: 1 YA 2?', 'Bestie ko bhejo, vote karo')]
    if OPENER == 'guess': LOOP_HOOKS = [('GUESS THE COLOUR?', 'Comment karo, phir dekho'), ('KAUNSA COLOUR HAI?', 'Pehle guess karo')]
    log('Look', LOOK, '| cuts', CUT, '| voice', VOICE)
    ph = []
    for k, (nm, hx, src) in enumerate(shots):
        im = Image.open(src).convert('RGB')
        if im.width < 1440: im = Image.fromarray(cv2.cvtColor(esr(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR), 1440), cv2.COLOR_BGR2RGB))
        ph.append(im)
    if OPENER == 'studio':  # desmon's 21 Dec reference reel: studio cut-out, glowing silhouette, kinetic type
        import studio
        cuts = []
        for im in ph:
            c_ = remove(im, session=RS); bb = c_.getbbox(); cuts.append(c_.crop(bb) if bb else c_)
        SW_ = [(['Shaadi', 'season', 'ka'], 'SHOWSTOPPER'), (['Ye', 'look', 'hai'], 'PERFECT'), (['Aapka', 'next', 'favourite'], kind.split()[0].upper()),
               (['Wedding', 'guest', 'look'], 'SORTED'), (['Sirf', 'ek', 'chunna'], f'{N} COLOURS')][DAY % 5]
        T = studio.render(os.path.join(W, 'edit.mp4'), cuts, [s_[0] for s_ in shots], [s_[1] for s_ in shots], (FB, FM), SW_[0], SW_[1])
    else:
      T = edit.render(os.path.join(W, 'edit.mp4'), ph, [s_[0] for s_ in shots], [s_[1] for s_ in shots], kind, (FB, FM, FS, os.path.join(FD, 'DMSerifDisplay-Regular.ttf')),
                      Image.open(os.path.join(W, 'end.png')).convert('RGB'), Image.open(os.path.join(W, 'logo.png')).convert('RGBA'), (LX, LY),
                      Image.open(os.path.join(W, 'wa.png')).convert('RGBA'), colour_seconds=1.45, min_total=0, look=LOOK, cut=CUT, loop=LOOP,
                      hook=LOOP_HOOKS[DAY % len(LOOP_HOOKS)][0], sub=LOOP_HOOKS[DAY % len(LOOP_HOOKS)][1].replace('{N}', str(N)),
                      opener=OPENER)
    credits = json.load(open(os.path.join(ROOT, 'music/credits.json')))
    MUS = [m for m in json.load(open(os.path.join(HERE, 'music.json'))) if os.path.exists(os.path.join(ROOT, 'music', m))]
    VOC = [m for m in (json.load(open(os.path.join(ROOT, 'music/vocals.json'))) if os.path.exists(os.path.join(ROOT, 'music/vocals.json')) else []) if os.path.exists(os.path.join(ROOT, 'music', m))]
    if LOOP and VOC: MUS = VOC  # desmon 20 Dec: sung songs (CC BY vocals) instead of instrumentals
    mus = os.environ.get('MUSIC') or MUS[DAY % len(MUS)]
    AF = (f'[1:a]adelay=100|100,volume=1.15,asplit[vo][sc];[2:a]volume=0.45,afade=t=in:d=0.2,afade=t=out:st={T - 1.5:.2f}:d=1.5[m0];[m0][sc]sidechaincompress=threshold=0.02:ratio=4:attack=30:release=400[m];[vo][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]' if VOICE else
          f'[2:a]volume=0.9,afade=t=in:d={0.02 if LOOP else 0.2},afade=t=out:st={T - (0.25 if LOOP else 1.5):.2f}:d={0.25 if LOOP else 1.5},alimiter=limit=0.95[a]')
    sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(W, 'edit.mp4'), '-i', os.path.join(W, 'voice.mp3'), '-stream_loop', '-1', '-i', os.path.join(ROOT, 'music', mus), '-filter_complex', AF,
       '-map', '0:v', '-map', '[a]', '-t', f'{T:.2f}', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p',
       '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', os.path.join(OUT, 'reel.mp4'))
    if os.path.getsize(os.path.join(OUT, 'reel.mp4')) > 19_500_000:
        sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', os.path.join(W, 'small.mp4'))
        shutil.move(os.path.join(W, 'small.mp4'), os.path.join(OUT, 'reel.mp4'))
    sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-vf', 'fps=2,scale=270:480,tile=10x3', '-frames:v', '1', os.path.join(OUT, 'frames.jpg'))
    log('Reel (edit style)', f'{T:.1f}s', round(os.path.getsize(os.path.join(OUT, 'reel.mp4')) / 1e6, 1), 'MB, music', mus)
else:
    # 5) timing: the first colour holds while the hook is read, then quick cuts through the colours, the grid, the end card;
    # stretched a little if the voice is longer
    GRID, END, XF = 2.6, 2.8, 0.3
    first = 3.0; each = max(1.5, min(2.4, (vd + 0.8 - first - GRID - END + XF * (N + 1)) / max(1, N - 1)))
    durs = [first] + [each] * (N - 1) + [GRID, END]
    total0 = sum(durs) + 1
    ins, fc = [], ''
    MOVES = [(1.00, 1.07, 0.5, 0.5, 0.30, 0.38), (1.08, 1.00, 0.5, 0.5, 0.45, 0.35), (1.05, 1.05, 0.40, 0.60, 0.40, 0.40), (1.04, 1.10, 0.5, 0.5, 0.55, 0.45)]
    for k in range(N):
        T = durs[k]; ins += ['-loop', '1', '-framerate', '30', '-t', f'{T:.2f}', '-i', os.path.join(W, f'hd{k}.jpg')]
        z0, z1, xa, xb, ya, yb = MOVES[(k + DAY) % len(MOVES)]
        E = f'(0.5-0.5*cos(PI*min(1,t/{T:.2f})))'; Z = f'({z0}+({z1 - z0:.3f})*{E})'
        fc += (f"[{k}:v]fps=30,setpts=PTS-STARTPTS,scale=w='2*trunc(540*{Z})':h='2*trunc(960*{Z})':eval=frame:flags=lanczos,"
               f"crop=1080:1920:x='(iw-1080)*({xa}+({xb - xa:.3f})*{E})':y='(ih-1920)*({ya}+({yb - ya:.3f})*{E})',setsar=1,format=yuv420p[p{k}];")
    ins += ['-loop', '1', '-framerate', '30', '-t', f'{GRID:.2f}', '-i', os.path.join(W, 'grid.png'), '-loop', '1', '-framerate', '30', '-t', f'{END:.2f}', '-i', os.path.join(W, 'end.png')]
    fc += f'[{N}:v]fps=30,setsar=1,format=yuv420p[p{N}];[{N + 1}:v]fps=30,setsar=1,format=yuv420p[p{N + 1}];'
    # overlays per colour shot: label chip (pops in), corner logo; hook over the first shot
    o = N + 2; lab_in = []
    for k in range(N): ins += ['-loop', '1', '-t', f'{durs[k]:.2f}', '-i', os.path.join(W, f'lab{k}.png')]; lab_in.append(o + k)
    o += N; ins += ['-framerate', '30', '-i', os.path.join(W, 'hook', 'h_%03d.png'), '-loop', '1', '-t', f'{total0:.2f}', '-i', os.path.join(W, 'logo.png'), '-i', os.path.join(W, 'wa.png')]
    HKI, LGI, WAI = o, o + 1, o + 2
    fc += f'[{LGI}:v]format=rgba,split={N}' + ''.join(f'[lg{k}]' for k in range(N)) + ';'
    for k in range(N):
        fc += f'[{lab_in[k]}:v]format=rgba,fade=t=in:st=0.1:d=0.25:alpha=1[l{k}];[p{k}][l{k}]overlay=0:1480:format=auto[q{k}];[q{k}][lg{k}]overlay={LX}:{LY}:format=auto,format=yuv420p[r{k}];'
    fc += f'[{HKI}:v]format=rgba,fade=t=out:st=2.4:d=0.4:alpha=1[hk];[r0][hk]overlay=0:430:eof_action=pass:format=auto,format=yuv420p[r0h];'
    seq = ['r0h'] + [f'r{k}' for k in range(1, N)] + [f'p{N}', f'p{N + 1}']
    TR = ['slideleft', 'smoothleft', 'slideup', 'wipeleft', 'circleopen', 'smoothup']
    cur, off = seq[0], durs[0] - XF
    for i in range(1, len(seq)):
        tr = 'fade' if i == len(seq) - 1 else TR[(i + DAY) % len(TR)]
        fc += f'[{cur}][{seq[i]}]xfade=transition={tr}:duration={XF}:offset={off:.2f}[x{i}];'; cur = f'x{i}'; off += durs[i] - XF
    total = off + XF
    fc += f'[{cur}][{WAI}:v]overlay=0:1660:format=auto,cas=0.4,format=yuv420p[v];'
    credits = json.load(open(os.path.join(ROOT, 'music/credits.json')))
    MUS = [m for m in json.load(open(os.path.join(HERE, 'music.json'))) if os.path.exists(os.path.join(ROOT, 'music', m))]
    VOC = [m for m in (json.load(open(os.path.join(ROOT, 'music/vocals.json'))) if os.path.exists(os.path.join(ROOT, 'music/vocals.json')) else []) if os.path.exists(os.path.join(ROOT, 'music', m))]
    if LOOP and VOC: MUS = VOC  # desmon 20 Dec: sung songs (CC BY vocals) instead of instrumentals
    mus = os.environ.get('MUSIC') or MUS[DAY % len(MUS)]
    ins += ['-i', os.path.join(W, 'voice.mp3'), '-stream_loop', '-1', '-i', os.path.join(ROOT, 'music', mus)]
    VI, MI = WAI + 1, WAI + 2
    fc += (f'[{VI}:a]adelay=500|500,volume=1.15,asplit[vo][sc];[{MI}:a]volume=0.42,afade=t=in:d=0.3,afade=t=out:st={total - 1.5:.2f}:d=1.5[m0];'
           f'[m0][sc]sidechaincompress=threshold=0.02:ratio=4:attack=30:release=400[m];[vo][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]')
    sh('ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-t', f'{total:.2f}', '-c:v', 'libx264', '-preset', 'slow', '-tune', 'film',
       '-crf', '15', '-maxrate', '9M', '-bufsize', '18M', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
       '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', os.path.join(OUT, 'reel.mp4'))
    if os.path.getsize(os.path.join(OUT, 'reel.mp4')) > 19_500_000:
        sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', os.path.join(W, 'small.mp4'))
        shutil.move(os.path.join(W, 'small.mp4'), os.path.join(OUT, 'reel.mp4'))
    log('Reel', f'{total:.1f}s', round(os.path.getsize(os.path.join(OUT, 'reel.mp4')) / 1e6, 1), 'MB, music', mus)
    # contact sheet for review
    sheet = Image.new('RGB', (360 * (N + 2), 640), 'white')
    for i, f in enumerate([os.path.join(W, f'hd{k}.jpg') for k in range(N)] + [os.path.join(W, 'grid.png'), os.path.join(W, 'end.png')]): sheet.paste(Image.open(f).convert('RGB').resize((360, 640), Image.LANCZOS), (360 * i, 0))
    sheet.save(os.path.join(OUT, 'frames.jpg'), quality=88)

# 6) caption
TAGS = {'saree': '#saree #sareelove #partywearsaree', 'anarkali': '#anarkali #anarkalisuit #ethnicgown', 'gown': '#ethnicgown #partywear #indowestern',
        'lehenga': '#lehenga #lehengacholi #weddingguestoutfit'}.get(kind.split()[0], '#kurtaset #kurti #ethnicwear')
title = re.sub(r'\s+', ' ', re.sub(r'[^\w\s&\'-]', ' ', name.split('|')[0], flags=re.U)).strip(); title = title.title() if title.isupper() else title
cap = '\n'.join([f'{title} in {N} colours', hook, '', *[f'{k + 1}. {s[0].title()}' for k, s in enumerate(shots)], '',
                 f'👇 Comment your colour number (1 to {N})', '💌 Send this to the friend who would pick a different one', f'🛍️ Shop: {P["url"]}', f'📲 WhatsApp: {WA}', '🚚 Delivery all over India', '📸 Follow @alvax.in for a new look every day', '',
                 ' '.join(TAGS.split() + ['#colouroptions', '#alvax']), '', credits.get(mus, '')]).strip()
if TOT:
    _t = lambda n: re.sub(r'\s+', ' ', re.sub(r'[^\w\s&\'-]', ' ', n.split('|')[0], flags=re.U)).strip()
    items = ([(m[0], _t(m[0]['name'])) for m in MORE] + ([(P, title)] if MODE == 'func' else [])) if MODE in ('func', 'budget') else ([(P, title)] + [(m[0], _t(m[0]['name'])) for m in MORE])
    head = {'tot': 'This or That? 1 ya 2 👇', 'func': 'Haldi, Mehendi, Sangeet: 3 looks for 1 shaadi 💛💚💗', 'budget': 'Budget-friendly wedding season picks ✨ 1, 2 ya 3?'}[MODE]
    lines = []
    for i, (pp, tt) in enumerate(items): lines += [f'{i + 1}. {(LBL[i] + ": ") if MODE == "func" else ""}{tt}', f'   🛍️ {pp["url"]}']
    cap = '\n'.join([head, '', *lines, '', f'👇 Comment {" or ".join(str(i + 1) for i in range(len(items)))}', '💌 Send this to your bestie and see if she agrees', f'📲 WhatsApp: {WA}', '🚚 Delivery all over India', '📸 Follow @alvax.in for a new look every day', '',
                     ' '.join(TAGS.split()[:3] + [{'tot': '#thisorthat', 'func': '#haldioutfit', 'budget': '#budgetshopping'}[MODE], '#alvax']), '', credits.get(mus, '')]).strip()
open(os.path.join(OUT, 'caption.txt'), 'w').write(cap)
# cover (reels-growth thread, 13 Dec 2026): curved gold line + bold headline above her head, grid-safe
try:
    sys.path.insert(0, FA); sys.path.insert(0, HERE); import cover as _cv, edit as _ed
    _p = Image.open(shots[0][2]).convert('RGB'); _bg = _ed.cover(_p, 1080, 1920).filter(ImageFilter.GaussianBlur(30))
    _s = min(1080 / _p.width, 1440 / _p.height); _fg = _p.resize((round(_p.width * _s), round(_p.height * _s)), Image.LANCZOS)
    _bg.paste(_fg, ((1080 - _fg.width) // 2, 1920 - _fg.height)); _bg.save(os.path.join(W, 'cover_src.jpg'), quality=95)  # her head sits below the text
    _cv.make_cover(os.path.join(W, 'cover_src.jpg'), os.path.join(OUT, 'cover.jpg'), f'new in · {N} colours', f'{N} colours, 1 {kind}' if len(kind) < 12 else f'{N} colours')
except Exception as e:
    log('cover maker failed, plain cover:', str(e)[:150])
    Image.open(os.path.join(W, 'hd0.jpg')).convert('RGB').resize((1080, 1920), Image.LANCZOS).save(os.path.join(OUT, 'cover.jpg'), quality=85)
if DRY or not PW: log('DRY run: video made, nothing posted.\n---\n' + cap); sys.exit(0)

# 7) post through the store (same path as the other reels)
cover = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(OUT, 'cover.jpg'), 'rb').read()).decode()
mp4 = open(os.path.join(OUT, 'reel.mp4'), 'rb').read()
_slot_taken()  # check again just before posting (the realistic reel may have arrived while this one rendered)
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cover, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': 'Colours: ' + name[:80], 'pid': P['id'], 'fc': ({'tot': '1 ya 2? Comment karo 👇', 'func': 'Aap kis function mein kya pehnoge? Comment karo 👇', 'budget': '1, 2 ya 3? Kaunsa lena hai? Comment karo 👇'}.get(MODE) if TOT else f'Kaunsa colour aapka hai? 1 se {N} tak number comment karo 👇')})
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
