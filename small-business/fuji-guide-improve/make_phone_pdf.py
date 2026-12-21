"""Large-text phone PDF (one language) from the phone reading view, with the static course chart.
Run from guides/mt-fuji after webread.py:  python3 make_phone_pdf.py <guide_dir> <lang> <out.pdf>"""
import sys, pathlib, subprocess
G, LANG, OUTPDF = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
sys.path.insert(0, str(G))
import chart, i18n, magazine, photos as ph
ph.WEB[0] = True; magazine.SINGLE[0] = True; magazine.REVIEW[0] = False
T = magazine.load_text(LANG)
static = chart.chart(LANG, T["finder"]["title"], T["finder"]["tips"], i18n.to_hant)
body = magazine.language_book(LANG, static, magazine.know_rows(LANG)) + magazine.credits_page()
ph.WEB[0] = False
R = G / "dist" / "webbook"
html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="read/style.css"><style>'
        'html,body{margin:0;background:#f7f3ec}.read{width:240px;zoom:1.6}@page{size:95mm 169mm;margin:0}.read .in>*,.read .in>*>*,.read tr,.read .card,.read .lc{break-inside:avoid}.read .tb.wide{overflow:visible!important;height:auto!important}</style></head>'
        f'<body><div class="read">{body}</div></body></html>')
(R / f"phone-{LANG}.html").write_text(html, encoding="utf-8")
js_old = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:384,height:684}});"
      f"await p.goto('file://{R}/phone-{LANG}.html',{{waitUntil:'networkidle'}});await p.pdf({{path:'{OUTPDF}',preferCSSPageSize:true,printBackground:true}});await b.close();}})()")
subprocess.run(["node", "-e", js_old], check=True)
print(OUTPDF)
