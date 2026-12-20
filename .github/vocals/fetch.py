# Fetch royalty-free VOCAL songs (sung lyrics) for @alvax.in reels. desmon 20 Dec 2026: "song lyrics instead of music".
# Source: ccMixter query API, licence CC BY only (commercial use OK with credit; no NC/ND). Writes music/vocal-*.mp3 + credits.
import json, os, re, sys, urllib.request, urllib.parse
ROOT = os.getcwd(); MUS = os.path.join(ROOT, 'music'); CRED = os.path.join(MUS, 'credits.json')
def get(u, binary=False):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=150).read()
    return r if binary else r.decode('utf-8', 'replace')
credits = json.load(open(CRED)); got = []
import time
# ccMixter's ranked queries time out (504 on 20 Dec): light queries (one tag, small limit), several tries each
for tags, sort in [('female_vocals', 'date'), ('female_vocals', 'rank'), ('vocals', 'date'), ('pop', 'date'), ('female_vocals', 'score')]:
    q = urllib.parse.urlencode({'tags': tags, 'lic': 'by', 'sort': sort, 'limit': 12, 'f': 'json'}); items = None
    for k in range(4):
        try: items = json.loads(get('https://ccmixter.org/api/query?' + q)); break
        except Exception as e: print('query failed', tags, sort, e); time.sleep(10 * (k + 1))
    if not items: continue
    for it in items:
        lic = str(it.get('license_url') or it.get('license_name') or '')
        if '/by/' not in lic and lic.lower().strip() not in ('attribution',): print('skip licence', lic); continue
        f = next((x for x in it.get('files', []) if str(x.get('download_url', '')).lower().endswith('.mp3')), None)
        if not f: continue
        size = int(f.get('file_rawsize') or 0)
        if size and size > 12_000_000: continue
        slug = 'vocal-' + re.sub(r'[^a-z0-9]+', '-', str(it.get('upload_name', 'song')).lower()).strip('-')[:40] + '.mp3'
        if slug in credits or any(g[0] == slug for g in got): continue
        try: b = get(f['download_url'], True)
        except Exception as e: print('download failed', e); continue
        open(os.path.join(MUS, slug), 'wb').write(b)
        credits[slug] = f'Music: "{it.get("upload_name")}" by {it.get("user_real_name") or it.get("user_name")} (ccmixter.org), licensed under CC BY ({lic})'
        got.append((slug, it.get('file_page_url', ''), tags)); print('got', slug, credits[slug])
        if len(got) >= 10: break
    if len(got) >= 10: break
json.dump(credits, open(CRED, 'w'), indent=1, ensure_ascii=False)
open(os.path.join(MUS, 'vocals.json'), 'w').write(json.dumps([g[0] for g in got]))
print(len(got), 'vocal songs'); sys.exit(0 if got else 1)
