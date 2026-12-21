# Example: certification in Akerlof's market for lemons

A three-page teaching note written for this repository to exercise the toolkit; it is not a research paper and
claims nothing new. Its results are textbook material
(Akerlof, 1970; Viscusi, 1978): adverse selection keeps some good cars off the market, cheaper certification
weakly raises surplus once every good car is certified, and costly certification can lower surplus. The
template deck (`skills/micro-theory-slides-beamer/assets/template.tex`) presents this paper, and its `SRC:`
anchors point to these pages.

| File | Contents |
|---|---|
| `paper.tex`, `paper.pdf` | the paper |
| `statements.json` | the three formal statements, transcribed as `extract` asks |

Its related-literature paragraph names a closest paper, a model it builds on, a contrast and a complement, so the literature check has every relation to test against.

Run everything from the repository root with `make example`, or see the step-by-step commands in the main
README. Expected output: `0 WARN, 0 CHECK` from `paper_tools.py check` and `literature`, and `0 missing` from `coverage`.

To rebuild the PDF: `pdflatex paper.tex` (twice).
