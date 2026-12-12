# Test only (posts nothing): one clean 9:16 wearing reel in the style of the owner's reference video.
# The AlvaXpress woman model (AI face, a person who does not exist) wears a real store product in our own
# generated studio room (slatted wall, sunlight stripes, mirror, tulips), gently animated, full HD, Hindi voice.
import os, sys, json, random, subprocess, urllib.request, io, shutil, asyncio
def sh(*a): subprocess.run(list(a), check=True)
sh(sys.executable, '-m', 'pip', 'install', '-q', 'rembg', 'onnxruntime', 'numpy<2')
subprocess.run([sys.executable, '-m', 'pip', 'uninstall', '-y', '-q', 'opencv-python-headless', 'opencv-python'])
sh(sys.executable, '-m', 'pip', 'install', '-q', '--force-reinstall', '--no-deps', 'opencv-contrib-python-headless==4.10.0.84')  # contrib: AI super-resolution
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
th = int(1280 * 0.80); s = th / cut.height; tw = int(cut.width * s)
if tw > 660: s = 660 / cut.width; tw, th = 660, int(cut.height * s)
cut = cut.resize((tw, th), Image.LANCZOS); x0 = (720 - tw) // 2; y0 = 1236 - th
shd = Image.new('L', (720, 1280), 0); ImageDraw.Draw(shd).ellipse((x0 + tw * 0.18, 1220, x0 + tw * 0.82, 1252), fill=110)
room.paste((45, 38, 32), (0, 0), shd.filter(ImageFilter.GaussianBlur(14))); room.paste(cut, (x0, y0), cut)
room.save(os.path.join(OUT, 'still.jpg'), quality=95); log('Composited', tw, th)
# 4) gentle motion with a free image-to-video Space
prompt = 'fashion showcase in a bright studio: the woman stands naturally, then gently moves one hand outward to present her outfit, turns her body very slightly to show the side of the garment, and ends in a graceful model pose with a soft smile; smooth elegant slow movements, hands never cover the outfit, fixed straight-on camera, the outfit stays exactly the same, sharp focus, high detail'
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
# 5) HD: every frame upscaled with FSRCNN x2 (AI super-resolution), then to 1080x1920 with a light sharpen
fr = os.path.join(W, 'fr'); os.makedirs(fr, exist_ok=True)
sh('ffmpeg', '-y', '-v', 'error', '-i', clip, os.path.join(fr, 'f_%04d.png'))
sr = cv2.dnn_superres.DnnSuperResImpl_create(); sr.readModel(os.path.join(ROOT, '.github/voicereel/assets/models/FSRCNN_x2.pb')); sr.setModel('fsrcnn', 2)
fs = sorted(os.listdir(fr))
for f in fs:
    p = os.path.join(fr, f); a = sr.upsample(cv2.imread(p)); cv2.imwrite(p, a)
log('HD frames', len(fs), a.shape)
fps0 = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', clip]).decode().strip()
sh('ffmpeg', '-y', '-v', 'error', '-framerate', fps0, '-i', os.path.join(fr, 'f_%04d.png'), '-filter_complex',
   '[0:v]setpts=1.4*PTS,split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0,fps=30,scale=1080:1920:flags=lanczos,unsharp=5:5:0.55:3:3:0.2,eq=contrast=1.03:saturation=1.04,format=yuv420p[v]', '-map', '[v]', '-c:v', 'libx264', '-crf', '12', os.path.join(W, 'loop.mp4'))
ld = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(W, 'loop.mp4')]).decode())
# 6) sweet, soft Hindi voice over
say = os.environ.get('SAY') or 'Hello! Dekhiye ye khoobsurat kurta set. Soft fabric, pyaara print, aur dupatta bhi saath mein. Order ke liye abhi WhatsApp kijiye.'
asyncio.run(edge_tts.Communicate(say, 'hi-IN-SwaraNeural', rate='-4%', pitch='+6Hz').save(os.path.join(W, 'voice.mp3')))
vd = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(W, 'voice.mp3')]).decode())
total = max(10.0, min(ld, vd + 1.0))
# 7) WhatsApp number in a clean pill above her head (never over the outfit), inside Instagram's safe area
from PIL import ImageFont
pill = Image.new('RGBA', (1080, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(pill)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; ft = ImageFont.truetype(FB, 50); txt = 'WhatsApp  +91 89715 92040'
tw2 = d.textlength(txt, font=ft); x1 = int((1080 - tw2 - 110) / 2)
d.rounded_rectangle((x1, 20, x1 + int(tw2) + 110, 120), radius=50, fill=(255, 255, 255, 235))
d.ellipse((x1 + 18, 34, x1 + 90, 106), fill=(37, 211, 102, 255)); d.text((x1 + 54, 70), '✆', font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 46), fill='white', anchor='mm')
d.text((x1 + 100, 70), txt, font=ft, fill=(20, 20, 20, 255), anchor='lm'); pill.save(os.path.join(W, 'wa.png'))
mus = os.path.join(ROOT, 'music', os.environ.get('MUSIC') or 'mk-wallpaper.mp3')
sh('ffmpeg', '-y', '-v', 'error', '-stream_loop', '2', '-i', os.path.join(W, 'loop.mp4'), '-i', os.path.join(W, 'wa.png'), '-i', os.path.join(W, 'voice.mp3'), '-stream_loop', '-1', '-i', mus, '-filter_complex',
   f'[0:v][1:v]overlay=0:200:format=auto,format=yuv420p[v];[2:a]adelay=400|400,volume=1.15[vo];[3:a]volume=0.13,afade=t=in:d=0.6,afade=t=out:st={total-1.2:.2f}:d=1.2[m];[vo][m]amix=inputs=2:duration=longest:normalize=0[a]',
   '-map', '[v]', '-map', '[a]', '-t', f'{total:.2f}', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-maxrate', '12M', '-bufsize', '24M', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
   '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', os.path.join(OUT, 'room_reel.mp4'))
log('done', f'{total:.1f}s')
