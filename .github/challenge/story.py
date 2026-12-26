# Challenge reel in the product-story format (desmon, 26 Dec 2026: "go ahead, going forward use this, ensure proper thumbnail").
# Run by run.py with exec after today's product, photos, colours and voice lines are picked, so the Challenge rules stay the
# same: Day N/365, one new product a day, Prabhat voice reading Roman Hinglish, every colour that has its own photo, no price,
# follow @alvax.in + visit alvax.in. This file writes a story for the facts-reel maker (AlvaXpress/untold-india-shorts,
# tools/facts_reel, checked out at $FF), renders it there (shop photos untouched, gentle zoom only, no AI pictures, own
# synthesised music) and leaves out/reel.mp4 + out/cover.jpg for tail.py to caption and post.
def dur(f): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
FF = os.path.abspath(os.environ.get('FF') or 'ff')
SD = os.path.abspath(os.path.join(W, 'story')); SO = os.path.abspath(os.path.join(W, 'story_out'))
os.makedirs(SD, exist_ok=True); os.makedirs(SO, exist_ok=True)
_urls = [x for x in P['images'][:20] if str(x).startswith('https://')]
def _url(i):  # model_photos saved image k of the page as src_<slug>_<k>.jpg
    return _urls[int(re.search(r'_(\d+)\.jpg$', photos[i][0]).group(1))]
def _px(i):  # where to centre the 9:16 cut: on her face (the whole height is always kept)
    im = Image.open(photos[i][0]); fx, fy, fw, fh = photos[i][1]
    k = max(1072 / im.width, 1904 / im.height); extra = im.width * k - 1072
    return round(min(1, max(0, ((fx + fw / 2) * k - 536) / extra)), 3) if extra > 1 else 0.5
def _clean(t):
    t = re.sub(r'\s+', ' ', t.replace('&', ' and ').replace('approx.', 'about').replace('approx', 'about').replace('~', 'about ')).strip()
    return t
def _cap(vo):  # captions = the spoken words without punctuation, so both have the same number of words
    return ' '.join(w.strip('.,!?:;"\'()') for w in vo.split() if w.strip('.,!?:;"\'()'))
def _vo(t):
    return ' '.join(w for w in _clean(t).split() if w.strip('.,!?:;"\'()'))
CAMS = ['push', 'pull', 'left', 'right', 'up']
scenes = []
def add(sid, i, vo, title, **k):
    vo = _vo(vo)
    d = {'id': sid, 'vo': vo, 'cap': _cap(vo), 'prompt': 'alvax.in shop photo (not AI)', 'photo': _url(i), 'photo_x': _px(i),
         'cam': CAMS[(len(scenes) + N) % len(CAMS)], 'title': title}
    d.update(k); scenes.append(d)
def _at(vo, k):
    return max(0, min(k, len(_cap(_vo(vo)).split()) - 1))
# 1) hook: who I am and which day (the same rotating hook lines as before)
hv = HOOKS_EN[hk]
add('hook', hook_i, hv, {'kicker': 'CLOTHING BUSINESS CHALLENGE', 'flap': [f'DAY {N}', ['OF 365', 'red', _at(hv, 5)]], 'big': 1})
scenes[-1]['cam'] = 'push'
# 2) today's product
add('product', prod_i, p_en, {'kicker': "TODAY'S PRODUCT", 'text': kind_en.upper(), 'at': _at(p_en, 2)})
# 3) up to two true facts, word for word from the product page's own bullet points (never invented)
_bul = [b for b in (_clean(x) for x in re.split(r'(?:^|\n|\s)[-•]\s+', P['desc'])[1:]) if 4 <= len(b.split()) <= 16]
_bul = [b for b in _bul if not re.search(r'price|₹|rs\.?\s*\d|seller|cod|cash on|return|discount|offer', b, re.I)]
_spare = [i for i in range(len(photos)) if i not in (hook_i, prod_i) and i not in used_c] or [i for i in range(len(photos)) if i != hook_i] or [hook_i]
def _label(b):
    m = re.search(r'(\d+(?:\.\d+)?)\s*(inches|inch|metres|metre|meters|meter|gsm|cm)\b', b, re.I)
    if m: return f'{m.group(1)} {m.group(2).upper()}'
    for e in ([fab[0]] if fab else []) + ([feat[0]] if feat else []):
        if e.split()[0].lower() in b.lower(): return e.upper()
    return ' '.join(b.split()[:3]).upper()
for j, b in enumerate(_bul[:2]):
    add(f'fact{j}', _spare[j % len(_spare)], b + '.', {'kicker': 'DETAIL' if j else 'WHAT YOU GET', 'text': _label(b)[:22], 'at': 1})
# 4) every colour that has its own real photo, one by one
for k, (nm, hx, pi) in enumerate(cseq):
    v = lines_vo[2 + k]
    add(f'c{k}', pi, v, {'kicker': f'COLOUR {k + 1} OF {nc}', 'flap': [nm.upper()[:14]]})
# 5) the diary part: today's lesson from building the business (rotates by day)
LESSONS = [('Aaj ka lesson: customer ko har detail dikhao, tabhi trust banta hai.', 'SHOW EVERY DETAIL'),
           ('Aaj ka lesson: achhi photo hi aadhi sale hai.', 'GOOD PHOTOS SELL'),
           ('Aaj ka lesson: roz post karna, ek din viral hone se zyada zaroori hai.', 'SHOW UP DAILY'),
           ('Aaj ka lesson: customer ka sawaal hi sabse achha content idea hai.', 'LISTEN TO CUSTOMERS'),
           ('Aaj ka lesson: chhota shuru karo, par roz shuru karo.', 'START SMALL'),
           ('Aaj ka lesson: fabric ki sahi jaankari do, galat promise kabhi nahi.', 'BE HONEST'),
           ('Aaj ka lesson: har comment ka jawaab do, wahi aapki community hai.', 'REPLY TO ALL'),
           ('Aaj ka lesson: consistency hi asli marketing hai.', 'CONSISTENCY'),
           ('Aaj ka lesson: ek khush customer, das ads se behtar hai.', 'HAPPY CUSTOMERS'),
           ('Aaj ka lesson: apne numbers roz dekho, andaaze pe mat chalo.', 'TRACK NUMBERS')]
lv, lt = LESSONS[N % len(LESSONS)]
add('lesson', _spare[-1], lv, {'kicker': f'DAY {N} LESSON', 'text': lt, 'at': 3})
# 6) end: comment, follow @alvax.in, visit alvax.in, see you tomorrow
add('end', hook_i, lines_vo[-1], {'kicker': 'SHOP AT', 'flap': ['ALVAX.IN'], 'center': 1, 'sub': 'FOLLOW @ALVAX.IN'}, end=1)
for d in scenes: assert len(d['vo'].split()) == len(d['cap'].split()), d['id']
story = {'id': f'challenge-day{N}', 'title': f'Challenge Day {N}: {name[:60]}', 'voice': VOICE_NAME, 'rate': VOICE_RATE, 'handle': '@alvax.in',
         'disclaimer': 'Product photos: alvax.in.', 'scenes': scenes,
         'cover': {'photo': 'hook', 'kicker': 'CLOTHING BUSINESS CHALLENGE', 'lines': [[f'DAY {N}', 'w'], ['OF 365', 'red']], 'sub': kind_en.upper()}}
json.dump(story, open(os.path.join(SD, 'story.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
log('Story scenes:', [(d['id'], d['vo']) for d in scenes])
env_ = dict(os.environ, MAX_PICTURES='0', CF_ACCOUNT_ID=os.environ.get('CF_ACCOUNT_ID') or 'none', CF_AI_TOKEN=os.environ.get('CF_AI_TOKEN') or 'none')  # shop photos only: no AI picture is ever made
for step in ('photos.py', 'assets.py'):
    subprocess.run([sys.executable, os.path.join(FF, 'tools/facts_reel', step), SD, SO], check=True, env=env_)
subprocess.run([sys.executable, os.path.join(FF, 'tools/facts_reel/render.py'), SD, SO], check=True, env=env_)
shutil.copy(os.path.join(SO, 'reel.mp4'), os.path.join(OUT, 'reel.mp4')); shutil.copy(os.path.join(SO, 'cover.jpg'), os.path.join(OUT, 'cover.jpg'))
total = dur(os.path.join(OUT, 'reel.mp4'))
# store limit ~15.7 MB (40 pieces of 525k base64): shrink by bitrate, stereo 44.1k audio (Instagram refuses mono)
for kb in (0.9, 0.75, 0.6):
    if os.path.getsize(os.path.join(OUT, 'reel.mp4')) <= 15_000_000: break
    vb = int((15_000_000 * 8 / total - 200_000) * kb)
    sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-c:v', 'libx264', '-preset', 'slow', '-b:v', str(vb), '-maxrate', str(int(vb * 1.3)),
       '-bufsize', str(vb * 2), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
       '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-ar', '44100', '-movflags', '+faststart', os.path.join(W, 'small.mp4'))
    shutil.move(os.path.join(W, 'small.mp4'), os.path.join(OUT, 'reel.mp4'))
sh('ffmpeg', '-y', '-v', 'error', '-i', os.path.join(OUT, 'reel.mp4'), '-vf', 'fps=1,scale=270:480,tile=10x6', '-frames:v', '1', os.path.join(OUT, 'frames.jpg'))
log('Story reel', f'{total:.1f}s', round(os.path.getsize(os.path.join(OUT, 'reel.mp4')) / 1e6, 1), 'MB')
mus, credits, _li, LOOKS = '', {}, -1, {-1: ('story',)}  # music is made by the maker itself (no licence line needed)
