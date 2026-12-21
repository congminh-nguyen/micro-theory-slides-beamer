# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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

[Unreleased]: https://github.com/congminh-nguyen/micro-theory-slides-beamer/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/congminh-nguyen/micro-theory-slides-beamer/releases/tag/v1.0.0
