# HEATREM — Theory and numerical methods

Living technical manual for the HEATREM Python model. Written in English, with executable identifiers following the same nomenclature; see [Code naming](CODE_NAMING.md).

The physical model was initially reviewed against commit [acf1aae](https://github.com/SimoneFugazzotto/HEATREM/commit/acf1aae895549e23aa45940bdefc35a955491808). **The reference circuit geometry is 15 m supply and 14 m return**; the numerical verification reports in the repository predate that input revision. The prior numerical verification reports have not yet been rerun for the updated inputs. Numerical verification and experimental validation remain distinct.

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

Reviewer annotations: [Acrobat review ledger](review/ACROBAT_2026-11-16.md).

**Outstanding scientific questions:** [Open questions and required verification](review/OPEN_QUESTIONS.md).
English-source translation and its numerical equivalence checks: [translation report](review/ENGLISH_TRANSLATION.md).

## Design notes and repository guide

- [Atmospheric exchange](design/SCAMBI_ATMOSFERICI.md)
- [Implemented stratified pool](design/STRATIFICAZIONE.md)
- Historical stratification studies [model selection](design/STRATIFICAZIONE_MODELLO_SCELTO.md), [initial proposal](design/STRATIFICAZIONE_PROPOSTA.md) and [hydraulic network](design/STRATIFICAZIONE_RETE_IDRAULICA.md)
- [Working with Git on HEATREM](GUIDA_GIT.md)
