"""Test 1: SANITY — plane + one FEM.Elastic box, implicit solver, GPU, 20 steps."""
import time
import genesis as gs

t0 = time.time()
try:
    gs.init(backend=gs.gpu)
    backend_used = "gpu"
except Exception as e:
    print(f"[FALLBACK] GPU init failed: {e!r}")
    gs.init(backend=gs.cpu)
    backend_used = "cpu"
t_init = time.time() - t0
print(f"[TIMING] gs.init({backend_used}): {t_init:.1f}s")

scene = gs.Scene(
    sim_options=gs.options.SimOptions(dt=1 / 60, substeps=2),
    fem_options=gs.options.FEMOptions(use_implicit_solver=True),
    show_viewer=False,
)

plane = scene.add_entity(morph=gs.morphs.Plane())
box = scene.add_entity(
    morph=gs.morphs.Box(pos=(0.0, 0.0, 0.2), size=(0.2, 0.2, 0.2)),
    material=gs.materials.FEM.Elastic(E=1e4, nu=0.45, model="linear_corotated"),
)

t0 = time.time()
scene.build()
t_build = time.time() - t0
print(f"[TIMING] scene.build() (kernel compile): {t_build:.1f}s")

t0 = time.time()
for i in range(20):
    scene.step()
t_step = time.time() - t0
print(f"[TIMING] 20 steps: {t_step:.1f}s ({t_step/20*1000:.0f} ms/step incl. first-step compile)")

state = box.get_state()
pos = state.pos
print(f"[RESULT] state.pos type={type(pos)}, shape={getattr(pos, 'shape', None)}")
import numpy as np
p = pos.detach().cpu().numpy() if hasattr(pos, "detach") else np.asarray(pos)
print(f"[RESULT] pos z-range: min={p[..., 2].min():.4f} max={p[..., 2].max():.4f}")
print(f"[RESULT] pos mean: {p.reshape(-1, 3).mean(axis=0)}")
print(f"[VERDICT] Test 1 ran to completion on backend={backend_used}")
