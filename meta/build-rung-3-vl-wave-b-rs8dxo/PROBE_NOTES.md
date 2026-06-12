# Wave B Probe Notes — geometry module + residual-unknown proofs

*2026-06-10. All probes ran BEFORE any shipped file was touched.*
*Baseline regression gate re-confirmed after all probe work: `verify_all.py` exit 0, 25/25.*
*GPU: RTX 2000 Ada (8 GB), idle before runs; probes run strictly sequentially (one Genesis build at a time).*

## Artifacts (all NEW; no shipped file modified)

| File | Role |
|---|---|
| `samples/geometry_wave_b.py` | Wave B geometry module: factories + masks + volumes + constants. NO Genesis import. Self-tests under `__main__` (numpy-only). |
| `samples/probe_wave_b_outers.py` | Standalone GPU probes: `outers` mode (default) + `tetcache` mode. Composes `geometry_wave_b`; touches no shipped file. |
| `samples/cache/probe_{cylinder,hemisphere,hyperboloid}_v*.stl` | Unique-filename STL exports per (entry, maxvolume), Contract F-C6 format `<entry>_v{maxvolume:.3e}.stl`. |
| `samples/cache/probe_tetcache_cylinder.stl` | The deliberately SAME-path STL used by the tet-cache probe. |

## 1. geometry_wave_b.py self-tests (numpy-only, no Genesis) — ALL PASS

`.venv/bin/python samples/geometry_wave_b.py` → `[SELF-TEST] geometry_wave_b: ALL PASS`.

- **Masks (Contract E)**: sphere is a byte-identical passthrough of builder.py's
  expression (`np.array_equal` against the verbatim line on 200k random centroids);
  strict-`<` boundary exclusion verified with dyadic-exact values (sphere + torus);
  cone verified apex-up AND apex-down, t∈[0,1] gating, mid-height radius bound;
  torus donut-hole exclusion + HARD `R>r` guard fires; cake half-open tiers
  (`z=z_top_base` belongs to the upper tier only) + HARD disjoint-tier guard fires;
  blobs union; `region_mask` dispatch covers `role:"hole"` (hole mask == its
  shape's formula) and rejects unknown shapes.
- **Mask↔volume consistency**: Monte-Carlo (400k pts, seeded rng) within 2% of the
  closed forms for cone (πr_b²h/3), torus (2π²Rr²), cake (Σπr_i²h_i), blobs (Σ(4/3)πr_j³).
- **Volumes (Contract F)**: hyperboloid closed form `(πh/3)(2r_w²+r_e²)` matches
  numeric `π∫r(z)²dz` to <1e-9 relative; degenerates exactly to `πr²h` at `r_e=r_w`;
  `initial_maxvolume` reproduces Wave A's `V_OLD` at the baseline cube (F-C1 linearity).
- **Factories (Contract D)**: all watertight (D-C2 asserted in-factory); spec frame
  baked (cylinder AABB `[-R,R]²×[0,H]`, hemisphere flat-face z=0 / dome apex z=R
  (G-C2 by construction), hyperboloid `[-r_e,r_e]²×[0,h]`); faceted mesh volume
  >0.99 of analytic for all three; hemisphere has ≥8 vertices exactly on z=0
  (future BC disk); STL paths unique per (entry, maxvolume).

Factory construction routes (probe-verified standalone before module bake-in):
- cylinder: `trimesh.creation.cylinder(radius, height, sections=64)` + z-translation.
- hemisphere: `trimesh.creation.icosphere(subdiv=4)` ∩ upper box via
  `trimesh.boolean.intersection(engine="manifold")` (test5's verified backend;
  `slice_plane(cap=True)` was REJECTED — needs `shapely`, not installed, no new installs).
- hyperboloid: `trimesh.creation.revolve` on a closed (radius, z) profile that
  starts/ends on the axis.

## 2. Outer probes (GPU, Genesis Mesh morph, implicit FEM exactly as builder.py)

Each probe: one scene = Plane + `gs.morphs.Mesh(file=<unique stl>, pos=(0,0,0),
nobisect=False, maxvolume=F-C1 value)`, `FEM.Elastic(E=2e5, nu=0.45,
linear_corotated)`, implicit solver + vertex constraints enabled, `scene.build()`,
F-C7 canary, FRAME WITNESS, Contract-G bottom picker + `set_vertex_constraints`,
10 settle steps with NaN guard.

| Outer | dims (m) | V_outer (m³) | maxvolume (m³) | n_elements | n_vertices | FRAME WITNESS max dev | N_pinned | τ_used | escalated | settle |
|---|---|---|---|---|---|---|---|---|---|---|
| cylinder | R 0.055, H 0.032 (fig4e) | 3.0411e-04 | 1.521e-07 | 6219 | 1519 | 1.52e-09 m PASS | 251 | 1e-6 | no | 10 steps NaN-free |
| hemisphere (dome-up) | R 0.040 (fig4g) | 1.3404e-04 | 6.702e-08 | 12136 | 2943 | 0.00e+00 m PASS | 359 | 1e-6 | no | 10 steps NaN-free |
| hyperboloid | a 0.018, c 0.015, h 0.040 (fig4f), r_e 0.030 | 6.4842e-05 | 3.242e-08 | 15182 | 3785 | 8.94e-10 m PASS | 355 | 1e-4 | no | 10 steps NaN-free |

- **FRAME WITNESS (D.4) PROVEN**: `AABB(ent.init_positions) == factory_mesh.bounds`
  to ≤1.5e-9 m (vs TAU_FRAME=1e-6) on all three outers. Genesis Mesh morphs apply
  NO normalization/recentring/rescaling: baked spec frame + `pos=(0,0,0)` ⇒
  T_spec→world = identity, exactly as contracted. (Deviations ~1e-9 are float32
  storage of init_positions, ≫ margin below TAU_FRAME.)
- **Bottom BC (Contract G) PROVEN**: planar-disk outers pin hundreds of vertices at
  the prior τ=1e-6 with NO escalation; the hyperboloid's revolve bottom cap pins 355
  at its prior τ=1e-4 with NO escalation (the cap triangulation is exactly coplanar
  — the rim-fan concern existed but the larger prior absorbs it). `N_pinned ≥ 8`
  holds with huge margin everywhere; hemisphere dome-up orientation witness intact.
- **Canary (F-C7)**: n_elements ≫ 12 on all builds; maxvolume demonstrably honored.
- Build times ~5–10 s per scene with cached kernels (first-compile ~22 s allowance
  respected; nothing was killed early).

### Discretization finding (F-C5 budget) — hyperboloid factory defaults changed

First hyperboloid probe used profile sampling n_profile=65 / sections=64
(surface spacing 0.62 mm ≪ characteristic tet edge (f·V_max)^⅓ ≈ 2.4 mm) →
tetgen's boundary-conforming refinement produced **132,732 tets** (~13× the
~4.5e3 F-C1 design count; breaches the SOFT F-C5 ~1e5 budget). Root cause:
tetgen must conform to input surface facets, so surface resolution — not
maxvolume — becomes the binding constraint when the surface is over-sampled.
Fix: factory defaults set to **sections=48, n_profile=21** (spacing 2.0/2.4 mm
matched to the tet edge; faceted volume still 0.99844 of analytic) →
re-probe gave **15,182 tets**, all asserts unchanged-PASS. Rule recorded for
Wave B builders: keep factory surface spacing ≳ the F-C1 tet edge.

## 3. TET-CACHE probe (residual unknown (a)) — VERDICT: NOT STALE, expectations MATCH

Static read (genesis 1.1.1 source, `.venv/.../genesis/utils/element.py:34-60` +
`utils/mesh.py:150-194`): FEM Mesh morphs cache tet results as
`~/.cache/genesis/tet/<sha256>.tet` where the key =
`sha256(mesh.vertices bytes, mesh.faces bytes, tet_cfg, gs.__version__)` and
`tet_cfg` includes `maxvolume` + `nobisect` (from `generate_tetgen_config_from_morph`).
The key is **content+config based — the file PATH is irrelevant**. (The Box branch
used by Wave A bypasses this cache entirely — `box_to_elements` tetrahedralizes
directly; cache semantics concern Mesh morphs only.)

Empirical probe (`probe_wave_b_outers.py tetcache`, all three builds against the
SAME path `samples/cache/probe_tetcache_cylinder.stl`, fig4e cylinder dims,
V0 = 1.521e-07):

| Build | STL content | maxvolume | n_elements | n_vertices | new `.tet` cache file written |
|---|---|---|---|---|---|
| A | sections=64 | V0 | 6219 | 1519 | NO — content+cfg already cached from the §2 cylinder probe **at a different path** (returned the identical 6219/1519: direct proof the key is content-based, path-independent) |
| B | identical to A | V0/2 | 9244 | 2093 | YES (fresh tetrahedralization) |
| C | regenerated at SAME path, sections=48 | V0 | 6790 | 1666 | YES (fresh tetrahedralization) |

- **maxvolume change honored**: A→B tets 6219→9244 strictly increased (F-I4
  monotonicity satisfied; sub-2× because quality/boundary conformity, not
  maxvolume, binds part of the count at this scale).
- **Regenerated same-path STL honored**: C ≠ A in both tets and vertices; no
  path-keyed staleness.
- **force_retet is a NO-OP in genesis 1.1.1**: `force_retet` is defined on the
  morph options (`options/morphs.py:60`) but `grep` finds ZERO consumers anywhere
  in the installed package. Do NOT rely on it as a mitigation.

**Chosen mitigation (binding for Wave B builders):** unique STL filenames per
(entry, maxvolume) — `geometry_wave_b.stl_path_for()`, format
`<entry>_v{maxvolume:.3e}.stl` — kept as the F-C6 convention for auditability
and human-inspectable provenance. Staleness itself is structurally impossible
(content+cfg sha256 key), and a cache HIT on identical (content, cfg) is correct
behavior, not staleness. `force_retet=True` is dropped from the mitigation list
(no-op); the F-I4 strict-tet-increase assert across tuning iterations stays as
the runtime tripwire.

## 4. Revolve-profile probe (residual unknown (b)) — expectations MATCH

`trimesh.creation.revolve` (trimesh 4.12.2) probe-verified standalone:
linestring is (n,2) float with columns **(x=radius, y→z)**, revolved about the
2D Y axis which becomes the 3D Z axis; a profile that starts AND ends on the
axis (x=0) closes into a watertight solid (verified `is_watertight=True`,
`euler_number=2`); winding produced outward normals (positive volume). Mesh
volume matched the Contract-F closed form to 0.15% (faceting); bounds exactly
`[-r_e, r_e]² × [z0, z1]`.

## 5. Escalation decision

**NO escalation.** Both residual unknowns ((a) tet-cache semantics, (b) revolve
profile convention) were probed and MATCHED expectations, so per the task's
conditional, `/niche-library-research` was NOT invoked.

## 6. Carry-forward notes for the Wave B builder extension

1. Mesh-morph dispatch can mirror builder.py `_build_scene` verbatim apart from
   the morph: `gs.morphs.Mesh(file=str(stl), pos=(0,0,0), nobisect=False,
   maxvolume=v_max)` — D-C1 proven end-to-end.
2. FRAME WITNESS belongs immediately after `scene.build()`, before any E-map use
   (D.4); compare against `factory_mesh.bounds` captured BEFORE STL write.
3. Bottom picker: `pick_bottom()` in `probe_wave_b_outers.py` implements G-C3
   (per-shape τ prior from `gwb.TAU_BC`, bounded doubling to `TAU_CAP=5e-4`,
   `N_PIN_MIN=8` HARD) — lift it as-is.
4. Probe builds used E=2e5 Pa / nu=0.45 (paper background); real entries take E
   from validated specs per Contract C/H.
5. `mesh_to_elements` runs `split_all_surface_tets` after tetgen (splits tets
   with 4 surface vertices, adding centroid vertices) — centroid insertion is
   AABB-invariant, so the FRAME WITNESS is unaffected (empirically confirmed:
   deviations ≤1.5e-9 m).
6. Keep factory surface spacing ≳ (f·V_max)^⅓ (see §2 discretization finding) —
   relevant if any entry's maxvolume tuning drives V_max well below V_max,0
   while the STL is regenerated at fixed discretization: counts then grow
   faster than the F-C1 linear model predicts, pressuring F-C5 (SOFT only).
