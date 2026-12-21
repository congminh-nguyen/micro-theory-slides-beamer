"""Layouts common in journal PDFs: words run together in the text layer, running heads, Roman section numbers,
remarks numbered afresh after each result, multi-author and short-name citations, and cited works described as
'the first'. All inputs here are made up."""
import shutil

import pytest

import paper_tools as P

REFS = ("Smith, John, Mary Jones, and Ken Lee, “A Made-Up Title,” Journal of Examples, 3 (1990), 1–20.\n"
        "Brown, Ann, and Carl\nGreen, “Another Title,” mimeo, 2011.\n"
        "Muller, Hans, “A Third Title,” Example Review, 1 (1999), 5–9.\n"
        "Taylor, Sue, “A Fourth Title,” Example Letters, 2 (2004), 1–4.\n")


def test_pages_whose_words_run_together_are_read_in_the_default_mode():
    good = "Prices fall and welfare rises when entry costs fall and more firms join the market today."
    bad = "Pricesfall andwelfarerises whenentry costsfall andmore firmsjoin themarket today."
    assert P.pick_pages([bad, good], [good, good]) == [good, good]


def test_running_heads_are_dropped_but_the_text_is_kept():
    words = ["prices", "entry", "welfare", "search", "costs", "firms", "lists", "quality"]
    body = lambda i: "\n".join(f"Here {words[i]} and {words[j]} interact." for j in range(6))
    pages = [f"{1000 + i}\n{'JOURNAL OF EXAMPLES' if i % 2 else 'A MADE-UP TITLE'}\n{body(i)}\n" for i in range(8)]
    out = P.strip_running(pages)
    assert all("JOURNAL OF EXAMPLES" not in t and "A MADE-UP TITLE" not in t for t in out)
    assert all(body(i) in t for i, t in enumerate(out))


def test_journal_style_headings():
    long = "This line is a long line of body text that starts the section and runs on for a while."
    assert P.is_heading(["III.A. Entry and Exit", long], 0) == "III.A Entry and Exit"
    assert P.is_heading(["APPENDIX A: PROOFS", long], 0) == "Appendix A: Proofs"
    assert P.is_heading(["III. EQUILIBRIUM WITH FREE", "ENTRY", long], 0) == "III Equilibrium With Free Entry"
    assert P.is_heading(["4.2 A Simple Case: Linear Demand and Constant Marginal", "Costs", long], 0) == \
        "4.2 A Simple Case: Linear Demand and Constant Marginal Costs"
    assert P.is_heading(["EXAMPLE UNIVERSITY"], 0) is None                    # an affiliation
    assert P.is_heading(["9 Details of the argument are", "given in the appendix"], 0) is None   # a footnote


def test_multi_author_citations_short_names_and_accents():
    found = P._cites("Smith, Jones, and Lee (1990) and Müller (1999) show it.", REFS)
    assert found == [("smith 1990", "Smith, Jones, and Lee (1990)"), ("muller 1999", "Müller (1999)")]
    aliases = P._aliases("As Smith, Jones, and Lee (SJL) (1990) show.", REFS)
    assert aliases == {"SJL": ("smith 1990", "Smith, Jones, and Lee (1990)")}
    assert P._cites("SJL also note that prices fall.", REFS, None, aliases) == [("smith 1990", "Smith, Jones, and Lee (1990)")]


def test_a_citation_cut_at_a_page_break_finds_its_first_author():
    assert [k for k, _ in P._cites("Jones, and Lee (1990), is that prices fall", REFS)] == ["smith 1990"]
    assert [k for k, _ in P._cites("Green (2011) argues", REFS)] == ["brown 2011"]          # wrapped entry


def test_a_year_apart_from_the_reference_list_uses_the_lists_year():
    assert P._cites("Brown and Green (2012) study it.", REFS) == [("brown 2011", "Brown and Green (2011)")]


def test_relations_are_about_this_paper_not_about_cited_work():
    assert P._relations("Smith, Jones, and Lee (1990) extend the standard model") == []
    assert "extends" in P._relations("We extend Smith, Jones, and Lee (1990) to many sellers")
    assert P._relations("It follows that prices fall, and the result extends to many firms") == []
    assert "extends" in P._relations("Extends Taylor (2004) to many sellers", slide=True)
    assert "origin" in P._relations("Taylor (2004) was the first to study this question")


def test_ordinals_are_not_priority_claims():
    assert P._priority("Our first result is that prices fall.") == []
    assert [m.group(0) for m in P._priority("This is the first paper to study it.")] == ["first paper"]


def test_footnote_marks_after_a_space_end_the_sentence():
    assert P._split("prices fall in this market. 3 Taylor (2004) studies entry.") == \
        ["prices fall in this market. 3", "Taylor (2004) studies entry."]


def test_another_works_first_is_checked_against_the_paper(capsys, template, paper_dir):
    s = template.read_text().replace("Spence~(1973): costly signals separate types.",
                                     "Spence~(1973): the first to show that costly signals separate types.")
    template.write_text(s)
    warn, _, _ = P.lit_check(P.frames_of(str(template)), str(paper_dir), write=False)
    assert any("calls Spence (1973) 'first to'" in w for w in warn)
    assert not any("priority claim" in w for w in warn)


def test_remarks_are_numbered_afresh_after_each_result(tmp_path):
    if not shutil.which("pdftotext"):
        pytest.skip("Poppler (pdftotext) is not installed")
    lines = ["1. Introduction", "We study a made-up market in this note.",
             "PROPOSITION 1. Prices fall as costs fall.", "REMARK 1. The proof is short.",
             "The next result is about entry, and we have", "PROPOSITION 2. More firms enter as costs fall.",
             "REMARK 1. This needs no condition on demand.", "References", "Taylor, Sue, A Fourth Title, 2004."]
    pdf = tmp_path / "note.pdf"
    _tiny_pdf(pdf, lines)
    P.extract(str(pdf), str(tmp_path / "out"))
    import json
    keys = [it["key"] for it in json.load(open(tmp_path / "out" / "inventory.json"))["items"]]
    assert keys == ["Proposition 1", "Remark 1", "Proposition 2", "Remark 1 (after Proposition 2)"]


def _tiny_pdf(path, lines):
    """A one-page PDF with one line of Helvetica text per entry: no dependencies."""
    ops = "BT /F1 11 Tf 14 TL 72 740 Td " + " ".join(
        "(" + l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj T*" for l in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(ops)} >>\nstream\n{ops}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = "%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offs)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))


def test_a_result_box_keeps_the_papers_spelling(capsys, template, paper_dir):
    s = template.read_text().replace("and total surplus is weakly higher in $M'$.",
                                     "and total surplus is weakly higher in $M'$, whatever the buyers' behavior.")
    template.write_text(s)
    P.check(str(template), str(paper_dir), None, "british")
    assert "spelling 'behavior'" not in capsys.readouterr().out          # quoted in a result box
    template.write_text(s.replace("Time cue: 13 min.", "Time cue: 13 min. Mind the buyers' behavior."))
    P.check(str(template), str(paper_dir), None, "british")
    assert "spelling 'behavior'" in capsys.readouterr().out              # the speaker's own words
