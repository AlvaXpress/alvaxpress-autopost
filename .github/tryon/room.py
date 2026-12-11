# Test only (posts nothing): one clean 9:16 wearing reel in the style of the owner's reference video.
# The AlvaXpress woman model (AI face, a person who does not exist) wears a real store product in our own
# generated studio room (slatted wall, sunlight stripes, mirror, tulips), gently animated, full HD, Hindi voice.
import os, sys, json, random, subprocess, urllib.request, io, shutil, asyncio
def sh(*a): subprocess.run(list(a), check=True)
sh(sys.executable, '-m', 'pip', 'install', '-q', 'rembg', 'onnxruntime', 'opencv-python-headless>=4.10,<5', 'numpy')
from PIL import Image, ImageDraw, ImageFilter
from gradio_client import Client, handle_file
import edge_tts
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = 'out'; os.makedirs(OUT, exist_ok=True); W = 'work'; os.makedirs(W, exist_ok=True)
HF = os.environ.get('HF_TOKEN') or None; TK = {'token': HF} if HF else {}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
def log(*a): print(*a, flush=True)
# 1) a real women's product whose photo shows a model's face
prods = json.load(urllib.request.urlopen(urllib.request.Request('https://alvaxpress.store/api/products', headers=UA), timeout=60))
prods = prods if isinstance(prods, list) else prods.get('items', [])
want = (os.environ.get('PRODUCT') or '').lower()
cand = [p for p in prods if p.get('images') and str(p['images'][0]).startswith('https://cdn.shescale.in') and (want in p['name'].lower() if want else any(k in p['name'].lower() for k in ['kurti', 'kurta', 'anarkali', 'gown', 'suit'])) and not any(k in p['name'].lower() for k in [' men', 'mens', "men's", 'boys', 'kids'])]
random.seed(int(os.environ.get('SEED') or 3)); random.shuffle(cand)
sys.path.insert(0, os.path.join(ROOT, '.github/voicereel/scripts')); import faceblur, cv2
photo = None
for p in cand[:12]:
    raw = urllib.request.urlopen(urllib.request.Request(p['images'][0], headers=UA), timeout=60).read()
    im = Image.open(io.BytesIO(raw)).convert('RGB')
    if min(im.size) < 800: continue
    im.save(os.path.join(W, 'photo.jpg'), quality=96)
    if faceblur.faces(cv2.imread(os.path.join(W, 'photo.jpg'))): photo = p; break
if not photo: sys.exit('no product photo with a face found')
log('Product:', photo['name'], photo['images'][0])
# 2) the AlvaXpress woman's look on the model (only the face is repainted; the outfit is untouched)
env = dict(os.environ, WEAR_FACE_REF=os.path.join(ROOT, '.github/voicereel/assets/faces/woman.jpg'))
subprocess.run([sys.executable, os.path.join(ROOT, '.github/voicereel/scripts/aiface.py'), os.path.join(W, 'photo.jpg'), os.path.join(W, 'face.jpg'), '7'], check=True, env=env)
# 3) cut her out and stand her in the studio room, full 9:16
from rembg import remove, new_session
im = Image.open(os.path.join(W, 'face.jpg')).convert('RGB')
cut = remove(im, session=new_session('isnet-general-use'), post_process_mask=True); cut = cut.crop(cut.getbbox())
room = Image.open(os.path.join(HERE, 'room', 'room.png')).convert('RGB').resize((720, 1280), Image.LANCZOS)
th = int(1280 * 0.84); s = th / cut.height; tw = int(cut.width * s)
if tw > 660: s = 660 / cut.width; tw, th = 660, int(cut.height * s)
cut = cut.resize((tw, th), Image.LANCZOS); x0 = (720 - tw) // 2 - 40; y0 = 1250 - th
shd = Image.new('L', (720, 1280), 0); ImageDraw.Draw(shd).ellipse((x0 + tw * 0.18, 1232, x0 + tw * 0.82, 1268), fill=110)
room.paste((45, 38, 32), (0, 0), shd.filter(ImageFilter.GaussianBlur(14))); room.paste(cut, (x0, y0), cut)
room.save(os.path.join(OUT, 'still.jpg'), quality=95); log('Composited', tw, th)
# 4) gentle motion with a free image-to-video Space
prompt = 'in a bright dressing room, the woman stands and gently sways, small natural hand movement, soft smile, she glances at the camera, the fabric moves softly, static camera, the outfit stays exactly the same, sharp focus, high detail'
neg = 'motion blur, fast movement, turning around, spinning, changing clothes, different outfit, blurry, smeared, distorted face, distorted hands, extra limbs, text, watermark'
clip = None
for space in ['linoyts/wan2-2-i2v-rCM', 'zerogpu-aoti/wan2-2-fp8da-aoti', 'VIDraft/wan2_2-I2V-14B-FAST']:
    try:
        c = Client(space, verbose=False, **TK)
        r = c.predict(input_image=handle_file(os.path.join(OUT, 'still.jpg')), prompt=prompt, negative_prompt=neg, api_name='/generate_video')
        v = r[0] if isinstance(r, (list, tuple)) else r
        if isinstance(v, dict): v = v.get('video') or v.get('path') or v
        if isinstance(v, dict): v = v.get('path')
        clip = os.path.join(W, 'clip.mp4'); shutil.copy(v, clip); log('Clip from', space); break
    except Exception as e: log('space failed', space, str(e)[:220])
if not clip: sys.exit('no free video clip (GPU quota?)')
# 5) voice, music and a clean end card, full HD 9:16
say = os.environ.get('SAY') or 'Ye dekho, AlvaXpress ka naya collection. Itna soft fabric, aur fitting ekdum perfect. Har occasion ke liye ready. Abhi alvax dot in par visit karo!'
asyncio.run(edge_tts.Communicate(say, 'hi-IN-SwaraNeural', rate='+6%').save(os.path.join(W, 'voice.mp3')))
vd = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(W, 'voice.mp3')]).decode())
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
sh('ffmpeg', '-y', '-v', 'error', '-i', clip, '-filter_complex',
   '[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0,fps=30,scale=1080:1920:flags=lanczos,unsharp=5:5:0.7,format=yuv420p[v]', '-map', '[v]', '-c:v', 'libx264', '-crf', '14', os.path.join(W, 'loop.mp4'))
ld = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(W, 'loop.mp4')]).decode())
body = max(vd + 0.4, ld)
sh('ffmpeg', '-y', '-v', 'error', '-stream_loop', '3', '-i', os.path.join(W, 'loop.mp4'), '-t', f'{body:.2f}', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', os.path.join(W, 'body.mp4'))
sh('ffmpeg', '-y', '-v', 'error', '-loop', '1', '-i', os.path.join(OUT, 'still.jpg'), '-t', '2.6', '-vf',
   f"scale=1080:1920,boxblur=24:2,eq=brightness=-0.12,drawtext=fontfile={F}:text='Visit':fontcolor=white:fontsize=110:x=(w-tw)/2:y=760,drawtext=fontfile={F}:text='alvax.in':fontcolor=white:fontsize=150:x=(w-tw)/2:y=900,fps=30,format=yuv420p",
   '-c:v', 'libx264', '-crf', '14', os.path.join(W, 'end.mp4'))
mus = os.path.join(ROOT, 'music', 'mk-life-of-riley.mp3')
total = body + 2.6
sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(W, 'body.mp4'), '-i', os.path.join(W, 'end.mp4'), '-i', os.path.join(W, 'voice.mp3'), '-stream_loop', '-1', '-i', mus, '-filter_complex',
   f'[0:v][1:v]concat=n=2:v=1:a=0[v];[2:a]adelay=300|300[vo];[3:a]volume=0.16,afade=t=out:st={total-1.2:.2f}:d=1.2[m];[vo][m]amix=inputs=2:duration=longest:normalize=0[a]',
   '-map', '[v]', '-map', '[a]', '-t', f'{total:.2f}', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '8M', '-bufsize', '16M', '-pix_fmt', 'yuv420p',
   '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', os.path.join(OUT, 'room_reel.mp4'))
log('done', f'{total:.1f}s')
