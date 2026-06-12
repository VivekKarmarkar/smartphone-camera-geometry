# Acceptance pass/fail table — prompt_to_spec fidelity (Wave B.1)

*Run started 2026-06-10T08:32:20.700010+00:00; prompt_to_spec.py sha256 `c83e7a18fa89c58b…`;*
*bands from WAVE_B1_CONTRACT.md M.3: canonical ear/head ratio 0.6 → band [0.40, 0.80]; tangency tolerance 0.02 (relative); pass rate required ≥ 5/6; ≤ 2 re-rolls per failed prompt.*

| prompt | kind | rolls | verdict | last-roll failures |
|---|---|---|---|---|
| `mickey_hemisphere` | mickey | 1 | **PASS** | — |
| `mickey_dome_distinct` | mickey | 1 | **PASS** | — |
| `mickey_cube` | mickey | 1 | **PASS** | — |
| `sphere_core` | sphere | 1 | **PASS** | — |
| `ball_top` | sphere | 1 | **PASS** | — |
| `generic_block` | generic | 1 | **PASS** | — |

**Overall: PASS** — 6/6 prompts passed (threshold 5).

The deterministic GUI banner (validator/clamp surface mirrored loudly) is the safety net for residual probabilistic misses.
