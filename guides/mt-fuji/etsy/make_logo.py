# Etsy shop logo (shop icon), 1000x1000
import os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(ROOT, '..', 'fonts')
NAVY, CREAM, RED, GOLD = (27, 42, 74), (246, 240, 228), (190, 50, 40), (184, 150, 80)
S = 1000
im = Image.new('RGB', (S, S), NAVY)
d = ImageDraw.Draw(im)
d.rectangle([40, 40, S-41, S-41], outline=GOLD, width=8)
# red sun
d.ellipse([560, 170, 760, 370], fill=RED)
# Mt Fuji
base, top = 640, 250
left, right = 150, 850
d.polygon([(left, base), (430, top), (570, top), (right, base)], fill=(90, 120, 170))
# snow cap
d.polygon([(430, top), (570, top), (640, 345), (600, 325), (560, 355), (510, 320), (460, 355), (420, 325), (365, 345)], fill=CREAM)
d.line([(110, base), (890, base)], fill=GOLD, width=6)
f1 = ImageFont.truetype(os.path.join(F, 'CormorantGaramond-Medium.ttf'), 190)
f2 = ImageFont.truetype(os.path.join(F, 'CormorantGaramond-Medium.ttf'), 70)
def c(t, y, f, col):
    w = d.textlength(t, font=f); d.text(((S-w)/2, y), t, font=f, fill=col)
c('Tama', 655, f1, CREAM)
c('J A P A N   G U I D E S', 860, f2, GOLD)
im.save(os.path.join(ROOT, 'photos', 'shop-logo.jpg'), quality=92)
