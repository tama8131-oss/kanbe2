"""Etsy listing photos (2000x1500) from the guide PDFs."""
import subprocess, sys, os, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
EN = os.path.join(REPO, 'mt-fuji-guide-by-language', 'Mt-Fuji-Guide-English.pdf')
ALL = os.path.join(REPO, 'mt-fuji-guide-8languages-v0.9.pdf')
F = os.path.join(ROOT, '..', 'fonts')
OUT = os.path.join(ROOT, 'photos')
W, H = 2000, 1500
NAVY, CREAM, RED, GOLD = (27, 42, 74), (246, 240, 228), (190, 50, 40), (184, 150, 80)
tmp = tempfile.mkdtemp()

def page(pdf, n):
    p = os.path.join(tmp, f'{os.path.basename(pdf)}-{n}')
    subprocess.run(['pdftoppm', '-r', '220', '-png', '-singlefile', '-f', str(n), '-l', str(n), pdf, p], check=True)
    return Image.open(p + '.png').convert('RGB')

def font(name, size): return ImageFont.truetype(os.path.join(F, name), size)

def shadowed(canvas, img, xy):
    x, y = xy
    sh = Image.new('RGBA', (img.width + 80, img.height + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([40, 50, 40 + img.width, 50 + img.height], fill=(0, 0, 0, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    canvas.paste(sh, (x - 40, y - 40), sh)
    canvas.paste(img, (x, y))

def fit(img, h):
    return img.resize((round(img.width * h / img.height), h), Image.LANCZOS)

def text_block(d, x, y, lines, maxw):
    for f, s, col, gap in lines:
        words, line = s.split(' '), ''
        for w in words:
            t = (line + ' ' + w).strip()
            if d.textlength(t, font=f) > maxw and line:
                d.text((x, y), line, font=f, fill=col); y += f.size + 14; line = w
            else: line = t
        d.text((x, y), line, font=f, fill=col); y += f.size + gap
    return y

def base(dark=False):
    im = Image.new('RGB', (W, H), NAVY if dark else CREAM)
    d = ImageDraw.Draw(im)
    d.rectangle([30, 30, W - 30, H - 30], outline=GOLD, width=4)
    return im, d

def feature(fname, pages, num, title, sub, bullets=()):
    im, d = base()
    if len(pages) > 1:
        d.text((110, 90), num, font=font('CormorantGaramond-SemiBoldItalic.ttf', 80), fill=RED)
        d.text((250, 85), title, font=font('ShipporiMincho-ExtraBold.ttf', 80), fill=NAVY)
        text_block(d, 110, 210, [(font('CormorantGaramond-Medium.ttf', 52), sub, (70, 70, 70), 0)], W - 220)
        imgs = [fit(p, 1060) for p in pages]
        x = (W - sum(i.width for i in imgs) - 80 * (len(imgs) - 1)) // 2
        for i in imgs:
            shadowed(im, i, (x, 380)); x += i.width + 80
        im.save(os.path.join(OUT, fname), quality=92)
        return
    imgs = [fit(p, 1240) for p in pages]
    x = W - 110 - sum(i.width for i in imgs) - 60 * (len(imgs) - 1)
    for i in imgs:
        shadowed(im, i, (x, 130)); x += i.width + 60
    left_w = W - 110 - sum(i.width for i in imgs) - 60 * (len(imgs) - 1) - 230
    d.text((110, 150), num, font=font('CormorantGaramond-SemiBoldItalic.ttf', 90), fill=RED)
    y = text_block(d, 110, 290, [(font('ShipporiMincho-ExtraBold.ttf', 84), title, NAVY, 50),
                                 (font('CormorantGaramond-Medium.ttf', 58), sub, (70, 70, 70), 40)], left_w)
    for b in bullets:
        y = text_block(d, 110, y, [(font('CormorantGaramond-Medium.ttf', 52), '· ' + b, NAVY, 18)], left_w)
    im.save(os.path.join(OUT, fname), quality=92)

def main():
    os.makedirs(OUT, exist_ok=True)
    # 1 cover / hero
    im, d = base(dark=True)
    cov = fit(page(EN, 1), 1300)
    # phone frame
    pw, ph = cov.width + 60, cov.height + 140
    px, py = W - pw - 150, (H - ph) // 2
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=70, fill=(15, 15, 18))
    im.paste(cov, (px + 30, py + 70))
    y = text_block(d, 110, 200, [
        (font('ShipporiMincho-ExtraBold.ttf', 96), 'Mt. Fuji Day Trip from Tokyo', CREAM, 40),
        (font('CormorantGaramond-SemiBoldItalic.ttf', 64), 'First time? No worries!', GOLD, 60),
    ], px - 220)
    for b in ['8 languages in one PDF', 'Made for your phone', 'Winter 2026 update',
              'Prices & times checked on official sites and by phone']:
        y = text_block(d, 110, y, [(font('CormorantGaramond-Medium.ttf', 58), '· ' + b, CREAM, 22)], px - 220)
    im.save(os.path.join(OUT, '01-cover.jpg'), quality=92)

    feature('02-know-before.jpg', [page(EN, 3)], '01', 'Avoid easy mistakes',
            'Things travelers and quick online answers often get wrong, all checked before printing.')
    feature('03-course-finder.jpg', [page(EN, 4)], '02', 'Which plan is right for you?',
            'Answer a few simple questions and the chart shows you a ready-made course.')
    feature('04-languages.jpg', [page(ALL, 2)], '03', '8 languages, 1 PDF',
            'Tap your language and jump straight to it.',
            ['English, Korean, Chinese (Traditional & Simplified), Thai, Vietnamese, Malay and Japanese'])
    feature('05-places.jpg', [page(EN, 17), page(EN, 20)], '04', '8 must-see places',
            'Photos, access, prices and hours, plus a QR code that opens directions in Google Maps.')
    feature('06-quick-map.jpg', [page(EN, 34)], '05', 'Simple transfer map',
            'How to get from Kawaguchiko Station to each place, with travel times.')
    feature('07-courses.jpg', [page(EN, 25), page(EN, 26)], '06', '3 model courses',
            'Easy first-timer day, photo-lover day, and a rainy-day plan.')
    feature('08-booking.jpg', [page(EN, 32)], '07', 'Book with official links',
            'Tap or scan to open the official booking and timetable sites.')

if __name__ == '__main__':
    main()
