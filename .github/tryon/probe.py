# Read-only: alvax.in product pages and images
import urllib.request, re
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36'}
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode('utf-8', 'replace')
    except Exception as e: return 'ERR ' + str(e)
h = get('https://alvax.in/')
imgs = sorted(set(re.findall(r'https://cdn\.shescale\.in/[^"\'\\\s)]+', h))); print('home shescale imgs', len(imgs), imgs[:5])
print('other img hosts', sorted(set(re.findall(r'https://([\w.-]+)/[^"\'\s]*\.(?:jpg|jpeg|png|webp)', h)))[:15])
prods = sorted(set(re.findall(r'/product/[\w\-]+', h))); print('home product links', len(prods), prods[:5])
for u in ['https://alvax.in/sitemap.xml', 'https://alvax.in/robots.txt', 'https://alvax.in/products', 'https://alvax.in/shop']:
    t = get(u); print(u, len(t), t[:300].replace('\n', ' ')); print('  product locs', len(re.findall(r'/product/', t)))
if prods:
    t = get('https://alvax.in' + prods[0]); print('product page', len(t), sorted(set(re.findall(r'https://cdn\.shescale\.in/[^"\'\\\s)]+', t)))[:6])
    print(' title', re.findall(r'<title>([^<]+)', t)[:1])
