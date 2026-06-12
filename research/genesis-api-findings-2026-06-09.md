# Genesis (genesis-world) API Findings — Rung-3 Sim Feasibility

**Date:** 2026-06-09 · **Method:** niche-library-research, 3 agents (official docs / GitHub source+issues / real-world usage)
**Question (Vivek's):** In a Genesis scene (table + lit object), can you apply a local force on a patch of a soft object, and does Genesis give back the applied force and the deformation — surface or full field?

## Verdict

- **Scene/rendering: fully supported.** Plane + FEM/MPM soft object + lights + camera; `cam.render(rgb=True, depth=True, segmentation=True, normal=True)`; video via `cam.start_recording()/stop_recording()`. Photoreal path: **Nyx** plugin (v1.0+, `pip install gs-nyx-plugin`, PBR/HDRI, needs CUDA 12.9+ & driver 575+, Linux x86-64); legacy `gs.renderers.RayTracer()` deprecated (build minefield).
- **Direct arbitrary per-node force on a patch: NOT in the API.** Substitutes (documented/verified):
  1. **FEM soft vertex constraints** — `set_vertex_constraints(verts_idx_local, target_poss, is_soft_constraint=True, stiffness=k)` + `update_constraint_targets(...)`: spring force on a chosen vertex patch; applied force computable as k·(target − pos). Requires `FEMOptions(enable_vertex_constraints=True)`.
  2. **Rigid indenter** pressed with `control_dofs_force` (e.g., 1 N per finger in `examples/coupling/grasp_soft_cube.py`); force label from `presser.get_links_net_contact_force()` or `get_contacts()` (`force_a`/`force_b`, positions). Newton's 3rd transfers to object.
  3. `Scene.add_force_field(gs.force_fields.Custom(func))` — spatially-maskable but an **acceleration** field (mass-weight to express force); solver coverage undocumented.
- **Deformation readout: full volumetric field.**
  - FEM: `entity.get_state().pos` = all tet-mesh vertex positions per step; **`init_positions` = rest shape** → deformation = `state.pos − init_positions`. Surface skin via `surface_triangles` / `n_surface_vertices`. Element map `get_el2v()`. Hydroelastic `compute_pressure_field()`.
  - MPM: `get_particles_pos()`; `get_state()` → per-particle `pos, vel, C, F (deformation gradient), Jp`. Per-particle **Cauchy/von-Mises stress** extractable from solver internals (`entity.solver.particles.*` — pattern from arXiv 2510.25405 and WonderPlay).
- **Force readout — CORRECTED by the source deep-dive (agent 3):** `gs.sensors.ContactForce` / `get_links_net_contact_force()` report **rigid-rigid contacts ONLY** — confirmed in code: `links_state.contact_force` is written solely by the rigid constraint solver; neither the legacy, SAP, nor IPC coupler writes soft-rigid coupling forces into it. **An indenter pressing a FEM/MPM body reads ZERO on these sensors.** Verified force paths for soft contact:
  1. **FEM soft vertex constraints** — force known by construction: F = k·(target − pos), critically damped spring. The cleanest Use-A press.
  2. **`FEMSolver.get_forces()`** → per-vertex forces `(B, n_vertices, 3)` — correct in **implicit** mode only (explicit path has an overwrite bug at `fem_solver.py:464`: per-element loop overwrites shared-vertex forces; 4th vertex reaction never stored). Untested in repo tests.
  3. Taxel sensors (`KinematicTaxel`, `ProximityTaxel`) — spring-damper **estimates**, uncalibrated (in-code admissions); `ElastomerTaxel` = simulated-GelSight marker-displacement field (FFT-accelerated) — relevant for Use-B gel modeling, not metric force GT.
  4. MPM: impulse-style `set_particles_vel` (Δv = F·dt/m), or per-particle Cauchy stress from solver internals.
- **Force fields do NOT affect FEM/MPM** (also corrected): `_ffs` is consumed only by the **PBD and SPH** solvers (`pbd_solver.py:390`, `sph_solver.py:309`). A force field on an MPM/FEM fruit silently does nothing.
- Sensors cannot attach to soft entities — `RigidSensorOptionsMixin.validate_scene` raises "Entity at index {i} is not a RigidEntity".

## Working recipe (verified in official examples)

```python
gs.init(backend=gs.gpu)
scene = gs.Scene(
    sim_options=gs.options.SimOptions(dt=1e-3, substeps=1, gravity=(0,0,-9.81)),
    fem_options=gs.options.FEMOptions(use_implicit_solver=True, enable_vertex_constraints=True),
)
plane = scene.add_entity(gs.morphs.Plane())
fruit = scene.add_entity(
    morph=gs.morphs.Sphere(...) or Box/Mesh,
    material=gs.materials.FEM.Elastic(E=1e4, nu=0.45, rho=1000.0, model="linear_corotated"),
)
cam = scene.add_camera(res=(640,480), ...)
scene.build()
# rest = fruit.init_positions; press via indenter or vertex constraints; loop scene.step(); cam.render()
```
- Fruit-like params seen working: E = 1e4 (squishy) – 5e4 (graspable), nu = 0.4–0.45, rho = 1000; `stable_neohookean` for large deformation.
- MPM: defaults E=3e5, nu=0.2; keep `MPMOptions(lower_bound, upper_bound)` TIGHT + `grid_density=128` (memory).
- Contact pathways: legacy grid coupler (was buggy, fixed PR #1363) · SAP/hydroelastic (needs `precision="64"` + implicit FEM) · IPC (`pip install pyuipc`, Linux+NVIDIA, no interpenetration).

## Caveats (load-bearing)

1. **Multi-env soft-body is numerically unstable** (FLASH paper, arXiv 2604.17513: diverges at 8+ envs; cloth snapping). → Generate data single-env, sequential.
2. No published FEM/MPM throughput benchmarks; "43M FPS" claim is rigid/static-scene marketing (Stone Tao's independent benchmark: 3–10× slower than ManiSkill on contact-rich tasks). First run compiles kernels (~minutes; Quadrants warm cache 0.3 s after).
3. FEM↔MPM coupling still buggy (issue #2090); FEM↔rigid OK post-#1363.
4. Version note: v1.0.0 (2026-05-27), v1.1.1 (2026-06-09). v1.0 bundled Nyx (renderer), Quadrants (Taichi fork — `import quadrants as qd`).

## Prior art / templates to crib

- **WonderPlay** (ICCV 2025, kyleleey/WonderPlay, `diff_simulator_v3.py`): per-step render + raw state dump (`entity.solver.particles.pos.to_numpy()[entity.particle_start:entity.particle_end]`).
- **Stress-guided RL** (arXiv 2510.25405): Genesis MPM stress labels, domain-randomized E ∈ [5000, 10000], nu ∈ [0.325, 0.4].
- **GASP** (arXiv 2409.05819): Genesis MPM + Gaussian-splat photoreal re-rendering.
- **DiffTactile** (same org): differentiable FEM-sensor-presses-MPM-object — the gel-modeling specialist for Use-B later.
- **Gap = opportunity:** no published "press → (video, deformation field, force) dataset" pipeline on Genesis exists. Our rung-3 Use-A pipeline would be first.

## Agent-3 (source deep-dive, repo cloned at v1.1.1) — additional confirmed facts

- Repo clone kept at `/tmp/genesis_repo` (commit 8de7e45, == v1.1.1).
- **Memory pitfall:** `get_state()` appends every queried state to `_queried_states` (cleared only by `reset_grad()`) — calling it every step in a long run grows memory. MPM has safe fresh-tensor accessors (`get_particles_pos()`); FEM has **no** lightweight public accessor (only private `_kernel_get_verts_pos`).
- `set_vertex_constraints` requires `FEMOptions(enable_vertex_constraints=True)` (implicit solver) and is **rejected under the IPC coupler**.
- SAP coupler requires implicit FEM + `precision="64"`. Closest shipped indenter-on-FEM analog: `examples/sap_coupling/franka_grasp_fem_sphere.py` (FEM.Elastic E=1e5, nu=0.4, linear_corotated).
- MPM patch tooling: `get_particles_in_bbox(min,max)` → mask; `set_particle_constraints(mask, link_idx, stiffness)`; pattern in `examples/coupling/rigid_mpm_attachment.py`.
- Open bugs to design around: FEM↔MPM collision broken (#2090); `grasp_soft_cube.py` demo grasp unreliable (#1640); MPM tunneling through rigid (#600). GPU determinism only fixed in v1.1.1.
- Docs lag the code (readthedocs serves mixed 0.4.x/1.0 pages) — trust the repo at v1.1.1.
- Rigid-only external force API exists: `scene.sim.rigid_solver.apply_links_external_force(force, links_idx)` (`examples/rigid/apply_external_force_torque.py`).

## Final Use-A v1 design (post-research)

Press WITHOUT an indenter via FEM soft vertex constraints (force known by construction, no coupler bugs, no contact-force blind spot):
1. Scene: `Plane()` + `FEM.Elastic(E∈[1e4,5e4], nu=0.45, rho=1000, model="linear_corotated")`, implicit solver, `enable_vertex_constraints=True`.
2. Select patch: surface vertices within radius of a chosen point.
3. Drive: `set_vertex_constraints(patch, is_soft_constraint=True, stiffness=k)` + `update_constraint_targets(...)` along a quasi-static ramp.
4. Labels per step: deformation = `get_state().pos − init_positions` (sparingly — memory pitfall — or snapshot at keyframes); applied force = k·(target − pos) summed over patch; optional `FEMSolver.get_forces()` (implicit) cross-check.
5. Render: `cam.render(rgb, depth, segmentation, normal)`, domain-randomized camera; Rasterizer first, Nyx for photoreal later.
6. Single-env only (multi-env soft body unstable). Indenter variant (SAP coupler) and gel modeling (ElastomerTaxel / DiffTactile) deferred to Use-B.
