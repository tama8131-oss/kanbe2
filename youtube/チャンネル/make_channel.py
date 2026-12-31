"""チャンネルのアイコンと横長画像を作る。使い方: python3 youtube/チャンネル/make_channel.py"""
import sys, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"富士山の県境/images"))
from make_images import C, fuji, NAVY, NAVY2, CREAM, CREAM2, RED, PAPER, mix

def pin(c, x, y, r, col=RED):
    """地図の目印。中に「？」。y は丸の中心、先は下"""
    a = math.radians(38); tip = (x, y+r*1.75)
    c.poly([(x-r*math.cos(a), y+r*math.sin(a)), tip, (x+r*math.cos(a), y+r*math.sin(a))], col); c.circ(x, y, r, col)
    c.circ(x, y, r*.74, PAPER); c.text(x, y, "？", r*1.22, NAVY)

def contours(c, x, y, n, step, col, sx=1.0):
    for i in range(n, 0, -1):
        pts = [(x+sx*i*step*(1+.07*math.sin(3*t+i*.5)+.05*math.sin(5*t+1))*math.cos(t), y+i*step*(1+.06*math.cos(2*t+i*.4))*math.sin(t)) for t in [k*math.tau/160 for k in range(161)]]
        c.line(pts, col, 4)

def icon():
    c = C(800, 800, NAVY, strip=False); contours(c, 400, 560, 9, 62, mix(NAVY, NAVY2, .9)); pin(c, 400, 318, 205); return c.done()

def banner():
    c = C(2560, 1440, CREAM, strip=False); contours(c, 1280, 720, 22, 78, CREAM2, 1.5)
    # どの機種でも見えるのは真ん中の 1546×423 だけ
    pin(c, 690, 672, 98)
    c.text(860, 672, "なぜの地図室", 158, NAVY, a="l"); c.text(868, 830, "見慣れた地図の「なぜ？」を、図解でひもとく", 52, NAVY, "b", "l")
    return c.done()

if __name__ == "__main__":
    icon().save(HERE/"アイコン.png"); banner().save(HERE/"横長画像.png")
