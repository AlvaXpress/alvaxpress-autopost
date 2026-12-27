# Posts the day's fashion-story reel (made in AlvaXpress/untold-india-shorts by alvax-facts.yml, release alvaxfacts-YYYYMMDD-<id>)
# to @alvax.in through the store, at 5 PM India (desmon 26 Dec 2026: the amazing-facts format for @alvax.in too).
# Waits for the slot if started early; skips if already posted or if it is past 7:30 PM India (unless FORCE=yes).
import os, sys, json, time, base64, subprocess, urllib.request
def log(*a): print(*a, flush=True)
SITE = (os.environ.get('SITE') or 'https://alvaxpress.store').rstrip('/'); PW = os.environ.get('ADMIN_PASSWORD') or ''
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
FORCE = (os.environ.get('FORCE') or '').lower() == 'yes'; DRY = (os.environ.get('DRY') or '').lower() == 'yes'
REPO = 'AlvaXpress/untold-india-shorts'
ist = lambda: time.gmtime(time.time() + 19800)
day = time.strftime('%Y%m%d', ist())
def get(u, binary=False):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={**UA, 'Accept': 'application/vnd.github+json'}), timeout=120).read()
    return r if binary else json.loads(r)
def adm(body):
    for k in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(SITE + '/api/admin', data=json.dumps(body).encode(), headers={'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github', **UA}), timeout=120)
            return json.loads(r.read().decode() or '{}')
        except Exception as e:
            if k == 3: raise
            log('store call retry', str(e)[:120]); time.sleep(5)
tag = os.environ.get('TAG') or ''
if not tag:
    rel = [r['tag_name'] for r in get(f'https://api.github.com/repos/{REPO}/releases?per_page=30') if r['tag_name'].startswith(f'alvaxfacts-{day}-')]
    if not rel: log('No story reel made today yet:', day); sys.exit(0)
    tag = rel[0]
sid = tag.split('-', 2)[2]; name = 'Story: ' + sid
log('Release', tag)
if not DRY and any(y.get('name') == name and y.get('st') in ('posted', 'queued', 'processing') for y in (adm({'action': 'socialGet'}).get('q') or [])):
    log('Already posted / in queue:', name); sys.exit(0)
# 5 PM India slot: wait if early, skip if very late
if not FORCE and not DRY:
    t = ist(); m = t.tm_hour * 60 + t.tm_min
    if m > 19 * 60 + 30: log('Past 7:30 PM India, skipping today'); sys.exit(0)
    if m < 17 * 60: log(f'Waiting {17 * 60 - m} min for 5 PM India'); time.sleep((17 * 60 - m) * 60)
if not DRY and any(y.get('name') == name and y.get('st') in ('posted', 'queued', 'processing') for y in (adm({'action': 'socialGet'}).get('q') or [])):
    log('Posted by another run while this one waited:', name); sys.exit(0)  # 2 starters can wait at once
rel = get(f'https://api.github.com/repos/{REPO}/releases/tags/{tag}')
A = {a['name']: a['browser_download_url'] for a in rel['assets']}
os.makedirs('out', exist_ok=True)
for n in ('reel.mp4', 'cover.jpg', 'caption.txt'):
    open(f'out/{n}', 'wb').write(get(A[n], True))
# Instagram rejects mono audio and the store takes at most ~15 MB: make the audio stereo 44.1k, shrink if needed
sz = os.path.getsize('out/reel.mp4'); dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'out/reel.mp4'], capture_output=True, text=True).stdout or 40)
vargs = ['-c:v', 'copy'] if sz < 14.5e6 else ['-c:v', 'libx264', '-preset', 'slow', '-b:v', str(int(13.5e6 * 8 / dur - 170e3)), '-pix_fmt', 'yuv420p']
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', 'out/reel.mp4', *vargs, '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-ar', '44100', '-movflags', '+faststart', 'out/final.mp4'], check=True)
log('Video', round(os.path.getsize('out/final.mp4') / 1e6, 1), 'MB,', round(dur, 1), 's')
cap = open('out/caption.txt', encoding='utf-8').read().strip()
if DRY or not PW: log('DRY: nothing posted\n' + cap); sys.exit(0)
from PIL import Image
im = Image.open('out/cover.jpg').convert('RGB'); im.thumbnail((1080, 1920)); im.save('out/cover_s.jpg', quality=85)
cover = 'data:image/jpeg;base64,' + base64.b64encode(open('out/cover_s.jpg', 'rb').read()).decode()
mp4 = open('out/final.mp4', 'rb').read()
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cover, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': name, 'fc': 'Aapko yeh pata tha? 1 word mein comment karo 👇'})
CH = 525000; n = (len(mp4) + CH - 1) // CH
for i in range(n): adm({'action': 'socialVidPut', 'id': a['id'], 'i': i, 'data': base64.b64encode(mp4[i * CH:(i + 1) * CH]).decode()})
adm({'action': 'socialVidDone', 'id': a['id'], 'n': n}); log('Uploaded', a['id'], n, 'pieces')
st = ''
for k in range(16):
    try: urllib.request.urlopen(urllib.request.Request(SITE + '/api/socialrun', data=b'', method='POST', headers=UA), timeout=120)
    except Exception: pass
    time.sleep(5 if k < 1 else 30)
    x = next((y for y in (adm({'action': 'socialGet'}).get('q') or []) if y.get('id') == a['id']), None); st = x.get('st') if x else 'gone'; log('status', st, (x or {}).get('err', ''))
    if st == 'posted': break
    if st in ('failed', 'missed'): sys.exit('post failed: ' + str((x or {}).get('err')))
log('final status', st)
