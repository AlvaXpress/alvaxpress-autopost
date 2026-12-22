# Follower milestone reel (desmon 22 Dec 2026: "100 followers completed" reel with party poppers, confetti and changing colours).
# 9 s, 1080x1920: poppers bang -> count-up to COUNT -> THANK YOU -> next goal + follow. Background colours change all the time.
# DRY=yes renders only (out/reel.mp4); otherwise posts it to @alvax.in through the store like the other reels.
import os, sys, json, math, random, subprocess, base64, time, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import colorsys

def log(*a): print(*a, flush=True)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
FONT = os.path.join(ROOT, '.github/challenge/fonts/LuckiestGuy-Regular.ttf'); FONT2 = os.path.join(ROOT, '.github/challenge/fonts/LilitaOne-Regular.ttf')
LOGO = os.path.join(ROOT, '.github/fashion/alvax-logo-clean.png')
COUNT = int(os.environ.get('COUNT') or 100); NEXT = int(os.environ.get('NEXT') or (1000 if COUNT < 1000 else COUNT * 2))
MUSIC = os.environ.get('MUSIC') or 'mk-hyperfun.mp3'
DRY = (os.environ.get('DRY') or '').lower() in ('1', 'yes', 'true')
SITE = (os.environ.get('SITE') or 'https://alvaxpress.store').rstrip('/'); PW = os.environ.get('ADMIN_PASSWORD') or ''
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
OUT = 'out'; os.makedirs(OUT, exist_ok=True); FR = 'work/frames'; os.makedirs(FR, exist_ok=True)
Wd, Ht, FPS, DUR = 1080, 1920, 30, 9.0
NF = int(FPS * DUR)
random.seed(COUNT)
F = lambda s, f=FONT: ImageFont.truetype(f, s)
VIVID = [(255, 59, 92), (255, 196, 0), (0, 214, 143), (0, 170, 255), (178, 75, 255), (255, 120, 0), (255, 255, 255), (255, 90, 200)]

# ---- confetti: three bursts (two poppers at 0.4 s, a rain from the top at 2.4 s, poppers again at 6.6 s) ----
P = []
def burst(t0, x, y, ang, spread, n, spd):
    for _ in range(n):
        a = math.radians(ang + random.uniform(-spread, spread)); v = spd * random.uniform(0.55, 1.15)
        P.append(dict(t0=t0, x=x, y=y, vx=v * math.cos(a), vy=-v * math.sin(a), c=random.choice(VIVID), s=random.uniform(14, 30),
                      kind=random.choice('rrrcs'), rot=random.uniform(0, 6.3), vr=random.uniform(-14, 14), fl=random.uniform(4, 12), ph=random.uniform(0, 6.3)))
burst(0.4, 250, 1540, 62, 16, 170, 2600); burst(0.4, 830, 1540, 118, 16, 170, 2600)
for _ in range(140):
    P.append(dict(t0=2.4 + random.uniform(0, 0.8), x=random.uniform(0, Wd), y=-40, vx=random.uniform(-80, 80), vy=random.uniform(150, 450), c=random.choice(VIVID),
                  s=random.uniform(14, 28), kind=random.choice('rrcs'), rot=random.uniform(0, 6.3), vr=random.uniform(-10, 10), fl=random.uniform(4, 10), ph=random.uniform(0, 6.3)))
burst(6.6, 250, 1540, 64, 18, 120, 2400); burst(6.6, 830, 1540, 116, 18, 120, 2400)
G = 2200  # gravity px/s^2; drag keeps it floaty

def ppos(p, t):
    dt = t - p['t0']
    if dt < 0: return None
    k = 1.6; e = (1 - math.exp(-k * dt)) / k  # air drag
    x = p['x'] + p['vx'] * e + 60 * math.sin(p['ph'] + dt * 5)
    y = p['y'] + p['vy'] * e + 0.5 * G * 0.35 * dt * dt + (G * 0.15) * dt
    if y > Ht + 60: return None
    return x, y, p['rot'] + p['vr'] * dt, abs(math.cos(p['ph'] + dt * p['fl']))

def star(d, cx, cy, r, c):
    pts = [(cx + (r if i % 2 == 0 else r * 0.42) * math.cos(math.pi / 5 * i - math.pi / 2), cy + (r if i % 2 == 0 else r * 0.42) * math.sin(math.pi / 5 * i - math.pi / 2)) for i in range(10)]
    d.polygon(pts, fill=c)

def draw_confetti(d, t):
    for p in P:
        q = ppos(p, t)
        if not q: continue
        x, y, rot, fl = q; s = p['s']
        if p['kind'] == 'r':
            w, h = s * 0.55, s * max(0.15, fl)
            ca, sa = math.cos(rot), math.sin(rot)
            pts = [(x + dx * ca - dy * sa, y + dx * sa + dy * ca) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
            d.polygon(pts, fill=p['c'])
        elif p['kind'] == 'c': d.ellipse((x - s * 0.4, y - s * 0.4 * max(0.3, fl), x + s * 0.4, y + s * 0.4 * max(0.3, fl)), fill=p['c'])
        else: star(d, x, y, s * 0.6, p['c'])

def popper(im, cx, cy, ang, t):
    # striped party popper cone pointing to `ang` degrees; recoils at each bang
    rec = sum(max(0, 1 - (t - b) * 5) * 40 for b in (0.4, 6.6) if t >= b)
    c = Image.new('RGBA', (260, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.polygon([(130, 20), (240, 400), (20, 400)], fill=(255, 196, 0))
    for i in range(5):
        y0 = 70 + i * 70
        hw = lambda y: (y - 20) / 380 * 110
        d.polygon([(130 - hw(y0), y0), (130 + hw(y0), y0), (130 + hw(y0 + 32), y0 + 32), (130 - hw(y0 + 32), y0 + 32)], fill=(255, 59, 92) if i % 2 == 0 else (178, 75, 255))
    d.ellipse((115, 6, 145, 36), fill=(255, 255, 255))
    c = c.rotate(ang - 90, resample=Image.BICUBIC, expand=True)
    dx = -rec * math.cos(math.radians(ang)); dy = rec * math.sin(math.radians(ang))
    im.alpha_composite(c, (int(cx - c.width / 2 + dx), int(cy - c.height / 2 + dy)))

def hue_bg(t):
    # changing colours: the gradient's hue turns all the time and jumps a little on every beat
    h = (t * 0.11 + 0.9 + (0.08 if (t * 2) % 1 < 0.08 else 0)) % 1
    a = tuple(int(v * 255) for v in colorsys.hsv_to_rgb(h, 0.85, 0.95)); b = tuple(int(v * 255) for v in colorsys.hsv_to_rgb((h + 0.18) % 1, 0.9, 0.55))
    g = Image.new('RGB', (1, 256))
    for y in range(256): k = y / 255; g.putpixel((0, y), tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3)))
    return g.resize((Wd, Ht), Image.BILINEAR).convert('RGBA')

RAYS = Image.new('L', (1600, 1600), 0); _rd = ImageDraw.Draw(RAYS)
for i in range(18): _rd.pieslice((0, 0, 1600, 1600), i * 20, i * 20 + 9, fill=70)
RAYS = RAYS.filter(ImageFilter.GaussianBlur(6))

def text_c(im, txt, y, size, fill=(255, 255, 255), font=FONT, stroke=10, sc=(30, 10, 40), scale=1.0, alpha=1.0, shadow=True):
    if alpha <= 0 or scale <= 0.02: return
    f = F(max(8, int(size * scale)), font); d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, t_, r, b = d0.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    lay = Image.new('RGBA', (r - l + 40, b - t_ + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if shadow: d.text((20 - l + 8, 20 - t_ + 10), txt, font=f, fill=(0, 0, 0, 110), stroke_width=stroke, stroke_fill=(0, 0, 0, 110))
    d.text((20 - l, 20 - t_), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sc)
    if alpha < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * alpha)))
    im.alpha_composite(lay, (int(Wd / 2 - lay.width / 2), int(y - lay.height / 2)))

def pop(t, t0, d=0.35):  # scale: 0 -> 1.25 -> 1 (bounce)
    if t < t0: return 0
    k = (t - t0) / d
    return k / 0.6 * 1.25 if k < 0.6 else (1.25 - 0.25 * (k - 0.6) / 0.4 if k < 1 else 1)

logo = Image.open(LOGO).convert('RGBA'); logo.thumbnail((460, 460))

for i in range(NF):
    t = i / FPS
    im = hue_bg(t)
    # spinning light rays behind the number
    r = RAYS.rotate(t * 25, resample=Image.BILINEAR)
    ray = Image.new('RGBA', (1600, 1600), (255, 255, 255, 255)); ray.putalpha(r)
    im.alpha_composite(ray, (Wd // 2 - 800, 860 - 800))
    # flash on each bang
    for b in (0.4, 6.6):
        if b <= t < b + 0.2: im.alpha_composite(Image.new('RGBA', (Wd, Ht), (255, 255, 255, int(200 * (1 - (t - b) / 0.2)))))
    shake = (random.uniform(-14, 14), random.uniform(-14, 14)) if 0.4 <= t < 0.75 or 6.6 <= t < 6.9 else (0, 0)
    # top hook from frame 1
    text_c(im, 'WE DID IT!', 230 + shake[1], 120, fill=(255, 230, 0), scale=1 + 0.06 * math.sin(t * 8))
    if t < 4.6:
        k = min(1, max(0, (t - 0.4) / 1.6)); n = int(round(COUNT * (1 - (1 - k) ** 3)))
        sc = (1 + 0.05 * math.sin(t * 20)) if t < 0.4 else pop(t, 0.4) if t < 0.75 else 1 + (0.18 if n == COUNT and t < 2.25 else 0) + 0.04 * math.sin(t * 10)
        text_c(im, str(n), 860 + shake[1], 420, scale=sc, stroke=18)
        text_c(im, 'FOLLOWERS', 1160, 130, fill=(255, 255, 255), scale=pop(t, 0.9), stroke=10)
        if t >= 2.0: text_c(im, 'COMPLETED', 1320, 110, fill=(0, 255, 170), scale=pop(t, 2.0), stroke=10)
    elif t < 6.6:
        text_c(im, 'THANK YOU', 760, 190, fill=(255, 255, 255), scale=pop(t, 4.6), stroke=16)
        text_c(im, 'Shukriya AlvaX family', 960, 84, fill=(255, 230, 0), font=FONT2, scale=pop(t, 4.9), stroke=7)
        if t >= 5.2:
            s = pop(t, 5.2); lg = logo.resize((max(1, int(logo.width * s)), max(1, int(logo.height * s))))
            im.alpha_composite(lg, (Wd // 2 - lg.width // 2, 1240 - lg.height // 2))
    else:
        text_c(im, 'NEXT STOP', 700, 110, fill=(255, 255, 255), scale=pop(t, 6.6), stroke=10)
        text_c(im, f'{NEXT:,}', 900, 260, fill=(255, 230, 0), scale=pop(t, 6.8) + 0.04 * math.sin(t * 9), stroke=16)
        text_c(im, 'Follow @alvax.in', 1140, 96, fill=(255, 255, 255), font=FONT2, scale=pop(t, 7.2), stroke=8)
        text_c(im, 'alvax.in', 1290, 110, fill=(255, 59, 92), sc=(255, 255, 255), scale=pop(t, 7.5), stroke=10)
    d = ImageDraw.Draw(im); draw_confetti(d, t)
    popper(im, 190, 1640, 62, t); popper(im, 890, 1640, 118, t)
    im.convert('RGB').save(f'{FR}/f{i:04d}.jpg', quality=92)
    if i % 60 == 0: log('frame', i)

# audio: music + a "pop" bang at 0.4 s and 6.6 s (short filtered noise burst)
mus = os.path.join(ROOT, 'music', MUSIC)
sh = lambda *a: subprocess.run(a, check=True)
sh('ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anoisesrc=d=0.25:c=pink:a=1:r=44100', '-af', 'afade=t=out:st=0:d=0.25,highpass=f=300,volume=2.2', 'work/pop.wav')
sh('ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{FR}/f%04d.jpg', '-ss', '2', '-i', mus, '-i', 'work/pop.wav', '-i', 'work/pop.wav',
   '-filter_complex', f'[1:a]atrim=0:{DUR},afade=t=out:st={DUR - 0.6}:d=0.6,volume=0.9[m];[2:a]adelay=400|400[p1];[3:a]adelay=6600|6600[p2];[m][p1][p2]amix=inputs=3:normalize=0,aformat=sample_rates=44100:channel_layouts=stereo[a]',
   '-map', '0:v', '-map', '[a]', '-r', '30', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', '8M', '-bufsize', '16M', '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p',
   '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-ar', '44100', '-t', str(DUR), '-movflags', '+faststart', f'{OUT}/reel.mp4')
Image.open(f'{FR}/f{int(2.6 * FPS):04d}.jpg').save(f'{OUT}/cover.jpg', quality=85)
credit = json.load(open(os.path.join(ROOT, 'music/credits.json'))).get(MUSIC, '')
cap = '\n'.join([f'{COUNT} followers! 🎉🥳 Thank you AlvaX family ❤️', '',
                 'Har like, har comment aur har follow ke liye dil se shukriya 🙏', f'Next stop: {NEXT:,} 🚀 Help us get there!', '',
                 '💌 Send this to a friend who loves ethnic wear', '📸 Follow @alvax.in for a new look every day', '🛍️ Shop: alvax.in', '🚚 Delivery all over India', '',
                 f'#{COUNT}followers #thankyou #alvax #ethnicwear #smallbusiness', '', credit]).strip()
open(f'{OUT}/caption.txt', 'w').write(cap); log(cap)
if DRY or not PW: log('DRY run: video made, nothing posted.'); sys.exit(0)

def adm(body):
    for k in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(SITE + '/api/admin', data=json.dumps(body).encode(), headers={'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github', **UA}), timeout=120)
            return json.loads(r.read().decode() or '{}')
        except Exception as e:
            if k == 3: raise
            log('store call retry', str(e)[:120]); time.sleep(5)
name = f'Milestone: {COUNT} followers'
if any(y.get('name') == name and y.get('st') == 'posted' for y in (adm({'action': 'socialGet'}).get('q') or [])): log('Already posted', name); sys.exit(0)
cover = 'data:image/jpeg;base64,' + base64.b64encode(open(f'{OUT}/cover.jpg', 'rb').read()).decode()
mp4 = open(f'{OUT}/reel.mp4', 'rb').read()
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cover, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': name, 'fc': f'Aap humare first {COUNT} mein ho? Comment karo 🎉'})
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
