# Downloads free songs by Sascha Ende (ende.app, formerly filmmusic.io; CC BY 4.0, commercial use allowed, credited in the caption)
import urllib.request, re, json, sys, os, subprocess
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36'}
cr = json.load(open('music/credits.json'))
for line in open('.github/songs/songs.txt').read().split('\n'):
    if not line.strip(): continue
    sid, fn, title = line.split('|'); page = f'https://ende.app/en/song/{sid}'
    try: t = urllib.request.urlopen(urllib.request.Request(page, headers=UA), timeout=60).read().decode('utf-8', 'replace')
    except Exception as e: print('page fail', sid, e); continue
    links = list(dict.fromkeys(re.findall(r'https?://[^"\'\s<>]+?\.mp3[^"\'\s<>]*', t.replace('\\/', '/')) + re.findall(r'href="([^"]*download[^"]*)"', t)))
    print(sid, 'links:', links[:8])
    print(sid, 'license bits:', re.findall(r'CC BY[^<"]{0,40}', t)[:2], '| vocals:', re.findall(r'(?i)(female|male)[^<"]{0,30}vocal', t)[:2])
    ok = False
    for u in links:
        u = u if u.startswith('http') else 'https://ende.app' + u
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={**UA, 'Referer': page}), timeout=120).read()
            if len(b) > 300000 and (b[:3] == b'ID3' or b[:2] in (b'\xff\xfb', b'\xff\xf3')):
                open(f'music/{fn}.mp3', 'wb').write(b); ok = True; print('saved', fn, len(b), 'from', u); break
        except Exception as e: print('dl fail', u, str(e)[:80])
    if ok: cr[f'{fn}.mp3'] = f'Music: "{title}" by Sascha Ende (ende.app), licensed under CC BY 4.0'
json.dump(cr, open('music/credits.json', 'w'), indent=1, ensure_ascii=False)
