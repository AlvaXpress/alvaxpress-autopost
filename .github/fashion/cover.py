# Reel cover (thumbnail) for @alvax.in: the photo, a soft dark fade at the bottom, a curved gold line of text and a bold headline.
# Everything sits inside the middle 3:4 area, so it still reads in the profile grid (Instagram crops covers to 1080x1440 there).
# Used by the fashion reel; other reels can call: python cover.py <photo> <out.jpg> "<curved line>" "<HEADLINE>"
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FD = os.path.join(HERE, 'fonts')
GOLD = (255, 214, 120)

def arc_text(img, text, font, cx, top_y, radius, fill, shadow=True):
    # letters along the top of a circle (a gentle hump), centred on cx, with the highest point at top_y
    d = ImageDraw.Draw(img); widths = [d.textlength(c, font=font) for c in text]; total = sum(widths) + 3 * (len(text) - 1)
    ang = -total / radius / 2; cy = top_y + radius
    for c, w in zip(text, widths):
        a = ang + (w / 2) / radius
        x, y = cx + radius * math.sin(a), cy - radius * math.cos(a)
        size = int(font.size * 1.8); tile = Image.new('RGBA', (size, size), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
        if shadow: td.text((size / 2 + 2, size / 2 + 3), c, font=font, fill=(0, 0, 0, 150), anchor='mm')
        td.text((size / 2, size / 2), c, font=font, fill=fill, anchor='mm')
        tile = tile.rotate(-math.degrees(a), resample=Image.BICUBIC)
        img.alpha_composite(tile, (int(x - size / 2), int(y - size / 2)))
        ang += (w + 3) / radius

def fit(d, text, path, start, maxw):
    s = start
    while s > 40 and d.textlength(text, font=ImageFont.truetype(path, s)) > maxw: s -= 4
    return ImageFont.truetype(path, s)

def make_cover(photo, out, curve, headline):
    # text goes ABOVE her head (the outfit is never covered): curved gold line, then the headline, on a soft dark fade from the top
    im = Image.open(photo).convert('RGB').resize((1080, 1920), Image.LANCZOS).convert('RGBA')
    fade = Image.new('L', (1, 1920), 0)
    for y in range(1920): fade.putpixel((0, y), int(200 * max(0.0, min(1.0, (560 - y) / 330)) ** 1.2))
    im = Image.composite(Image.new('RGBA', im.size, (18, 12, 16, 255)), im, fade.resize((1080, 1920)))
    arc_text(im, curve, ImageFont.truetype(os.path.join(FD, 'DMSerifDisplay-Italic.ttf'), 62), 540, 246, 700, GOLD)
    d = ImageDraw.Draw(im); hl = headline.upper(); ft = fit(d, hl, os.path.join(FD, 'Poppins-SemiBold.ttf'), 96, 960)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text((540, 398), hl, font=ft, fill=(0, 0, 0, 200), anchor='mm')
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(im).text((540, 392), hl, font=ft, fill='white', anchor='mm')
    im.convert('RGB').save(out, quality=86)

if __name__ == '__main__':
    make_cover(*sys.argv[1:5])
