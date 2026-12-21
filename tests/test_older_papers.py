"""Layouts common in older journal papers: archive stamps, unnumbered headings in capitals, named statements,
numbered references with capitalised names, and citations in footnotes. All inputs here are made up."""
import paper_tools as P

REFS = ('[1] SMITH, JOHN A., AND MARY JONES: "A Made-Up Title,"\nJournal of Examples, 3 (1990), 1-20.\n'
        '[2] VAN DER BERG, ANNA: A Made-Up Book. Example Press, 1985.\n'
        '[3] LEE, K., P. PARK, AND R. CHO: "Another Title," Example Review, 1 (2001), 5-9.\n')


def test_archive_stamps_are_removed():
    page = ("Body text.\nThis content downloaded from\n10.0.0.1 on Mon, 01 Jan 2024 10:00:00 UTC\n"
            "All use subject to https://about.jstor.org/terms\n")
    assert P.strip_stamps([page]) == ["Body text.\n"]


def test_unnumbered_capital_headings():
    assert P.is_heading(["THE MODEL"], 0) == "The Model"
    assert P.is_heading(["MAIN RESULTS2"], 0) == "Main Results"          # footnote mark on the heading
    assert P.is_heading(["A FIRM'S CHOICE"], 0) == "A Firm's Choice"
    assert P.is_heading(["TABLE I"], 0) is None
    assert P.is_heading(["PRICING RULE: Charge the posted price."], 0) is None
    assert P.is_heading(["2 Model"], 0) == "2 Model"                       # numbered headings still work


def test_named_statements_are_found():
    m = P.NAMED.match("MATCHING RULE: Each worker joins the firm that pays the most.")
    assert m and m.group("label") == "MATCHING RULE" and m.group("kind") == "RULE"
    assert P.NAMED.match("THEOREM 1. Something") is None                   # numbered: LABEL's job
    assert P.key_pat("Matching Rule").search("the matching rule says")


def test_numbered_references_with_capitalised_and_wrapped_entries():
    assert P._numbered_refs(REFS) == {"1": "Smith and Jones (1990)", "2": "Van Der Berg (1985)", "3": "Lee et al. (2001)"}
    cites = P._cites("As Smith and Jones [1] show, and as [2] argues.", REFS, P._numbered_refs(REFS))
    assert [k for k, _ in cites] == ["smith 1990", "berg 1985"]
    assert dict(cites)["smith 1990"] == "Smith and Jones (1990)"


def test_a_footnote_citation_takes_the_words_of_the_sentence_it_marks():
    page = ("Prices fall as entry costs rise in this simple model.4 The rest follows.\n"
            "4 See, for example, Smith and Jones [1].\n")
    lit = P.positioning([page], REFS)
    assert "smith 1990" in lit["works"]
    assert any("entry costs rise" in a for a in lit["works"]["smith 1990"]["anchors"])


def test_a_reworded_result_box_is_flagged(capsys, template, paper_dir):
    s = template.read_text().replace("then every owner of a good car certifies in $M'$",
                                     "then all owners of good cars certify in $M'$")
    template.write_text(s)
    P.check(str(template), str(paper_dir), None, None)
    assert "Theorem 2 box rewords the paper's statement" in capsys.readouterr().out
