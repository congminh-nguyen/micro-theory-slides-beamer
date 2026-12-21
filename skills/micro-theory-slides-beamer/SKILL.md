---
name: micro-theory-slides-beamer
description: "Turn a microeconomic theory or applied-micro paper (PDF) into a Beamer (LaTeX) talk that teaches the paper's mechanism, or improve an existing Beamer deck of one. Plans the talk with the user, builds a XeLaTeX deck from a template, inspects every page, checks every result against the paper, and ends with a humanizer pass on the slide language."
---

# Microeconomics papers → Beamer talks that teach the mechanism

**The standard.** A good economics talk does not just report a model and its results. It rebuilds the economic logic, so the audience sees *why* the results follow without reverse-engineering the paper. Every slide makes the economics clearer, every expression can be read aloud, every visual serves a mechanism, and the deck tells one story.

By the end, the audience should know: what exists in the economy; what agents want, can choose and know; what they do; how their actions interact; how the market responds; why the equilibrium emerges; what the model predicts; and why that matters.

**Output.** One Beamer source, `talk.tex`, compiled with XeLaTeX to `talk.pdf`; on request also `talk-handout.pdf` (overlays collapsed) and `talk-notes.pdf` (speaker notes on a second screen). It starts from `assets/template.tex` and is built and checked with the scripts in `scripts/`.

**Where the detail lives.** This file is the workflow. Read the references when a step points to them:
- `references/method.md`: narrative devices, designing the running example, showing calculations, notation, extensions, the conclusion slide.
- `references/beamer-craft.md`: every template component, overlays, boxes, columns, tables, backup frames, build pitfalls.
- `references/tikz-and-troubleshooting.md`: tested TikZ patterns and a troubleshooting table.
- `references/humanize-slides.md`: how the humanizer pass applies to slides, with a fallback list.
- `references/sources.md`: the published advice behind the rules, cited as [Thomson], [Li], [CSWEP], [Jackson], [Auto-Slides], [beamer-skill], [humanizer]. Untagged rules are this skill's own.

---

## 0. Workflow (each phase ends in a gate)

| Phase | Output | Gate |
|---|---|---|
| 1 Read | `paper/summary.md`, `paper/statements.json`, `paper/literature.json`, model extraction, results ledger, notation dictionary (§2) | Every result typed by scope and importance; every statement a frame may box transcribed from its page image |
| 2 Clarify | One round of questions: length and audience always (unless stated); featured result, proof depth and numbers versus notation when open; and a free-text question for the user's own requests (§3) | Length, audience and featured result come from the user, or are stated as defaults when nobody answers |
| 3 Storyboard | A table of frames with purpose, message, what is said, mode, mechanism, visual, maths, takeaway, link; the positioning ledger (§4) | Ghost-deck test passes; model complete before the first result; `coverage` shows no MISS (§4.5); the user approved the storyline brief (§3) |
| 4 Example | A mode for every result (numbers, notation or both) and, where numbers are used, the running example computed in `example_check.py` (§6) | Every mode has a reason; every number on a frame comes from the paper or the script |
| 5 Build | `talk.tex` → `talk.pdf`, in batches of 5–8 frames (§11) | `build.py`: no ERROR or WARN |
| 6 Inspect | `shots/*.png` for every page and `shots/contact.png` (§12) | No `<--` lines; every page viewed; checklist passes |
| 7 Verify | `paper_tools.py check` (statements, numbers, citations and literature positioning) and `coverage` reports; an independent pass for high-stakes talks (§12.3) | No WARN or MISS; every CHECK confirmed on the page image |
| 8 Humanise | The humanizer pass on the slide language, then `paper_tools.py protect` (§13) | No protect WARN; rebuild and inspection clean |
| 9 Deliver | `talk.pdf` (+ handout and notes PDFs on request), the editable `talk.tex` with `latexmkrc`, presenter package (§15) | — |

Track the phases with the task list. Copy `talk.tex` to `talk.vN.tex` before every edit round.

**Setup.** From this skill's folder, copy `scripts/*.py` into the working folder, `assets/template.tex` to `talk.tex` and `assets/latexmkrc` beside it. Install `pip install pymupdf pillow` (add `--break-system-packages` where pip requires it). The build needs TeX Live 2021 or later with XeLaTeX and latexmk (MacTeX, `texlive-full`, or Overleaf with the XeLaTeX compiler); `paper_tools.py` needs Poppler (`pdftotext`, `pdftoppm`).

**Smoke test.** `python3 build.py talk.tex && python3 inspect_pdf.py talk.pdf --tex talk.tex && python3 example_check.py` reports 11 frames (10 main, 1 backup), 16 pages, no `<--` lines, and prints posterior 1/3, price 6 and total surplus 3/2 at k = 3.

**Improving an existing deck.**
1. Read it, build it with `build.py`, and run `inspect_pdf.py` on the PDF. A deck that does not use the template still builds; the lint expects `\note{}` with an SRC line, so offer to add notes rather than treating their absence as errors.
2. Run the §12.2 checklist and, given the paper, `paper_tools.py check` and `coverage`. The scripts read any Beamer file; formal results are compared with the paper only inside `result` environments, so offer to move them there.
3. Propose a revised ghost deck or a list of concrete fixes before changing anything.

---

## 1. Defaults (the user's instructions override every one)

- **Language.** Plain, concise, precise sentences; no jargon without a gloss, no dramatic language, no commentary about the deck on the slides ("This slide shows…"). One spelling convention throughout, the user's; `check --spelling british|american` enforces it.
- **Terms.** Use the paper's term for each formal object and one plain word per concept everywhere else; never alternate synonyms for style. Keep distinct objects verbally distinct. Name a change by the mechanism it moves ("cheaper certification"), not by a label ("the reform").
- **Labels.** Results carry the paper's numbering and kind, with the scope in brackets when it is not universal: "Proposition 3 (existence)". An informal version is introduced as one, never labelled "(informal)" (§7.4).
- **Sources.** Page anchors live in each frame's notes (the `SRC:` line), not as footnotes on the slide. Small result tags inside boxes ("Thm 2") are fine.
- **Model order.** Physical environment → agents → choices → preferences → information and timing → behaviour → market → equilibrium → welfare; every model component before any result. [Thomson]
- **Title slide.** Title, authors and institutions, presenter and venue, and a one-sentence pitch.
- **Running example.** Where §6.1 calls for numbers: one example with fixed numbers throughout, introduced before the results that use it; a named protagonist when it helps. If the paper's results need different constructions, change the parameters openly in that frame's setup line.
- **Look.** Fixed colour roles (§10); sparse at first sight, with cut text moved to the notes as "Moved from the slide: …"; the content fills about three quarters of the height below the title; busy frames build in reading order (§11.2).
- **Fallback length.** When nobody answers the §3 questions: a 45-minute seminar for a general economics audience, stated at the top of the reply.

---

## 2. Phase 1: read the whole paper before designing anything

### 2.1 Read the PDF properly
1. Run `python3 paper_tools.py extract paper.pdf paper/`. It writes `summary.md` (abstract, the paper's pitch sentences, sections, every labelled statement with its page, citation count and starting importance, proofs and the tools they name, works the introduction cites, warnings), plus `pages.json`, `inventory.json`, `references.txt` and `statements.json`. Read the summary, then the full text page by page. Older layouts are handled: archive download stamps are dropped, unnumbered headings in capitals and named statements ("PRICING RULE: …") are found, and numbered or footnote citations are mapped to the reference list. So are journal layouts: running heads, pages whose words run together in the text layer, Roman section numbers ("III.A."), wrapped headings, remarks numbered afresh after each result (stored as "Remark 1 (after Proposition 4)"), citations with several authors or a short name the paper defines ("Smith, Jones, and Lee (SJL) (1990)", then "SJL show"), and a citation whose first author was lost at a page break.
2. **Read mathematics from page images** (`python3 paper_tools.py render paper.pdf paper/ 4,7-9`), never from the text layer, which garbles fractions, tildes and stacked scripts. If the user has the paper's TeX source or a Markdown conversion, take statements and structure from it and keep the PDF for anchors and figures. [beamer-skill]
3. **Transcribe the formal statements in isolation, before planning.** Fill each `text` field in `statements.json` with the statement exactly as printed, maths in `$…$`, one statement per pass with nothing else in view; then add every other statement a frame will box; a result stated only in prose goes in under a name you choose, and a box with that label is compared with it. Result boxes are copied from this file and `check` compares each box with it (§12.3). Transcribing while drafting slides is where symbols and qualifiers drift. [Auto-Slides]
4. **Act on the summary's warnings:** a scanned page (OCR only to search; read the image), a page offset (anchors use PDF page indices), two columns (read jumbled statements from the image), missing labels (scan results pages by eye).
5. **Read the proofs of the results you will feature.** The proof of an existence result usually contains the cleanest example in the paper; use it as the running example.
6. **Never fix the paper silently.** Typos and inconsistencies go on a list for the user; the slide shows the correct expression and the notes explain.
7. **When a statement claims more than its proof shows,** keep the paper's statement in the result box, give titles and chains the proof's strength, put the gap on the authors' list, and explain it in the notes.
8. **Treat `summary.md` as a starting point.** On some layouts the extractor misses the abstract or attributes an appendix proof to the wrong result; build the ledger from the page images then.

### 2.2 Extract the model (only what the results use)

| Element | Record |
|---|---|
| Physical environment | Objects, goods, firms, capacities; what is fixed |
| Agents | Roles, how many, arrival and exit |
| Choices | Feasible actions, constraints, outside option |
| Preferences | Payoff or utility, where each term comes from |
| Information | Observed / hidden / learned; how information is generated, recorded and transmitted |
| Timing | The sequence; what is seen before each decision |
| Market | Market structure, price setting, who trades with whom |
| Equilibrium | The concept, its definition, existence and uniqueness as proved |
| Welfare | Whose, which measure, which benchmark |
| Assumptions | Each statement, a mnemonic name, and which result or proof step uses it [Thomson] |

### 2.3 Results ledger: type every claim before writing a title

| Label (paper) | Page | Kind | Hypotheses | Quantifiers and strength | Plain-English reading | Proof idea or tool | Imp. | Mode (§6.1) | Disposition |
|---|---|---|---|---|---|---|---|---|---|

Kinds: general theorem, existence ("there exist markets…"), comparative static, characterisation (iff), uniqueness, limit or almost-sure statement, example, conjecture. Record weak vs strict (⊇ vs ⊂, ≥ vs >), equilibrium selection ("in the highest-price equilibrium"), and the comparison hypothesis ("identical except k′ < k"). **Importance** starts from `summary.md` (H: a core statement cited in the introduction or at least three times; M: cited; L: never cited); raise a row to H when the pitch rests on it. **Disposition:** "frame N", "notes of frame N" or "CUT" with a reason; every H row needs one (§4.5). Titles, chains and the conclusion are never stronger than this ledger (§7.4).

### 2.4 Notation dictionary

| Symbol | Meaning | Object type | Paper's symbol | First frame | Uses |
|---|---|---|---|---|---|

Keep the paper's notation unless it obscures the economics; declare changes in the notes and in `notation_map.json` (§7.6). Write conditional objects conditionally, and explain indices once.

### 2.5 Contribution and tension
Write down the research question; the **central tension**, the sentence the talk resolves (e.g. "a market can stop trading good cars even though every trade would create value"); the main mechanisms; and what is new relative to the two or three closest literatures. Mark your interpretations as interpretations, and note where readers are likely to be confused: your own misreadings predict theirs. [Thomson]

---

## 3. Phase 2: clarify what changes the deck, and let the user steer

Ask in one AskUserQuestion round (a second only if a pitch choice is needed). The tool takes at most four questions per call.

**Always ask, unless the request already answers them:** length and setting (seminar, conference, class); audience (theorists, general economists, mixed). The §1 fallback is what you use when nobody answers; it never counts as an answer.

**Ask when the paper leaves it open:** which result to feature, when two compete; proofs (intuition only, the proof's architecture, or one key step); how to tell the main results (§6.1): "Numbers first, then the general statement (Recommended for a mixed room)", "The model's notation, with one example for the key mechanism", "Mostly numbers".

**Always end the round with one free-text question** for the user's own requests: "Anything to stress, cut or add? For example a result you want featured, a slide you need, a question your audience will push on, or a format (handout, speaker notes)." If more than four questions would be needed, move the proof and mode questions to the approval round.

**Rules for the options:** built from the paper map (name the real result with its page, and the cost: "+4 min, 2 slides; Prop 3 moves to the notes"); recommended option first, labelled "(Recommended)"; storyline options preview a monospace ghost deck with minutes; every question self-contained, because the dialog may be all the user sees.

**The user's requests are binding.** Record each in the storyboard and the brief, with the frame that handles it. When a request conflicts with the paper, build the faithful version and say why in one line. Later requests are handled the same way, round by round (§14). If nobody answers, use the §1 fallback and say so at the top of the reply. A detailed brief from the user is followed; ask only where it contradicts the paper or itself.

**Storyline brief** (after the storyboard): the pitch in one sentence and in 30 seconds; the time map (sections, frames and minutes summing to the slot); the ghost deck of titles with anchors and each result's mode; the notation table; the literature line the paper supports (§4.4); the user's requests, each with its frame; points to confirm with the author.

**Approval gate: nothing is built until the user approves the storyline.** Right after the brief, ask "Build with this storyline?" (options such as "Build it (Recommended)", "Change the featured result or the order", "Change the length") plus a free-text "Anything to change before I build?". Revise and ask again if anything changes. Skip the gate only when the user has said to go ahead without checking in, or nobody is there to answer; then build from the brief, put the brief at the top of the reply, and say which defaults you used. No LaTeX is written before this gate.

---

## 4. Phase 3: the storyboard (the most important stage)

Organise by **economic logic**, not by the paper's sections, and never in the order the results were found: rebuild the order around the questions and results that best carry the intuition. [Jackson] Write the full storyboard before any LaTeX:

| # | Purpose | Main message (= title) | Say | Needs from earlier | Mode | Mechanism | Visual | Maths | Takeaway | Link to next |
|---|---|---|---|---|---|---|---|---|---|---|

**Say** is two or three sentences the presenter speaks on that frame, written before the Visual and Maths columns; the frame then carries only what a listener must see to follow them, and the Say text opens the frame's notes. [Auto-Slides, Li]

### 4.1 Narrative arc (adapt; never force)
Motivation (question, tension, mechanisms as chains) → literature (one slide, early only if it frames the contribution) → environment → primitives → beliefs and choice → behaviour rule → puzzle → example setup → mechanism → result (repeat per mechanism) → diagnosis → fix or boundary → equilibrium or prices → welfare → synthesis.
- **The first minutes answer three questions** for a room that may include non-economists: what is the problem, why should we care, what will we learn. [Jackson]
- **Reveal the main conclusions early** on a question slide (the question, each mechanism with its verdict, the synthesis sentence); keep the contribution short and present the model once. [Jackson]
- **Talks of an hour or more get a roadmap** after the question slide, one line per part. [Jackson]
- More devices (mystery order, benchmark framing, one example one parameter set) are in `references/method.md`.

### 4.2 Slide count

| Talk | Main frames | Model starts by |
|---|---|---|
| 15 min | 6–7 | ~2 min |
| 20 min | 8–10 | 3 min [Li] |
| 40–45 min | 16–20 | 7 min [Li] |
| 60 min | 22–26 | ~9 min |
| 75–90 min | 26–34 | 10 min [Li] |

Count frames, not PDF pages: overlay steps add pages, not minutes. Spend the time where the contribution is (a new model gets more model frames; standard tools with surprising conclusions get more results frames). A 15–30 minute talk is a different deck, not the long one shown faster. [Jackson] Before merging or splitting, ask whether it is the same causal argument, readable together without shrinking text, and whether each resulting frame has a distinct purpose. Tag 2–3 frames `[CUT IF LATE]` in their notes; never cut the featured result, the example or the conclusion.

### 4.3 Titles
- **Result frames:** a full sentence stating the economic message, with the mechanism words colour-coded: `\mA{Cheaper certification} keeps every good car certified and wastes less`.
- **Model and example frames** may use short topic titles ("Running example", "Model").
- At most two lines; never generic, repeated, stronger than the ledger, or ahead of the context it needs. A subtitle adds what the title cannot; it never restates it.
- **Ghost-deck test:** the titles alone, read in order, tell the argument.

### 4.4 The literature slide: the paper's positioning, not yours
1. **Read how the paper positions itself** in `summary.md` (from `literature.json`): the works it calls closest, what it builds on or extends, the contrasts it draws, its strands, and any priority claim it makes. Confirm each on the page; take positioning from the introduction when there is no literature paragraph.
2. **Positioning ledger** in the storyboard: | Work | Strand | Relation in the paper (closest, builds on, extends, contrasts, complements) | What the paper says the work shows | Page |. Every slide line about prior work maps to a row.
3. **Rules.** Two or three strands in the paper's grouping, each with one line on prior work and one on what this paper adds; citations from its reference list, tied (`Akerlof~(1970)`). Describe a cited work in the paper's words, or check the description against the cited paper; never cite as if the room knows it. Never upgrade a relation ("related to" into "extends"), call another work the closest, or add a priority claim ("first", "novel", "to our knowledge") the paper does not make. "Smith (1990) was the first to …" is a claim about Smith (1990): keep it only if the paper says so about that work. The "this paper adds" line restates the paper's own contrast or contribution sentence. If the paper extends one specific paper, present that paper first. Closest work only; fine comparisons go to the end or a backup frame. [Thomson, Jackson]
4. **Check.** `paper_tools.py check` includes it; `paper_tools.py literature talk.tex paper/` writes the detail to `literature_report.md`. WARN: a stronger relation than the paper's, a priority claim it does not make, its closest work missing from the deck. CHECK (confirm on the page or in the cited paper): a contrast it does not draw, a work described in words the paper never uses about it, a "this paper adds" line its positioning sentences do not support.

### 4.5 Coverage gate: omissions, checked conservatively [Auto-Slides]
1. Run `python3 paper_tools.py coverage storyboard.md paper/` (and on `talk.tex` after the build). It lists each H statement as placed, cut or MISS, and prints the paper's pitch sentences.
2. Match loosely: a result or pitch sentence is covered when its idea is on a frame or in the notes, in any words.
3. Flag only clear gaps: a MISS, a pitch sentence with no home, a featured result whose main assumption appears nowhere.
4. Repair minimally: a sentence in the notes, an assumption chip, a clause in an existing box; a new frame only when the argument needs it.
5. Record deliberate cuts on a `CUT:` line with the reason, in the storyboard or the last frame's notes above SRC ("CUT: Prop 4 (robustness; +3 min; ready for Q&A)").

Run it once at the storyboard and once after the build, not in a loop.

---

## 5. Teach the operative mechanism

For every major prediction, build the chain **initial condition → agent behaviour → intermediate consequence → market response → equilibrium outcome → welfare implication**, where each arrow is an economic step a listener could defend.
- **Label levels of analysis** above chain boxes (INDIVIDUAL → MARKET) and never conflate them: one agent's decision, an aggregate across agents, the market response, each welfare measure.
- **Separate channels:** one row per channel from a common start, with the same column structure so the boxes align. Never compress channels into "the policy affects the market".
- **State the direct effect** (beliefs and prices held fixed) separately from the market response.

---

## 6. Numbers or notation, and the running example

### 6.1 Choose the mode for each result
Decide per result, record the mode and a one-line reason in the ledger (§2.3), and show it in the brief.
- **Numbers** when the result is an existence or "can" claim (the example is the proof: use the paper's construction); when the point is a sign or a surprise (a posterior below the prior, a price that falls); when effects pull in opposite directions and the net matters; when a threshold carries the argument; when the room is mixed or the slot is 20 minutes or less.
- **Notation** when the content is the generality (a characterisation, a result for every distribution or any number of agents, a comparative static whose sign shows in the formula), where one number would make it look like a special case; when the formula is the story (a first-order condition showing the trade-off, a decomposition into named effects, a sufficient statistic); when the contribution is a technique or the proof's architecture; when no small example respects the model (continuous types, interior conditions, many dimensions) or the easy one is a knife-edge that hides the effect (a uniform distribution that makes a term vanish, a symmetric case for a result about asymmetry).
- **Both** for a main result before a mixed room: the statement in notation in the result box, the example's numbers for the mechanism, and the takeaway back in general terms, saying what the numbers do not show.
- **Defaults by audience:** general or mixed, both for main results and numbers for mechanisms; theorists, notation for results and proof architecture, numbers for existence results and surprises; a class, numbers first, then notation.
- **One mode per frame, or a visible switch** in the setup line ("In the example:", "In general:"). Never mix the example's numbers into a formula written in general symbols; label illustrative numbers when the result is general. A notation frame still reads each formula in words (`\ub`) and defines every symbol on the frame (§7.1, §7.5). Patterns for both modes: `references/method.md`.

### 6.2 The running example: it must calculate, not describe
- Take it from the paper's own proofs when possible; then every number is the paper's.
- Map abstract primitives onto concrete, nameable features, and keep the names identical on every frame.
- Choose simple numbers that survive the operations; derive each threshold once and reuse it. [Thomson]
- Build a control case that isolates the mechanism when the paper allows it.
- Compute every number in `example_check.py` with exact fractions, name the script in the frame's SRC line, and hard-code its output into TikZ; never compute or simulate inside TikZ.

Designing features, separating fixed primitives from repeated draws, showing a Bayes update, a threshold or a welfare decomposition: `references/method.md`.

---

## 7. Mathematical pedagogy

### 7.1 Order of introduction
The economic event in words → its probability or payoff → the derivation → what it implies. Define each term using only terms already defined, say what kind of object each symbol is, and show a new term in `\df{}` on first use. [Thomson, Li]

### 7.2 Annotated equations
Key equations go in an `\eqbox` with `\ub{term}{words}` labels; a line under it says how the equation relates to behaviour. At most two display equations per frame. If you would tell the audience "don't look at this", delete it. [Li]

### 7.3 Formal machinery in one sentence
Explain a device the statement depends on (a tie-breaking rule, a single-crossing condition) under the result in plain words, after checking it against the proof word by word. For a proof idea, use named steps that say what each establishes and which assumption it uses. [Thomson]

### 7.4 Scope is sacred
- **Formal labels carry the paper's statement** under the paper's number, copied from `statements.json`. Allowed changes: declared notation, and dropping a technical qualifier only if the notes say so. Hypotheses come first.
- **An informal version follows from the statement and never strengthens it:** no "iff" for "if", "unique" for existence, "all" for "generic", and no lost weak/strict, quantifier, selection or comparison hypothesis.
- **Existence results are labelled (existence),** and every chain or title built on them says "can" or "may". Weak results say "weakly". Never turn a comparison into a property of one market.
- **Parallel results get parallel format;** open questions never sit in result boxes. [Thomson, Li]

### 7.5 Notation hygiene
At most about seven base symbols in the main deck, each used at least three times; symbols distinguishable by ear; define each symbol where it first appears; condition on objects that stay fixed when the lever moves; inline maths never breaks across lines (rephrase or `\mbox{}`). [Li, Thomson] More in `references/method.md`.

### 7.6 Notation map
When the talk's notation differs from the paper's, write `notation_map.json` as `{"paper symbol": "slide symbol"}` and pass it to `check --map`. It also translates the TeX in `statements.json`, e.g. `{"\\tilde{M}": "M'"}`, and repairs text-layer garbling.

### 7.7 Proofs on frames [Jackson, beamer-skill]
Default: the proof's architecture on the frame after the result, the full proof in a backup frame linked from it. Go deeper only when a main contribution is a new technique or the insight is clearest through the proof; the more diverse the room, the shorter. Skip routine algebra and long derivations of an equilibrium: usually one or two steps are new, so highlight those. Never put a theorem and its proof on one frame.

---

## 8. Assumptions, extensions and the conclusion

- **Assumptions** appear where their mechanism appears; the final slide gathers the ones the predictions rest on as `\chip`s. The notes give, for each: what it rules out → which mechanism it affects → which result could change. [Thomson]
- **Extensions** are analysed before they are shown (what changes, whether the mechanism survives, what stays open) and presented as `\openq{…}`: a well-posed question with a real lever, never a finding.
- **The conclusion slide** compresses the deck's own chains (each result box backed by a labelled statement), the assumptions that matter, and one open question; it stays up during questions. No "Thank you", no list of theorem numbers, no summary that repeats the title. Together these summarise what was shown, its limits and what it opens. [Jackson] Layout options: `references/method.md`.

---

## 9. Wording rules

- Read every sentence aloud; if you would not say it to a seminar room, rewrite it.
- One message per sentence, no stacked parentheticals, one voice, present tense. [Thomson]
- Consistent terms across frames; colour the mechanism words wherever they occur (`\mA{…}`, `\mB{…}`, `text=mechA` in TikZ).
- Precision words exactly as the ledger allows: "can", "may", "weakly", "there exist", "for given beliefs and prices".
- No hedge words ("clearly", "obviously", "trivially"), no priority claims the paper does not make, no line starting with a symbol. [Thomson]
- About 40 body words per slide, not counting result boxes, tables, chain boxes or figure labels; a list item runs at most two lines. [beamer-skill]
- These rules come first; the humanizer pass (§13) comes last and works inside them.

---

## 10. Visual design (Beamer)

**Colour roles** (preamble names; keep each role fixed for the deck):

| Colour | Hex | Role |
|---|---|---|
| `navy` | 1F2A44 | titles, conclusions, absorbing or lost states |
| `mechA` | 00795C | green: mechanism or policy 1 |
| `mechB` | A8437E | magenta: mechanism or policy 2, an adverse channel |
| `defc` | 0072B2 | blue: definitions, the first group or primitive |
| `hlc` | D55E00 | orange: the second group or primitive; the term under discussion |
| `muted` | 5A6170 | level labels, tags, axis labels, burnt or residual quantities |
| `tint` | EEF2F7 | cards and chips |

Never use red/green as the only contrast; a label always accompanies colour. [Li, beamer-skill]

**Type and layout.** 16:9 at 10 pt (the page is 160 × 90 mm); static OpenType fonts (Source Sans Pro, else Fira Sans) with Latin Modern Math scaled to the text; frame titles `\Large`, body `\normalsize`, secondary `\small`, labels `\scriptsize`; never `\tiny`, never below 7 pt. About 70 mm of height below a one-line title, 65 mm below a two-line one. One dominant message per frame; if content does not fit, redesign or split, never shrink. [Li, beamer-skill]

**Components:** `\df`, `\mA`, `\mB`, `\lvl`; `\setupline` and `\chip`; `mgrid`/`mcard` model cards; `chains` with `\chainrow`, `\cstep`, `\cres`; `result` (formal statements) with `\gloss`; `\eqbox` and `\ub`; `panel`; `\pill`, `\openq`, `\callout`, `\takeaway`; `\secrow` and `\keyrow` for tables. Signatures, width budgets and examples: `references/beamer-craft.md`.

**Choosing the visual:** chains for mechanisms (template frames 3 and 10); a strand table for the literature (frame 4); a loop with an absorbing state (frame 5); a probability tree (frame 6); payoff lines with a computed crossing (frame 7); two parallel panels (frame 8); stacked bars with a staged table (frame 9). The full table is in `references/method.md`.

**Figures.** Rebuild theory figures in TikZ; never paste them from the paper. Compute every point that must sit on a curve with `\pgfmathsetmacro`; never let labels overlap; label axes directly and say what each variable is; no legends. A data figure is redrawn from the data or, with the user's agreement, cropped from the page with its source. Never paste tables. [Thomson, Jackson, beamer-skill] Patterns: `references/tikz-and-troubleshooting.md`.

---

## 11. Building the deck

### 11.1 Frame conventions
One frame per slide after a banner comment `% ============ N NAME ============`; the frame title is the action title; every frame except the title ends with `\note{…}` whose paragraphs end with `\par` and whose last paragraph is `SRC: …`; linked frames carry `[label=name]`.

### 11.2 Overlays
Build busy frames in reading order with `\uncover<n->{…}` / `\visible<n->{…}`, or `\begin{scope}[visible on=<n->]` in TikZ: they keep the hidden content's space, so nothing jumps. Never `\only` for content of different heights. List the click order in the notes. (beamer-skill bans overlays in favour of duplicated frames; duplicated frames drift apart when one copy is edited, so this skill keeps one source.)

### 11.3 Boxes, columns, tables, backup frames [beamer-skill]
At most two coloured boxes per frame; box interiors hold one display equation or two or three short lines; columns `[c]` or `[T]`, never nested; `booktabs` tables of at most 6–7 columns and 8–10 rows; backup frames after `\appendix` for likely questions, each linked back to its frame. Details: `references/beamer-craft.md`.

### 11.4 Build and fix
1. Copy the template to `talk.tex`, keep the preamble, replace the sample frames.
2. **Build in batches of 5–8 frames** with `python3 build.py talk.tex`. It runs latexmk (XeLaTeX until references settle) and prints ERROR (every LaTeX error, with frame and title), WARN (an overfull box over 1 pt, a frame too tall, a missing glyph, undefined references, more than two boxes or display equations, `\tiny`, missing notes or SRC) and CHECK (`\only`, `\resizebox`, `\qquad` or negative `\vspace` inside a box).
3. Fix every ERROR and WARN before the next batch. If a formula still fails after two rounds, simplify it. [Auto-Slides]
4. When complete: `python3 build.py talk.tex --minutes 45`, and `--handout --notes` for the other PDFs.

---

## 12. Quality control

### 12.1 Rendering audit
Run `python3 inspect_pdf.py talk.pdf --tex talk.tex`. It writes `shots/p-NNN.png` and `shots/contact.png` and flags with `<--`: content past the page edge or into the footline (beamer is often silent about tall frames), content at the right edge, text below 7 pt, overlapping text, and a frame's last page filling under 60% of the height below the title. Then **open and look at every page**: labels clear of curves, stacked fractions clear of neighbouring rows, branches aligned, no crowded side, overlay steps as the notes say. Re-render after each fix (`--pages 7-9`). A clean compile is not a good slide.

### 12.2 Checklist
```
ECONOMICS  □ primitives match the paper  □ every result at its true scope (existence, weak/strict, selection)
           □ direct effects separated from equilibrium effects  □ welfare claims say whose and which measure
           □ extensions labelled as open questions  □ each assumption tied to the mechanism it supports
MATHS      □ a mode per result, with a reason  □ one mode per frame or a visible switch
           □ notation dictionary respected  □ every number in the paper or example_check.py
           □ thresholds and probabilities re-derived  □ labels and kinds match the paper  □ boxes match statements.json
           □ proofs: architecture on the frame, details in backup  □ points on TikZ curves computed
NARRATIVE  □ ghost-deck test  □ problem, why care, what we learn in the first minutes  □ model before the first result
           □ example before the results that use it  □ one purpose per frame  □ main frames ≤ minutes / 2
           □ [CUT IF LATE] on 2-3 frames  □ coverage: no MISS, cuts on CUT: lines  □ the user's requests all handled
LITERATURE □ strands and closest work as the paper has them  □ no relation stronger than the paper's
           □ cited works described in the paper's words  □ no priority claim the paper does not make
VISUAL     □ one dominant message per frame  □ colour roles fixed  □ nothing below 7 pt  □ ≤ 2 boxes, ≤ 2 display equations
WORDING    □ titles result-driven, ≤ 2 lines  □ one spelling convention  □ no hedges, no signposting  □ reads aloud well
RENDERING  □ build.py clean  □ inspect_pdf.py clean  □ every page viewed  □ overlays, links and notes work
```

### 12.3 Fidelity verification
1. `python3 paper_tools.py check talk.tex paper/ [--map notation_map.json] [--spelling british|american]`. **WARN** (fix): a label the paper lacks; an anchor on the wrong page; a number neither in the paper nor from a named script; a citation missing from the references; a literature claim stronger than the paper's (§4.4); a hedge word; the wrong spelling convention; missing notes or SRC; a result box with no transcription, or that rewords it or changes its maths or scope words (almost surely, there exist, weakly, if and only if, unique…). **CHECK** (confirm on the page image): a strong qualifier absent from the anchored pages, a priority claim, a "can/may" claim, a description of a cited work the paper does not give.
2. Compare each transcription in `statements.json` with its page image once, symbol by symbol: `check` trusts the transcriptions.
3. Run `paper_tools.py coverage talk.tex paper/` and resolve every MISS (§4.5).
4. **Independent pass** for high-stakes talks or a "final check": a fresh agent gets the PDF, the page images, `statements.json`, `fidelity_report.md` and `literature_report.md`, and checks each transcription, anchor, number, box and literature line. Without an agent tool, repeat the visual pass item by item.
5. **Comparing two versions:** ask the judge twice with the order swapped, on a five-point scale; count a win only when both orders agree; judge accuracy (with the paper in the prompt), density and flow separately. One-order verdicts from LLM judges are unreliable. [Auto-Slides]
6. Repeat until there is no WARN or MISS; report what was verified and any errors found in the paper.

---

## 13. Humanise the slide language (last pass before delivery)

Run this after §12, on a deck with no WARN, so a language edit is the only change being checked. [humanizer]
1. **Freeze:** `cp talk.tex talk.prehuman.tex`.
2. **Read the deck's language as a whole:** `python3 paper_tools.py prose talk.tex --out paper/prose.md` lists the title page, every frame's words and notes, with result boxes, the paper's title, SRC and CUT lines marked protected.
3. **Load the humanizer skill** with the Skill tool and apply it in its "edit one or more files" mode to `talk.tex`, prose only. Writer: the presenter; readers: economists in a seminar; frames are compact by design (labels, fragments, one-line titles), notes are speakable sentences.
4. **It may change** titles, body text, chain and panel wording, table stage rows, the pitch sentence and the notes. **It never changes** result boxes; the paper's title, authors and institutions; maths, numbers, labels, citations, SRC and CUT lines; precision words (can, may, weakly, there exist, almost surely); the deck's fixed terms and colour macros; the spelling convention; any LaTeX command, label or overlay spec.
5. **Verify:** `python3 paper_tools.py protect talk.prehuman.tex talk.tex`. Restore every WARN from the frozen copy; keep a CHECK (negation, quantifier or colour change) only if the meaning held.
6. **Rebuild and look again:** `build.py`, `inspect_pdf.py` on the changed frames, then `check` and `coverage`. Report how many frames changed.

Without the humanizer skill, apply the fallback list in `references/humanize-slides.md`, with the same protections and the same `protect` check.

---

## 14. Working with the user, round by round

- **"Critique" or "evaluate first":** an honest assessment with specific weaknesses and concrete fixes, proposed before building; no praise by default.
- **"Refine" or "do not redesign":** change only what was asked.
- **A brief that conflicts with the paper:** build the faithful version and say in one line what changed and why (a request for "certification always helps" becomes "cheaper certification weakly helps once every good car is certified").
- **Ambiguous instructions:** take the most plausible reading, do it, and say which reading you took.
- **Check the user's proposed wording or maths against the paper before applying it;** answer the question first, then apply the faithful version or offer two options.
- **When an explanation does not land,** change the approach, not the wording: lead with a small numeric example.
- **The user edited `talk.tex` themselves:** their file is the new base. Run `python3 paper_tools.py changes talk.vN.tex talk.tex` against the last version you sent, list what they changed in one line each, and never revert it. Rebuild and run the checks; if an edit breaks fidelity (a dropped "weakly", a stronger literature claim), say so and propose the fix instead of applying it silently. Frames they added without notes get notes only if they want them.
- **"Use the empty space":** enlarge figures and boxes, widen chains, re-render; never just add text.
- **"Is this version better?":** the order-swapped comparison (§12.3).
- **After every round:** rebuild, re-render the affected pages, view them, run the checker, send the new PDF, and reply in a few lines (what changed, any deviation from the brief, frame count and minutes). A wording round ends with the §13 protect check.

---

## 15. Delivery and presenter package

- **Send `talk.pdf`** (to view), **`talk.tex`** (the deck's only source, to keep and edit by hand) and **`latexmkrc`** after each round; add `talk-handout.pdf` and `talk-notes.pdf` when asked. `talk.tex` is self-contained (every figure is TikZ, the components are defined with usage in its preamble) and needs XeLaTeX, not pdfLaTeX.
- **Tell the user how to edit it,** in three lines the first time: compile with `latexmk talk.tex` (the `latexmkrc` selects XeLaTeX) or upload both files to Overleaf; each frame follows a `% ==== N NAME ====` banner and keeps its speaker notes in `\note{}`; send the edited file back and the next round starts from it (§14). `talk-notes.pdf` works with a presenter console such as pdfpc.
- **Speaker notes on every frame:** the opening sentence (from the Say column); how to read the exhibit aloud; intuition and likely questions; the transition; a cumulative time cue; `[CUT IF LATE]` where it applies; the SRC line last.
- **Presenter package (in the reply, briefly):** the time map and frame count; the cut list; the fidelity summary and points for the authors; likely questions (assumptions relaxed, uniqueness and selection, timing, more agents or types, novelty against the closest paper, welfare), each answered in the notes or a backup frame.
- **Handling questions:** answer clarification questions at once; questions on basic assumptions are often best near the end, when their implications are clear; do not let "why didn't you do X instead" crowd out what the paper did; leave time for discussion. A question you expect from everyone may belong in the main deck. [Jackson]
- **Rehearsal advice, if asked:** rehearse aloud and timed, and cut until there is time left for questions; when someone is confused, look for a misread definition first. [Li, CSWEP, Thomson]
