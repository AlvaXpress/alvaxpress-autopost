# "Edit" style for the colour reel (desmon, 13 Dec 2026: "copy this", 7 CapCut template references). Our own product
# photos only, no template footage, so there is no watermark. The look borrows the references' editing ideas:
#  A) black screen, outfit tiles pop in around a typed "NEW COLLECTION" line
#  B) magazine title: small letter-spaced line, big serif word, a twinkling sparkle, "shop the collection at alvax.in"
#  C) numbered line-up: 1, then 1 | 2, then 1 | 2 | 3 side by side
#  D) each colour full screen with zoom-blur cuts and a warm light-leak flash, colour chip popping in
#  E) the AlvaX end card
# Every frame is drawn here (Pillow) at 1080x1920 / 30 fps and piped to ffmpeg; the caller adds voice + music.
import math, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
FPS = 30; SW, SH = 1080, 1920
PAL = [(255, 214, 120), (255, 105, 180), (95, 225, 255), (180, 255, 120), (255, 160, 80), (200, 160, 255)]
def ease(x): x = max(0.0, min(1.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def back(x):  # ease-out with a small overshoot (the "pop")
    x = max(0.0, min(1.0, x)); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def cover(im, w, h, ytop=0.25):
    s = max(w / im.width, h / im.height); r = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x = (r.width - w) // 2; y = int((r.height - h) * ytop); return r.crop((x, y, x + w, y + h))

def typed(d, xy, text, font, shown, anchor='la', colourful=True, fill='white', stroke=3, spacing=0):
    # draws the first `shown` characters; each word in its own bright colour (or one colour)
    x, y = xy; words = text.split(' '); full = d.textlength(text, font=font) + spacing * len(text)
    if anchor[0] == 'm': x -= full / 2
    c = 0
    for k, w in enumerate(words):
        part = w[:max(0, shown - c)]; col = PAL[k % len(PAL)] if colourful else fill
        for ch in part:
            d.text((x, y), ch, font=font, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor='l' + anchor[1]); x += d.textlength(ch, font=font) + spacing
        if len(part) < len(w): return
        x += d.textlength(' ', font=font) + spacing; c += len(w) + 1

def sparkle(d, cx, cy, r, a):
    if a <= 0: return
    col = (255, 236, 190, int(255 * a)); t = r * 0.18
    d.polygon([(cx, cy - r), (cx + t, cy - t), (cx + r, cy), (cx + t, cy + t), (cx, cy + r), (cx - t, cy + t), (cx - r, cy), (cx - t, cy - t)], fill=col)

def zoom_blur(im, k):  # radial zoom blur of strength k (0..1)
    if k < 0.02: return im
    acc = None; n = 6
    for i in range(n):
        s = 1 + k * 0.18 * i / (n - 1); r = im.resize((round(SW * s), round(SH * s)), Image.BILINEAR)
        r = r.crop(((r.width - SW) // 2, (r.height - SH) // 2, (r.width - SW) // 2 + SW, (r.height - SH) // 2 + SH))
        acc = r if acc is None else Image.blend(acc, r, 1 / (i + 1))
    return acc

def glitch(im, k, seed):  # RGB split + sliced offsets (reference 8)
    if k < 0.03: return im
    import random as _r
    rr = _r.Random(seed); r, g, b = im.split(); o = int(26 * k)
    r = ImageChops.offset(r, o, 0); b = ImageChops.offset(b, -o, 0); out = Image.merge('RGB', (r, g, b))
    for _ in range(int(3 + 6 * k)):
        y = rr.randrange(0, SH - 60); h = rr.randrange(20, 140); dx = rr.randint(-int(90 * k), int(90 * k))
        band = out.crop((0, y, SW, min(SH, y + h))); out.paste(ImageChops.offset(band, dx, 0), (0, y))
    return out

def orbit(im, k, seed):  # CapCut-style "orbit"/spin cut: the frame whips round and zooms, with motion trail (desmon 19 Dec)
    if k < 0.03: return im
    d = 1 if seed % 2 else -1; acc = None
    for i in range(5):
        a = d * k * 28 * (i + 1) / 5; s = 1 + k * 0.7 + k * 0.3 * (i + 1) / 5  # big enough that the turned frame has no black corners
        r = im.resize((round(SW * s), round(SH * s)), Image.BILINEAR).rotate(a, resample=Image.BILINEAR)
        r = r.crop(((r.width - SW) // 2, (r.height - SH) // 2, (r.width - SW) // 2 + SW, (r.height - SH) // 2 + SH))
        acc = r if acc is None else Image.blend(acc, r, 1 / (i + 1))
    return acc

def splash(im, k, seed):  # paint "splash" cut: white ink blobs burst over the frame and clear (desmon 19 Dec)
    if k < 0.03: return im
    import random as _r
    rr = _r.Random(seed); m = Image.new('L', (SW // 4, SH // 4), 0); dd = ImageDraw.Draw(m)
    cx, cy = rr.randrange(SW // 16, SW * 3 // 16), rr.randrange(SH // 16, SH * 3 // 16); R = int(k * SH * 0.22)
    dd.ellipse((cx - R, cy - R, cx + R, cy + R), fill=255)
    for _ in range(14):
        a = rr.uniform(0, 6.283); dist = R * rr.uniform(0.8, 1.6); rb = max(2, int(R * rr.uniform(0.12, 0.35)))
        x, y = cx + dist * math.cos(a), cy + dist * math.sin(a); dd.ellipse((x - rb, y - rb, x + rb, y + rb), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(2)).resize((SW, SH), Image.BILINEAR)
    return Image.composite(Image.new('RGB', (SW, SH), (255, 250, 242)), im, m)

def cut_fx(im, kind, k, seed, phase=0.5):
    if kind == 'orbit': return orbit(im, k, seed)
    if kind == 'splash': return splash(im, k, seed)
    if kind == 'glitch': return glitch(im, k, seed)
    if kind == 'leak': return light_leak(im, k, phase)
    return zoom_blur(im, k)

def card(im, w, h, angle=0, border=10):  # white-framed photo card with a soft shadow, optionally tilted (reference 11)
    c = Image.new('RGBA', (w + 2 * border, h + 2 * border), (255, 255, 255, 255)); c.paste(cover(im, w, h, 0.2), (border, border))
    if angle: c = c.rotate(angle, resample=Image.BICUBIC, expand=True)
    sh = Image.new('RGBA', (c.width + 40, c.height + 40), (0, 0, 0, 0)); a = c.split()[-1].point(lambda v: 90 if v else 0)
    sh.paste((0, 0, 0, 255), (20, 28), a); sh = sh.filter(ImageFilter.GaussianBlur(10)); sh.alpha_composite(c, (20, 20)); return sh

_LEAK = {}
def light_leak(im, a, phase):
    # warm orange/red light sweeping across (screen blend)
    if a <= 0.01: return im
    if 'g' not in _LEAK:
        g = Image.new('RGB', (SW // 4, SH // 4), 0); dd = ImageDraw.Draw(g)
        for i in range(60):
            rr = 60 - i; dd.ellipse((SW // 8 - rr * 4, SH // 8 - rr * 7, SW // 8 + rr * 4, SH // 8 + rr * 7), fill=(min(255, 60 + i * 4), min(255, 20 + i * 3), int(i * 1.2)))
        _LEAK['g'] = g.filter(ImageFilter.GaussianBlur(20)).resize((SW, SH), Image.BILINEAR)
    g = _LEAK['g'].transform((SW, SH), Image.AFFINE, (1, 0, int((phase - 0.5) * SW * 0.9), 0, 1, 0))
    return Image.blend(im, ImageChops.screen(im, g), min(1, a))

def render(out, photos, names, hexes, kind, fonts, end_img, logo, logo_xy, wa, colour_seconds=1.15, min_total=0, look='grid', cut='zoom', words=('NEW', 'COLOURS', 'JUST', 'DROPPED'), loop=False, hook=None, sub=None, opener='flip'):
    FB, FM, FS, FSR = fonts  # Poppins SemiBold, Poppins Medium, DM Serif italic, DM Serif regular
    N = len(photos)
    full = [cover(p, int(SW * 1.12), int(SH * 1.12)) for p in photos]  # 12% spare for the push-in
    tiles = [cover(p, 360, 640) for p in photos]
    cards = [card(p, 330, 560, a) for p, a in zip(photos * 3, [-7, 6, -3, 8, -9, 4][:max(5, N)])]
    gray = [Image.merge('RGB', [f_.convert('L')] * 3) for f_ in full[:1]]
    fT = ImageFont.truetype(FB, 92); fT2 = ImageFont.truetype(FM, 40); fBig = ImageFont.truetype(FSR, 190); fSm = ImageFont.truetype(FM, 34)
    fNum = ImageFont.truetype(FB, 150); fChip = ImageFont.truetype(FB, 60); fChip2 = ImageFont.truetype(FM, 38)
    A, B, C1 = 2.6, 2.4, 0.75
    nC = min(N, 4); C = C1 * nC; D = colour_seconds * N; E = 2.6
    D = max(D, min_total - (A + B + C + E)); per = D / N
    if loop:  # 20 Dec 2026: viewers left after 2-3 s of intro cards. Short loop: colour 1 on frame 1, hook on screen the whole time,
        # no intro, no end card, the last colour cuts straight back into the first so the reel replays (~6-8 s)
        A = B = C = E = 0; per = max(1.2, min(3.0, 6.6 / N)); D = per * N
        A = {'unroll': 1.2, 'guess': 1.6, 'tot': 1.8}.get(opener, 0.9)  # surprise opener: every colour flashes past in under a second (colour flip on the beat), then each one properly
        fH = ImageFont.truetype(FB, 74); fH2 = ImageFont.truetype(FB, 50)
    T = A + B + C + D + E; nf = int(T * FPS)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{SW}x{SH}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '13', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    def push(img, t, span):  # slow push-in on a 1.12x photo
        z = 1.12 - 0.08 * ease(t / span); w, h = round(SW * z), round(SH * z)
        r = img.resize((w, h), Image.BILINEAR) if z < 1.119 else img
        return r.crop(((w - SW) // 2, (h - SH) // 3, (w - SW) // 2 + SW, (h - SH) // 3 + SH))
    head = f'{kind.upper()} EDIT'; colour_line = f'{N} COLOURS'
    for f in range(nf):
        t = f / FPS
        if loop and t < A and opener == 'unroll':  # like a saree being unrolled on a sheet: colour 1 rolls down from the top
            fr0 = push(full[0], 1, 1); k_ = ease(min(1, t / (A * 0.95))); yy = max(1, int(SH * k_))
            fr = Image.new('RGB', (SW, SH), (246, 243, 238)); fr.paste(fr0.crop((0, 0, SW, yy)), (0, 0))
            rd = ImageDraw.Draw(fr)
            if yy < SH:
                for j in range(46):  # the roll: a shaded cylinder of the same photo's colours
                    sh_ = 0.45 + 0.55 * math.sin(math.pi * j / 45); y_ = min(SH - 1, yy + j - 23)
                    row = fr0.crop((0, max(0, yy - 2), SW, max(1, yy - 1))).resize((SW, 1)); row = Image.blend(Image.new('RGB', (SW, 1), 0), row, sh_)
                    fr.paste(row, (0, y_))
        elif loop and t < A and opener == 'tot':  # this or that: both looks side by side, big 1 and 2, VS badge pops in
            M_ = len(photos); fr = Image.new('RGB', (SW, SH), (255, 255, 255)); hw = (SW - 8 * (M_ - 1)) // M_
            for j in range(M_): fr.paste(cover(photos[j], hw, SH, 0.2), (j * (hw + 8), 0))
            d = ImageDraw.Draw(fr); sc = back(min(1, t / 0.35))
            for j in range(M_):
                if t > 0.15 * j:
                    d.text((j * (hw + 8) + hw // 2, 980), str(j + 1), font=fNum if M_ == 2 else ImageFont.truetype(FB, 110), fill='white', stroke_width=6, stroke_fill=(0, 0, 0), anchor='mm')
                    if names[j] not in (f'Look {j + 1}',): d.text((j * (hw + 8) + hw // 2, 1110), names[j].upper(), font=fChip2, fill='white', stroke_width=4, stroke_fill=(0, 0, 0), anchor='mm')
            r_ = int(80 * sc)
            if M_ == 2 and r_ > 4:
                d.ellipse((SW // 2 - r_, 760 - r_, SW // 2 + r_, 760 + r_), fill=(220, 20, 60), outline='white', width=6)
                if sc > 0.7: d.text((SW // 2, 760), 'VS', font=fChip, fill='white', anchor='mm')
        elif loop and t < A and opener == 'guess':  # guess the colour: heavy blur that clears up
            k_ = ease(min(1, t / A)); fr = push(full[0], 0, 1).filter(ImageFilter.GaussianBlur(max(0.1, 60 * (1 - k_) ** 1.5)))
        elif loop and t < A:  # colour flip: a new colour every 0.15 s with a zoom punch and a white flash on each cut
            k = int(t / 0.15); j = k % N; v = t - k * 0.15
            z = 1.0 + 0.10 * (1 - v / 0.15); w_, h_ = round(SW * z), round(SH * z)
            fr = push(full[j], 1, 1)
            fr = fr.resize((w_, h_), Image.BILINEAR).crop(((w_ - SW) // 2, (h_ - SH) // 3, (w_ - SW) // 2 + SW, (h_ - SH) // 3 + SH))
            if v < 0.04: fr = Image.blend(fr, Image.new('RGB', fr.size, (255, 255, 255)), 0.55 * (1 - v / 0.04))
        elif t < A and look == 'bigword':  # A) reference 1: one big word over the model, zoom-blur out
            fr = push(full[0], t, A); d = ImageDraw.Draw(fr); w0 = kind.split()[0].upper()
            typed(d, (SW // 2, 860), w0, ImageFont.truetype(FSR, 230 if len(w0) < 7 else 180), 1 + int(t * 12), anchor='mm', stroke=3)
            if t > 1.1: typed(d, (SW // 2, 1020), f'IN {N} COLOURS', ImageFont.truetype(FB, 54), int((t - 1.1) * 30), anchor='mm', colourful=False, fill='white', stroke=3, spacing=6)
            if t > A - 0.25: fr = zoom_blur(fr, (t - (A - 0.25)) / 0.25)
        elif t < A and look == 'kinetic':  # A) reference 3/12: words land one by one, a light flash on each
            fr = Image.blend(push(full[0], t, A), Image.new('RGB', (SW, SH), 0), 0.35); d = ImageDraw.Draw(fr); n_ = min(len(words), int(t / 0.5) + 1)
            for j in range(n_):
                big = j % 2 == 1; ft_ = ImageFont.truetype(FSR if big else FB, 170 if big else 70)
                d.text((SW // 2 + (-170 if j == 2 else 170 if j == 0 else 0), 700 + j * 130 - (0 if j < 2 else 40)), words[j], font=ft_, fill=PAL[j % len(PAL)], stroke_width=3, stroke_fill=(0, 0, 0), anchor='mm')
            v_ = t - (n_ - 1) * 0.5
            if v_ < 0.18: fr = light_leak(fr, 1 - v_ / 0.18, 0.3 + 0.2 * n_)
        elif t < A and look == 'bw':  # A) reference 11: black-and-white, framed cards pop in, then the colour comes in
            base = push(full[0], t, A); g_ = push(gray[0].resize(full[0].size), t, A); m_ = ease((t - 1.1) / 0.6)
            fr = Image.blend(g_, base, m_).convert('RGBA')
            for j in range(min(2, N - 1)):
                tt = (t - 0.3 - j * 0.3) / 0.35
                if tt > 0 and t < 1.9:
                    c_ = cards[j + 1].resize((max(1, int(cards[j + 1].width * 0.8 * back(tt))), max(1, int(cards[j + 1].height * 0.8 * back(tt)))), Image.BILINEAR)
                    fr.alpha_composite(c_, (60 + j * 600 if j == 0 else SW - c_.width - 60, 620))
            fr = fr.convert('RGB'); d = ImageDraw.Draw(fr)
            typed(d, (SW // 2, 470), 'NEW IN', ImageFont.truetype(FSR, 150), 2 + int(t * 14), anchor='mm', stroke=3)
            if t > A - 0.25: fr = cut_fx(fr, cut, (t - (A - 0.25)) / 0.25, f)
        elif t < A and look == 'collage':  # A) reference 11: tilted photo cards fly in on a light studio wall
            fr = Image.new('RGBA', (SW, SH), (236, 234, 232, 255)); spots = [(40, 260), (560, 200), (300, 640), (20, 1000), (600, 980), (320, 1180)]
            for j, (x, y) in enumerate(spots):
                tt = (t + 0.25 - j * 0.2) / 0.35
                if tt <= 0: continue
                s_ = back(tt); c_ = cards[j % len(cards)]; c_ = c_.resize((max(1, int(c_.width * s_)), max(1, int(c_.height * s_))), Image.BILINEAR)
                fr.alpha_composite(c_, (x + (cards[0].width - c_.width) // 2, y + (cards[0].height - c_.height) // 2))
            fr = fr.convert('RGB'); d = ImageDraw.Draw(fr)
            typed(d, (SW // 2, 140), 'NEW COLLECTION', ImageFont.truetype(FB, 84), 4 + int(t * 24), anchor='mm', stroke=4)
            if t > A - 0.25: fr = cut_fx(fr, cut, (t - (A - 0.25)) / 0.25, f)
        elif t < A:  # A) reference 7: tiles pop in on black around the typed line
            fr = Image.new('RGB', (SW, SH), (8, 8, 10)); slots = [(0, 0), (360, 0), (720, 0), (0, 1280), (360, 1280), (720, 1280)]
            for i, (x, y) in enumerate(slots):
                tt = (t + 0.25 - i * 0.15) / 0.35  # first tile already moving on frame 1 (no empty start)
                if tt <= 0: continue
                s = back(tt); tl = tiles[i % N].resize((max(1, int(352 * s)), max(1, int(632 * s))), Image.BILINEAR)
                fr.paste(tl, (x + 4 + (352 - tl.width) // 2, y + 4 + (632 - tl.height) // 2))
            d = ImageDraw.Draw(fr); sh_ = 4 + int(t * 26)
            typed(d, (SW // 2, 900), 'NEW COLLECTION', fT, sh_, anchor='mm')
            if t > 1.2: typed(d, (SW // 2, 1010), f'{N} colours  |  alvax.in', fT2, int((t - 1.2) * 30), anchor='mm', colourful=False, fill=(235, 235, 235), stroke=0)
            if t > A - 0.25: fr = zoom_blur(fr, (t - (A - 0.25)) / 0.25)
        elif t < A + B:  # B) magazine title on colour 1
            u = t - A; fr = push(full[0], u, B)
            if u < 0.25: fr = cut_fx(fr, cut, 1 - u / 0.25, f, 1 - u / 0.25)
            fr = Image.blend(fr, Image.new('RGB', fr.size, (0, 0, 0)), 0.22); fr = fr.convert('RGBA'); ov = Image.new('RGBA', fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            typed(d, (SW // 2, 700), head, fSm, int(max(0, u - 0.1) * 40), anchor='mm', colourful=False, fill=(255, 236, 200), stroke=0, spacing=6)
            word = kind.split()[0].upper(); typed(d, (SW // 2, 840), word, fBig, int(max(0, u - 0.35) * 16), anchor='mm', stroke=2)
            if u > 0.9: typed(d, (SW // 2, 980), colour_line, fChip2, int((u - 0.9) * 30), anchor='mm', colourful=False, fill='white', stroke=2, spacing=4)
            sparkle(d, SW // 2 - 330, 800, 34, max(0, math.sin((u - 0.6) * 4)) if u > 0.6 else 0)
            sparkle(d, SW // 2 + 330, 880, 22, max(0, math.sin((u - 0.9) * 5)) if u > 0.9 else 0)
            if u > 1.2: d.text((SW // 2, 1500), 'SHOP THE COLLECTION AT ALVAX.IN', font=fSm, fill=(255, 255, 255, int(255 * min(1, (u - 1.2) / 0.3))), anchor='mm')
            fr = Image.alpha_composite(fr, ov).convert('RGB')
            if u > B - 0.3: fr = light_leak(fr, (u - (B - 0.3)) / 0.3, (u - (B - 0.3)) / 0.3)
        elif t < A + B + C:  # C) numbered line-up
            u = t - A - B; k = min(nC, int(u / C1) + 1); w = SW // k; fr = Image.new('RGB', (SW, SH), 0); d = ImageDraw.Draw(fr)
            for i in range(k):
                fr.paste(cover(photos[i], w - (6 if k > 1 else 0), SH, 0.2), (i * w + (3 if k > 1 else 0), 0))
            for i in range(k):
                a = min(1, (u - (i * C1)) / 0.2) if i == k - 1 else 1
                d.text((i * w + w // 2, 1250), str(i + 1), font=fNum if k < 4 else ImageFont.truetype(FB, 110), fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0), anchor='mm') if a > 0.3 else None
            if u < 0.2: fr = light_leak(fr, 1 - u / 0.2, 1)
        elif t < A + B + C + D:  # D) each colour full screen, zoom-blur cuts, chip pops in
            u = t - A - B - C; i = min(N - 1, int(u / per)); v = u - i * per; fr = push(full[i], v, per)
            if v < 0.2 and not (loop and i == 0): fr = cut_fx(fr, cut, 1 - v / 0.2, f, 1 - v / 0.2)
            if v > per - 0.15 and (i < N - 1 or loop): fr = cut_fx(fr, cut, (v - (per - 0.15)) / 0.15, f, (v - (per - 0.15)) / 0.15)
            if i == N - 1 and v > per - 0.35 and not loop: fr = light_leak(fr, (v - (per - 0.35)) / 0.35, (v - (per - 0.35)) / 0.35)
            fr = fr.convert('RGBA'); ov = Image.new('RGBA', fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            s = back((v - 0.12) / 0.3)
            if s > 0.05:
                t1 = names[i].title(); t2 = f'{i + 1}/{N}'; tw = d.textlength(t1, font=fChip) + d.textlength(t2, font=fChip2) + 40
                cw, ch = int((tw + 140) * s), int(120 * s); x1 = (SW - cw) // 2; y1 = 1500 - ch // 2 + 60
                d.rounded_rectangle((x1, y1, x1 + cw, y1 + ch), radius=max(2, ch // 2), fill=(255, 255, 255, 240))
                if s > 0.8:
                    d.ellipse((x1 + 22, y1 + 18, x1 + 106, y1 + 102), fill=hexes[i], outline=(30, 30, 30), width=3)
                    d.text((x1 + 126, y1 + 60), t1, font=fChip, fill=(20, 20, 20), anchor='lm')
                    d.text((x1 + 126 + d.textlength(t1, font=fChip) + 24, y1 + 64), t2, font=fChip2, fill=(120, 120, 120), anchor='lm')
            fr = Image.alpha_composite(fr, ov).convert('RGB')
        else:  # E) end card
            u = t - A - B - C - D; fr = end_img.copy()
            if u < 0.35: fr = Image.blend(push(full[-1], per, per), fr, u / 0.35)
        if loop:
            d = ImageDraw.Draw(fr); h1 = hook or 'KAUNSA COLOUR AAPKA?'; h2 = sub or f'Comment 1 se {N}'
            w1 = d.textlength(h1, font=fH); bw = int(w1) + 80
            # low on the frame (over the skirt/pallu), so the face and the top of the outfit stay clear; chip sits below at ~1500
            d.rounded_rectangle(((SW - bw) // 2, 1250, (SW + bw) // 2, 1370), radius=40, fill=(255, 214, 0))
            d.text((SW // 2, 1311), h1, font=fH, fill=(15, 15, 15), anchor='mm')
            d.text((SW // 2, 1418), h2, font=fH2, fill='white', stroke_width=5, stroke_fill=(0, 0, 0), anchor='mm')
        elif A <= t < A + B + C + D:
            fr.paste(logo, logo_xy, logo)
        fr.paste(wa, (0, 1660), wa)
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg failed')
    return T
