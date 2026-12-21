# "Studio" look (desmon 21 Dec 2026 sent a reference reel): clean light-grey studio, the model cut out on it with a soft
# floor shadow, a glowing white silhouette that turns into the model in the first second, kinetic type (small red words
# across the top + one big bold word that blurs in), the model sliding left / right between beats, and a small UI card with
# the colour dots (like the reference's timeline cards). Our own shop photos only; faces are never changed.
import math, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont
FPS = 30; SW, SH = 1080, 1920
RED = (176, 18, 42); INK = (20, 20, 22)
def ease(x): x = max(0.0, min(1.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def back(x): x = max(0.0, min(1.0, x)); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def studio_bg(dark=False):
    g = Image.new('L', (1, 256))
    for y in range(256): g.putpixel((0, y), int((150 if dark else 238) - (30 if dark else 22) * (y / 255) ** 1.4))
    bg = g.resize((SW, SH)).convert('RGB')
    v = Image.new('L', (SW // 4, SH // 4), 0); ImageDraw.Draw(v).ellipse((-SW // 8, SH // 16, SW // 4 + SW // 8, SH // 4), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(40)).resize((SW, SH))
    return Image.composite(bg, Image.new('RGB', (SW, SH), (190, 190, 192) if not dark else (110, 110, 114)), v)

def fit_cut(cut, h=1180):
    s = h / cut.height; return cut.resize((max(1, round(cut.width * s)), h), Image.LANCZOS)

def shadow(w):
    sh = Image.new('L', (w + 200, 140), 0); ImageDraw.Draw(sh).ellipse((60, 40, w + 140, 110), fill=120)
    return sh.filter(ImageFilter.GaussianBlur(22))

def blur_word(size, text, font, k, fill=INK):
    layer = Image.new('RGBA', size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    d.text((size[0] // 2, size[1] // 2), text, font=font, fill=fill + (255,), anchor='mm', stroke_width=3, stroke_fill=fill)
    if k < 1: layer = layer.filter(ImageFilter.GaussianBlur((1 - k) * 14))
    a = layer.split()[3].point(lambda p: int(p * min(1, 0.25 + 0.75 * k))); layer.putalpha(a)
    return layer

def render(out, cuts, names, hexes, fonts, top_words, big_word, end_words=('Follow', '@alvax.in', 'for more')):
    """cuts: RGBA cut-outs of the model (one per colour). Returns the length in seconds."""
    FB, FM = fonts; N = len(cuts)
    fBig = ImageFont.truetype(FB, 132); fSm = ImageFont.truetype(FM, 46); fChip = ImageFont.truetype(FM, 34)
    BG = studio_bg(); BGD = studio_bg(dark=True)
    ims = [fit_cut(c) for c in cuts]
    A = 1.0; PER = max(1.3, min(2.2, 7.0 / N)); E = 1.4; T = A + PER * N + E; nf = int(T * FPS)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{SW}x{SH}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    glow = []
    for im in ims[:1]:
        a = im.split()[3]; white = Image.new('RGBA', im.size, (255, 255, 255, 0)); white.putalpha(a)
        g = Image.new('RGBA', im.size, (255, 255, 255, 0)); g.putalpha(a.filter(ImageFilter.GaussianBlur(18)))
        glow = [white, g]
    FOOT = 1690  # where the feet stand
    def place(fr, im, cx):
        x = int(cx - im.width / 2); y = FOOT - im.height
        sh = shadow(im.width); fr.paste((0, 0, 0), (x - 100, FOOT - 70), sh.point(lambda v: v // 2))
        fr.paste(im, (x, y), im)
    def tops(d, words, t0, t):
        xs = [90, SW // 2, SW - 90]; an = ['lm', 'mm', 'rm']
        for j, w in enumerate(words[:3]):
            k = (t - t0 - j * 0.12) / 0.18
            if k > 0: d.text((xs[j], 150), w, font=fSm, fill=RED + (int(255 * min(1, k)),), anchor=an[j])
        for x in (36, SW - 36): d.regular_polygon((x, 205, 13), 4, rotation=45, outline=(70, 70, 70))
    for f in range(nf):
        t = f / FPS
        if t < A:  # glowing silhouette on darker grey, then the model appears
            k = ease(t / A); fr = Image.blend(BGD, BG, ease((t - 0.55) / 0.45)).convert('RGBA')
            im = ims[0]; x = SW // 2 - im.width // 2; y = FOOT - im.height
            if t < 0.75:
                fr.alpha_composite(glow[1], (x, y)); fr.alpha_composite(glow[1], (x, y)); fr.alpha_composite(glow[0], (x, y))
            if t > 0.55:
                m = im.copy()
                if t <= 0.75: m.putalpha(im.split()[3].point(lambda v, a_=(t - 0.55) / 0.2: int(v * a_)))
                fr.alpha_composite(m, (x, y))
            d = ImageDraw.Draw(fr); tops(d, top_words, 0, t)
            fr = fr.convert('RGB')
        elif t < A + PER * N:
            u = t - A; i = min(N - 1, int(u / PER)); v = u - i * PER
            side = [0, -1, 1][i % 3] if N > 1 else 0
            prev = [0, -1, 1][(i - 1) % 3] if i else 0
            cx = SW // 2 + 170 * (prev + (side - prev) * ease(v / 0.35))
            fr = BG.copy().convert('RGBA'); place(fr, ims[i], cx)
            if v < 0.08 and i: fr = Image.blend(fr, Image.new('RGBA', fr.size, (255, 255, 255, 255)), 0.5 * (1 - v / 0.08))
            d = ImageDraw.Draw(fr)
            tops(d, (top_words if i == 0 else ['colour', f'{i + 1} of {N}', 'aapka?']), A + i * PER if i else 0, t)
            word = big_word if i == 0 and v < PER * 0.5 else names[i].upper()
            kk = ease((v - (0 if word == big_word else PER * 0.5 if i == 0 else 0.05)) / 0.3)
            fr.alpha_composite(blur_word((SW, 200), word, fBig if len(word) < 12 else ImageFont.truetype(FB, 96), kk), (0, 210))
            # colour UI card on the side away from the model
            cw, ch = 380, 150; cxp = 70 if cx > SW // 2 - 10 else SW - 70 - cw; cy = 760 + int(40 * (1 - back(min(1, v / 0.3))))
            card = Image.new('RGBA', (cw + 40, ch + 40), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
            cd.rounded_rectangle((20, 26, cw + 20, ch + 26), radius=22, fill=(0, 0, 0, 40)); card = card.filter(ImageFilter.GaussianBlur(8)); cd = ImageDraw.Draw(card)
            cd.rounded_rectangle((20, 20, cw + 20, ch + 20), radius=22, fill=(255, 255, 255, 245))
            cd.text((44, 52), 'COLOURS', font=fChip, fill=(120, 120, 120), anchor='lm')
            step = min(64, (cw - 40) // max(1, N))
            for j in range(N):
                r_ = 24 if j == i else 17; xx = 50 + j * step; yy = 118
                cd.ellipse((xx - r_ + 14, yy - r_, xx + r_ + 14, yy + r_), fill=hexes[j], outline=RED if j == i else (200, 200, 200), width=4 if j == i else 2)
            fr.alpha_composite(card, (cxp - 20, cy - 20))
            fr = fr.convert('RGB')
        else:  # end: the first look again, big alvax.in
            u = t - A - PER * N; fr = BG.copy().convert('RGBA'); place(fr, ims[0], SW // 2)
            d = ImageDraw.Draw(fr); tops(d, list(end_words), A + PER * N, t)
            fr.alpha_composite(blur_word((SW, 200), 'alvax.in', fBig, ease(u / 0.3), RED), (0, 210))
            fr = fr.convert('RGB')
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg failed')
    return T
