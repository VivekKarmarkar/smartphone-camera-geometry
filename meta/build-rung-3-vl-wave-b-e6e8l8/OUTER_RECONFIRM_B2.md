# Outer re-confirmation (Wave B.2, deliverable 3) — cached artifacts only, no Genesis run

- **fig4e_cylinder_hole_inclusion** (cylinder outer, R=0.055 m, H=0.032 m): signed tet-volume sum 3.0396e-04 m^3 vs analytic pi\*R^2\*H = 3.0411e-04 m^3 -> relative error 4.89e-04 vs tolerance 5e-3 — **PASS**; the deficit matches the expected lateral-facet discretization floor (~3.4e-04 at mean tet edge 2.50 mm, 116-section baked surface).
- **sphere_demo** (true sphere outer, R=0.01 m): signed tet-volume sum 4.1797e-06 m^3 vs analytic 4/3\*pi\*R^3 = 4.1888e-06 m^3 -> relative error 2.16e-03 vs tolerance 5e-3 — **PASS**; deficit consistent with the inscribed icosphere (subdivisions=4) boundary faceting at mean tet edge 0.563 mm.
- NaN/inf scan: 0 non-finite values across vertex coordinates and per-element E-maps in both caches; all signed tet volumes strictly positive (no inverted elements).
- Element counts match build_log.json exactly (190,035 and 233,799); E-ranges [1e3, 1e5] Pa (three bands: hole/matrix/inclusion) and [1e5, 5e5] Pa (matrix/inclusion) as designed.
- Verdict: both outers re-confirmed from cache; **no rebuild needed**, builder.py and specs untouched. Machine-readable record: OUTER_RECONFIRM_B2.json (this directory).
