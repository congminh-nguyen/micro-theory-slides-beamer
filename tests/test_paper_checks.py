"""Fidelity, coverage and protect against the example paper."""
import paper_tools as P


def run(capsys, fn, *args):
    fn(*args)
    return capsys.readouterr().out


def test_template_is_clean_against_the_example_paper(capsys, template, paper_dir):
    out = run(capsys, P.check, str(template), str(paper_dir), None, "british")
    assert "0 WARN, 0 CHECK" in out


def test_check_flags_a_dropped_qualifier_and_changed_maths(capsys, template, paper_dir):
    s = template.read_text()
    s = s.replace("total surplus is weakly higher in $M'$.", "total surplus is higher in $M'$.")
    s = s.replace(r"except $k'<k$, and every owner", r"except $k'\le k$, and every owner")
    template.write_text(s)
    out = run(capsys, P.check, str(template), str(paper_dir), None, None)
    assert "Theorem 2 box drops 'weakly'" in out
    assert r"Theorem 2 box has $k'\le k$" in out


def test_check_flags_the_other_spelling_convention(capsys, template, paper_dir):
    template.write_text(template.read_text().replace("Read the cards left to right", "Read the colour cards left to right"))
    out = run(capsys, P.check, str(template), str(paper_dir), None, "american")
    assert "British spelling 'colour'" in out


def test_coverage_finds_every_high_importance_statement(capsys, template, paper_dir):
    out = run(capsys, P.coverage, str(template), str(paper_dir), 3)
    assert "0 missing" in out


def test_coverage_reports_a_miss_and_accepts_a_cut_line(capsys, template, paper_dir):
    s = template.read_text().replace("Competitive buyers is Assumption 2.", "")
    template.write_text(s)
    assert "MISS  Assumption 2" in run(capsys, P.coverage, str(template), str(paper_dir), 3)
    template.write_text(s.replace("CUT: none in the template.", "CUT: Assumption 2 (said aloud on frame 2)"))
    assert "1 cut with a reason, 0 missing" in run(capsys, P.coverage, str(template), str(paper_dir), 3)


def test_protect_catches_a_lost_scope_word_and_an_edited_box(capsys, template, tmp_path):
    before = tmp_path / "before.tex"
    before.write_text(template.read_text())
    s = template.read_text()
    s = s.replace(r"\cres{Total surplus can fall}[Prop 3]}", r"\cres{Total surplus falls}[Prop 3]}")
    s = s.replace("then every owner of a good car certifies in $M'$", "then all owners of good cars certify in $M'$")
    s = s.replace("The cars on offer are worse than the cars on the road", "Cars on offer are worse than cars on the road")
    template.write_text(s)
    out = run(capsys, P.protect, str(before), str(template))
    assert "lost {'can': 1}" in out
    assert "a result box changed" in out
    assert "1 titles reworded" in out


def test_prose_marks_protected_lines(capsys, template):
    out = run(capsys, P.prose, str(template), None)
    assert "[protected result box: Theorem 2]" in out
    assert "[protected] SRC: Thm 2 p.2; Sec 4 p.2; example_check.py" in out
