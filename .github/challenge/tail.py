# Step 7-8 of the Challenge reel (caption, cover, meta, post), shared by both formats; run by run.py with exec.
# 7) caption + cover (same cover look every day, so the grid reads as a series)
title = re.sub(r'\s+', ' ', re.sub(r'[^\w\s&\'-]', ' ', name.split('|')[0], flags=re.U)).strip(); title = title.title() if title.isupper() else title
TAGS = {'Saree': '#saree #sareelove', 'Anarkali': '#anarkali #anarkalisuit', 'Gown': '#ethnicgown #partywear', 'Lehenga': '#lehenga #lehengacholi',
        'Hoodie': '#hoodie #streetwear', 'Oversized T-shirt': '#oversizedtshirt #streetwear', 'T-shirt': '#tshirt #casualwear'}.get(kind_en, '#kurtaset #ethnicwear')
# special keywords (Instagram search reads captions) + hashtags: product, fabric and colour words, plus a daily rotation
_k = kind_en.lower(); _f = fab_en.lower() if fab else ''
KEYWORDS = [x for x in [f'{_f} {_k}'.strip(), *[f'{c.lower()} {_k}' for c in cnames[:3]], f'{_k} online India', pick(['new collection', 'ethnic wear online', 'trending outfit', 'festive wear', 'Indian fashion'], 6), 'alvax.in'] if x]
_tag = lambda t: '#' + re.sub(r'[^a-z0-9]', '', t.lower())
_pool = ['#businesschallenge', '#smallbusinessindia', '#startupindia', '#indianfashion', '#fashionreels', '#onlineshopping', '#shoponline', '#madeinindia',
         '#newcollection', '#ootd', '#fashionbusiness', '#entrepreneurlife', '#clothingbrand', '#reelsindia', '#trendingreels', '#indianwear', '#explorepage',
         '#dailychallenge', '#brandbuilding', '#smallbusiness', '#fashionstartup', '#ethnicfashion', '#styleinspo', '#shopindia']
# Instagram allows at most 5 hashtags a post (since Dec 2025): the most searchable ones first (product, colour, fabric),
# then the challenge tag and one rotating tag. Discovery now comes mostly from the keywords line and the first caption line.
HASHTAGS = list(dict.fromkeys([*TAGS.split()[:2], *[_tag(c + kind_en) for c in cnames[:1]], *([_tag(fab_en + kind_en)] if fab else []),
                               '#clothingbusiness', random.Random(N * 31).choice(_pool)]))[:5]
cap = '\n'.join([f'{title} 👗 | Clothing Business Challenge Day {N}/365 🚀',
                 pick(['Dost, maine challenge liya hai: 1 saal mein ek profitable clothing business banana. Roz ek naya product, roz ek update.',
                       'Roz ek naya product, 1 saal tak. Saath chalo! 🙌', 'Har din ek step closer to a profitable brand. 💪',
                       'Zero se brand banane ka safar, live! 🔥', 'Ek saal, 365 products, ek sapna. ✨', 'Challenge on hai, aur aap is journey ka hissa ho! 🙏'], 4), '',
                 f'Aaj ka product: {title}', *([f'🧵 Fabric: {fab_en}'] if fab else []), *([f'✨ {feat[0]}'] if feat else []),
                 *([f'🎨 Colours: ' + ', '.join(c.title() for c in cols_all)] if cols_all else []), *([f'💰 Price: ₹{price}'] if price else []), '',
                 pick(['👇 Comment karo kaunsa colour pasand aaya', '👇 Apna favourite colour comment mein likho', '👇 Kaunsa colour lena chahoge? Comment karo',
                       '👇 Colour number comment karo (1, 2, 3...)'], 5),
                 pick(['💌 Ye us friend ko bhejo jise shaadi season ke liye outfit chahiye', '💌 Apni bestie ko send karo, dono milke choose karo', '💌 Mummy ya behen ko bhejo, unka favourite poochho'], 3), f'🔔 Kal Day {N + 1}, miss mat karna!', '📸 Follow us on Instagram: @alvax.in', '🌐 Visit our website: alvax.in', f'🛍️ Shop: {P["url"]}', f'📲 WhatsApp: {WA}', '🚚 Delivery poore India mein',
                 *(['🤖 Shown on our AI model'] if AI_USED else []), '',
                 '🔎 ' + ', '.join(KEYWORDS), '', ' '.join(HASHTAGS), '', credits.get(mus, '')]).strip()
open(os.path.join(OUT, 'caption.txt'), 'w').write(cap)
if STORY: pass  # the new format made its own thumbnail (out/cover.jpg)
else:
  try:
    cv_ = Image.open(hd_hook).convert('RGB').resize((1080, 1920), Image.LANCZOS).convert('RGBA')
    cv_.alpha_composite(Image.open(os.path.join(W, 'banner.png')).convert('RGBA'), (0, 1680 - 450))  # low, inside the 3:4 grid crop, face clear
    cv_.convert('RGB').save(os.path.join(OUT, 'cover.jpg'), quality=90)
  except Exception as e:
    log('cover failed, plain cover:', str(e)[:150]); Image.open(hd_hook).convert('RGB').resize((1080, 1920), Image.LANCZOS).save(os.path.join(OUT, 'cover.jpg'), quality=88)
json.dump({'day': N, 'date': str(TODAY), 'name': TAG + name[:80], 'hook': hk, 'look': _li, 'font': LOOKS[_li][0], 'music': mus, 'secs': round(total, 1), 'colours': nc}, open(os.path.join(OUT, 'meta.json'), 'w'))
if DRY or not PW: log('DRY run: video made, nothing posted.\n---\n' + cap); sys.exit(0)

# 8) post through the store (same path as the other reels)
cov = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(OUT, 'cover.jpg'), 'rb').read()).decode()
mp4 = open(os.path.join(OUT, 'reel.mp4'), 'rb').read()
FC = pick([f'Day {N} done! Kaunsa colour lena chahoge? Number comment karo 👇', f'Honest rating do, 1 se 10? Day {N} ka product kaisa laga? 👇', 'Kal kaunsa product dikhaun? Saree, kurta set ya lehenga? Comment karo 👇', f'Is product ke liye kaunsa function perfect hai? Shaadi, party ya office? 👇', 'Kisko gift karoge ye? Us friend ko tag karo 👇'], 8)  # our own first comment
a = adm({'action': 'socialAdd', 'kind': 'reel', 'img': cov, 'cap': cap, 'at': int(time.time() * 1000) - 1000, 'name': TAG + name[:80], 'pid': P['id'], 'fc': FC})
CH = 525000; n = (len(mp4) + CH - 1) // CH
for i in range(n): adm({'action': 'socialVidPut', 'id': a['id'], 'i': i, 'data': base64.b64encode(mp4[i * CH:(i + 1) * CH]).decode()})
adm({'action': 'socialVidDone', 'id': a['id'], 'n': n}); log('Uploaded', a['id'], n, 'pieces')
st = ''
for k in range(14):
    try: urllib.request.urlopen(urllib.request.Request(SITE + '/api/socialrun', data=b'', method='POST', headers=UA), timeout=120)
    except Exception: pass
    time.sleep(5 if k < 1 else 30)
    x = next((y for y in (adm({'action': 'socialGet'}).get('q') or []) if y.get('id') == a['id']), None); st = x.get('st') if x else 'gone'; log('status', st, (x or {}).get('err', ''))
    if st == 'posted': break
    if st in ('failed', 'missed'): sys.exit('post failed: ' + str((x or {}).get('err')))
log('final status', st)
