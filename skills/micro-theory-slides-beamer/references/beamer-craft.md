# Beamer craft

Details behind SKILL.md §§10–11: the template's components, overlays, boxes, columns, tables, backup frames and build pitfalls. Several rules adapt Noi1r/beamer-skill (MIT License; see `NOTICE.md`).

## Preamble choices
- `\documentclass[aspectratio=169,10pt]{beamer}`: a 160 × 90 mm page, so 10 pt text is already large on a projector; 11 pt only for a very large room.
- **Fonts:** XeLaTeX with static OpenType fonts, tried in order: Source Sans Pro (TeX Live), Fira Sans (TeX Live, then the system), the default. Frame titles use Source Serif Pro Semibold when present. Never point fontspec at a variable font (`…[wght].ttf`): xdvipdfmx fails on it.
- **Maths:** `unicode-math` with Latin Modern Math scaled to the text font's x-height, so formulas do not look small beside the sans.
- **Theme:** plain, no navigation symbols, frame number bottom right, 7 mm side margins, beamer buttons at `\scriptsize`.
- **Builds:** defining `\mtsbnotes` before the class puts notes on a second screen; `\PassOptionsToClass{handout}{beamer}` gives the handout. `build.py --notes / --handout` writes the wrappers for you.
- **Page map:** a shipout hook writes `\jobname.frames` (page → frame), which `inspect_pdf.py` uses to name frames.
- **Editing by hand:** `talk.tex` is the deck's only source. `assets/latexmkrc` (`$pdf_mode = 5;`) makes `latexmk talk.tex` and Overleaf use XeLaTeX; pdfLaTeX cannot load `fontspec`. Overleaf's TeX Live has the fonts above; elsewhere the preamble falls back without errors.

## Components

| Macro or environment | Use |
|---|---|
| `\df{term}` | a new term on first use (bold blue) |
| `\hl{…}` | the term under discussion |
| `\mA{…}`, `\mB{…}` | mechanism or policy words, in their colours |
| `\muted{…}`, `\lvl{individual}` | secondary text; an uppercase level label |
| `\setupline{\chip{$V=1$}\ \chip{…}}` | the example's parameters on one line |
| `\begin{mgrid}[3] \begin{mcard}{Agents}…\end{mcard} … \end{mgrid}` | model primitives in equal-height cards |
| `\begin{chains}[3.6cm] … \end{chains}` | mechanism rows; the optional argument is the step width |
| `\chainrow[A]{Label}{\cstep[Level]{text}\carrow\cstep{…}\carrow\cres{result}[tag]}` | one row; boxes in a row share their height |
| `\cgap` | an empty step, to align result columns in a shorter row |
| `\begin{result}[A]{Theorem 2} … \end{result}` | a formal result under the paper's label, copied from `statements.json` |
| `\gloss{…}` | a muted one-line gloss inside a result box (ignored by `check`) |
| `\eqbox{…}` with `\ub{expr}{words}` | an annotated display equation; it never line-breaks, so too wide gives an Overfull warning |
| `\begin{panel}[B]{Title} … \end{panel}` | one of two parallel panels, one per column |
| `\pill[N]{…}`, `\chip{…}` | an outcome; an assumption or parameter |
| `\openq{…}` | the open question |
| `\callout[A]{…}`, `\takeaway{…}` | a one-line takeaway; the deck's synthesis sentence |
| `\secrow{3}{1. Which cars trade?}`, `\keyrow{B}` | a stage row in a table; a tinted row (first thing in its row) |

Variant letters: `A` = mechA, `B` = mechB, `N` = navy, `D` = defc, `H` = hlc.

**Chain width budget:** 2.3 cm label + n × step + (n − 1) × 0.6 cm ≤ 14.6 cm. Three steps of 3.6 cm fit; text that hyphenates or a very tall box means the steps are too narrow for their words.

## Overlays
- `\uncover<n->{…}` or `\visible<n->{…}` on whole blocks; `\begin{scope}[visible on=<n->]` inside TikZ. Hidden content keeps its space.
- Never `\only` for content of different heights; never `\pause` mid-sentence.
- List the click order in the notes.
- The handout shows each frame once, in its final state. `\only<2>{A}\only<3>{B}` would print both there; avoid it or add `| handout:0` to one.
- Beamer draws covered content far off the page; `inspect_pdf.py` ignores it.

## Boxes and columns [beamer-skill]
- At most two coloured boxes per frame (`result`, `panel`, `block` variants, `\openq`); chips, chain steps and `\eqbox` do not count.
- Box interiors are narrower and taller than they look: one display equation or two or three short lines; never `\qquad`; never a negative `\vspace`. Beamer may not warn when a box overflows.
- `\begin{columns}[c]` (or `[T]` when tops must align); `0.48\textwidth` twice for parallel content; figure + text at 0.40–0.55 each. At most three columns; never nest them.

## Tables [beamer-skill]
- `booktabs` only, no vertical rules; numbers right-aligned or centred, text left.
- At most 6–7 columns and 8–10 rows per frame; split at a group boundary, repeat the header, title the second frame "(continued)".
- `\renewcommand{\arraystretch}{1.3}` when cells hold stacked fractions.
- Tint (`\keyrow`) or bold only the result the frame is about.
- Never paste a table from the paper as an image; rebuild it.
- **Text tables** (the literature strand table, template frame 4): `p{}` columns with `>{\raggedright\arraybackslash}`, widths summing to about 13.5 cm, `\arraystretch` 1.5, one work per line with `\newline`, citations tied with `~` so a year never wraps away from its author.

## Backup frames [beamer-skill, Jackson]
After the conclusion, `\appendix` (with `appendixnumberbeamer`, so main frame numbers stay 1…N), then frames for likely questions: the proof of a featured result, the general case behind a special case, the closest paper in detail, a relaxed assumption, a cut result. Link each from its main frame (`\hyperlink{bk-thm2}{\beamergotobutton{Proof idea}}`) and back (`\beamerreturnbutton`). Backup frames do not count toward the time map. References can live here too.

## Build pitfalls
- `\rowcolor` and `\keyrow` must be the first thing in a row; a macro with an optional argument there gives "Misplaced \noalign".
- An inline formula wrapped by TeX breaks after a relation; `\eqbox` uses `\mbox`, so this cannot happen silently there.
- `equal height group` (chain boxes) needs a second run; latexmk does it.
- A `[fragile]` frame needs `\end{frame}` alone on its line.
- Unicode in text is safe only if the font has the glyph; `build.py` reports a missing glyph, which XeLaTeX otherwise drops silently. Write ½, ′ and ≥ in maths.
- TeX reports errors inside a frame at its `\end{frame}` line; `build.py` maps them to the right frame either way.
