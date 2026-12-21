"""Shared fixtures: paths into the skill, and a paper/ folder built from the example paper."""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "micro-theory-slides-beamer"
SCRIPTS = SKILL / "scripts"
TEMPLATE = SKILL / "assets" / "template.tex"
EXAMPLE = ROOT / "examples" / "lemons"

sys.path.insert(0, str(SCRIPTS))


@pytest.fixture
def template(tmp_path):
    """A fresh copy of the template as talk.tex."""
    dst = tmp_path / "talk.tex"
    shutil.copy(TEMPLATE, dst)
    return dst


@pytest.fixture
def paper_dir(tmp_path):
    """paper/ from the example paper, with the transcribed statements in place (needs Poppler)."""
    if not shutil.which("pdftotext"):
        pytest.skip("Poppler (pdftotext) is not installed")
    import paper_tools

    out = tmp_path / "paper"
    paper_tools.extract(str(EXAMPLE / "paper.pdf"), str(out))
    shutil.copy(EXAMPLE / "statements.json", out / "statements.json")
    assert json.load(open(out / "statements.json"))
    return out
