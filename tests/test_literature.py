"""The literature check: the slides must position the paper as the paper positions itself."""
import paper_tools as P


def lit(capsys, template, paper_dir):
    P.literature(str(template), str(paper_dir))
    return capsys.readouterr().out


def test_extract_reads_the_papers_positioning(paper_dir):
    import json
    L = json.load(open(paper_dir / "literature.json"))
    assert L["closest"] == ["viscusi 1978"]
    assert "builds on" in L["works"]["akerlof 1970"]["relations"]
    assert "complements" in L["works"]["lizzeri 1999"]["relations"]
    assert not L["priority"]


def test_template_literature_frame_is_clean(capsys, template, paper_dir):
    assert "1 literature frame(s); 0 WARN, 0 CHECK" in lit(capsys, template, paper_dir)


def test_an_upgraded_relation_is_flagged(capsys, template, paper_dir):
    template.write_text(template.read_text().replace("Lizzeri~(1999): a\n  certifier", "We extend Lizzeri~(1999): a\n  certifier"))
    assert "calls Lizzeri (1999) 'extends'" in lit(capsys, template, paper_dir)


def test_another_work_called_closest_is_flagged(capsys, template, paper_dir):
    template.write_text(template.read_text().replace("Akerlof~(1970): good cars", "Akerlof~(1970), the closest: good cars"))
    assert "calls Akerlof (1970) 'closest'" in lit(capsys, template, paper_dir)


def test_a_priority_claim_the_paper_does_not_make_is_flagged(capsys, template, paper_dir):
    template.write_text(template.read_text().replace("When certification raises total surplus",
                                                     "The first study of when certification raises total surplus"))
    assert "priority claim 'first study'" in lit(capsys, template, paper_dir)


def test_a_description_from_memory_is_flagged(capsys, template, paper_dir):
    template.write_text(template.read_text().replace("Spence~(1973): costly signals separate types.",
                                                     "Spence~(1973): education raises wages in labour markets."))
    assert "describes Spence (1973) in words the paper never uses" in lit(capsys, template, paper_dir)


def test_the_closest_work_must_appear(capsys, template, paper_dir):
    s = template.read_text()
    s = s.replace("\\newline Viscusi~(1978), the closest: with costly certification, owners of the highest-quality cars\n  certify.", "")
    s = s.replace("The paper names Viscusi (1978) as the closest paper; the difference is the\nquestion, welfare rather than trade. ", "")
    template.write_text(s)
    assert "calls Viscusi (1978) its closest work" in lit(capsys, template, paper_dir)


def test_numbered_citations_are_mapped_to_authors():
    refs = "[1] Akerlof, G. (1970). The market for lemons.\n[2] Viscusi, W. (1978). A note.\n"
    L = P.positioning(["1 Introduction\nThe closest paper is [2], who studies certification. We build on [1].\n"], refs)
    assert L["closest"] == ["viscusi 1978"] and "builds on" in L["works"]["akerlof 1970"]["relations"]


def test_changes_lists_the_users_edits(capsys, template, tmp_path):
    old = tmp_path / "talk.v1.tex"
    old.write_text(template.read_text())
    s = template.read_text().replace("{Conclusion}", "{What the talk showed}").replace("Time cue: 5 min.", "Time cue: 6 min.")
    template.write_text(s)
    P.changes(str(old), str(template))
    out = capsys.readouterr().out
    assert "RETITLED frame 10: 'Conclusion' -> 'What the talk showed'" in out
    assert "CHANGED  frame 4" in out and "notes" in out
