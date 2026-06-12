"""Genesis builder — rung 3-vL Wave A, Route 1 (`fem_internals`).

Builds one phantom-library entry from a validated spec JSON:
  spec -> ceiling_validator (applied values only) -> Genesis FEM scene
  (implicit solver, dt=1/60, gravity on, Box morph, linear_corotated)
  -> Route-1 per-element mu/lam internals write (STRICTLY before the first
  scene.step(); verified pattern: hetero_tests/test3.py:40-66)
  -> single-source-of-truth npz (vertices, tets, emap) for the knife
  -> bottom-face hard vertex constraints (paper BC: bottom face fixed)
  -> n-step gravity settle with a per-step NaN guard
  -> build_log.json entry.

Binding contracts (meta/build-rung-3-vl-wave-a-lm7i03/FORMAL_CONTRACT.md):
  Contract A — `build_e_map` is the ONLY producer of mask/E_map; LOCAL element
    index space; [el_start:el_start+n_el] slice and -v_start shift applied
    exactly once, inside `build_e_map`; full-array read-modify-write;
    float32-rtol round-trip assert after `from_numpy`.
  Contract B — maxvolume is ABSOLUTE m^3: V_max = 4e-6*(L/0.2)^3 (5e-10 at
    L=1 cm); nobisect=False mandatory; n_tets>12 canary; inclusion_tet_count
    >= 50 with the deterministic tuning rule, <= 4 iterations.
  Contract C — the builder consumes ONLY `applied` E values from the
    validated spec (every E in the E-map is envelope-safe by construction).

Holes (future entries): tetgen FILLS cavities, so a hole is just a
near-zero-E region — the same code path, with the hole's applied E coming
from the spec (research/genesis-heterogeneity-2026-06-09.md, test 5).

Wave B ADDITIVE extension (meta/build-rung-3-vl-wave-b-rs8dxo/WAVE_B_CONTRACT.md,
Contracts D-I; geometry lives in geometry_wave_b.py, probe-verified in
PROBE_NOTES.md). The Wave A paths above stay byte-identical; `_spec_is_wave_b`
dispatches any spec with a non-box outer, a non-sphere region, or a hole role:
  Contract D — Mesh-morph outers (cylinder/hemisphere/hyperboloid): spec frame
    BAKED into the factory STL, pos=(0,0,0), unique STL per (entry, maxvolume);
    per-entry FRAME WITNESS AABB(init_positions) == factory_mesh.bounds.
  Contract E — mask dispatch (sphere/cone/torus/cake/blobs) on centroids; holes
    (role:"hole") applied LAST (holes win); k-level codomain assert (E-C5).
  Contract F — V_max,0 linear in outer analytic volume; per-region >= 50 tets
    (holes included); pre-flight direct solve; region-volume tuning rule;
    per-region sanity band ([0.3,3] box+sphere, [0.2,5] curved/non-sphere).
  Contract G — per-shape bottom-BC tolerance with bounded doubling escalation,
    N_pinned >= 8 HARD (doubles as the hemisphere dome-up witness).
  Contracts H/I — hole regions written at exactly the 1e3 Pa floor.

CLI:  .venv/bin/python samples/builder.py <spec.json> [--settle-steps N]

NOTE: the first kernel compile takes ~22 s — never kill a run before ~120 s.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

SAMPLES_DIR = Path(__file__).resolve().parent
CACHE_DIR = SAMPLES_DIR / "cache"
BUILD_LOG_PATH = SAMPLES_DIR / "build_log.json"

if str(SAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(SAMPLES_DIR))

from ceiling_validator import clamp_warnings, validate_spec  # noqa: E402
import geometry_wave_b as gwb  # noqa: E402  — Wave B factories/masks/volumes (NO Genesis inside)

# --- Contract B constants (verified baseline: hetero_tests/test3.py:26) -----
V_OLD = 4e-6          # m^3 — baseline maxvolume at L_old
L_OLD = 0.2           # m   — baseline cube edge
FILL_FACTOR = 0.441   # empirical tetgen fill factor (FORMAL_CONTRACT B.1)
N_MIN = 50            # required captured-tet count per inclusion (B-C3)
MAX_TUNING_ITERS = 4  # tuning-loop bound (B.3); then STOP and debug geometry

# --- Simulation constants (verified: test3.py + task contract) --------------
DT = 1.0 / 60.0
SUBSTEPS = 2
GRAVITY = (0.0, 0.0, -9.81)
SETTLE_STEPS_DEFAULT = 60
BOTTOM_TOL = 1e-6     # m — bottom-face vertex picker (next mesh layer ~0.6 mm up)

# --- Wave B constants (Contracts H/I) ----------------------------------------
E_FLOOR = 1e3         # Pa — validator floor; hole regions are written at EXACTLY this value (I-C1)


def lame_from_E(E, nu):
    """Lame parameters from Young's modulus + Poisson ratio (FORMAL_CONTRACT A.1).

    mu = E / (2(1+nu));  lam = E*nu / ((1+nu)(1-2nu)). Elementwise on arrays.
    """
    E = np.asarray(E, dtype=np.float64)
    mu = E / (2.0 * (1.0 + nu))
    lam = E * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    return mu, lam


def load_validated_spec(spec_path):
    """Load a spec JSON and run it through the ceiling validator (Contract C).

    Returns (validated_spec, warnings). The builder consumes `applied` only.
    """
    with open(spec_path) as f:
        raw = json.load(f)
    spec, warnings = validate_spec(raw)
    for w in warnings:
        print(f"[VALIDATOR] {w}")
    return spec, warnings


def build_e_map(applied_spec, ent, solver, counts_out=None):
    """THE single producer of the E-map (FORMAL_CONTRACT Contract A, binding).

    Returns (E_map (n_el,) float64, ent_el2v (n_el,4) int LOCAL, verts
    (n_verts_ent,3) float). Genesis consumes E_map via mu/lam; the knife
    consumes the IDENTICAL array from the npz — no recomputation anywhere.
    Global->local conversion happens exactly once, here (A-C4).

    counts_out: optional list, filled with the per-inclusion captured-tet
    counts (mask.sum(), A-C6) in spec order.
    """
    n_el = ent.n_elements
    el2v_global = solver.elements_i.el2v.to_numpy()                    # (n_elements_scene, 4) GLOBAL
    ent_el2v = el2v_global[ent.el_start : ent.el_start + n_el] - ent.v_start  # LOCAL (A-C4)

    verts = ent.init_positions
    verts = verts.detach().cpu().numpy() if hasattr(verts, "detach") else np.asarray(verts)
    verts = verts.reshape(-1, 3)

    centroids = verts[ent_el2v].mean(axis=1)                           # (n_el, 3) world frame

    E_matrix = float(applied_spec["E_matrix"]["applied"])
    E_map = np.full(n_el, E_matrix, dtype=np.float64)

    # --- Wave B dispatch (Contract E, E-C6: still inside the single producer).
    # Any non-box outer, non-sphere region, or hole role takes the Wave B
    # composer; Wave A specs fall through to the byte-identical sphere loop.
    if _spec_is_wave_b(applied_spec):
        _compose_e_map_wave_b(applied_spec, centroids, verts, E_map, counts_out)
        return E_map, ent_el2v, verts

    # A-I6 sphere interiority: spec frame == world frame (identity map by the
    # Contract-A builder decision: Box pos=(L/2,L/2,L/2), size=(L,L,L)).
    size = np.asarray(applied_spec["dimensions"]["size_m"], dtype=np.float64)
    for i, inc in enumerate(applied_spec.get("inclusions") or []):
        if inc["shape"] != "sphere":
            raise NotImplementedError(f"Wave A supports sphere inclusions only, got {inc['shape']!r}")
        c = np.asarray(inc["pose"]["center_m"], dtype=np.float64)
        r = float(inc["pose"]["radius_m"])
        if not (np.all(c - r >= 0.0) and np.all(c + r <= size)):
            raise AssertionError(
                f"A-I6 violated: inclusion {i} sphere (c={c.tolist()}, r={r}) "
                f"not fully interior to [0, {size.tolist()}] — frame mismatch?"
            )
        mask = np.linalg.norm(centroids - c, axis=1) < r               # analytic centroid mask
        E_map[mask] = float(inc["E"]["applied"])
        if counts_out is not None:
            counts_out.append(int(mask.sum()))

    return E_map, ent_el2v, verts


def write_genesis_internals(E_map, nu, ent, solver):
    """Route-1 internals write, exactly the test3.py pattern (A-C5, A-I4).

    Full-array read-modify-write of solver.elements_i.mu/.lam over the slice
    [el_start : el_start+n_el]; MUST complete strictly before the first
    scene.step() (implicit-solver Hessian freeze, A-C3). Asserts the
    float32-tolerance round-trip (A-I4).
    """
    mu_map, lam_map = lame_from_E(E_map, nu)
    sl = slice(ent.el_start, ent.el_start + ent.n_elements)

    mu_arr = solver.elements_i.mu.to_numpy()
    lam_arr = solver.elements_i.lam.to_numpy()
    mu_arr[sl] = mu_map
    lam_arr[sl] = lam_map
    solver.elements_i.mu.from_numpy(mu_arr)
    solver.elements_i.lam.from_numpy(lam_arr)

    chk_mu = solver.elements_i.mu.to_numpy()[sl]
    chk_lam = solver.elements_i.lam.to_numpy()[sl]
    assert np.allclose(chk_mu, mu_map.astype(np.float32), rtol=1e-6, atol=0.0), \
        "A-I4 violated: mu round-trip mismatch — Genesis never saw the E-map"
    assert np.allclose(chk_lam, lam_map.astype(np.float32), rtol=1e-6, atol=0.0), \
        "A-I4 violated: lam round-trip mismatch — Genesis never saw the E-map"


def fix_bottom_face(ent, verts):
    """Pin the bottom-face vertices (paper BC: 'bottom of the object ... fixed').

    Hard vertex constraints at the initial positions via the verified API
    (research/genesis-api-findings-2026-06-09.md): entity.set_vertex_constraints
    with target_poss=None (uses initial positions) and is_soft_constraint=False
    (directly sets position + zero velocity). Requires
    FEMOptions(enable_vertex_constraints=True). Returns the pinned-vertex count.
    """
    z_min = verts[:, 2].min()
    bottom_idx = np.where(verts[:, 2] <= z_min + BOTTOM_TOL)[0]
    if bottom_idx.size == 0:
        raise AssertionError("no bottom-face vertices found — mesh/frame mismatch")
    ent.set_vertex_constraints(verts_idx_local=bottom_idx.tolist())
    return int(bottom_idx.size)


def settle(scene, ent, n_steps=SETTLE_STEPS_DEFAULT):
    """Run n gravity-settle steps with a per-step NaN guard on positions.

    Returns {steps, solver, dt, nan_detected, nan_step}.
    """
    nan_detected = False
    nan_step = None
    for i in range(n_steps):
        scene.step()
        pos = ent.get_state().pos
        pos = pos.detach().cpu().numpy() if hasattr(pos, "detach") else np.asarray(pos)
        if np.isnan(pos).any():
            nan_detected, nan_step = True, i + 1
            print(f"[SETTLE] NaN detected at step {nan_step}/{n_steps} — aborting settle")
            break
    return {
        "steps": (nan_step if nan_detected else n_steps),
        "solver": "implicit",
        "dt": DT,
        "nan_detected": nan_detected,
        "nan_step": nan_step,
    }


def _initial_maxvolume(size_m):
    """Contract B-C1: V_max = V_OLD * (L/L_OLD)^3, ABSOLUTE m^3 (5e-10 at L=1 cm)."""
    L = float(np.cbrt(np.prod(np.asarray(size_m, dtype=np.float64))))
    return V_OLD * (L / L_OLD) ** 3


def _tuned_maxvolume(v_max, r_min):
    """Contract B.3 tuning rule: V_max <- max(f*V_sphere/N_MIN, V_max/2), strictly decreasing."""
    v_sphere = (4.0 / 3.0) * math.pi * r_min**3
    new_v = max(FILL_FACTOR * v_sphere / N_MIN, v_max / 2.0)
    if new_v >= v_max:  # guarantee monotone progress within the <=4-iteration bound
        new_v = v_max / 2.0
    return new_v


# =============================================================================
# Wave B additive extension (WAVE_B_CONTRACT Contracts D-I; PROBE_NOTES.md)
# =============================================================================

def _spec_is_wave_b(spec):
    """Wave B dispatch predicate: non-box outer, non-sphere region, hole role,
    or a heterogeneous multi-region field (> 1 region — the Fig. 5 entries,
    wave_b_manifest `heterogeneous: true`; Contract F's per-region guards and
    the F-C4 pre-flight direct solve apply to every region).

    Wave A specs (box outer + a SINGLE sphere inclusion, no role key) return
    False and take the original byte-identical code paths everywhere.
    """
    if spec.get("outer_geometry", "box") != "box":
        return True
    regions = spec.get("inclusions") or []
    if len(regions) > 1:  # heterogeneous field (Fig. 5a/5b) — Wave B Contract F
        return True
    return any(inc.get("shape") != "sphere" or inc.get("role", "inclusion") == "hole"
               for inc in regions)


def _outer_factory_mesh(spec, resolution=None):
    """Contract D factory dispatch — geometry_wave_b bakes the spec frame into the vertices.

    resolution (Wave B.1, ADDITIVE): optional K-C4 co-scaled factory kwargs —
    gwb.coscale_params(spec, maxvolume)["params"]; None keeps the shipped
    Wave B factory defaults.
    """
    outer, dims = spec["outer_geometry"], spec["dimensions"]
    kw = dict(resolution or {})
    if outer == "cylinder":
        return gwb.cylinder_outer(dims["radius_m"], dims["height_m"], **kw)
    if outer == "hemisphere":
        return gwb.hemisphere_outer(dims["radius_m"], **kw)  # dome-up by construction (G-C2)
    if outer == "hyperboloid":
        return gwb.hyperboloid_outer(dims["waist_radius_m"], dims["c_m"], dims["height_m"], **kw)
    if outer == "sphere":
        # Wave B.1 Contract M: tangent sphere outer. M-C3 patch smallness
        # (the schema cannot express it): sqrt(2*tau/R) <= 0.5 <=> R >= 8*tau.
        R = float(dims["radius_m"])
        assert R >= 8.0 * gwb.TAU_BC["sphere"], (
            f"M-C3 violated: sphere radius {R:g} m < {8.0 * gwb.TAU_BC['sphere']:g} m "
            "— tangent patch would not be small (sqrt(2*tau/R) > 0.5)"
        )
        return gwb.sphere_outer(R, **kw)
    raise NotImplementedError(f"no Mesh factory for outer_geometry {outer!r}")


def _outer_volume(spec):
    """Per-outer analytic volume (Contract F.1)."""
    outer, dims = spec["outer_geometry"], spec["dimensions"]
    if outer == "box":
        return gwb.volume_box(dims["size_m"])
    if outer == "cylinder":
        return gwb.volume_cylinder(dims["radius_m"], dims["height_m"])
    if outer == "hemisphere":
        return gwb.volume_hemisphere(dims["radius_m"])
    if outer == "hyperboloid":
        r_e = gwb.hyperboloid_end_radius(dims["waist_radius_m"], dims["c_m"], dims["height_m"])
        return gwb.volume_hyperboloid(dims["waist_radius_m"], r_e, dims["height_m"])
    if outer == "sphere":
        return gwb.volume_sphere(dims["radius_m"])  # (4/3)*pi*R^3 — Wave B.1 Contract M/F
    raise NotImplementedError(f"no analytic volume for outer_geometry {outer!r}")


def _region_aabb(region):
    """Analytic AABB (lo, hi) of a region — the cheap D-I2 interiority witness."""
    shape, pose = region["shape"], region["pose"]
    if shape == "sphere":
        c = np.asarray(pose["center_m"], dtype=np.float64)
        r = float(pose["radius_m"])
        return c - r, c + r
    if shape == "cone":
        a = np.asarray(pose["apex_m"], dtype=np.float64)
        b_z, r_b = float(pose["base_z_m"]), float(pose["base_radius_m"])
        lo_z, hi_z = min(a[2], b_z), max(a[2], b_z)
        return (np.array([a[0] - r_b, a[1] - r_b, lo_z]),
                np.array([a[0] + r_b, a[1] + r_b, hi_z]))
    if shape == "torus":
        c = np.asarray(pose["center_m"], dtype=np.float64)
        R, r = float(pose["major_radius_m"]), float(pose["minor_radius_m"])
        return (np.array([c[0] - R - r, c[1] - R - r, c[2] - r]),
                np.array([c[0] + R + r, c[1] + R + r, c[2] + r]))
    if shape == "cake":
        los, his = [], []
        for t in pose["tiers"]:
            cx, cy, z0 = (float(v) for v in t["base_center_m"])
            r, h = float(t["radius_m"]), float(t["height_m"])
            los.append([cx - r, cy - r, z0])
            his.append([cx + r, cy + r, z0 + h])
        return np.min(los, axis=0), np.max(his, axis=0)
    if shape == "blobs":
        los, his = [], []
        for b in pose["blobs"]:
            c = np.asarray(b["center_m"], dtype=np.float64)
            r = float(b["radius_m"])
            los.append(c - r)
            his.append(c + r)
        return np.min(los, axis=0), np.max(his, axis=0)
    raise NotImplementedError(f"no AABB for region shape {shape!r}")


def _compose_e_map_wave_b(applied_spec, centroids, verts, E_map, counts_out):
    """Contract E.3 composition: matrix -> non-hole regions (spec order) -> holes LAST.

    Masks come from geometry_wave_b.region_mask (E-C6 dispatch; sphere formula is
    the byte-identical passthrough). counts_out is filled with mask.sum() per
    region in SPEC order, holes included (F-C3/I-C4). Asserts: D-I2 region-AABB
    interiority; I-C1 hole applied == E_FLOOR; E-C5 k-level codomain.
    """
    lo = verts.min(axis=0) - gwb.TAU_FRAME
    hi = verts.max(axis=0) + gwb.TAU_FRAME
    regions = applied_spec.get("inclusions") or []
    masks = []
    for i, reg in enumerate(regions):
        r_lo, r_hi = _region_aabb(reg)
        if not (np.all(r_lo >= lo) and np.all(r_hi <= hi)):
            raise AssertionError(
                f"D-I2 violated: region {i} ({reg['shape']}) AABB "
                f"[{np.asarray(r_lo).tolist()}, {np.asarray(r_hi).tolist()}] not inside outer AABB "
                f"[{lo.tolist()}, {hi.tolist()}] — frame/units mismatch?"
            )
        masks.append(gwb.region_mask(centroids, reg))

    for reg, mask in zip(regions, masks):           # non-hole inclusions, spec order
        if reg.get("role", "inclusion") != "hole":
            E_map[mask] = float(reg["E"]["applied"])
    for reg, mask in zip(regions, masks):           # holes LAST — holes win (E-C1)
        if reg.get("role", "inclusion") == "hole":
            e_hole = float(reg["E"]["applied"])
            assert e_hole == E_FLOOR, (
                f"I-C1 violated: hole applied E = {e_hole} Pa != E_FLOOR = {E_FLOOR} Pa"
            )
            E_map[mask] = e_hole

    if counts_out is not None:
        counts_out.extend(int(m.sum()) for m in masks)

    # E-C5 k-level codomain assert (generalizes Wave A's two-level A-C6)
    expected = {float(applied_spec["E_matrix"]["applied"])} | {
        float(reg["E"]["applied"]) for reg, m in zip(regions, masks) if int(m.sum()) > 0
    }
    got = set(np.unique(E_map).tolist())
    assert got == expected, (
        f"E-C5 violated: E_map codomain {sorted(got)} != expected {sorted(expected)} "
        "(a region may be fully overwritten, or the matrix fully covered)"
    )


def _preflight_wave_b(spec):
    """Contract F pre-flight: F-C1 initial maxvolume + F-C4 direct solve.

    Returns (v_max, v_regions, v_region_min); holes count as regions (I-C4).
    """
    v_outer = _outer_volume(spec)
    v_max = gwb.initial_maxvolume(v_outer)          # F-C1: linear in V_outer
    regions = spec.get("inclusions") or []
    v_regions = [gwb.region_volume(r) for r in regions]
    v_region_min = min(v_regions) if v_regions else None
    if v_region_min is not None and v_region_min / v_max < N_MIN:
        v_max = FILL_FACTOR * v_region_min / N_MIN  # F-C4 pre-flight direct solve
        print(f"[PREFLIGHT] F-C4 direct solve: maxvolume -> {v_max:.3e} m^3 "
              f"(V_region_min={v_region_min:.3e} m^3)")
    n_budget = v_outer / (FILL_FACTOR * v_max)
    if n_budget > 1e5:
        print(f"[PREFLIGHT] WARNING (F-C5 SOFT): estimated total tets {n_budget:.2e} > 1e5")
    return v_max, v_regions, v_region_min


def _tuned_maxvolume_region(v_max, v_region_min):
    """Contract F.3 tuning rule: V_max <- max(f*V_region_min/N_MIN, V_max/2), strictly decreasing."""
    new_v = max(FILL_FACTOR * float(v_region_min) / N_MIN, v_max / 2.0)
    if new_v >= v_max:  # guarantee monotone progress within the <=4-iteration bound
        new_v = v_max / 2.0
    return new_v


def _assert_sanity_band_wave_b(spec, counts, v_regions, v_max):
    """F-I3 per-region sanity band: [0.3,3] box+sphere, [0.2,5] curved/non-sphere."""
    outer = spec.get("outer_geometry", "box")
    regions = spec.get("inclusions") or []
    for k, (reg, v_reg, n_cap) in enumerate(zip(regions, v_regions, counts)):
        n_est = v_reg / (FILL_FACTOR * v_max)
        band = (gwb.SANITY_BAND_BOX_SPHERE
                if outer == "box" and reg.get("shape") == "sphere"
                else gwb.SANITY_BAND_CURVED)
        ratio = n_cap / n_est
        assert band[0] <= ratio <= band[1], (
            f"F-I3 violated: region {k} ({reg.get('shape')}, "
            f"role={reg.get('role', 'inclusion')}) N_captured/N_est = {ratio:.2f} outside "
            f"[{band[0]}, {band[1]}] (captured={n_cap}, est={n_est:.0f}) — "
            "units error or severe blob overlap?"
        )


def _fix_bottom_wave_b(ent, verts, outer_shape):
    """Contract G bottom-BC picker: z <= z_min + tau, bounded doubling escalation (G-C3).

    Per-shape prior gwb.TAU_BC, escalation cap gwb.TAU_CAP (< one tet edge — can
    never pin a second mesh layer, G-I2), HARD N_pinned >= gwb.N_PIN_MIN (G-C1;
    doubles as the hemisphere dome-up orientation witness, G-C2). The Wave A box
    path keeps fix_bottom_face/BOTTOM_TOL untouched (G-C4). Lifted from the
    probe-verified probe_wave_b_outers.pick_bottom (PROBE_NOTES §6.3).
    Returns (n_pinned, tau_used, escalated).
    """
    z_min = verts[:, 2].min()
    tau = gwb.TAU_BC[outer_shape]
    escalated = False
    idx = np.where(verts[:, 2] <= z_min + tau)[0]
    while idx.size < gwb.N_PIN_MIN and tau < gwb.TAU_CAP:
        tau, escalated = min(2.0 * tau, gwb.TAU_CAP), True
        idx = np.where(verts[:, 2] <= z_min + tau)[0]
    assert idx.size >= gwb.N_PIN_MIN, (
        f"G-C1 violated: N_pinned={idx.size} < {gwb.N_PIN_MIN} at tau={tau:g} "
        f"(shape={outer_shape}; dome-down hemisphere? frame rotated?)"
    )
    ent.set_vertex_constraints(verts_idx_local=idx.tolist())
    return int(idx.size), float(tau), escalated


def _build_scene(spec, maxvolume):
    """One Genesis build attempt: init -> scene -> Box|Mesh -> build -> E-map + counts.

    Returns (scene, ent, solver, E_map, ent_el2v, verts, counts, witness).
    The Box branch is the byte-identical Wave A path (witness is None); the Mesh
    branch (Wave B outers) delegates STL generation to geometry_wave_b, passes
    pos=(0,0,0) + nobisect=False (D-C1/F-C2), and runs the mandatory Contract-D.4
    FRAME WITNESS immediately after scene.build(), before any E-map use.
    """
    import genesis as gs

    gs.destroy()  # no-op if not initialized; required between tuning iterations
    gs.init(backend=gs.gpu)

    scene = gs.Scene(
        sim_options=gs.options.SimOptions(dt=DT, substeps=SUBSTEPS, gravity=GRAVITY),
        fem_options=gs.options.FEMOptions(use_implicit_solver=True, enable_vertex_constraints=True),
        show_viewer=False,
    )
    scene.add_entity(morph=gs.morphs.Plane())

    outer = spec.get("outer_geometry", "box")
    if outer == "box":
        size = tuple(float(s) for s in spec["dimensions"]["size_m"])
        pos = tuple(s / 2.0 for s in size)  # spec frame [0,L]^3 == world frame (Contract A decision)
        ent = scene.add_entity(
            morph=gs.morphs.Box(pos=pos, size=size, maxvolume=maxvolume, nobisect=False),  # B-C2
            material=gs.materials.FEM.Elastic(
                E=float(spec["E_matrix"]["applied"]), nu=float(spec["nu"]), model="linear_corotated"
            ),
        )
        bbox_spec = None
    else:
        # Contract D: the factory bakes the spec frame into the vertices; the STL
        # filename is unique per (entry, maxvolume) (F-C6 — force_retet is a no-op
        # in genesis 1.1.1, PROBE_NOTES §3, so unique names ARE the staleness
        # defense); pos=(0,0,0) makes T_spec->world the identity (D-C1).
        coscale = gwb.coscale_params(spec, maxvolume)  # Wave B.1 K-C4 surface co-scaling
        if coscale["clamped"]:
            print(f"[MESH] K-C5: surface co-scale clamp binds for {outer}: "
                  f"{coscale['params']} (s_surf={coscale['s_surf_m']:.3e} m, "
                  f"h_t={coscale['h_t_m']:.3e} m)")
        factory_mesh = _outer_factory_mesh(spec, resolution=coscale["params"])
        bbox_spec = np.array(factory_mesh.bounds, dtype=np.float64)  # BEFORE STL write (D.1)
        stl_path = gwb.export_outer_stl(factory_mesh, spec["name"], maxvolume)
        print(f"[MESH] {outer} outer -> {stl_path.name} (watertight, spec frame baked)")
        ent = scene.add_entity(
            morph=gs.morphs.Mesh(file=str(stl_path), pos=(0.0, 0.0, 0.0),
                                 nobisect=False, maxvolume=float(maxvolume)),  # D-C1/F-C2
            material=gs.materials.FEM.Elastic(
                E=float(spec["E_matrix"]["applied"]), nu=float(spec["nu"]), model="linear_corotated"
            ),
        )
    scene.build()

    assert ent.n_elements > 12, (
        f"B-I2 canary: n_tets={ent.n_elements} <= 12 — maxvolume silently ignored "
        "(nobisect=False missing?)"
    )

    # Contract D.4 FRAME WITNESS (Mesh outers, mandatory) — immediately after
    # scene.build() and STRICTLY before any E-map use. Order-invariant (AABB).
    witness = None
    if bbox_spec is not None:
        v = ent.init_positions
        v = v.detach().cpu().numpy() if hasattr(v, "detach") else np.asarray(v)
        v = v.reshape(-1, 3)
        lo, hi = v.min(axis=0), v.max(axis=0)
        assert np.allclose(lo, bbox_spec[0], atol=gwb.TAU_FRAME), \
            f"FRAME WITNESS lo FAILED: {lo} vs {bbox_spec[0]} (atol={gwb.TAU_FRAME:g})"
        assert np.allclose(hi, bbox_spec[1], atol=gwb.TAU_FRAME), \
            f"FRAME WITNESS hi FAILED: {hi} vs {bbox_spec[1]} (atol={gwb.TAU_FRAME:g})"
        max_dev = max(np.abs(lo - bbox_spec[0]).max(), np.abs(hi - bbox_spec[1]).max())
        witness = {"bbox_spec": bbox_spec.tolist(),
                   "bbox_world": [lo.tolist(), hi.tolist()],
                   "max_dev_m": float(max_dev), "pass": True}
        print(f"[WITNESS] FRAME WITNESS PASS: world AABB == factory bounds "
              f"(max dev {max_dev:.2e} m <= {gwb.TAU_FRAME:g})")

    counts: list[int] = []
    E_map, ent_el2v, verts = build_e_map(spec, ent, ent.solver, counts_out=counts)
    return scene, ent, ent.solver, E_map, ent_el2v, verts, counts, witness


def _shell_timestamp():
    return subprocess.run(["date", "-Is"], capture_output=True, text=True).stdout.strip()


def _update_build_log(entry_record):
    log = {}
    if BUILD_LOG_PATH.exists():
        with open(BUILD_LOG_PATH) as f:
            log = json.load(f)
    log[entry_record["entry"]] = entry_record
    with open(BUILD_LOG_PATH, "w") as f:
        json.dump(log, f, indent=2)
    print(f"[LOG] build_log.json updated: entry '{entry_record['entry']}'")


def build_entry(spec_path, settle_steps=SETTLE_STEPS_DEFAULT):
    """Full pipeline for one entry. Returns the build-log record."""
    spec, warnings = load_validated_spec(spec_path)
    name = spec["name"]
    if spec["route"] != "fem_internals":
        raise NotImplementedError(f"builder supports route 'fem_internals' only, got {spec['route']!r}")

    is_wave_b = _spec_is_wave_b(spec)  # Wave B dispatch (Contracts D-I); Wave A path is byte-identical
    if is_wave_b:
        r_min = None
        v_max, v_regions, v_region_min = _preflight_wave_b(spec)  # F-C1 + F-C4
    else:
        v_regions = v_region_min = None
        size = spec["dimensions"]["size_m"]
        radii = [float(inc["pose"]["radius_m"]) for inc in (spec.get("inclusions") or [])]
        r_min = min(radii) if radii else None

        v_max = _initial_maxvolume(size)
        if r_min is not None:  # B-C4 pre-flight: conservative lower bound clears N_MIN
            v_sphere_min = (4.0 / 3.0) * math.pi * r_min**3
            assert v_sphere_min / v_max >= N_MIN, (
                f"B-C4 pre-flight failed: V_sphere/V_max = {v_sphere_min / v_max:.1f} < {N_MIN}"
            )

    # --- Wave B.1 adaptive-sizing hook (ADDITIVE, Contracts K/L; K-I4) -------
    # Sits BESIDE the F-C1/F-C4 preflight above: it only refines (never
    # coarsens) the preflight value, bounded below by the TET_CAP floor;
    # r_feat = +inf maps the formula to the SAME value (K-C1 passthrough), so
    # the existing fixed-maxvolume behavior is preserved wherever that holds.
    # The L.2 #1 F-C3-vs-cap refusal predicate fires HERE, before any GPU work.
    sizing = gwb.adaptive_sizing(spec, v_max_preflight=v_max)
    h_target = sizing["target_edge_m"] if sizing["target_edge_m"] is not None else math.inf
    v_max_floor = sizing["v_max_cap_floor_m3"]
    if sizing["v_max_final_m3"] != v_max:
        print(f"[ADAPTIVE] K-C1 sizing: maxvolume {v_max:.3e} -> "
              f"{sizing['v_max_final_m3']:.3e} m^3 "
              f"(r_feat={sizing['feature_min_radius_m']}, target_edge={sizing['target_edge_m']})")
    v_max = sizing["v_max_final_m3"]
    if sizing["cap_bound"]:
        print(f"[ADAPTIVE] LOUD WARNING ({sizing['warning']['code']}): "
              f"{sizing['warning']['message']}")

    import genesis as gs

    scene = ent = solver = E_map = ent_el2v = verts = None
    counts: list[int] = []
    witness = None
    prev_n_el = None
    tuning_iters = 0
    for attempt in range(1 + MAX_TUNING_ITERS):  # initial build + <=4 tuning rebuilds (B.3)
        print(f"[BUILD] attempt {attempt + 1}: maxvolume={v_max:.3e} m^3")
        scene, ent, solver, E_map, ent_el2v, verts, counts, witness = _build_scene(spec, v_max)
        if is_wave_b and prev_n_el is not None:  # F-I4: tuning rebuilds must strictly add tets
            assert ent.n_elements > prev_n_el, (
                f"F-I4 violated: n_tets {prev_n_el} -> {ent.n_elements} did not increase "
                "after a maxvolume shrink — stale tet cache? (F-C6 escalation)"
            )
        prev_n_el = int(ent.n_elements)
        print(f"[BUILD] n_elements={ent.n_elements}, inclusion_tet_counts={counts}")
        if not counts or min(counts) >= N_MIN:
            break
        tuning_iters += 1
        if attempt == MAX_TUNING_ITERS:
            gs.destroy()
            raise AssertionError(
                f"B-C3 still violated after {MAX_TUNING_ITERS} tuning iterations "
                f"(counts={counts}) — STOP: debug geometry/frame (A-I6), not resolution"
            )
        v_max = (_tuned_maxvolume_region(v_max, v_region_min) if is_wave_b
                 else _tuned_maxvolume(v_max, r_min))

    # --- Wave B.1 K-C3 deterministic mean-edge tuning (ADDITIVE) -------------
    # E_mean (the shared K.1 multiset definition) must reach h_target unless
    # the cap floor binds; <= MAX_TUNING_ITERS strictly-decreasing rebuilds.
    e_mean = gwb.mean_tet_edge(verts, ent_el2v)
    edge_iters = 0
    while e_mean > h_target and v_max > v_max_floor and edge_iters < MAX_TUNING_ITERS:
        edge_iters += 1
        v_max = max(v_max * (h_target / e_mean) ** 3, v_max / 2.0, v_max_floor)
        print(f"[ADAPTIVE] K-C3 iter {edge_iters}: E_mean={e_mean:.3e} > "
              f"target {h_target:.3e} -> maxvolume {v_max:.3e} m^3")
        scene, ent, solver, E_map, ent_el2v, verts, counts, witness = _build_scene(spec, v_max)
        assert ent.n_elements > prev_n_el, (
            f"F-I4 violated: n_tets {prev_n_el} -> {ent.n_elements} did not increase "
            "after a maxvolume shrink — stale tet cache? (K-C6)"
        )
        prev_n_el = int(ent.n_elements)
        e_mean = gwb.mean_tet_edge(verts, ent_el2v)
    if e_mean > h_target and v_max > v_max_floor:
        gs.destroy()
        raise AssertionError(
            f"K-C3: E_mean {e_mean:.3e} still > h_target {h_target:.3e} after "
            f"{MAX_TUNING_ITERS} un-capped iterations — STOP: debug geometry/frame, "
            "not resolution (F.3 discipline)"
        )
    sizing = gwb.finalize_adaptive_sizing(sizing, v_max, e_mean)  # measured E_mean + L-V3 warning
    if sizing["cap_bound"]:
        print(f"[ADAPTIVE] LOUD WARNING ({sizing['warning']['code']}): "
              f"{sizing['warning']['message']}")
    assert ent.n_elements <= gwb.TET_CAP, (  # L.2 #2: the cap is NEVER exceeded
        f"L.2 violated: n_elements={ent.n_elements} > TET_CAP={gwb.TET_CAP}"
    )

    # B-I3 sanity band: captured/estimate in [0.3, 3] (catches mm-vs-m unit errors)
    if r_min is not None:
        n_est = (4.0 / 3.0) * math.pi * r_min**3 / (FILL_FACTOR * v_max)
        ratio = min(counts) / n_est
        assert 0.3 <= ratio <= 3.0, (
            f"B-I3 violated: N_captured/N_est = {ratio:.2f} outside [0.3, 3] "
            f"(captured={min(counts)}, est={n_est:.0f}) — units error in r or c?"
        )
    if is_wave_b:  # F-I3 per-region band ([0.3,3] box+sphere, [0.2,5] curved/non-sphere)
        _assert_sanity_band_wave_b(spec, counts, v_regions, v_max)

    # Route-1 internals write — STRICTLY before the first scene.step() (A-C3)
    write_genesis_internals(E_map, float(spec["nu"]), ent, solver)
    n_unique = len(np.unique(E_map))
    print(f"[ROUTE1] mu/lam written + round-trip verified: {n_unique} unique E values "
          f"{sorted(np.unique(E_map).tolist())}")

    # Single-source-of-truth npz: the knife consumes ONLY this (A-C2)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    npz_path = CACHE_DIR / f"{name}_mesh.npz"
    np.savez(npz_path, vertices=verts, tets=ent_el2v, emap=E_map)
    print(f"[CACHE] saved {npz_path} (vertices={verts.shape}, tets={ent_el2v.shape}, emap={E_map.shape})")

    # Bottom face fixed (paper BC), then gravity settle with NaN guard
    if is_wave_b:  # Contract G: per-shape tolerance, bounded escalation, N_pinned >= 8 HARD
        n_fixed, tau_used, bc_escalated = _fix_bottom_wave_b(ent, verts, spec["outer_geometry"])
        print(f"[BC] bottom fixed (Contract G): N_pinned={n_fixed} (>= {gwb.N_PIN_MIN}), "
              f"tau_used={tau_used:g}, escalated={bc_escalated}")
    else:
        n_fixed = fix_bottom_face(ent, verts)
        print(f"[BC] bottom face fixed: {n_fixed} vertices hard-pinned at z~0")
    print(f"[SETTLE] {settle_steps} steps, dt={DT:.5f}, implicit (first kernel compile ~22 s — be patient)")
    settle_info = settle(scene, ent, n_steps=settle_steps)
    nan_detected = settle_info.pop("nan_detected")
    nan_step = settle_info.pop("nan_step")

    # --- Wave B.1 Contract M-C6: sphere no-roll settle witness (ADDITIVE) ----
    settle_witness = None
    if spec.get("outer_geometry", "box") == "sphere" and not nan_detected:
        pos = ent.get_state().pos
        pos = pos.detach().cpu().numpy() if hasattr(pos, "detach") else np.asarray(pos)
        pos = pos.reshape(-1, 3)
        c0 = (verts.min(axis=0) + verts.max(axis=0)) / 2.0   # AABB center, initial
        c1 = (pos.min(axis=0) + pos.max(axis=0)) / 2.0       # AABB center, settled
        xy_drift = float(np.hypot(c1[0] - c0[0], c1[1] - c0[1]))
        z_sag = float(c1[2] - c0[2])
        assert xy_drift <= gwb.DRIFT_TOL, (   # HARD (M-C6; P1 measured 1.45e-7 m)
            f"M-C6 violated: sphere rolled/drifted xy_drift={xy_drift:.3e} m > "
            f"{gwb.DRIFT_TOL:g} m"
        )
        if abs(z_sag) > gwb.DRIFT_TOL:        # SOFT: recorded loudly, not fatal
            print(f"[SETTLE] WARNING (M-C6 SOFT): z_sag {z_sag:.3e} m > {gwb.DRIFT_TOL:g} m")
        settle_witness = {"xy_drift_m": xy_drift, "z_sag_m": z_sag}
        print(f"[SETTLE] sphere no-roll witness: xy_drift={xy_drift:.3e} m "
              f"(<= {gwb.DRIFT_TOL:g}), z_sag={z_sag:.3e} m")

    record = {
        "entry": name,
        "built": True,
        "route": "fem_internals",
        "maxvolume": v_max,
        "tuning_iterations": tuning_iters,
        "n_elements": int(ent.n_elements),
        "n_vertices": int(verts.shape[0]),
        "inclusion_tet_count": (min(counts) if counts else 0),
        "inclusion_tet_counts": counts,
        "n_bottom_fixed_vertices": n_fixed,
        "settle": settle_info,
        "nan_detected": nan_detected,
        "nan_step": nan_step,
        "requested_vs_applied": {
            "E_matrix": spec["E_matrix"],
            "inclusions": [
                {"index": i, "E": inc["E"]} for i, inc in enumerate(spec.get("inclusions") or [])
            ],
            "clamp_warnings": clamp_warnings(warnings),
        },
        "mesh_npz": str(npz_path.relative_to(SAMPLES_DIR.parent)),
        "spec": str(Path(spec_path).resolve().relative_to(SAMPLES_DIR.parent)),
        "timestamp": _shell_timestamp(),
    }
    if is_wave_b:  # additive Wave B record keys (Contracts D/E/G witnesses; I-C9)
        record["outer_geometry"] = spec["outer_geometry"]
        record["regions"] = [{"shape": inc["shape"], "role": inc.get("role", "inclusion")}
                             for inc in (spec.get("inclusions") or [])]
        record["n_unique_E"] = int(n_unique)
        record["frame_witness"] = witness
        record["bottom_bc"] = {"n_pinned": n_fixed, "tau_used": tau_used,
                               "escalated": bc_escalated}
    # Wave B.1 additive record keys (K-C7 sizing decision on EVERY build;
    # K-C5 co-scale report for Mesh outers; M-C6 sphere settle witness)
    record["adaptive_sizing"] = sizing
    coscale = gwb.coscale_params(spec, v_max)  # deterministic in (spec, V_max) — same as built
    if coscale is not None:
        record["surface_coscale"] = coscale
    if settle_witness is not None:
        record["settle_witness"] = settle_witness
    _update_build_log(record)
    gs.destroy()
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description="Genesis Route-1 phantom builder (rung 3-vL Wave A)")
    parser.add_argument("spec", help="path to a sample-spec JSON (samples/specs/*.json)")
    parser.add_argument("--settle-steps", type=int, default=SETTLE_STEPS_DEFAULT,
                        help=f"gravity-settle steps (default {SETTLE_STEPS_DEFAULT})")
    args = parser.parse_args(argv)

    record = build_entry(args.spec, settle_steps=args.settle_steps)
    print(f"[DONE] entry={record['entry']} n_elements={record['n_elements']} "
          f"inclusion_tet_count={record['inclusion_tet_count']} maxvolume={record['maxvolume']:.3e} "
          f"nan_detected={record['nan_detected']}")
    return 1 if record["nan_detected"] else 0


if __name__ == "__main__":
    sys.exit(main())
