# Etsy shop banner, 3360x840 (cover photo is CC0)
import os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(ROOT, '..', 'fonts')
NAVY, CREAM, GOLD = (27, 42, 74), (246, 240, 228), (210, 175, 100)
W, H = 3360, 840
src = Image.open(os.path.join(ROOT, '..', 'photos', 'cover-pagoda.jpg')).convert('RGB')
sc = W / src.width
src = src.resize((W, int(src.height * sc)), Image.LANCZOS)
top = int(src.height * 0.30)
im = src.crop((0, top, W, top + H))
ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
for x in range(W):
    dist = abs(x - W / 2) / (W / 2)
    a = int(170 * max(0, 1 - dist * 1.1))
    d.line([(x, 0), (x, H)], fill=NAVY + (a,))
im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
d = ImageDraw.Draw(im)
f1 = ImageFont.truetype(os.path.join(F, 'CormorantGaramond-Medium.ttf'), 190)
f2 = ImageFont.truetype(os.path.join(F, 'CormorantGaramond-MediumItalic.ttf'), 95)
def c(t, y, f, col):
    w = d.textlength(t, font=f)
    d.text(((W - w) / 2 + 4, y + 4), t, font=f, fill=(0, 0, 0))
    d.text(((W - w) / 2, y), t, font=f, fill=col)
c('Mt. Fuji Day Trip Guide', 230, f1, CREAM)
c('8 languages  ·  prices & times checked on official sites & by phone', 480, f2, GOLD)
im.save(os.path.join(ROOT, 'photos', 'shop-banner.jpg'), quality=90)
