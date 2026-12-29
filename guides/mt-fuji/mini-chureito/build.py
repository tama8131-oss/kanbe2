"""Mini guide: Chureito Pagoda one-day photo plan (English, A5 PDF).

Every fact here is copied from the main guide (text/en.py, magazine.py), which was
checked on official sites and by phone in November 2026. Do not add new facts here
without checking them the same way.

Run:  python3 guides/mt-fuji/mini-chureito/build.py
Out:  guides/mt-fuji/mini-chureito/Chureito-Pagoda-Day-Plan.pdf
"""
import base64, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import photos  # noqa: E402

def maps(q):
    from urllib.parse import quote
    return "https://www.google.com/maps/dir/?api=1&destination=" + quote(q) + "&travelmode=transit"


def img(key):
    f = photos.DIR / photos.PHOTOS[key][0]
    return "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode()


def font(name):
    f = ROOT / "fonts" / name
    return "data:font/ttf;base64," + base64.b64encode(f.read_bytes()).decode()


SHOP = "https://www.etsy.com/shop/TamaJapanGuides"
JRE = "https://www.eki-net.com/en/jreast-train-reservation/Top/Index"
EKINET = "https://www.eki-net.com/"
HWB = "https://www.highwaybus.com/"
FKBUS = "https://www.fujikyubus.co.jp/"
FKRAIL = "https://www.fujikyu-railway.jp/"

CSS = f"""
@font-face{{font-family:Mincho;src:url({font('ShipporiMincho-Bold.ttf')})}}
@page{{size:148mm 210mm;margin:0}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:"Noto Sans","Noto Sans CJK JP",sans-serif;color:#26231f;font-size:10.4pt;line-height:1.45}}
a{{color:#b23b2f}}
.pg{{width:148mm;height:210mm;position:relative;overflow:hidden;background:#f7f3ec;page-break-after:always}}
.in{{padding:11mm 11mm 14mm}}
.k{{letter-spacing:.22em;font-size:7.5pt;color:#b23b2f;font-weight:700}}
h1{{font-family:Mincho,serif;font-size:21pt;line-height:1.15;margin:2mm 0 3mm;color:#1f2a44}}
h2{{font-family:Mincho,serif;font-size:13pt;margin:4mm 0 2mm;color:#1f2a44}}
.lead{{font-size:10.6pt;margin:0 0 3mm}}
.ph{{width:100%;object-fit:cover;border-radius:3mm;display:block}}
.cr{{font-size:6.5pt;color:#8a8174;margin:.8mm 0 2mm}}
.stats{{display:grid;grid-template-columns:1fr 1fr;gap:2.2mm;margin:2mm 0 3mm}}
.st{{background:#fffdf8;border:.35mm solid #d9cfbf;border-radius:2.5mm;padding:2mm 3mm}}
.st b{{display:block;font-size:13.5pt;color:#1f2a44}}
.st span{{font-size:8pt;color:#6d6457}}
.box{{background:#fffdf8;border:.5mm solid #1f2a44;border-radius:3mm;padding:3mm 4mm;margin:2.5mm 0}}
.warn{{background:#fbe9e5;border-color:#b23b2f}}
.warn b.t{{color:#b23b2f}}
.src{{font-size:7pt;color:#7d7466;margin-top:2mm}}
table{{width:100%;border-collapse:collapse}}
td{{padding:1.5mm 0;border-top:.3mm solid #e3dccf;vertical-align:top}}
td.r{{text-align:right;font-weight:800;white-space:nowrap;padding-left:3mm}}
.tl td.t{{width:15mm;font-weight:800;color:#b23b2f;font-size:11.5pt}}
.tl td small{{color:#6d6457;font-size:8.3pt}}
.foot{{position:absolute;bottom:6mm;left:11mm;right:11mm;font-size:7pt;color:#8a8174;display:flex;justify-content:space-between}}
.cover{{background:#1f2a44;color:#fff}}
.cover img{{width:100%;height:128mm;object-fit:cover;display:block}}
.cover .in{{padding:8mm 11mm}}
.cover h1{{color:#fff;font-size:22pt;margin:2mm 0}}
.cover .k{{color:#e9c9a8}}
.badge{{display:inline-block;margin-top:3mm;border:.4mm solid #e9c9a8;color:#f3e3cf;border-radius:10mm;padding:1.2mm 4mm;font-size:8pt}}
.btn{{display:block;text-align:center;background:#b23b2f;color:#fff;text-decoration:none;border-radius:3mm;padding:3mm;font-weight:700;margin:2mm 0}}
ul{{margin:1mm 0;padding-left:5mm}} li{{margin:.6mm 0}}
"""


def page(body, n=None, cls=""):
    f = f'<div class="foot"><span>Chureito Pagoda Day Plan · TamaJapanGuides</span><span>{n}</span></div>' if n else ""
    return f'<section class="pg {cls}">{body}{f}</section>'


def stats(items):
    return '<div class="stats">' + "".join(f'<div class="st"><span>{a}</span><b>{b}</b><span>{c}</span></div>' for a, b, c in items) + "</div>"


def credit(key):
    f, who, lic, _, _ = photos.PHOTOS[key]
    return f'<div class="cr">Photo: {who} ({lic}), Wikimedia Commons</div>'


P = []

# 1 cover
P.append(page(f"""<img src="{img('cover')}"><div class="in">
<div class="k">MT. FUJI DAY TRIP FROM TOKYO</div>
<h1>Chureito Pagoda<br>One-Day Photo Plan</h1>
<div style="font-size:11pt;opacity:.92">The famous pagoda and Mt. Fuji, Yoshida udon, Lake Kawaguchiko and a thatched-roof village, in one easy day by train and bus.</div>
<div class="badge">Times and fares checked on official sites and by phone · November 2026</div>
</div>""", cls="cover"))

# 2 day at a glance
P.append(page(f"""<div class="in"><div class="k">THE PLAN</div><h1>Your day at a glance</h1>
<table class="tl">
<tr><td class="t">7:30</td><td><b>Fuji Excursion 3 from Shinjuku</b><br><small>Get off at Shimoyoshida.</small></td></tr>
<tr><td class="t">9:13</td><td><b>Arrive at Shimoyoshida</b><br><small>Weekdays and weekends (Fujikyu Railway official timetable, from March 14, 2026).</small></td></tr>
<tr><td class="t">9:40</td><td><b>Chureito Pagoda</b><br><small>About 25 min on foot. Beat the tour buses.</small></td></tr>
<tr><td class="t">12:00</td><td><b>Lunch: Yoshida udon</b><br><small>Near Shimoyoshida.</small></td></tr>
<tr><td class="t">13:30</td><td><b>Back to Kawaguchiko, then Oishi Park</b><br><small>Red Line.</small></td></tr>
<tr><td class="t">14:45</td><td><b>Oishi Park → Kawaguchiko Station</b><br><small>Red Line, about 27 min.</small></td></tr>
<tr><td class="t">15:40</td><td><b>Green Line to Nenba</b><br><small>Arrives 16:20. Last entry 16:30 — don't miss this bus.</small></td></tr>
<tr><td class="t">17:10</td><td><b>Green Line from Nenba to the station</b><br><small>Arrives 17:45. Last bus from Nenba 17:40 (arrives 18:15).</small></td></tr>
</table>
<div class="box warn"><b class="t">December–February</b><br>Nenba's last entry is 16:00. Take the 15:10 bus instead (arrives about 15:50).</div>
<div class="box"><b>Getting home</b> — see page 7. On weekdays the last Fuji Excursion leaves Kawaguchiko at 17:41, before the Nenba bus gets back. Want the train home? Skip Nenba and take the 16:48.</div>
</div>""", 2))

# 3 getting there
P.append(page(f"""<div class="in"><div class="k">STEP 1 · THE TRAIN</div><h1>Shinjuku to Shimoyoshida,<br>no change</h1>
<img class="ph" style="height:52mm" src="{img('train')}">{credit('train')}
{stats([("Train", "Fuji Excursion 3", "Shinjuku 7:30"), ("Arrive Shimoyoshida", "9:13", "weekdays & weekends"),
        ("Adult one way", "¥4,010", "Shinjuku → Shimoyoshida"), ("Tickets on sale", "1 month before", "from 10 a.m.")])}
<div class="box warn"><b class="t">Board Cars 1–3 only.</b> The Fuji Excursion has just 3 cars. Between Shinjuku and Otsuki it is coupled to another express (Azusa or Kaiji). In any other car you will end up somewhere else.</div>
<ul><li>No unreserved seats: buy a reserved seat or a "seat-unspecified" ticket.</li>
<li>Morning trains can be almost full, even on weekdays. Book early.</li>
<li>Book on <a href="{JRE}">JR-EAST Train Reservation</a> (English site for overseas visitors) or <a href="{EKINET}">Eki-net</a>.</li></ul>
</div>""", 3))

# 4 pagoda
P.append(page(f"""<div class="in"><div class="k">STEP 2 · THE PAGODA</div><h1>Arakurayama Sengen Park<br>(Chureito Pagoda)</h1>
<img class="ph" style="height:54mm" src="{img('chureito')}">{credit('chureito')}
<p class="lead">The famous photo: a red five-story pagoda with Mt. Fuji behind it, framed by cherry blossoms in spring.</p>
{stats([("From Shimoyoshida", "25 min walk", "incl. steps"), ("To the viewing deck", "398 steps", "wear comfortable shoes"),
        ("Entry", "Free", "open 24 hours"), ("Best season", "mid-Apr · mid-Nov", "cherry · autumn leaves (approx.)")])}
<div class="box">The park is very crowded, and the city asks people not to drive up to the plaza in front of the pagoda. <b>Walk from Shimoyoshida Station.</b> Toilets are in the park. Blossom and leaf dates change every year.
<br><a href="{maps('新倉山浅間公園 忠霊塔')}">Open the walking route in Google Maps</a></div>
<div class="src">Fujiyoshida City Tourist Guide official, November 2026 / confirmed by phone with Fujiyoshida Tourism Promotion Service, November 3, 2026.</div>
</div>""", 4))

# 5 lunch + Oishi Park
P.append(page(f"""<div class="in"><div class="k">STEP 3 · LUNCH AND THE LAKE</div><h1>Yoshida udon,<br>then Oishi Park</h1>
<img class="ph" style="height:40mm" src="{img('udon')}">{credit('udon')}
<p><b>Yoshida udon</b> is Fujiyoshida's local udon: very thick and very firm, in a soy-miso soup topped with cabbage and seasoned horse meat or beef.
Example: Miura Udon, near Shimoyoshida Station.</p>
<table><tr><td>Niku udon (most popular · horse meat &amp; cabbage)</td><td class="r">about ¥700</td></tr>
<tr><td>Kaedama (extra noodles)</td><td class="r">about ¥300</td></tr></table>
<div class="src">Menu listed on Google, November 2026. Prices may change.</div>
<h2>Oishi Park (Lake Kawaguchiko north shore)</h2>
<p>The classic view of Mt. Fuji across the lake. Take the Red Line from Kawaguchiko Station to the last stop, "Kawaguchiko Natural Living Center".</p>
{stats([("Park", "Free", "open any time, no closing days"), ("Time needed", "1 hour", "back to the station: Red Line, about 27 min")])}
<div class="src">There are no bins in the park: take your rubbish with you. <a href="{maps('大石公園 河口湖自然生活館')}">Route in Google Maps</a></div>
</div>""", 5))

# 6 Nenba + bus pass
P.append(page(f"""<div class="in"><div class="k">STEP 4 · THE VILLAGE</div><h1>Saiko Iyashi-no-Sato<br>Nenba</h1>
<img class="ph" style="height:56mm" src="{img('nenba')}">{credit('nenba')}
<p class="lead">A re-created village of thatched-roof houses with Mt. Fuji behind it.</p>
{stats([("Green Line from the station", "40 min", "every 30 min · last from station 16:40"), ("Entry (high school+ / 6–15)", "¥500 / ¥250", "preschool free"),
        ("Hours until November", "9:00–17:00", "Dec–Feb 9:30–16:30"), ("Last entry", "30 min before closing", "16:30; winter 16:00")])}
<div class="box"><b>Which bus ticket?</b> You ride the Red and Green Lines, so the loop-bus <b>1-Day Pass (adult ¥1,500, child ¥750)</b> saves money. Buy it at the bus ticket office at Kawaguchiko Station or online (Fujikyu's FUJIYAMA CONNECT, until noon on the day).</div>
<div class="src">Nenba: confirmed by phone, November 3, 2026. Bus: Fujikyu Bus official site, November 2026.</div>
</div>""", 6))

# 7 last buses + going home
P.append(page(f"""<div class="in"><div class="k">STEP 5 · GETTING HOME</div><h1>Don't miss the last bus<br>(or the last train)</h1>
<h2>Loop bus last departures</h2>
<table>
<tr><td><b style="color:#c4473a">Red Line</b> from Kawaguchiko Sta.</td><td class="r">17:45</td></tr>
<tr><td><b style="color:#c4473a">Red Line</b> from Oishi Park</td><td class="r">18:27</td></tr>
<tr><td><b style="color:#4c8c5a">Green Line</b> from Kawaguchiko Sta.</td><td class="r">16:40</td></tr>
<tr><td><b style="color:#4c8c5a">Green Line</b> from Nenba</td><td class="r">17:40</td></tr></table>
<div class="src">Fujikyu Bus official timetable, November 2026. The timetable is the same in winter (December–February), confirmed by phone with Fujikyu Bus, November 10, 2026.</div>
<h2>Fuji Excursion back to Shinjuku (weekdays)</h2>
<table>
<tr><td>Fuji Excursion 32</td><td class="r">14:08 → 16:08</td></tr>
<tr><td>Fuji Excursion 36</td><td class="r">14:58 → 16:59</td></tr>
<tr><td>Fuji Excursion 44</td><td class="r">16:48 → 18:48</td></tr>
<tr><td>Fuji Excursion 48</td><td class="r">17:41 → 19:48</td></tr></table>
<div class="src">Kawaguchiko → Shinjuku. From March 14, 2026 · Fujikyu Railway official. Weekend times differ. Always check the latest timetable before booking.</div>
<div class="box warn"><b class="t">With Nenba, the last train has gone.</b> You reach Kawaguchiko Station at 17:45, after the last weekday Fuji Excursion (17:41). Book a highway bus to Tokyo instead (<a href="{HWB}">Highway Bus.com</a>), and check the times there before you go.</div>
</div>""", 7))

# 8 more + credits
cred = "".join(f"<li>{photos.PHOTOS[k][1]} ({photos.PHOTOS[k][2]}), Wikimedia Commons</li>" for k in ["cover", "train", "chureito", "udon", "nenba"])
P.append(page(f"""<div class="in"><div class="k">WANT MORE?</div><h1>The full Mt. Fuji<br>day-trip guide</h1>
<p>This plan is one of three ready-made courses from our full guide. The full guide adds:</p>
<ul><li>8 places around Lake Kawaguchiko, with how to get there, prices and hours</li>
<li>A relaxed first-visit course and a rainy-day course</li><li>Trains and highway buses from Tokyo, bus passes, lockers, food</li>
<li>The whole guide in 8 languages, printable</li></ul>
<a class="btn" href="{SHOP}">See the full guide on Etsy</a>
<h2>About this guide</h2>
<p style="font-size:9pt">Made by Tama, who lives in Japan. AI helped with writing and research. Fares, times and opening hours come from official websites; food prices come from the shops' menus; anything unclear was checked by phone. Information as of November 2026 — things can change, so please check official sites before you go.</p>
<h2>Photo credits</h2><ul style="font-size:8pt">{cred}</ul>
<div class="src">CC BY / CC0 photos from Wikimedia Commons. Licences: creativecommons.org.</div>
</div>""", 8))

html = f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{''.join(P)}</body></html>"
(HERE / "mini.html").write_text(html)
js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+process.argv[2]);await p.pdf({path:process.argv[3],preferCSSPageSize:true,printBackground:true});
const o=await p.evaluate(()=>[...document.querySelectorAll('.pg')].map((s,i)=>{const r=s.getBoundingClientRect();let m=0;s.querySelectorAll('.in > *').forEach(e=>{m=Math.max(m,e.getBoundingClientRect().bottom-r.top)});return [i+1,Math.round(m),Math.round(r.height)]}));
console.log(JSON.stringify(o));await b.close()})();"""
(HERE / "pdf.js").write_text(js)
out = HERE / "Chureito-Pagoda-Day-Plan.pdf"
subprocess.run(["node", str(HERE / "pdf.js"), str(HERE / "mini.html"), str(out)], check=True)
print(out)
