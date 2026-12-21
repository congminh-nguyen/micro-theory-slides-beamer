# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.3.0] - 2026-12-21

### Added
- Journal layouts in `extract`: running heads and footers are dropped before sentences are read; a page whose words
  run together in the text layer is read in Poppler's default mode instead; Roman subsection numbers ("III.A."),
  "APPENDIX A: …" and headings wrapped over two lines are found; title and affiliation lines before the
  introduction are skipped; a statement label in capitals after a running sentence ("we have / PROPOSITION 3.") is
  read; remarks, examples and claims numbered afresh after each result are kept as "Remark 1 (after Proposition 4)".
- Citations with three or more authors, a short name the paper defines ("Smith, Jones, and Lee (SJL) (1990)"), and
  later mentions of that short name. Accented names match unaccented ones. A citation that lost its first author at
  a page break is matched to its reference entry. A year one apart from the reference list (a dated working paper)
  is matched, and `check` asks to confirm it.
- "In this article, we …" and "this note shows …" count as pitch sentences; "JEL" and "Keywords" lines are cut
  from the abstract; footnotes written "1. See …" and footnote marks set after a space are read.

### Changed
- "builds on" and "extends" are recorded only when the paper is the subject ("we extend …", "our model
  builds on …"), not when a cited work extends something; "it follows that" and "the result extends to" are not
  relations. A paper's "X was the first to …" is recorded as an origin for X, not as the paper's own priority claim.
- On the slides, "X was the first to …" is checked against what the paper says about X; only a claim with no
  citation is treated as the paper's priority claim. Ordinals ("our first result") are not priority claims.
- The wording check on result boxes leaves formulas out (they are compared separately), so a box whose maths is
  typeset is not reported as reworded.

### Fixed
- `build.py` accepts an `SRC:` line that opens the note (`\note{SRC: …}`).
- The spelling check leaves result boxes alone: a box quotes the paper, in the paper's spelling.

## [1.2.0] - 2026-12-21

### Added
- Older journal layouts in `extract`: archive download stamps are removed before reading; unnumbered headings in
  capitals are found; statements under a name ("PRICING RULE: …") are extracted like numbered ones; an
  unlabelled abstract is read from the lines before the introduction; contribution sentences are found anywhere in
  the paper; numbered references with capitalised, wrapped entries are mapped to author-year form; citations in
  footnotes take their context from the sentence that carries the footnote mark.
- `check` compares a result box labelled with a statement's name, and warns when a box rewords the transcribed
  statement (beyond a dropped qualifier declared in the notes).

### Fixed
- Citation lookups ignore case, so references printed in capitals are found.
- Proof lengths and page ranges run to the end of the proof, not 1,500 characters.
- "10%" on a slide matches "10 per cent" in the paper.
- Sentences no longer run across page breaks, running heads and footnotes; a priority claim is reported once.

## [1.1.0] - 2026-12-21

### Added
- Literature positioning check. `extract` now records how the paper positions itself (closest work, builds on,
  extends, contrasts, complements, strands, priority claims) in `literature.json` and `summary.md`. The new
  `paper_tools.py literature` command, also run by `check`, compares every citation on the slides and in the
  notes with it, and flags a stronger relation than the paper's, another work called the closest, a priority claim
  the paper does not make, the closest work left out, and a cited work described in words the paper never uses.
  Numbered citations (`[12]`) are mapped through the reference list.
- Numbers or notation: SKILL.md §6.1 chooses, per result, between a computed example, the model's notation, or
  both, with defaults by audience; the ledger and storyboard gain a Mode column, and the question round can ask.
  `references/method.md` has a decision table and a tested notation-mode frame.
- Template frame 4: a literature strand table written from the example paper's own positioning.
- `assets/latexmkrc`, so the delivered `talk.tex` compiles with `latexmk` or on Overleaf as it is.
- `paper_tools.py changes old.tex new.tex` lists frames added, removed, retitled or edited, and SKILL.md §14
  makes a hand-edited `talk.tex` the base of the next round.

### Changed
- The example is now titled a teaching note on Akerlof's market for lemons, with no invented author, and has a
  related-literature paragraph (three pages); the template has 11 frames, 16 pages.
- `build.py` deletes the old PDF before compiling and reports a missing PDF as an error with the compiler output.

## [1.0.0] - 2026-12-21

### Added
- `SKILL.md`: a nine-phase workflow from reading the paper to delivery, with a question round, a storyline
  approval gate, an omission check, page-by-page inspection, fidelity verification and a humanizer pass.
- Beamer template (`assets/template.tex`) with model cards, mechanism chains, result boxes, annotated
  equations, TikZ figures, staged tables, overlays, backup frames and speaker notes, on a textbook example.
- `build.py`: XeLaTeX builds via latexmk with errors and warnings reported by frame, source linting, and
  handout and presenter-notes builds.
- `inspect_pdf.py`: page rendering, contact sheet, and checks for overflow, small text, overlapping text and
  under-filled frames.
- `paper_tools.py`: `extract`, `render`, `check`, `coverage`, `prose` and `protect`.
- References on method, Beamer craft, TikZ patterns and troubleshooting, the humanizer pass, and sources.
- Synthetic example paper with transcribed statements, a pytest suite, and GitHub Actions CI.

[Unreleased]: https://github.com/congminh-nguyen/micro-theory-slides-beamer/compare/v.1.3.0...HEAD
[1.3.0]: https://github.com/congminh-nguyen/micro-theory-slides-beamer/releases/tag/v.1.3.0
[1.2.0]: https://github.com/congminh-nguyen/micro-theory-slides-beamer/tree/5cd4bbdeba1953a88f5aeeaa1d4bb29a990983b8
[1.1.0]: https://github.com/congminh-nguyen/micro-theory-slides-beamer/releases/tag/v1.1.0
[1.0.0]: https://github.com/congminh-nguyen/micro-theory-slides-beamer/tree/9d88250837f48dfa3301384a95fa95fc04006973
