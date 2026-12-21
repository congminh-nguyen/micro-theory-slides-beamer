# Contributing

Thanks for your interest in improving micro-theory-slides-beamer. Bug reports, fixes, new TikZ patterns and
clearer guidance are all welcome.

## Reporting a problem

Open an issue with the bug report template. Include the command you ran, its full output, your TeX Live and
Python versions, and, if you can, a minimal `.tex` file that reproduces the problem. Please do not attach
papers you may not share; a short example written for the purpose is enough.

## Making a change

1. Fork the repository and create a branch from `main`.
2. Install the development dependencies: `python3 -m pip install -r requirements-dev.txt`.
3. Make your change. Keep `SKILL.md` under 500 lines; put detail in `references/`.
4. Run `make test`, and `make example` if you changed the template or a script. Both must pass.
5. If you changed what the template shows, rebuild it and look at every page (`inspect_pdf.py`), and update
   `docs/images/` when the README figures change.
6. Add an entry under **Unreleased** in `CHANGELOG.md`.
7. Open a pull request using the template, and describe what you changed and why.

## Papers and copyright

Never commit a third-party paper. Examples in this repository are teaching notes written for it, citing
published work only. Keep papers you test on in `local/`, which git ignores.

## Style

- Python: standard library plus `pymupdf` and `pillow` only; keep scripts runnable as single files.
- LaTeX: the template must build with XeLaTeX on TeX Live 2021 or later and pass `build.py` and
  `inspect_pdf.py` with no warnings.
- Prose in `SKILL.md` and the references: short declarative sentences, one instruction per bullet, and a
  source tag when a rule comes from published advice.

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). By taking part you agree to uphold it.
