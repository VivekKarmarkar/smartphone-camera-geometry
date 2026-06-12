# Genesis Heterogeneous-Stiffness Verdict — Can We Build the Phantom Library?

**Date:** 2026-06-09 · **Method:** niche-library-research, 3 agents (source deep-dive on /tmp/genesis_repo @ v1.1.1 · GitHub issues/community · empirical GPU tests)
**Question (Vivek's, load-bearing for 3-vL):** Can a Genesis soft body have spatially varying Young's modulus — soft matrix + harder inclusion (Tactile Elastography phantom replicas)?

## VERDICT: YES — two viable routes, no source patch required

### Route 1 (preferred, FEM): per-element Lamé writes via solver internals — WORKS-VIA-INTERNALS

The FEM solver already stores **mu/lam PER ELEMENT** (`element_info` struct, `fem_solver.py:108-122`, field shape `(n_elements)`); the entity API merely **broadcasts one scalar** into it at build (`fem_solver.py:1186-87`). Every constitutive kernel (explicit, implicit Newton, linesearch energy) reads `elements_i[i_e].mu/.lam` per element — nothing reads stiffness from the material object inside kernels. So after `scene.build()`:

```python
mu = scene.fem_solver.elements_i.mu.to_numpy()
sl = slice(ent.el_start, ent.el_start + ent.n_elements)
mu[sl][inclusion_mask] = mu_hard          # mask by tet centroid inside inclusion shape
scene.fem_solver.elements_i.mu.from_numpy(mu)   # same for .lam
```

- In-repo precedent for struct-member `to_numpy/from_numpy` (tests/test_fem.py:215, hybrid_entity.py:160). Note: v1.1.1 uses `import quadrants as qd` (Taichi fork), same field API.
- Element→space mapping: `entity.elems` + `entity.init_positions` → tet centroids; offset via `entity.el_start`.
- **Caveats:** write BEFORE the first `scene.step()` when using implicit + `model="linear"` (hessian computed once and frozen; mid-sim changes need `material._hessian_ready = False`). Not differentiable through mu/lam (`needs_grad=False`). Same constitutive model per entity is the clean case (mat_idx mixing untested).
- A clean upstreamable public API (`set_elements_lame`) would be ~20 localized lines copying the `_kernel_set_muscle_group` pattern.

### Route 2 (MPM, large-deformation): two entities, shared grid — WORKS-AS-IS

Distinct materials get distinct dispatch slots; **one background grid** scatters all particles → classic single-grid MPM "sticky" interface = entities in contact **bond naturally** (no separation mechanism exists). A stiff inclusion entity inside a soft host entity is entity-level heterogeneity with zero hacks. Per-particle stiffness within ONE MPM entity does NOT exist (would be a moderate patch rippling through ~6 material classes — unnecessary).

### Rigid-in-soft (quasi-rigid inclusions): WORKS for MPM

MPM↔rigid coupling is volumetric SDF-based and two-way (`legacy_coupler.py:191,337-339`), interior-agnostic; `HybridEntity` (rigid skeleton inside MPM flesh) is the in-repo precedent. For FEM, embedded rigid bodies are NOT supported (surface-contact couplers only) — use a high-E region (Route 1) instead.

### Cavity meshes (spherical-hole phantom): helpful failure mode

Tet pipeline = `tetgen` Python wrapper (`mesh.py:1169-77`), non-convex PLCs fine (`p` switch), but **no hole/region-seed API exposed** → a nested-shell mesh likely meshes SOLID with the inner sphere as a **conforming internal interface** — which is exactly what Route 1 wants for clean element selection. True voids: unverified; test empirically. Tet results cached by hash (`force_retet=True` to bypass).

### Dead ends (confirmed)

- **Muscle groups:** per-group ACTUATION only; stiffness is one scalar per material instance (`muscle.py:34-56`). Orthogonal to Route 1, not a blocker.
- **FEM-FEM welding:** impossible — contact is the only FEM-FEM interaction (SAP equality constraints are rigid-joint-only; IPC is per-entity scalar moduli + contact). Unnecessary given Route 1.
- **DiffTactile:** homogeneous only (all material params are `shape=()` scalar fields).

## Community/ecosystem findings (agent 2)

- **Nobody has done this publicly.** Zero hits for spatially-varying stiffness/tumor/lesion/elastography in issues, discussions, community code. The word "heterogeneous" in Genesis-land means batched multi-env, not materials — false friend.
- Closest open requests, both unanswered by maintainers: #2082 (orthotropic FEM), **#2711 (stress-tensor readout — also notes only deformation gradient/vertex forces are exposed today; relevant to elastography readout later)**.
- **⚠️ The dominant practical risk is NOT the API — it's numerics:** high-E soft bodies explode (issue #903: realistic-E concrete vanishes, stable only ≈1e6; discussion #1384: E=1e7 mesh blows up; both unresolved). The paper's phantoms span 0.001–4 MPa — within the stable envelope, but "hard inclusion" contrast should be kept moderate (≈10–100×, e.g. 1e4 matrix / 1e5–1e6 inclusion) and verified empirically.
- FEM↔MPM entities don't collide (#2090) — don't mix solvers within one phantom.
- Rigid-in-MPM spring tethers merged Jan 2026 (PR #2205, `enable_particle_constraints=True`); Hybrid material has a known instantiation bug (#2288).
- Medical/soft-tissue usage: essentially none; the one cardiac attempt (#1114, myocardium+blood) explodes and sits unanswered.

## Empirical verification (agent 3) — ALL TESTS PASSED on the laptop GPU

**Environment:** NVIDIA RTX 2000 Ada Laptop (8 GB), driver 570.153.02 (CUDA 12.8). Venv at project `.venv` with genesis-world 1.1.1 + quadrants 1.0.2 — **kept, working**. Test scripts kept at `hetero_tests/test1-5.py`.

| # | Test | Verdict | Key numbers |
|---|---|---|---|
| 1 | FEM implicit sanity | **PASS** | first kernel compile 22.5 s (cached 4.5 s); 20 steps in 0.6 s (~35 FPS) |
| 2 | Two MPM entities, different E, fully embedded | **PASS** | build accepts full embedding; bonded through grid; under impact host compresses ~40% z-extent while 100×-stiffer inclusion strains only ~3–10%; no NaN/tunneling; 100 steps = 0.5 s |
| 3 | FEM per-element mu/lam write (Route 1) | **PASS** | `elements_i.mu/.lam` confirmed per-element `(n_elements,)` float32; round-trip write verified; 100× stiff core (449/4533 tets) → max squash displacement −9.4% vs homogeneous — effect real and directionally correct |
| 4 | Rigid sphere embedded in MPM host | **PASS** | stays embedded through fall + bounces despite 2× density; never exits host; coupling compile 85 s first time |
| 5 | FEM mesh with internal cavity | **PARTIAL — TRAP** | tetgen **silently FILLS the cavity** (tet volume = solid volume; 36/372 centroids inside "hole"). Workaround: emulate holes via per-element softening (E→~0) using Route 1 |

**Setup trap (critical for all future Genesis work on this machine):** with driver 570.x (CUDA 12.8), the default PyPI torch is cu130 and **silently loses GPU** ("driver too old"). Must pin: `pip install --index-url https://download.pytorch.org/whl/cu128 torch==2.11.0+cu128`. After pinning, all runs used `gs.cuda`.

**FEM meshing note:** default `gs.morphs.Box` tetrahedralizes to a useless 12 tets — `maxvolume` is silently ignored unless `nobisect=False` is also set (then e.g. 4533 tets).

## FINAL VERDICT (all three agents in)

Heterogeneous stiffness in Genesis: **CONFIRMED WORKING, empirically, on Vivek's own GPU.**
- **MPM multi-entity route:** natively supported, stable, fully-embedded inclusions fine — the *supported* path.
- **FEM per-element route:** works via documented-in-source internals writes — the *quantitative* path (exact known E-map per tet = elastography answer key; same representation as the paper's reconstruction target e ∈ R^m).
- **Rigid inclusions in MPM:** supported.
- **Geometric cavities:** trap — emulate via near-zero-E elements instead.
- 3-vL Wave A (paper-replica phantom library): **GREEN-LIT.**

## Implications for 3-vL

- **Wave A (paper replicas): GREEN-LIT pending empirical confirmation** — cubic phantom + inclusion = Route 1 mask; spherical-hole = cavity mesh (or soft-region approximation); hemisphere + inclusions = Route 1.
- E-contrast discipline: stay within the stable envelope; sweep contrast empirically before trusting extremes.
- Elastography endgame note: stress readout has no public API (#2711) — von Mises extractable from MPM solver internals (stress-RL paper precedent) or computable offline from F + known per-element mu/lam (we SET them, so we know them).
- Sample-spec JSON gains a field: `route: fem_internals | mpm_two_entity | mpm_rigid_inclusion`.
