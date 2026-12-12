import urllib.request, re, json
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode('utf-8', 'replace')
sm = get('https://alvax.in/sitemap.xml'); slugs = re.findall(r'<loc>https://alvax\.in/product/([^<]+)</loc>', sm); print('slugs', len(slugs), slugs[:30])
t = get('https://alvax.in/product/' + slugs[3])
print('meta', re.findall(r'<meta[^>]+(?:og:|twitter:)[^>]+>', t)[:12])
for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S)[:3]: print('ldjson', m[:1500])
i = t.find('"images"'); print('images key', t[i:i+800] if i >= 0 else 'none')
for k in ['"sizes"', '"fabric"', '"colors"', '"variants"', '"price"']:
    i = t.find(k); print(k, t[i:i+300].replace('\\n', ' ') if i >= 0 else 'none')
