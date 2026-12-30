# -*- coding: utf-8 -*-
"""富士山の県境：全場面の絵とサムネ、timeline.json、一覧画像を作り直すスクリプト
使い方:  python3 make_images.py [一覧画像の保存先フォルダ]
時間は 03_台本.md の文字数と【間】から計算している（録音前の目安）。"""
import json, math, re, sys
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from shapely.geometry import shape, Polygon, LineString, Point, box
from shapely.ops import unary_union, linemerge
from shapely.affinity import affine_transform

OUT = Path(__file__).resolve().parent
PROJ = OUT.parent
MAT = PROJ.parent / "素材"
FONT = {"k": MAT / "書体/NotoSansJP_900Black.ttf", "b": MAT / "書体/NotoSansJP_700Bold.ttf"}
S = 2                       # 2倍で描いて縮める
W, H, SAFE = 1920, 1080, 880  # SAFEより下は字幕の場所

# ---- 色の決まり ----
NAVY, NAVY2 = "#1F2E4A", "#31476B"
CREAM, CREAM2, PAPER = "#F6EFE0", "#EADFC8", "#FFFBF2"
RED = "#C8452F"             # 朱色＝「決まっていない」のしるし
SHIZ, YAMA = "#2F7F70", "#7F60A4"   # 静岡・山梨（同じ明るさ）
SHIZ_L, YAMA_L = "#BFD8CF", "#D3C8DF"
GRAY, LAND, SEA = "#8C8878", "#E9E1CF", "#CBD6DB"
SNOW, SNOW_S = "#FFFDF7", "#C8D2DE"
CREDIT = "国土地理院『地球地図日本』を加工して作成"
WARN = []

def rgb(c): return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))
def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return "#%02X%02X%02X" % tuple(round(x+(y-x)*t) for x, y in zip(a, b))
@lru_cache(None)
def font(w, px): return ImageFont.truetype(str(FONT[w]), px)


class C:
    """絵の板。座標は仕上がりのピクセルで渡す"""
    def __init__(s, w=W, h=H, bg=CREAM, strip=True):
        s.w, s.h, s.safe = w, h, SAFE if strip else h
        s.im = Image.new("RGB", (w*S, h*S), bg); s.d = ImageDraw.Draw(s.im); s.tb = []
        s.strip = strip
    def p(s, pts): return [(x*S, y*S) for x, y in pts]
    def poly(s, pts, fill): s.d.polygon(s.p(pts), fill=fill)
    def geom(s, g, fill):
        if g.is_empty: return
        for q in getattr(g, "geoms", [g]):
            if q.geom_type != "Polygon": continue
            s.poly(q.exterior.coords, fill)
    def line(s, pts, fill, w=6):
        s.d.line(s.p(pts), fill=fill, width=int(w*S), joint="curve")
        for x, y in (pts[0], pts[-1]): s.circ(x, y, w/2, fill)
    def circ(s, x, y, r, fill=None, ol=None, w=0):
        s.d.ellipse([(x-r)*S, (y-r)*S, (x+r)*S, (y+r)*S], fill=fill, outline=ol, width=int(w*S))
    def rr(s, x0, y0, x1, y1, r=20, fill=None, ol=None, w=0):
        s.d.rounded_rectangle([x0*S, y0*S, x1*S, y1*S], r*S, fill=fill, outline=ol, width=int(w*S))
    def dash_rr(s, x0, y0, x1, y1, col, w=6, n=26):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            s.dash([a, b], col, w, n)
    def dash(s, pts, col, w=6, n=26, gap=None):
        L = LineString(pts); gap = gap or n*.8; d = 0
        while d < L.length:
            a, b = d, min(d+n, L.length)
            seg = [L.interpolate(a)] + [Point(q) for q in L.coords if a < L.project(Point(q)) < b] + [L.interpolate(b)]
            s.line([(q.x, q.y) for q in seg], col, w); d += n+gap
    def text(s, x, y, t, size=80, col=NAVY, w="k", a="m", sw=0, sc=None):
        """x,yは文字のかたまりの中心（a=l なら左端、r なら右端）"""
        f = font(w, int(size*S))
        l, tp, r, b = s.d.textbbox((0, 0), t, font=f, anchor="ls")
        ox = {"m": -(l+r)/2, "l": -l, "r": -r}[a]
        asc = size*S*.76; oy = asc/2+size*S*.04
        s.d.text((x*S+ox, y*S+oy), t, font=f, fill=col, anchor="ls", stroke_width=int(sw*S), stroke_fill=sc)
        bb = [(x*S+ox+l)/S, (y*S+oy+tp)/S, (x*S+ox+r)/S, (y*S+oy+b)/S]
        if bb[0] < 24 or bb[1] < 16 or bb[2] > s.w-24 or bb[3] > s.safe-6: WARN.append(("はみ出し", t, [round(v) for v in bb]))
        for t2, b2 in s.tb:
            if min(bb[2], b2[2])-max(bb[0], b2[0]) > 2 and min(bb[3], b2[3])-max(bb[1], b2[1]) > 2: WARN.append(("重なり", t, t2))
        s.tb.append((t, bb)); return bb
    def soft(s, g, col, blur, alpha=1.0):
        """ぼかした面を重ねる"""
        m = Image.new("L", s.im.size, 0); d = ImageDraw.Draw(m)
        for q in getattr(g, "geoms", [g]): d.polygon(s.p(q.exterior.coords), fill=int(255*alpha))
        m = m.filter(ImageFilter.GaussianBlur(blur*S))
        s.im.paste(Image.new("RGB", s.im.size, col), (0, 0), m); s.d = ImageDraw.Draw(s.im)
    def done(s):
        if s.strip: s.d.rectangle([0, SAFE*S, W*S, H*S], fill=NAVY)
        return s.im.resize((s.w, s.h), Image.LANCZOS)


# ================= 部品 =================
A = .052                                         # 山頂の平らな所の半分の幅
def prof(t):
    """山の輪かく。tは-1〜1、戻り値は高さ0〜1（東から見た向き：左が南、右が北）"""
    u = abs(t)
    if u <= A:
        ks = [(-A, .962), (-.036, .985), (-.024, 1.0), (-.010, .978), (.004, .970), (.020, .986), (.034, .980), (A, .962)]
        for (a, ha), (b, hb) in zip(ks, ks[1:]):
            if a <= t <= b: return ha+(hb-ha)*(t-a)/(b-a)
    h = .962*((1-u)/(1-A))**1.72
    h += .004*math.sin(t*61)*min(1, (u-A)*12)*(1-u)
    if t < 0: h += .030*math.exp(-((t+.285)/.030)**2) + .012*math.exp(-((t+.33)/.05)**2)   # 宝永山のふくらみ
    return h
def halfw(h):
    return 1-(1-A)*(max(h, 0)/.962)**(1/1.72) if h < .962 else A*.8

def fuji(c, cx=960, base=SAFE, w=1960, h=520, dim=0, lit=None, ground=True, sky=True):
    X = lambda t: cx+t*w/2
    Y = lambda k: base-k*h
    rad = lambda s_, k: (X(s_*halfw(k)), Y(k))
    if sky: c.circ(cx, base-h*.80, h*.62, CREAM2)
    ts = [i/300 for i in range(-300, 301)]
    ts = sorted(set(ts+[-A, -.036, -.024, -.010, .004, .020, .034, A]))
    body = Polygon([(X(t), Y(prof(t))) for t in ts]+[(X(1), Y(-.02)), (X(-1), Y(-.02))]).buffer(0)
    ks = [(.10, 1.05), (.16, .93), (.06, .86), (.20, .77), (.10, .70), (.26, .60), (.15, .52), (.30, .41), (.20, .33), (.34, .22), (.27, .13), (.42, .05), (.40, -.02)]
    shade = Polygon([rad(a, b) for a, b in ks]+[(X(1.1), Y(-.02)), (X(1.1), Y(1.1))]).buffer(0).intersection(body)
    tips = [(-1.15, .66), (-.93, .55), (-.80, .68), (-.67, .50), (-.55, .66), (-.44, .57), (-.34, .71), (-.20, .47), (-.08, .67),
            (.04, .56), (.14, .70), (.27, .50), (.39, .67), (.50, .58), (.60, .71), (.74, .52), (.84, .66), (.94, .57), (1.15, .67)]
    snow = Polygon([rad(a, b) for a, b in tips]+[(X(.3), Y(1.1)), (X(-.3), Y(1.1))]).buffer(0).intersection(body)
    q = lambda col: mix(col, CREAM2, dim)
    c.geom(body, q(NAVY2)); c.geom(shade, q(NAVY))
    for s0, k0, k1, wd in ((-.62, .46, .10, .035), (-.36, .50, .14, .03), (-.12, .42, .06, .035), (.10, .50, .20, .03)):   # 谷すじ
        c.poly([rad(s0, k0), rad(s0-wd, (k0+k1)/2), rad(s0-.02, k1), rad(s0+wd, (k0+k1)/2)], q(mix(NAVY2, NAVY, .55)))
    c.geom(snow, q(SNOW)); c.geom(snow.intersection(shade), q(SNOW_S))
    if ground:
        g = [(0, base+4)]+[(x, base-16-9*math.sin(x/170)-6*math.sin(x/61+1)) for x in range(0, W+1, 12)]+[(W, base+4)]
        c.poly(g, q(NAVY))
    return dict(X=X, Y=Y, rad=rad, body=body, top=(X(-.024), Y(1)))

def tag(c, x, y, t, col, size=84, w=340, h=132, fg=PAPER):
    c.rr(x-w/2, y-h/2, x+w/2, y+h/2, 22, fill=col); c.text(x, y, t, size, fg)
def prefs(c, y=440, dx=640, size=84, w=340, h=132):
    """2つの県はいつも同じ大きさ・同じ高さ。静岡が左、山梨が右"""
    tag(c, 960-dx, y, "静岡県", SHIZ, size, w, h); tag(c, 960+dx, y, "山梨県", YAMA, size, w, h)

def torii(c, x, base, h, col=RED):
    u = h/100
    P = lambda a, b: (x+a*u, base-b*u)
    c.poly([P(-62, 100), P(-54, 88), P(54, 88), P(62, 100), P(30, 95.5), P(-30, 95.5)], NAVY)
    c.poly([P(-55, 89), P(-52, 80), P(52, 80), P(55, 89)], col)
    c.poly([P(-46, 66), P(-46, 58), P(46, 58), P(46, 66)], col)
    c.poly([P(-5, 81), P(-5, 65), P(5, 65), P(5, 81)], col)
    for s_ in (-1, 1):
        c.poly([P(s_*28, 81), P(s_*37, 81), P(s_*42, 0), P(s_*32, 0)], col)
        c.poly([P(s_*30, 7), P(s_*44, 7), P(s_*44, 0), P(s_*30, 0)], NAVY)

def post(c, x, base, h):
    u = h/100
    c.poly([(x-70*u, base), (x-70*u, base-62*u), (x+70*u, base-62*u), (x+70*u, base)], PAPER)
    c.poly([(x-82*u, base-60*u), (x-60*u, base-92*u), (x+60*u, base-92*u), (x+82*u, base-60*u)], RED)
    c.rr(x-14*u, base-40*u, x+14*u, base, 2, fill=NAVY)
    for d in (-44, 44): c.rr(x+(d-13)*u, base-42*u, x+(d+13)*u, base-18*u, 2, fill=SEA)
    c.circ(x, base-76*u, 22*u, PAPER)
    for yy in (-86, -77): c.line([(x-11*u, base+yy*u), (x+11*u, base+yy*u)], RED, 4*u)
    c.line([(x, base-77*u), (x, base-63*u)], RED, 4*u)
    c.d.line(c.p([(x-70*u, base), (x-70*u, base-60*u)]), fill=NAVY, width=int(2*S)); c.d.line(c.p([(x+70*u, base), (x+70*u, base-60*u)]), fill=NAVY, width=int(2*S))

def office(c, x, base, h, col=NAVY):
    u = h/100
    c.poly([(x-80*u, base-66*u), (x, base-100*u), (x+80*u, base-66*u)], col)
    c.poly([(x-74*u, base-62*u), (x+74*u, base-62*u), (x+74*u, base-54*u), (x-74*u, base-54*u)], col)
    for i in range(5): c.poly([(x+(-62+i*28)*u, base-52*u), (x+(-50+i*28)*u, base-52*u), (x+(-50+i*28)*u, base-10*u), (x+(-62+i*28)*u, base-10*u)], col)
    c.poly([(x-84*u, base-8*u), (x+84*u, base-8*u), (x+84*u, base), (x-84*u, base)], col)

def transit(c, x, base, h, col, face=1):
    """測量の道具"""
    u = h/100
    for d in (-30, 0, 30): c.line([(x, base-62*u), (x+d*u, base)], NAVY, 5*u)
    c.rr(x-15*u, base-70*u, x+15*u, base-62*u, 2*u, fill=NAVY)
    c.rr(x-12*u, base-96*u, x+12*u, base-70*u, 4*u, fill=col)
    a, b = sorted((x-20*u*face, x+30*u*face)); c.rr(a, base-90*u, b, base-77*u, 4*u, fill=NAVY)
    c.circ(x+30*u*face, base-83.5*u, 7.5*u, CREAM2, NAVY, 2*u)

def book(c, x, y, w, h):
    c.rr(x-w/2-16, y-h/2+6, x+w/2+16, y+h/2+22, 14, fill=NAVY)
    for s_ in (-1, 1):
        c.poly([(x, y-h/2+16), (x+s_*w*.25, y-h/2-6), (x+s_*w/2, y-h/2+4), (x+s_*w/2, y+h/2), (x+s_*w*.25, y+h/2-10), (x, y+h/2+12)], PAPER if s_ < 0 else CREAM2)
    c.line([(x, y-h/2+18), (x, y+h/2+8)], GRAY, 3)

def person(c, x, base, h, col):
    """顔のない人の形"""
    u = h/100
    c.circ(x, base-78*u, 19*u, col)
    c.d.pieslice([(x-36*u)*S, (base-54*u)*S, (x+36*u)*S, (base+54*u)*S], 180, 360, fill=col)

def timeline(c, marks, on, y=600, x0=260, x1=1660, upto=None):
    """marks=[(文字, 位置0〜1)]"""
    X = lambda k: x0+(x1-x0)*k
    c.line([(120, y), (1800, y)], CREAM2, 14)
    if upto is not None: c.line([(120, y), (X(upto), y)], NAVY, 14)
    for t, k in marks:
        if t == on: c.circ(X(k), y, 40, RED); c.circ(X(k), y, 16, PAPER); c.text(X(k), y+110, t, 92, RED)
        else: c.circ(X(k), y, 22, NAVY); c.text(X(k), y+100, t, 60, NAVY)
    return X

def two_cards(c, dx=430, q=False, apart=False, y0=170, y1=740):
    """「持ち主」と「何県」の札"""
    for s_, head in ((-1, "持ち主"), (1, "何県")):
        x = 960+s_*dx; hot = s_ > 0 and q
        c.rr(x-340, y0, x+340, y1, 28, fill=PAPER, ol=RED if hot else NAVY, w=8)
        c.poly([(x-336, y0+130), (x+336, y0+130), (x+336, y0+136), (x-336, y0+136)], RED if hot else NAVY)
        c.text(x, y0+68, head, 80, RED if hot else NAVY)
        if s_ < 0: torii(c, x, y0+380, 200); c.text(x, y0+470, "神社", 110)
        else:
            c.dash_rr(x-200, y0+195, x+200, y1-55, RED if q else GRAY, 6)
            if q: c.text(x, (y0+195+y1-55)/2, "？", 230, RED)


# ================= 地図 =================
def load(n): return json.load(open(MAT/"地図"/n, encoding="utf-8"))["features"]
PREF = {f["properties"]["pref"]: shape(f["geometry"]) for f in load("都道府県.geojson")}
def _big(g): return max(g.geoms, key=lambda q: q.area) if g.geom_type == "MultiPolygon" else g   # ごく小さな飛び地は省く
MUNI = {f["properties"]["code"]: (f["properties"]["pref"], _big(shape(f["geometry"]))) for f in load("富士山周辺の市町村.geojson")}
TOP = (138.7274, 35.3606)       # 剣が峰
YOSHI, OYAMA, NARU, MIYA = "19202", "22344", "19429", "22207"
# 静岡・山梨の県境（元データの仮の線を含む。未定の辺りは必ず帯で消す）
_y = [g for p, g in MUNI.values() if p == "19"]; _s = [g for p, g in MUNI.values() if p == "22"]
def _lines(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString"]
OUTER = {"19": unary_union(_y), "22": unary_union(_s)}
BORDER = linemerge([l for a in _y for b in _s for l in _lines(a.intersection(b))])
# 未定の辺りの帯（位置も幅もイメージ）。山頂の少し西から東の斜面へ
BAND = unary_union([Point(x, y).buffer(r) for x, y, r in
        [(138.712+(138.832-138.712)*i/40, 35.3625+.0165*(i/40)**1.25, .0215-.004*i/40) for i in range(41)]])

class Map:
    def __init__(s, lon0, lat1, ppd, x0=0, y0=0):
        s.k = math.cos(math.radians(35.36)); s.lon0, s.lat1, s.ppd, s.x0, s.y0 = lon0, lat1, ppd, x0, y0
    def xy(s, lon, lat): return s.x0+(lon-s.lon0)*s.ppd*s.k, s.y0+(s.lat1-lat)*s.ppd
    def g(s, geo): return affine_transform(geo, [s.ppd*s.k, 0, 0, -s.ppd, s.x0-s.lon0*s.ppd*s.k, s.y0+s.lat1*s.ppd])

def credit(c, x=1896, a="r"): c.text(x, 852, CREDIT, 26, NAVY, "b", a)

def fuji_map(c, m, on=(), band=RED, line=False):
    """富士山周辺の地図。帯は必ず線の上に重ねて、境目を消す"""
    view = box(-50, -50, W+50, SAFE+50)
    for k, g in PREF.items():
        g = m.g(g)
        if g.intersects(view): c.geom(g, {"19": YAMA_L, "22": SHIZ_L}.get(k, LAND))
    ms = [(code, p, m.g(g)) for code, (p, g) in MUNI.items() if p != "14"]
    for code, p, q in ms: c.geom(q, (YAMA if p == "19" else SHIZ) if code in on else (YAMA_L if p == "19" else SHIZ_L))
    for g, col, w in [(q, PAPER, 2.5) for _, _, q in ms]+[(m.g(OUTER[p]), mix(NAVY, LAND, .35), 4) for p in OUTER]:
        for r in getattr(g, "geoms", [g]):
            if r.intersects(view): c.line(list(r.exterior.coords), col, w)
    if line:
        for l in getattr(BORDER, "geoms", [BORDER]): c.line(list(m.g(l).coords), NAVY, 11)
    b = m.g(BAND)
    c.soft(b, mix(band, CREAM, .42) if band == RED else band, m.ppd*.0068)

def peak(c, m, label=True, col=NAVY):
    x, y = m.xy(*TOP)
    c.poly([(x, y-20), (x-20, y+14), (x+20, y+14)], col)
    if label: c.text(x, y-46, "富士山頂", 38, NAVY, sw=5, sc=PAPER)

REG = Map(138.42, 35.533, 2667)
NEAR = Map(138.590, 35.4350, 6700)

def side(c):
    c.rr(1370, 40, 1880, 800, 26, fill=PAPER, ol=NAVY, w=5)
def imagelabel(c, m, col=NAVY, hot=True):
    x, y = m.xy(138.80, 35.3375)
    c.text(x, y, "範囲はイメージ", 34, col, "b", sw=5, sc=PAPER)
def names(c, on):
    for code, t, lon, lat in ((YOSHI, "富士吉田市", 138.791, 35.420), (OYAMA, "小山町", 138.935, 35.350), (NARU, "鳴沢村", 138.695, 35.445), (MIYA, "富士宮市", 138.615, 35.270)):
        if code in on: c.text(*REG.xy(lon, lat), t, 48, PAPER, sw=6, sc=YAMA if code in (YOSHI, NARU) else SHIZ)

def japan(c, on=(), kanto=False, x0=830):
    """日本地図。富士山の辺りは線を消してぼかす"""
    m = Map(138.95, 36.42, 600, x0, 0) if kanto else Map(128.3, 45.9, 56, x0, 0)
    m.k = math.cos(math.radians(35.7 if kanto else 38))
    lay = C(bg=SEA); view = box(x0, -10, W+10, SAFE+10)
    # 沖縄は枠で別に置く
    ok = Map(122.6, 27.25, 56, x0+22, 40); ok.k = math.cos(math.radians(27))
    col = lambda k: next((cl for ks, cl in on if k in ks), PAPER)
    for k, g in PREF.items():
        q = m.g(g)
        if q.intersects(view): lay.geom(q, col(k))
    for k, g in PREF.items():
        q = m.g(g)
        if q.intersects(view):
            for r in getattr(q, "geoms", [q]): lay.line(list(r.exterior.coords), GRAY if not kanto else NAVY, 1.3 if not kanto else 4)
    if not kanto:
        x, y = m.xy(138.765, 35.366)
        lay.soft(Point(x, y).buffer(12), PAPER, 3.5)
        lay.rr(x0+16, 30, x0+350, 240, 8, fill=SEA, ol=GRAY, w=2); lay.text(x0+70, 62, "沖縄", 28, NAVY, "b")
        w = box(x0+20, 34, x0+346, 236)
        for k in ("47",):
            q = ok.g(PREF[k]).intersection(w); lay.geom(q, col(k) if k == "47" else PAPER)
            for r in getattr(q, "geoms", [q]): lay.line(list(r.exterior.coords), GRAY, 1.3)
    reg = lay.im.crop((x0*S, 0, W*S, SAFE*S)); c.im.paste(reg, (x0*S, 0)); c.d = ImageDraw.Draw(c.im)
    c.poly([(x0, 0), (x0+6, 0), (x0+6, SAFE), (x0, SAFE)], NAVY)
    credit(c); 
    c.text(1896, 816, "県境の線は目安" if kanto else "県境の線は目安・一部の島は省略", 24, NAVY, "b", "r")
    return m


# ================= 場面 =================
def s1(n):
    c = C(); f = fuji(c); x, y = f["top"]
    if n < 2: c.text(960, 160, "頂上は何県？", 150)
    if 1 <= n <= 3: prefs(c, 470)
    if n == 2:
        post(c, 960, y+12, 150)
        c.rr(330, 90, 830, 330, 24, fill=PAPER, ol=NAVY, w=6); c.poly([(824, 230), (824, 270), (862, 262)], NAVY)
        c.text(580, 152, "郵便局の所在地", 50); c.text(580, 252, "静岡県", 108)
    if n == 3:
        undecided(c, f); c.text(960, 90, "県境は、決まっていない", 92); c.text(960, 262, "？", 210, RED)
    if n == 4: c.text(960, 190, "なぜ？", 220, RED)
    return c

def undecided(c, f, label=True):
    """ふもとから来た県境の線が、頂上の手前で消える"""
    Y = f["Y"]; R = f["rad"]
    top = Polygon([R(-.35, .97), R(.35, .97), R(.30, .30), R(-.30, .30)])
    c.soft(top, RED, 26, .62)
    q = lambda k: R(-.06+.035*math.sin(k*15), k)
    for i in range(7):   # 朱色のぼかしに入る所で薄れて消える
        k = i*.042; c.line([q(k+j*.005) for j in range(6)], mix(PAPER, NAVY2, min(1, max(0, (k-.10)/.19))), 10)
    if label:
        c.text(985, 800, "県境の線", 40, PAPER, a="l"); c.text(1390, 640, "範囲はイメージ", 34, NAVY, "b", "l")
        c.line([(1376, 640), (1040, 598)], PAPER, 11); c.line([(1376, 640), (1040, 598)], NAVY, 4); c.circ(1040, 598, 11, PAPER); c.circ(1040, 598, 7, NAVY)

def s2(n):
    if n <= 6:
        on = [YOSHI, OYAMA, NARU, MIYA][:max(0, n-1)] if n <= 5 else [YOSHI, OYAMA, NARU, MIYA]
        c = C(); fuji_map(c, REG, on, band=RED if n else CREAM); peak(c, REG); names(c, on); imagelabel(c, REG)
        side(c); x = 1625
        if n < 2:
            c.text(REG.xy(138.62, 0)[0], 60, "山梨県", 60, YAMA, sw=6, sc=PAPER); c.text(REG.xy(138.62, 0)[0], 790, "静岡県", 60, SHIZ, sw=6, sc=PAPER)
        if n == 0: c.text(x, 330, "富士山の", 84); c.text(x, 450, "全部では", 104); c.text(x, 575, "ない", 104)
        if n == 1:
            c.soft(Point(x, 200).buffer(50), mix(RED, CREAM, .42), 10)
            c.text(x, 335, "決まって", 100, RED); c.text(x, 455, "いない辺り", 88, RED); c.text(x, 610, "頂上から", 62); c.text(x, 695, "東側の斜面", 62)
        if 2 <= n <= 5:
            c.text(x, 110, "組み合わせは2つ", 56)
            for i, (code, t) in enumerate(((YOSHI, "富士吉田市"), (OYAMA, "小山町"), (NARU, "鳴沢村"), (MIYA, "富士宮市"))):
                yy = 235+i*132+(i//2)*50; cl = YAMA if i % 2 == 0 else SHIZ
                if code in on: tag(c, x, yy, t, cl, 66, 410, 108)
                else: c.dash_rr(x-205, yy-54, x+205, yy+54, GRAY, 3, 16)
        if n == 6:
            c.text(x, 150, "国の資料でも", 66); c.text(x, 330, "一部は", 110, RED); c.text(x, 470, "未定", 170, RED)
            c.text(x, 660, "国土地理院", 44, w="b"); c.text(x, 725, "2026年7月1日時点", 44, w="b")
        credit(c); return c
    c = C()
    for i, (t, cl) in enumerate((("富士吉田市", YAMA), ("小山町", SHIZ), ("鳴沢村", YAMA), ("富士宮市", SHIZ))): tag(c, 960+(i-1.5)*420, 130, t, cl, 62, 380, 110)
    c.text(960, 280, "4つの市町村の面積は", 66); c.text(960, 495, "参考値", 310)
    if n == 8: c.text(960, 765, "理由は？", 100, RED)
    c.text(1880, 840, "国土地理院 2026年7月1日時点", 34, w="b", a="r"); return c

def s3(n):
    if n >= 3:
        c = C(); two_cards(c, q=n == 4)
        c.text(960, 90, "これで県境の説明になる？" if n == 3 else "「何県か」は、空いたまま", 76, NAVY if n == 3 else RED); return c
    if n == 0:
        c = C(); torii(c, 330, 780, 400)
        c.rr(640, 150, 1840, 700, 60, fill=PAPER, ol=NAVY, w=8); c.poly([(646, 480), (560, 560), (646, 560)], NAVY); c.poly([(652, 492), (584, 552), (652, 552)], PAPER)
        tag(c, 1240, 150, "よく聞く説明", RED, 60, 480, 110)
        c.text(1240, 350, "「頂上は神社の土地だから、", 80); c.text(1240, 500, "県が決まっていない」", 80); return c
    if n == 1:
        c = C(); f = fuji(c, h=460); torii(c, 960, f["top"][1]+12, 130)
        c.text(960, 80, "山頂の土地の持ち主", 60); c.text(960, 195, "富士山本宮浅間大社", 120); return c
    c = C(); torii(c, 330, 700, 420); c.text(1180, 240, "1974年", 260); c.text(1180, 470, "最高裁判決", 150)
    c.rr(700, 600, 1660, 740, 20, fill=NAVY); c.text(1180, 670, "土地の所有権は、この神社に", 68, PAPER); return c

def s4(n):
    if n == 0:
        c = C(); book(c, 470, 440, 620, 400)
        c.text(1330, 280, "江戸時代の本", 84); c.text(1330, 450, "『甲斐国志』", 150); return c
    if n == 1:
        c = C(bg="#E8D9B8"); c.rr(110, 90, 1810, 760, 10, fill="#F4E8CB"); c.rr(140, 120, 1780, 730, 6, ol="#B79F6E", w=4)
        c.text(960, 330, "「8合目より頂上に至りては、", 112); c.text(960, 520, "両国の境なし」", 150)
        c.text(1880, 822, "『甲斐国志』の一文　山梨県市町村課の資料による", 34, w="b", a="r"); return c
    if n == 2:
        c = C(); f = fuji(c, dim=.62); k = .78; y8 = f["Y"](k)
        lay = C(); lay.im = c.im.copy(); lay.d = ImageDraw.Draw(lay.im); fuji(lay, sky=False)
        glow = f["body"].intersection(box(0, 0, W, y8)); c.soft(glow.buffer(26), "#F7D98B", 16)
        m = Image.new("L", c.im.size, 0); ImageDraw.Draw(m).polygon(c.p(glow.exterior.coords), fill=255)
        c.im.paste(lay.im, (0, 0), m); c.d = ImageDraw.Draw(c.im)
        c.dash([(500, y8), (1420, y8)], NAVY, 5, 20); c.text(480, y8, "8合目", 76, a="r")
        c.text(960, 110, "ここから上は、2つの国の境がない", 88); c.text(1880, 780, "図はイメージ", 32, NAVY, "b", "r"); return c
    c = C()
    if n == 3: c.text(960, 210, "最近の話ではない", 150)
    else: c.text(960, 210, "だれも調べなかった？", 150, RED)
    X = timeline(c, [("江戸時代", 0.05), ("今", 1)], None, upto=1 if n == 3 else .05)
    if n == 3: c.text(960, 520, "境は、はっきりしない", 54, NAVY)
    else: c.text(960, 520, "？", 120, RED)
    return c

def s5(n):
    c = C()
    if n == 0:
        c.text(960, 230, "国が境界を調べた", 130); timeline(c, [("江戸時代", 0.05), ("1897年", .5), ("今", 1)], "1897年", upto=.5); return c
    c.rr(560, 90, 1360, 250, 24, fill=NAVY); c.text(960, 170, "宮内省 御料局", 100, PAPER)
    if n == 1: office(c, 960, 700, 330); c.text(960, 785, "1897年　境界を調べた", 72); return c
    if n == 2: office(c, 960, 560, 230, GRAY); c.text(960, 710, "これで決まり？", 150, RED); return c
    office(c, 960, 520, 200, GRAY)
    for s_, t, cl, show in ((-1, "静岡県", SHIZ, n >= 4), (1, "山梨県", YAMA, True)):
        if not show: continue
        x = 960+s_*620; c.rr(x-250, 330, x+250, 740, 28, fill=PAPER, ol=cl, w=10); tag(c, x, 420, t, cl, 84, 400, 130)
        c.text(x, 610, "異議", 170, RED)
        c.poly([(x-s_*268, 560), (x-s_*268, 660), (x-s_*338, 610)], RED)
    if n == 4: c.text(960, 610, "両方が", 72); c.text(960, 710, "「待った」", 84)
    if n == 5: c.text(960, 610, "言い分は", 72); c.text(960, 720, "？", 130, RED)
    return c

def s6(n):
    c = C()
    if n >= 5:
        for s_, cl in ((-1, SHIZ), (1, YAMA)): transit(c, 960+s_*650, 790, 420, cl, -s_)
        prefs(c, 230, 650)
        if n == 5: c.text(960, 330, "それぞれ", 84); c.text(960, 500, "測量", 220)
        if n == 6: c.text(960, 250, "主張しても", 84); c.text(960, 370, "測っても", 84); c.text(960, 570, "決まらず", 175, RED)
        if n == 7: c.text(960, 300, "この話の", 96); c.text(960, 480, "最後は？", 180, RED)
        return c
    for x, t, cl in ((490, "静岡県側", SHIZ), (1430, "山梨県側", YAMA)):
        c.rr(x-440, 50, x+440, 830, 28, fill=PAPER, ol=cl, w=8); c.rr(x-440, 50, x+440, 180, 28, fill=cl); c.text(x, 115, t, 80, PAPER)
    x = 490; c.text(x, 270, "1905年", 110); c.text(x, 400, "「8合目境界」", 100); c.text(x, 495, "を主張したとされる", 48, w="b")
    if n >= 1: c.text(x, 610, "中身は不明", 92, RED)
    if n >= 2:
        c.text(x, 712, "「資料がないため、把握していない」", 46); c.text(x, 780, "静岡県の担当者・2021年の記事より", 36, w="b")
    x = 1430
    if n >= 3: c.text(x, 270, "1907年", 110); c.text(x, 400, "山頂に境界を", 100); c.text(x, 495, "と求めたという", 48, w="b")
    if n >= 4: c.text(x, 610, "2つの村", 92, NAVY); c.text(x, 712, "今の富士吉田市にあたる村", 50); c.text(x, 780, "鳴沢村", 50)
    return c

def s7(n):
    c = C()
    if n == 0: two_cards(c, 350); c.text(960, 90, "さっきの空欄", 76); return c
    if n == 1: two_cards(c, 560); c.text(960, 90, "この2つは、別の話", 88, RED); c.text(960, 455, "≠", 190, RED); return c
    if n in (2, 3):
        c.text(960, 100, "たとえば、土地を買うと", 80)
        c.poly([(110, 640), (420, 480), (780, 640), (470, 810)], "#B9C79A"); c.poly([(110, 640), (470, 810), (470, 846), (110, 676)], "#8D7B5B"); c.poly([(780, 640), (470, 810), (470, 846), (780, 676)], "#75654A")
        c.line([(450, 660), (450, 420)], "#75654A", 16); c.rr(270, 270, 630, 440, 14, fill=PAPER, ol=NAVY, w=6); c.text(450, 355, "あなた", 90)
        c.rr(880, 230, 1830, 470, 26, fill=PAPER, ol=NAVY, w=6); c.text(920, 350, "持ち主", 84, a="l"); c.text(1790, 350, "変わる", 120, a="r")
        if n == 3: c.rr(880, 520, 1830, 760, 26, fill=PAPER, ol=RED, w=8); c.text(920, 640, "何県か", 84, a="l"); c.text(1790, 640, "変わらない", 104, RED, a="r")
        return c
    if n == 4:
        c.rr(100, 200, 860, 520, 28, fill=PAPER, ol=NAVY, w=6); torii(c, 250, 460, 170); c.text(590, 310, "神社の土地", 84); c.text(590, 420, "だから", 84)
        c.rr(1060, 200, 1820, 520, 28, fill=PAPER, ol=NAVY, w=6); c.text(1440, 310, "県が", 84); c.text(1440, 420, "決まらない", 100)
        c.line([(910, 310), (1010, 410)], RED, 22); c.line([(1010, 310), (910, 410)], RED, 22)
        c.text(960, 690, "とは言えない", 160, RED); return c
    if n == 5: fuji(c, h=560); return c
    if n in (6, 7, 8):
        prefs(c, 440, 720)
        for i, t in enumerate(("言い分があった", "ぶつかった", "決まらなかった")[:n-5]):
            c.text(960, 200+i*240, t, 124 if i == n-6 else 100, RED if i == n-6 else NAVY)
        return c
    if n == 9: c.text(960, 230, "そして、1951年", 150); timeline(c, [("1897年", .05), ("1907年", .22), ("1951年", .72)], "1951年", upto=.72); return c
    if n == 10:
        prefs(c, 270, 560, 84, 340, 132); person(c, 400, 760, 380, SHIZ); person(c, 1520, 760, 380, YAMA)
        c.rr(660, 640, 1260, 690, 10, fill=NAVY); c.rr(720, 690, 760, 800, 4, fill=NAVY); c.rr(1160, 690, 1200, 800, 4, fill=NAVY)
        c.text(960, 120, "1951年", 100); c.text(960, 380, "両県の", 80); c.text(960, 485, "知事が会談", 100); c.text(960, 590, "したとされる", 50); return c
    if n == 11: c.text(960, 450, "争わない", 380); return c
    if n == 12: prefs(c, 270, 460, 130, 620, 220); c.text(960, 600, "どちらの勝ちでもない", 140); return c
    if n == 13: near(c); c.rr(360, 40, 1560, 190, 24, fill=PAPER, ol=NAVY, w=5); c.text(960, 115, "線は、引かれないまま", 100, RED); return c
    fuji(c); c.text(960, 170, "それで静かになった？", 150, RED); return c

def near(c, line=True):
    fuji_map(c, NEAR, line=line)
    x, y = NEAR.xy(*TOP); peak(c, NEAR, False); c.text(x, y+56, "富士山頂", 46, sw=6, sc=PAPER)
    x, y = NEAR.xy(138.800, 35.3380); c.text(x, y, "範囲はイメージ", 40, NAVY, "b", sw=6, sc=PAPER)
    tag(c, 1705, 115, "山梨県", YAMA, 66, 250, 104); tag(c, 1705, 700, "静岡県", SHIZ, 66, 250, 104)
    credit(c)

def s8(n):
    c = C()
    if n == 0:
        c.text(960, 230, "60年あまり", 170); timeline(c, [("1951年", .1), ("2014年", .85)], "2014年", upto=.85); return c
    if n in (1, 2):
        c.text(960, 90, "2014年", 100); c.line([(150, 220), (1770, 220)], NAVY, 12)
        for x, t, on in ((500, "1月", n == 1), (1420, "6月", n == 2)):
            if t == "6月" and n == 1:
                c.circ(x, 220, 22, CREAM2, NAVY, 5); c.dash_rr(x-400, 280, x+400, 800, GRAY, 4, 22); c.text(x, 535, "6月", 100, GRAY); continue
            c.circ(x, 220, 30, RED if on else NAVY); c.rr(x-400, 280, x+400, 800, 28, fill=PAPER, ol=RED if on else NAVY, w=7)
            c.text(x, 375, t, 110, RED if on else NAVY)
            a = ("両県の知事の考え", "県境は定めず", "保全に協力") if t == "1月" else ("国土地理院の", "電子地図が", "話題に")
            c.text(x, 495, a[0], 58, w="b"); c.text(x, 600, a[1], 96); c.text(x, 710, a[2], 96)
        return c
    if n == 3:
        c.rr(180, 60, 1740, 800, 26, fill=NAVY); c.rr(196, 130, 1724, 784, 14, fill="#E4E6D6")
        for i in range(3): c.circ(226+i*36, 96, 10, CREAM2)
        lay = c.im.copy(); d = ImageDraw.Draw(lay)
        for i in range(12, 0, -1):    # 等高線ふうの輪（自作の模様）
            r = 38+i*62
            pts = [(900+r*1.25*(1+.05*math.sin(3*a+i*.35)+.03*math.sin(5*a+1))*math.cos(a), 520+r*.82*(1+.05*math.sin(2*a+i*.2))*math.sin(a)) for a in [k*math.pi/90 for k in range(180)]]
            d.polygon(c.p(pts), fill=mix("#E4E6D6", "#C7B79A", 1-i/13)); d.line(c.p(pts+[pts[0]]), fill="#A8977A", width=3)
        m = Image.new("L", c.im.size, 0); ImageDraw.Draw(m).rounded_rectangle([196*S, 130*S, 1724*S, 784*S], 14*S, fill=255); c.im.paste(lay, (0, 0), m); c.d = ImageDraw.Draw(c.im)
        c.circ(900, 508, 34, RED); c.poly([(868, 520), (932, 520), (900, 582)], RED); c.circ(900, 508, 13, PAPER)
        c.text(900, 640, "剣が峰", 70, sw=6, sc=PAPER)
        c.rr(560, 230, 1240, 410, 22, fill=PAPER, ol=NAVY, w=6); c.poly([(870, 406), (930, 406), (900, 458)], NAVY); c.text(900, 320, "静岡県富士宮市", 88)
        tag(c, 1560, 210, "再現図", RED, 60, 260, 100); c.text(1880, 840, "実際の画面ではありません", 34, w="b", a="r"); return c
    if n == 4:
        tag(c, 960, 130, "山梨県の知事", YAMA, 84, 640, 140); c.text(960, 330, "「不適切」", 100); c.text(960, 490, "是正を求めた", 160)
        c.rr(300, 640, 1620, 790, 24, fill=PAPER, ol=RED, w=7); c.text(960, 715, "「山梨側に」という話ではない", 88, RED); return c
    if n in (5, 6, 7):
        c.text(960, 95, "国土地理院の説明" if n < 7 else "住所の表示と、県境の確定は別", 80, NAVY if n < 7 else RED)
        for x, t, a, b, cl in ((490, "表示", "付近の場所が", "出るだけ", NAVY), (1430, "確定", "県境は", "決まっていない", RED)):
            if t == "確定" and n == 5: c.dash_rr(x-380, 190, x+380, 780, GRAY, 4, 22); c.text(x, 485, "確定", 110, GRAY); continue
            c.rr(x-380, 190, x+380, 780, 28, fill=PAPER, ol=cl, w=8); c.rr(x-380, 190, x+380, 390, 28, fill=cl); c.text(x, 290, t, 130, PAPER)
            c.text(x, 520, a, 84); c.text(x, 650, b, 100 if len(b) < 6 else 96, cl)
        if n == 7: c.text(960, 480, "≠", 150, RED)
        return c
    near(c, line=True); c.rr(460, 40, 1460, 190, 24, fill=PAPER, ol=NAVY, w=5); c.text(960, 115, "富士山だけ？", 110, RED); return c

PAIRS = [(("04", "06"), "宮城・山形"), (("45", "46"), "宮崎・鹿児島"), (("13", "12"), "東京・千葉"), (("13", "11"), "東京・埼玉")]
def s9(n):
    if n == 6: c = C(); fuji(c); prefs(c, 470); c.text(960, 160, "頂上は何県？", 150); return c
    c = C()
    if n < 2:
        m = japan(c); x, y = m.xy(138.74, 35.363)
        if n == 1: c.circ(x, y, 13, RED); c.circ(x, y, 26, None, RED, 5); c.line([(x+22, y+22), (x+90, y+90)], RED, 5); c.text(x+100, y+112, "富士山も", 58, RED, a="l", sw=5, sc=PAPER)
        c.text(415, 200, "県境が決まって", 80); c.text(415, 310, "いない所", 80); c.text(415, 520, "14か所", 200, RED)
    else:
        i = n-2; pair, _ = PAIRS[i]; k = i >= 2
        japan(c, [(pair, mix(RED, CREAM, .25))] if not k else [(pair, mix(RED, CREAM, .25))], kanto=k)
        if k:
            for t, x, y in (("東京", 1140, 430), ("千葉", 1455, 480), ("埼玉", 1100, 210)):
                if t in PAIRS[i][1]: c.text(x, y, t, 76, PAPER, sw=6, sc=NAVY)
        c.text(415, 110, "全国に14か所", 76)
        for j, (_, t) in enumerate(PAIRS[:i+1]):
            if j == i: tag(c, 415, 240+j*125, t, RED, 84, 660, 116)
            else: c.text(415, 240+j*125, t, 76)
        if i == 3: c.text(415, 745, "ほかにも", 60)
    c.text(415, 838, "2026年7月1日時点・国土地理院", 34, w="b"); return c

def s10(n):
    c = C()
    if n == 4:
        f = fuji(c); c.rr(460, 90, 1460, 290, 100, fill=RED); c.text(960, 190, "チャンネル登録", 116, PAPER); c.text(960, 770, "音声：VOICEVOX Nemo", 40, PAPER, w="b"); c.text(960, 830, "地図：国土地理院「地球地図日本」を加工して作成", 34, PAPER, w="b"); return c
    if n >= 2:
        prefs(c, 150, 620); c.text(960, 330, "主張がぶつかり、決着せず", 120)
        if n == 3: c.text(960, 560, "争わない道を選んだ", 150, RED); c.text(960, 700, "とされる", 64)
        return c
    f = fuji(c); 
    if n == 1: undecided(c, f)
    prefs(c, 470)
    if n == 0: c.text(960, 90, "富士山の頂上は", 84); c.text(960, 245, "？", 210, RED)
    else: c.text(960, 90, "富士山の頂上は", 84); c.text(960, 240, "決まっていない", 170, RED, sw=8, sc=CREAM)
    return c

SHOTS = [
 (1, "富士山の頂上は、何県でしょう", s1, "富士山と問い「頂上は何県？」"), (1, "静岡か、山梨か", s1, "静岡県・山梨県の札が左右に出る"), (1, "頂上には、郵便局があります", s1, "頂上に郵便局、所在地は静岡県の札"),
 (1, "ところが、頂上あたりの県境は", s1, "県境の線が頂上の手前で消え「？」"), (1, "なぜ、そんなことに", s1, "富士山と「なぜ？」"),
 (2, "決まっていないのは、富士山の全部", s2, "地図。富士山の全部ではない"), (2, "頂上のあたりから、東側の斜面", s2, "地図。未定の辺りが朱色のぼかし帯になる"),
 (2, "山梨県の富士吉田市", s2, "地図。富士吉田市に色"), (2, "静岡県の小山町", s2, "地図。小山町に色"), (2, "山梨県の鳴沢村", s2, "地図。鳴沢村に色"), (2, "静岡県の富士宮市", s2, "地図。富士宮市に色"),
 (2, "2026年7月の国の資料でも", s2, "地図。国の資料でも一部は未定"), (2, "そのため、4つの市町村の面積", s2, "4市町村と大きな「参考値」"), (2, "面積まで、参考あつかい", s2, "「参考値」に「理由は？」が加わる"),
 (3, "よく聞くのが、こんな説明", s3, "鳥居と吹き出し（よく聞く説明）"), (3, "たしかに、山頂の土地には", s3, "山頂の鳥居と神社の名前"), (3, "1974年、最高裁の判決で", s3, "1974年 最高裁判決"),
 (3, "では、これで県境の説明", s3, "持ち主＝神社の札と、空欄の「何県」"), (3, "でも、隣の「何県か」の欄", s3, "「何県」の空欄が朱色の「？」に"),
 (4, "少し、昔の記録を", s4, "本の絵と『甲斐国志』"), (4, "そこに、こんな一文が", s4, "紙風の地に引用文"), (4, "8合目から上には、2つの国", s4, "8合目から上が明るい富士山"),
 (4, "境がはっきりしないのは", s4, "年表。最近の話ではない"), (4, "では、そのあと、誰も", s4, "年表。だれも調べなかった？"),
 (5, "調べた人たちはいました", s5, "年表が1897年へ"), (5, "宮内省の御料局という役所", s5, "宮内省 御料局の札"), (5, "国の役所が調べたのなら", s5, "これで決まり？"),
 (5, "声を上げたのは、山梨県", s5, "右から山梨県の「異議」"), (5, "そして、静岡県もです", s5, "左から静岡県の「異議」、両方が待った"), (5, "では、それぞれの言い分は", s5, "両県の間に「言い分は？」"),
 (6, "まず、静岡県側です", s6, "左右の画面。左に1905年 8合目境界"), (6, "ただ、これがどういう中身", s6, "左に「中身は不明」"), (6, "静岡県の担当者も", s6, "左に担当者の答え（2021年の記事より）"),
 (6, "次に、山梨県側", s6, "右に1907年 山頂に境界を"), (6, "今の富士吉田市にあたる村", s6, "右に2つの村"), (6, "その後、両県はそれぞれ測量", s6, "両側に測量の道具"),
 (6, "それでも、決まりませんでした", s6, "中央に「決まらず」"), (6, "この話は、最後にどうなった", s6, "最後は？"),
 (7, "ここで、さっきの空欄に", s7, "2枚の札（持ち主・何県）"), (7, "この2つは、別の話です", s7, "2枚の札が左右に離れる"), (7, "たとえば、あなたが土地を", s7, "土地の絵。持ち主は変わる"),
 (7, "でも、そこが何県かは", s7, "何県かは変わらない"), (7, "神社の土地だから県が決まらない", s7, "神社の土地だから、とは言えない"), (7, "では、本当の理由は何か", s7, "文字なし、富士山だけ"),
 (7, "両方の県に、言い分があった", s7, "言い分があった"), (7, "それが、ぶつかった", s7, "ぶつかった"), (7, "測っても、決まらなかった", s7, "決まらなかった"),
 (7, "そして、1951年", s7, "年表が1951年で止まる"), (7, "当時の両県の知事が会談し", s7, "両県が机をはさんで向き合う"), (7, "争わない", s7, "「争わない」の4文字だけ。動かさない"),
 (7, "静岡県が勝ったのではありません", s7, "どちらの勝ちでもない"), (7, "県境の線は、引かれないまま", s7, "地図。途切れた県境の線"), (7, "争わないと決めて", s7, "それで静かになった？"),
 (8, "それから60年あまり", s8, "年表。1951年から2014年へ"), (8, "県境は定めず、富士山の保全", s8, "2014年1月の札"), (8, "ところが同じ年の6月", s8, "2014年6月の札が加わる"),
 (8, "最高地点の剣が峰が", s8, "電子地図の再現図"), (8, "山梨県の知事は、不適切だ", s8, "是正を求めた／山梨側にという話ではない"), (8, "国土地理院の説明は、こう", s8, "「表示」の箱。付近の場所が出るだけ"), (8, "県境が確定したわけではない", s8, "「確定」の箱。県境は決まっていない"),
 (8, "地図に出る住所と", s8, "2つの箱の間に「≠」"), (8, "地図も困ってしまう場所", s8, "地図。富士山だけ？"),
 (9, "富士山だけではありません", s9, "日本地図と14か所"), (9, "2026年7月時点の", s9, "日本地図。富士山もこの中に"), (9, "ほかには、宮城と山形", s9, "日本地図。宮城・山形が光る"), (9, "宮崎と鹿児島の境", s9, "日本地図。宮崎・鹿児島が光る"),
 (9, "東京と千葉", s9, "関東の地図。東京・千葉が光る"), (9, "東京と埼玉の境", s9, "関東の地図。東京・埼玉が光る、ほかにも"), (9, "では、最初の問いに", s9, "場面1の絵に戻る"),
 (10, "富士山の頂上は、何県か", s10, "場面1の絵と「？」"), (10, "答えは、「決まっていない」", s10, "「？」が「決まっていない」に"), (10, "両県の主張がぶつかり", s10, "主張がぶつかり、決着せず"),
 (10, "そのあと、争わない道を", s10, "争わない道を選んだとされる"), (10, "地図の「なぜ」が気になる", s10, "チャンネル登録の案内"),
]

def times():
    """台本の文字数と【間】から、合図の言葉が読まれる時刻を出す"""
    md = (PROJ/"03_台本.md").read_text(encoding="utf-8"); rows = []; idx = {}
    for sc, a, b, sec, body in re.findall(r"## 場面(\d+)[^（]*（(\d+:\d+)〜(\d+:\d+)／(\d+)秒.*?\n\*\*ナレーション\*\*\n(.*?)\*\*使った事実", md, re.S):
        sc, sec = int(sc), int(sec); t0 = int(a[:-3])*60+int(a[-2:])
        body = re.sub(r"（[ぁ-ん]+）", "", body)
        txt, pause = "", []
        for part in re.split(r"(【間[^】]*】)", body):
            m = re.match(r"【間 (\d+)秒", part)
            if m: pause.append((len(txt), int(m[1])))
            else: txt += re.sub(r"\s", "", part)
        rate = (sec-sum(p for _, p in pause))/len(txt); last = -1
        for s_, cue, *_ in [x for x in SHOTS if x[0] == sc]:
            i = txt.find(cue, last+1); assert i >= 0, ("合図が台本にない", sc, cue)
            if last < 0: assert i == 0, (sc, cue)
            last = i; rows.append(round(t0+i*rate+sum(p for q, p in pause if q <= i), 1))
    return rows

def thumb():
    c = C(1280, 720, CREAM, strip=False)
    c.poly([(0, 0), (640, 0), (640, 720), (0, 720)], SHIZ); c.poly([(640, 0), (1280, 0), (1280, 720), (640, 720)], YAMA)
    c.soft(box(470, -300, 810, 1000), CREAM, 70)          # 県の色の境目はぼかす
    fuji(c, 640, 730, 1500, 318, ground=False, sky=False)
    c.text(155, 330, "静岡", 120, PAPER, sw=10, sc=NAVY); c.text(1125, 330, "山梨", 120, PAPER, sw=10, sc=NAVY)  # 何の色か分かるように
    c.text(640, 98, "頂上は", 160, PAPER, sw=14, sc=NAVY)
    c.text(665, 285, "何県？", 235, "#FFE08A", sw=18, sc=NAVY)
    return c.done()

DOC = """# 画像（富士山の県境）

- 絵は{n}枚、サムネ1枚。全部できた。**未作成は0枚**（たまさんが画像AIで作る分はなし）
- 45枚前後の予定より多い。名前や一言を読む順に1つずつ出し、同じ絵を10秒以上続けないため
- 始まりの時間と秒数は、台本の文字数と【間】から計算した目安。**録音したら、声に合わせて直す**（「合図の言葉」が読まれた所で切り替える）
- 同じ中身を `images/timeline.json` にも入れてある
- 作り直すとき：`python3 images/make_images.py`（絵・サムネ・時間の表・このファイルが全部新しくなる。このファイルを手で直しても上書きされる）

## 絵柄の決まり

- 平らな塗りの図鑑風。濃紺 `{NAVY}`、生成り `{CREAM}`、朱色 `{RED}` が軸
- 静岡＝緑 `{SHIZ}`、山梨＝紫 `{YAMA}`。同じくらいの強さの色で、全場面で通す。2県を並べるときは同じ大きさ・同じ高さ、静岡が左、山梨が右
- 朱色は「決まっていない」「問いかけ」など、目を向けてほしい所に使う
- 下の200ピクセルは濃紺の無地。字幕の場所
- 富士山は東側から見た形（左が南の静岡、右が北の山梨）。高さは見やすいよう強調してある
- 書体は Noto Sans JP だけ

## 地図の決まり

- 元データは国土地理院「地球地図日本」。地図の出る絵には「国土地理院『地球地図日本』を加工して作成」と入れてある
- 富士山頂から東側は、元データの仮の線を消し、ぼかした帯を重ねた。**帯の位置・幅・長さはイメージで、正確な範囲は未確認**。絵にも「範囲はイメージ」と入れてある
- 日本地図でも富士山の辺りの線は消した。ほかの未定の場所は元データの線が残るので「県境の線は目安」と添えた
- 沖縄は枠で表示。奄美や小笠原などの島は省いたので「一部の島は省略」と添えた
- 2016年のデータ。その後の市町村合併などは入っていない

## 一覧

| ファイル | 場面 | 始まり | 表示秒数 | 合図の言葉 | 中身 | 状態 |
|---|---|---|---|---|---|---|
{rows}
| thumb.png | サムネ | - | - | - | 「頂上は何県？」と富士山（1280×720） | できた |

合計 {total}秒。`050.png`（争わない）は、出したら動かさない。

## 未作成分の指示文

なし。
"""
def doc(tl):
    rows = "\n".join(f"| {t['file']} | {t['scene']} | {int(t['start']//60)}:{t['start']%60:04.1f} | {t['duration']} | {t['cue']} | {x[3]} | できた |" for t, x in zip(tl, SHOTS))
    (PROJ/"04_画像.md").write_text(DOC.format(n=len(tl), rows=rows, total=round(sum(t["duration"] for t in tl), 1), NAVY=NAVY, CREAM=CREAM, RED=RED, SHIZ=SHIZ, YAMA=YAMA), encoding="utf-8")

def main(sheets=None):
    st = times()+[390.0]; tl, ims, cnt = [], [], {}
    for i, (sc, cue, fn, note) in enumerate(SHOTS):
        n = cnt.get(sc, 0); cnt[sc] = n+1; k = len(WARN); im = fn(n).done(); name = f"{i+1:03d}.png"
        for w in WARN[k:]: print(name, w)
        im.save(OUT/name); ims.append((name, im.resize((640, 360), Image.LANCZOS)))
        tl.append(dict(file=name, scene=sc, start=st[i], duration=round(st[i+1]-st[i], 1), cue=cue))
        if tl[-1]["duration"] >= 10: print("10秒以上", tl[-1])
    (OUT/"timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(tl), "枚 合計", round(sum(t["duration"] for t in tl), 1), "最長", max(t["duration"] for t in tl), "最短", min(t["duration"] for t in tl))
    doc(tl)
    th = thumb(); th.save(OUT/"thumb.png")
    if sheets:
        sheets = Path(sheets); th.resize((320, 180), Image.LANCZOS).save(sheets/"thumb_320.png")
        for p in range(0, len(ims), 12):
            sh = Image.new("RGB", (3*650+10, 4*400+10), "white"); d = ImageDraw.Draw(sh)
            for j, (nm, im) in enumerate(ims[p:p+12]):
                x, y = 10+(j % 3)*650, 40+(j//3)*400; sh.paste(im, (x, y)); d.text((x, y-32), f"{nm}  s{tl[p+j]['scene']} {tl[p+j]['start']} +{tl[p+j]['duration']}", font=font("b", 24), fill="black")
            sh.save(sheets/f"sheet_{p//12+1}.png")
    return tl

if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else None)
