# Daily AlvaXpress fashion reel (owner-approved style, 12 Dec 2026):
# the AlvaXpress woman model (AI face, a person who does not exist) wears a REAL store product in our studio room,
# gentle showcase movement, AI-upscaled full HD 9:16, sweet Hindi voice ending with "visit alvax.in",
# WhatsApp icon + number at the bottom, the AlvaX logo badge in the top corner, a "Shop with us alvax.in" end card with the full logo. New product, hook, caption and keywords every day.
# DRY=yes makes the video only (posts nothing). If the free AI video tool is out of credit, it exits without posting,
# so the normal 6 PM product reel goes out instead.
import os, sys, json, random, subprocess, urllib.request, io, shutil, asyncio, base64, time, re, datetime, html
def sh(*a): subprocess.run(list(a), check=True)
def log(*a): print(*a, flush=True)
sh(sys.executable, '-m', 'pip', 'install', '-q', 'rembg', 'onnxruntime', 'numpy<2', 'gradio_client', 'pillow', 'edge-tts')
subprocess.run([sys.executable, '-m', 'pip', 'uninstall', '-y', '-q', 'opencv-python-headless', 'opencv-python'])
sh(sys.executable, '-m', 'pip', 'install', '-q', '--force-reinstall', '--no-deps', 'opencv-contrib-python-headless==4.10.0.84')
from PIL import ImageChops
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from gradio_client import Client, handle_file
import edge_tts
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
VR = os.path.join(ROOT, '.github/voicereel')
OUT = 'out'; os.makedirs(OUT, exist_ok=True); W = 'work'; os.makedirs(W, exist_ok=True)
DRY = (os.environ.get('DRY') or '').lower() in ('1', 'yes', 'true')
SITE = (os.environ.get('SITE') or 'https://alvaxpress.store').rstrip('/'); PW = os.environ.get('ADMIN_PASSWORD') or ''
HF = os.environ.get('HF_TOKEN') or None; TK = {'token': HF} if HF else {}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
WA = '+91 89715 92040'
DAY0 = int((time.time() + 19800) // 86400)  # India day number
HR = int(((time.time() + 19800) % 86400) // 3600)
SLOTN = 0 if HR < 13 else 1 if HR < 18 else 2
DAY = DAY0 * 3 + SLOTN  # 3 reels a day: every slot gets its own product, hook, song

def adm(body):
    for k in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(SITE + '/api/admin', data=json.dumps(body).encode(), headers={'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github', **UA}), timeout=120)
            return json.loads(r.read().decode() or '{}')
        except Exception as e:
            if k == 3: raise
            log('store call retry', str(e)[:120]); time.sleep(5)

WD = datetime.datetime.utcfromtimestamp(time.time() + 19800).weekday()
if not DRY and os.environ.get('GITHUB_EVENT_NAME') == 'schedule' and ((SLOTN == 1 and WD in (1, 4)) or (SLOTN == 2 and WD in (2, 6))):
    log('This slot belongs to the GSM tip / shop guide reel today (3 reels a day max) - nothing to do.'); sys.exit(0)
if not DRY and os.environ.get('GITHUB_EVENT_NAME') == 'schedule' and SLOTN == 1:
    log('3:30 pm India slot belongs to the colour reel (colourreel.yml) - nothing to do.'); sys.exit(0)
# 0) once per slot (9 am, 1 pm, 6 pm India)
q = []
if PW:
    q = adm({'action': 'socialGet'}).get('q') or []
    if not DRY and any((x.get('name') or '').startswith('Fashion: ') and x.get('st') in ('posted', 'processing', 'queued') and time.time() * 1000 - (x.get('done') or x.get('at') or 0) < 2.5 * 3600e3 for x in q):
        log('Fashion reel already posted for this slot - nothing to do.'); sys.exit(0)
recent = set(x.get('pid') for x in q[-40:] if x.get('pid'))

# 1) a real women's product, not used recently, whose photo shows a model's face; the category rotates daily
# products come only from the live alvax.in shop: its sitemap lists every product page, and each page carries the
# product's own photos, name and description (schema.org Product data)
SHOP = 'https://alvax.in'
CATS = [['kurti', 'kurta', 'suit'], ['anarkali', 'gown'], ['saree', 'sari'], ['kurti', 'kurta', 'co-ord', 'coord', 'suit'], ['lehenga', 'anarkali', 'gown', 'sharara']]
want = (os.environ.get('PRODUCT') or '').lower().replace(' ', '-')
sm = urllib.request.urlopen(urllib.request.Request(SHOP + '/sitemap.xml', headers=UA), timeout=60).read().decode('utf-8', 'replace')
slugs = list(dict.fromkeys(re.findall(r'<loc>https://alvax\.in/product/([^<]+)</loc>', sm)))
slugs = [x for x in slugs if not re.search(r'(^|-)(men|mens|boys?|kids?|girls?|baby)(-|$)', x) and (want in x if want else True)]
cat = CATS[DAY % len(CATS)]
first = [x for x in slugs if x not in recent and any(k in x for k in cat)]
rest = [x for x in slugs if x not in recent and x not in first and any(k in x for k in sum(CATS, []))]
rnd = random.Random(DAY * 7 + int(os.environ.get('SEED') or 0)); rnd.shuffle(first); rnd.shuffle(rest)
def shop_product(slug):
    t = urllib.request.urlopen(urllib.request.Request(f'{SHOP}/product/{slug}', headers=UA), timeout=60).read().decode('utf-8', 'replace')
    for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S):
        try: data = json.loads(m)
        except Exception: continue
        for d in (data if isinstance(data, list) else [data]):
            if isinstance(d, dict) and d.get('@type') == 'Product':
                off = d.get('offers') or {}; off = off[0] if isinstance(off, list) and off else off
                if 'OutOfStock' in str(off.get('availability', '')): return None
                imgs = d.get('image') or []; imgs = [imgs] if isinstance(imgs, str) else imgs
                return {'id': slug, 'name': html.unescape(d.get('name') or slug), 'images': imgs, 'desc': html.unescape(d.get('description') or ''), 'url': f'alvax.in/product/{slug}'}
    return None
sys.path.insert(0, os.path.join(VR, 'scripts')); import faceblur, cv2
from rembg import remove, new_session
RS = new_session('isnet-general-use')
def full_body(img, face):
    # the model must be fully in the photo (nothing cut at the feet/hem, space above the head)
    # and not a mirror selfie (no arm/phone raised beside the face)
    m = np.array(remove(img.resize((img.width // 4, img.height // 4)), session=RS, only_mask=True)) > 128
    h, w = m.shape; rows = np.where(m.any(axis=1))[0]
    if not len(rows): return False
    if not (m[-max(2, h // 80):].mean() < 0.01 and rows[0] > 2): return False
    fx, fy, fw, fh = [v // 4 for v in face]
    # the face must sit at the top of the cut-out and be a normal size for a standing person (rejects collages where the
    # biggest shape is a hanging dupatta or a flat-lay and the model is only a small inset)
    hh = rows[-1] - rows[0] + 1
    if fy - rows[0] > 0.22 * hh or fh < 0.05 * hh or fh > 0.2 * hh: log('skip (face not at the top of a standing figure)'); return False
    widths = [np.ptp(np.where(m[r])[0]) for r in range(fy + fh // 4, min(h, fy + fh)) if m[r].any()]
    if widths and max(widths) > 2.3 * fw: log('skip (selfie / hand by face)'); return False
    return True
photo = None
for slug in (first + rest)[:16]:
    try: p = shop_product(slug)
    except Exception as e: log('skip', slug, str(e)[:80]); continue
    if not p: continue
    for u in [x for x in p['images'][:4] if str(x).startswith('https://')]:
        try:
            raw = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
            im = Image.open(io.BytesIO(raw)).convert('RGB')
            if min(im.size) < 800: continue
            im.save(os.path.join(W, 'photo.jpg'), quality=96)
            fs = faceblur.faces(cv2.imread(os.path.join(W, 'photo.jpg')))
            if not fs: continue
            if not full_body(im, max(fs, key=lambda b: b[2])): log('skip (not full body):', p['name'][:50]); continue
            photo = p; break
        except Exception as e: log('skip', str(e)[:100])
    if photo: break
if not photo: log('no suitable product photo today - nothing posted'); sys.exit(0)
name = photo['name']; log('Product:', name)
low = name.lower()
kind = next((k for k in ['anarkali', 'gown', 'lehenga', 'saree', 'kurta set', 'kurti set', 'kurta', 'kurti', 'suit', 'co-ord'] if k in low), 'outfit')
kind = {'kurti set': 'kurti set', 'kurta set': 'kurta set', 'sari': 'saree'}.get(kind, kind)

# 2) the AlvaXpress woman's look on the model (only the face is repainted; the outfit is untouched)
env = dict(os.environ, WEAR_FACE_REF=os.path.join(VR, 'assets/faces/woman.jpg'))
subprocess.run([sys.executable, os.path.join(VR, 'scripts/aiface.py'), os.path.join(W, 'photo.jpg'), os.path.join(W, 'face.jpg'), str(7 + DAY % 5)], check=True, env=env)

# HD upscaler (desmon, 13 Dec 2026: "make it HD"): Real-ESRGAN general v3 (BSD-3, free, runs on the GitHub CPU),
# which restores real edges and fabric texture; the old FSRCNN model only stays as a fallback
_ESR = {}
def esr(bgr, out_w):
    try:
        if 'm' not in _ESR:
            sh(sys.executable, '-m', 'pip', 'install', '-q', 'torch', 'torchvision', '--index-url', 'https://download.pytorch.org/whl/cpu')
            sh(sys.executable, '-m', 'pip', 'install', '-q', 'setuptools', 'basicsr', 'realesrgan', 'numpy<2')
            import setuptools, importlib.util  # noqa
            dp = os.path.join(os.path.dirname(importlib.util.find_spec('basicsr').origin), 'data', 'degradations.py')
            src_ = open(dp).read(); open(dp, 'w').write(src_.replace('torchvision.transforms.functional_tensor', 'torchvision.transforms.functional'))
            import torch; torch.set_num_threads(os.cpu_count() or 4)
            from realesrgan import RealESRGANer
            from realesrgan.archs.srvgg_arch import SRVGGNetCompact
            net = SRVGGNetCompact(num_in_ch=3, num_out_ch=3, num_feat=64, num_conv=32, upscale=4, act_type='prelu')
            _ESR['m'] = RealESRGANer(scale=4, model_path='https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth', model=net, tile=0, half=False)
            log('Real-ESRGAN ready')
        out, _ = _ESR['m'].enhance(bgr, outscale=out_w / bgr.shape[1])
        return out
    except Exception as e:
        if not _ESR.get('warned'): log('Real-ESRGAN unavailable, FSRCNN instead:', str(e)[:200]); _ESR['warned'] = 1
        sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(os.path.join(VR, 'assets/models/FSRCNN_x2.pb')); sr.setModel('fsrcnn', 2)
        up = sr.upsample(bgr); return cv2.resize(up, (out_w, round(up.shape[0] * out_w / up.shape[1])), interpolation=cv2.INTER_LANCZOS4)

# 3) cut her out and stand her in the studio room: full body, centred, feet above the WhatsApp line
im = Image.open(os.path.join(W, 'face.jpg')).convert('RGB')
cut = remove(im, session=RS, post_process_mask=True)
# keep only the model (largest connected shape): drops stray props or bits of the old background the cut-out picked up
al = np.array(cut.split()[-1]); nlab, lab, st, _ = cv2.connectedComponentsWithStats((al > 30).astype(np.uint8), 8)
if nlab > 2:
    big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); keep = cv2.dilate((lab == big).astype(np.uint8), np.ones((9, 9), np.uint8))
    cut.putalpha(Image.fromarray((al * keep).astype(np.uint8)))
cut = cut.crop(cut.getbbox()); cutF = cut
room = Image.open(os.path.join(HERE, 'room.png')).convert('RGB').resize((720, 1280), Image.LANCZOS)
FEET = 1205; th = int(1280 * 0.72); s = th / cut.height; tw = int(cut.width * s)
if tw > 640: s = 640 / cut.width; tw, th = 640, int(cut.height * s)
cut = cut.resize((tw, th), Image.LANCZOS); x0 = (720 - tw) // 2; y0 = FEET - th
# grounding: a soft wide floor shadow, a darker contact shadow right under the feet/hem, and a faint shadow cast back-left
al = np.array(cut.split()[-1]) > 40; band = al[-max(6, th // 30):]; cols = np.where(band.any(axis=0))[0]
fx0, fx1 = (x0 + cols[0], x0 + cols[-1]) if len(cols) else (x0 + tw * 0.3, x0 + tw * 0.7)
shd = Image.new('L', (720, 1280), 0); d2 = ImageDraw.Draw(shd)
d2.ellipse((fx0 - tw * 0.18, FEET - 22, fx1 + tw * 0.18, FEET + 26), fill=95)
soft = shd.filter(ImageFilter.GaussianBlur(18))
c2 = Image.new('L', (720, 1280), 0); ImageDraw.Draw(c2).ellipse((fx0 - 6, FEET - 7, fx1 + 6, FEET + 9), fill=170)
cast = Image.new('L', (720, 1280), 0); ImageDraw.Draw(cast).polygon([(fx0, FEET), (fx1, FEET), (fx1 - tw * 0.55, FEET - 60), (fx0 - tw * 0.75, FEET - 52)], fill=45)
mask = ImageChops.lighter(ImageChops.lighter(soft, c2.filter(ImageFilter.GaussianBlur(5))), cast.filter(ImageFilter.GaussianBlur(22)))
room.paste((38, 30, 24), (0, 0), mask); room.paste(cut, (x0, y0), cut)
room.save(os.path.join(OUT, 'still.jpg'), quality=95); log('Composited', tw, th)
# the same scene at 2x (1440x2560) for the close-up and fabric shots: the room is AI-upscaled and the model is pasted
# from the full-resolution product photo, so these shots are truly sharp
roomH = Image.fromarray(cv2.cvtColor(esr(cv2.imread(os.path.join(HERE, 'room.png')), 1440), cv2.COLOR_BGR2RGB)).resize((1440, 2560), Image.LANCZOS)
roomH.paste((38, 30, 24), (0, 0), mask.resize((1440, 2560), Image.LANCZOS)); cH = cutF
if cutF.width < tw * 2:  # small product photo: AI-upscale the model too, so she is as sharp as the room
    up = Image.fromarray(cv2.cvtColor(esr(cv2.cvtColor(np.array(cutF.convert('RGB')), cv2.COLOR_RGB2BGR), tw * 2), cv2.COLOR_BGR2RGB))
    cH = up.resize((tw * 2, th * 2), Image.LANCZOS); cH.putalpha(cutF.split()[-1].resize((tw * 2, th * 2), Image.LANCZOS))
cH = cH.resize((tw * 2, th * 2), Image.LANCZOS)
roomH.paste(cH, (x0 * 2, y0 * 2), cH); roomH.save(os.path.join(W, 'still_hd.png')); log('HD still', cutF.size)

# 4) gentle showcase movement with a free image-to-video Space
prompt = 'fashion showcase in a bright studio: the woman stands naturally, then gently moves one hand outward to present her outfit, turns her body very slightly to show the side of the garment, and ends in a graceful model pose with a soft smile; smooth elegant slow movements, hands never cover the outfit, fixed straight-on camera, the outfit stays exactly the same, sharp focus, high detail'
neg = 'motion blur, fast movement, turning around, spinning, changing clothes, different outfit, blurry, smeared, distorted face, distorted hands, extra limbs, mobile phone, selfie, holding phone, text, watermark'
clip = None
for space in ['linoyts/wan2-2-i2v-rCM', 'zerogpu-aoti/wan2-2-fp8da-aoti', 'VIDraft/wan2_2-I2V-14B-FAST']:
    try:
        r = Client(space, verbose=False, **TK).predict(input_image=handle_file(os.path.join(OUT, 'still.jpg')), prompt=prompt, negative_prompt=neg, api_name='/generate_video')
        v = r[0] if isinstance(r, (list, tuple)) else r
        if isinstance(v, dict): v = v.get('video') or v.get('path') or v
        if isinstance(v, dict): v = v.get('path')
        clip = os.path.join(W, 'clip.mp4'); shutil.copy(v, clip); log('Clip from', space); break
    except Exception as e: log('space failed', space, str(e)[:200])
if not clip:
    time.sleep(90)  # free quota often frees up within a minute or two: one more round before the fallback
    for space in ['linoyts/wan2-2-i2v-rCM']:
        try:
            r = Client(space, verbose=False, **TK).predict(input_image=handle_file(os.path.join(OUT, 'still.jpg')), prompt=prompt, negative_prompt=neg, api_name='/generate_video')
            v = r[0] if isinstance(r, (list, tuple)) else r
            if isinstance(v, dict): v = v.get('video') or v.get('path') or v
            if isinstance(v, dict): v = v.get('path')
            clip = os.path.join(W, 'clip.mp4'); shutil.copy(v, clip); log('Clip from', space, '(retry)')
        except Exception as e: log('space failed again', space, str(e)[:120])
STILL_MODE = not clip
if STILL_MODE: log('AI video tools busy - using the smooth camera-motion version of the same scene')

def clean_faces(fr):
    # face clean-up on every AI video frame: light denoise + GFPGAN face restore (free, Apache 2.0), blended at 55% so she stays the same person
    for f in sorted(os.listdir(fr)):
        p2 = os.path.join(fr, f); im2 = cv2.imread(p2); cv2.imwrite(p2, cv2.fastNlMeansDenoisingColored(im2, None, 3, 3, 5, 15))
    try:
        sh(sys.executable, '-m', 'pip', 'install', '-q', 'torchvision', '--index-url', 'https://download.pytorch.org/whl/cpu')
        sh(sys.executable, '-m', 'pip', 'install', '-q', 'setuptools', 'basicsr', 'facexlib', 'gfpgan', 'numpy<2')
        import setuptools  # noqa: provides distutils on Python 3.12
        import importlib.util
        dp = os.path.join(os.path.dirname(importlib.util.find_spec('basicsr').origin), 'data', 'degradations.py')
        t = open(dp).read().replace('torchvision.transforms.functional_tensor', 'torchvision.transforms.functional'); open(dp, 'w').write(t)
        from gfpgan import GFPGANer
        g = GFPGANer(model_path='https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth', upscale=1, arch='clean', channel_multiplier=2, bg_upsampler=None)
        n = 0
        for f in sorted(os.listdir(fr)):
            p2 = os.path.join(fr, f); im2 = cv2.imread(p2)
            _, _, out = g.enhance(im2, has_aligned=False, only_center_face=True, paste_back=True, weight=0.55)
            if out is not None: cv2.imwrite(p2, out); n += 1
        log('Face clean-up on', n, 'frames')
    except Exception as e: log('face restore skipped:', str(e)[:200])

# 5) HD: FSRCNN x2 on every frame, then 1080x1920 with a light sharpen; slow, forward-then-back loop
if not STILL_MODE:
    fr = os.path.join(W, 'fr'); os.makedirs(fr, exist_ok=True)
    sh('ffmpeg', '-y', '-v', 'error', '-i', clip, os.path.join(fr, 'f_%04d.png'))
    clean_faces(fr)
    for f in sorted(os.listdir(fr)): p2 = os.path.join(fr, f); cv2.imwrite(p2, esr(cv2.imread(p2), 1440))
    log('Upscaled clip frames from', subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', clip]).decode().strip())
    fps0 = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', clip]).decode().strip()
    # real-camera look: natural speed (no slow-mo, no rewind), motion-interpolated to 30 fps, clips joined with soft dissolves,
    # a slow steady camera push-in over the whole reel and light film grain
    sh('ffmpeg', '-y', '-v', 'error', '-framerate', fps0, '-i', os.path.join(fr, 'f_%04d.png'), '-vf',
       "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale=1440:2560:flags=lanczos,eq=contrast=1.03:saturation=1.05,format=yuv420p",
       '-c:v', 'libx264', '-crf', '12', os.path.join(W, 'fwd.mp4'))
    d1 = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(W, 'fwd.mp4')]).decode())
else:
    d1 = 3.0  # no AI clip today: every shot comes from the sharp HD studio photo, with the same varied camera work
# edited like a real shoot (desmon, 13 Dec 2026: "not the same position every time"): cuts between different framings,
# wide full body, waist-up close shot, a slow tilt down the outfit, the hem and fabric, a side drift; every take starts
# at a different moment of the clip, and the order changes every reel. Zooms are made by per-frame Lanczos scaling
# (no zoompan pixel jitter) and kept moderate so the picture stays sharp.
SHOTS = [  # (zoom from, zoom to, x from, x to, y from, y to) with x/y as 0..1 of the free room around the crop
    (1.00, 1.06, 0.50, 0.50, 0.92, 0.92),   # wide: full body, slow push in
    (1.38, 1.44, 0.50, 0.50, 0.16, 0.20),   # close: face and neckline / top of the outfit
    (1.32, 1.32, 0.50, 0.50, 0.12, 0.80),   # tilt: down the outfit from top to hem
    (1.10, 1.03, 0.20, 0.80, 0.85, 0.88),   # side drift: full body, camera slides across
    (1.40, 1.36, 0.50, 0.50, 0.78, 0.70),   # detail: lower half, border and fabric
    (1.20, 1.14, 0.55, 0.45, 0.45, 0.50),   # mid: knees up, gentle ease out
]
SHOTS.append((1.42, 1.00, 0.50, 0.50, 0.14, 0.92))  # reveal (first shot only): starts close on her face, pulls out to the whole outfit
# 13 Dec 2026 (desmon: "first 3 seconds most important"): every reel opens with the reveal, so there is movement from frame 1
order = [len(SHOTS) - 1] + random.Random(DAY * 13 + 5).sample(range(0, len(SHOTS) - 1), len(SHOTS) - 1)
TL = max(2.0, min(3.2, d1 * 0.75)); NCP = int(22 / TL) + 1; ins = []; fc = ''
for k in range(NCP):
    z0, z1, xa, xb, ya, yb = SHOTS[order[k % len(order)]]
    st0 = ((k * 0.41) % 1.0) * max(0.0, d1 - TL)
    sid = order[k % len(order)]
    if k > 0 and (sid in (2, 4) or (sid == 1 and k % 2)):  # tilt, fabric detail and every other close-up: from the sharp HD photo
        ins += ['-loop', '1', '-framerate', '30', '-t', f'{TL:.2f}', '-i', os.path.join(W, 'still_hd.png')]
    else:
        ins += ['-ss', f'{st0:.2f}', '-t', f'{TL:.2f}', '-i', os.path.join(W, 'fwd.mp4')]
    P = f'(t/{TL:.2f})'; E = f'(0.5-0.5*cos(PI*min(1,{P})))'  # eased camera move
    Z = f'({z0}+({z1 - z0:.3f})*{E})'
    fc += (f"[{k}:v]fps=30,setpts=PTS-STARTPTS,format=yuv420p,scale=w='2*trunc(540*{Z})':h='2*trunc(960*{Z})':eval=frame:flags=lanczos,"
           f"crop=1080:1920:x='(iw-1080)*({xa}+({xb - xa:.3f})*{E})':y='(ih-1920)*({ya}+({yb - ya:.3f})*{E})',setsar=1[s{k}];")
fc += ''.join(f'[s{k}]' for k in range(NCP)) + f'concat=n={NCP}:v=1:a=0,cas=0.5,format=yuv420p[v]'
sh('ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', fc, '-map', '[v]', '-c:v', 'libx264', '-crf', '12', os.path.join(W, 'loop.mp4'))
def dur(f): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())

# 6) words: a new hook, voice line, caption and keywords every day
HOOKS = [('Ye look aapke wardrobe mein hona chahiye 😍', f'Hello! Ye {kind} aapke wardrobe mein zaroor hona chahiye.'),
         ('Office se function tak, ek hi outfit ✨', f'Office ho ya function, ye {kind} har jagah perfect hai.'),
         ('Isse pehno aur sabki nazar aap par 👀', f'Ise pehniye, aur sabki nazar sirf aap par.'),
         ('Wedding season ka perfect pick 💫', f'Wedding season ke liye ye {kind} ekdum perfect pick hai.'),
         ('Comfort bhi, style bhi 💙', f'Comfort bhi, style bhi. Dekhiye ye khoobsurat {kind}.'),
         ('Aapki next favourite outfit 🛍️', f'Milte hain aapki next favourite outfit se.'),
         ('Real fit dekhiye, phir order kijiye ✅', f'Pehle real fit dekhiye, phir order kijiye.'),
         ('POV: shaadi 5 din mein hai, outfit sorted 💍', f'Shaadi bas paanch din mein? Ye {kind} sab sambhal lega.'),
         ('Apni sister ko bhejo, usko bhi pasand aayega 💌', f'Ye {kind} apni sister ko zaroor dikhaiye.'),
         ('Haldi, mehendi ya sangeet? Ye wala pakka 🌼', f'Haldi ho, mehendi ho ya sangeet, ye {kind} har function ke liye ready hai.'),
         ('Fabric ko close se dekhiye 👀', f'Zara fabric ko close se dekhiye. Ye {kind} dikhne mein jitna sundar hai, pehenne mein utna hi aaraam.'),
         ('Rukiye! Ye scroll mat kijiye 🛑', f'Rukiye! Ye {kind} dekhe bina scroll mat kijiye.'),
         ('Yes ya No? Comment mein batao 👇', f'Ye {kind} aapko pasand aaya? Yes ya no, comment mein batao.'),
         ('Rate this look 1 se 10 👇', f'Is look ko ek se das mein kitna denge? Comment kijiye.'),
         ('Isko save karo, baad mein dhundhoge 📌', f'Is {kind} ko abhi save kar lijiye, baad mein zaroor dhundhenge.')]
# 12 Dec 2026 growth plan: never the same hook type two reels in a row (the slot counter steps through the list in order)
hk = HOOKS[DAY % len(HOOKS)]
mid = 'Soft fabric, sundar design' + (', aur dupatta bhi saath mein.' if 'dupatta' in low else ', aur fitting ekdum perfect.')
say = f'{hk[1]} {mid} Roz naye styles ke liye follow kijiye. Order ke liye WhatsApp kijiye. Shop with us, alvax dot in.'
asyncio.run(edge_tts.Communicate(say, 'hi-IN-SwaraNeural', rate='-4%', pitch='+6Hz').save(os.path.join(W, 'voice.mp3')))
ld, vd = dur(os.path.join(W, 'loop.mp4')), dur(os.path.join(W, 'voice.mp3'))
END = 2.8; body = max(8.0, min(ld * 2, vd + 0.6 - END + 1.6)); total = body + END - 0.5

# 7) WhatsApp icon + number at the bottom (inside the safe area, below her feet); end card "Visit alvax.in"
FD = os.path.join(HERE, 'fonts'); FB = os.path.join(FD, 'Poppins-SemiBold.ttf'); FM = os.path.join(FD, 'Poppins-Medium.ttf'); FS = os.path.join(FD, 'DMSerifDisplay-Italic.ttf')  # Poppins + DM Serif Display (SIL OFL)
def wa_pill(path):
    # the real WhatsApp logo (the official glyph, from the Simple Icons set, CC0) in WhatsApp green, then the number
    img = Image.new('RGBA', (1080, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(img); ft = ImageFont.truetype(FB, 50)
    t2 = d.textlength(WA, font=ft); x1 = int((1080 - t2 - 124) / 2)
    d.rounded_rectangle((x1, 15, x1 + int(t2) + 124, 115), radius=50, fill=(255, 255, 255, 242))
    ic = Image.open(os.path.join(HERE, 'whatsapp-logo.png')).convert('RGBA').resize((74, 74), Image.LANCZOS); img.alpha_composite(ic, (x1 + 20, 28))
    d.text((x1 + 108, 65), WA, font=ft, fill=(20, 20, 20, 255), anchor='lm'); img.save(path)
wa_pill(os.path.join(W, 'wa.png'))
# AlvaX logo (desmon, 13 Dec 2026): the round badge as a small corner mark through the reel (top right, below Instagram's
# camera icon and clear of her head), and the full logo big on the end card
def logo_mark(path, size=184):
    b = Image.open(os.path.join(HERE, 'alvax-logo-badge.png')).convert('RGBA').resize((size, size), Image.LANCZOS)
    pad = 24; img = Image.new('RGBA', (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    sh_ = Image.new('L', img.size, 0); ImageDraw.Draw(sh_).ellipse((pad, pad + 6, pad + size, pad + size + 6), fill=110)
    img.paste((0, 0, 0, 255), (0, 0), sh_.filter(ImageFilter.GaussianBlur(9))); img.alpha_composite(b, (pad, pad)); img.save(path)
    return pad
def hook_card(path, text):
    # the hook on screen for the first 3 seconds (most viewers decide in 2-3 s): bold white words on a dark glass box, top left
    text = re.sub(r'[^\w\s,.!?:\'&-]', '', text, flags=re.U).strip(); ft = ImageFont.truetype(FB, 66)
    img = Image.new('RGBA', (1080, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(img); words = text.split(); lines = ['']
    for w_ in words:
        if d.textlength((lines[-1] + ' ' + w_).strip(), font=ft) > 760: lines.append(w_)
        else: lines[-1] = (lines[-1] + ' ' + w_).strip()
    lw = max(d.textlength(l, font=ft) for l in lines); hgt = 84 * len(lines) + 40
    d.rounded_rectangle((44, 0, 44 + lw + 56, hgt), radius=26, fill=(15, 12, 14, 175))
    for i, l in enumerate(lines): d.text((72, 22 + 84 * i), l, font=ft, fill=(255, 214, 120) if i == 0 else 'white')
    img.crop((0, 0, 1080, hgt + 4)).save(path)
hook_card(os.path.join(W, 'hook.png'), hk[0])
LPAD = logo_mark(os.path.join(W, 'logo.png')); LX, LY = 1080 - 184 - 40 - LPAD, 200 - LPAD
end = Image.open(os.path.join(OUT, 'still.jpg')).convert('RGB').resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(22))
end = Image.blend(end, Image.new('RGB', end.size, (25, 18, 22)), 0.45); d = ImageDraw.Draw(end)
lg = Image.open(os.path.join(HERE, 'alvax-logo-clean.png')).convert('RGBA'); lg = lg.resize((560, round(lg.height * 560 / lg.width)), Image.LANCZOS)
end.paste(lg, ((1080 - lg.width) // 2, 250), lg)
d.text((540, 930), 'Shop with us', font=ImageFont.truetype(FS, 112), fill='white', anchor='mm')
d.text((540, 1065), 'alvax.in', font=ImageFont.truetype(FB, 150), fill=(255, 214, 120), anchor='mm')
d.line((380, 1175, 700, 1175), fill=(255, 214, 120), width=4)
d.text((540, 1240), 'New styles every day', font=ImageFont.truetype(FM, 50), fill='white', anchor='mm')
d.text((540, 1340), 'Follow @alvax.in', font=ImageFont.truetype(FB, 58), fill=(255, 214, 120), anchor='mm')
end.save(os.path.join(W, 'end.png'))
credits = json.load(open(os.path.join(ROOT, 'music/credits.json')))
# modern beats (13 Dec 2026), a new one each reel
MUS = [m for m in ['mk-werq.mp3', 'mk-cool-vibes.mp3', 'mk-electro-cabello.mp3', 'mk-groove-grove.mp3', 'mk-disco-medusae.mp3', 'mk-chill-wave.mp3', 'mk-funky-chunk.mp3', 'mk-bossa-antigua.mp3', 'mk-hyperfun.mp3', 'mk-airport-lounge.mp3', 'summer-madness.mp3', 'eastbound.mp3'] if os.path.exists(os.path.join(ROOT, 'music', m))]
mus = MUS[DAY % len(MUS)]
sh('ffmpeg', '-y', '-v', 'error', '-stream_loop', '3', '-i', os.path.join(W, 'loop.mp4'), '-loop', '1', '-t', f'{END}', '-i', os.path.join(W, 'end.png'), '-i', os.path.join(W, 'wa.png'),
   '-i', os.path.join(W, 'voice.mp3'), '-stream_loop', '-1', '-i', os.path.join(ROOT, 'music', mus), '-i', os.path.join(W, 'logo.png'), '-loop', '1', '-t', '3.2', '-i', os.path.join(W, 'hook.png'), '-filter_complex',
   f'[0:v]trim=0:{body:.2f},setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[b0];[b0][5:v]overlay={LX}:{LY}:format=auto[b1];[6:v]format=rgba,fade=t=out:st=2.8:d=0.4:alpha=1[hk];[b1][hk]overlay=0:410:eof_action=pass:format=auto,format=yuv420p[b];[1:v]fps=30,format=yuv420p,setsar=1[e];[b][e]xfade=transition=fade:duration=0.5:offset={body-0.5:.2f}[c];[c][2:v]overlay=0:1660:format=auto,format=yuv420p[v];'
   f'[3:a]adelay=120|120,volume=1.15,asplit[vo][sc];[4:a]volume=0.34,afade=t=in:d=0.05,afade=t=out:st={total-1.5:.2f}:d=1.5[m0];[m0][sc]sidechaincompress=threshold=0.02:ratio=5:attack=30:release=500[m];[vo][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]',
   '-map', '[v]', '-map', '[a]', '-t', f'{total:.2f}', '-c:v', 'libx264', '-preset', 'slow', '-tune', 'film', '-crf', '14', '-maxrate', '9M', '-bufsize', '18M', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
   '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', os.path.join(OUT, 'reel.mp4'))
log('Reel', f'{total:.1f}s')
# the store takes at most 40 upload pieces (about 20 MB): squeeze a little more if needed
if os.path.getsize(os.path.join(OUT, 'reel.mp4')) > 19_500_000:
    sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '5M', '-bufsize', '10M', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', os.path.join(W, 'small.mp4'))
    shutil.move(os.path.join(W, 'small.mp4'), os.path.join(OUT, 'reel.mp4'))
log('Reel size', round(os.path.getsize(os.path.join(OUT, 'reel.mp4')) / 1e6, 1), 'MB')

# 8) caption
TAGS = {'saree': '#saree #sareelove #partywearsaree #sareesofinstagram', 'anarkali': '#anarkali #anarkalisuit #sangeetoutfit #ethnicgown', 'gown': '#ethnicgown #partywear #sangeetoutfit #indowestern',
        'lehenga': '#lehenga #weddingguestoutfit #lehengacholi #bridesmaid'}.get(kind.split()[0], '#kurtaset #kurti #officewearwomen #kurtilove')
# first caption line = item + fabric + occasion (Instagram search reads it); fabric only when the product's own text names it
OCC = {'saree': 'for receptions and festive days', 'lehenga': 'for weddings and sangeet', 'anarkali': 'for mehendi, sangeet and festive days', 'gown': 'for sangeet and parties',
       'sharara': 'for weddings and festive days'}.get(kind.split()[0], 'for office, outings and festive days')
FAB = next((f for f in ['georgette', 'chiffon', 'organza', 'chanderi', 'jacquard', 'velvet', 'crepe', 'rayon', 'linen', 'cotton', 'satin', 'silk', 'net'] if re.search(r'\b' + f + r'\b', (name + ' ' + (photo.get('desc') or '')).lower())), '')
SHARE = ['💌 Send this to your sister', '💌 Send this to your wedding squad', '💌 Send this to your office bestie', '💌 Send this to someone shopping for a wedding']
GEN = ['#ethnicwear', '#indianwear', '#ootdindia', '#fashionreels', '#womenfashion', '#onlineshoppingindia', '#festivewear', '#traditionalwear']
gen = [GEN[(DAY + k) % len(GEN)] for k in range(2)]
title = re.sub(r'[^\w\s&\'-]', ' ', html.unescape(name).split('|')[0], flags=re.U); title = re.sub(r'\s+', ' ', title).strip()
title = ' '.join(title.split()[:7]); title = title.title() if title.isupper() else title
facts = []
for key, lab in [('fabric', '🧵 Fabric'), ('sizes', '📏 Sizes'), ('colors', '🎨 Colours')]:
    v = photo.get(key) or photo.get(key[:-1] if key.endswith('s') else key)
    if isinstance(v, list): v = ', '.join(map(str, v[:6]))
    if v: facts.append(f'{lab}: {v}')
for line in [l.strip(' -•*\t') for l in (photo.get('desc') or '').split('\n')]:
    if line and len(facts) < 3 and len(line) < 110 and not re.search(r'₹|rs\.?\s?\d|price', line, re.I): facts.append('▫️ ' + line)
JOIN = '\n'.join(['⠀', '━━━━━━━━━━', '⠀', '📲 JOIN OUR WHATSAPP COMMUNITY', 'For new arrivals (link in bio)', '⠀', f'💬 WhatsApp us: {WA}', '⠀', '━━━━━━━━━━', '⠀'])
title = re.sub(r'(\s+(for|with|and|of|in|&|-))+$', '', title, flags=re.I)
line1 = title if (not FAB or FAB in title.lower()) else f'{title} in {FAB}'
cap = '\n'.join([f'{line1} {OCC}', hk[0], '', *facts[:3], '', SHARE[DAY % len(SHARE)], '💬 Comment SHOP and we will send you the link', f"🛍️ Shop this look: {photo.get('url') or 'alvax.in'}", f'📲 WhatsApp: {WA}', '🤖 Shown on our AI model', '',
                 ' '.join(list(dict.fromkeys(TAGS.split()[:3] + gen[:1] + ['#alvax']))[:5]), '', credits.get(mus, ''), '', JOIN]).strip()
open(os.path.join(OUT, 'caption.txt'), 'w').write(cap)
sys.path.insert(0, HERE); from cover import make_cover
COVERS = {'saree': ['Drape of the day', 'Saree goals', 'Reception ready'], 'lehenga': ['Wedding guest ready', 'Sangeet night look', 'Bridesmaid approved'],
          'anarkali': ['Mehendi ready', 'Festive glow', 'Twirl worthy'], 'gown': ['Party ready', 'Sangeet night look', 'Twirl worthy']}.get(kind.split()[0], ['Office to evening', 'Everyday elegant', 'Comfy & classy'])
make_cover(os.path.join(OUT, 'still.jpg'), os.path.join(OUT, 'cover.jpg'), f'new in · {kind} edit', COVERS[DAY % len(COVERS)])
if os.path.getsize(os.path.join(OUT, 'cover.jpg')) > 900_000: Image.open(os.path.join(OUT, 'cover.jpg')).save(os.path.join(OUT, 'cover.jpg'), quality=78)
if DRY or not PW: log('DRY run: video made, nothing posted.\n---\n' + cap); sys.exit(0)
SKIPN = ('Story:', 'Carousel:', 'GSM tip:', 'Shop guide:')
if os.environ.get('GITHUB_EVENT_NAME') == 'schedule' and any(not (x.get('name') or '').startswith(SKIPN) and x.get('st') in ('posted', 'processing', 'queued') and time.time() * 1000 - (x.get('done') or x.get('at') or 0) < 100 * 60e3 for x in (adm({'action': 'socialGet'}).get('q') or [])):
    log('Another reel went out in the last 100 minutes (backup reel won the race) - not posting a second one.'); sys.exit(0)

# 9) post through the store (same path as the other reels)
cover = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(OUT, 'cover.jpg'), 'rb').read()).decode()
mp4 = open(os.path.join(OUT, 'reel.mp4'), 'rb').read(); log('Video bytes', len(mp4))
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cover, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': 'Fashion: ' + name[:80], 'pid': photo.get('id', '')})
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
