#!/usr/bin/env python3
"""Render a Beamer PDF to PNGs and flag what the compiler does not report.

  python3 inspect_pdf.py talk.pdf [--tex talk.tex] [--pages 3-5,9] [--dpi 110]

Writes shots/p-NNN.png for every page and shots/contact.png (all pages on one sheet), then prints one line per
page with its frame and how much of the height below the title the content fills, followed by "<--" lines:
  WARN  content past the page edge or into the footline (beamer is silent about frames that are too tall)
  WARN  text below the type floor (7 pt = \\scriptsize at 10 pt; maths sub- and superscripts excepted)
  WARN  two pieces of text overlapping (labels on top of each other)
  CHECK content fills under 60% of the height below the title (rebalance: enlarge, spread, or merge frames)
Then open the PNGs and look: the script cannot see a label sitting on a curve or a crowded side.
Needs PyMuPDF and Pillow: pip install pymupdf pillow
"""
import argparse, os, re, sys

try:
    import pymupdf
except ImportError:
    try:
        import fitz as pymupdf
    except ImportError:
        sys.exit("pip install pymupdf pillow   (PyMuPDF renders and measures the PDF)")

MM = 72 / 25.4
FLOOR = 6.95            # points; \scriptsize at 10 pt is 7 pt
MATH = re.compile(r"(?i)(math|^cm(mi|sy|ex|bsy|mib|r)\d|^msam|^msbm|^eufm|^rsfs|^stix|^xits)")   # maths fonts, exempt from the floor


def page_set(spec, n):
    if not spec:
        return list(range(1, n + 1))
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return [p for p in out if 1 <= p <= n]


def frame_map(pdf, n):
    """page -> frame, from \\jobname.frames written by the template's shipout hook."""
    fm = {}
    path = os.path.splitext(pdf)[0] + ".frames"
    if os.path.exists(path):
        for line in open(path):
            parts = line.split()
            if len(parts) == 2:
                fm[int(parts[0])] = int(parts[1])
    return fm


def titles_of(tex):
    if not tex:
        return {}
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        from paper_tools import frames_of
        return {f["n"]: f["title"] for f in frames_of(tex)}
    except Exception:
        return {}


def spans_of(page):
    out = []
    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_MEDIABOX_CLIP      # keep text that ran off the page
    for b in page.get_text("dict", flags=flags)["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["text"].strip():
                    out.append(s)
    return out


def inspect(pdf, tex=None, spec=None, dpi=110, outdir="shots"):
    doc = pymupdf.open(pdf)
    n = doc.page_count
    fm, titles = frame_map(pdf, n), titles_of(tex)
    os.makedirs(outdir, exist_ok=True)
    flagged, thumbs = 0, []
    for p in page_set(spec, n):
        page = doc[p - 1]
        W, H = page.rect.width, page.rect.height
        pix = page.get_pixmap(dpi=dpi)
        png = os.path.join(outdir, f"p-{p:03d}.png")
        pix.save(png)
        thumbs.append((p, png))
        spans = spans_of(page)
        # the footline is the frame number at the bottom right
        foot = [s for s in spans if re.fullmatch(r"\d+(\s*/\s*\d+)?", s["text"].strip())
                and s["bbox"][1] > H - 8 * MM and s["bbox"][0] > W - 25 * MM]
        body = [s for s in spans if s not in foot]
        draws = [d["rect"] for d in page.get_drawings() if d["rect"].width * d["rect"].height < 0.9 * W * H]
        imgs = [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
        flags = []
        boxes = [pymupdf.Rect(s["bbox"]) for s in body] + draws + imgs
        # beamer moves covered overlay content far off the page; real overflow straddles an edge or sits just below
        boxes = [r for r in boxes if r.x1 > 0 and r.y1 > 0 and r.x0 < W and r.y0 < 1.6 * H]
        for r in boxes:
            if r.y1 > H + 0.5 or r.x1 > W + 0.5 or r.x0 < -0.5:
                flags.append(("WARN", "content runs off the page edge (cut off): cut, split or reformat"))
                break
        else:
            for r in boxes:
                if r.y1 > H - 5.2 * MM and r.height < 0.5 * H:
                    flags.append(("WARN", "content reaches into the footline: the frame is too tall"))
                    break
            for r in boxes:
                if r.x1 > W - 3 * MM and r.width < 0.95 * W:
                    flags.append(("WARN", "content reaches the right edge"))
                    break
        small = sorted({round(s["size"], 1) for s in body if s["size"] < FLOOR and not MATH.search(s["font"])})
        if small:
            ex = next(s["text"].strip() for s in body if round(s["size"], 1) == small[0] and not MATH.search(s["font"]))
            flags.append(("WARN", f"text at {small[0]}pt, below the 7pt floor (e.g. '{ex[:30]}')"))
        words = [s for s in body if len(s["text"].strip()) >= 2 and not MATH.search(s["font"])]
        for i in range(len(words)):
            ri = pymupdf.Rect(words[i]["bbox"])
            for j in range(i + 1, len(words)):
                rj = pymupdf.Rect(words[j]["bbox"])
                inter = ri & rj
                if inter.is_empty:
                    continue
                small_area = min(ri.width * ri.height, rj.width * rj.height) or 1
                if inter.width * inter.height > 0.35 * small_area:
                    flags.append(("WARN", f"text overlaps: '{words[i]['text'].strip()[:25]}' / '{words[j]['text'].strip()[:25]}'"))
                    break
            if flags and flags[-1][1].startswith("text overlaps"):
                break
        # fill: content height below the title, against the height available
        big = max((s["size"] for s in body if s["bbox"][1] < 0.3 * H), default=0)
        title = [s for s in body if s["size"] >= big - 0.1 and big >= 12 and s["bbox"][1] < 0.3 * H]
        fill = None
        last = fm.get(p) is None or fm.get(p + 1) != fm.get(p)        # fill is judged on a frame's final overlay
        if title and foot and last:
            ttop = max(s["bbox"][3] for s in title)
            rest = [r for r in boxes if r.y0 > ttop - 1 and r.y1 < H - 5.2 * MM + 1]
            if rest:
                top, bot = min(r.y0 for r in rest), max(r.y1 for r in rest)
                fill = (bot - top) / (H - 5.2 * MM - ttop)
                if fill < 0.6 and len(rest) > 3:
                    flags.append(("CHECK", f"content fills {fill:.0%} of the height below the title: enlarge or spread it"))
        f = fm.get(p)
        name = titles.get(f, "") if f else ""
        print(f"p.{p:<3} frame {f or '?':<3} {('fill ' + format(fill, '.0%')) if fill is not None else '':9} {name[:70]}")
        for lvl, msg in flags:
            print(f"      <-- {lvl} {msg}")
        flagged += bool(flags)
    # contact sheet
    try:
        from PIL import Image, ImageDraw
        ims = [Image.open(png) for _, png in thumbs]
        if ims:
            w = 420
            h = int(ims[0].height * w / ims[0].width)
            cols = 3
            rows = (len(ims) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * (w + 10) + 10, rows * (h + 26) + 10), "#9aa0aa")
            dr = ImageDraw.Draw(sheet)
            for k, ((p, _), im) in enumerate(zip(thumbs, ims)):
                x, y = 10 + (k % cols) * (w + 10), 10 + (k // cols) * (h + 26)
                sheet.paste(im.convert("RGB").resize((w, h)), (x, y + 16))
                dr.text((x, y), f"p.{p}  frame {fm.get(p, '?')}", fill="black")
            sheet.save(os.path.join(outdir, "contact.png"))
    except ImportError:
        pass
    print(f"{len(thumbs)} pages; {flagged} flagged; PNGs and contact.png in {outdir}/ (open every page before delivery)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf"); ap.add_argument("--tex"); ap.add_argument("--pages"); ap.add_argument("--dpi", type=int, default=110)
    ap.add_argument("--out", default="shots")
    a = ap.parse_args()
    inspect(a.pdf, a.tex, a.pages, a.dpi, a.out)
