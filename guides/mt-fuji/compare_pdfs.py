"""Compare two (or more) versions of the guide PDF and write a plain report.

Usage:
  python3 guides/mt-fuji/compare_pdfs.py OLD.pdf NEW.pdf [NEW2.pdf ...] [--out DIR]

For each NEW file it reports, against OLD:
  - page count, file size, number of links
  - links that were added or removed
  - numbers (prices, times, minutes) that appear or disappear, per page
  - pages whose text changed (with a short word-level diff)
  - pages whose look changed (pixel difference), with side-by-side images
The report is written to DIR/report.md (default: a folder next to NEW).
"""
import difflib
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops
from pypdf import PdfReader

NUM = re.compile(r"(?:¥|￥|US\$|\$)?\d[\d,.:：]*\s*(?:円|yen|min|分|h|時間|km|m)?", re.I)


def page_texts(path):
    out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
    return [re.sub(r"[ \t]+", " ", p).strip() for p in out.split("\f")][: len(PdfReader(path).pages)]


def links(path):
    found = []
    for i, p in enumerate(PdfReader(path).pages, 1):
        for a in p.get("/Annots") or []:
            a = a.get_object()
            uri = (a.get("/A") or {}).get("/URI")
            if uri:
                found.append((i, str(uri)))
    return found


def nums(text):
    return sorted(set(m.group(0).strip() for m in NUM.finditer(text) if any(c.isdigit() for c in m.group(0))))


def render(path, page, tmp, dpi=60):
    base = os.path.join(tmp, f"{abs(hash(path))}-{page}")
    subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(page), "-l", str(page), "-png", "-singlefile", path, base], check=True)
    return Image.open(base + ".png").convert("RGB")


def visual_change(a, b):
    if a.size != b.size:
        b = b.resize(a.size)
    d = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 40 else 0)
    return sum(d.histogram()[255:]) / (a.size[0] * a.size[1])


def word_diff(a, b, limit=600):
    sm = difflib.SequenceMatcher(None, a.split(), b.split())
    parts = []
    aw, bw = a.split(), b.split()
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        old, new = " ".join(aw[i1:i2]), " ".join(bw[j1:j2])
        parts.append(f"[-{old}-] → [+{new}+]" if op == "replace" else (f"[-{old}-]" if op == "delete" else f"[+{new}+]"))
    s = " / ".join(parts)
    return s[:limit] + (" …" if len(s) > limit else "")


def compare(old, new, out):
    os.makedirs(out, exist_ok=True)
    to, tn = page_texts(old), page_texts(new)
    lo, ln = links(old), links(new)
    r = [f"# Compare\n\n- OLD: {os.path.basename(old)}\n- NEW: {os.path.basename(new)}\n",
         "| | OLD | NEW |\n|---|---|---|",
         f"| pages | {len(to)} | {len(tn)} |",
         f"| size MB | {os.path.getsize(old)/1e6:.1f} | {os.path.getsize(new)/1e6:.1f} |",
         f"| links | {len(lo)} | {len(ln)} |\n"]
    so, sn = set(u for _, u in lo), set(u for _, u in ln)
    if so ^ sn:
        r.append("## Links added / removed")
        r += [f"- added: {u}" for u in sorted(sn - so)] + [f"- removed: {u}" for u in sorted(so - sn)]
        r.append("")
    r.append("## Pages that changed")
    changed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(max(len(to), len(tn))):
            a = to[i] if i < len(to) else ""
            b = tn[i] if i < len(tn) else ""
            na, nb = nums(a), nums(b)
            txt = a != b
            try:
                ia, ib = render(old, i + 1, tmp), render(new, i + 1, tmp)
                vis = visual_change(ia, ib)
            except Exception:
                ia = ib = None
                vis = 1.0
            if not txt and vis < 0.002:
                continue
            changed += 1
            r.append(f"\n### Page {i+1}  (look changed {vis*100:.1f}%)")
            if set(na) != set(nb):
                r.append(f"- numbers removed: {sorted(set(na)-set(nb))}")
                r.append(f"- numbers added: {sorted(set(nb)-set(na))}")
            if txt:
                r.append(f"- text: {word_diff(a, b)}")
            if ia is not None and vis >= 0.002:
                w, h = ia.size
                sbs = Image.new("RGB", (w * 2 + 10, h), "white")
                sbs.paste(ia, (0, 0)); sbs.paste(ib.resize((w, h)), (w + 10, 0))
                name = f"p{i+1:03d}.png"
                sbs.save(os.path.join(out, name))
                r.append(f"- side by side (left OLD, right NEW): {name}")
    r.insert(6, f"**{changed} page(s) changed.**\n")
    with open(os.path.join(out, "report.md"), "w") as f:
        f.write("\n".join(r) + "\n")
    return changed


if __name__ == "__main__":
    args = sys.argv[1:]
    out_root = None
    if "--out" in args:
        k = args.index("--out"); out_root = args[k + 1]; del args[k:k + 2]
    old, news = args[0], args[1:]
    for n in news:
        out = os.path.join(out_root or os.path.dirname(os.path.abspath(n)), "compare-" + os.path.splitext(os.path.basename(n))[0])
        print(n, "->", compare(old, n, out), "pages changed; report:", os.path.join(out, "report.md"))
