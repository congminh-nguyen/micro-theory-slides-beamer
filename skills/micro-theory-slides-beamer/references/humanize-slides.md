# The humanizer pass on slides (SKILL.md §13)

The humanizer skill is written for prose. Slides are a special genre: compact labels, one-line titles and speakable notes. This file says how its patterns apply to a theory talk, what to leave alone, and what to do when the humanizer skill is not installed.

## Who writes, who reads
- **Writer:** the presenter, in their own register. If the user has given a writing sample or edited earlier drafts, match it.
- **Reader:** economists in a seminar room, listening while they read. Frame text is glanced at; notes are spoken.
- **Register:** plain and technical. No enthusiasm the paper does not have, no drama, no selling. [Thomson, Li]

## What a slide is allowed to be
- **Labels and fragments are right on a frame:** "Setup", "Open question", "Withdrawn: never traded". Do not expand them into sentences.
- **Result titles are full sentences;** model and example titles may be short topic titles (SKILL.md §4.3). Keep that split.
- **Repeating the deck's terms is deliberate.** "Certify" stays "certify" on every frame; never vary it to "verify" or "accredit" for style.
- **Notes are speakable sentences,** with the click order and the SRC line kept exactly.

## Tells that show up in slide decks, with fixes

| Tell | Before | After |
|---|---|---|
| Staged run-up in notes | "Here's the key insight. This is where it all comes together: buyers infer quality from who sells." | "Buyers infer quality from who sells." |
| "Not X but Y" when nobody said X | Title: "Not just a cost, but a signal: rethinking certification" | "\mB{Costly certification} can burn more surplus than it creates" |
| One-line moral after an exhibit | Under the welfare table: "That's the real price of transparency." | (cut: the title already states the result) |
| Stock profundity | "At its core, this is about who bears the cost of information." | "Owners of bad cars bear most of the cost." |
| Inflated significance | "A striking and pivotal result for market design" | state the result, at its scope |
| Inflated words | "Crucially, buyers interpret the absence of a certificate as a robust negative signal" | "Buyers read a missing certificate as bad news" |
| Forced triad | "Trade, surplus and welfare all shift in meaningful ways" | name what changes and in which direction, or keep only the items that are true and distinct |
| Dash chains | "Prices fall — lemons sell — good cars vanish" | "The price falls, so only lemons sell and good cars can drop out" (the scope word *can* stays) |
| Writing about the deck | "This slide shows the welfare decomposition." | (cut) |
| Subtitle repeating the title | Title "Cheaper certification helps"; subtitle "Lower costs are beneficial" | (cut the subtitle, or give the condition the title cannot hold) |
| Repeated moves across frames | Every title "X, but Y"; every note opening "Now we turn to…" | vary the structure where the content differs; let the transition sentence carry the turn |
| Assistant residue in notes | "Great question to anticipate! Let me know if you want more detail." | (cut) |
| Bold as decoration | Five bold phrases in one panel | bold only the new term (`\df`) and the mechanism words (`\mA`, `\mB`) |

## Never "humanise" these
- Result boxes: they carry the paper's statement under its number (SKILL.md §7.4).
- Precision words: *can*, *may*, *weakly*, *strictly*, *there exist*, *almost surely*, *for given beliefs and prices*, and equilibrium-selection phrases. "Total surplus can fall" must not become "total surplus falls"; "weakly higher" must not become "higher". `paper_tools.py protect` flags any change to these.
- Numbers, maths, labels and tags ("Thm 2", "Prop 3 (existence)"), citations, SRC and CUT lines, `[CUT IF LATE]`.
- The paper's title, authors and institutions on the title page.
- The spelling convention, colour macros around mechanism words, LaTeX commands, labels and overlay specs.
- A hedge that marks real uncertainty about an interpretation ("our reading of the proof is…"). Hedges that hide a gap ("clearly", "obviously") are already banned by SKILL.md §9.

## Fallback when the humanizer skill is not installed
Read `paper/prose.md` once from start to end, then edit `talk.tex` frame by frame, looking for:
1. sentences that announce the next sentence instead of saying it;
2. contrasts with a position nobody holds;
3. a closing line that restates the exhibit or draws a moral;
4. phrases that sound deep but say nothing checkable;
5. lists padded to three items;
6. the same sentence shape or opening on frame after frame;
7. dashes joining clauses where a word would show the relation;
8. stacked qualifiers (collapse "could potentially" to "can", never to "does");
9. vague praise words, and "associated with" where the relation is known;
10. bold on every other phrase, headings repeated in the first line, notes about the deck itself, and assistant residue.

Leave anything that already reads like the presenter talking. Then run `paper_tools.py protect` exactly as SKILL.md §13 says.

*The pattern families follow the humanizer skill (github.com/blader/humanizer, MIT License), applied here to slides.*
