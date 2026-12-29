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
# desmon 27 Dec 2026: two realistic reels a day (made by the "Make realistic video reels" thread's maker in untold-india-shorts)
# as releases alvaxfacts-YYYYMMDD-am-<id> (11 AM India) and alvaxfacts-YYYYMMDD-pm-<id> (5 PM India); alvaxreal- works too.
# A slot reel always wins its slot; an old plain alvaxfacts-YYYYMMDD-<id> story reel only posts at 5 PM when no pm reel exists.
SLOT = (os.environ.get('SLOT') or '').lower()
if '-am-' in tag: SLOT = 'am'
elif '-pm-' in tag: SLOT = 'pm'
SLOT = SLOT if SLOT in ('am', 'pm') else 'pm'
if tag and tag.split('-')[1:2] != [day] and not FORCE and not DRY:
    log('Tag is not for today', tag, day); sys.exit(0)
_a0, _win = (11 * 60, 330) if SLOT == 'am' else (17 * 60, 150)  # 11:00-16:30 / 17:00-19:30 India (desmon 28 Dec: late is fine)
_m = ist().tm_hour * 60 + ist().tm_min
if not FORCE and not DRY and _m < _a0:  # wait first: the slot reel may be published after this run starts
    log(f'Waiting {_a0 - _m} min for the {_a0 // 60}:00 India slot'); time.sleep((_a0 - _m) * 60)
_tags = [r['tag_name'] for pg in (1, 2, 3) for r in get(f'https://api.github.com/repos/{REPO}/releases?per_page=100&page={pg}')]  # list is not in date order
HOLD = ('alvaxfacts-20261228-am-003-party-saree',)  # desmon 28 Dec: boutique format only, never this one
_slot = [t for t in _tags if t.startswith((f'alvaxfacts-{day}-{SLOT}-', f'alvaxreal-{day}-{SLOT}-')) and t not in HOLD]
if _slot and tag not in _slot:
    if tag: log('The slot reel takes this slot instead of', tag)
    tag = _slot[0]
if not tag:
    rel = [t for t in _tags if t.startswith(f'alvaxfacts-{day}-') and not t.startswith((f'alvaxfacts-{day}-am-', f'alvaxfacts-{day}-pm-'))] if SLOT == 'pm' else []
    if not rel: log('No reel for this slot today yet:', day, SLOT); sys.exit(0)
    tag = rel[0]
if tag in HOLD: log('Held, never posts:', tag); sys.exit(0)
sid = tag.split('-', 2)[2]; name = 'Story: ' + sid
if sid[:3] in ('am-', 'pm-'): name = f'Story: {tag.split("-")[1]}-{sid}'  # 29 Dec: slot ids repeat across days, so the name carries the date
log('Release', tag)
if not DRY and any(y.get('name') == name and y.get('st') in ('posted', 'queued', 'processing') for y in (adm({'action': 'socialGet'}).get('q') or [])):
    log('Already posted / in queue:', name); sys.exit(0)
# 5 PM India slot: wait if early, skip if very late
if not FORCE and not DRY:
    t = ist(); m = t.tm_hour * 60 + t.tm_min
    if m > _a0 + _win: log('Slot window passed, skipping today'); sys.exit(0)
    if m < _a0: log(f'Waiting {_a0 - m} min for the {_a0 // 60}:00 India slot'); time.sleep((_a0 - m) * 60)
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
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cover, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': name, 'fc': ('Aapka favourite kaunsa? Comment karo 👇' if ('-am-' in tag or '-pm-' in tag) else 'Aapko yeh pata tha? 1 word mein comment karo 👇')})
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
