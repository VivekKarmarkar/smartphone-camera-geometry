"""P2 — HIGH-TET-COUNT COST CURVE probe (Wave B.1, standalone; NO shipped file touched).

One build per process at a target tet count, using the existing Wave A
box+sphere geometry (model1_shallow: 1 cm cube, r=2 mm sphere inclusion,
E 1e5/1e6 Pa, nu 0.45). Box morph + Route-1 internals write + 10-step
implicit settle with NaN guard — i.e. a representative real build.

maxvolume is driven from the target count via the Wave A fill model:
    N ~= V_outer / (FILL_FACTOR * maxvolume)   =>   maxvolume = V_outer/(f*N)

Records wall times (scene.build / internals / settle), actual n_elements,
and peak GPU memory (nvidia-smi polled at 0.25 s in a thread). Emits one
JSON line prefixed [P2-RESULT].

Run (ONE AT A TIME — single 8 GB GPU; first kernel compile ~22 s, never kill
before ~120 s):
  .venv/bin/python probes/probe_p2_cost_curve.py --target-tets 30000
  .venv/bin/python probes/probe_p2_cost_curve.py --maxvolume 5e-10   # warmup-scale
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

PROBE_DIR = Path(__file__).resolve().parent
PROJECT = PROBE_DIR.parents[2]
SAMPLES_DIR = PROJECT / "samples"
sys.path.insert(0, str(SAMPLES_DIR))

FILL_FACTOR = 0.441      # Wave A Contract B (builder.py, verbatim)
DT = 1.0 / 60.0
SUBSTEPS = 2
GRAVITY = (0.0, 0.0, -9.81)
SETTLE_STEPS = 10
BOTTOM_TOL = 1e-6

# model1_shallow geometry (samples/specs/model1_shallow.json), hard-coded so the
# probe never depends on spec mutation:
SIZE = (0.01, 0.01, 0.01)
INC_CENTER = np.array([0.005, 0.005, 0.0075])
INC_RADIUS = 0.002
E_MATRIX, E_INCLUSION, NU = 1e5, 1e6, 0.45
V_OUTER = SIZE[0] * SIZE[1] * SIZE[2]


class GpuPeakPoller(threading.Thread):
    """Polls nvidia-smi memory.used (MiB) until stopped; keeps the max."""

    def __init__(self, interval=0.25):
        super().__init__(daemon=True)
        self.interval = interval
        self.peak_mib = 0
        self._halt = threading.Event()  # NB: must NOT shadow Thread._stop()

    def run(self):
        while not self._halt.is_set():
            try:
                out = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used",
                     "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=5).stdout.strip()
                self.peak_mib = max(self.peak_mib, int(out.splitlines()[0]))
            except Exception:
                pass
            self._halt.wait(self.interval)

    def stop(self):
        self._halt.set()
        self.join(timeout=5)


def lame_from_E(E, nu):
    E = np.asarray(E, dtype=np.float64)
    return E / (2 * (1 + nu)), E * nu / ((1 + nu) * (1 - 2 * nu))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target-tets", type=int, default=None)
    ap.add_argument("--maxvolume", type=float, default=None)
    args = ap.parse_args()
    if args.maxvolume is not None:
        v_max, target = args.maxvolume, None
    else:
        target = args.target_tets or 30000
        v_max = V_OUTER / (FILL_FACTOR * target)
    print(f"[P2] target_tets={target}  maxvolume={v_max:.4e} m^3")

    poller = GpuPeakPoller()
    poller.start()
    t_start = time.monotonic()

    import genesis as gs
    gs.init(backend=gs.gpu)
    scene = gs.Scene(
        sim_options=gs.options.SimOptions(dt=DT, substeps=SUBSTEPS, gravity=GRAVITY),
        fem_options=gs.options.FEMOptions(use_implicit_solver=True,
                                          enable_vertex_constraints=True),
        show_viewer=False,
    )
    scene.add_entity(morph=gs.morphs.Plane())
    pos = tuple(s / 2.0 for s in SIZE)
    ent = scene.add_entity(
        morph=gs.morphs.Box(pos=pos, size=SIZE, maxvolume=v_max, nobisect=False),
        material=gs.materials.FEM.Elastic(E=E_MATRIX, nu=NU, model="linear_corotated"),
    )
    t0 = time.monotonic()
    scene.build()
    t_build = time.monotonic() - t0
    n_el = int(ent.n_elements)
    print(f"[P2] scene.build: {t_build:.1f}s  n_elements={n_el}")

    # E-map + Route-1 internals write (representative real-build cost)
    t0 = time.monotonic()
    solver = ent.solver
    el2v = solver.elements_i.el2v.to_numpy()[ent.el_start:ent.el_start + n_el] - ent.v_start
    verts = ent.init_positions
    verts = verts.detach().cpu().numpy() if hasattr(verts, "detach") else np.asarray(verts)
    verts = verts.reshape(-1, 3)
    centroids = verts[el2v].mean(axis=1)
    E_map = np.full(n_el, E_MATRIX)
    E_map[np.linalg.norm(centroids - INC_CENTER, axis=1) < INC_RADIUS] = E_INCLUSION
    mu_map, lam_map = lame_from_E(E_map, NU)
    sl = slice(ent.el_start, ent.el_start + n_el)
    mu_arr = solver.elements_i.mu.to_numpy(); mu_arr[sl] = mu_map
    lam_arr = solver.elements_i.lam.to_numpy(); lam_arr[sl] = lam_map
    solver.elements_i.mu.from_numpy(mu_arr)
    solver.elements_i.lam.from_numpy(lam_arr)
    t_internals = time.monotonic() - t0
    n_inc = int((E_map == E_INCLUSION).sum())

    # bottom-face pin (Wave A picker) + 10-step settle with NaN guard
    z_min = verts[:, 2].min()
    bottom_idx = np.where(verts[:, 2] <= z_min + BOTTOM_TOL)[0]
    ent.set_vertex_constraints(verts_idx_local=bottom_idx.tolist())
    nan_detected, nan_step = False, None
    t0 = time.monotonic()
    for i in range(SETTLE_STEPS):
        scene.step()
        p = ent.get_state().pos
        p = p.detach().cpu().numpy() if hasattr(p, "detach") else np.asarray(p)
        if np.isnan(p).any():
            nan_detected, nan_step = True, i + 1
            print(f"[P2] NaN at settle step {nan_step}")
            break
    t_settle = time.monotonic() - t0
    t_total = time.monotonic() - t_start
    time.sleep(0.6)  # let the poller catch the final allocation level
    poller.stop()

    result = {
        "probe": "P2_cost_curve_point",
        "target_tets": target, "maxvolume_m3": v_max,
        "n_elements": n_el, "n_vertices": int(verts.shape[0]),
        "inclusion_tets": n_inc, "n_pinned": int(bottom_idx.size),
        "t_build_s": round(t_build, 2), "t_internals_s": round(t_internals, 2),
        "t_settle10_s": round(t_settle, 2), "t_total_s": round(t_total, 2),
        "peak_gpu_mem_mib": poller.peak_mib,
        "settle_steps": SETTLE_STEPS, "nan_detected": nan_detected,
        "nan_step": nan_step,
    }
    print("[P2-RESULT] " + json.dumps(result))
    gs.destroy()
    return 1 if nan_detected else 0


if __name__ == "__main__":
    sys.exit(main())
