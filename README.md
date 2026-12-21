<div align="center">

# micro-theory-slides-beamer

**An Agent Skill that turns a microeconomic theory paper into a Beamer talk that teaches the mechanism, and checks every slide against the paper.**

[![CI](https://github.com/congminh-nguyen/micro-theory-slides-beamer/actions/workflows/ci.yml/badge.svg)](https://github.com/congminh-nguyen/micro-theory-slides-beamer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![LaTeX: XeLaTeX](https://img.shields.io/badge/LaTeX-XeLaTeX-008080)

<img src="docs/images/template-overview.png" alt="The ten main frames of the template deck: title, model cards, mechanism chains, a literature strand table, an unravelling loop, a probability tree with a Bayes update, payoff lines with a theorem box, two parallel panels, a welfare table with stacked bars, and a conclusion" width="100%">

<sub>The bundled template deck, built and inspected by the skill's own scripts.</sub>

</div>

---

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Command-line tools](#command-line-tools)
- [The template](#the-template)
- [Try it on the example paper](#try-it-on-the-example-paper)
- [Repository layout](#repository-layout)
- [Development](#development)
- [Limitations](#limitations)
- [Acknowledgements](#acknowledgements)
- [Citation](#citation)
- [License](#license)

## What it does

Most slide generators summarise a paper section by section. This skill gives an AI agent (Claude, or any agent that reads Agent Skills) a method for building a **seminar-quality talk**: it rebuilds the paper's economic logic so the audience sees *why* each result holds, and it refuses to let a slide claim more than the paper proves.

- **Plans with you before it builds.** It always asks how long the talk is and who the audience is, which result to feature and how much proof to show, and what you want stressed, cut or added. Nothing is compiled until you approve the storyline.
- **Mechanism first.** Every major result is taught as a chain from agents' behaviour to the market outcome.
- **Numbers where they help, notation where it matters.** Each result gets a mode with a reason: a computed example for existence results, signs and surprises; the model's own notation for characterisations, general comparative statics and formulas that carry the trade-off; both, in a fixed order, for main results before a mixed room.
- **Faithful to the paper.** Formal statements are transcribed from the PDF's page images before planning; every result box is then compared with that transcription for changed maths and dropped qualifiers ("almost surely", "there exist", "weakly"). An omission check flags important results the talk leaves out.
- **Positions the paper as the paper does.** The literature slide is checked against the paper's own positioning sentences: no relation stronger than the paper's ("extends" for "complements"), no other work called the closest, no priority claim the paper does not make, and no cited result described in words the paper never uses.
- **A Beamer deck that holds up on a projector.** A XeLaTeX template with model cards, mechanism chains, result boxes, annotated equations, TikZ figures and speaker notes; overlays that never make the layout jump; handout and presenter-notes builds.
- **Inspected page by page.** Beamer is silent about frames that run off the bottom. The skill renders every page and flags overflow, text below 7 pt and overlapping labels, then has the agent look at each one.
- **Yours to edit in LaTeX.** Every round delivers `talk.tex`, one self-contained source with TikZ figures and speaker notes, plus a `latexmkrc` so it compiles with `latexmk` or on Overleaf as it is. Edit it by hand and send it back: the next round starts from your file and lists what you changed.
- **Natural language at the end.** A final pass with the [humanizer](https://github.com/blader/humanizer) skill rewrites stock or stilted phrasing, followed by a check that no maths, number, citation or scope word changed.

## How it works

| Phase | What happens | Gate |
|---|---|---|
| 1. Read | Extract a map of the paper, transcribe formal statements, build a results ledger and notation dictionary | Every result typed by scope and importance |
| 2. Clarify | One round of questions: length, audience, featured result, proof depth, numbers or notation, your own requests | Answers come from you, or defaults are stated |
| 3. Storyboard | A frame-by-frame plan in economic order; omission check; storyline brief | **You approve the storyline** |
| 4. Example | A mode per result (numbers, notation or both); the running example computed with exact fractions | Every number traceable to the paper or the script |
| 5. Build | XeLaTeX in batches of 5–8 frames, errors reported by frame | No errors or warnings |
| 6. Inspect | Every page rendered and checked, then viewed | No flagged pages |
| 7. Verify | Result boxes, anchors, numbers and citations checked against the paper | No fidelity warnings |
| 8. Humanise | Language pass, then a check that nothing substantive changed | No protected content changed |
| 9. Deliver | `talk.pdf`, `talk.tex`, optional handout and notes PDFs, presenter package | |

The full workflow is in [`SKILL.md`](skills/micro-theory-slides-beamer/SKILL.md); detail lives in [`references/`](skills/micro-theory-slides-beamer/references).

## Requirements

| Need | For | Notes |
|---|---|---|
| An agent that supports Agent Skills | running the skill | e.g. Claude Code or the Claude apps |
| TeX Live 2021+ with XeLaTeX and `latexmk` | building decks | MacTeX, `texlive-full`, or Overleaf (set the compiler to XeLaTeX) |
| Python 3.10+ with `pymupdf` and `pillow` | page inspection | `pip install pymupdf pillow` |
| Poppler (`pdftotext`, `pdftoppm`) | reading the paper | `brew install poppler` or `apt install poppler-utils` |
| The [humanizer](https://github.com/blader/humanizer) skill | the language pass (optional) | without it, the skill applies a built-in fallback list |

On Ubuntu, a minimal TeX setup that builds the template is:

```bash
sudo apt install texlive-xetex texlive-latex-recommended texlive-latex-extra texlive-pictures texlive-fonts-recommended fonts-lmodern latexmk poppler-utils
```

## Installation

Clone the repository:

```bash
git clone https://github.com/congminh-nguyen/micro-theory-slides-beamer.git
```

**Claude Code.** Copy the skill folder into your personal skills directory (available in every project) or into a project's `.claude/skills/` directory (shared with everyone who works on that repository):

```bash
# personal
mkdir -p ~/.claude/skills && cp -r micro-theory-slides-beamer/skills/micro-theory-slides-beamer ~/.claude/skills/

# or per project
mkdir -p .claude/skills && cp -r micro-theory-slides-beamer/skills/micro-theory-slides-beamer .claude/skills/
```

**Claude apps.** Build a ZIP of the skill folder and upload it from the Plugins page (**Add → Upload plugin**, which also accepts skill ZIPs):

```bash
cd micro-theory-slides-beamer && make package    # writes dist/micro-theory-slides-beamer.zip
```

See Anthropic's documentation on [skills in Claude Code](https://code.claude.com/docs/en/skills) for details and other locations.

## Usage

Give the agent a paper and ask for a talk:

> Make a Beamer talk from this paper for our theory seminar.

> Turn `paper.pdf` into a 20-minute conference talk; feature Proposition 3 and keep the proofs to intuition.

> Here is my Beamer deck and the paper. Critique it first, then fix the scope problems.

> Tell the main results in the model's notation; use numbers only for the existence results.

The agent will read the paper, ask its questions, show you a storyline brief (pitch, time map, slide titles, notation, your requests) and wait for your approval before writing LaTeX. After each round it sends `talk.pdf`, the editable `talk.tex` and its `latexmkrc`, and reports the frame count and minutes. If you edit `talk.tex` yourself, send it back; the agent starts the next round from your version. Ask for `--handout` or `--notes` builds when you want them.

## Command-line tools

The scripts in [`scripts/`](skills/micro-theory-slides-beamer/scripts) work on their own, with or without an agent.

| Command | What it does |
|---|---|
| `python3 build.py talk.tex [--handout] [--notes] [--minutes 45]` | Compile with XeLaTeX via latexmk; report every error, overfull box, missing glyph and undefined reference **by frame**; lint the source (boxes, display equations, `\tiny`, notes and `SRC:` lines, frame count against the slot) |
| `python3 inspect_pdf.py talk.pdf --tex talk.tex [--pages 3-5]` | Render every page to `shots/`, write a contact sheet, flag overflow, text below 7 pt, overlapping text and under-filled frames |
| `python3 paper_tools.py extract paper.pdf paper/` | Map the paper: labelled or named statements with pages and citation counts, proofs, pitch sentences, how it positions itself in the literature (`literature.json`), warnings; create `statements.json` to fill. Handles older and journal layouts: archive stamps, running heads, unnumbered or Roman headings, numbered references, footnote and short-name citations |
| `python3 paper_tools.py render paper.pdf paper/ 4,7-9` | Page images for reading mathematics exactly |
| `python3 paper_tools.py check talk.tex paper/ [--map notation_map.json] [--spelling british\|american]` | Fidelity report: labels, page anchors, numbers, citations, hedges, spelling, every result box against its transcription, and the literature check below |
| `python3 paper_tools.py literature talk.tex paper/` | Literature report: every citation on the slides and in the notes against how the paper positions that work (closest, builds on, extends, contrasts, complements), priority claims, and the paper's closest work |
| `python3 paper_tools.py coverage talk.tex paper/` | Omission report: high-importance statements that are not on a frame, in the notes, or on a `CUT:` line |
| `python3 paper_tools.py prose talk.tex --out paper/prose.md` | The deck's words frame by frame, with protected lines marked, for the language pass |
| `python3 paper_tools.py protect before.tex talk.tex` | What a language edit changed that it must not: maths, numbers, labels, citations, result boxes, `SRC:` lines, scope words |
| `python3 paper_tools.py changes talk.v3.tex talk.tex` | Frames added, removed, retitled or edited between two versions, to pick up hand edits |
| `python3 example_check.py` | The running example's numbers, with exact fractions (rewrite it for each paper) |

## The template

[`assets/template.tex`](skills/micro-theory-slides-beamer/assets/template.tex) is a complete 11-frame deck on a textbook example (a market for lemons with optional certification), so every component appears in context:

| Component | Example |
|---|---|
| Model cards (`mgrid`, `mcard`) | the six primitives of the model on one frame |
| Mechanism chains (`chains`, `\chainrow`, `\cstep`, `\cres`) | one row per mechanism, with level labels and result tags |
| Result boxes (`result`, `\gloss`) | the paper's statement under the paper's label |
| Annotated equations (`\eqbox`, `\ub`) | every term labelled in words |
| TikZ figures | a loop with an absorbing state, a probability tree, payoff lines with a computed crossing, stacked bars |
| Tables (`\secrow`, `\keyrow`) | a welfare table staged as three questions; a literature strand table |
| Chips, pills, open question, synthesis | `\chip`, `\pill`, `\openq`, `\takeaway` |
| Overlays, backup frames, speaker notes | `\uncover`, `\appendix` with hyperlinks, `\note{…}` ending in `SRC:` |

Colours are colour-blind safe and carry fixed roles across the deck; fonts fall back gracefully (Source Sans Pro, then Fira Sans, then Latin Modern) and maths is scaled to match the text.

<p align="center"><img src="docs/images/frame-theorem.png" alt="A template frame: payoff lines against the certification cost with the computed crossing at k* = 2, above a green Theorem 2 box" width="70%"></p>

## Try it on the example paper

[`examples/lemons/`](examples/lemons) holds a short teaching note on the best-known model in information economics, Akerlof's (1970) market for lemons, with certification as in Viscusi (1978). It matches the template, and its statements are already transcribed.

Why a teaching note rather than the original paper: the classic papers are under their publishers' copyright, so they cannot be redistributed here. The note restates the textbook results in its own words, claims nothing new, names no invented author and cites only published work. To try the tools on a real paper, put the PDF in `local/` (git ignores it) and run the same commands on it.

From the repository root:

```bash
make example
```

or step by step:

```bash
mkdir -p work && cd work
cp ../skills/micro-theory-slides-beamer/scripts/*.py . && cp ../skills/micro-theory-slides-beamer/assets/template.tex talk.tex
cp ../skills/micro-theory-slides-beamer/assets/latexmkrc .
python3 build.py talk.tex && python3 inspect_pdf.py talk.pdf --tex talk.tex
python3 paper_tools.py extract ../examples/lemons/paper.pdf paper/ && cp ../examples/lemons/statements.json paper/
python3 paper_tools.py check talk.tex paper/ && python3 paper_tools.py coverage talk.tex paper/
python3 paper_tools.py literature talk.tex paper/
```

Expected: 11 frames and 16 pages with no warnings, no flagged pages, `0 WARN, 0 CHECK` from `check` and `literature`, and `0 missing` from `coverage`.

## Repository layout

```
.
├── skills/micro-theory-slides-beamer/   # the installable skill
│   ├── SKILL.md                         # the workflow the agent follows
│   ├── assets/                          # template.tex (template and sample deck), latexmkrc
│   ├── references/                      # method, Beamer craft, TikZ patterns, humanizer guide, sources
│   ├── scripts/                         # build.py, inspect_pdf.py, paper_tools.py, example_check.py
│   ├── LICENSE
│   └── NOTICE.md                        # third-party notices
├── examples/lemons/                     # synthetic paper + transcribed statements for testing
├── tests/                               # pytest suite (TeX-dependent tests skip without TeX)
├── docs/images/                         # README figures
├── .github/                             # CI, issue and PR templates
├── Makefile                             # test, example, package, clean
└── CHANGELOG.md, CONTRIBUTING.md, CITATION.cff, LICENSE, NOTICE.md
```

## Development

```bash
python3 -m pip install -r requirements-dev.txt
make test        # pytest; build tests run when XeLaTeX and latexmk are installed
make example     # build the template and check it against the example paper
make package     # dist/micro-theory-slides-beamer.zip
```

Continuous integration runs the unit tests on Python 3.10–3.12 and builds the template with TeX Live on every push and pull request. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Limitations

- **The text layer of a PDF is unreliable for mathematics.** The tools read structure and labels from it, but statements must be transcribed from page images (or the paper's TeX source); `check` trusts those transcriptions.
- **The checks are heuristics.** They catch the common failures (a dropped qualifier, a wrong anchor, an untraceable number, an overflowing frame) but not every misreading; the skill still has the agent look at every page and compare every transcription once.
- **Label detection assumes conventional numbering** ("Proposition 3", "Theorem 2.1"). Papers with unusual layouts may need the ledger built by hand.
- **Built for economic theory and applied micro.** The method transfers to other formal fields, but the defaults and examples assume economics.

## Acknowledgements

The method draws on published advice on presenting and writing economic theory: W. Thomson (1999), S. Li (2023), the AEA CSWEP guide (2005) and M. O. Jackson's notes on presenting a paper. The statement-transcription and omission checks follow the ablations in Auto-Slides (Yang et al., 2025, arXiv:2509.11062). Beamer workflow, box, table and TikZ rules adapt [Noi1r/beamer-skill](https://github.com/Noi1r/beamer-skill) (MIT). The language pass uses [blader/humanizer](https://github.com/blader/humanizer) (MIT). Full references are in [`references/sources.md`](skills/micro-theory-slides-beamer/references/sources.md) and third-party notices in [NOTICE.md](NOTICE.md).

## Citation

If you use this skill in your work, please cite it; GitHub's **Cite this repository** button reads [`CITATION.cff`](CITATION.cff).

```bibtex
@software{nguyen_micro_theory_slides_beamer_2026,
  author  = {Nguyen, Cong Minh},
  title   = {micro-theory-slides-beamer: an Agent Skill for turning microeconomic theory papers into Beamer talks},
  year    = {2026},
  version = {1.3.0},
  url     = {https://github.com/congminh-nguyen/micro-theory-slides-beamer},
  license = {MIT}
}
```

## Author

**Cong Minh Nguyen** ([@congminh-nguyen](https://github.com/congminh-nguyen)). Questions and suggestions are welcome through [issues](https://github.com/congminh-nguyen/micro-theory-slides-beamer/issues).

## License

[MIT](LICENSE) © 2026 Cong Minh Nguyen. Third-party components keep their own licenses; see [NOTICE.md](NOTICE.md).
