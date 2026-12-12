# Posts the reviewed intro reel (out/intro.mp4 + caption.txt) to Instagram through the store, same path as the daily reels.
import os, sys, json, time, base64, urllib.request
SITE = 'https://alvaxpress.store'; PW = os.environ['ADMIN_PASSWORD']; I = '.github/intro/'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36', 'Referer': 'https://alvax.in/'}
def adm(body):
    for k in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(SITE + '/api/admin', data=json.dumps(body).encode(), headers={'content-type': 'application/json', 'x-admin-password': PW, 'x-job': 'github', **UA}), timeout=120)
            return json.loads(r.read().decode() or '{}')
        except Exception as e:
            if k == 3: raise
            print('retry', str(e)[:120], flush=True); time.sleep(5)
if any((x.get('name') or '').startswith('Intro: ') and x.get('st') in ('posted', 'processing', 'queued') for x in (adm({'action': 'socialGet'}).get('q') or [])):
    sys.exit('Intro reel already posted - not posting twice.')
cap = open(I + 'caption.txt').read().strip()
cover = 'data:image/jpeg;base64,' + base64.b64encode(open(I + 'out/cover.jpg', 'rb').read()).decode()
mp4 = open(I + 'out/intro.mp4', 'rb').read(); print('bytes', len(mp4), flush=True)
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cover, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': 'Intro: AlvaX introduction', 'pid': ''})
CH = 525000; n = (len(mp4) + CH - 1) // CH
for i in range(n): adm({'action': 'socialVidPut', 'id': a['id'], 'i': i, 'data': base64.b64encode(mp4[i * CH:(i + 1) * CH]).decode()})
adm({'action': 'socialVidDone', 'id': a['id'], 'n': n}); print('uploaded', a['id'], n, flush=True)
st = ''
for k in range(16):
    try: urllib.request.urlopen(urllib.request.Request(SITE + '/api/socialrun', data=b'', method='POST', headers=UA), timeout=120)
    except Exception: pass
    time.sleep(5 if k < 1 else 30)
    x = next((y for y in (adm({'action': 'socialGet'}).get('q') or []) if y.get('id') == a['id']), None); st = x.get('st') if x else 'gone'
    print('status', st, json.dumps({k2: x.get(k2) for k2 in ('err', 'url', 'permalink', 'igId', 'mid') if x and x.get(k2)}), flush=True)
    if st == 'posted': break
    if st in ('failed', 'missed'): sys.exit('post failed')
open(I + 'out/posted.json', 'w').write(json.dumps(x or {}, default=str)[:4000])
