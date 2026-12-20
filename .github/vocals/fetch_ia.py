# Fallback source for SUNG songs: Internet Archive netlabel audio with a CC BY licence (commercial use OK with credit;
# no NC/ND/SA). ccMixter's API was down (504) on 20 Dec 2026. Writes music/vocal-*.mp3, credits.json, vocals.json.
import json, os, re, sys, time, urllib.request, urllib.parse
ROOT = os.getcwd(); MUS = os.path.join(ROOT, 'music'); CRED = os.path.join(MUS, 'credits.json')
def get(u, binary=False):
    for k in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'alvax-reels/1.0'}), timeout=90).read()
            return r if binary else r.decode('utf-8', 'replace')
        except Exception as e: print('retry', u[:90], e); time.sleep(5 * (k + 1))
    raise RuntimeError('failed ' + u)
credits = json.load(open(CRED)); got = []
VOCPATTERN = re.compile(r'vocal|singer|sung|lyrics|female voice|feat\.', re.I)
for subj in ['female vocals', 'vocal pop', 'indie pop', 'pop', 'dance pop', 'electropop']:
    q = f'mediatype:audio AND subject:("{subj}") AND licenseurl:[* TO *]'  # licence filtered below (/by/ only)
    u = 'https://archive.org/advancedsearch.php?' + urllib.parse.urlencode({'q': q, 'fl[]': ['identifier', 'title', 'creator', 'licenseurl', 'subject'], 'rows': 120, 'sort[]': 'downloads desc', 'output': 'json'}, doseq=True)
    try: raw = get(u); docs = json.loads(raw)['response']['docs']
    except Exception as e: print('search failed', subj, e, raw[:300] if 'raw' in dir() else ''); continue
    print(subj, len(docs), 'results')
    for dd in docs:
        lic = str(dd.get('licenseurl', ''))
        if not re.search(r'/licenses/by/\d', lic): continue
        meta_s = ' '.join(map(str, [dd.get('title', ''), dd.get('subject', '')]))
        if subj != 'female vocals' and not VOCPATTERN.search(meta_s): continue
        try: files = json.loads(get(f'https://archive.org/metadata/{dd["identifier"]}'))['files']
        except Exception as e: print('meta failed', e); continue
        mp3s = [f for f in files if str(f.get('name', '')).lower().endswith('.mp3') and 1_000_000 < int(f.get('size') or 0) < 12_000_000]
        if not mp3s: continue
        f = mp3s[0]; slug = 'vocal-' + re.sub(r'[^a-z0-9]+', '-', (f.get('title') or f['name'][:-4]).lower()).strip('-')[:40] + '.mp3'
        if slug in credits or any(g == slug for g in got): continue
        try: b = get(f'https://archive.org/download/{dd["identifier"]}/' + urllib.parse.quote(f['name']), True)
        except Exception as e: print('download failed', e); continue
        open(os.path.join(MUS, slug), 'wb').write(b)
        cr = f.get('artist') or dd.get('creator') or 'unknown'; cr = cr[0] if isinstance(cr, list) else cr
        credits[slug] = f'Music: "{f.get("title") or f["name"][:-4]}" by {cr} (archive.org/details/{dd["identifier"]}), licensed under CC BY ({lic})'
        got.append(slug); print('got', credits[slug], '| subjects:', str(dd.get('subject', ''))[:120])
        if len(got) >= 8: break
    if len(got) >= 8: break
json.dump(credits, open(CRED, 'w'), indent=1, ensure_ascii=False)
old = json.load(open(os.path.join(MUS, 'vocals.json'))) if os.path.exists(os.path.join(MUS, 'vocals.json')) else []
open(os.path.join(MUS, 'vocals.json'), 'w').write(json.dumps(old + got))
print(len(got), 'vocal songs'); sys.exit(0 if got else 1)
