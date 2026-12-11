# Free "wearing" clip: animates the store's own model photo with a free Hugging Face image-to-video Space (Wan 2.2).
# The outfit comes from the real photo, so it stays true to the product. Writes 1080x1920 JPEG frames at 30 fps.
# usage: python3 wear.py <photo.jpg> <out_dir>      exit code 1 = no clip (the reel falls back to the normal type)
import os, sys, shutil, subprocess, io
from PIL import Image
from gradio_client import Client, handle_file
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
HF = os.environ.get('HF_TOKEN') or None; TK = {'token': HF} if HF else {}
im = Image.open(src).convert('RGB'); w = 720; im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
inp = os.path.join(out, 'in.jpg'); im.save(inp, quality=95)
prompt = os.environ.get('WEAR_PROMPT') or 'the woman stands still and gently breathes, a very slight sway, soft natural smile, small blink, the fabric moves softly, static camera, no turning, the outfit stays exactly the same, sharp focus, high detail'
neg = 'motion blur, fast movement, turning around, spinning, changing clothes, different outfit, different colour, blurry, smeared, distorted face, distorted hands, extra limbs, text, watermark'
clip = None
for space in ['linoyts/wan2-2-i2v-rCM', 'zerogpu-aoti/wan2-2-fp8da-aoti', 'VIDraft/wan2_2-I2V-14B-FAST']:
    try:
        c = Client(space, verbose=False, **TK)
        for kw in [dict(input_image=handle_file(inp), prompt=prompt, negative_prompt=neg), dict(input_image=handle_file(inp), prompt=prompt)]:
            try: r = c.predict(api_name='/generate_video', **kw); break
            except Exception as e: print('  call failed', space, str(e)[:200], flush=True); r = None
        if r is None: continue
        v = r[0] if isinstance(r, (list, tuple)) else r
        if isinstance(v, dict): v = v.get('video') or v.get('path') or v
        if isinstance(v, dict): v = v.get('path')
        clip = os.path.join(out, 'clip.mp4'); shutil.copy(v, clip); print('Wear clip from', space, flush=True); break
    except Exception as e:
        print('space failed', space, str(e)[:200], flush=True)
if not clip: sys.exit(1)
# forward then back (smooth, no frozen end) at 30 fps, at the clip's own size; then HD: AI super-resolution (FSRCNN x2,
# free and tiny) instead of plain stretching, then fit to 1080x1920 (full screen 9:16)
raw = os.path.join(out, 'raw'); os.makedirs(raw, exist_ok=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', clip, '-filter_complex', '[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0,fps=30',
    '-q:v', '1', os.path.join(raw, 'r_%04d.jpg')], check=True)
import cv2
sr = None
try:
    m = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'models', 'FSRCNN_x2.pb')
    sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(m); sr.setModel('fsrcnn', 2); print('HD: FSRCNN x2', flush=True)
except Exception as e: print('HD: plain resize (', str(e)[:80], ')', flush=True); sr = None
for f in sorted(os.listdir(raw)):
    fr = cv2.imread(os.path.join(raw, f)); h, w = fr.shape[:2]
    if sr is not None and w < 1080: fr = sr.upsample(fr); h, w = fr.shape[:2]
    k = max(1080 / w, 1920 / h); fr = cv2.resize(fr, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4)
    y0 = (fr.shape[0] - 1920) // 2; x0 = (fr.shape[1] - 1080) // 2; fr = fr[y0:y0 + 1920, x0:x0 + 1080]
    bl = cv2.GaussianBlur(fr, (0, 0), 1.2); fr = cv2.addWeighted(fr, 1.35, bl, -0.35, 0)  # gentle sharpen
    cv2.imwrite(os.path.join(out, 'f_' + f[2:]), fr, [cv2.IMWRITE_JPEG_QUALITY, 95])
shutil.rmtree(raw, ignore_errors=True)
n = len([f for f in os.listdir(out) if f.startswith('f_')]); print('Wear frames:', n)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import faceblur
if os.environ.get('WEAR_FACE') == 'blank':
    ph = faceblur.faces(__import__('cv2').imread(inp)); hits, tot = faceblur.frames(out)
    if ph and hits < tot * 0.6: print('face not tracked well enough, clip dropped'); sys.exit(1)
sys.exit(0 if n > 30 else 1)
