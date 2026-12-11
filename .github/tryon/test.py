# Free AI try-on test (no posting): makes an AI model with a free Hugging Face Space, then dresses her in a real
# store product with free open-source try-on Spaces. Writes results to out/ for checking.
import json, os, sys, shutil, urllib.request, random, traceback
from gradio_client import Client, handle_file
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
HF = os.environ.get('HF_TOKEN') or None
TK = {'token': HF} if HF else {}
def log(*a): print(*a, flush=True)

# 1) a real product from the store: a kurti / gown / anarkali with a clear picture
prods = json.load(urllib.request.urlopen(urllib.request.Request('https://alvaxpress.store/api/products', headers={'User-Agent': 'Mozilla/5.0'}), timeout=60))
prods = prods if isinstance(prods, list) else prods.get('items', [])
want = os.environ.get('PRODUCT', '').lower()
cand = [p for p in prods if p.get('images') and (want in (p.get('name') or '').lower() if want else any(k in (p.get('name') or '').lower() for k in ['kurti', 'kurta', 'gown', 'anarkali']))]
cand = [p for p in cand if str(p['images'][0]).startswith('https://cdn.shescale.in')] or cand
p = random.choice(cand); log('Product:', p['name'], p['images'][0])
g = os.path.join(OUT, 'garment.jpg')
u = p['images'][0] if p['images'][0].startswith('http') else 'https://alvaxpress.store' + p['images'][0]
raw = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Accept': 'image/avif,image/webp,image/*,*/*', 'Referer': 'https://alvax.in/'}), timeout=60).read()
from PIL import Image; import io
im = Image.open(io.BytesIO(raw)).convert('RGB'); log('Garment size', im.size); im.save(g, quality=95)

# 2) an AI model (no real person): full body, plain background, neutral pose
mp = os.path.join(OUT, 'model.png')
prompt = 'full body photo of a young Indian woman standing straight facing camera, arms relaxed by her sides, wearing a plain fitted white t-shirt and white leggings, plain light grey studio background, soft even lighting, sharp focus, photorealistic, fashion catalogue'
for space, kw in [('black-forest-labs/FLUX.1-schnell', dict(prompt=prompt, seed=7, randomize_seed=False, width=768, height=1152, num_inference_steps=4, api_name='/infer')),
                  ('multimodalart/FLUX.1-merged', dict(prompt=prompt, seed=7, randomize_seed=False, width=768, height=1152, guidance_scale=3.5, num_inference_steps=8, api_name='/infer'))]:
    try:
        r = Client(space, **TK).predict(**kw); src = r[0] if isinstance(r, (list, tuple)) else r
        src = src.get('path') if isinstance(src, dict) else src; shutil.copy(src, mp); log('Model from', space); break
    except Exception as e: log('model space failed', space, str(e)[:300])
if not os.path.exists(mp): sys.exit('no model image')

# 3) try-on with free Spaces
ok = 0
try:
    c = Client('yisol/IDM-VTON', **TK)
    r = c.predict(dict={'background': handle_file(mp), 'layers': [], 'composite': None}, garm_img=handle_file(g), garment_des=(p['name'] or 'kurti')[:60], is_checked=True, is_checked_crop=False, denoise_steps=30, seed=42, api_name='/tryon')
    src = r[0] if isinstance(r, (list, tuple)) else r; shutil.copy(src.get('path') if isinstance(src, dict) else src, os.path.join(OUT, 'tryon_idm.png')); ok += 1; log('IDM-VTON ok')
except Exception as e:
    log('IDM-VTON failed', str(e)[:400]); traceback.print_exc()
try:
    c = Client('Kwai-Kolors/Kolors-Virtual-Try-On', **TK)
    try: log(c.view_api(return_format='str', print_info=False)[:1500])
    except Exception: pass
    r = c.predict(handle_file(mp), handle_file(g), 0, True, api_name='/tryon')
    src = r[0] if isinstance(r, (list, tuple)) else r; shutil.copy(src.get('path') if isinstance(src, dict) else src, os.path.join(OUT, 'tryon_kolors.png')); ok += 1; log('Kolors ok')
except Exception as e:
    log('Kolors failed', str(e)[:400])
log('done, results:', ok)
