"""End-to-end: compile the template, inspect every page, and run the example script (needs TeX Live)."""
import shutil
import subprocess
import sys

import pytest

import build
from conftest import SCRIPTS

needs_tex = pytest.mark.skipif(not (shutil.which("xelatex") and shutil.which("latexmk")),
                               reason="XeLaTeX and latexmk are not installed")


def test_lint_is_clean_on_the_template(template):
    spans, app = build.frame_spans(str(template))
    assert len(spans) == 11 and app is not None
    assert build.lint(str(template), spans, app, minutes=20) == []


def test_example_script_prints_the_numbers_on_the_slides():
    out = subprocess.run([sys.executable, str(SCRIPTS / "example_check.py")], capture_output=True, text=True, check=True).stdout
    assert "Pr(good | offered) = 1/3 price = 6" in out
    assert "k = 3: certify ['ready'], gains 9/4, certification costs 3/4, total surplus 3/2" in out


@needs_tex
def test_template_builds_and_inspects_clean(template, tmp_path):
    pytest.importorskip("pymupdf")
    for script in ("build.py", "inspect_pdf.py", "paper_tools.py"):
        shutil.copy(SCRIPTS / script, tmp_path / script)
    b = subprocess.run([sys.executable, "build.py", "talk.tex"], cwd=tmp_path, capture_output=True, text=True)
    assert b.returncode == 0, b.stdout
    assert "0 ERROR, 0 WARN, 0 CHECK" in b.stdout
    i = subprocess.run([sys.executable, "inspect_pdf.py", "talk.pdf", "--tex", "talk.tex"], cwd=tmp_path,
                       capture_output=True, text=True, check=True)
    assert "16 pages; 0 flagged" in i.stdout, i.stdout


@needs_tex
def test_a_planted_error_is_reported_by_frame(template, tmp_path):
    shutil.copy(SCRIPTS / "build.py", tmp_path / "build.py")
    s = template.read_text().replace(r"\begin{mcard}{Agents}One owner", r"\begin{mcard}{Agents}\nosuchmacro One owner")
    template.write_text(s)
    b = subprocess.run([sys.executable, "build.py", "talk.tex"], cwd=tmp_path, capture_output=True, text=True)
    assert b.returncode == 1
    assert "ERROR frame 2" in b.stdout and "Undefined control sequence" in b.stdout


@needs_tex
def test_a_missing_pdf_is_an_error(tmp_path):
    shutil.copy(SCRIPTS / "build.py", tmp_path / "build.py")
    (tmp_path / "talk.tex").write_text("\\documentclass{beamer}\n\\begin{document}\n\\begin{frame}{A}x\n")  # never ends
    b = subprocess.run([sys.executable, "build.py", "talk.tex"], cwd=tmp_path, capture_output=True, text=True)
    assert b.returncode == 1 and "ERROR" in b.stdout, b.stdout
