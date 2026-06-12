"""P1 — SPHERE-ON-PLANE SETTLE probe (Wave B.1, standalone; touches NO shipped file).

Question: is a pinned-bottom-TANGENT-PATCH the right reading of "gravity-settle
on plane is fine" for a full-sphere outer? (Genuine FEM-plane contact was never
used in Waves A/B and is NOT introduced here.)

Recipe (mirrors samples/builder.py Mesh-outer path exactly):
  - trimesh icosphere R~0.01 m, spec frame BAKED into the STL vertices
    (center (0,0,R) -> tangent point at z=0), watertight gate, pos=(0,0,0),
    nobisect=False (Contract D).
  - maxvolume from the Contract F-C1 rule: V_OLD * V_outer / L_OLD^3.
  - Contract-G z-min picker with a SPHERE-SPECIFIC tau prior:
    start tau = TAU_CAP_SPHERE = 5e-4 m; widen (doubling) ONLY if N_pinned < 8;
    record any widened value. Assert N_pinned >= 8.
  - 60-step implicit gravity settle with the per-step NaN guard.
  - No-roll/no-drift witness: bbox-center xy displacement < TOL_DRIFT.

Run:  .venv/bin/python meta/build-rung-3-vl-wave-b-1ny9q0v/probes/probe_p1_sphere_settle.py
NOTE: first kernel compile ~22 s — never kill before ~120 s.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import trimesh

PROBE_DIR = Path(__file__).resolve().parent
PROJECT = PROBE_DIR.parents[2]
SAMPLES_DIR = PROJECT / "samples"
sys.path.insert(0, str(SAMPLES_DIR))

import geometry_wave_b as gwb  # noqa: E402  — constants/rules only, NO Genesis inside

# --- probe constants ---------------------------------------------------------
R_SPHERE = 0.01            # m — punch-list scale (R ~ 1 cm)
SUBDIVISIONS = 4           # icosphere subdiv (matches hemisphere_outer default)
TAU_PRIOR_SPHERE = 5e-4    # m — sphere-specific tau prior == start value (punch list)
TAU_HARD_MAX = 4e-3        # m — runaway guard for the widening loop (0.4 R)
SETTLE_STEPS = 60
TOL_DRIFT = 1e-4           # m — bbox-center xy displacement tolerance (1% of R)
DT = 1.0 / 60.0
SUBSTEPS = 2
GRAVITY = (0.0, 0.0, -9.81)


def sphere_outer(radius_m, center_xy=(0.0, 0.0), z_base=0.0, subdivisions=SUBDIVISIONS):
    """Full icosphere resting ON the plane: tangent point at z=z_base (frame baked)."""
    mesh = trimesh.creation.icosphere(subdivisions=int(subdivisions), radius=float(radius_m))
    mesh.apply_translation((float(center_xy[0]), float(center_xy[1]),
                            float(z_base) + float(radius_m)))
    assert mesh.is_watertight, "D-C2: sphere factory mesh not watertight"
    return mesh


def pick_bottom_tangent_patch(verts, tau_prior=TAU_PRIOR_SPHERE):
    """Contract-G z-min picker, sphere tau prior; widen (double) only if N < 8."""
    z_min = verts[:, 2].min()
    tau, widened = float(tau_prior), False
    idx = np.where(verts[:, 2] <= z_min + tau)[0]
    while idx.size < gwb.N_PIN_MIN and tau < TAU_HARD_MAX:
        tau, widened = min(2.0 * tau, TAU_HARD_MAX), True
        idx = np.where(verts[:, 2] <= z_min + tau)[0]
    assert idx.size >= gwb.N_PIN_MIN, (
        f"G-C1 violated: N_pinned={idx.size} < {gwb.N_PIN_MIN} at tau={tau:g}"
    )
    return idx, tau, widened


def main():
    import genesis as gs

    factory = sphere_outer(R_SPHERE)
    bbox_spec = np.array(factory.bounds, dtype=np.float64)
    v_outer = gwb.volume_sphere(R_SPHERE)               # (4/3) pi R^3 closed form
    v_max = gwb.initial_maxvolume(v_outer)              # F-C1 rule
    stl_path = PROBE_DIR / f"probe_sphere_v{v_max:.3e}.stl"
    factory.export(stl_path)
    print(f"[P1] sphere R={R_SPHERE} m, V_outer={v_outer:.4e} m^3, "
          f"maxvolume={v_max:.4e} m^3 -> {stl_path.name}")

    gs.init(backend=gs.gpu)
    scene = gs.Scene(
        sim_options=gs.options.SimOptions(dt=DT, substeps=SUBSTEPS, gravity=GRAVITY),
        fem_options=gs.options.FEMOptions(use_implicit_solver=True,
                                          enable_vertex_constraints=True),
        show_viewer=False,
    )
    scene.add_entity(morph=gs.morphs.Plane())
    ent = scene.add_entity(
        morph=gs.morphs.Mesh(file=str(stl_path), pos=(0.0, 0.0, 0.0),
                             nobisect=False, maxvolume=float(v_max)),
        material=gs.materials.FEM.Elastic(E=2e5, nu=0.45, model="linear_corotated"),
    )
    t0 = time.monotonic()
    scene.build()
    t_build = time.monotonic() - t0
    assert ent.n_elements > 12, "B-I2 canary: maxvolume silently ignored"

    verts = ent.init_positions
    verts = verts.detach().cpu().numpy() if hasattr(verts, "detach") else np.asarray(verts)
    verts = verts.reshape(-1, 3)

    # Contract D.4 FRAME WITNESS — baked frame + pos=(0,0,0) => identity
    lo, hi = verts.min(axis=0), verts.max(axis=0)
    assert np.allclose(lo, bbox_spec[0], atol=gwb.TAU_FRAME), f"FRAME lo {lo} vs {bbox_spec[0]}"
    assert np.allclose(hi, bbox_spec[1], atol=gwb.TAU_FRAME), f"FRAME hi {hi} vs {bbox_spec[1]}"
    print(f"[P1] FRAME WITNESS PASS  n_elements={ent.n_elements}  n_vertices={verts.shape[0]}  "
          f"build={t_build:.1f}s")

    # Bottom tangent patch (Contract-G picker, sphere tau prior)
    idx, tau_used, widened = pick_bottom_tangent_patch(verts)
    ent.set_vertex_constraints(verts_idx_local=idx.tolist())
    print(f"[P1] tangent patch pinned: N_pinned={idx.size} (>= {gwb.N_PIN_MIN}), "
          f"tau_used={tau_used:g} m, widened={widened}")

    center0 = (lo + hi) / 2.0

    # 60-step implicit settle, per-step NaN guard
    nan_detected, nan_step = False, None
    t0 = time.monotonic()
    for i in range(SETTLE_STEPS):
        scene.step()
        pos = ent.get_state().pos
        pos = pos.detach().cpu().numpy() if hasattr(pos, "detach") else np.asarray(pos)
        if np.isnan(pos).any():
            nan_detected, nan_step = True, i + 1
            print(f"[P1] NaN at step {nan_step}/{SETTLE_STEPS} — aborting")
            break
    t_settle = time.monotonic() - t0

    pos = pos.reshape(-1, 3)
    lo1, hi1 = pos.min(axis=0), pos.max(axis=0)
    center1 = (lo1 + hi1) / 2.0
    disp_xy = float(np.hypot(*(center1[:2] - center0[:2])))
    disp_z = float(center1[2] - center0[2])
    max_vert_disp = float(np.linalg.norm(pos - verts, axis=1).max())

    print(f"[P1] settle: {SETTLE_STEPS} steps in {t_settle:.1f}s, nan={nan_detected}")
    print(f"[P1] bbox-center xy displacement = {disp_xy:.3e} m (tol {TOL_DRIFT:g}), "
          f"z sag = {disp_z:.3e} m, max vertex disp = {max_vert_disp:.3e} m")

    assert not nan_detected, "P1 FAIL: NaN during settle"
    assert disp_xy < TOL_DRIFT, f"P1 FAIL: roll/drift {disp_xy:.3e} m >= {TOL_DRIFT:g} m"

    result = {
        "probe": "P1_sphere_on_plane_settle",
        "R_m": R_SPHERE, "subdivisions": SUBDIVISIONS,
        "v_outer_m3": v_outer, "maxvolume_m3": v_max,
        "n_elements": int(ent.n_elements), "n_vertices": int(verts.shape[0]),
        "N_pinned": int(idx.size), "tau_prior_m": TAU_PRIOR_SPHERE,
        "tau_used_m": tau_used, "widened": widened,
        "settle_steps": SETTLE_STEPS, "nan_detected": nan_detected,
        "bbox_center_xy_disp_m": disp_xy, "bbox_center_z_disp_m": disp_z,
        "max_vertex_disp_m": max_vert_disp,
        "t_build_s": round(t_build, 2), "t_settle_s": round(t_settle, 2),
        "verdict": "PASS",
    }
    print("[P1-RESULT] " + json.dumps(result))
    gs.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
