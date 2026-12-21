"""Etsy listing photos v3 (2000x1500). Usage: python3 make_photos_v3.py <English.pdf> <8languages.pdf> <out_dir> <phone.pdf> <phone_screenshot.png>"""
import subprocess, sys, os, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
EN, ALL, OUT, PHONE = sys.argv[1:5]
W, H = 2000, 1500
NAVY, CREAM, RED, GOLD, INK = (31, 42, 68), (247, 243, 236), (196, 71, 58), (214, 178, 110), (38, 35, 31)
tmp = tempfile.mkdtemp()
def F(bold, size):
    import glob
    name = 'NotoSans-Bold.ttf' if bold else 'NotoSans-Regular.ttf'
    return ImageFont.truetype(glob.glob(f'/usr/share/fonts/**/{name}', recursive=True)[0], size)
def page(pdf, n):
    p = os.path.join(tmp, f'{os.path.basename(pdf)}-{n}')
    subprocess.run(['pdftoppm', '-r', '220', '-png', '-singlefile', '-f', str(n), '-l', str(n), pdf, p], check=True)
    return Image.open(p + '.png').convert('RGB')
def fit(img, h): return img.resize((round(img.width * h / img.height), h), Image.LANCZOS)
def shadowed(c, img, x, y):
    sh = Image.new('RGBA', (img.width + 80, img.height + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([40, 50, 40 + img.width, 50 + img.height], fill=(0, 0, 0, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(18)); c.paste(sh, (x - 40, y - 40), sh); c.paste(img, (x, y))
def wrap(d, x, y, s, f, col, maxw, gap=12):
    line = ''
    for w in s.split(' '):
        t = (line + ' ' + w).strip()
        if d.textlength(t, font=f) > maxw and line:
            d.text((x, y), line, font=f, fill=col); y += f.size + gap; line = w
        else: line = t
    d.text((x, y), line, font=f, fill=col); return y + f.size + gap
def phone(c, d, img, x, y, h):
    s = fit(img, h); pw, ph = s.width + 50, s.height + 120
    d.rounded_rectangle([x, y, x + pw, y + ph], radius=60, fill=(18, 18, 22)); c.paste(s, (x + 25, y + 60)); return pw
def feature(fname, pages, num, title, sub):
    c = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(c)
    if len(pages) > 1:
        d.text((100, 80), num, font=F(True, 80), fill=RED)
        d.text((240, 70), title, font=F(True, 88), fill=NAVY)
        wrap(d, 100, 200, sub, F(False, 50), (80, 74, 66), W - 200)
        hh = min(1080, int((W - 200 - 80 * (len(pages) - 1)) / len(pages) * pages[0].height / pages[0].width))
        imgs = [fit(p, hh) for p in pages]
        x = (W - sum(i.width for i in imgs) - 80 * (len(imgs) - 1)) // 2
        for i in imgs: shadowed(c, i, x, 340); x += i.width + 80
        c.save(os.path.join(OUT, fname), quality=92); return
    imgs = [fit(p, 1300) for p in pages]
    x = W - 90 - sum(i.width for i in imgs) - 50 * (len(imgs) - 1); left = x - 150
    for i in imgs: shadowed(c, i, x, 100); x += i.width + 50
    d.text((100, 130), num, font=F(True, 90), fill=RED)
    y = wrap(d, 100, 270, title, F(True, 92), NAVY, left - 100, 16) + 30
    wrap(d, 100, y, sub, F(False, 52), (80, 74, 66), left - 100)
    c.save(os.path.join(OUT, fname), quality=92)
os.makedirs(OUT, exist_ok=True)
# 1 hero: readable at thumbnail size
c = Image.new('RGB', (W, H), NAVY); d = ImageDraw.Draw(c)
import pymupdf
LB = next(i + 1 for i, pg in enumerate(pymupdf.open(PHONE)) if 'Remember the last bus' in ' '.join(pg.get_text().split()))
hp = fit(Image.open(sys.argv[5]).convert('RGB'), 1160); PX = W - hp.width - 50 - 90; pw = phone(c, d, hp, PX, 110, 1160); TW = PX - 160
d.text((100, 120), 'MT. FUJI DAY TRIP', font=F(True, 50), fill=GOLD)
y = wrap(d, 100, 200, 'From Tokyo, without the stress', F(True, 104), CREAM, TW, 10) + 50
for b in ['Last loop bus times', 'Fares & times checked on official sites and by phone', 'Read on your phone or print']:
    d.ellipse([100, y + 18, 136, y + 54], fill=RED); y = wrap(d, 170, y, b, F(True, 58), CREAM, TW - 70, 8) + 26
d.text((100, H - 150), 'Winter 2026–27 · PDF · 8 languages', font=F(False, 46), fill=GOLD)
c.save(os.path.join(OUT, '01-hero.jpg'), quality=92)
feature('02-last-bus.jpg', [page(EN, 15)], '01', "Don't miss the last bus", 'First and last loop buses for all three lines, so you can plan your way back.')
feature('03-train-times.jpg', [page(EN, 8), page(EN, 9)], '02', 'Tokyo to the lake', 'Fuji Excursion train: times, fares, and which side to sit on to see Mt. Fuji.')
feature('04-course-finder.jpg', [page(EN, 4)], '03', 'Find your plan fast', 'Answer a few questions and the chart picks a ready-made course for you.')
feature('05-know-before.jpg', [page(EN, 3)], '04', 'Avoid easy mistakes', 'The things quick online answers often get wrong, checked with the operators.')
feature('06-places.jpg', [page(EN, 17), page(EN, 20)], '05', '8 places worth your time', 'Access, prices and hours, plus a QR code for directions in Google Maps.')
feature('07-courses.jpg', [page(EN, 25), page(EN, 27)], '06', '3 ready-made courses', 'First-timer day, photo day, and a rainy-day plan.')
feature('08-quick-map.jpg', [page(EN, 34)], '07', 'One simple map', 'How to reach each place from Kawaguchiko Station, with travel times.')
feature('09-booking.jpg', [page(EN, 32)], '08', 'Official links in one place', 'Scan or tap to open official booking and timetable sites.')
feature('10-languages.jpg', [page(ALL, 105), page(ALL, 3), page(ALL, 37), page(ALL, 139)], '09', '8 languages in 1 PDF', 'English, Korean, Traditional & Simplified Chinese, Thai, Vietnamese, Malay, Japanese.')
print('done')
