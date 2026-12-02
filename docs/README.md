# HEATREM — Theory and numerical methods

Living technical manual for the HEATREM Python model. Executable identifiers follow the manual's symbols, with unit suffixes (for example `T_s_C` for $T_s$ in °C).

**The reference circuit geometry is 15 m supply and 14 m return.** The stored numerical verification reports in [`verifica/`](../verifica/README.md) predate that input revision and have not been rerun for it. Numerical verification and experimental validation remain distinct.

## Chapters

1. [Scope and notation](model/01-scope-and-symbols.md)
2. [Geometry and properties](model/02-geometry-and-properties.md)
3. [Circuit and wall](model/03-circuit-and-wall.md)
4. [External heat transfer and boiling](model/04-external-boiling.md)
5. [Pool](model/05-pool.md)
6. [Atmosphere](model/06-atmosphere.md)
7. [Numerical method](model/07-numerical-methods.md)
8. [Configuration, outputs and verification](model/08-operation-and-verification.md)
9. [Bibliography](model/09-references.md)

The [Giardini Reali weather inputs and pilot runs](model/08-operation-and-verification.md#88-ambient-forcing-and-giardini-reali-pilot-runs) cover the normalized TMY, hourly pressure, radiation, rain collection and the saved verification cases.

## Also in this folder

- **[Open questions](OPEN_QUESTIONS.md)** — unresolved scientific and technical items, with the required actions.
- [Symbols and equations](SYMBOLS.md) — searchable index; for example, search for `p_v,s` to find its definition and equation.
- [`figures/`](figures/) — SVG schematics used in the manual and in the README.

Development notes written before this manual (in Italian), the review ledger of the first manual and the record of the Italian-to-English translation are kept in [`archivio/documenti_sviluppo/`](../archivio/documenti_sviluppo/README.md). They are not a description of the current code.
