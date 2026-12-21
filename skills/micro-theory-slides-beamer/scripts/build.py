#!/usr/bin/env python3
"""Compile a Beamer talk with XeLaTeX and report every problem by frame, then lint the source.

  python3 build.py talk.tex                  -> talk.pdf
  python3 build.py talk.tex --handout        -> also talk-handout.pdf (overlays collapsed: the version to circulate)
  python3 build.py talk.tex --notes          -> also talk-notes.pdf (speaker notes on a second screen)
  python3 build.py talk.tex --minutes 40     -> also compare the main frame count with the slot

Lines: ERROR (fix; the PDF may be stale), WARN (fix), CHECK (look at the page). Exit code 1 on any ERROR.
Frame numbers count \\begin{frame} in source order (backup frames included), as paper_tools.py and inspect_pdf.py do.
"""
import argparse, os, re, shutil, subprocess, sys


def strip_comments(s):
    return re.sub(r"(?<!\\)%.*", "", s)


def frame_spans(tex):
    """[(first line, last line, title)] for every frame, plus the line of \\appendix (or None)."""
    lines = strip_comments(open(tex).read()).split("\n")
    spans, start, app = [], None, None
    for i, l in enumerate(lines, 1):
        if "\\appendix" in l and app is None and spans:
            app = i
        if re.search(r"\\begin\{frame\}", l):
            start = i
            m = re.search(r"\\begin\{frame\}(?:<[^>]*>)?(?:\[[^\]]*\])?\{(.*)", l)
            title = m.group(1) if m else ""
        if re.search(r"\\end\{frame\}", l) and start:
            ft = re.search(r"\\frametitle\{(.*)", "\n".join(lines[start - 1:i]))
            t = re.sub(r"\\[A-Za-z]+|[{}]", "", (ft.group(1) if ft else title)).strip()
            spans.append((start, i, t[:70]))
            start = None
    return spans, app


def frame_of(line, spans):
    for k, (a, b, _) in enumerate(spans, 1):
        if a <= line <= b:
            return k
    return None


def run_latex(tex, jobname=None, pre=None):
    """latexmk -xelatex when present (it reruns until references settle), else xelatex up to three times."""
    d, base = os.path.dirname(os.path.abspath(tex)), os.path.basename(tex)
    src = base
    if pre:                                   # a two-line wrapper sets the mode, then reads the talk
        src = (jobname or "wrap") + ".tex"
        open(os.path.join(d, src), "w").write(pre + "\\input{" + base[:-4] + "}\n")
    job = jobname or base[:-4]
    logfile, pdf = os.path.join(d, job + ".log"), os.path.join(d, job + ".pdf")
    if os.path.exists(pdf):
        os.remove(pdf)                        # so a failed run cannot pass off an old PDF as new
    output = ""
    if shutil.which("latexmk"):
        cmd = ["latexmk", "-xelatex", "-interaction=nonstopmode", "-file-line-error", f"-jobname={job}", src]
        output = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors="replace").stdout
    elif shutil.which("xelatex"):
        for _ in range(3):
            output = subprocess.run(["xelatex", "-interaction=nonstopmode", "-file-line-error", f"-jobname={job}", src],
                                    cwd=d, capture_output=True, text=True, errors="replace").stdout
            if not os.path.exists(logfile):
                break
            log = open(logfile, errors="replace").read()
            if not re.search(r"Rerun to get|Label\(s\) may have changed", log):
                break
    return logfile, pdf, output


def digest(logfile, tex, spans):
    """ERROR / WARN lines from the log, each tied to its frame."""
    out, seen = [], set()
    if not os.path.exists(logfile):
        return [("ERROR", "LaTeX did not run (no log file): install TeX Live with xelatex and latexmk")]
    log = open(logfile, errors="replace").read()
    name = re.escape(os.path.basename(tex))

    def where(line):
        k = frame_of(line, spans)
        return f"frame {k} ({spans[k - 1][2]})" if k else f"line {line}"

    for m in re.finditer(rf"^(?:\./)?{name}:(\d+): (.+)$", log, re.M):
        out.append(("ERROR", f"{where(int(m.group(1)))}: {m.group(2).strip()}"))
    for m in re.finditer(r"^! (.+)$", log, re.M):
        if not out:
            out.append(("ERROR", m.group(1).strip()))
    for m in re.finditer(r"Overfull \\hbox \(([\d.]+)pt too wide\)[^\n]*?lines? (\d+)", log):
        if float(m.group(1)) > 1.0:
            out.append(("WARN", f"{where(int(m.group(2)))}: something is {float(m.group(1)):.1f}pt too wide "
                                "(an equation or a box): reformat, never shrink below the floor"))
    for m in re.finditer(r"Overfull \\vbox \(([\d.]+)pt too high\)[^\n]*?line (\d+)", log):
        out.append(("WARN", f"{where(int(m.group(2)))}: content is {float(m.group(1)):.1f}pt taller than the frame; "
                            "cut or split (beamer often says nothing, so inspect_pdf.py also checks)"))
    for m in re.finditer(r"Missing character: There is no (.+?) in font ([^!\n]+)", log):
        out.append(("WARN", f"missing glyph {m.group(1)} in {m.group(2).strip()}: the character is silently dropped; "
                            "write it in maths or as a LaTeX command"))
    for m in re.finditer(r"(Reference|Citation) [`'](.+?)' on page \d+ undefined", log):
        out.append(("WARN", f"undefined {m.group(1).lower()} '{m.group(2)}'"))
    if re.search(r"Label\(s\) may have changed", log):
        out.append(("WARN", "labels still changing after the last run: rebuild"))
    if re.search(r"Package fontspec (?:Warning|Error): The font \"(.+?)\" cannot be found", log):
        out.append(("WARN", "a requested font is missing; the preamble fell back to another one"))
    res = []
    for lvl, msg in out:
        if (lvl, msg) not in seen:
            seen.add((lvl, msg)); res.append((lvl, msg))
    return res


BOXES = r"\\begin\{(?:result|block|alertblock|exampleblock|panel)\}|\\openq\b"
DISPLAY = r"(?<!\\)\\\[|\\begin\{(?:equation|align|gather|multline)\*?\}|\\eqbox\b"


def lint(tex, spans, app, minutes=None):
    """Source rules that need no paper: box count, display equations, type floor, overlays, notes and SRC."""
    raw = strip_comments(open(tex).read()).split("\n")
    out = []
    for k, (a, b, t) in enumerate(spans, 1):
        body = "\n".join(raw[a - 1:b])
        notes = "\n".join(re.findall(r"\\note\b.*?(?=\\end\{frame\})", body, re.S))
        nb = len(re.findall(BOXES, body))
        if nb > 2:
            out.append(("WARN", f"frame {k} ({t}): {nb} coloured boxes; at most two per frame"))
        nd = len(re.findall(DISPLAY, body))
        if nd > 2:
            out.append(("WARN", f"frame {k} ({t}): {nd} display equations; at most two per frame"))
        if re.search(r"\\tiny\b", body):
            out.append(("WARN", f"frame {k} ({t}): \\tiny is below the type floor"))
        if re.search(r"\\only<", body):
            out.append(("CHECK", f"frame {k} ({t}): \\only changes the layout between clicks; \\uncover or \\visible keep the space"))
        if re.search(r"\\(resizebox|scalebox)\b", body):
            out.append(("CHECK", f"frame {k} ({t}): \\resizebox/\\scalebox shrinks type; split or reformat instead"))
        for env in re.findall(r"\\begin\{(?:result|panel)\}.*?\\end\{(?:result|panel)\}|\\eqbox(?:\[[^\]]*\])?\{.*?\}\s*$", body, re.S | re.M):
            if "\\qquad" in env:
                out.append(("CHECK", f"frame {k} ({t}): \\qquad inside a box; use \\quad (boxes are narrower than the frame)"))
            if re.search(r"\\vspace\{-", env):
                out.append(("CHECK", f"frame {k} ({t}): negative \\vspace inside a box pushes content past its border"))
        if k > 1 and "\\note" not in body:
            out.append(("WARN", f"frame {k} ({t}): no speaker notes"))
        elif k > 1 and not re.search(r"(?:^|\\note\{|\\par)\s*%?\s*SRC:", notes, re.M):
            out.append(("WARN", f"frame {k} ({t}): notes have no SRC line"))
    main = [s for s in spans if app is None or s[0] < app]
    if minutes:
        n = len(main) - 1                        # the title frame does not count
        if n > minutes / 2:
            out.append(("WARN", f"{n} main frames for {minutes} minutes; aim for at most {minutes // 2} (SKILL.md §4.2)"))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex"); ap.add_argument("--handout", action="store_true"); ap.add_argument("--notes", action="store_true")
    ap.add_argument("--minutes", type=int)
    a = ap.parse_args()
    spans, app = frame_spans(a.tex)
    log, pdf, output = run_latex(a.tex)
    res = digest(log, a.tex, spans)
    if not os.path.exists(pdf) and not any(l == "ERROR" for l, _ in res):
        tail = "\n      ".join(output.strip().splitlines()[-12:])
        res.insert(0, ("ERROR", f"no PDF was produced; see {os.path.basename(log)}. Last compiler output:\n      {tail}"))
    base = a.tex[:-4]
    if a.handout:
        hl, _, _ = run_latex(a.tex, os.path.basename(base) + "-handout", "\\PassOptionsToClass{handout}{beamer}\n")
        res += [(l, "handout: " + m) for l, m in digest(hl, a.tex, spans) if l == "ERROR"]
    if a.notes:
        nl, _, _ = run_latex(a.tex, os.path.basename(base) + "-notes", "\\def\\mtsbnotes{}\n")
        res += [(l, "notes: " + m) for l, m in digest(nl, a.tex, spans) if l == "ERROR"]
    res += lint(a.tex, spans, app, a.minutes)
    for lvl, msg in res:
        print(f"{lvl:5} {msg}")
    nmain = len([s for s in spans if app is None or s[0] < app])
    pages = "?"
    if os.path.exists(pdf):
        try:
            pages = len(open(os.path.splitext(pdf)[0] + ".frames").read().split("\n")) - 1
        except OSError:
            pass
    ne = sum(l == "ERROR" for l, _ in res)
    print(f"{len(spans)} frames ({nmain} main, {len(spans) - nmain} backup), {pages} pages; "
          f"{ne} ERROR, {sum(l == 'WARN' for l, _ in res)} WARN, {sum(l == 'CHECK' for l, _ in res)} CHECK -> {pdf}")
    sys.exit(1 if ne else 0)


if __name__ == "__main__":
    main()
