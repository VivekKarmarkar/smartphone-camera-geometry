# REBUILD AUDIT — Wave B.1 affected-entry audit (punch list step: adaptive sizing cascade)

*Generated 2026-06-10 by the Wave B.1 build wave, BEFORE the rebuild cascade.*

Rule audited (WAVE_B1_CONTRACT Contracts J/K): for every built entry,
`E_mean(npz) <= feature_min_radius(spec) / 3` (the >=3-elements-across-the-radius
target). `feature_min_radius` computed by THE shared implementation
`samples/geometry_wave_b.py::feature_min_radius` (Contract J-C1/J-I1) on the
APPLIED spec; `E_mean` computed from each entry's `samples/cache/<id>_mesh.npz`
by the shared K.1 multiset definition `geometry_wave_b.mean_tet_edge`
(6·n_tets per-tet edge samples, incidence-weighted).

## Audit table (pre-rebuild state of the 14 pre-existing entries)

| entry | r_feat (m) | target = r_feat/3 (m) | E_mean pre (m) | elements across r_feat | n_tets pre | rebuild will cap-bound? | VIOLATES |
|---|---|---|---|---|---|---|---|
| model1_shallow | 2.00e-03 | 6.667e-04 | 1.282e-03 | 1.56 | 4,698 | no | **YES** |
| model2_deep | 2.00e-03 | 6.667e-04 | 1.282e-03 | 1.56 | 4,698 | no | **YES** |
| fig4a_cube_cake | 2.25e-03 | 7.500e-04 | 2.565e-03 | 0.88 | 4,698 | **yes (L.2 warning)** | **YES** |
| fig4b_cube_torus | 3.00e-03 | 1.000e-03 | 2.565e-03 | 1.17 | 4,698 | no | **YES** |
| fig4c_cube_cone_hard | 1.50e-03 | 5.000e-04 | 1.981e-03 | 0.76 | 10,140 | **yes (L.2 warning)** | **YES** |
| fig4d_cube_cone_soft | 1.50e-03 | 5.000e-04 | 1.981e-03 | 0.76 | 10,140 | **yes (L.2 warning)** | **YES** |
| fig4e_cylinder_hole_inclusion | 9.00e-03 | 3.000e-03 | 5.016e-03 | 1.79 | 23,721 | no | **YES** |
| fig4f_hyperboloid_inclusion | 7.50e-03 | 2.500e-03 | 3.215e-03 | 2.33 | 15,182 | no | **YES** |
| fig4g_hemisphere_blobs | 6.00e-03 | 2.000e-03 | 4.443e-03 | 1.35 | 12,136 | no | **YES** |
| fig5a_hetero_cube1 | 3.50e-03 | 1.167e-03 | 1.926e-03 | 1.82 | 11,069 | no | **YES** |
| fig5b_hetero_cube2 | 3.00e-03 | 1.000e-03 | 1.677e-03 | 1.79 | 16,737 | no | **YES** |
| fig5c_hetero_hemisphere | 7.00e-03 | 2.333e-03 | 3.875e-03 | 1.81 | 22,394 | no | **YES** |
| hemisphere_deep_sphere | 6.00e-03 | 2.000e-03 | 3.415e-03 | 1.76 | 33,089 | no | **YES** |
| hemisphere_mickey_mouse_inclusion | 1.50e-03 | 5.000e-04 | 1.111e-03 | 1.35 | 12,136 | no | **YES** |

## Findings

- **ALL 14 pre-existing entries violate** `E_mean <= r_feat/3` at their shipped
  (pre-adaptive) resolutions — every entry enters the rebuild cascade.
- `hemisphere_mickey_mouse_inclusion` (1.5 mm ears): CONFIRMED violator as the
  punch list predicted — 1.35 elements across the ear radius; the ears render as
  a merged mass at this resolution.
- `fig4g_hemisphere_blobs` (checked carefully per the punch list): violator at
  1.35 across (E_mean 4.443e-3 vs target 2.000e-3).
- `fig5a/b/c` (checked carefully per the punch list): all three violate at
  1.79–1.82 across — under-resolved by ~1.7x despite their higher tet counts.
- Worst offenders: the two cones `fig4c/fig4d` at **0.76** across the Contract-J
  tip scale (r_b/3 convention) — these and `fig4a_cube_cake` are the three
  entries the Contract-L roster precomputation marks **cap-bound**: their
  uncapped >=3-across estimates (~8.2e5 / ~3.65e5 tets) exceed TET_CAP = 3.5e5,
  so they rebuild at the cap floor with the EXACT L.3
  `ADAPTIVE_SIZING_CAP_BOUND` loud warning (cap wins, loudly — never silently).
- The r_feat column reproduces the Contract J.3 binding fixture table bit-exactly
  (Mickey 1.5e-3, fig4a 2.25e-3, fig4c/d 1.5e-3, model1/2 2.0e-3, …).

## Action

Rebuild all 14 violators one at a time (single GPU, strictly sequential) with the
Contract-K adaptive sizing; after EACH rebuild: `verify_all.py && verify_wave_b.py`
must stay EXIT:0 (F-I3 sanity bands and witnesses hold), then re-render that
entry's three knife preset PNGs. Cap-bound entries (fig4a/fig4c/fig4d) carry the
mandatory loud warning in `build_log.json` (`adaptive_sizing.warning.code ==
"ADAPTIVE_SIZING_CAP_BOUND"`).
