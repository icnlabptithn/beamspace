# Validation V4.3

- Read source V4.2.1 code and actual uploaded scientific results; original files retained in historical_csv/ and evidence_v421/.
- CP7.1: 3200 original holdout cases; 86 exact ID/seed/geometry/eta matches; intersected compatible intervals. 2471/2473 joint closed, 2395 positive lower penalty, two open intervals. No fabricated solver output.
- CP7.2: seed-cluster bootstrap (1000 draws, rng 430); re-run after merge. Different RNG from V4.2.1 is intentional.
- CP7.4: alignment diagnostic computed from deterministic original channel generator, not new solver outputs. Conditional association only.
- CP7.7: two generated LaTeX tables and three generated PDF figures, six-page IEEEtran paper. pdflatex twice, no unresolved citations or overfull boxes reported. BibTeX unavailable; included BBL manually synchronized for one added verified source. Prior references inherited, metadata not independently reverified in this round.
- Unit tests: 100 PSD, 120 mixed real/complex cases and synthetic 1x1 reproduction, regression tests and CP7 large search mock oracle passed.
- Audit of original bundled pilot: 51 supports, 102 F/I pairs. Complete CP5/CP6 experiment DBs absent from NCS results, so full certificate audit remains required. Audit is numeric and does not replay the whole MILP tree.
- CP7.5: SciPy one-case smoke on all four methods; not final runtime data. Full timing rerun required on NCS machine.
- CP7.6: 128 selection IDs frozen before solver; large-search mock tests passed, no actual large shared SDP run here. CVXPY and Clarabel unavailable in current environment; CP7.0 Clarabel integration and CP7.6 pilot mandatory.
- Author order/affiliations/funding remain provisional. No new unsupported funding or claims. No full submission-ready status asserted.
