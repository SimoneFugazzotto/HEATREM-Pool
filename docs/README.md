# HEATREM — Theory and numerical methods

Living technical manual for the HEATREM Python model. Written in English, with executable identifiers following the same nomenclature; see [Code naming](CODE_NAMING.md).

**The reference circuit geometry is 15 m supply and 14 m return.** The stored numerical verification reports in [`verifica/`](../verifica/README.md) predate that input revision and have not been rerun for it. Numerical verification and experimental validation remain distinct.

**Find a symbol quickly:** [Symbols and equations — searchable index](SYMBOLS.md) (for example, search for `p_v,s` to find its definition and equation).

## Chapters

1. [Scope and notation](model/01-scope-and-symbols.md)
2. [Geometry and properties](model/02-geometry-and-properties.md)
3. [Circuit and wall](model/03-circuit-and-wall.md)
4. [External heat transfer and boiling](model/04-external-boiling.md)
5. [Pool](model/05-pool.md)
6. [Atmosphere](model/06-atmosphere.md)
7. [Numerical method](model/07-numerical-methods.md)
8. [Configuration and outputs](model/08-operation-and-verification.md)
9. [Bibliography](model/09-references.md)

Figures of an ordinary run: [docs/PLOTS.md](PLOTS.md).

## Open questions and review history

- **[Open questions and required verification](review/OPEN_QUESTIONS.md)** — unresolved scientific and technical items.
- [Acrobat review ledger](review/ACROBAT_2026-11-16.md) — disposition of the reviewer annotations on the first manual (16 November 2026), which was reviewed against commit [acf1aae](https://github.com/SimoneFugazzotto/HEATREM/commit/acf1aae895549e23aa45940bdefc35a955491808).
- [English translation report](review/ENGLISH_TRANSLATION.md) — translation of the source and its bitwise numerical equivalence check.

## Design notes (Italian)

These notes record how the model was developed. They describe intermediate stages and are not a second description of the current code; the manual chapters above take precedence.

- [Atmospheric exchange](design/SCAMBI_ATMOSFERICI.md) — written when the pool was still uniform; the stratified pool and the selectable evaporation laws came later.
- [Implemented stratified pool](design/STRATIFICAZIONE.md) — the vertical multinode model now in `pool.py`.
- Historical stratification studies, not implemented: [model selection](design/STRATIFICAZIONE_MODELLO_SCELTO.md), [initial proposal](design/STRATIFICAZIONE_PROPOSTA.md) and [hydraulic network](design/STRATIFICAZIONE_RETE_IDRAULICA.md).

## Repository maintenance

- [Working with Git on HEATREM](GUIDA_GIT.md)
