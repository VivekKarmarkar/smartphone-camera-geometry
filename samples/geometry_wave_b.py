"""Wave B geometry module — outer-mesh factories, analytic centroid masks, volumes.

Binding contracts (meta/build-rung-3-vl-wave-b-rs8dxo/WAVE_B_CONTRACT.md):
  Contract D — factories bake the SPEC FRAME into the vertices (no later
    translation); every `gs.morphs.Mesh` consumer passes pos=(0,0,0), so
    T_spec->world is identity; watertightness asserted before STL export;
    STL filenames unique per (entry, maxvolume): <entry>_v{maxvolume:.3e}.stl.
  Contract E — pure-numpy closed-form masks on tet centroids, strict `<` on
    the defining inequality, vertical (+z) axes only; the sphere formula is
    the byte-identical passthrough of builder.py's existing mask expression.
  Contract F — per-shape analytic volumes; V_max,0 = V_OLD * V_outer / L_OLD^3
    (linear in outer analytic volume); constants carried verbatim from
    builder.py / Wave A Contract B.
  Contract G — per-shape bottom-BC tolerances TAU_BC, escalation cap TAU_CAP,
    N_PIN_MIN (consumed by the builder/probes; the picker itself stays there).

This module NEVER imports Genesis — it is unit-testable on CPU with numpy
alone:  .venv/bin/python samples/geometry_wave_b.py   (runs the self-tests).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh

SAMPLES_DIR = Path(__file__).resolve().parent
CACHE_DIR = SAMPLES_DIR / "cache"

# --- Contract F constants (carried VERBATIM from builder.py / Contract B) ----
V_OLD = 4e-6          # m^3 — baseline maxvolume at L_OLD
L_OLD = 0.2           # m   — baseline cube edge
FILL_FACTOR = 0.441   # empirical tetgen fill factor
N_MIN = 50            # required captured-tet count per region (F-C3)
MAX_TUNING_ITERS = 4  # tuning-loop bound (F.3)

# --- Contract D / G constants ------------------------------------------------
TAU_FRAME = 1e-6      # m — FRAME WITNESS tolerance per AABB component (D.4)
TAU_BC = {            # m — bottom-BC picker tolerance per outer shape (G.1)
    "box": 1e-6,
    "cylinder": 1e-6,
    "hemisphere": 1e-6,
    "hyperboloid": 1e-4,
}
TAU_CAP = 5e-4        # m — BC-tolerance escalation ceiling (< one tet edge ~6e-4)
N_PIN_MIN = 8         # minimum pinned bottom vertices (G-C1)

# --- Contract F sanity bands (F.1) -------------------------------------------
SANITY_BAND_BOX_SPHERE = (0.3, 3.0)   # Wave A B-I3, unchanged
SANITY_BAND_CURVED = (0.2, 5.0)       # curved outers / non-sphere regions


# =============================================================================
# Contract D — outer-mesh factories (spec frame BAKED into the vertices)
# =============================================================================

def _finalize(mesh, shape_name):
    """Watertightness gate (D-C2) shared by all factories."""
    assert mesh.is_watertight, f"D-C2 violated: {shape_name} factory mesh not watertight"
    return mesh


def cylinder_outer(radius_m, height_m, center_xy=(0.0, 0.0), z_base=0.0, sections=64):
    """Upright cylinder, axis +z through center_xy, base plane at z=z_base.

    Spec frame baked (D-C1): vertices are final; consumers pass pos=(0,0,0).
    """
    mesh = trimesh.creation.cylinder(radius=float(radius_m), height=float(height_m),
                                     sections=int(sections))
    mesh.apply_translation((float(center_xy[0]), float(center_xy[1]),
                            float(z_base) + float(height_m) / 2.0))
    return _finalize(mesh, "cylinder")


def hemisphere_outer(radius_m, center_xy=(0.0, 0.0), z_base=0.0, subdivisions=4):
    """Hemisphere DOME-UP: flat face on z=z_base, apex at z=z_base+R (G-C2).

    icosphere boolean-intersected with an upper half-space box (manifold
    engine — the verified trimesh boolean backend, hetero_tests/test5.py).
    """
    R = float(radius_m)
    sph = trimesh.creation.icosphere(subdivisions=int(subdivisions), radius=R)
    box = trimesh.creation.box(extents=(2.2 * R, 2.2 * R, 1.1 * R))
    box.apply_translation((0.0, 0.0, 0.55 * R))          # box spans z in [0, 1.1R]
    mesh = trimesh.boolean.intersection([sph, box], engine="manifold")
    mesh.apply_translation((float(center_xy[0]), float(center_xy[1]), float(z_base)))
    return _finalize(mesh, "hemisphere")


def hyperboloid_outer(waist_radius_m, c_m, height_m, center_xy=(0.0, 0.0),
                      z_base=0.0, sections=48, n_profile=21):
    """One-sheet hyperboloid of revolution, axis +z, flat caps, waist at mid-height.

    r(zeta) = a*sqrt(1 + (zeta/c)^2) with zeta in [-h/2, +h/2] measured from the
    waist plane; baked so the bottom cap sits at z=z_base. Built with
    trimesh.creation.revolve on a closed (radius, z) profile that starts and
    ends on the axis (probe-verified convention: linestring columns are
    (x=radius, y->z), revolved about the 2D Y axis -> 3D Z axis).

    Defaults sections=48, n_profile=21 keep the surface spacing (~2.0/2.4 mm)
    matched to the F-C1 characteristic tet edge (~2.4 mm at fig4f scale):
    finer surfaces force boundary-conforming tetgen refinement far past the
    F-C5 budget (probe-measured: 65/64 -> 132,732 tets; 21/48 -> near design).
    """
    a, c, h = float(waist_radius_m), float(c_m), float(height_m)
    zeta = np.linspace(-h / 2.0, h / 2.0, int(n_profile))
    r = a * np.sqrt(1.0 + (zeta / c) ** 2)
    z = zeta + z_base + h / 2.0                           # bottom cap at z_base
    linestring = np.vstack([
        [0.0, z[0]],
        np.column_stack([r, z]),
        [0.0, z[-1]],
    ])
    mesh = trimesh.creation.revolve(linestring, sections=int(sections))
    mesh.apply_translation((float(center_xy[0]), float(center_xy[1]), 0.0))
    return _finalize(mesh, "hyperboloid")


def stl_path_for(entry, maxvolume):
    """Unique STL path per (entry, maxvolume) — Contract F-C6 cache-staleness defense."""
    return CACHE_DIR / f"{entry}_v{float(maxvolume):.3e}.stl"


def export_outer_stl(mesh, entry, maxvolume):
    """Write the factory mesh to its unique STL path; returns the path (str-able)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = stl_path_for(entry, maxvolume)
    mesh.export(path)
    return path


# =============================================================================
# Contract E — analytic masks on element centroids (pure numpy, strict `<`)
# =============================================================================

def _xyz(centroids):
    p = np.asarray(centroids, dtype=np.float64).reshape(-1, 3)
    return p[:, 0], p[:, 1], p[:, 2]


def _rho(centroids, cx, cy):
    x, y, _ = _xyz(centroids)
    return np.hypot(x - float(cx), y - float(cy))


def mask_sphere(centroids, center_m, radius_m):
    """E.2(1) — byte-identical passthrough of builder.py's sphere mask expression."""
    c = np.asarray(center_m, dtype=np.float64)
    r = float(radius_m)
    return np.linalg.norm(np.asarray(centroids, dtype=np.float64).reshape(-1, 3) - c,
                          axis=1) < r


def mask_cone(centroids, apex_m, base_z_m, base_radius_m):
    """E.2(2) — right circular cone, VERTICAL axis (E-C4), apex-up or apex-down.

    apex a=(c_x,c_y,a_z); base center (c_x,c_y,b_z) shares x,y (vertical axis);
    t=(z-a_z)/(b_z-a_z); inside iff 0<=t<=1 and rho < r_b*t (strict on rho).
    """
    a = np.asarray(apex_m, dtype=np.float64)
    b_z, r_b = float(base_z_m), float(base_radius_m)
    assert b_z != a[2], "cone degenerate: a_z == b_z"
    assert r_b > 0.0, "cone base radius must be positive"
    _, _, z = _xyz(centroids)
    t = (z - a[2]) / (b_z - a[2])
    return (t >= 0.0) & (t <= 1.0) & (_rho(centroids, a[0], a[1]) < r_b * t)


def mask_torus(centroids, center_m, major_radius_m, minor_radius_m):
    """E.2(3) — ring torus, vertical axis; HARD R > r (E-C2)."""
    c = np.asarray(center_m, dtype=np.float64)
    R, r = float(major_radius_m), float(minor_radius_m)
    assert R > r > 0.0, f"E-C2 violated: need ring torus R > r > 0, got R={R}, r={r}"
    _, _, z = _xyz(centroids)
    return (_rho(centroids, c[0], c[1]) - R) ** 2 + (z - c[2]) ** 2 < r ** 2


def assert_disjoint_tiers(tiers):
    """E-C3 HARD: cake tier z-intervals [z_i, z_i+h_i) pairwise disjoint."""
    iv = []
    for t in tiers:
        z0, h = float(t["base_center_m"][2]), float(t["height_m"])
        assert h > 0.0, "cake tier height must be positive"
        iv.append((z0, z0 + h))
    iv.sort()
    for (lo0, hi0), (lo1, _) in zip(iv, iv[1:]):
        assert hi0 <= lo1, f"E-C3 violated: tier z-intervals overlap ({hi0} > {lo1})"


def mask_cake(centroids, tiers):
    """E.2(4) — stacked-cylinder cake: OR of half-open z-slabs x open disks.

    tiers: sequence of {"base_center_m": (x,y,z), "radius_m": r, "height_m": h}.
    """
    assert_disjoint_tiers(tiers)
    _, _, z = _xyz(centroids)
    mask = np.zeros(z.shape, dtype=bool)
    for t in tiers:
        cx, cy, z0 = (float(v) for v in t["base_center_m"])
        r, h = float(t["radius_m"]), float(t["height_m"])
        mask |= (z >= z0) & (z < z0 + h) & (_rho(centroids, cx, cy) < r)
    return mask


def mask_blobs(centroids, blobs):
    """E.2(5) — union of spheres. blobs: sequence of {"center_m", "radius_m"}."""
    n = np.asarray(centroids, dtype=np.float64).reshape(-1, 3).shape[0]
    mask = np.zeros(n, dtype=bool)
    for b in blobs:
        mask |= mask_sphere(centroids, b["center_m"], b["radius_m"])
    return mask


def region_mask(centroids, region):
    """E.2(6) — single dispatch for any region, INCLUDING role:'hole' regions.

    A hole is not a new geometry: its mask is exactly its shape's formula
    (semantics — applied LAST, holes win — live in the E-map composer, E-C1).
    region: {"shape": ..., "pose": {...}, ["role": "inclusion"|"hole"]}.
    """
    shape, pose = region["shape"], region["pose"]
    if shape == "sphere":
        return mask_sphere(centroids, pose["center_m"], pose["radius_m"])
    if shape == "cone":
        return mask_cone(centroids, pose["apex_m"], pose["base_z_m"], pose["base_radius_m"])
    if shape == "torus":
        return mask_torus(centroids, pose["center_m"], pose["major_radius_m"],
                          pose["minor_radius_m"])
    if shape == "cake":
        return mask_cake(centroids, pose["tiers"])
    if shape == "blobs":
        return mask_blobs(centroids, pose["blobs"])
    raise NotImplementedError(f"unknown region shape {shape!r}")


# =============================================================================
# Contract F — analytic volumes and the maxvolume rule
# =============================================================================

def volume_box(size_m):
    sx, sy, sz = (float(s) for s in size_m)
    return sx * sy * sz


def volume_cylinder(radius_m, height_m):
    return math.pi * float(radius_m) ** 2 * float(height_m)


def volume_hemisphere(radius_m):
    return (2.0 / 3.0) * math.pi * float(radius_m) ** 3


def volume_hyperboloid(waist_radius_m, end_radius_m, height_m):
    """F.1 closed form: V = (pi*h/3)(2*r_w^2 + r_e^2); equals pi*r^2*h when r_e == r_w."""
    r_w, r_e, h = float(waist_radius_m), float(end_radius_m), float(height_m)
    return (math.pi * h / 3.0) * (2.0 * r_w ** 2 + r_e ** 2)


def hyperboloid_end_radius(waist_radius_m, c_m, height_m):
    """r(h/2) = a*sqrt(1+(h/(2c))^2) — end-cap radius of the symmetric factory mesh."""
    a, c, h = float(waist_radius_m), float(c_m), float(height_m)
    return a * math.sqrt(1.0 + (h / (2.0 * c)) ** 2)


def volume_sphere(radius_m):
    return (4.0 / 3.0) * math.pi * float(radius_m) ** 3


def volume_cone(base_radius_m, height_m):
    return math.pi * float(base_radius_m) ** 2 * float(height_m) / 3.0


def volume_torus(major_radius_m, minor_radius_m):
    R, r = float(major_radius_m), float(minor_radius_m)
    assert R > r > 0.0, f"E-C2 violated: need ring torus R > r > 0, got R={R}, r={r}"
    return 2.0 * math.pi ** 2 * R * r ** 2


def volume_cake(tiers):
    assert_disjoint_tiers(tiers)
    return sum(math.pi * float(t["radius_m"]) ** 2 * float(t["height_m"]) for t in tiers)


def volume_blobs(blobs):
    return sum(volume_sphere(b["radius_m"]) for b in blobs)


def region_volume(region):
    """Per-region analytic volume dispatch (holes counted exactly like inclusions, I-C4)."""
    shape, pose = region["shape"], region["pose"]
    if shape == "sphere":
        return volume_sphere(pose["radius_m"])
    if shape == "cone":
        h = abs(float(pose["base_z_m"]) - float(pose["apex_m"][2]))
        return volume_cone(pose["base_radius_m"], h)
    if shape == "torus":
        return volume_torus(pose["major_radius_m"], pose["minor_radius_m"])
    if shape == "cake":
        return volume_cake(pose["tiers"])
    if shape == "blobs":
        return volume_blobs(pose["blobs"])
    raise NotImplementedError(f"unknown region shape {shape!r}")


def initial_maxvolume(v_outer):
    """F-C1: V_max,0 = V_OLD * V_outer / L_OLD^3 — linear in outer analytic volume."""
    return V_OLD * float(v_outer) / L_OLD ** 3


# =============================================================================
# Wave B.1 additive extension — Contracts J/K/L/M
# (meta/build-rung-3-vl-wave-b-1ny9q0v/WAVE_B1_CONTRACT.md; NO Genesis here)
# =============================================================================

TET_CAP = 350_000                  # tets/entry — FROZEN from P2 measured data (L.1)
REFUSAL_RATIO = TET_CAP / N_MIN    # = 7000 — F-C3-vs-cap HARD refusal predicate (L.2 #1)
SIX_SQRT2 = 6.0 * math.sqrt(2.0)   # V_REG(a) = a^3 / (6*sqrt(2)) (K.1)
DRIFT_TOL = 1e-4                   # m — sphere no-roll bound (M-C6; P1 measured 1.45e-7)
TAU_BC["sphere"] = 5e-4            # m — FROZEN sphere tau prior == TAU_CAP (M.1/M-C2; P1: 62 pinned)


def sphere_outer(radius_m, subdivisions=4):
    """Contract M factory: full sphere TANGENT to the plane, spec frame baked.

    trimesh icosphere of radius R, translated so the FACETED AABB has
    z_min == 0 exactly (center lands at (0, 0, ~R) — within the chordal
    deficit, <= 0.21% R at subdivisions >= 3); tangency is baked into the
    vertices (M-C5), consumers pass pos=(0,0,0) (D-C1). subdivisions is the
    K-C4 co-scaled knob, clamp [3, 6]; watertight gate (D-C2); volume rule
    mesh.volume / ((4/3)*pi*R^3) > 0.99 (M-C4).
    """
    R = float(radius_m)
    s = int(subdivisions)
    assert 3 <= s <= 6, f"K-C4/M violated: sphere subdivisions {s} outside [3, 6]"
    mesh = trimesh.creation.icosphere(subdivisions=s, radius=R)
    mesh.apply_translation((0.0, 0.0, -float(mesh.bounds[0][2])))  # z_min == 0 exactly
    assert mesh.bounds[0][2] == 0.0, "sphere tangency not baked (z_min != 0)"
    ratio = mesh.volume / volume_sphere(R)
    assert ratio > 0.99, f"M-C4 violated: faceted/analytic volume {ratio:.4f} <= 0.99"
    return _finalize(mesh, "sphere")


def outer_volume(spec):
    """Per-outer analytic volume dispatch on a SPEC (F.1, + Contract M sphere)."""
    outer, dims = spec.get("outer_geometry", "box"), spec["dimensions"]
    if outer == "box":
        return volume_box(dims["size_m"])
    if outer == "cylinder":
        return volume_cylinder(dims["radius_m"], dims["height_m"])
    if outer == "hemisphere":
        return volume_hemisphere(dims["radius_m"])
    if outer == "hyperboloid":
        r_e = hyperboloid_end_radius(dims["waist_radius_m"], dims["c_m"], dims["height_m"])
        return volume_hyperboloid(dims["waist_radius_m"], r_e, dims["height_m"])
    if outer == "sphere":
        return volume_sphere(dims["radius_m"])     # (4/3)*pi*R^3 — Contract M.1
    raise NotImplementedError(f"no analytic volume for outer_geometry {outer!r}")


def region_feature_min_radius(region):
    """Contract J.2 — per-region smallest-feature HALF-WIDTH, dispatched on shape.

    sphere: r; blobs: min r_j; torus: r_minor; cake: min_i min(r_i, h_i/2);
    cone: min(r_b, h)/3 (tip scale = local radius at one-third depth from the
    apex — the apical third is intentionally sub-resolution, a STATED
    convention, J.2). Unknown shape => NotImplementedError (J-C1, loud).
    """
    shape, pose = region["shape"], region["pose"]
    if shape == "sphere":
        return float(pose["radius_m"])
    if shape == "blobs":
        return min(float(b["radius_m"]) for b in pose["blobs"])
    if shape == "torus":
        return float(pose["minor_radius_m"])
    if shape == "cake":
        return min(min(float(t["radius_m"]), float(t["height_m"]) / 2.0)
                   for t in pose["tiers"])
    if shape == "cone":
        h = abs(float(pose["base_z_m"]) - float(pose["apex_m"][2]))
        return min(float(pose["base_radius_m"]), h) / 3.0
    raise NotImplementedError(f"no feature_min_radius for region shape {shape!r}")


def feature_min_radius(spec):
    """Contract J — per-SPEC minimum over ALL regions incl. holes; +inf if none.

    THE one implementation site (J-C1/J-I1): builder and verify_wave_b1 both
    import this; no second definition anywhere.
    """
    regions = spec.get("inclusions") or []
    if not regions:
        return math.inf
    return min(region_feature_min_radius(r) for r in regions)


def preflight_maxvolume(spec):
    """Contract F pre-flight reproduced spec-side: F-C1, then the F-C4 direct solve."""
    v_max = initial_maxvolume(outer_volume(spec))
    regions = spec.get("inclusions") or []
    if regions:
        v_region_min = min(region_volume(r) for r in regions)
        if v_region_min / v_max < N_MIN:
            v_max = FILL_FACTOR * v_region_min / N_MIN
    return v_max


def mean_tet_edge(vertices, tets):
    """K.1 binding E_mean: mean of the 6*n_tets per-tet edge multiset (npz arrays).

    Shared edges are weighted by incidence — THE one definition used by both
    the builder and verify_wave_b1 (K-I2). Pure numpy, deterministic.
    """
    v = np.asarray(vertices, dtype=np.float64).reshape(-1, 3)
    t = np.asarray(tets, dtype=np.int64).reshape(-1, 4)
    lens = [np.linalg.norm(v[t[:, a]] - v[t[:, b]], axis=1)
            for a, b in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))]
    return float(np.concatenate(lens).mean())


def surface_target_spacing(v_max):
    """h_t = (6*sqrt(2) * V_max)^(1/3) — regular tet edge at the final maxvolume (K.1)."""
    return (SIX_SQRT2 * float(v_max)) ** (1.0 / 3.0)


def coscale_params(spec, v_max):
    """K-C4 surface co-scaling: deterministic factory resolution from (spec dims, V_max).

    Returns None for box outers (no STL); else
    {"outer", "h_t_m", "params", "s_surf_m", "clamped"} where params feeds the
    factory kwargs verbatim. A binding clamp is REPORTED (clamped: True), never
    silent (K-C5); the resulting facet spacing s_surf is the coarsest of the
    shape's surface spacings.
    """
    outer, dims = spec.get("outer_geometry", "box"), spec["dimensions"]
    if outer == "box":
        return None
    h_t = surface_target_spacing(v_max)

    def _clamp(raw, lo, hi):
        return max(lo, min(hi, raw))

    if outer == "cylinder":
        R = float(dims["radius_m"])
        raw = math.ceil(2.0 * math.pi * R / h_t)
        sections = _clamp(raw, 32, 512)
        params, s_surf, clamped = {"sections": sections}, 2.0 * math.pi * R / sections, sections != raw
    elif outer in ("hemisphere", "sphere"):
        R = float(dims["radius_m"])
        raw = math.ceil(math.log2(1.0515 * R / h_t))   # icosahedron edge ~1.0515R, halved per level
        subdivisions = _clamp(raw, 3, 6)
        params = {"subdivisions": subdivisions}
        s_surf, clamped = 1.0515 * R / 2.0 ** subdivisions, subdivisions != raw
    elif outer == "hyperboloid":
        r_e = hyperboloid_end_radius(dims["waist_radius_m"], dims["c_m"], dims["height_m"])
        h = float(dims["height_m"])
        raw_s = math.ceil(2.0 * math.pi * r_e / h_t)
        raw_n = math.ceil(h / h_t) + 1
        sections = _clamp(raw_s, 24, 256)
        n_profile = _clamp(raw_n, 11, 257)
        params = {"sections": sections, "n_profile": n_profile}
        s_surf = max(2.0 * math.pi * r_e / sections, h / (n_profile - 1))
        clamped = sections != raw_s or n_profile != raw_n
    else:
        raise NotImplementedError(f"no surface co-scaling for outer_geometry {outer!r}")
    return {"outer": outer, "h_t_m": h_t, "params": params,
            "s_surf_m": float(s_surf), "clamped": bool(clamped)}


def cap_bound_warning(r_feat, v_max_feat, n_est_uncapped, v_max_final, elements_across):
    """The EXACT L.3 loud-warning object — the single message-template site."""
    n_est = int(round(n_est_uncapped))
    return {
        "code": "ADAPTIVE_SIZING_CAP_BOUND",
        "tet_cap": TET_CAP,
        "n_est_uncapped": n_est,
        "message": (
            f"feature_min_radius {r_feat:.2e} m wants maxvolume {v_max_feat:.3e} m^3 "
            f"(~{n_est} tets) but TET_CAP={TET_CAP} binds; built at {v_max_final:.3e} m^3. "
            f"Elements across the smallest feature: {elements_across:.1f} < 3.0 target "
            "may be missed. CAP TAKES PRECEDENCE (WAVE_B1_CONTRACT L.2)."
        ),
    }


def adaptive_sizing(spec, v_max_preflight=None):
    """Contracts K-C1 + L.2/L.3: the full pre-build sizing decision record.

    V_max_final = max(min(V_max_preflight, (r_feat/3)^3/(6*sqrt(2))),
                      V_outer/(FILL_FACTOR*TET_CAP)).
    Returns the additive build_log `adaptive_sizing` dict (exact L.3 schema);
    mean_tet_edge_m / elements_across_min_feature stay None until
    finalize_adaptive_sizing() fills them post-build. Raises ValueError on the
    L.2 #1 F-C3-vs-cap refusal predicate BEFORE any GPU work. r_feat = +inf
    (no regions) => the F-C1/F-C4 preflight value stands unchanged (K-C1);
    infinite fields are recorded as None (JSON-safe).
    """
    v_outer = outer_volume(spec)
    regions = spec.get("inclusions") or []
    if regions:
        v_region_min = min(region_volume(r) for r in regions)
        ratio = v_outer / v_region_min
        if ratio > REFUSAL_RATIO:
            raise ValueError(
                f"unbuildable: region volume ratio {ratio:.0f} > {REFUSAL_RATIO:.0f} "
                "— redesign the spec"
            )
    if v_max_preflight is None:
        v_max_preflight = preflight_maxvolume(spec)
    v_max_preflight = float(v_max_preflight)

    r_feat = feature_min_radius(spec)
    h_target = r_feat / 3.0
    v_max_feat = (h_target ** 3) / SIX_SQRT2 if math.isfinite(r_feat) else math.inf
    v_max_floor = v_outer / (FILL_FACTOR * TET_CAP)
    v_max_adaptive = min(v_max_preflight, v_max_feat)   # refine-only (K-C2)
    v_max_final = max(v_max_adaptive, v_max_floor)
    cap_bound = v_max_final > v_max_feat                # L-V3 definition

    warning = None
    if cap_bound:
        n_est_uncapped = v_outer / (FILL_FACTOR * v_max_adaptive)
        # predicted elements-across at the capped size: expected mean edge
        # ~ FILL_FACTOR^(1/3) * h_t (K.1 designed slack); the builder replaces
        # this with the MEASURED value via finalize_adaptive_sizing().
        predicted = r_feat / (FILL_FACTOR ** (1.0 / 3.0) * surface_target_spacing(v_max_final))
        warning = cap_bound_warning(r_feat, v_max_feat, n_est_uncapped, v_max_final, predicted)

    return {
        "feature_min_radius_m": (r_feat if math.isfinite(r_feat) else None),
        "target_edge_m": (h_target if math.isfinite(h_target) else None),
        "v_max_feature_m3": (v_max_feat if math.isfinite(v_max_feat) else None),
        "v_max_preflight_m3": v_max_preflight,
        "v_max_cap_floor_m3": v_max_floor,
        "v_max_final_m3": v_max_final,
        "mean_tet_edge_m": None,
        "elements_across_min_feature": None,
        "cap_bound": bool(cap_bound),
        "warning": warning,
    }


def finalize_adaptive_sizing(sizing, v_max_final, mean_tet_edge_m):
    """Post-build completion of the L.3 record (after any K-C3 tuning).

    Fills the MEASURED mean_tet_edge_m and elements_across_min_feature,
    re-derives cap_bound from the FINAL maxvolume, and regenerates the warning
    through the single template site so warning <=> cap_bound (L-V3) holds by
    construction. Returns a new dict; the input is not mutated.
    """
    rec = dict(sizing)
    rec["v_max_final_m3"] = float(v_max_final)
    rec["mean_tet_edge_m"] = float(mean_tet_edge_m)
    r_feat, v_max_feat = rec["feature_min_radius_m"], rec["v_max_feature_m3"]
    if r_feat is None or v_max_feat is None:    # no regions: no feature constraint
        rec["elements_across_min_feature"] = None
        rec["cap_bound"] = False
        rec["warning"] = None
        return rec
    elements_across = r_feat / float(mean_tet_edge_m)
    rec["elements_across_min_feature"] = elements_across
    cap_bound = float(v_max_final) > v_max_feat
    rec["cap_bound"] = bool(cap_bound)
    if cap_bound:
        # back out V_outer from the floor (floor = V_outer/(f*TET_CAP)) — single-source arithmetic
        v_outer = rec["v_max_cap_floor_m3"] * FILL_FACTOR * TET_CAP
        n_est_uncapped = v_outer / (FILL_FACTOR * min(rec["v_max_preflight_m3"], v_max_feat))
        rec["warning"] = cap_bound_warning(r_feat, v_max_feat, n_est_uncapped,
                                           float(v_max_final), elements_across)
    else:
        rec["warning"] = None
    return rec


def adaptive_maxvolume(spec):
    """Punch-list entry point: (V_max_final, capped: bool, warning message | None)."""
    rec = adaptive_sizing(spec)
    msg = rec["warning"]["message"] if rec["warning"] else None
    return rec["v_max_final_m3"], bool(rec["cap_bound"]), msg


# =============================================================================
# Self-tests — plain numpy asserts, NO Genesis (run: this file as __main__)
# =============================================================================

def _self_test():
    rng = np.random.default_rng(7)

    # --- sphere mask: byte-identical behavior vs builder.py's expression ----
    pts = rng.uniform(-0.02, 0.02, size=(200_000, 3))
    c, r = np.array([0.003, -0.002, 0.001]), 0.0075
    ref = np.linalg.norm(pts - c, axis=1) < r          # builder.py line, verbatim
    assert np.array_equal(mask_sphere(pts, c, r), ref), "sphere passthrough mismatch"
    # strict <: a point exactly on the surface is excluded (dyadic-exact values)
    assert not mask_sphere(np.array([[0.5, 0.0, 0.0]]), (0.0, 0.0, 0.0), 0.5)[0], \
        "sphere boundary must be excluded (strict <)"

    # --- cone mask: apex-up AND apex-down, t in [0,1], strict rho ------------
    apex_up = dict(apex_m=(0.0, 0.0005, 0.007), base_z_m=-0.002, base_radius_m=0.0045)
    assert mask_cone(np.array([[0.0, 0.0005, 0.002]]), **apex_up)[0]       # on axis, inside
    assert not mask_cone(np.array([[0.0, 0.0005, 0.008]]), **apex_up)[0]   # above apex (t<0)
    assert not mask_cone(np.array([[0.0, 0.0005, -0.003]]), **apex_up)[0]  # below base (t>1)
    # at t=0.5 radius bound is r_b/2: just inside passes, on-boundary fails
    z_mid = 0.007 + 0.5 * (-0.002 - 0.007)
    assert mask_cone(np.array([[0.00224, 0.0005, z_mid]]), **apex_up)[0]
    assert not mask_cone(np.array([[0.00225, 0.0005, z_mid]]), **apex_up)[0]
    apex_dn = dict(apex_m=(0.0, 0.0, -0.002), base_z_m=0.007, base_radius_m=0.0045)
    assert mask_cone(np.array([[0.0, 0.0, 0.003]]), **apex_dn)[0]          # same cone flipped
    # volume consistency (MC): cone volume = pi r^2 h / 3
    box_lo, box_hi = np.array([-0.005, -0.0045, -0.002]), np.array([0.005, 0.0055, 0.007])
    mc = rng.uniform(box_lo, box_hi, size=(400_000, 3))
    v_box = float(np.prod(box_hi - box_lo))
    v_mc = mask_cone(mc, **apex_up).mean() * v_box
    v_an = volume_cone(0.0045, 0.009)
    assert abs(v_mc - v_an) / v_an < 0.02, f"cone MC volume off: {v_mc} vs {v_an}"

    # --- torus mask + R>r guard ----------------------------------------------
    tc, R, rr = (0.0, 0.0, 0.005), 0.006, 0.003
    assert mask_torus(np.array([[0.006, 0.0, 0.005]]), tc, R, rr)[0]       # tube center
    assert not mask_torus(np.array([[0.0, 0.0, 0.005]]), tc, R, rr)[0]     # donut hole
    assert not mask_torus(np.array([[0.0091, 0.0, 0.005]]), tc, R, rr)[0]  # just outside
    # strict <: exact-boundary point excluded (dyadic-exact: (0.75-0.5)^2 == 0.25^2)
    assert not mask_torus(np.array([[0.75, 0.0, 0.0]]), (0.0, 0.0, 0.0), 0.5, 0.25)[0]
    try:
        mask_torus(np.zeros((1, 3)), tc, 0.003, 0.006)
        raise SystemExit("E-C2 R>r guard FAILED to fire")
    except AssertionError:
        pass
    box_lo = np.array([-0.009, -0.009, 0.002])
    box_hi = np.array([0.009, 0.009, 0.008])
    mc = rng.uniform(box_lo, box_hi, size=(400_000, 3))
    v_mc = mask_torus(mc, tc, R, rr).mean() * float(np.prod(box_hi - box_lo))
    v_an = volume_torus(R, rr)
    assert abs(v_mc - v_an) / v_an < 0.02, f"torus MC volume off: {v_mc} vs {v_an}"

    # --- cake mask: half-open tiers, disjointness guard ----------------------
    tiers = [
        {"base_center_m": (0.0, 0.0, -0.001), "radius_m": 0.005, "height_m": 0.0045},
        {"base_center_m": (0.0, 0.0, 0.0035), "radius_m": 0.003, "height_m": 0.005},
    ]
    assert mask_cake(np.array([[0.004, 0.0, 0.001]]), tiers)[0]            # bottom tier
    assert mask_cake(np.array([[0.0029, 0.0, 0.006]]), tiers)[0]           # top tier
    assert not mask_cake(np.array([[0.004, 0.0, 0.006]]), tiers)[0]        # outside top radius
    # z=0.0035 belongs to the TOP tier only (half-open [z0, z0+h))
    assert mask_cake(np.array([[0.0029, 0.0, 0.0035]]), tiers)[0]
    assert not mask_cake(np.array([[0.004, 0.0, 0.0035]]), tiers)[0]
    try:
        assert_disjoint_tiers([
            {"base_center_m": (0, 0, 0.0), "radius_m": 1, "height_m": 0.002},
            {"base_center_m": (0, 0, 0.001), "radius_m": 1, "height_m": 0.002},
        ])
        raise SystemExit("E-C3 disjoint-tier guard FAILED to fire")
    except AssertionError:
        pass
    box_lo, box_hi = np.array([-0.005, -0.005, -0.001]), np.array([0.005, 0.005, 0.0085])
    mc = rng.uniform(box_lo, box_hi, size=(400_000, 3))
    v_mc = mask_cake(mc, tiers).mean() * float(np.prod(box_hi - box_lo))
    v_an = volume_cake(tiers)
    assert abs(v_mc - v_an) / v_an < 0.02, f"cake MC volume off: {v_mc} vs {v_an}"

    # --- blobs mask: union + summed volume -----------------------------------
    blobs = [
        {"center_m": (-0.005, 0.010, 0.028), "radius_m": 0.0065},
        {"center_m": (-0.007, -0.010, 0.027), "radius_m": 0.0075},
        {"center_m": (-0.004, 0.001, 0.013), "radius_m": 0.006},
    ]
    assert mask_blobs(np.array([[-0.005, 0.010, 0.028]]), blobs)[0]
    assert mask_blobs(np.array([[-0.004, 0.001, 0.013]]), blobs)[0]
    assert not mask_blobs(np.array([[0.03, 0.03, 0.03]]), blobs)[0]
    box_lo, box_hi = np.array([-0.0145, -0.0175, 0.007]), np.array([0.002, 0.0165, 0.0345])
    mc = rng.uniform(box_lo, box_hi, size=(400_000, 3))
    v_mc = mask_blobs(mc, blobs).mean() * float(np.prod(box_hi - box_lo))
    v_an = volume_blobs(blobs)   # these 3 blobs are pairwise disjoint (F-C8)
    assert abs(v_mc - v_an) / v_an < 0.02, f"blobs MC volume off: {v_mc} vs {v_an}"

    # --- region_mask / region_volume dispatch (incl. role:'hole') ------------
    hole = {"shape": "cylinder", "pose": {}}
    try:
        region_mask(np.zeros((1, 3)), hole)
        raise SystemExit("region_mask dispatch must reject unknown shapes")
    except NotImplementedError:
        pass
    reg = {"shape": "sphere", "role": "hole", "pose": {"center_m": c, "radius_m": r}}
    assert np.array_equal(region_mask(pts, reg), ref), "hole mask != its shape's formula"
    assert abs(region_volume(reg) - volume_sphere(r)) < 1e-18
    cone_reg = {"shape": "cone", "pose": {"apex_m": (0, 0.0005, 0.007), "base_z_m": -0.002,
                                          "base_radius_m": 0.0045}}
    assert abs(region_volume(cone_reg) - volume_cone(0.0045, 0.009)) < 1e-18

    # --- volumes: closed forms + degeneracy + maxvolume rule ------------------
    assert abs(volume_cylinder(0.055, 0.032) - math.pi * 0.055**2 * 0.032) < 1e-18
    assert abs(volume_hemisphere(0.04) - (2/3) * math.pi * 0.04**3) < 1e-18
    # hyperboloid degenerates to the cylinder when r_e == r_w (F.1 check)
    assert abs(volume_hyperboloid(0.01, 0.01, 0.03) - volume_cylinder(0.01, 0.03)) < 1e-18
    # hyperboloid closed form == numeric integral of pi*r(z)^2
    a_h, c_h, h_h = 0.018, 0.015, 0.040
    zz = np.linspace(-h_h / 2, h_h / 2, 200_001)
    v_num = np.trapezoid(math.pi * a_h**2 * (1 + (zz / c_h) ** 2), zz)
    v_cf = volume_hyperboloid(a_h, hyperboloid_end_radius(a_h, c_h, h_h), h_h)
    assert abs(v_num - v_cf) / v_cf < 1e-9, f"hyperboloid closed form off: {v_cf} vs {v_num}"
    # F-C1: linear scaling; reproduces Wave A at the baseline cube
    assert abs(initial_maxvolume(L_OLD**3) - V_OLD) < 1e-21
    assert abs(initial_maxvolume(0.02**3) - V_OLD * (0.02 / L_OLD) ** 3) < 1e-24

    # --- factories: watertight, baked frame, faceted volume close to analytic -
    cyl = cylinder_outer(0.055, 0.032)
    assert np.allclose(cyl.bounds, [[-0.055, -0.055, 0.0], [0.055, 0.055, 0.032]],
                       atol=1e-12), f"cylinder frame not baked: {cyl.bounds}"
    assert cyl.volume / volume_cylinder(0.055, 0.032) > 0.99

    hemi = hemisphere_outer(0.040)
    b = hemi.bounds
    assert abs(b[0, 2]) < 1e-9 and abs(b[1, 2] - 0.040) < 1e-6, \
        f"hemisphere not flat-face-down/dome-up: {b}"   # G-C2 orientation, baked
    assert np.allclose(b[0, :2], -0.040, atol=1e-4) and np.allclose(b[1, :2], 0.040, atol=1e-4)
    assert hemi.volume / volume_hemisphere(0.040) > 0.99
    # flat face: many vertices exactly on z=0 (the future BC disk)
    assert (hemi.vertices[:, 2] < 1e-9).sum() >= N_PIN_MIN

    r_e = hyperboloid_end_radius(0.018, 0.015, 0.040)
    hyp = hyperboloid_outer(0.018, 0.015, 0.040)     # baked: z in [0, 0.040]
    assert np.allclose(hyp.bounds, [[-r_e, -r_e, 0.0], [r_e, r_e, 0.040]], atol=1e-12), \
        f"hyperboloid frame not baked: {hyp.bounds}"
    assert hyp.volume / volume_hyperboloid(0.018, r_e, 0.040) > 0.99
    # waist sanity: the narrowest section radius ~ a at mid-height
    mid = hyp.vertices[np.abs(hyp.vertices[:, 2] - 0.020) < 1e-6]
    assert mid.size and abs(np.hypot(mid[:, 0], mid[:, 1]).min() - 0.018) < 1e-9

    # --- STL path uniqueness (F-C6) -------------------------------------------
    p1 = stl_path_for("fig4e_cylinder_hole_inclusion", 1.5206e-7)
    p2 = stl_path_for("fig4e_cylinder_hole_inclusion", 7.603e-8)
    assert p1 != p2 and p1.suffix == ".stl" and p1.parent == CACHE_DIR

    print("[SELF-TEST] geometry_wave_b: ALL PASS (masks, volumes, factories, paths)")


def _self_test_wave_b1():
    """Wave B.1 self-tests (Contracts J/K/L/M) — plain numpy, NO Genesis."""
    import json

    # --- Contract J: per-shape feature_min_radius dispatch -------------------
    assert region_feature_min_radius(
        {"shape": "sphere", "pose": {"radius_m": 0.002}}) == 0.002
    assert region_feature_min_radius(
        {"shape": "blobs", "pose": {"blobs": [{"radius_m": 0.002}, {"radius_m": 0.0015}]}}
    ) == 0.0015
    assert region_feature_min_radius(
        {"shape": "torus", "pose": {"major_radius_m": 0.006, "minor_radius_m": 0.003}}
    ) == 0.003
    # cake: thin radially OR vertically (half-height) — both arms
    assert region_feature_min_radius(
        {"shape": "cake", "pose": {"tiers": [
            {"base_center_m": (0, 0, 0.0), "radius_m": 0.005, "height_m": 0.0045},
            {"base_center_m": (0, 0, 0.005), "radius_m": 0.003, "height_m": 0.005},
        ]}}) == 0.0045 / 2.0
    assert region_feature_min_radius(
        {"shape": "cake", "pose": {"tiers": [
            {"base_center_m": (0, 0, 0.0), "radius_m": 0.001, "height_m": 0.0045},
        ]}}) == 0.001
    # cone: min(r_b, h)/3 — tip scale at one-third depth, degenerate-flat arm too
    cone = {"shape": "cone", "pose": {"apex_m": (0, 0, 0.007), "base_z_m": -0.002,
                                      "base_radius_m": 0.0045}}
    assert region_feature_min_radius(cone) == 0.0045 / 3.0
    flat = {"shape": "cone", "pose": {"apex_m": (0, 0, 0.001), "base_z_m": 0.0,
                                      "base_radius_m": 0.0045}}
    assert region_feature_min_radius(flat) == 0.001 / 3.0
    try:
        region_feature_min_radius({"shape": "cylinder", "pose": {}})
        raise SystemExit("J-C1 unknown-shape guard FAILED to fire")
    except NotImplementedError:
        pass
    # per-SPEC minimum: holes participate; no regions => +inf (K-C1 passthrough)
    assert feature_min_radius({"inclusions": []}) == math.inf
    assert feature_min_radius({"inclusions": [
        {"shape": "sphere", "role": "inclusion", "pose": {"radius_m": 0.009}},
        {"shape": "cake", "role": "hole", "pose": {"tiers": [
            {"base_center_m": (0, 0, 0), "radius_m": 0.027, "height_m": 0.032}]}},
    ]}) == 0.009

    # --- J-I2: the binding J.3 fixture table, from the 14 shipped specs ------
    # (rel_tol 1e-12: the cone arm computes min(0.0045, h)/3, one ulp off the
    #  decimal literal 1.5e-3 — same value to 12 significant digits.)
    J3 = {"model1_shallow": 2.0e-3, "model2_deep": 2.0e-3, "fig4a_cube_cake": 2.25e-3,
          "fig4b_cube_torus": 3.0e-3, "fig4c_cube_cone_hard": 1.5e-3,
          "fig4d_cube_cone_soft": 1.5e-3, "fig4e_cylinder_hole_inclusion": 9.0e-3,
          "fig4f_hyperboloid_inclusion": 7.5e-3, "fig4g_hemisphere_blobs": 6.0e-3,
          "fig5a_hetero_cube1": 3.5e-3, "fig5b_hetero_cube2": 3.0e-3,
          "fig5c_hetero_hemisphere": 7.0e-3, "hemisphere_deep_sphere": 6.0e-3,
          "hemisphere_mickey_mouse_inclusion": 1.5e-3}
    specs = {}
    for sid, expected in J3.items():
        with open(SAMPLES_DIR / "specs" / f"{sid}.json") as f:
            specs[sid] = json.load(f)
        got = feature_min_radius(specs[sid])
        assert math.isclose(got, expected, rel_tol=1e-12, abs_tol=0.0), \
            f"J-I2 violated: {sid} r_feat {got!r} != J.3 fixture {expected!r}"

    # --- Contract K/L: adaptive_maxvolume / adaptive_sizing -------------------
    # un-capped entry (model1): refine-only below the F-C1 preflight (K-C2)
    v_final, capped, warn = adaptive_maxvolume(specs["model1_shallow"])
    assert not capped and warn is None
    assert math.isclose(v_final, ((2.0e-3 / 3.0) ** 3) / SIX_SQRT2, rel_tol=1e-12)
    assert v_final <= preflight_maxvolume(specs["model1_shallow"])  # K-C2

    # cap-precedence branch (fig4a — the L.3 worked example): floor wins, LOUD
    rec = adaptive_sizing(specs["fig4a_cube_cake"])
    assert rec["cap_bound"] is True
    assert rec["v_max_final_m3"] == rec["v_max_cap_floor_m3"] > rec["v_max_feature_m3"]
    w = rec["warning"]
    assert w["code"] == "ADAPTIVE_SIZING_CAP_BOUND" and w["tet_cap"] == TET_CAP
    assert abs(w["n_est_uncapped"] - 365000) < 1000, f"fig4a n_est_uncapped {w['n_est_uncapped']}"
    assert "CAP TAKES PRECEDENCE (WAVE_B1_CONTRACT L.2)." in w["message"]
    assert f"TET_CAP={TET_CAP}" in w["message"] and "feature_min_radius 2.25e-03 m" in w["message"]
    v4a, c4a, w4a = adaptive_maxvolume(specs["fig4a_cube_cake"])
    assert c4a is True and w4a == w["message"] and v4a == rec["v_max_final_m3"]

    # the L.2 roster outcome: EXACTLY fig4a/fig4c/fig4d are cap-bound
    capped_ids = {sid for sid in J3 if adaptive_maxvolume(specs[sid])[1]}
    assert capped_ids == {"fig4a_cube_cake", "fig4c_cube_cone_hard", "fig4d_cube_cone_soft"}, \
        f"L.2 roster outcome violated: capped = {sorted(capped_ids)}"
    for sid in J3:  # K-C2 refine-only wherever the cap does not bind; L-V3 shape
        r = adaptive_sizing(specs[sid])
        if not r["cap_bound"]:
            assert r["v_max_final_m3"] <= r["v_max_preflight_m3"] and r["warning"] is None
        assert r["cap_bound"] == (r["v_max_final_m3"] > r["v_max_feature_m3"])  # L-V3

    # K.1 worked check (Mickey): v_max_feat 1.473e-11 beats floor 1.357e-11 — un-degraded
    mk = adaptive_sizing(specs["hemisphere_mickey_mouse_inclusion"])
    assert math.isclose(mk["v_max_feature_m3"], 1.473e-11, rel_tol=1e-3)
    assert math.isclose(mk["v_max_cap_floor_m3"], 1.357e-11, rel_tol=1e-3)
    assert not mk["cap_bound"] and mk["v_max_final_m3"] == mk["v_max_feature_m3"]

    # no-regions passthrough: the F-C1 value stands (K-C1)
    empty = {"outer_geometry": "box", "dimensions": {"size_m": [0.01, 0.01, 0.01]},
             "inclusions": []}
    v_e, c_e, w_e = adaptive_maxvolume(empty)
    assert v_e == preflight_maxvolume(empty) and not c_e and w_e is None
    r_e = adaptive_sizing(empty)
    assert r_e["feature_min_radius_m"] is None and r_e["target_edge_m"] is None

    # L.2 #1 refusal predicate: ratio > 7000 => HARD ValueError before any GPU work
    try:
        adaptive_maxvolume({"outer_geometry": "box", "dimensions": {"size_m": [0.2, 0.2, 0.2]},
                            "inclusions": [{"shape": "sphere",
                                            "pose": {"center_m": [0.1, 0.1, 0.1],
                                                     "radius_m": 5e-4}}]})
        raise SystemExit("L.2 #1 refusal predicate FAILED to fire")
    except ValueError as exc:
        assert "redesign the spec" in str(exc)

    # --- K.1 E_mean: the 6*n_tets edge multiset ------------------------------
    tet = np.array([[0.0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    e_mean = mean_tet_edge(tet, np.array([[0, 1, 2, 3]]))
    assert math.isclose(e_mean, (3.0 + 3.0 * math.sqrt(2.0)) / 6.0, rel_tol=1e-12)
    # incidence weighting: a second tet sharing a face re-counts its edges
    verts5 = np.vstack([tet, [1.0, 1.0, 1.0]])
    two = mean_tet_edge(verts5, np.array([[0, 1, 2, 3], [1, 2, 3, 4]]))
    d = lambda a, b: float(np.linalg.norm(verts5[a] - verts5[b]))
    expected12 = (d(0, 1) + d(0, 2) + d(0, 3) + 2 * (d(1, 2) + d(1, 3) + d(2, 3))
                  + d(1, 4) + d(2, 4) + d(3, 4)) / 12.0
    assert math.isclose(two, expected12, rel_tol=1e-12)

    # --- finalize_adaptive_sizing: measured fields + L-V3 consistency --------
    fin = finalize_adaptive_sizing(rec, rec["v_max_final_m3"], 6.8e-4)
    assert fin["mean_tet_edge_m"] == 6.8e-4
    assert math.isclose(fin["elements_across_min_feature"], 2.25e-3 / 6.8e-4, rel_tol=1e-12)
    assert fin["cap_bound"] is True and fin["warning"]["code"] == "ADAPTIVE_SIZING_CAP_BOUND"
    assert fin["warning"]["n_est_uncapped"] == rec["warning"]["n_est_uncapped"]
    assert "3.3" in fin["warning"]["message"]    # measured elements-across in the message
    ok = finalize_adaptive_sizing(adaptive_sizing(specs["model1_shallow"]),
                                  adaptive_sizing(specs["model1_shallow"])["v_max_final_m3"],
                                  5.0e-4)
    assert ok["cap_bound"] is False and ok["warning"] is None
    assert ok["elements_across_min_feature"] == 2.0e-3 / 5.0e-4  # 4.0 >= 3: rule met

    # --- Contract M: sphere_outer factory -------------------------------------
    R = 0.01
    sph = sphere_outer(R, subdivisions=4)
    b = sph.bounds
    assert b[0, 2] == 0.0, "tangency must be baked exactly (z_min == 0)"
    assert np.allclose(b[0, :2], -R, atol=0.01 * R) and np.allclose(b[1, :2], R, atol=0.01 * R)
    assert abs(b[1, 2] - 2.0 * R) <= 0.01 * R                      # M-C5 extents
    assert sph.volume / volume_sphere(R) > 0.99                    # M-C4
    # tangent patch: enough vertices inside tau = 5e-4 for the Contract-G picker
    n_cap = int((sph.vertices[:, 2] <= TAU_BC["sphere"]).sum())
    assert n_cap >= N_PIN_MIN, f"tangent cap too sparse: {n_cap} < {N_PIN_MIN}"
    assert len(sphere_outer(R, subdivisions=3).vertices) < len(sph.vertices)  # co-scalable
    for bad in (2, 7):
        try:
            sphere_outer(R, subdivisions=bad)
            raise SystemExit("sphere subdivisions clamp guard FAILED to fire")
        except AssertionError:
            pass
    assert math.isclose(outer_volume({"outer_geometry": "sphere",
                                      "dimensions": {"radius_m": R}}),
                        (4.0 / 3.0) * math.pi * R ** 3, rel_tol=1e-12)

    # --- K-C4/K-C5: surface co-scaling ----------------------------------------
    assert math.isclose(surface_target_spacing(1.0 / SIX_SQRT2), 1.0, rel_tol=1e-12)
    assert coscale_params({"outer_geometry": "box",
                           "dimensions": {"size_m": [0.01] * 3}}, 5e-10) is None
    cyl = coscale_params({"outer_geometry": "cylinder",
                          "dimensions": {"radius_m": 0.055, "height_m": 0.032}}, 2.693e-8)
    assert cyl["params"]["sections"] == 57 and not cyl["clamped"]
    assert cyl["h_t_m"] / 2.0 <= cyl["s_surf_m"] <= 2.0 * cyl["h_t_m"]      # K-C5 band
    ico = coscale_params({"outer_geometry": "sphere", "dimensions": {"radius_m": R}},
                         mk["v_max_final_m3"])  # Mickey-scale target edge ~5e-4
    assert ico["params"]["subdivisions"] == 5 and not ico["clamped"]
    assert ico["h_t_m"] / 2.0 <= ico["s_surf_m"] <= 2.0 * ico["h_t_m"]
    fine = coscale_params({"outer_geometry": "hemisphere", "dimensions": {"radius_m": R}},
                          1e-14)   # absurdly fine target => subdivisions clamp binds
    assert fine["params"]["subdivisions"] == 6 and fine["clamped"]
    coarse = coscale_params({"outer_geometry": "cylinder",
                             "dimensions": {"radius_m": 0.005, "height_m": 0.01}}, 1e-3)
    assert coarse["params"]["sections"] == 32 and coarse["clamped"]
    hyp = coscale_params({"outer_geometry": "hyperboloid",
                          "dimensions": {"waist_radius_m": 0.018, "c_m": 0.015,
                                         "height_m": 0.040}}, 3.242e-8)
    assert hyp["params"]["sections"] >= 24 and hyp["params"]["n_profile"] >= 11
    assert hyp["h_t_m"] / 2.0 <= hyp["s_surf_m"] <= 2.0 * hyp["h_t_m"]

    print("[SELF-TEST] geometry_wave_b WAVE B.1: ALL PASS "
          "(J fixtures x14, adaptive sizing + cap precedence, E_mean, sphere factory, co-scaling)")


if __name__ == "__main__":
    _self_test()
    _self_test_wave_b1()
