# TikZ patterns and troubleshooting

Every pattern below compiles with the template's preamble (styles `fig`, `box`, `key`, `lemon`, `ok`, `absorb`, `lab`, `arr`) and passes `inspect_pdf.py`. Copy one, then adapt labels, scale and colours to the deck's roles (SKILL.md §10). Several rules adapt Noi1r/beamer-skill (MIT License; see `NOTICE.md`).

## Rules that apply to every figure
- **Points on curves are computed,** never typed: `\pgfmathsetmacro` from the same function or data that draws the curve. That covers marked points, intersections and the ends of guide lines. For two curves, solve the intersection on paper first, then encode the exact formula.
- **Labels never overlap** lines, dots or other labels; keep at least 0.2 units clear; stagger labels at the same height; label curves directly, never with a legend.
- **Size budget:** about 70 mm of height below a one-line title, 65 mm below a two-line one. Text above a figure uses about 5 mm per line and 12–15 mm per display equation; choose `x=`/`y=` units so the drawing fits at final size.
- **Fonts:** node text `\small`, labels `\scriptsize` (the `lab` style), never smaller.
- **Semantics:** solid = what happens; dashed = a threshold or the counterfactual; navy fill = absorbing or withdrawn; the mechanism colours only on the mechanism.
- **Overlays inside a picture:** `\begin{scope}[visible on=<2->] … \end{scope}` keeps the space of hidden parts.
- **Trees:** never `every node/.style`; it also styles the edge labels. Give each node its style.

## Loop with an absorbing state (template frame 4)
```latex
\begin{tikzpicture}[fig,node distance=7mm and 9mm]
  \node[box] (pool) {Cars offered};
  \node[box,right=of pool] (price) {Price $=$ average\\[-1pt]value on offer};
  \node[box,right=of price] (dec) {Owner sells?\\[-1pt]$p\ge v_s$};
  \node[ok,above right=1mm and 12mm of dec] (sold) {Offered\\[-1pt]at $p$};
  \node[absorb,below right=1mm and 12mm of dec] (kept) {Withdrawn:\\[-1pt]never traded};
  \draw[arr] (pool) -- (price);
  \draw[arr] (price) -- (dec);
  \draw[arr] (dec.east) -- node[lab,above,sloped] {yes} (sold.west);
  \draw[arr] (dec.east) -- node[lab,below,sloped] {no} (kept.west);
  \draw[arr] (sold.north) -- ++(0,4mm) -| (pool.north);
\end{tikzpicture}
```

## Probability tree with explicit coordinates (template frame 5)
```latex
\begin{tikzpicture}[fig,x=8.2mm,y=10mm]
  \node[box] (root) at (0,0) {Car};
  \node[ok] (good) at (2.3,0.9) {good};
  \node[lemon] (bad) at (2.3,-0.9) {bad};
  \node[absorb] (keen) at (4.6,1.45) {kept};
  \node[ok] (ready) at (4.6,0.35) {offered};
  \node[lemon] (boff) at (4.6,-0.9) {offered};
  \draw[arr] (root) -- node[lab,above left=-1pt] {$\tfrac12$} (good);
  \draw[arr] (root) -- node[lab,below left=-1pt] {$\tfrac12$} (bad);
  \draw[arr] (good) -- node[lab,above left=-1pt] {keen $\tfrac12$} (keen);
  \draw[arr] (good) -- node[lab,below left=-1pt] {$\tfrac12$} (ready);
  \draw[arr] (bad) -- node[lab,above] {1} (boff);
\end{tikzpicture}
```

## Payoff lines with a computed crossing (template frame 6)
```latex
\begin{tikzpicture}[fig,x=24mm,y=4.6mm]
  \draw[->,muted] (0,4) -- (4.3,4) node[lab,below left] {certification cost $k$};
  \draw[->,muted] (0,4) -- (0,10.6) node[lab,above] {owner's payoff};
  \fill[mechA!10] (0,4) rectangle (2,10.4);
  \node[lab,text=mechA,align=center] at (1,5) {every good car\\certified};
  \draw[thick,defc] (0,10) -- (4,6) node[lab,right,text=defc] {certify and sell: $10-k$};
  \draw[dashed,navy] (0,8) -- (4,8) node[lab,right,text=navy] {keen owner keeps: $8$};
  % the crossing is computed from the two lines, never typed (10 - k = 8)
  \pgfmathsetmacro{\ks}{10-8}
  \fill[navy] (\ks,8) circle (1.6pt) node[lab,above right,text=navy] {$k^*=2$};
  \pgfmathsetmacro{\kM}{1.5}\pgfmathsetmacro{\kN}{1}
  \fill[mechA] (\kM,10-\kM) circle (1.5pt) node[lab,above right,text=mechA] {$M$};
  \fill[mechA] (\kN,10-\kN) circle (1.5pt) node[lab,above right,text=mechA] {$M'$};
\end{tikzpicture}
```

## Stacked bars with values from the example (template frame 8)
```latex
\begin{tikzpicture}[fig,y=16mm]
  \pgfmathsetmacro{\gN}{0.25}\pgfmathsetmacro{\bN}{2}       % without certification (example_check.py)
  \pgfmathsetmacro{\gC}{0.5}\pgfmathsetmacro{\bC}{1}\pgfmathsetmacro{\cC}{0.75}   % with k = 3
  \draw[muted] (-0.2,0) -- (3.0,0);
  \fill[hlc] (0,0) rectangle (1,\bN);
  \fill[defc] (0,\bN) rectangle (1,\bN+\gN);
  \fill[hlc] (1.6,0) rectangle (2.6,\bC);
  \fill[defc] (1.6,\bC) rectangle (2.6,\bC+\gC);
  \fill[muted!35] (1.6,\bC+\gC) rectangle (2.6,\bC+\gC+\cC);
  \node[lab,above] at (0.5,\bN+\gN) {total $\tfrac94$};
  \node[lab,above] at (2.1,\bC+\gC+\cC) {gross $\tfrac94$};
  \draw[muted] (2.6,\bC+\gC) -- (2.75,\bC+\gC) node[lab,right] {net $\tfrac32$};
  \node[font=\scriptsize,text=white] at (0.5,\bN/2) {bad};
  \node[font=\scriptsize,text=white] at (2.1,\bC/2) {bad};
  \node[font=\scriptsize] at (2.1,\bC+\gC+\cC/2) {burnt};
  \node[lab,below] at (0.5,0) {without};
  \node[lab,below] at (2.1,0) {$k=3$};
\end{tikzpicture}
```


## Two curves and their computed intersection
```latex
\begin{tikzpicture}[fig,x=12mm,y=10mm]
  \draw[->,muted] (0,0) -- (5.6,0) node[lab,below left] {price $p$};
  \draw[->,muted] (0,0) -- (0,3.6) node[lab,above] {quantity};
  \draw[thick,defc] plot[domain=0.4:5.2,samples=40] (\x,{3.2-0.5*\x}) node[lab,right,text=defc] {demand};
  \draw[thick,mechB] plot[domain=0.4:5.2,samples=40] (\x,{0.2+0.4*\x}) node[lab,right,text=mechB] {supply};
  % 3.2 - 0.5p = 0.2 + 0.4p  =>  p* = 3/0.9
  \pgfmathsetmacro{\ps}{3/0.9}\pgfmathsetmacro{\qs}{3.2-0.5*\ps}
  \draw[dashed,muted] (\ps,0) -- (\ps,\qs) -- (0,\qs);
  \fill[navy] (\ps,\qs) circle (1.8pt) node[lab,above right,text=navy] {equilibrium};
  \node[lab,below] at (\ps,0) {$p^*$};
\end{tikzpicture}
```

## Region plot: when certification pays
An owner with value $v$ certifies a good car iff $10-k\ge v$; the boundary is the line $k=10-v$.
```latex
\begin{tikzpicture}[fig,x=11mm,y=9mm]
  \draw[->,muted] (0,0) -- (10.6,0) node[lab,below left] {owner's value $v$};
  \draw[->,muted] (0,0) -- (0,5.4) node[lab,above] {certification cost $k$};
  \fill[mechA!12] (5,0) -- (5,5) -- (10,0) -- cycle;
  \draw[thick,navy] (5,5) -- (10,0) node[lab,above right,text=navy] {$k=10-v$};
  \node[lab,text=mechA] at (7.2,1.2) {certifies};
  \node[lab] at (8.6,3.6) {keeps or sells uncertified};
  \foreach \v/\name in {5/ready,8/keen} {
    \pgfmathsetmacro{\kb}{10-\v}
    \draw[line width=2pt,mechA] (\v,0) -- (\v,\kb);
    \node[lab,below] at (\v,0) {\name};
  }
\end{tikzpicture}
```

## Storyboard strip: a protocol in numbered panels
```latex
\begin{tikzpicture}[fig]
  \foreach \i/\t [count=\k] in {1/The owner learns the car's quality, 2/She decides whether to certify, 3/She offers the car, 4/Buyers bid; the car trades or not} {
    \node[box,minimum width=31mm,minimum height=12mm,text width=28mm] (p\k) at (\k*35mm,0) {\t};
    \node[lab,above=1pt of p\k.north west,anchor=south west] {\i};
  }
  \foreach \a/\b in {1/2,2/3,3/4} \draw[arr] (p\a) -- (p\b);
\end{tikzpicture}
```

## Review loop for a figure with five or more nodes or any curve [beamer-skill]
1. Trace every coordinate: where does each node, label and endpoint land?
2. List problems as critical (overlap, a point off its curve, a wrong sign or ordering), major (cramped spacing, unreadable label) or minor.
3. Fix critical and major ones, rebuild, render the page (`inspect_pdf.py --pages N --dpi 150`) and look.
4. Stop when none remain, or after three rounds; then report what is left.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Misplaced \noalign` in a table | `\rowcolor` (or `\keyrow`) not first in its row, or wrapped in a macro with an optional argument | put `\keyrow{B}` first in the row; never give such a macro an optional argument |
| `Undefined control sequence` | a package or macro is missing | `build.py` names the frame; add the package to the preamble or define the macro |
| xdvipdfmx error, "file may not be valid" | a variable font (`…[wght].ttf`) | use a static OpenType font (the template's fallback chain does) |
| `Font "X" cannot be found` | the font is not installed for XeLaTeX | `fc-list | grep -i name`; the template falls back to the next font |
| Missing glyph warning | the text font lacks a character (½, ′, ⟡) | write it in maths or as a LaTeX command |
| Overfull hbox on a frame | an equation, table, chain row or picture is wider than its column | widen the column, break the equation at `=` or `+` with `aligned`, introduce an intermediate symbol, shorten labels; `\resizebox` last |
| Overfull vbox, or `inspect_pdf.py` says the footline is reached | the frame is too tall; beamer may say nothing | cut text, move an item to the notes, split the frame; reduce spacing before reducing size; `\small` on one element at most, never `\tiny` |
| A box looks fine in source but spills | box interiors are narrower and add height | one display equation or two short lines per box; no `\qquad`, no negative `\vspace` inside |
| Hyphenated words in chain boxes, or boxes very tall | step width too small for the text | widen the steps (check the width budget in `beamer-craft.md`) or shorten the text |
| Stacked fractions touch neighbouring rows | default row height | `\renewcommand{\arraystretch}{1.3}` before the tabular |
| An inline formula breaks across lines | TeX may break after a relation | rephrase, or `\mbox{$…$}` |
| Edge labels drawn as boxes in a tree | `every node/.style` styles the edge labels too | style each node explicitly (pattern above) |
| A `[fragile]` frame fails with "File ended while scanning" | `\end{frame}` is not alone on its line | put `\end{frame}` on its own line |
| Content jumps between overlay steps | `\only` with content of different heights | `\uncover`/`\visible`, or `visible on=<n->` in TikZ |
| Handout shows overlapping alternatives | `\only<2>{A}\only<3>{B}` both appear in handout mode | replace by one version, or add `| handout:0` to one of them |
| `Label(s) may have changed` after the build | references not settled | rebuild; latexmk normally reruns until settled |
