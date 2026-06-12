"""Wave B standalone probes — PROVE the residual Genesis unknowns BEFORE any
shipped file is touched. Touches NO shipped file; composes geometry_wave_b.

Mode `outers` (default): for EACH new outer (cylinder, hemisphere, hyperboloid)
  build ONE Genesis scene via gs.morphs.Mesh(file=<unique stl>, pos=(0,0,0),
  nobisect=False, maxvolume=F-C1 value) with the implicit FEM solver exactly
  as builder.py does, then assert:
    - F-C7 canary: n_elements > 12
    - Contract D.4 FRAME WITNESS: AABB(init_positions) == factory_mesh.bounds
      within TAU_FRAME = 1e-6 m on both corners
    - Contract G: bottom picker (z <= z_min + TAU_BC(shape), bounded doubling
      escalation to TAU_CAP) pins N_pinned >= 8; constraints applied via the
      verified set_vertex_constraints API
    - ~10 settle steps NaN-free; print n_elements.

Mode `tetcache`: rebuild ONE outer (cylinder) three times against the SAME STL
  path to test the tet-result cache semantics (F-C6 / F-I4):
    build A: STL(sections=64), maxvolume=V0
    build B: SAME file content,  maxvolume=V0/2  -> expect MORE tets (~2x)
    build C: REGENERATED STL at the SAME path (sections=48), maxvolume=V0
             -> expect a FRESH tet result (n_vertices differs from A if fresh;
                identical (n_el, n_verts) to A would mean a stale path-keyed hit)
  The ~/.cache/genesis/tet/*.tet population is counted before/after each build
  as direct evidence of cache writes.

Run (GPU, sequential, first kernel compile ~22 s — never kill before ~120 s):
  .venv/bin/python samples/probe_wave_b_outers.py            # all three outers
  .venv/bin/python samples/probe_wave_b_outers.py tetcache   # cache probe
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

SAMPLES_DIR = Path(__file__).resolve().parent
if str(SAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(SAMPLES_DIR))

import geometry_wave_b as gwb  # noqa: E402  (no Genesis inside)

# --- probe geometries: the Wave B paper-replica outers (APPROXIMATION_TABLE) --
# Baked spec frame: bottom of the body at z=0 (rests on the ground plane,
# exactly like Wave A's Box at pos=(L/2,L/2,L/2)).
HYP_A, HYP_C, HYP_H = 0.018, 0.015, 0.040
HYP_RE = gwb.hyperboloid_end_radius(HYP_A, HYP_C, HYP_H)

PROBES = {
    "cylinder": dict(
        factory=lambda: gwb.cylinder_outer(0.055, 0.032),           # fig4e dims
        v_outer=gwb.volume_cylinder(0.055, 0.032),
    ),
    "hemisphere": dict(
        factory=lambda: gwb.hemisphere_outer(0.040),                # fig4g dims, dome-up
        v_outer=gwb.volume_hemisphere(0.040),
    ),
    "hyperboloid": dict(
        factory=lambda: gwb.hyperboloid_outer(HYP_A, HYP_C, HYP_H),  # fig4f dims
        v_outer=gwb.volume_hyperboloid(HYP_A, HYP_RE, HYP_H),
    ),
}

SETTLE_STEPS = 10
PROBE_E, PROBE_NU = 2e5, 0.45   # paper background modulus; test5/Wave A Poisson


def _verts_np(ent):
    v = ent.init_positions
    v = v.detach().cpu().numpy() if hasattr(v, "detach") else np.asarray(v)
    return v.reshape(-1, 3)


def _build_mesh_scene(gs, stl_path, maxvolume):
    """One Genesis Mesh-morph build, mirroring builder.py's _build_scene options."""
    gs.destroy()  # no-op if not initialized; required between sequential builds
    gs.init(backend=gs.gpu)
    scene = gs.Scene(
        sim_options=gs.options.SimOptions(dt=1.0 / 60.0, substeps=2,
                                          gravity=(0.0, 0.0, -9.81)),
        fem_options=gs.options.FEMOptions(use_implicit_solver=True,
                                          enable_vertex_constraints=True),
        show_viewer=False,
    )
    scene.add_entity(morph=gs.morphs.Plane())
    ent = scene.add_entity(
        morph=gs.morphs.Mesh(file=str(stl_path), pos=(0.0, 0.0, 0.0),
                             nobisect=False, maxvolume=float(maxvolume)),  # D-C1/F-C2
        material=gs.materials.FEM.Elastic(E=PROBE_E, nu=PROBE_NU,
                                          model="linear_corotated"),
    )
    scene.build()
    assert ent.n_elements > 12, (
        f"F-C7 canary: n_tets={ent.n_elements} <= 12 — maxvolume silently ignored"
    )
    return scene, ent


def pick_bottom(verts, shape):
    """Contract G picker: z <= z_min + tau, bounded doubling escalation (G-C3)."""
    z_min = verts[:, 2].min()
    tau = gwb.TAU_BC[shape]
    escalated = False
    idx = np.where(verts[:, 2] <= z_min + tau)[0]
    while idx.size < gwb.N_PIN_MIN and tau < gwb.TAU_CAP:
        tau, escalated = min(2.0 * tau, gwb.TAU_CAP), True
        idx = np.where(verts[:, 2] <= z_min + tau)[0]
    assert idx.size >= gwb.N_PIN_MIN, (
        f"G-C1 violated: N_pinned={idx.size} < {gwb.N_PIN_MIN} at tau={tau:g} "
        f"(shape={shape}; dome-down hemisphere? frame rotated?)"
    )
    return idx, tau, escalated


def probe_outer(gs, name):
    cfg = PROBES[name]
    mesh = cfg["factory"]()
    bbox_spec = np.array(mesh.bounds, dtype=np.float64)   # Contract D bbox_spec
    v_max = gwb.initial_maxvolume(cfg["v_outer"])         # F-C1
    stl_path = gwb.export_outer_stl(mesh, f"probe_{name}", v_max)
    print(f"\n=== PROBE {name}: V_outer={cfg['v_outer']:.4e} m^3, "
          f"maxvolume={v_max:.3e} m^3, stl={stl_path.name}")

    t0 = time.time()
    scene, ent = _build_mesh_scene(gs, stl_path, v_max)
    print(f"[BUILD] n_elements={ent.n_elements}, n_vertices={ent.n_vertices} "
          f"({time.time() - t0:.1f}s)")

    # --- FRAME WITNESS (D.4) ---
    verts = _verts_np(ent)
    lo, hi = verts.min(axis=0), verts.max(axis=0)
    assert np.allclose(lo, bbox_spec[0], atol=gwb.TAU_FRAME), \
        f"FRAME WITNESS lo FAILED: {lo} vs {bbox_spec[0]}"
    assert np.allclose(hi, bbox_spec[1], atol=gwb.TAU_FRAME), \
        f"FRAME WITNESS hi FAILED: {hi} vs {bbox_spec[1]}"
    print(f"[WITNESS] FRAME WITNESS PASS: world AABB == factory bounds "
          f"(max dev {max(np.abs(lo - bbox_spec[0]).max(), np.abs(hi - bbox_spec[1]).max()):.2e} m "
          f"<= {gwb.TAU_FRAME:g})")

    # --- Bottom BC (Contract G) ---
    idx, tau_used, escalated = pick_bottom(verts, name)
    ent.set_vertex_constraints(verts_idx_local=idx.tolist())
    print(f"[BC] N_pinned={idx.size} (>= {gwb.N_PIN_MIN}), tau_used={tau_used:g}, "
          f"escalated={escalated}")

    # --- settle, NaN guard ---
    t0 = time.time()
    for i in range(SETTLE_STEPS):
        scene.step()
        pos = ent.get_state().pos
        pos = pos.detach().cpu().numpy() if hasattr(pos, "detach") else np.asarray(pos)
        assert not np.isnan(pos).any(), f"NaN at settle step {i + 1}"
    print(f"[SETTLE] {SETTLE_STEPS} steps NaN-free ({time.time() - t0:.1f}s, "
          f"first step includes kernel compile)")
    print(f"[RESULT] {name}: n_elements={ent.n_elements} — ALL ASSERTS PASS")
    return dict(name=name, n_elements=int(ent.n_elements),
                n_vertices=int(ent.n_vertices), n_pinned=int(idx.size),
                tau_used=float(tau_used), escalated=escalated,
                maxvolume=float(v_max))


# --------------------------- tet-cache probe ---------------------------------

def _tet_cache_listing():
    import genesis.utils.misc as gmisc
    d = Path(gmisc.get_tet_cache_dir())
    return sorted(p.name for p in d.glob("*.tet")) if d.exists() else []


def probe_tetcache(gs):
    """F-C6/F-I4: does Genesis reuse stale tet results across maxvolume changes
    or regenerated same-path STLs? SAME path used for all three builds."""
    stl_path = gwb.CACHE_DIR / "probe_tetcache_cylinder.stl"
    R, H = 0.055, 0.032
    v0 = gwb.initial_maxvolume(gwb.volume_cylinder(R, H))
    results = []
    for label, sections, v_max in (
        ("A: sections=64, V0", 64, v0),
        ("B: same STL,    V0/2", 64, v0 / 2.0),
        ("C: regenerated sections=48 at SAME path, V0", 48, v0),
    ):
        gwb.cylinder_outer(R, H, sections=sections).export(stl_path)
        before = set(_tet_cache_listing())
        t0 = time.time()
        scene, ent = _build_mesh_scene(gs, stl_path, v_max)
        new_tets = sorted(set(_tet_cache_listing()) - before)
        rec = dict(label=label, sections=sections, maxvolume=v_max,
                   n_elements=int(ent.n_elements), n_vertices=int(ent.n_vertices),
                   new_tet_cache_files=new_tets, build_s=round(time.time() - t0, 1))
        print(f"[TETCACHE] {label}: n_elements={rec['n_elements']}, "
              f"n_vertices={rec['n_vertices']}, new .tet files={new_tets} "
              f"({rec['build_s']}s)")
        results.append(rec)

    nA, nB, nC = (r["n_elements"] for r in results)
    vA, vB, vC = (r["n_vertices"] for r in results)
    stale_b = (nB == nA)                      # halved maxvolume must change tets
    stale_c = (nC == nA and vC == vA)         # regenerated content must re-tet
    print(f"\n[VERDICT] maxvolume change honored: {not stale_b} "
          f"(A {nA} -> B {nB} tets, expected ~2x)")
    print(f"[VERDICT] regenerated same-path STL honored: {not stale_c} "
          f"(A {nA}el/{vA}v vs C {nC}el/{vC}v)")
    print(f"[VERDICT] fresh .tet cache writes: "
          f"{[bool(r['new_tet_cache_files']) for r in results]}")
    assert not stale_b, "STALE TET CACHE across maxvolume change — escalate (F-C6)"
    assert not stale_c, "STALE TET CACHE across regenerated same-path STL — escalate"
    return results


def main(argv):
    args = argv[1:] or list(PROBES)
    import genesis as gs
    try:
        if args == ["tetcache"]:
            probe_tetcache(gs)
        else:
            summary = [probe_outer(gs, name) for name in args]
            print("\n=== SUMMARY ===")
            for r in summary:
                print(f"  {r['name']}: n_elements={r['n_elements']} "
                      f"n_pinned={r['n_pinned']} tau_used={r['tau_used']:g} "
                      f"escalated={r['escalated']} maxvolume={r['maxvolume']:.3e}")
    finally:
        gs.destroy()
    print("[DONE] probe complete")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
