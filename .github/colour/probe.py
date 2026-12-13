import urllib.request, re, json, html, concurrent.futures as cf
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36'}
g = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode('utf-8', 'replace')
sm = g('https://alvax.in/sitemap.xml'); slugs = list(dict.fromkeys(re.findall(r'<loc>https://alvax\.in/product/([^<]+)</loc>', sm)))
t = g('https://alvax.in/product/moss-butti-mirror-work-saree')
for k in ['variants', 'Variant', 'options', 'colors', 'colours', 'swatch', '"color"', 'color\\\\":', 'colorName', 'shade']:
    for mm in list(re.finditer(re.escape(k) if '\\' not in k else k, t))[:3]: print(k, '::', t[max(0, mm.start() - 300):mm.start() + 700].replace('\n', ' '))
def info(s):
    try:
        t = g('https://alvax.in/product/' + s)
        for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S):
            d = json.loads(m); d = d if isinstance(d, list) else [d]
            for x in d:
                if x.get('@type') == 'Product':
                    return s, len(x.get('image') or []), bool(re.search(r'multiple colou?rs|available in .*colou?rs|colou?r options', x.get('description', ''), re.I)), x.get('name')
    except Exception as e: return s, 0, False, str(e)[:50]
with cf.ThreadPoolExecutor(12) as ex: res = list(ex.map(info, slugs))
mc = [r for r in res if r and r[2]]
print('MULTICOLOUR', len(mc), 'of', len(res))
for r in sorted(mc, key=lambda r: -r[1])[:60]: print('MC', r)
