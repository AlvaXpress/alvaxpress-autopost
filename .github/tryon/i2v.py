# Free test (posts nothing): animate the store's own model photo into a short "real wearing" video with free
# Hugging Face image-to-video Spaces (Wan 2.2). The outfit comes from the real product photo, so it stays true.
import json, os, shutil, urllib.request, random, io, traceback
from gradio_client import Client, handle_file
from PIL import Image
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
HF = os.environ.get('HF_TOKEN') or None; TK = {'token': HF} if HF else {}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
def log(*a): print(*a, flush=True)
prods = json.load(urllib.request.urlopen(urllib.request.Request('https://alvaxpress.store/api/products', headers=UA), timeout=60))
prods = prods if isinstance(prods, list) else prods.get('items', [])
want = (os.environ.get('PRODUCT') or 'anarkali').lower()
cand = [p for p in prods if p.get('images') and want in (p.get('name') or '').lower() and str(p['images'][0]).startswith('https://cdn.shescale.in')]
p = random.Random(int(os.environ.get('SEED') or 1)).choice(cand); log('Product:', p['name'], p['images'][0])
im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(p['images'][0], headers=UA), timeout=60).read())).convert('RGB')
w = 720; im = im.resize((w, int(im.height * w / im.width))); g = os.path.join(OUT, 'garment.jpg'); im.save(g, quality=95)
prompt = 'the woman gently sways and turns slightly left and right, smiling, the fabric flows softly, static camera, studio, the outfit stays exactly the same, high detail'
neg = 'changing clothes, different outfit, blurry, distorted hands, extra limbs, text, watermark'
ok = 0
for space in ['zerogpu-aoti/wan2-2-fp8da-aoti', 'VIDraft/wan2_2-I2V-14B-FAST', 'linoyts/wan2-2-i2v-rCM', 'Wan-AI/Wan-2.2-5B']:
    try:
        c = Client(space, **TK)
        try: log(c.view_api(return_format='str', print_info=False)[:1200])
        except Exception: pass
        r = None
        for kw in [dict(input_image=handle_file(g), prompt=prompt, negative_prompt=neg, api_name='/generate_video'),
                   dict(input_image=handle_file(g), prompt=prompt, api_name='/generate_video'),
                   dict(image=handle_file(g), prompt=prompt, api_name='/generate_video')]:
            try: r = c.predict(**kw); break
            except Exception as e: log('  call failed', space, str(e)[:300])
        if r is None: continue
        src = r[0] if isinstance(r, (list, tuple)) else r
        if isinstance(src, dict): src = src.get('video') or src.get('path') or src
        if isinstance(src, dict): src = src.get('path')
        name = 'i2v_' + space.split('/')[0] + '.mp4'; shutil.copy(src, os.path.join(OUT, name)); ok += 1; log('OK', space, name)
        if ok >= 2: break
    except Exception as e:
        log('space failed', space, str(e)[:300])
log('done, videos:', ok)
