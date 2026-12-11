# Puts the model in a boutique: cuts her out of the store photo (open-source rembg, CPU) and places her in front of
# a fresh AI picture of an ethnic-wear shop (free FLUX.1-schnell Hugging Face Space). The outfit is never changed.
# usage: python3 shopbg.py in.jpg out.jpg      exit 1 = no change (the reel keeps the photo's own background)
import os, sys, random, subprocess, shutil
src, dst = sys.argv[1], sys.argv[2]
try:
    import rembg  # noqa
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rembg==2.0.59', 'onnxruntime==1.19.2', 'numpy==1.23.5'], check=True)
from rembg import remove, new_session
from PIL import Image, ImageFilter, ImageDraw, ImageEnhance
from gradio_client import Client
def log(*a): print('[shopbg]', *a, flush=True)

im = Image.open(src).convert('RGB'); W, H = im.size
# only photos with a real model (a face): mannequin and flat-lay photos keep their own background
import cv2, numpy as np
g = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2GRAY); casc = cv2.CascadeClassifier(os.environ.get('FACE_XML') or (getattr(cv2, 'data', None) and cv2.data.haarcascades + 'haarcascade_frontalface_default.xml') or '')
faces = [1] if casc.empty() else [f for f in casc.detectMultiScale(g, 1.1, 6, minSize=(max(24, W // 25), max(24, W // 25))) if f[1] < H * 0.45]
if not faces: log('no model face in this photo (mannequin or flat lay), keeping its own background'); sys.exit(1)

# 1) the model, cut out (with her outfit)
cut = remove(im, session=new_session('isnet-general-use'), post_process_mask=True)
a = cut.split()[-1]; cover = sum(1 for v in a.resize((100, 100)).getdata() if v > 128) / 10000
log('cut-out covers', round(cover, 2))
if not 0.08 < cover < 0.85: log('cut-out looks wrong, keeping the original background'); sys.exit(1)

# 2a) the AlvaX store (the owner's own background): model in front of the wall, glowing logo above, clothes rack beside her
import glob
BGS = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'shopbg', '*.jpg')))
if BGS and os.environ.get('SHOP_BG', 'store') != 'ai':
    pick = random.choice(BGS); bg = Image.open(pick).convert('RGB').resize((1080, 1920), Image.LANCZOS); CW, CH = bg.size
    import json; f0 = os.path.splitext(pick)[0] + '.json'; LAY = json.load(open(f0)) if os.path.exists(f0) else {}  # where the logo ends (top) and where she stands (cx)
    TOP, CX = float(LAY.get('top', 0.22)), float(LAY.get('cx', 0.36))
    x0, y0, x1, y1 = a.getbbox(); person = cut.crop((x0, y0, x1, y1)); pw, ph = person.size
    full = y1 < H * 0.97  # feet in the photo (full length) or cut at the bottom edge
    sc = min(CH * ((0.985 - TOP) if full else (1 - TOP)) / ph, CW * 0.62 / pw)  # her head stays below the glowing logo; person = person.resize((max(1, round(pw * sc)), max(1, round(ph * sc))), Image.LANCZOS); pw, ph = person.size
    px = int(max(10, min(CW - pw - 10, CW * CX - pw / 2))); py = int(CH * 0.985 - ph) if full else CH - ph
    if full:  # soft floor shadow under the feet
        sh = Image.new('L', (CW, CH), 0); d = ImageDraw.Draw(sh); d.ellipse((px + pw * 0.12, py + ph - CH * 0.012, px + pw * 0.88, py + ph + CH * 0.014), fill=110)
        bg = Image.composite(Image.new('RGB', (CW, CH), (30, 22, 18)), bg, sh.filter(ImageFilter.GaussianBlur(14)))
    al = person.split()[-1]; pr = person.convert('RGB')
    bl = sum(bg.convert('L').getdata()) / (CW * CH); vals = [v for v, m in zip(pr.convert('L').getdata(), al.getdata()) if m > 128]; pl = sum(vals) / max(1, len(vals))
    pr = ImageEnhance.Brightness(pr).enhance(max(0.92, min(1.08, (bl / max(pl, 1)) ** 0.2)))
    bg.paste(pr, (px, py), al.filter(ImageFilter.GaussianBlur(1.1)))
    bg.save(dst, quality=95); log('done: model placed in the AlvaXpress store'); sys.exit(0)

# 2b) or a fresh AI boutique (SHOP_BG=ai)
SCENES = [
    'interior of an elegant Indian ethnic wear boutique, racks of colourful silk sarees and lehengas on hangers, warm golden lights, polished marble floor, wooden shelves with folded fabrics',
    'luxury bridal boutique in India, crystal chandelier, cream and gold walls, mannequins in embroidered lehengas in the background, soft warm light, carpeted floor',
    'festive Indian clothing store decorated with marigold garlands and brass diyas, shelves of folded sarees, warm evening light, wooden floor',
    'modern minimal designer studio boutique, pastel walls, arched mirror, a rail of kurta sets on wooden hangers, potted plants, soft daylight, light wood floor',
]
prompt = random.Random(os.environ.get('SEED') or None).choice(SCENES) + ', empty shop, no people, eye-level view, sharp focus, photorealistic, vertical photo'
bg = None
HF = os.environ.get('HF_TOKEN') or None; TK = {'token': HF} if HF else {}
for space, kw in [('black-forest-labs/FLUX.1-schnell', dict(prompt=prompt, seed=random.randint(1, 99999), randomize_seed=False, width=768, height=1344, num_inference_steps=4, api_name='/infer')),
                  ('multimodalart/FLUX.1-merged', dict(prompt=prompt, seed=random.randint(1, 99999), randomize_seed=False, width=768, height=1344, guidance_scale=3.5, num_inference_steps=8, api_name='/infer'))]:
    try:
        r = Client(space, verbose=False, **TK).predict(**kw); p = r[0] if isinstance(r, (list, tuple)) else r
        p = p.get('path') if isinstance(p, dict) else p; bg = Image.open(p).convert('RGB'); log('boutique from', space); break
    except Exception as e: log('space failed', space, str(e)[:160])
if bg is None: log('no boutique picture today, keeping the original background'); sys.exit(1)

# 3) fit the boutique to the photo, a little soft (depth), and put her in front with a soft floor shadow
s = max(W / bg.width, H / bg.height); bg = bg.resize((round(bg.width * s), round(bg.height * s)), Image.LANCZOS)
bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(2.5))
bbox = a.getbbox()
if bbox:
    x0, y0, x1, y1 = bbox; sh = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sh); w = x1 - x0
    d.ellipse((x0 + w * 0.1, y1 - H * 0.025, x1 - w * 0.1, y1 + H * 0.02), fill=120); sh = sh.filter(ImageFilter.GaussianBlur(H * 0.012))
    bg = Image.composite(Image.new('RGB', (W, H), (25, 18, 12)), bg, sh)
# match her brightness a little to the shop light, so she does not look pasted on
person = cut.convert('RGB'); bl = sum(bg.convert('L').getdata()) / (W * H); pl = sum(v for v, m in zip(person.convert('L').getdata(), a.getdata()) if m > 128) / max(1, sum(1 for m in a.getdata() if m > 128))
person = ImageEnhance.Brightness(person).enhance(max(0.9, min(1.1, (bl / max(pl, 1)) ** 0.25)))
out = Image.composite(person, bg, a.filter(ImageFilter.GaussianBlur(1.2)))
out.save(dst, quality=95); log('done: model placed in a boutique')
