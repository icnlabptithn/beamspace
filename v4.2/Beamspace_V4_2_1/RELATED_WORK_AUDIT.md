# V3.1 literature audit — 2026-12-01

This revision changes Introduction, Related Work and bibliography; the mathematical model, numerical results, code and checkpoints are retained. No new numerical trials were run.

## Closest works and precise boundaries

| Reference | Source | What is established | Distinction / required follow-up |
|---|---|---|---|
| Mao et al. | https://doi.org/10.1109/TWC.2024.3392330 | Separate and joint C-S regions, varying AP count | Compare DFT coordinate cardinality at matched thresholds, not AP count; review final pagination before submission |
| Demirhan & Alkhateeb | https://doi.org/10.1109/TCOMM.2024.3490740 | Multistatic sensing SNR using both signal types and joint beamforming | Our dedicated-stream illumination is narrower; do not claim general sensing feasibility |
| Tung et al. | https://arxiv.org/abs/2507.09425 | AP activation and power allocation | Same candidate APs, coordinate count rather than AP count; journal year/pages should be refreshed from publisher |
| Gao et al. | https://doi.org/10.1109/LCOMM.2016.2544937 | Interference-aware beam selection | Not a novelty claim; add matched energy and interference-aware baselines |
| Shin et al. | https://arxiv.org/abs/2507.09960 | MI-driven RF and beam selection | Prescribed SINR/illumination feasibility rather than MI maximization |
| Zhang et al. | https://doi.org/10.1109/TWC.2025.3650204 ; https://arxiv.org/abs/2506.18560 | DT-assisted DRL beam selection and detection | Static minimum support and certified interval, not online beam tracking |
| Attiah & Yu | https://arxiv.org/abs/2507.14982 | Number of beamforming vectors for estimation and SINR | Rank/stream count is distinct from row support in a fixed DFT basis |
| Zhao et al. | https://arxiv.org/abs/2611.16624 | Adaptive subspace BCRB optimization and objective-gap certification | Fixed coordinate support and cardinality-gap certification |
| Wiesel et al. | https://doi.org/10.1109/TSP.2005.861073 | Conic SINR precoding | Exact SOCP is a tool, not novelty by itself |
| Shrestha et al. | https://arxiv.org/abs/2206.05576 | Exact antenna selection and beamforming | Combinatorial search itself is established; contribution is joint-vs-separate penalty and specific cuts |
| IJCS related manuscript | Author-supplied status | Solver accuracy and recovery | Confirm exact title/status and disclose copy to editor; no reused results |

## Open checks before submission
- The SSRN preprint 7657134 surfaced in search but its full record could not be retrieved. Not cited in the manuscript. Verify authors, objective and scope before final submission.
- Preprints are explicitly labelled; check subsequent journal versions. Literature review is targeted, not exhaustive systematic review.
- The extremal example is an abstract beamspace vector and does not imply all physical ULA or distributed channels achieve the bound. Extend to robust positive-slack physical examples and multi-AP multiuser cases.
- The sensing constraint uses dedicated-stream coherent illumination. Test sensitivity to communication-assisted sensing; the current exact SOCP need not extend to that alternative. Report separate feasibility and joint infeasibility, not just conditional penalties.
- For every physical operating point, match channel realization, AP power, SINR and illumination across tasks and methods. Compare union of separate supports, energy-ranked support, interference-aware selection, and exact enumeration/MISOCP where tractable. Report lower and upper cardinality bounds, unresolved cases, runtime, and full-support infeasibility.
- Check CP2–CP5 in README. No claim of global floating-point certification or measured large-network speedup yet.
