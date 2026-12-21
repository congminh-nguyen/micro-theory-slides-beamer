#!/usr/bin/env python3
"""Read a theory paper PDF, and check a Beamer talk against it.

  python3 paper_tools.py extract  paper.pdf paper/         page texts, labeled statements, proofs and their tools,
                                                           storyline candidates, the paper's literature positioning,
                                                           warnings -> paper/summary.md, paper/literature.json,
                                                           and paper/statements.json to fill from page images
  python3 paper_tools.py render   paper.pdf paper/ 3,7-9   page images paper/img/p-007.png for exact reading
  python3 paper_tools.py check    talk.tex paper/ [--map notation_map.json] [--spelling british|american]
                                                           fidelity report -> paper/fidelity_report.md
                                                           (result boxes are compared with paper/statements.json)
  python3 paper_tools.py coverage storyboard.md|talk.tex paper/ [--min-mentions 3]
                                                           omissions: high-importance statements the talk leaves out
                                                           -> paper/coverage_report.md
  python3 paper_tools.py literature talk.tex paper/       citations on the slides and in the notes against how the paper
                                                           positions itself (closest work, builds on, extends, contrasts,
                                                           priority claims) -> paper/literature_report.md (check runs it too)
  python3 paper_tools.py prose    talk.tex [--out paper/prose.md]
                                                           the deck's words frame by frame, for the humanising pass
  python3 paper_tools.py protect  talk.before.tex talk.tex
                                                           what a language edit changed that it must not: maths,
                                                           numbers, labels, citations, result boxes, SRC lines, scope words
  python3 paper_tools.py changes  talk.v3.tex talk.tex    frames added, removed, retitled or edited: to pick up the user's
                                                           own edits before the next round

Pages are PDF page indices (1 = first page of the file), which is what SRC anchors use.
The text layer garbles fractions, integrals and stacked sub/superscripts: anything with math is confirmed
on the page image, never from this text alone.
"""
import argparse, difflib, json, os, re, subprocess, unicodedata
from collections import Counter

KINDS = "Theorem|Proposition|Lemma|Corollary|Definition|Assumption|Claim|Example|Conjecture|Remark|Condition|Axiom|Fact|Observation"
ABBR = {"thm": "Theorem", "prop": "Proposition", "lem": "Lemma", "cor": "Corollary", "def": "Definition",
        "ass": "Assumption", "asm": "Assumption", "ex": "Example", "conj": "Conjecture", "rem": "Remark"}
LABEL = re.compile(rf"^\s*(?P<kind>{KINDS})\s+(?P<num>[A-Z]?\d+(?:\.\d+)*[a-z]?)\s*(?P<name>\([^)]{{1,80}}\))?\s*[.:](?!\d)\s*",
                   re.I | re.M)
PROOF = re.compile(rf"^\s*Proof(?:\s+of\s+(?:Appendix\s+)?(?P<kind>{KINDS})\s+(?P<num>[A-Z]?\d+(?:\.\d+)*[a-z]?))?\s*[.:]"
                   r"|^\s*PROOF(?: OF [A-Z][A-Z'’ \-]{2,40})?\s*$", re.I | re.M)
TOOLS = ["fixed point", "Brouwer", "Kakutani", "Tarski", "Schauder", "envelope theorem", "implicit function theorem",
         "integration by parts", "pointwise maxim", "revelation principle", "single crossing", "single-crossing",
         "supermodular", "Topkis", "monotone comparative statics", "Milgrom", "virtual valu", "ironing",
         "concavification", "Bayes plausib", "martingale", "Blackwell", "duality", "Lagrang", "Kuhn-Tucker",
         "KKT", "separating hyperplane", "Berge", "maximum theorem", "contraction mapping", "Bellman",
         "dynamic programming", "induction", "intermediate value", "Farkas", "Hall's", "Zorn", "compactness",
         "dominated convergence", "one-shot deviation", "backward induction", "first-order approach", "Myerson"]
CONTRIB = re.compile(r"\b(we show|we prove|our main result|we find|we (?:completely )?characteri[sz]e|we establish|we provide|"
                     r"we derive|we develop|main contribution|(?:this|the present) (?:paper|article|note) (?:\w+ ){0,2}(?:shows|studies|"
                     r"asks|develops|proposes|introduces|characteri[sz]es|proves|derives|establishes|examines|analy[sz]es)|"
                     r"in (?:this|the present) (?:paper|article|note),? we|contribution of (?:this|the present) (?:paper|article|note)|"
                     r"(?:basic|main|major|central|key) results? of (?:this|the present) (?:paper|article|note))\b", re.I)
NAME = r"[A-ZÀ-ÖØ-Þ](?:[^\W\d_]|['’\-])+"            # a surname, accents included: "Müller", "O'Hara"
CITE = re.compile(rf"\b({NAME}(?:(?:, {NAME})*,? (?:and|&) {NAME}| et al\.?)?),? "
                  r"(?:\([A-Z]{2,6}\),? )?\(?((?:19|20)\d\d)[a-z]?\)?")   # "A, B, and C (ABC) (2007)"
ALIAS = re.compile(rf"\b({NAME}(?:(?:, {NAME})*,? (?:and|&) {NAME})?),? \(([A-Z]{{2,6}})\),? "
                   r"\(?((?:19|20)\d\d)")                           # the short name a paper uses for a work later
FOLD = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()   # Müller -> Muller
FIRST = lambda auth: re.split(r",| (?:and|&) | et al", auth)[0].strip()   # first author's surname
QUALIFIERS = ["unique", "uniquely", "always", "never", "every", "only", "if and only if", "iff", "necessary",
              "sufficient", "generic", "generically", "strictly", "all", "any", "robust", "general"]
PRIORITY = re.compile(r"\b(first (paper|to|study|result|model)|we are the first|novel|new (result|approach|method|insight))\b", re.I)
NOT_AUTHORS = {"Section", "Proposition", "Theorem", "Lemma", "Figure", "Table", "Example", "Assumption", "Appendix",
               "Step", "Version", "Draft", "January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December", "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep",
               "Sept", "Oct", "Nov", "Dec", "Vol", "No", "Spring", "Summer", "Autumn", "Fall", "Winter"}
# result-like nouns that name an unnumbered statement: "PRICING RULE: ...", "MAIN THEOREM. ..."
NAMED_KINDS = "RULE|THEOREM|PROPOSITION|LEMMA|COROLLARY|RESULT|PRINCIPLE|PROPERTY|CONDITION|CLAIM|DEFINITION|ASSUMPTION|AXIOM|HYPOTHESIS"
NAMED = re.compile(rf"^\s*(?P<label>(?:[A-Z][A-Z'’\-]+ ){{0,3}}(?P<kind>{NAMED_KINDS}))\s*[:.]\s+(?=\S)", re.M)
# download stamps that archives print on every page (JSTOR and similar): dropped before any reading
STAMP = re.compile(r"^(?:This content downloaded from.*|\d{1,3}(?:\.\d{1,3}){3} on .*UTC.*|All use subject to .*"
                   r"|Downloaded from https?://\S+.*|Electronic copy available at.*"
                   r"|.*(?:Published by Oxford University Press|For Permissions, please email|Advance Access publication).*)$\n?", re.M)


CORE = {"Theorem", "Proposition", "Corollary", "Definition", "Assumption", "Condition", "Axiom"}


def importance(it, k=3):
    """H = the paper leans on it: a core statement cited in the introduction or >= k times elsewhere
    (lemmas, examples and remarks only when the introduction cites them). M = cited at least once. L = never cited."""
    if it["in_intro"] or (it["kind"] in CORE and it["mentions"] >= k):
        return "H"
    return "M" if it["mentions"] else "L"


def key_pat(key):
    """Regex for a label in prose: 'Proposition 2.1', 'Prop. 2.1', 'Prop 2.1'."""
    kind, num = key.split(" ", 1) if " " in key else (key, "")
    if not re.match(r"[A-Z]?\d", num):                  # a named statement ("Pricing Rule"): match the name
        return re.compile(r"\b" + r"\s+".join(map(re.escape, key.split())) + r"\b", re.I)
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
    """Page texts. -raw keeps the content-stream order, right for two-column papers where the default mode mixes
    columns; but some typesetters leave no spaces in the stream and -raw then runs words together
    ("pricesfallwhencostsfall"), so such pages are taken from the default mode instead."""
    def run(*mode):
        out = subprocess.run(["pdftotext", *mode, "-enc", "UTF-8", pdf, "-"], capture_output=True, text=True, check=True).stdout
        out = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", out)    # re-join words hyphenated at line ends
        pages = out.split("\f")
        return pages[:-1] if pages and not pages[-1].strip() else pages
    return pick_pages(run("-raw"), run())


def pick_pages(raw, plain):
    """Per page, the -raw text unless the default mode finds clearly more words in the same letters (lost spaces)."""
    words = lambda t: len(re.findall(r"[A-Za-z]+", t))
    return [p if p and words(p) - words(r) >= max(5, 0.01 * words(p)) else r
            for r, p in zip(raw, plain + [""] * max(0, len(raw) - len(plain)))]


def strip_stamps(pages):
    """Drop archive download stamps (they carry dates and IP numbers that would pass for citations and numbers)."""
    return [STAMP.sub("", t) for t in pages]


def strip_running(pages):
    """Drop running heads and footers: a line among the first three or last two of a page that recurs on at least a
    quarter of the pages (digits ignored). Left in, they split sentences and citations that run across a page break."""
    key = lambda l: re.sub(r"\d+", "#", l.strip())
    edge = lambda t: (lambda ls: ls[:3] + ls[-2:])([l for l in t.splitlines() if l.strip()])
    seen = Counter(k for t in pages for k in {key(l) for l in edge(t)} if re.search(r"[A-Za-z]{3}", k))
    rep = {k for k, c in seen.items() if c >= max(3, len(pages) // 4)}
    out = []
    for t in pages:
        ends = set(edge(t))
        out.append("\n".join(l for l in t.splitlines() if not (l in ends and key(l) in rep)))
    return out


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


HEAD_NUM = re.compile(r"^((?:\d{1,2}|[IVX]{1,4})(?:\.(?:\d{1,2}|[A-Z]))*|[A-Z])\.?(\s+(.{2,70}))?$")   # 2, 2.1, III, III.A, B
CAPS = re.compile(r"[A-Z][A-Z'’:\- ]{2,58}[A-Z]")
STOPEND = ("the", "a", "an", "of", "and", "to", "with", "as", "when", "in", "for", "i", "on", "under", "from", "by")


def _title(t):
    t = re.sub(r"\s+", " ", t).strip()
    return re.sub(r"(['’])S\b", r"\1s", t.title()) if t.isupper() else t


def is_heading(lines, i):
    l = lines[i].strip()
    nxt_lines = [x.strip() for x in lines[i + 1:i + 4] if x.strip()]
    if nxt_lines and re.match(r"[a-z]", nxt_lines[0]):       # the next line continues a sentence: a footnote or text
        return None
    caps = re.sub(r"(?<=[A-Z])\d{1,2}$", "", l)           # "MODEL2": a footnote mark on an unnumbered heading
    if CAPS.fullmatch(caps):                                # an unnumbered heading in capitals: "THE MODEL"
        prev = next((x.strip() for x in reversed(lines[:i]) if x.strip()), "")
        pm = HEAD_NUM.match(prev)
        if (re.match(r"(TABLE|FIGURE|FIG)\b", caps) or len(caps.split()) > 9 or NAMED.match(l + " x")
                or not any(len(w) >= 3 for w in caps.split())
                or re.search(r"\b(UNIVERSITY|INSTITUTE|COLLEGE|SCHOOL OF|DEPARTMENT|LABORATORY)\b", caps)
                or (pm and pm.group(3) and pm.group(3).isupper())):   # the second line of a wrapped heading
            return None
        return _title(caps)
    m = HEAD_NUM.match(l)
    if not m:
        return None
    title = m.group(3) or (nxt_lines[0] if nxt_lines else "")     # number alone: title below
    if title.isupper() and nxt_lines and m.group(3) and CAPS.fullmatch(nxt_lines[0]) and len(nxt_lines[0].split()) <= 6 \
            and not HEAD_NUM.match(nxt_lines[0]):          # "III. EQUILIBRIUM WITH FREE" / "ENTRY"
        title += " " + nxt_lines[0]
    elif (m.group(3) and len(nxt_lines) > 1 and 1 <= len(nxt_lines[0].split()) <= 3 and len(nxt_lines[1]) > 40
          and all(w[:1].isupper() for w in nxt_lines[0].split()) and not nxt_lines[0].endswith(".")
          and len(title.split()) >= 4):                         # a title-case heading wrapped onto a short line
        title += " " + nxt_lines[0]
    words = title.split()
    if (not title or not re.fullmatch(r"[A-Z][A-Za-z'’\- :]*[A-Za-z]", title) or len(words) > 12
            or words[-1].lower() in STOPEND):
        return None
    return f"{m.group(1)} {_title(title)}"


def extract(pdf, outdir):
    os.makedirs(outdir, exist_ok=True)
    raw = pdftext(pdf)
    printed_pages = strip_stamps(raw)                    # running heads kept: they carry the printed page numbers
    pages = strip_running(printed_pages)
    flat, offs = "", []                                  # flat text with page offsets for spans
    for t in pages:
        offs.append(len(flat)); flat += t + "\n"
    page_of = lambda pos: max(i for i, o in enumerate(offs) if o <= pos) + 1
    flags, printed = [], {}
    for i, t in enumerate(printed_pages, 1):
        chars = len(re.sub(r"\s", "", t))
        lines = [l for l in t.splitlines() if l.strip()]
        short = sum(len(l.strip()) <= 4 for l in lines) / max(1, len(lines))
        imgs = subprocess.run(["pdfimages", "-list", "-f", str(i), "-l", str(i), pdf], capture_output=True, text=True).stdout
        if chars < 200 and len(imgs.splitlines()) > 2:
            flags.append(f"p.{i}: almost no text layer ({chars} chars) but an image: scanned page; OCR or read the image")
        elif short > 0.2:
            flags.append(f"p.{i}: math-heavy ({short:.0%} fragment lines): read statements and equations from the image")
        if re.search(r"JSTOR|This content downloaded from|Terms and Conditions of Use", raw[i - 1]) and i == 1:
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
                heads.append({"title": h, "page": pi, "line": ls[j].strip()})
    seen_titles = Counter(h["title"] for h in heads)
    heads = [h for h in heads if seen_titles[h["title"]] < 3]          # a running head repeats on every page
    first = next((k for k, h in enumerate(heads) if re.search(r"(?i)\bintroduction$", h["title"])), None)
    if first:
        heads = heads[first:]                               # the title and author lines come before it
    for h in heads:
        h["pos"] = flat.find(h.pop("line"), offs[h["page"] - 1])
    after_intro = [h for k, h in enumerate(heads) if k and re.search(r"(?i)introduction", heads[k - 1]["title"])]
    numbered_2 = [h for h in heads if re.match(r"^(2|II)\b", h["title"])]
    intro_end = next((h["pos"] for h in numbered_2 + after_intro if h["pos"] >= 0), offs[min(2, len(offs) - 1)])

    marks = [("label", m) for m in LABEL.finditer(flat)] + [("proof", m) for m in PROOF.finditer(flat)] + \
            [("named", m) for m in NAMED.finditer(flat)]
    heads_pos = [h["pos"] for h in heads]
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
        caps = typ == "label" and m.group("kind").isupper()   # "PROPOSITION 3." in small capitals is never a mention
        if typ in ("label", "named") and (not (caps or starts_paragraph(m.start()))
                                          or not re.match(r"[ \t]*\S", flat[m.end():m.end() + 3])):
            continue
        if typ == "named":                                  # an unnumbered statement under a name: "PRICING RULE: ..."
            end = min(nxt(m.start()), m.end() + 1500)
            key = re.sub(r"(['’])S\b", r"\1s", m.group("label").title())
            if any(it["key"] == key for it in items):
                continue
            ment = [x.start() for x in key_pat(key).finditer(flat) if x.start() != m.start()]
            body = re.sub(r"\s+", " ", flat[m.end():end]).strip()
            items.append({"key": key, "kind": m.group("kind").title(), "num": "", "name": "", "page": page_of(m.start()),
                          "pos": m.start(), "text": body[:1200], "mentions": len(ment),
                          "in_intro": any(p < intro_end for p in ment), "named": True,
                          "math": bool(re.search(r"[=<>≤≥∈∑∫]|\b[a-zA-Zθπ]\s*\(", body[:600]))})
            continue
        end = min(nxt(m.start()), m.end() + 1500) if typ == "label" else nxt(m.start())
        body = re.sub(r"\s+", " ", flat[m.end():end]).strip()
        if typ == "label":
            kind = m.group("kind").capitalize()
            key = f"{kind} {m.group('num')}"
            if any(it["key"] == key for it in items):
                if kind not in ("Remark", "Example", "Claim", "Step", "Case", "Fact", "Observation"):
                    continue                              # restated later (e.g. in an appendix): keep the first
                parent = next((it["key"] for it in reversed(items) if it["kind"] in CORE), None)
                key = f"{key} (after {parent})"           # numbered afresh after each result
                if not parent or any(it["key"] == key for it in items):
                    continue
            abbr = "|".join(a.capitalize() + r"\." for a, k in ABBR.items() if k == kind)
            pat = rf"\b({kind}s?|{abbr})\s+{re.escape(m.group('num'))}\b"
            ment = [x.start() for x in re.finditer(pat, flat, re.I) if x.start() != m.start()]
            items.append({"key": key, "kind": kind, "num": m.group("num"), "name": (m.group("name") or "").strip("()"),
                          "page": page_of(m.start()), "pos": m.start(), "text": body[:1200],
                          "mentions": len(ment), "in_intro": any(p < intro_end for p in ment),
                          "math": bool(re.search(r"[=<>≤≥∈∑∫]|\b[a-zA-Zθπ]\s*\(", body[:600]))})
        else:
            owner = f"{m.group('kind').capitalize()} {m.group('num')}" if m.groupdict().get("kind") else \
                next((it["key"] for it in reversed(items) if it["pos"] < m.start()), None)
            text = re.sub(r"\s+", " ", flat[m.start():end])
            proofs.append({"of": owner, "pages": f"{page_of(m.start())}-{page_of(end - 1)}", "chars": end - m.start(),
                           "tools": sorted({t for t in TOOLS if t.lower() in text.lower()})})
    for it in items:
        it.pop("pos")
    if not items:
        flags.append("no numbered or named statements found: the paper states its results in prose. Add every statement "
                     "a slide will box to statements.json by hand, under a key of your choosing (\"Main result\")")
    elif all(it.get("named") for it in items):
        flags.append("no numbered statements; named ones found (" + ", ".join(it["key"] for it in items[:6]) +
                     "): box them under those names, and add any result stated only in prose to statements.json by hand")
    intro = re.sub(r"\s+", " ", flat[:intro_end])
    abstract = re.search(r"Abstract\.?\s*(.{50,1500}?)(?:\s1\.?\s+Introduction|\sIntroduction|\sKeywords|\sJEL)", intro, re.I)
    abstract = abstract.group(1).strip() if abstract else None
    if not abstract:                     # unlabelled abstract: the lines between the title block and "Introduction"
        ih = next((h for h in heads if re.search(r"(?i)^(1\.?\s+|I\.?\s+)?introduction$", h["title"]) and h["pos"] > 0), None)
        if ih:
            block = flat[offs[ih["page"] - 1]:ih["pos"]].splitlines()
            caps = [k for k, l in enumerate(block) if l.strip() and (l.strip().isupper() or re.match(r"(?i)by\s", l.strip()))]
            cand = re.sub(r"\s+", " ", " ".join(block[caps[-1] + 1:] if caps else block)).strip()
            cand = re.split(r"\s(?:JEL|Keywords|Key words)\b", cand)[0].strip()
            abstract = cand if 100 <= len(cand) <= 1500 else None
    refs = flat[refs_at:] if refs_at >= 0 else ""
    sentences = re.split(r"(?<=[.!?])\s+", FOOTMARK.sub("", re.sub(r"\s+", " ", flat[:refs_at if refs_at > 0 else len(flat)])))
    contrib = [s.strip() for s in re.split(r"(?<=[.!?])\s+", intro) if CONTRIB.search(s)]
    strong = re.compile(r"(?i)\b(?:(?:basic|main|major|central|key) results? of|contribution of) (?:this|the present) (?:paper|article|note)\b")
    for k, x in enumerate(sentences):                  # stated later in the paper: keep the sentence it points to
        if strong.search(x) and x.strip() not in contrib:
            if re.match(r"(?i)(this|these|that)\b", x.strip()) and k:
                contrib.append(sentences[k - 1].strip())
            contrib.append(x.strip())
            if re.search(r"(?i)\bis to (show|prove|characteri[sz]e)\b", x) and k + 1 < len(sentences):
                contrib.append(sentences[k + 1].strip())
    contrib = list(dict.fromkeys(re.sub(r"^(?:[A-Z][A-Z'’.\-∗*†‡]+\s+)+(?=[A-Z][a-z])", "", c) for c in contrib))[:10]
    intro_cites = Counter(d for _, d in _cites(intro, refs, _numbered_refs(refs)))
    data = {"pdf": os.path.abspath(pdf), "pages": len(pages), "printed_page_offset": offset[0][0] if offset else None,
            "flags": flags, "abstract": abstract, "contributions": contrib,
            "sections": heads, "items": items, "proofs": proofs, "intro_citations": intro_cites.most_common(15),
            "references_found": bool(refs), "tools_in_paper": sorted({t for t in TOOLS if t.lower() in re.sub(r"\s+", " ", flat).lower()})}
    json.dump(data, open(os.path.join(outdir, "inventory.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(pages, open(os.path.join(outdir, "pages.json"), "w"), ensure_ascii=False)
    open(os.path.join(outdir, "references.txt"), "w").write(refs)
    lit = positioning(pages, refs)
    json.dump(lit, open(os.path.join(outdir, "literature.json"), "w"), indent=1, ensure_ascii=False)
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
    named_in_text = Counter(m.group(1) for m in re.finditer(
        r"\b([A-Z][a-z]+['’]s (?:Rule|Theorem|Lemma|Principle|Index|Problem|Condition|Property|Formula))\b", flat))
    if named_in_text:
        S += ["", "Results named in the text: " + ", ".join(f"{k} x{v}" for k, v in named_in_text.most_common(6) if v >= 2)]
    S += ["", "## Proofs", "| Of | Pages | Length (chars) | Tools named |", "|---|---|---|---|"]
    S += [f"| {p['of']} | {p['pages']} | {p['chars']} | {', '.join(p['tools'])} |" for p in proofs]
    S += ["", "## Works cited in the introduction"] + [f"- {c} x{n}" for c, n in data["intro_citations"]]
    S += lit_summary(lit)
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


# ---------- literature positioning: how the paper places itself, and whether the slides say the same ----------

RELATIONS = [   # (relation, cue); a clause can carry several. Order is the report order.
    ("closest", r"\bclosest\b|\bmost (?:closely )?related\b|\bclosely related\b|\bnearest\b"),
    ("builds on", r"\bbuilds? on\b|\bbuilding on\b|\bfollows?\b|\bfollowing\b|\bbased on\b|\badapt(?:s|ed|ing)?\b|\bborrows?\b"
                  r"|\bwhose (?:model|framework|approach|setup)\b|\buses? (?:the|their|his|her) (?:model|framework|approach|setup|technique)s?\b"),
    ("extends", r"\bextends?\b|\bextending\b|\bextension of\b|\bgenerali[sz](?:e|es|ed|ing|ation)\b|\brelax(?:es|ing)?\b"),
    ("contrasts", r"\bin contrast\b|\bunlike\b|\bdiffers?\b|\bdiffering\b|\bwhereas\b|\bdepart(?:s|ure)? from\b|\brather than\b"
                  r"|\bas opposed to\b|\bcontrary to\b|\binstead of\b"),
    ("similar", r"\bas in\b|\bsimilar(?:ly)?\b|\bin the spirit of\b|\bakin to\b"),
    ("complements", r"\bcomplement(?:s|ary)?\b|\bin parallel\b"),
    ("origin", r"\b(?:was|were) the first\b|\bgoes back to\b|\bstarts? with\b|\bstarted with\b|\bpioneer\w*|\bseminal\b|\boriginat\w*|\bintroduced by\b"),
    ("confirms", r"\bconsistent with\b|\bconfirms?\b|\bin line with\b|\bechoes?\b"),
    ("related", r"\brelated to\b|\brelates? to\b|\bcontribut\w+ to\b|\bsee also\b|\bstud(?:y|ies|ied)\b|\bliterature\b"),
]
STRONG = ("closest", "builds on", "extends")      # never asserted about a work unless the paper asserts it


def _priority(text):
    """Priority claims in text, leaving out the ordinal in "our first result" or "the first model"."""
    return [m for m in PRIORITY_LIT.finditer(text)
            if not (re.fullmatch(r"(?i)first (result|model)", m.group(0))
                    and re.search(r"(?i)\b(our|my|the|its|this|a)\s+$", text[max(0, m.start() - 8):m.start()]))]
PRIORITY_LIT = re.compile(PRIORITY.pattern[:-3] + r"|to (?:the best of )?our knowledge|has not been (?:studied|analy[sz]ed|considered)"
                          r"|no (?:previous|prior|existing) (?:paper|work|study|studies))\b", re.I)
STRAND = re.compile(r"\b(?:literatures? on|work on|research on|papers on|strand[s]? (?:of|on)|line of (?:work|research) on)\s+"
                    r"([a-z][a-z ,\-]{3,60}?)(?=[.;,]| that\b| which\b| starting\b| since\b| and (?:on|to)\b|$)", re.I)
STOP = set("""a about above after again against all also although among an and any are as at be because been before being
between both but by can could did do does doing down during each either even every few for from further had has have having
he her here hers his how however i if in into is it its itself just less may might more most much must my neither no nor not
now of off on once only or other our ours out over own per same she should since so some such than that the their theirs them
then there these they this those though through thus to too under until up upon us very was we were what when where whether
which while who whom whose why will with within without would yet you your paper papers work works here show shows shown
study studies studied asks ask find finds found argue argues prove proves author authors this closest related literature
strand strands line also prior previous existing one ones get gets got own each other others first then thus
earlier later""".split())


RUNNING = re.compile(r"^\s*(?:\d{1,4}|\d{1,4}\s+[A-Z][A-Z.,' \-]{3,}|[A-Z][A-Z.,' \-]{3,}\s+\d{1,4})\s*$", re.M)


def _sentences(text):
    """Split prose into sentences without breaking 'et al.', initials or 'e.g.'. Page numbers and running heads
    are dropped, and a footnote ('4 See, for example, ...') starts a sentence of its own."""
    t = RUNNING.sub("", text)
    t = re.sub(r"\n(?=\s*\d{1,2}\.?\s?[A-Z\"“'])", "\n\x03", t)
    return [x for part in t.split("\x03") for x in _split(part)]


FOOTMARK = re.compile(r"(?<=[a-z][.!?,;:]) ?\d{1,2}(?=\s+[A-Z])")   # "model.4 The", "model. 4 The": a footnote mark


def _split(text):
    t = FOOTMARK.sub(lambda m: m.group(0) + "\x04", re.sub(r"\s+", " ", text))   # split there, keep the mark
    t = re.sub(r"\bet al\.", "et al\x02", t)
    t = re.sub(r"\b(e\.g|i\.e|cf|resp|Sec|Eq|Prop|Thm|Fig|vs)\.", lambda m: m.group(1) + "\x02", t)
    t = re.sub(r"\b([A-Z])\.(?= ?[A-Z])", "\\1\x02", t)
    return [s.replace("\x02", ".").strip() for s in re.split(r"\x04\s*|(?<=[.!?])\s+(?=[A-Z(])", t) if s and s.strip()]


def _name(s):
    """'VAN DER BERG' -> 'Van Der Berg', 'MCDONALD' -> 'McDonald', 'Weber' -> 'Weber'."""
    s = s.strip(" ,:;")
    if not s.isupper():
        return s
    t = s.title()
    return re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), t)


def _numbered_refs(refs):
    """For papers that cite as [12]: number -> 'Surname (year)' or 'Surname and Surname (year)', from a numbered
    reference list whose entries may wrap over several lines and print names in capitals."""
    out = {}
    for e in re.split(r"\n(?=\s*\[\d+\])", "\n" + refs):
        m = re.match(r"\s*\[(\d+)\]\s*(.+)", re.sub(r"\s+", " ", e).strip())
        yr = re.search(r"\b((?:19|20)\d\d)[a-z]?\b", e)
        if not m or not yr:
            continue
        head = re.split(r"[:\"“]|\(?\b(?:19|20)\d\d[a-z]?\b", m.group(2))[0]   # the authors: before the year or title
        first = _name(head.split(",")[0])
        segs = [x.strip() for x in re.split(r",|\band\b|&", head, flags=re.I) if x.strip(" .")]
        n_auth = 1 + max(0, len(segs) - 2) if len(segs) >= 2 and re.fullmatch(r"(?:[A-Z][A-Za-z]*\.?\s*)+", segs[1]) \
            else len(segs)                                   # "Surname, Given, and Given Surname": 2 authors
        if not first or not first[0].isupper():
            continue
        last = _name(segs[-1].split()[-1]) if n_auth == 2 else ""
        label = first + (f" and {last}" if n_auth == 2 else " et al." if n_auth > 2 else "")
        out[m.group(1)] = f"{label} ({yr.group(1)})"
    return out


def _leads_entry(refs, i, name):
    """Whether the name found at refs[i] is the first author of its reference entry: first on a line that starts an
    entry (the line before ends one), and followed by a given name ("Smith, John"), not by "and" or a title."""
    line0 = refs.rfind("\n", 0, i) + 1
    before = refs[:line0].rstrip()
    after = refs[i + len(name):]
    return ("," not in refs[line0:i] and (not before or re.search(r"[.)\d]$", before))
            and bool(re.match(r",? ?(?:[A-Z][a-z]*\.?|[A-Z]\.)(?=[ ,.]|$)|\.|\s*\(", after)))


def _entry_author(refs, i):
    """The first author of the reference entry that contains position i."""
    for line in reversed(refs[:i].splitlines()):
        m = re.match(r"([A-Z][A-Za-z'\-]+(?: [A-Z][A-Za-z'\-]+)*),", line)
        if m and not re.match(r"\s*(?:and|&)\b", line[m.end():]):
            return m.group(1)
    return None


def _cites(text, refs, numbered=None, aliases=None):
    """[(key, display)] for the author-year citations in text that the reference list confirms; key = 'surname year'
    (the last word of the first author's surname, lower case: 'Van Der Berg (1985)' -> 'berg 1985')."""
    if numbered:
        def sub(m):
            parts = [numbered.get(x.strip()) for x in re.split(r"[,;]", m.group(1))]
            if not all(parts):
                return m.group(0)
            before = text[max(0, m.start() - 60):m.start()]
            if len(parts) == 1 and re.search(re.escape(parts[0].split(" (")[0].split()[0]) + r"\b[^.;\[\]]*$", before, re.I):
                return "(" + parts[0].rsplit("(", 1)[1]           # "Smith and Jones [8]" -> "Smith and Jones (1990)"
            return "; ".join(parts)
        text = re.sub(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]", sub, text)
    out = []
    fold = FOLD
    frefs = fold(refs or "")
    for auth, yr in CITE.findall(text):
        sur = FIRST(auth)
        if sur in NOT_AUTHORS or sur.title() in NOT_AUTHORS or not sur[:1].isupper():
            continue
        near = lambda y: [m for m in re.finditer(re.escape(fold(sur)), frefs, re.I) if y in frefs[m.start():m.start() + 300]]
        hits = near(yr)
        if refs and not hits:          # a working paper dated a year apart in the text and the list: use the list's year
            alt = [y for y in (str(int(yr) - 1), str(int(yr) + 1)) if any(_leads_entry(frefs, h.start(), fold(sur)) for h in near(y))]
            if len(alt) != 1:
                continue
            yr, hits = alt[0], near(alt[0])
        if refs and not numbered and not any(_leads_entry(frefs, h.start(), fold(sur)) for h in hits):
            # only a co-author is named: the first author was lost at a page break ("Jones, and Lee (1990)")
            first = _entry_author(frefs, hits[0].start())
            if first and first.split()[-1].lower() != fold(sur).lower():
                auth, sur = f"{first}, {auth}", first
        key = f"{fold(sur.split()[-1]).lower()} {yr}"
        full = next((d for d in (numbered or {}).values() if fold(d.split(" (")[0].split(" and ")[0].split(" et al")[0]
                     .split()[-1]).lower() == key.split()[0] and d.endswith(f"({yr})")), None)
        if key not in [k for k, _ in out]:
            out.append((key, full or f"{_name(auth)} ({yr})"))
    for abbr, (key, disp) in (aliases or {}).items():   # "SJL show that ...": the short name the paper defined
        if re.search(rf"\b{abbr}\b(?!\))", text) and key not in [k for k, _ in out]:
            out.append((key, disp))
    return out


def _aliases(text, refs):
    """{'SJL': ('smith 1990', 'Smith, Jones, and Lee (1990)')} from "Smith, Jones, and Lee (SJL) (1990)" in the
    paper's text."""
    out = {}
    for m in ALIAS.finditer(re.sub(r"\s+", " ", text)):
        found = _cites(f"{m.group(1)} ({m.group(3)})", refs)   # the same checks as any citation
        if found:
            out.setdefault(m.group(2), found[0])
    return out


NOT_A_RELATION = re.compile(   # the same words used about a result or an argument, not about another paper
    r"\b(?:it|this|which|that) follows\b|\bfollows? (?:that|from|immediately|directly|easily|by)\b|\bas follows\b"
    r"|\bthe following\b|\bfollowing (?:result|proposition|lemma|theorem|assumption|example|section)s?\b"
    r"|\bextends? (?:to|naturally|directly|easily|immediately)\b|\b(?:their|his|her|its) (?:\w+ )?(?:result|analysis|argument|"
    r"proof|model|framework)s? (?:\w+ ){0,2}(?:extends?|generali[sz]es)\b|\bbased on (?:this|these|our|equation|lemma|proposition|the (?:first|second|above|previous|same))\b")


SELF = re.compile(r"\b(we|our|ours|us|here|this (paper|article|note|work|model)|the present (paper|article|note))\b")


def _relations(clause, slide=False):
    """Relation cues in a clause. 'builds on' and 'extends' count only when the paper itself is the subject: in
    "Smith (1990) extends the standard model" it is the cited work that extends something. On a slide the paper is
    often the unnamed subject ("Extends Smith (1990) to ..."), so there only a clause that opens with the citation
    is read as being about the cited work."""
    low = NOT_A_RELATION.sub(" ", clause.lower())
    theirs = not SELF.search(low) and (not slide or CITE.match(clause.strip().replace("~", " ")))
    return [r for r, pat in RELATIONS if re.search(pat, low) and not (r in ("builds on", "extends") and theirs)]


def _stem(w):
    for suf in ("ations", "ation", "ings", "ing", "ers", "ies", "ied", "es", "ed", "er", "ly", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            w = w[:-len(suf)]
            break
    return w[:5]


def _stems(text):
    words = re.findall(r"[a-z][a-z\-]{3,}", re.sub(r"\\\(.+?\\\)", " ", text.lower()))
    return {_stem(w) for w in words if w not in STOP and not re.fullmatch(r"(?:19|20)\d\d", w)}


def _attribute(clauses, refs, numbered=None, aliases=None, slide=False):
    """{key: set(relations)} for one sentence or slide line: a clause's cues go to the works it cites; a clause
    citing nothing passes its cues to the works cited just before it."""
    out, last = {}, []
    for c in clauses:
        ks = [k for k, _ in _cites(c, refs, numbered, aliases)]
        rel = set(_relations(c, slide))
        for k in ks or last:
            out.setdefault(k, set()).update(rel)
        last = ks or last
    return out


def positioning(pages, refs):
    """How the paper positions itself: every sentence before the references that cites a work, the relation cues
    attached to each work, the works it calls closest, its strands, and any priority claim it makes."""
    body = "\n".join(pages)
    cut = max((m.start() for m in re.finditer(r"^\s*(References|Bibliography|REFERENCES)\s*$", body, re.M)), default=len(body))
    numbered = _numbered_refs(refs)
    ws = lambda t: re.sub(r"\s+", " ", t)
    flat = body[:cut]
    aliases = _aliases(flat, refs)
    normal = ws(flat)                                   # page starts measured in whitespace-normalised text
    offs = [len(ws("\n".join(pages[:i]) + ("\n" if i else ""))) for i in range(len(pages))]
    sents, works, prio, strands = [], {}, [], []
    pos, every, fn = 0, [], None                        # every: (page, sentence); fn: the footnote being read
    for s in _sentences(flat):
        k = normal.find(s[:40], pos)
        pos = k if k >= 0 else pos
        page = max(i for i, off in enumerate(offs) if off <= pos) + 1
        fm = re.match(r"(\d{1,2})\.?\s?(?=[\"“'A-Z])", s)
        if fm:
            fn = (int(fm.group(1)), page)
        elif fn and fn[1] != page:
            fn = None
        every.append((page, s))
        if _priority(s) and re.search(r"(?i)\b(we|our|this (paper|article|note)|the present (paper|article))\b", s):
            prio.append({"page": page, "text": s})             # a claim about this paper, not about cited work
        for m in STRAND.finditer(s):
            strands.append(m.group(1).strip(" ,"))
        cites = _cites(s, refs, numbered, aliases)
        prev = sents[-1] if sents else None
        if not cites:
            # "We differ from them in ..." continues the previous sentence's works
            if prev and prev["works"] and len(prev["works"]) <= 2 and prev["page"] == page and (
                    re.match(r"(?i)(he|she|they|them|his|her|their|this (paper|work|approach)|these (papers|works)|we differ"
                             r"|unlike (him|her|them)|our (work|paper|article|model|analysis|approach|primary departure))\b", s)
                    or re.search(r"(?i)\btheirs\b|\btheir (model|framework|analysis|setup|approach|paper)\b", s)):
                rel = _relations(s)
                for k in prev["works"]:
                    works[k]["relations"] = sorted(set(works[k]["relations"]) | set(rel))
                    works[k]["sentences"].append(len(sents))
                sents.append({"page": page, "text": s, "works": prev["works"], "relations": {k: rel for k in prev["works"]}})
            continue
        clauses = re.split(r";|,\s+(?=(?:but|while|whereas|although|and unlike|unlike)\b)", s)
        att = _attribute(clauses, refs, numbered, aliases) if len(cites) > 1 else {cites[0][0]: set(_relations(s))}
        anchor = ""
        if fn and fn[1] == page:                       # a footnote citation: its words belong to the marked sentence
            body = [t for pg, t in every[:-1] if pg == page and not re.match(r"\d{1,2}\.?\s?[\"“'A-Z]", t)]
            hit = next((i for i, t in enumerate(body) if re.search(rf"[A-Za-z)\]][.,;:]?{fn[0]}(?=\s|$)", t)), None)
            if hit is not None:
                anchor = " ".join(body[max(0, hit - 3):hit + 1])
        for key, disp in cites:
            w = works.setdefault(key, {"cite": disp, "relations": [], "mentions": 0, "pages": [], "sentences": [], "anchors": []})
            if anchor and anchor not in w.setdefault("anchors", []):
                w["anchors"].append(anchor)
            w["relations"] = sorted(set(w["relations"]) | att.get(key, set()), key=[r for r, _ in RELATIONS].index)
            w["mentions"] += 1
            w["pages"] = sorted(set(w["pages"]) | {page})
            w["sentences"].append(len(sents))
        sents.append({"page": page, "text": s, "works": [k for k, _ in cites],
                      "relations": {k: sorted(v) for k, v in att.items()}})
    return {"works": works, "sentences": sents, "priority": prio, "strands": list(dict.fromkeys(strands)), "aliases": aliases,
            "closest": [k for k, w in works.items() if "closest" in w["relations"]]}


def lit_summary(lit):
    L = ["", "## How the paper positions itself (literature.json; the literature slide must agree)"]
    if not lit["works"]:
        return L + ["- no author-year citations found: read the introduction and the literature section"]
    L += [f"- Closest: {', '.join(lit['works'][k]['cite'] for k in lit['closest']) or '(the paper names none)'}"]
    L += [f"- Strands: {'; '.join(lit['strands']) or '(not named: group the citations by paragraph)'}"]
    L += [f"- Priority claims: {len(lit['priority'])}" + (" (the slides make none)" if not lit["priority"] else
          "".join(f"\n  - p.{p['page']}: {p['text'][:160]}" for p in lit["priority"]))]
    L += ["", "| Work | Mentions | Pages | Relations in the paper |", "|---|---|---|---|"]
    for k, w in sorted(lit["works"].items(), key=lambda kv: -kv[1]["mentions"]):
        L.append(f"| {w['cite']} | {w['mentions']} | {', '.join(map(str, w['pages']))} | {', '.join(w['relations']) or '-'} |")
    return L


def lit_check(frames, outdir, write=True):
    """Compare every citation on the frames and in the notes with how the paper itself positions that work.
    WARN: a work the paper does not cite; a stronger relation than the paper's (closest, builds on, extends);
    a priority claim the paper does not make; the paper's closest work missing from a deck that has a literature slide.
    CHECK: a contrast the paper does not draw; a description of a work in words the paper never uses about it;
    a 'this paper' line on a literature frame that the paper's positioning sentences do not support."""
    refs = open(os.path.join(outdir, "references.txt")).read() if os.path.exists(os.path.join(outdir, "references.txt")) else ""
    lp = os.path.join(outdir, "literature.json")
    if os.path.exists(lp):
        lit = json.load(open(lp))
    else:
        lit = positioning(json.load(open(os.path.join(outdir, "pages.json"))), refs)
    numbered = _numbered_refs(refs)
    aliases = {a: tuple(v) for a, v in lit.get("aliases", {}).items()}
    sents = lit["sentences"]
    ctx = {}
    for k, w in lit["works"].items():
        idx = set(w["sentences"]) | {i + 1 for i in w["sentences"] if i + 1 < len(sents) and not sents[i + 1]["works"]}
        ctx[k] = " ".join(sents[i]["text"] for i in sorted(idx)) + " " + " ".join(w.get("anchors", []))
    pos_text = " ".join(s["text"] for s in sents) + " " + " ".join(" ".join(w.get("anchors", [])) for w in lit["works"].values()) + " " + " ".join(
        json.load(open(os.path.join(outdir, "inventory.json"))).get("contributions", []) if os.path.exists(os.path.join(outdir, "inventory.json")) else [])
    warn, chk, rows, seen_keys = [], [], [], set()
    lit_frames = [f for f in frames if len({k for k, _ in _cites(f["text"], refs, numbered, aliases)}) >= 2
                  or re.search(r"(?i)literature|related work|prior work|contribution", f["title"])]
    for f in frames:
        n = f["n"]
        raw = f["raw"].lstrip()
        if raw.startswith("{"):                        # the title is a claim of its own, not the first table row
            raw = f["title"].replace("\n", " ") + "\n" + raw[brace(raw, 0) + 1:]
        for where, body in (("frame", detex(raw, lines=True)), ("notes", f["notes"])):
            for line in body.splitlines():
                if line.startswith(("SRC:", "CUT:")):
                    continue
                for cell in line.split(" | "):
                    clauses = [c for c in re.split(r";|(?<=[.!?])\s+(?=[A-Z])", cell) if c.strip()]
                    att = _attribute(clauses, refs, numbered, aliases, slide=True)
                    cell_keys = [k for k, _ in _cites(cell, refs, numbered, aliases)]
                    about, last = {}, []                # the words each work is described by, clause by clause
                    for c in clauses:
                        ks = [k for k, _ in _cites(c, refs, numbered, aliases)] or last
                        for k in ks:
                            about[k] = about.get(k, "") + " " + c
                        last = ks
                    if not cell_keys:
                        if where == "frame" and f in lit_frames and len(_stems(cell)) >= 3:
                            miss = sorted(_stems(cell) - _stems(pos_text))
                            if len(miss) >= 2 and len(miss) / len(_stems(cell)) >= 0.5:
                                chk.append(f"frame {n}: '{cell.strip()[:80]}' is not supported by the paper's positioning "
                                           f"sentences (unmatched: {', '.join(miss)}); state the contribution as the paper does")
                        continue
                    for key in cell_keys:
                        seen_keys.add(key)
                        w = lit["works"].get(key)
                        disp = dict(_cites(cell, refs, numbered, aliases))[key]
                        if not w:
                            continue                    # not in the references at all: check() already warns
                        said = set(att.get(key, set()))
                        for r in STRONG:
                            if r in said and r not in w["relations"]:
                                warn.append(f"frame {n} ({where}): calls {disp} '{r}'; the paper describes it as "
                                            f"{', '.join(w['relations']) or 'a citation only'} (p.{w['pages'][0]})")
                        if "contrasts" in said and "contrasts" not in w["relations"]:
                            chk.append(f"frame {n} ({where}): draws a contrast with {disp} that the paper does not draw; confirm")
                        desc = about.get(key, "")
                        for _, d in _cites(cell, refs, numbered, aliases):
                            desc = desc.replace(d, " ")
                        mine = _stems(desc) - {s[:5] for r, _ in RELATIONS for s in [r]}
                        miss = sorted(mine - _stems(ctx.get(key, "")))
                        if where == "frame" and len(miss) >= 2 and len(miss) / max(1, len(mine)) >= 0.5:
                            chk.append(f"frame {n}: describes {disp} in words the paper never uses about it "
                                       f"({', '.join(miss)}); confirm against the cited paper or keep to the paper's words")
                        rows.append(f"| {n}{' notes' if where == 'notes' else ''} | {disp} | {', '.join(sorted(said)) or '-'} | "
                                    f"{', '.join(w['relations']) or '-'} | p.{', '.join(map(str, w['pages']))}: "
                                    f"{ctx.get(key, '')[:160].replace('|', '/')} |")
        for where, body in (("frame", detex(raw, lines=True)), ("notes", f["notes"])):
            for clause in re.split(r";|\n| \| |(?<=[.!?])\s+(?=[A-Z])", re.sub(r"\\\(.+?\\\)", " ", body)):
                for m in _priority(clause):
                    cited = _cites(clause, refs, numbered, aliases)
                    if cited:                          # "Smith (1990) was the first to ...": a claim about that work
                        for key, disp in cited:
                            if m.group(0).lower() not in ctx.get(key, "").lower():
                                warn.append(f"frame {n} ({where}): calls {disp} '{m.group(0)}', which the paper does not say about it")
                    elif not lit["priority"]:
                        warn.append(f"frame {n} ({where}): priority claim '{m.group(0)}', which the paper does not make")
    for k in lit["closest"]:
        if k not in seen_keys:
            msg = f"the paper calls {lit['works'][k]['cite']} its closest work (p.{lit['works'][k]['pages'][0]}); it is on no frame and in no notes"
            (warn if lit_frames else chk).append(msg + ("" if lit_frames else " (the deck has no literature frame)"))
    if write:
        rep = ["# Literature report", "", *lit_summary(lit)[1:], "", "## Citations on the slides and in the notes",
               "| Frame | Work | Slide says | Paper says | Paper's words |", "|---|---|---|---|---|", *rows,
               "", "## WARN (fix)"] + [f"- {w}" for w in dict.fromkeys(warn)] + ["", "## CHECK (confirm)"] + [f"- {c}" for c in dict.fromkeys(chk)]
        open(os.path.join(outdir, "literature_report.md"), "w").write("\n".join(rep) + "\n")
    return list(dict.fromkeys(warn)), list(dict.fromkeys(chk)), len(lit_frames)


def literature(src, outdir):
    frames = frames_of(src)
    warn, chk, nlit = lit_check(frames, outdir)
    for w in warn: print("WARN ", w)
    for c in chk: print("CHECK", c)
    print(f"{nlit} literature frame(s); {len(warn)} WARN, {len(chk)} CHECK; report {os.path.join(outdir, 'literature_report.md')}")


def changes(old, new):
    """What changed between two versions of a deck, frame by frame: for picking up the user's own edits."""
    A, B = frames_of(old), frames_of(new)
    ta, tb = [f["title"].strip() for f in A], [f["title"].strip() for f in B]
    sm = difflib.SequenceMatcher(a=ta, b=tb, autojunk=False)
    n_changed = 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for a, b in zip(A[i1:i2], B[j1:j2]):
                parts = [p for p, x, y in (("body", a["raw"], b["raw"]), ("notes", a["notes"], b["notes"])) if x != y]
                if parts:
                    n_changed += 1
                    print(f"CHANGED  frame {b['n']} ({b['title'][:60]}): {' and '.join(parts)}")
        elif op == "replace" and i2 - i1 == j2 - j1:
            for a, b in zip(A[i1:i2], B[j1:j2]):
                n_changed += 1
                print(f"RETITLED frame {b['n']}: '{a['title'][:50]}' -> '{b['title'][:50]}'")
        else:
            for a in A[i1:i2]:
                print(f"REMOVED  old frame {a['n']} ({a['title'][:60]})")
            for b in B[j1:j2]:
                print(f"ADDED    frame {b['n']} ({b['title'][:60]})")
    print(f"{len(A)} -> {len(B)} frames; {n_changed} changed in place")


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
    numbered = _numbered_refs(refs)
    aliases = {}
    if os.path.exists(os.path.join(outdir, "literature.json")):
        aliases = {a: tuple(v) for a, v in json.load(open(os.path.join(outdir, "literature.json"))).get("aliases", {}).items()}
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
            if num.endswith("%") and re.search(rf"(?<![\d.]){re.escape(num[:-1])}\s*(?:per\s*cent|percent)", " ".join(pages), re.I):
                continue                                   # "10 per cent" in the paper, "10%" on the slide
            if norm(num) not in allnorm:
                (chk if script else warn).append(f"frame {n}: number {num} not in the paper" + (f" (confirm in {script.group(0)})" if script else "; name the script that computes it in SRC"))
        for auth, yr in CITE.findall(nomath(text)):
            sur = FIRST(auth)
            if sur in NOT_AUTHORS or sur in aliases or n == 1: continue
            found = _cites(f"{auth} ({yr})", refs, numbered)
            if not found:
                warn.append(f"frame {n}: citation {auth} ({yr}) not in the paper's references")
            elif not found[0][1].endswith(f"({yr})"):
                chk.append(f"frame {n}: citation {auth} ({yr}): the paper's reference list dates it {found[0][1][-5:-1]}")
        at = " ".join(pages[p - 1] for p in anchored if 0 < p <= len(pages)).lower()
        words = nomath(text)
        for q in QUALIFIERS:
            if re.search(rf"\b{q}\b", words, re.I) and not re.search(rf"\b{q}\b", at):
                chk.append(f"frame {n}: '{q}' on the frame, not on its anchored pages; confirm the claim is not stronger than the paper's")
        if re.search(r"\bthere exists?\b|\(existence\)", at + " " + text, re.I) is None and re.search(r"\b(can|may) (hurt|fall|rise|lose|reduce)", words):
            chk.append(f"frame {n}: 'can/may' claim; confirm which result (existence or general) supports it")
        for clause in re.split(r";|\n|(?<=[.!?])\s+(?=[A-Z])", words):
            if _cites(clause, refs, numbered, aliases):
                continue                                   # "Smith (1990) was the first to": the literature check reads it
            for pm in _priority(clause):
                chk.append(f"frame {n}: priority claim '{pm.group(0)}'; keep only if the paper makes it")
        for h in re.finditer(r"\b(clearly|obviously|trivially)\b", words + " " + nomath(notes), re.I):
            warn.append(f"frame {n}: hedge word '{h.group(0)}'")
        if spelling:
            texts = re.findall(r"\\text\{([^}]*)\}", text + notes)
            prose_words = re.sub(r"\\[A-Za-z]+", " ", words + " " + nomath(notes) + " " + " ".join(texts))
            wrong, name = (AMERICAN, "American") if spelling == "british" else (BRITISH, "British")
            boxed = " ".join(detex(body) for _, body in f.get("boxes", []))   # quoted from the paper: its spelling
            count = lambda w, t: len(re.findall(rf"\b{re.escape(w)}\b", t))
            for m in wrong.finditer(prose_words):
                w = m.group(0)
                if count(w, prose_words) <= count(w, boxed):
                    continue
                if w.lower() not in BRIT_OK and not w.lower().endswith("size"):
                    warn.append(f"frame {n}: {name} spelling '{w}' in a {spelling} deck")
        # formal result boxes against the verbatim transcriptions in statements.json (§2.1, §7.4)
        for label, inner in f["boxes"]:
            lm = re.match(rf"\s*({KINDS}|{'|'.join(ABBR)})\.?\s+([A-Z]?\d+(?:\.\d+)*[a-z]?)", label, re.I)
            base = re.sub(r"\s*\([^)]*\)\s*$", "", label).strip().lower()
            named = next((k for k in (stm or {}) if k.lower() == base), None) or \
                next((k for k, it in items.items() if it.get("named") and k.lower() == base), None)
            if not lm and not named:
                continue                                  # an unlabelled box is an informal version, checked by eye
            key = named or f"{ABBR.get(lm.group(1).lower(), lm.group(1).capitalize())} {lm.group(2)}"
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
            plain = lambda t: re.sub(r"[^\s,;]*\s*[=<>≤≥∈≠](?:\s*[^\s,;=<>≤≥∈≠]+\s*[=<>≤≥∈≠])*\s*[^\s,;]*", " ", t)
            rw, bw = plain(nomath(ref)).lower(), plain(nomath(btext)).lower()   # math is compared above, not here
            words = lambda t: [w for w in re.findall(r"[a-z]+(?:['’][a-z]+)?", t) if len(w) > 1 or w == "a"]
            sm = difflib.SequenceMatcher(a=words(rw), b=words(bw), autojunk=False)
            gone = [w for op, i1, i2, j1, j2 in sm.get_opcodes() if op in ("delete", "replace") for w in words(rw)[i1:i2]]
            new = [w for op, i1, i2, j1, j2 in sm.get_opcodes() if op in ("insert", "replace") for w in words(bw)[j1:j2]]
            said = [l.lower() for l in notes.splitlines() if re.search(r"(?i)\b(drop|omit|leave out|left out|without)", l)]
            declared = not new and gone and any(all(re.search(rf"\b{re.escape(w)}\b", l) for w in gone) for l in said)
            if (gone or new) and not declared:            # only a dropped qualifier, declared in the notes, is allowed
                warn.append(f"frame {n}: {key} box rewords the paper's statement" + (f"; drops: {' '.join(gone[:8])}" if gone else "")
                            + (f"; adds: {' '.join(new[:8])}" if new else "") + " (copy it from statements.json)")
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
    lw, lc, _ = lit_check(frames, outdir)               # citations against the paper's own positioning (§4.4)
    warn += lw; chk += lc
    stated = {m.group(1) for w in lw for m in [re.search(r"priority claim '([^']+)'", w)] if m}
    chk = [c for c in chk if not any(f"priority claim '{x}'" in c for x in stated)]   # already a WARN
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
    ap.add_argument("cmd", choices=["extract", "render", "check", "coverage", "literature", "prose", "protect", "changes"])
    ap.add_argument("src"); ap.add_argument("outdir", nargs="?", help="paper/ folder; for protect and changes, the new .tex")
    ap.add_argument("pages", nargs="?"); ap.add_argument("--map")
    ap.add_argument("--spelling", choices=["british", "american"], help="flag spellings of the other convention")
    ap.add_argument("--min-mentions", type=int, default=3, help="mentions that make a core statement high-importance")
    ap.add_argument("--out", help="prose: write to this file")
    a = ap.parse_args()
    {"extract": lambda: extract(a.src, a.outdir), "render": lambda: render(a.src, a.outdir, a.pages or "1"),
     "check": lambda: check(a.src, a.outdir, a.map, a.spelling),
     "coverage": lambda: coverage(a.src, a.outdir, a.min_mentions),
     "literature": lambda: literature(a.src, a.outdir), "changes": lambda: changes(a.src, a.outdir),
     "prose": lambda: prose(a.src, a.out), "protect": lambda: protect(a.src, a.outdir)}[a.cmd]()
