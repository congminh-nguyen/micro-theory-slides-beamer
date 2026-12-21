# Method in detail

Long-form guidance behind SKILL.md §§4–9, including numbers versus notation and the literature slide. Examples use the template's textbook case: a market for used cars with hidden quality (Akerlof, 1970) and optional certification at a cost. Take the principles, not the example.

## Narrative devices (SKILL.md §4.1)
- **Pose the puzzle as a question** at the end of the setup ("Can good cars go unsold when every trade would create value?"), then answer it over the following frames.
- **Mystery order:** establish the environment → create the puzzle → show why it occurs → resolve it. When the paper has a positive and a negative result, the positive one usually comes first, then the surprise, the diagnosis and the fix.
- **Introduce the outcome concept before the puzzle that refers to it.** "Can the market lose good cars?" needs "withdrawn" and "traded" defined first.
- **Frame the baseline as a benchmark, not a danger.** Say in its title how the baseline behaves, so the change the paper studies is the punchline.
- **One running example, one parameter set.** Switching setups to get a nicer number on one frame makes the audience ask why the numbers differ. If the example cannot show an effect, use a plainly labelled illustrative value and say so in the notes.
- **Each frame has one job.** Two frames explaining the same thing: merge or cut. One frame carrying setup, decision and result: split.
- **The question slide** carries the overarching question, each mechanism with its verdict, and the deck's synthesis sentence (`\takeaway`). The conclusion can then stay free of a closing sentence, or carry it instead; not both.

## Titles: topic label versus action title (SKILL.md §4.3)

| Topic label | Action title |
|---|---|
| Model | Owners know their car's quality, buyers do not, and an uncertified car sells at the average value on offer |
| Equilibrium | Owners withdraw good cars when the price reflects the average car on offer |
| Theorem | Cheaper certification keeps every good car certified and wastes less |
| Example | The cars on offer are worse than the cars on the road |
| Welfare | Costly certification at k = 3 creates no new trade and burns part of the surplus |

## The running example (SKILL.md §6.2)
- **From the paper's proofs.** The proof of an existence result is usually a two-type or two-firm construction; using it makes every number the paper's.
- **Concrete, nameable features.** Map abstract primitives onto features with names ("keen owner", "ready owner", "lemon"), keep the names identical on every frame.
- **Simple numbers that survive the operations.** Values 10 and 4 for buyers, 8, 5 and 2 for owners, equal shares: the pooled price, the posterior and the surplus all come out as small fractions.
- **What is fixed versus what is redrawn.** When a model mixes fixed primitives with repeated draws, a small grid (rows "fixed" / "redrawn", one column per primitive) prevents a common misreading.
- **What is private and what is observed.** Label private values as private; label posted prices as seen by all.
- **Keep the model's technical conditions.** Do not set a probability to 0 or 1 to simplify when the model requires interior values; write ≈ instead. Assumptions the example quietly violates go in the notes for Q&A.
- **A control case** isolates the mechanism: the same setup with one feature switched, shown as a small comparison table.
- **Simulations** run in `example_check.py` with a fixed seed; the printed shares are hard-coded into the figure.
- **New definitions** get a case that satisfies them and a near miss. [Thomson]

## Numbers or notation (SKILL.md §6.1)

The same result can be told in the example's numbers or in the model's symbols. Choose per result, and write the reason down: the choice is about what the audience needs to see, not about taste.

| The result or the room | Tell it in | Why |
|---|---|---|
| Existence, "can", "there exist" | Numbers (the paper's construction) | The example is the proof; general symbols hide that one case suffices |
| A sign or a surprise (posterior below prior, a price that falls) | Numbers | One computed case makes the direction undeniable |
| Opposing effects whose net matters | Numbers, then the general condition | Magnitudes show which effect wins and when it could flip |
| A characterisation (iff), "for every distribution", "any number of agents" | Notation | One number makes a general result look like a special case |
| A first-order condition, a decomposition, a sufficient statistic | Notation, terms labelled with `\ub` | The formula's structure is the economics |
| A new technique, or a proof whose architecture is the point | Notation | The steps are about general objects |
| Continuous types, interior conditions, many dimensions | Notation | No small example respects the model |
| The easy example is a knife-edge (a term vanishes, symmetry) | Notation, or a less convenient example | The convenient case hides the effect |
| A mixed room, a main result | Both: notation in the box, numbers for the mechanism | The box keeps the scope; the numbers carry the intuition |

**A notation frame** still reads every formula in words and defines every symbol on the frame; it returns to the example in one labelled line at most. This frame tells Theorem 2 in notation (it builds clean with the template's preamble):

```latex
\begin{frame}{\mA{Cheaper certification} keeps every good car certified and wastes less}
\setupline{In general: buyers pay $v_G$ for a certified car; owner $i$ of a good car values it at $u_i$}
\eqbox{\ub{v_G - k}{certify and sell} \;\ge\; \ub{\max\{u_i,\ p_U\}}{keep, or sell uncertified}
  \quad\text{for every owner } i}
Lowering $k$ keeps the inequality, so the same cars trade, and total surplus
\eqbox{W(k) = \ub{G}{gains from trade} - \ub{\mu_G\, k}{certification costs}}
rises as $k$ falls, with the share of good cars $\mu_G$ held fixed.
\callout[A]{In the example: $v_G = 10$, the keenest owner's $u_i = 8$, so every good car is certified for $k \le 2$.}
\note{%
Notation mode: the condition and the welfare formula are the story; one line returns to the example.\par
SRC: Thm 2 p.2; proof of Thm 2 p.2; example\_check.py}
\end{frame}
```

**A numbers frame** says in its setup line which parameters it uses and, when the result is general, that the numbers illustrate it (template frame 7 shows the same theorem with the example's numbers and a plot). Never write a formula that mixes the two, such as "$p_U = \Pr(G\mid U)\cdot 10 + \dots$", unless the paper's model itself fixes those values.

## The literature slide (SKILL.md §4.4)

Build the positioning ledger from `summary.md` ("How the paper positions itself") and the pages it cites. For the example paper:

| Work | Strand | Relation in the paper | What the paper says it shows | Page |
|---|---|---|---|---|
| Akerlof (1970) | Adverse selection | builds on (we follow his model) | good cars can leave a market priced at the average car on offer | 1 |
| Viscusi (1978) | Adverse selection | closest; contrasts (welfare, not trade) | with costly certification, owners of the highest-quality cars certify | 1 |
| Spence (1973) | Signals and certifiers | similar, contrasts (a certificate reveals quality directly) | costly signals separate types | 1 |
| Lizzeri (1999) | Signals and certifiers | complements | a certifier chooses its fee and what to disclose | 1 |

Template frame 4 lays this out as a strand table: strand, prior work (one line per work, in the paper's words), what this paper adds (the paper's own contrast sentence). Typical failures the checker catches: "We extend Lizzeri (1999)" when the paper only complements it; "the first study of…" when the paper claims no priority; the closest work left off; a cited result described from memory in words the paper never uses.

## Showing a calculation (SKILL.md §6, §7.2)
- **Bayes updates:** a fraction with every term labelled underneath (`\underset{\text{prior}}{…}`), equal to the result in the relevant colour; below it, a short chain: observed → posterior (with "below the prior" where true) → the decision quantity → the outcome as a `\pill`.
- **Thresholds: one representation across the deck.** Derive the condition once ("a keen owner certifies iff 10 − k ≥ 8, i.e. k ≤ 2"), then quote only the number. A plot of the two payoffs against the lever, with the crossing computed, carries a comparative static better than prose.
- **Welfare:** a table staged as three questions with section rows (`\secrow`): which trades happen; how much surplus is created; who gets it. Put each row's formula in its label. Beside it, stacked bars by group, with any resources burnt shown in grey; the chart shows the result and the table the derivation, and neither repeats the other.
- **Report per-agent or per-unit quantities and say so once.**

## Notation (SKILL.md §7.5)
- At most about seven base symbols in the main deck, each used at least three times; otherwise use words. [Li]
- Define every symbol on the frame where it first appears; write names in full.
- **Condition on objects that stay fixed when the lever moves.** A comparative static in a cost must hold the type distribution fixed, not quantities that change with the cost.
- Symbols must be distinguishable by ear (never a, A and 𝒜 together); re-gloss a symbol after a gap. [Li]
- Guessable symbols (i for agents, p for prices, ε only for small quantities); subscripts as subscripts; hats for beliefs; primes for the changed market (M′, k′). [Thomson]
- Display maths for anything with fractions or more than three symbols.

## Assumptions and extensions (SKILL.md §8)
- **Each important assumption in the notes:** what it rules out → which mechanism it affects → which result could change. Example: accurate certification rules out noisy certificates; it affects separation; Theorem 2 can fail with noise.
- **A separate assumptions table** (long seminars only): assumption, where it is used, what fails without it; ordered from most to least plausible; mnemonic names. [Thomson]
- **Before presenting an extension,** write down what changes, whether it removes the mechanism or only weakens it, what extra conditions it needs, and what stays open.
- **A good open question is well posed:** its lever is a real choice variable, it is genuinely open (not answered elsewhere in the paper), and the objects it conditions on stay fixed as the lever moves. When the user rejects a draft, offer three or four candidates rather than rewording one.

## The conclusion slide (SKILL.md §8)
One frame built from the deck's own visual elements:
1. a plain title ("Conclusion") or a two-sided headline;
2. the mechanism chains again, compressed, starting at the first intermediate step, with result tags inside the result boxes; a claim that comes only from a proof says so in the notes;
3. "The results rest on": the two or three assumptions that matter, as chips with titles only;
4. one open question, visibly separate from results.

Never: commentary about the deck, a list of theorem numbers, a summary that repeats the title, "Thank you" or "Questions?".

## Choosing the visual (SKILL.md §10)

| Content | Visual |
|---|---|
| Sequential timing or a protocol | Storyboard strip: numbered panels with the protagonist |
| A feedback loop or an unravelling | Loop diagram with an absorbing state in navy (template frame 5) |
| A decision rule | Choice tree with the rule's thresholds |
| A probabilistic event | Probability tree with branch probabilities (template frame 6) |
| A comparative static in a cost or parameter | Payoff lines against the lever, with the crossing computed (template frame 7) |
| Prior work and this paper's place | Strand table: prior work, what this paper adds (template frame 4) |
| Two regimes side by side | Two parallel panels (template frame 8) |
| A mechanism | `chains` rows (template frames 3 and 10) |
| Welfare decomposition | Stacked bars + staged table (template frame 9) |
| A threshold that depends on two variables | Region plot with the boundary line |
| An equilibrium condition | `\eqbox`, with the intuition beside it |
| Allocations, contracts | Edgeworth box, type–payment plot, game tree [Thomson] |
| Many logical conditions | Venn diagram [Thomson] |
| Data (applied micro) | One chart per message; only results the room can digest [Jackson] |

Never decorative icons, stock images, gradients or accent stripes.
