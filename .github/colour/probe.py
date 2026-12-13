import urllib.request, re, json, html
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36'}
g = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode('utf-8', 'replace')
sm = g('https://alvax.in/sitemap.xml'); slugs = list(dict.fromkeys(re.findall(r'<loc>https://alvax\.in/product/([^<]+)</loc>', sm)))
print('products', len(slugs))
for s in slugs[:3] + [x for x in slugs if re.search('colou?r|multi|pack', x)][:3]:
    t = g('https://alvax.in/product/' + s); print('=====', s, len(t))
    for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S): print('LD', m[:3000])
    for k in ['color', 'colour', 'variant', 'swatch', 'Color']:
        for mm in list(re.finditer(k, t))[:4]: print(k, '::', re.sub(r'\s+', ' ', t[max(0, mm.start() - 200):mm.start() + 300]))
