"""Reading Beamer source: frames, notes, result boxes and readable text."""
import paper_tools as P
from conftest import TEMPLATE


def test_template_frames():
    frames = P.frames_of(str(TEMPLATE))
    assert len(frames) == 11
    assert [f["backup"] for f in frames] == [False] * 10 + [True]
    assert frames[6]["title"].startswith("Cheaper certification keeps every good car certified")


def test_every_frame_after_the_title_has_an_src_line():
    for f in P.frames_of(str(TEMPLATE))[1:]:
        assert any(line.startswith("SRC:") for line in f["notes"].splitlines()), f["n"]


def test_result_boxes_are_found_with_their_labels():
    labels = [label for f in P.frames_of(str(TEMPLATE)) for label, _ in f["boxes"]]
    assert labels == ["Proposition 1 (existence)", "Theorem 2"]


def test_detex_keeps_words_and_maths_but_drops_layout():
    src = r"\begin{columns}[c]\column{0.48\textwidth}\textbf{Owners} see $k$\\[2pt]\vspace{4pt}\mA{cheaper}\end{columns}"
    text = P.detex(src)
    assert "Owners" in text and r"\(k\)" in text and "cheaper" in text
    assert "0.48" not in text and "4pt" not in text and "[c]" not in text


def test_detex_reads_tikz_node_text_not_coordinates():
    src = r"\begin{tikzpicture}\node[box] (a) at (2.3,0.9) {good}; \draw (0,0) -- node[lab,above] {$\tfrac12$} (a);\end{tikzpicture}"
    text = P.detex(src)
    assert "good" in text and r"\tfrac12" in text and "2.3" not in text


def test_line_breaks_are_not_mistaken_for_display_maths():
    text = P.detex(r"Worth checking?\\[-1pt]$\sigma>0$ and later \[x=1\]")
    assert r"\(\sigma>0\)" in text and r"\[x=1\]" in text


def test_brace_and_sub_cmd():
    s = r"\textcolor{red}{a {nested} b} rest"
    assert s[P.brace(s, 10)] == "}"
    assert P.sub_cmd(s, "textcolor", 2, lambda a: a[1]) == "a {nested} b rest"
