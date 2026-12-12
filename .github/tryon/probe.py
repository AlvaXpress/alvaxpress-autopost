# Read-only: how does alvax.in list its products? (prints API endpoints and a sample)
import urllib.request, re, json
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36'}
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode('utf-8', 'replace')
    except Exception as e: return 'ERR ' + str(e)
h = get('https://alvax.in/'); print('home', len(h)); print(sorted(set(re.findall(r'["\'](/api/[\w/\-?=&.]+)', h)))[:40])
js = re.findall(r'src="([^"]+\.js[^"]*)"', h); print('scripts', js[:10])
for s in js[:6]:
    t = get(s if s.startswith('http') else 'https://alvax.in' + s); print(s, len(t), sorted(set(re.findall(r'["\'`](/api/[\w/\-?=&.${}]+)', t)))[:40], sorted(set(re.findall(r'https://[\w.-]+/api/[\w/\-]+', t)))[:10])
for u in ['https://alvax.in/api/products', 'https://alvax.in/api/products?limit=5', 'https://alvaxpress.store/api/products']:
    t = get(u); print(u, len(t), t[:600].replace('\n', ' '))
    try:
        j = json.loads(t); items = j if isinstance(j, list) else (j.get('items') or j.get('products') or j.get('data') or [])
        print(' count', len(items)); print(' sample', json.dumps(items[0])[:800] if items else '')
    except Exception as e: print(' not json', e)
