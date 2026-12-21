#!/usr/bin/env python3
"""Read a theory paper PDF, and check a Beamer talk against it.

  python3 paper_tools.py extract  paper.pdf paper/         page texts, labeled statements, proofs and their tools,
                                                           storyline candidates, warnings -> paper/summary.md,
                                                           and paper/statements.json to fill from page images
  python3 paper_tools.py render   paper.pdf paper/ 3,7-9   page images paper/img/p-007.png for exact reading
  python3 paper_tools.py check    talk.tex paper/ [--map notation_map.json] [--spelling british|american]
                                                           fidelity report -> paper/fidelity_report.md
                                                           (result boxes are compared with paper/statements.json)
  python3 paper_tools.py coverage storyboard.md|talk.tex paper/ [--min-mentions 3]
                                                           omissions: high-importance statements the talk leaves out
                                                           -> paper/coverage_report.md
  python3 paper_tools.py prose    talk.tex [--out paper/prose.md]
                                                           the deck's words frame by frame, for the humanising pass
  python3 paper_tools.py protect  talk.before.tex talk.tex
                                                           what a language edit changed that it must not: maths,
                                                           numbers, labels, citations, result boxes, SRC lines, scope words

Pages are PDF page indices (1 = first page of the file), which is what SRC anchors use.
The text layer garbles fractions, integrals and stacked sub/superscripts: anything with math is confirmed
on the page image, never from this text alone.
"""
import argparse, difflib, json, os, re, subprocess, sys, unicodedata
from collections import Counter

KINDS = "Theorem|Proposition|Lemma|Corollary|Definition|Assumption|Claim|Example|Conjecture|Remark|Condition|Axiom|Fact|Observation"
ABBR = {"thm": "Theorem", "prop": "Proposition", "lem": "Lemma", "cor": "Corollary", "def": "Definition",
        "ass": "Assumption", "asm": "Assumption", "ex": "Example", "conj": "Conjecture", "rem": "Remark"}
LABEL = re.compile(rf"^\s*(?P<kind>{KINDS})\s+(?P<num>[A-Z]?\d+(?:\.\d+)*[a-z]?)\s*(?P<name>\([^)]{{1,80}}\))?\s*[.:](?!\d)\s*",
                   re.I | re.M)
PROOF = re.compile(rf"^\s*Proof(?:\s+of\s+(?P<kind>{KINDS})\s+(?P<num>[A-Z]?\d+(?:\.\d+)*[a-z]?))?\s*[.:]", re.I | re.M)
TOOLS = ["fixed point", "Brouwer", "Kakutani", "Tarski", "Schauder", "envelope theorem", "implicit function theorem",
         "integration by parts", "pointwise maxim", "revelation principle", "single crossing", "single-crossing",
         "supermodular", "Topkis", "monotone comparative statics", "Milgrom", "virtual valu", "ironing",
         "concavification", "Bayes plausib", "martingale", "Blackwell", "duality", "Lagrang", "Kuhn-Tucker",
         "KKT", "separating hyperplane", "Berge", "maximum theorem", "contraction mapping", "Bellman",
         "dynamic programming", "induction", "intermediate value", "Farkas", "Hall's", "Zorn", "compactness",
         "dominated convergence", "one-shot deviation", "backward induction", "first-order approach", "Myerson"]
CONTRIB = re.compile(r"\b(we show|this paper shows|we prove|our main result|we find|we characterize|we establish|"
                     r"we provide|this paper (studies|asks|develops|proposes|introduces)|main contribution|we derive)\b", re.I)
CITE = re.compile(r"\b([A-Z][A-Za-z'\-]+(?:,? (?:and|&) [A-Z][A-Za-z'\-]+| et al\.)?),? \(?((?:19|20)\d\d)[a-z]?\)?")
QUALIFIERS = ["unique", "uniquely", "always", "never", "every", "only", "if and only if", "iff", "necessary",
              "sufficient", "generic", "generically", "strictly", "all", "any", "robust", "general"]
PRIORITY = re.compile(r"\b(first (paper|to|study|result|model)|we are the first|novel|new (result|approach|method|insight))\b", re.I)
NOT_AUTHORS = {"Section", "Proposition", "Theorem", "Lemma", "Figure", "Table", "Example", "Assumption", "Appendix",
               "Step", "Version", "Draft", "January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December"}


CORE = {"Theorem", "Proposition", "Corollary", "Definition", "Assumption", "Condition", "Axiom"}


def importance(it, k=3):
    """H = the paper leans on it: a core statement cited in the introduction or >= k times elsewhere
    (lemmas, examples and remarks only when the introduction cites them). M = cited at least once. L = never cited."""
    if it["in_intro"] or (it["kind"] in CORE and it["mentions"] >= k):
        return "H"
    return "M" if it["mentions"] else "L"


def key_pat(key):
    """Regex for a label in prose: 'Proposition 2.1', 'Prop. 2.1', 'Prop 2.1'."""
    kind, num = key.split(" ", 1)
    ab = "|".join(a.capitalize() + r"\.?" for a, k in ABBR.items() if k == kind)
    return re.compile(rf"\b(?:{kind}s?{'|' + ab if ab else ''})\s+{re.escape(num)}(?![\d.]*\d)", re.I)


# ---------- reading a Beamer source ----------
def strip_comments(s):
    return re.sub(r"(?<!\\)%.*", "", s)


def brace(s, i):
    """Index of the '}' that closes the '{' at s[i] (escaped braces skipped)."""
    d, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2; continue
        if c == "{":
            d += 1
        elif c == "}":
            d -= 1
            if d == 0:
                return j
        j += 1
    return len(s) - 1


def skip_ws(s, j):
    while j < len(s) and s[j] in " \t\n":
        j += 1
    return j


def skip_opts(s, j):
    """Skip overlay specs <..> and optional arguments [..] that follow a command."""
    while True:
        k = skip_ws(s, j)
        if k < len(s) and s[k] == "<":
            e = s.find(">", k); j = (e + 1) if e > 0 else k; continue
        if k < len(s) and s[k] == "[":
            d, e = 0, k
            while e < len(s):
                d += {"[": 1, "]": -1}.get(s[e], 0)
                if d == 0:
                    break
                e += 1
            j = e + 1; continue
        return j


def sub_cmd(s, name, n, fn):
    """Replace every \\name<..>[..]{a1}..{an} by fn([a1..an]); a command with fewer arguments is left alone."""
    pat, out, i = re.compile(r"\\" + re.escape(name) + r"(?![A-Za-z@])"), [], 0
    while True:
        m = pat.search(s, i)
        if not m:
            out.append(s[i:]); break
        j, args = skip_opts(s, m.end()), []
        for _ in range(n):
            k = skip_ws(s, j)
            if k < len(s) and s[k] == "{":
                e = brace(s, k); args.append(s[k + 1:e]); j = e + 1
            else:
                break
        if len(args) < n:
            out.append(s[i:m.end()]); i = m.end(); continue
        out.append(s[i:m.start()]); out.append(fn(args)); i = j
    return "".join(out)


def tikz_text(t):
    """The words a TikZ picture shows: node texts and axis labels, not coordinates or options."""
    out = []
    for m in re.finditer(r"\bnode\b|\b(?:x|y)?label\s*=\s*|\btitle\s*=\s*|\bpin\s*=\s*", t):
        j = m.end()
        while True:
            j = skip_ws(t, j)
            if t.startswith("at", j) and not t[j + 2:j + 3].isalpha():
                j += 2; continue
            if j < len(t) and t[j] in "[(":
                op, cl, d, k = t[j], "])"["[(".index(t[j])], 0, j
                while k < len(t):
                    d += (t[k] == op) - (t[k] == cl)
                    if d == 0:
                        break
                    k += 1
                j = k + 1; continue
            break
        if j < len(t) and t[j] == "{":
            out.append(t[j + 1:brace(t, j)])
    return " ; ".join(out)


DROP = {"label": 1, "ref": 1, "eqref": 1, "includegraphics": 1, "vspace": 1, "hspace": 1, "vspace*": 1, "hspace*": 1,
        "color": 1, "pgfmathsetmacro": 2, "setlength": 2, "rule": 2, "hypertarget": 1, "cite": 1, "citep": 1, "citet": 1,
        "rowcolor": 1, "cellcolor": 1, "cmidrule": 1, "keyrow": 1, "setbeamercolor": 2, "setbeamertemplate": 2,
        "definecolor": 3, "colorlet": 2, "usetikzlibrary": 1, "tikzset": 1, "tcbset": 1, "column": 1,
        "renewcommand": 2, "newcommand": 2, "setcounter": 2, "addtocounter": 2, "setbeamerfont": 2}
PARTIAL = {"textcolor": (2, [1]), "colorbox": (2, [1]), "hyperlink": (2, [1]), "href": (2, [1]), "multicolumn": (3, [2]),
           "secrow": (2, [1]), "resizebox": (3, [2]), "scalebox": (2, [1]), "raisebox": (2, [1]), "parbox": (2, [1])}
ENV_ARGS = {"column": 1, "minipage": 1, "tabular": 1, "tabularx": 2, "tabular*": 2, "array": 1}
MATHENV = r"equation\*?|align\*?|gather\*?|multline\*?|displaymath"


def detex(s, lines=False):
    """Readable text from Beamer source. Maths stays as \\( .. \\) / \\[ .. \\] for the checks."""
    s = strip_comments(s)
    if lines:                                                   # source line breaks are spaces; \par starts a line
        s = re.sub(r"\n[ \t]*\n", lambda m: "\\par ", s).replace("\n", " ")
    s = re.sub(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", lambda m: " " + tikz_text(m.group(0)) + " ", s, flags=re.S)
    s = re.sub(r"\\\\\s*(\[[^\]]*\])?", "\n", s)              # line breaks first: \\[2pt] is not display maths
    s = sub_cmd(s, "eqbox", 1, lambda a: " \\[" + a[0] + "\\] ")
    s = re.sub(rf"\\begin\{{({MATHENV})\}}(.*?)\\end\{{\1\}}", lambda m: " \\[" + m.group(2) + "\\] ", s, flags=re.S)
    s = re.sub(r"\$\$(.+?)\$\$", r" \\[\1\\] ", s, flags=re.S)
    s = re.sub(r"(?<!\\)\$(.+?)(?<!\\)\$", r"\\(\1\\)", s, flags=re.S)
    keep = []
    def hold(m):
        keep.append(m.group(0)); return f"\x00{len(keep) - 1}\x00"
    s = re.sub(r"(?<!\\)\\\(.+?\\\)|(?<!\\)\\\[.+?\\\]", hold, s, flags=re.S)
    s = re.sub(r"\\([%&_#$])", lambda m: {"%": "\x01p", "&": "\x01a", "_": "_", "#": "#", "$": "$"}[m.group(1)], s)
    for env, n in ENV_ARGS.items():
        s = sub_cmd(s, "begin{" + env + "}", n, lambda a: " ")
    s = re.sub(r"\\begin\{[^}]*\}(\s*(<[^>]*>|\[[^\]]*\]))*|\\end\{[^}]*\}", " ", s)
    for name, n in DROP.items():
        s = sub_cmd(s, name, n, lambda a: " ")
    for name, (n, ks) in PARTIAL.items():
        s = sub_cmd(s, name, n, lambda a, ks=ks: " " + " ".join(a[k] for k in ks) + " ")
    s = re.sub(r"\\item\b(<[^>]*>)?(\[[^\]]*\])?", "\n- ", s)
    s = re.sub(r"\\par\b|\\\\(\[[^\]]*\])?", "\n", s)
    s = re.sub(r"\\[,;:! ]", " ", s)
    s = re.sub(r"\\[A-Za-z@]+\*?(<[^>]*>)?(\[[^\]]*\])?", " ", s)
    s = s.replace("~", " ").replace("&", " | ").replace("{", "").replace("}", " ")
    s = s.replace("\x01p", "%").replace("\x01a", "&").replace("``", "\u201c").replace("''", "\u201d").replace("---", "\u2014").replace("--", "\u2013")
    s = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], s)
    if lines:
        return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in s.split("\n") if l.strip())
    return re.sub(r"\s+", " ", s).strip()


def frames_of(path):
    """One dict per \\begin{frame} in source order: n, line, title, text (detexed, maths kept), notes (lines kept),
    raw (source without notes), boxes [(label, inner source)] of result environments, backup (after \\appendix)."""
    src = strip_comments(open(path, errors="replace").read())
    d0 = max(src.find("\\begin{document}"), 0)
    app = src.find("\\appendix", d0)
    out = []
    for m in re.finditer(r"\\begin\{frame\}", src[d0:]):
        a = d0 + m.end()
        e = src.find("\\end{frame}", a)
        if e < 0:
            break
        body = src[a:e]
        body = body[skip_opts(body, 0):]                          # <..>[label=..] of the frame itself
        j = skip_ws(body, 0)
        title = body[j + 1:brace(body, j)] if j < len(body) and body[j] == "{" else ""
        ft = []
        sub_cmd(body, "frametitle", 1, lambda x: ft.append(x[0]) or "")
        title = ft[0] if ft else title
        notes = []
        rest = sub_cmd(body, "note", 1, lambda x: notes.append(x[0]) or " ")
        boxes = []
        for bm in re.finditer(r"\\begin\{result\}", rest):
            k = skip_ws(rest, skip_opts(rest, bm.end()))
            if k < len(rest) and rest[k] == "{":
                kb = brace(rest, k)
                be = rest.find("\\end{result}", kb)
                boxes.append((rest[k + 1:kb].strip(), rest[kb + 1:be if be > 0 else len(rest)]))
        out.append(dict(n=len(out) + 1, line=src.count("\n", 0, d0 + m.start()) + 1, title=detex(title),
                        text=detex(rest), notes=detex("\n\\par\n".join(notes), lines=True), raw=rest,
                        boxes=boxes, backup=app > 0 and d0 + m.start() > app))
    return out


def pdftext(pdf):
    # -raw keeps the content-stream order: right for LaTeX two-column papers, where the default mode mixes columns
    out = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", pdf, "-"], capture_output=True, text=True, check=True).stdout
    out = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", out)    # re-join words hyphenated at line ends
    pages = out.split("\f")
    return pages[:-1] if pages and not pages[-1].strip() else pages


def norm(s, cmap=None):
    """Normalize for comparison: unify primes/minus/Greek variants, drop spaces and sub/superscript markers."""
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\u2060", "")                         # word joiner
    for a, b in (cmap or {}).items():
        s = s.replace(a, b)
    s = s.translate(str.maketrans({"′": "'", "’": "'", "‘": "'", "−": "-", "–": "-",
                                   "—": "-", "∆": "Δ", "µ": "μ", "ε": "ϵ",
                                   "ϕ": "φ", "\u00a0": " "}))
    return re.sub(r"[\s_^{}]", "", s)


def is_heading(lines, i):
    l = lines[i].strip()
    m = re.match(r"^((?:\d{1,2}(?:\.\d{1,2})*)|[A-Z]|[IVX]{1,4})\.?(\s+(.{2,70}))?$", l)
    if not m:
        return None
    title = m.group(3) or next((x.strip() for x in lines[i + 1:i + 4] if x.strip()), "")  # number alone: title below
    words = title.split()
    if (not title or not re.fullmatch(r"[A-Z][A-Za-z'’\- :]*[A-Za-z]", title) or len(words) > 8
            or words[-1].lower() in ("the", "a", "an", "of", "and", "to", "with", "as", "when", "in", "for", "i")):
        return None
    return f"{m.group(1)} {title}"


def extract(pdf, outdir):
    os.makedirs(outdir, exist_ok=True)
    pages = pdftext(pdf)
    flat, offs = "", []                                  # flat text with page offsets for spans
    for t in pages:
        offs.append(len(flat)); flat += t + "\n"
    page_of = lambda pos: max(i for i, o in enumerate(offs) if o <= pos) + 1
    flags, printed = [], {}
    for i, t in enumerate(pages, 1):
        chars = len(re.sub(r"\s", "", t))
        lines = [l for l in t.splitlines() if l.strip()]
        short = sum(len(l.strip()) <= 4 for l in lines) / max(1, len(lines))
        imgs = subprocess.run(["pdfimages", "-list", "-f", str(i), "-l", str(i), pdf], capture_output=True, text=True).stdout
        if chars < 200 and len(imgs.splitlines()) > 2:
            flags.append(f"p.{i}: almost no text layer ({chars} chars) but an image: scanned page; OCR or read the image")
        elif short > 0.2:
            flags.append(f"p.{i}: math-heavy ({short:.0%} fragment lines): read statements and equations from the image")
        if re.search(r"JSTOR|This content downloaded from|Terms and Conditions of Use", t) and i == 1:
            flags.append("p.1: JSTOR or publisher cover page; printed page numbers differ from PDF page indices")
        for l in lines[:2] + lines[-2:]:
            m = re.match(r"^\s*(\d{1,4})\s*$|^\s*(\d{1,4})\s+[A-Z][^.]{5,}$|^.*[A-Za-z]\s+(\d{1,4})\s*$", l)
            if m:
                printed[i] = int(next(g for g in m.groups() if g)); break
    offset = Counter(p - i for i, p in printed.items()).most_common(1)

    heads = []
    for pi, t in enumerate(pages, 1):
        ls = t.splitlines()
        for j in range(len(ls)):
            h = is_heading(ls, j)
            if h and not LABEL.match(ls[j]):
                heads.append({"title": h, "page": pi})
    intro_end = next((flat.find(h["title"].split(" ", 1)[1], offs[h["page"] - 1]) for h in heads
                      if re.match(r"^(2|II)\b", h["title"])), offs[min(2, len(offs) - 1)])

    marks = [("label", m) for m in LABEL.finditer(flat)] + [("proof", m) for m in PROOF.finditer(flat)]
    heads_pos = [flat.find(h["title"].split(" ", 1)[1], offs[h["page"] - 1]) for h in heads]
    refs_at = max((m.start() for m in re.finditer(r"^\s*(References|Bibliography|REFERENCES)\s*$", flat, re.M)), default=-1)
    stops = sorted([m.start() for _, m in marks] + [p for p in heads_pos if p >= 0] + [refs_at, len(flat)])
    nxt = lambda pos: next(s for s in stops if s > pos)
    items, proofs = [], []
    def starts_paragraph(pos):                          # "...the building block for\nTheorem 1." is a wrapped mention
        before = flat[max(0, pos - 300):pos].rstrip(" \t")
        if before.endswith("\n\n") or not before.strip():
            return True
        prev = before.rstrip().splitlines()[-1].rstrip()
        return bool(re.search(r"[.:;)\]]\d{0,2}$|^\(?\d+\)?$", prev)) or len(prev) < 40 and not prev.endswith(",")
    for typ, m in sorted(marks, key=lambda x: x[1].start()):
        if typ == "label" and (not starts_paragraph(m.start()) or not re.match(r"[ \t]*\S", flat[m.end():m.end() + 3])):
            continue
        end = min(nxt(m.start()), m.end() + 1500)
        body = re.sub(r"\s+", " ", flat[m.end():end]).strip()
        if typ == "label":
            kind = m.group("kind").capitalize()
            key = f"{kind} {m.group('num')}"
            if any(it["key"] == key for it in items):
                continue                                  # restated later (e.g. in an appendix): keep the first
            abbr = "|".join(a.capitalize() + r"\." for a, k in ABBR.items() if k == kind)
            pat = rf"\b({kind}s?|{abbr})\s+{re.escape(m.group('num'))}\b"
            ment = [x.start() for x in re.finditer(pat, flat, re.I) if x.start() != m.start()]
            items.append({"key": key, "kind": kind, "num": m.group("num"), "name": (m.group("name") or "").strip("()"),
                          "page": page_of(m.start()), "pos": m.start(), "text": body[:1200],
                          "mentions": len(ment), "in_intro": any(p < intro_end for p in ment),
                          "math": bool(re.search(r"[=<>≤≥∈∑∫]|\b[a-zA-Zθπ]\s*\(", body[:600]))})
        else:
            owner = f"{m.group('kind').capitalize()} {m.group('num')}" if m.group("kind") else \
                next((it["key"] for it in reversed(items) if it["pos"] < m.start()), None)
            text = re.sub(r"\s+", " ", flat[m.start():end])
            proofs.append({"of": owner, "pages": f"{page_of(m.start())}-{page_of(end - 1)}", "chars": end - m.start(),
                           "tools": sorted({t for t in TOOLS if t.lower() in text.lower()})})
    for it in items:
        it.pop("pos")
    intro = re.sub(r"\s+", " ", flat[:intro_end])
    abstract = re.search(r"Abstract\.?\s*(.{50,1500}?)(?:\s1\.?\s+Introduction|\sIntroduction|\sKeywords|\sJEL)", intro, re.I)
    contrib = [s.strip() for s in re.split(r"(?<=[.!?])\s+", intro) if CONTRIB.search(s)][:8]
    refs = flat[refs_at:] if refs_at >= 0 else ""
    intro_cites = Counter(f"{a} ({y})" for a, y in CITE.findall(intro) if a.split()[0] not in NOT_AUTHORS)
    data = {"pdf": os.path.abspath(pdf), "pages": len(pages), "printed_page_offset": offset[0][0] if offset else None,
            "flags": flags, "abstract": abstract.group(1).strip() if abstract else None, "contributions": contrib,
            "sections": heads, "items": items, "proofs": proofs, "intro_citations": intro_cites.most_common(15),
            "references_found": bool(refs), "tools_in_paper": sorted({t for t in TOOLS if t.lower() in re.sub(r"\s+", " ", flat).lower()})}
    json.dump(data, open(os.path.join(outdir, "inventory.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(pages, open(os.path.join(outdir, "pages.json"), "w"), ensure_ascii=False)
    open(os.path.join(outdir, "references.txt"), "w").write(refs)
    sp = os.path.join(outdir, "statements.json")          # verbatim store, filled from page images (never overwritten)
    if not os.path.exists(sp):
        json.dump([{"key": it["key"], "page": it["page"], "text": "", "text_layer": it["text"][:300]}
                   for it in items if importance(it) == "H"], open(sp, "w"), indent=1, ensure_ascii=False)
    S = [f"# Paper map: {os.path.basename(pdf)} ({len(pages)} pages)", ""]
    if data["printed_page_offset"]:
        S.append(f"Printed page = PDF page + {data['printed_page_offset']} (anchors use PDF pages).")
    S += ["## Warnings"] + [f"- {f}" for f in flags or ["none"]]
    S += ["", "## Abstract", data["abstract"] or "(not found: read page 1)", "", "## The paper's own pitch sentences"]
    S += [f"- {c}" for c in contrib] or ["- (none found: read the introduction)"]
    S += ["", "## Sections"] + [f"- p.{h['page']}: {h['title']}" for h in heads]
    S += ["", "## Labeled statements (mentions = times cited elsewhere; intro = cited in the introduction; "
          "imp = H/M/L, the starting importance for the ledger)",
          "| Key | Name | Page | Mentions | Intro | Imp | Math | Start of statement |", "|---|---|---|---|---|---|---|---|"]
    S += [f"| {it['key']} | {it['name']} | {it['page']} | {it['mentions']} | {'yes' if it['in_intro'] else ''} | "
          f"{importance(it)} | {'yes' if it['math'] else ''} | {it['text'][:110].replace('|', '/')} |" for it in items]
    S += ["", f"statements.json lists the {sum(importance(it) == 'H' for it in items)} H statements with empty text: "
          "transcribe each from its page image, one per pass, and add any other statement a slide will box."]
    S += ["", "## Proofs", "| Of | Pages | Length (chars) | Tools named |", "|---|---|---|---|"]
    S += [f"| {p['of']} | {p['pages']} | {p['chars']} | {', '.join(p['tools'])} |" for p in proofs]
    S += ["", "## Works cited in the introduction"] + [f"- {c} x{n}" for c, n in data["intro_citations"]]
    S += ["", "## Tools named anywhere: " + ", ".join(data["tools_in_paper"])]
    open(os.path.join(outdir, "summary.md"), "w").write("\n".join(S) + "\n")
    print("\n".join(S))


def render(pdf, outdir, spec):
    os.makedirs(os.path.join(outdir, "img"), exist_ok=True)
    pages = set()
    for part in spec.split(","):
        a, _, b = part.partition("-")
        pages.update(range(int(a), int(b or a) + 1))
    for p in sorted(pages):
        dst = os.path.join(outdir, "img", f"p-{p:03d}")
        subprocess.run(["pdftoppm", "-r", "130", "-png", "-singlefile", "-f", str(p), "-l", str(p), pdf, dst], check=True)
        print(os.path.abspath(dst + ".png"))


def coverage(target, outdir, k=3):
    """Omission check: every H statement must be on a frame, in the notes, or on a 'CUT:' line with a reason.
    Works on the Beamer source (.tex) or on a storyboard (markdown). Flags only H items; M/L omissions are listed, not flagged."""
    inv = json.load(open(os.path.join(outdir, "inventory.json")))
    if target.endswith(".tex"):
        parts = [(f"frame {f['n']}", f["text"], f["notes"]) for f in frames_of(target)]
    else:
        parts = [("storyboard", "", open(target).read())]
    rows, miss, chk, n_on = [], [], [], 0
    for it in inv["items"]:
        imp, pat, where = importance(it, k), key_pat(it["key"]), []
        for name, body, notes in parts:
            if pat.search(body): where.append(name)
            elif any(re.match(r"\s*[-*]?\s*CUT:", l) and pat.search(l) for l in notes.splitlines()): where.append("CUT")
            elif pat.search(notes): where.append(f"{name} notes" if name != "storyboard" else "storyboard")
        where = list(dict.fromkeys(where))
        on_slide = any(w.startswith("frame") and not w.endswith("notes") for w in where)
        n_on += imp == "H" and on_slide
        if imp == "H" and not where:
            miss.append(f"{it['key']} (p.{it['page']}; {'intro, ' if it['in_intro'] else ''}{it['mentions']} mentions): "
                        "not on a frame, in the notes or on a CUT: line; add it where it serves the story, or cut it with a reason")
        rows.append(f"| {it['key']} | {imp} | {it['page']} | {it['mentions']} | {'yes' if it['in_intro'] else ''} | {', '.join(where) or '-'} |")
    top = max(inv["items"], key=lambda it: (it["in_intro"], it["mentions"]), default=None)
    if top and importance(top, k) == "H" and parts[0][0] != "storyboard" and \
            not any(key_pat(top["key"]).search(b) for _, b, _ in parts):
        chk.append(f"{top['key']} is the paper's most-cited result and is not on any frame; confirm the featured result")
    rep = ["# Coverage report", f"Target: {target}", "", "| Key | Imp | Page | Mentions | Intro | Where |", "|---|---|---|---|---|---|"] + rows
    rep += ["", "## The paper's pitch sentences (map each to a slide or the notes; the idea counts, not the words)"]
    rep += [f"- {c}" for c in inv.get("contributions", [])] or ["- (none found)"]
    rep += ["", "## MISS (high importance, absent)"] + [f"- {m}" for m in miss] + ["", "## CHECK"] + [f"- {c}" for c in chk]
    open(os.path.join(outdir, "coverage_report.md"), "w").write("\n".join(rep) + "\n")
    for m in miss: print("MISS ", m)
    for c in chk: print("CHECK", c)
    nh, ncut = sum(importance(it, k) == "H" for it in inv["items"]), sum(r.endswith("| CUT |") and "| H |" in r for r in rows)
    print(f"{nh} high-importance statements: {nh - ncut - len(miss)} placed"
          + (f" ({n_on} on a frame)" if parts[0][0] != "storyboard" else "")
          + f", {ncut} cut with a reason, {len(miss)} missing; report {os.path.join(outdir, 'coverage_report.md')}")


SCOPE = ["almost surely", "with probability one", "with positive probability", "there exist", "there exists", "weakly",
         "strictly", "if and only if", "iff", "only if", "for all", "for every", "for any", "for some", "generic",
         "generically", "unique", "uniquely", "at least", "at most", "sufficiently", "in the limit"]


def texnorm(t, cmap=None):
    """Canonical TeX for comparison: notation map, primes, synonyms, no spacing commands, braces or blanks."""
    for a, b in (cmap or {}).items():
        t = t.replace(a, b)
    t = t.replace("′", "'").replace("\\prime", "'")
    t = re.sub(r"\\(left|right|big|Big|bigg|Bigg|displaystyle|textstyle|text|mathrm|textrm|operatorname|quad|qquad)(?![A-Za-z])", "", t)
    t = re.sub(r"\\[,;:! ]", "", t)
    t = re.sub(r"\\(le|ge|ne)q(?![A-Za-z])", r"\\\1", t)
    t = re.sub(r"\\to(?![A-Za-z])", r"\\rightarrow", t.replace("\\lbrace", "\\{").replace("\\rbrace", "\\}"))
    return re.sub(r"[\s{}^]", "", t)


def math_of(s):
    return [m.group(1) or m.group(2) or m.group(3) or m.group(4)
            for m in re.finditer(r"\\\((.+?)\\\)|\\\[(.+?)\\\]|\$\$(.+?)\$\$|\$(.+?)\$", s, re.S)]


def top_commas(x):
    """Split a formula at commas outside brackets: 'M, M\'' -> ['M', "M'"], but 'f(x, y)' stays whole."""
    parts, depth, cur = [], 0, ""
    for ch in x:
        depth += ch in "([{" and 1 or (ch in ")]}" and -1 or 0)
        if ch == "," and depth == 0:
            parts.append(cur); cur = ""
        else:
            cur += ch
    return [p for p in parts + [cur] if p.strip()]


AMERICAN = re.compile(r"\b(travel(?:er|ers|ed|ing)|model(?:ed|ing)|label(?:ed|ing)|behavior\w*|favor\w*|color(?!:)\w*|center(?:ed|s)?|"
                      r"analyz\w*|\w+iz(?:e|es|ed|ing|ation|ations)|defense|program(?!m))\b")
BRIT_OK = {"size", "sizes", "sized", "seize", "prize", "prizes", "capsize"}
BRITISH = re.compile(r"\b((?:colo|behavio|favo|hono|labo|neighbo|rumo|harbo|flavo|vapo|humo|endeavo|savo|armo|odo|vigo|rigo)ur(?:s|ed|ing|able|ite|ites)?|"
                     r"travell(?:er|ers|ed|ing)|modell(?:ed|ing)|labell(?:ed|ing)|centre[sd]?|defence|programme[sd]?|"
                     r"analys(?:e|es|ed|ing)|\w*(?:real|organ|recogn|character|maxim|minim|random|optim|general|normal|util|"
                     r"special|summar|categor|emphas|prior|parameter|standard|formal|visual|symbol)is(?:e|es|ed|ing|ation|ations))\b", re.I)


def check(src, outdir, mapfile, spelling=None):
    """Fidelity and wording check of a Beamer source (template conventions: one \\note{} per frame whose last line
    is 'SRC: ...'; formal results in \\begin{result}[X]{Label} ... \\end{result}). WARN = fix; CHECK = confirm on
    the page image. Frames are numbered in source order, as build.py and inspect_pdf.py number them."""
    inv = json.load(open(os.path.join(outdir, "inventory.json")))
    pages = json.load(open(os.path.join(outdir, "pages.json")))
    refs = open(os.path.join(outdir, "references.txt")).read()
    cmap = json.load(open(mapfile)) if mapfile else {}
    items = {it["key"]: it for it in inv["items"]}
    sp = os.path.join(outdir, "statements.json")
    stm = {s["key"]: s for s in json.load(open(sp))} if os.path.exists(sp) else None
    allnorm = norm(" ".join(pages), cmap)
    frames = frames_of(src)
    warn, chk, rep, visual = [], [], ["# Fidelity report", f"Deck: {src} | Paper: {inv['pdf']}", ""], set()
    nomath = lambda t: re.sub(r"\\\(.+?\\\)|\\\[.+?\\\]|\$\$.+?\$\$|\$.+?\$", " ", t, flags=re.S)
    for f in frames:
        n, text, notes, title = f["n"], f["text"], f["notes"], f["title"]
        if not notes.strip() and n > 1: warn.append(f"frame {n}: no speaker notes")
        src_line = " ; ".join(l.split(":", 1)[1] for l in notes.splitlines() if l.startswith("SRC:"))
        if n > 1 and not src_line.strip(): warn.append(f"frame {n}: no SRC line")
        anchored, keys = set(), set()
        for a in [x.strip() for x in src_line.split(";") if x.strip()]:
            pg = re.search(r"pp?\.\s*(\d+)(?:\s*-\s*(\d+))?", a)
            pr = set(range(int(pg.group(1)), int(pg.group(2) or pg.group(1)) + 1)) if pg else set()
            if any(p < 1 or p > inv["pages"] for p in pr): warn.append(f"frame {n}: anchor '{a}' outside the paper")
            anchored |= pr
            lm = re.search(rf"\b({KINDS}|{'|'.join(ABBR)})\.?\s+([A-Z]?\d+(?:\.\d+)*[a-z]?)", a, re.I)
            if lm:
                key = f"{ABBR.get(lm.group(1).lower(), lm.group(1).capitalize())} {lm.group(2)}"; keys.add(key)
                if key not in items: warn.append(f"frame {n}: anchor names {key}, which the paper map lacks (check the page image)")
                else:
                    anchored.add(items[key]["page"])
                    if pr and items[key]["page"] not in pr and not a.lower().startswith("proof"):
                        warn.append(f"frame {n}: {key} is stated on p.{items[key]['page']}, anchor says {pg.group(0)}")
        rep += [f"## Frame {n}{' (backup)' if f['backup'] else ''}: {title.strip()[:90]}", f"- SRC: {src_line.strip() or '(none)'}"]
        # every result label on the frame or in its notes must exist in the paper; those on the frame must be anchored
        for where, t in (("frame", text), ("notes", notes)):
            for kind, num in re.findall(r"\b(Theorem|Proposition|Lemma|Corollary|Definition|Remark|Assumption|Thm|Prop|Lem|Cor|Def)\.?\s+(\d+(?:\.\d+)*)", t):
                key = f"{ABBR.get(kind.lower(), kind)} {num}"
                if key not in items: warn.append(f"frame {n} ({where}): mentions {key}, not found in the paper map; confirm the number")
                elif where == "frame" and key not in keys and items[key]["page"] not in anchored:
                    chk.append(f"frame {n}: shows {key} but its SRC line does not anchor it")
        # numbers on the frame must be in the paper or come from a named script
        script = re.search(r"\b\w+\.(py|js|R|jl|do)\b", src_line)
        for num in sorted(set(re.findall(r"(?<![\w.\\])\d+(?:\.\d+)?%?", text))):
            if re.search(rf"\b({KINDS}|Thm|Prop|Def|Sec|Lemma|Eq)\.?\s+{re.escape(num)}\b|pp?\.\s*{re.escape(num)}\b", text): continue
            if (len(num) == 4 and num[:2] in ("19", "20")) or num == str(n): continue
            if norm(num) not in allnorm:
                (chk if script else warn).append(f"frame {n}: number {num} not in the paper" + (f" (confirm in {script.group(0)})" if script else "; name the script that computes it in SRC"))
        for auth, yr in CITE.findall(nomath(text)):
            sur = re.split(r",? (?:and|&) | et al\.", auth)[0].strip()
            if sur in NOT_AUTHORS or n == 1: continue
            if not any(yr in refs[m.start():m.start() + 300] for m in re.finditer(re.escape(sur), refs)):
                warn.append(f"frame {n}: citation {auth} ({yr}) not in the paper's references")
        at = " ".join(pages[p - 1] for p in anchored if 0 < p <= len(pages)).lower()
        words = nomath(text)
        for q in QUALIFIERS:
            if re.search(rf"\b{q}\b", words, re.I) and not re.search(rf"\b{q}\b", at):
                chk.append(f"frame {n}: '{q}' on the frame, not on its anchored pages; confirm the claim is not stronger than the paper's")
        if re.search(r"\bthere exists?\b|\(existence\)", at + " " + text, re.I) is None and re.search(r"\b(can|may) (hurt|fall|rise|lose|reduce)", words):
            chk.append(f"frame {n}: 'can/may' claim; confirm which result (existence or general) supports it")
        for pm in PRIORITY.finditer(words):
            chk.append(f"frame {n}: priority claim '{pm.group(0)}'; keep only if the paper makes it")
        for h in re.finditer(r"\b(clearly|obviously|trivially)\b", words + " " + nomath(notes), re.I):
            warn.append(f"frame {n}: hedge word '{h.group(0)}'")
        if spelling:
            texts = re.findall(r"\\text\{([^}]*)\}", text + notes)
            prose_words = re.sub(r"\\[A-Za-z]+", " ", words + " " + nomath(notes) + " " + " ".join(texts))
            wrong, name = (AMERICAN, "American") if spelling == "british" else (BRITISH, "British")
            for m in wrong.finditer(prose_words):
                w = m.group(0)
                if w.lower() not in BRIT_OK and not w.lower().endswith("size"):
                    warn.append(f"frame {n}: {name} spelling '{w}' in a {spelling} deck")
        # formal result boxes against the verbatim transcriptions in statements.json (§2.1, §7.4)
        for label, inner in f["boxes"]:
            lm = re.match(rf"\s*({KINDS}|{'|'.join(ABBR)})\.?\s+([A-Z]?\d+(?:\.\d+)*[a-z]?)", label, re.I)
            if not lm:
                continue                                  # an unlabelled box is an informal version, checked by eye
            key = f"{ABBR.get(lm.group(1).lower(), lm.group(1).capitalize())} {lm.group(2)}"
            s = (stm or {}).get(key, {})
            if stm is None:
                warn.append("no paper/statements.json: transcribe every boxed statement from its page image (§2.1)")
                continue
            if not s.get("text", "").strip():
                warn.append(f"frame {n}: {key} is boxed but has no transcription in statements.json; "
                            f"transcribe it from p.{items.get(key, {}).get('page', '?')}")
                continue
            bx = sub_cmd(strip_comments(inner), "gloss", 1, lambda a: " ")
            btext = detex(bx)
            ref = s["text"]
            flat = texnorm(re.sub(r"\\[()\[\]]|\$", "", ref), cmap)
            for x in math_of(btext):
                if not all(texnorm(part) in flat for part in top_commas(x)):
                    warn.append(f"frame {n}: {key} box has ${x.strip()}$, which differs from the transcribed statement "
                                "(fix it, or declare the change in notation_map.json)")
            rw, bw = nomath(ref).lower(), nomath(btext).lower()
            for q in SCOPE:
                inr, inb = re.search(rf"\b{q}\b", rw), re.search(rf"\b{q}\b", bw)
                if inr and not inb and q not in notes.lower():
                    warn.append(f"frame {n}: {key} box drops '{q}' from the paper's statement (or say so in the notes)")
                elif inb and not inr:
                    warn.append(f"frame {n}: {key} box says '{q}', which the paper's statement does not")
            rep.append(f"- box {key}: compared with statements.json (p.{s.get('page', '?')})")
        for d in math_of(text):
            rep.append(f"- math: `{d.strip()[:110]}` -> compare with the anchored page image")
        visual |= anchored
        rep.append("")
    rep += ["## Pages to view as images", ", ".join(f"p.{p}" for p in sorted(visual))]
    rep += ["", "## WARN (fix)"] + [f"- {w}" for w in dict.fromkeys(warn)] + ["", "## CHECK (confirm)"] + [f"- {c}" for c in dict.fromkeys(chk)]
    open(os.path.join(outdir, "fidelity_report.md"), "w").write("\n".join(rep) + "\n")
    for w in dict.fromkeys(warn): print("WARN ", w)
    for c in dict.fromkeys(chk): print("CHECK", c)
    print(f"{len(frames)} frames; {len(set(warn))} WARN, {len(set(chk))} CHECK; report {os.path.join(outdir, 'fidelity_report.md')}")


HARD_SCOPE = SCOPE + ["can", "may", "might", "weakly", "strictly"]
SOFT_SCOPE = ["not", "no", "never", "always", "every", "all", "only", "some", "none"]


def preamble_fields(src):
    pre = strip_comments(open(src, errors="replace").read()).split("\\begin{document}")[0]
    out = {}
    for k in ("title", "subtitle", "author", "institute"):
        got = []
        sub_cmd(pre, k, 1, lambda a: got.append(a[0]) or "")
        out[k] = detex(got[-1]) if got else ""
    return out


def prose(src, out=None):
    """The deck's words in one place, frame by frame, for reading the language as a whole (the humanising pass).
    Result boxes, SRC and CUT lines are marked protected; maths is shown as written."""
    pf = preamble_fields(src)
    L = ["## Title page", f"[protected: the paper's title] {pf['title']}", f"Pitch: {pf['subtitle']}",
         f"[protected] {pf['author']} | {pf['institute']}", ""]
    for f in frames_of(src):
        L.append(f"## Frame {f['n']}{' (backup)' if f['backup'] else ''} (line {f['line']}): {f['title']}")
        body = f["text"]
        if f["title"] and body.startswith(f["title"]):
            body = body[len(f["title"]):].strip()
        for label, inner in f["boxes"]:
            box = detex(label) + " " + detex(inner)
            body = body.replace(box.strip(), "").strip()
            L.append(f"[protected result box: {detex(label)}]")
        if body:
            L.append(body)
        for l in f["notes"].splitlines():
            L.append(("[protected] " if re.match(r"\s*(SRC|CUT):", l) else "Notes: ") + l)
        L.append("")
    txt = "\n".join(L)
    if out:
        open(out, "w").write(txt)
        print(f"wrote {out}")
    else:
        print(txt)


def protected(src):
    """What a language edit must not change, per frame."""
    P = {}
    for f in frames_of(src):
        both = f["text"] + "\n" + f["notes"]
        words = re.sub(r"\\\(.+?\\\)|\\\[.+?\\\]", " ", both, flags=re.S).lower()
        P[f["n"]] = dict(
            title=f["title"],
            math=Counter(texnorm(x) for x in math_of(both)),
            numbers=Counter(re.findall(r"(?<![\w.\\])\d+(?:\.\d+)?%?", re.sub(r"\\\(.+?\\\)|\\\[.+?\\\]", " ", both, flags=re.S))),
            labels=Counter(f"{ABBR.get(k.lower(), k)} {v}" for k, v in re.findall(
                r"\b(Theorem|Proposition|Lemma|Corollary|Definition|Remark|Assumption|Thm|Prop|Lem|Cor|Def)\.?\s+(\d+(?:\.\d+)*)", both)),
            cites=Counter(f"{a} {y}" for a, y in CITE.findall(words.title())),
            boxes={detex(l): re.sub(r"\s+", " ", strip_comments(i)).strip() for l, i in f["boxes"]},
            src=[l for l in f["notes"].splitlines() if re.match(r"\s*(SRC|CUT):", l)],
            hard=Counter(q for q in HARD_SCOPE for _ in re.finditer(rf"\b{q}\b", words)),
            soft=Counter(q for q in SOFT_SCOPE for _ in re.finditer(rf"\b{q}\b", words)),
            colour=Counter(re.findall(r"\\(mA|mB|df|hl)\{", f["raw"])))
    return P


def protect(old, new):
    """Compare two versions of a deck after a language edit: maths, numbers, labels, citations, result boxes,
    SRC/CUT lines and scope words must survive. WARN = restore it; CHECK = confirm the meaning did not change."""
    A, B = protected(old), protected(new)
    warn, chk = [], []
    pa, pb = preamble_fields(old), preamble_fields(new)
    for k in ("title", "author", "institute"):
        if pa[k] != pb[k]:
            warn.append(f"title page: \\{k} changed; the paper's title and authors stay exactly as printed")
    if len(A) != len(B):
        warn.append(f"frame count changed: {len(A)} -> {len(B)} (a language edit never adds or removes frames)")
    for n in sorted(set(A) & set(B)):
        a, b = A[n], B[n]
        for k in ("math", "numbers", "labels", "cites", "hard"):
            if a[k] != b[k]:
                lost, added = a[k] - b[k], b[k] - a[k]
                warn.append(f"frame {n}: {k} changed" + (f"; lost {dict(lost)}" if lost else "") + (f"; added {dict(added)}" if added else ""))
        if a["boxes"] != b["boxes"]:
            warn.append(f"frame {n}: a result box changed; boxes carry the paper's statement and are never rewritten")
        if a["src"] != b["src"]:
            warn.append(f"frame {n}: SRC or CUT line changed")
        if a["soft"] != b["soft"]:
            chk.append(f"frame {n}: negation or quantifier words changed ({dict(a['soft'] - b['soft'])} -> {dict(b['soft'] - a['soft'])}); confirm the meaning held")
        if a["colour"] != b["colour"]:
            chk.append(f"frame {n}: colour-coded words changed ({dict(a['colour'])} -> {dict(b['colour'])}); mechanism words keep their colour")
    ch = sum(A[n]["title"] != B[n]["title"] for n in set(A) & set(B))
    for w in warn: print("WARN ", w)
    for c in chk: print("CHECK", c)
    print(f"{len(B)} frames compared, {ch} titles reworded; {len(warn)} WARN, {len(chk)} CHECK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["extract", "render", "check", "coverage", "prose", "protect"])
    ap.add_argument("src"); ap.add_argument("outdir", nargs="?", help="paper/ folder; for protect, the new .tex")
    ap.add_argument("pages", nargs="?"); ap.add_argument("--map")
    ap.add_argument("--spelling", choices=["british", "american"], help="flag spellings of the other convention")
    ap.add_argument("--min-mentions", type=int, default=3, help="mentions that make a core statement high-importance")
    ap.add_argument("--out", help="prose: write to this file")
    a = ap.parse_args()
    {"extract": lambda: extract(a.src, a.outdir), "render": lambda: render(a.src, a.outdir, a.pages or "1"),
     "check": lambda: check(a.src, a.outdir, a.map, a.spelling),
     "coverage": lambda: coverage(a.src, a.outdir, a.min_mentions),
     "prose": lambda: prose(a.src, a.out), "protect": lambda: protect(a.src, a.outdir)}[a.cmd]()
