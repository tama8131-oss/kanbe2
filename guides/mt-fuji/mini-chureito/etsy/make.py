import base64, pathlib, subprocess
H = pathlib.Path(__file__).parent
subprocess.run(["pdftoppm", "-r", "130", "-png", str(H.parent / "Chureito-Pagoda-Day-Plan.pdf"), str(H / "pg")], check=True)
def im(n): return "data:image/png;base64," + base64.b64encode((H / f"pg-{n}.png").read_bytes()).decode()
CSS = """body{margin:0;width:2000px;height:1500px;background:#f1ebe0;font-family:'Noto Sans',sans-serif;color:#1f2a44;display:flex;align-items:center;overflow:hidden}
.pg{height:1240px;box-shadow:0 20px 60px rgba(0,0,0,.25);border-radius:10px}
.txt{padding:0 90px;flex:1}.k{letter-spacing:.2em;color:#b23b2f;font-weight:800;font-size:34px}
h1{font-family:'Noto Serif',serif;font-size:104px;line-height:1.05;margin:20px 0}
p{font-size:44px;line-height:1.35;margin:14px 0}.tag{display:inline-block;background:#b23b2f;color:#fff;border-radius:16px;padding:16px 30px;font-size:40px;font-weight:800;margin-top:26px}
li{font-size:46px;margin:18px 0}"""
S = {
"01-hero": f"<img class=pg style='margin-left:110px' src='{im(1)}'><div class=txt><div class=k>MT. FUJI DAY TRIP FROM TOKYO</div><h1>Chureito Pagoda One-Day Plan</h1><p>Pagoda · Yoshida udon · Lake Kawaguchiko · Nenba village</p><div class=tag>8-page PDF · instant download</div></div>",
"02-plan": f"<div class=txt><div class=k>READY-MADE ITINERARY</div><h1>Every step, timed</h1><p>From the 7:30 train in Shinjuku to the last bus home.</p><p>Winter changes included.</p></div><img class=pg style='margin-right:110px' src='{im(2)}'>",
"03-pages": f"<div style='display:flex;gap:40px;margin:0 auto'><img class=pg style='height:860px' src='{im(3)}'><img class=pg style='height:860px' src='{im(4)}'><img class=pg style='height:860px' src='{im(7)}'></div>",
"04-inside": f"<img class=pg style='margin-left:110px' src='{im(4)}'><div class=txt><div class=k>WHAT'S INSIDE</div><ul><li>Train from Shinjuku: times, fare, which cars to board</li><li>Pagoda: walk, 398 steps, best seasons</li><li>Lunch, Oishi Park, Nenba: prices &amp; hours</li><li>Last buses and trains home</li><li>Checked on official sites and by phone, Nov 2026</li></ul></div>",
}
for n, b in S.items():
    (H / f"{n}.html").write_text(f"<!DOCTYPE html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>{b}</body></html>")
js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:2000,height:1500}});
for(const n of process.argv.slice(2)){await p.goto('file://'+n+'.html');await p.screenshot({path:n+'.jpg',type:'jpeg',quality:90});}await b.close()})();"""
(H / "shot.js").write_text(js)
subprocess.run(["node", str(H / "shot.js")] + [str(H / n) for n in S], check=True)
for f in list(H.glob("pg-*.png")) + list(H.glob("*.html")): f.unlink()
