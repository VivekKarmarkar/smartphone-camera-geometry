"""Test 3: FEM PER-ELEMENT INTERNALS — introspect solver, hack per-element mu/lam.

Usage: test3.py [homo|hetero|stiff]
  homo   : E=1e4 everywhere (baseline)
  hetero : E=1e4, then elements with centroid inside central sphere r=0.06 -> mu,lam x100
  stiff  : E=1e6 everywhere (upper-bound reference)
"""
import sys
import time
import numpy as np
import genesis as gs

mode = sys.argv[1] if len(sys.argv) > 1 else "hetero"

gs.init(backend=gs.gpu)

E0 = 1e6 if mode == "stiff" else 1e4
scene = gs.Scene(
    sim_options=gs.options.SimOptions(dt=1 / 60, substeps=2),
    fem_options=gs.options.FEMOptions(use_implicit_solver=True),
    show_viewer=False,
)
scene.add_entity(morph=gs.morphs.Plane())
box = scene.add_entity(
    # box resting on the floor: spans z in [0, 0.2]
    morph=gs.morphs.Box(pos=(0.0, 0.0, 0.1), size=(0.2, 0.2, 0.2), maxvolume=4e-6, nobisect=False),
    material=gs.materials.FEM.Elastic(E=E0, nu=0.45, model="linear_corotated"),
)
t0 = time.time()
scene.build()
print(f"[TIMING] build: {time.time()-t0:.1f}s")

solver = box.solver
print(f"[INTROSPECT] type(entity.solver) = {type(solver)}")
print(f"[INTROSPECT] n_elements={solver.n_elements}, n_vertices={solver.n_vertices}")
mat_attrs = [a for a in dir(solver) if "element" in a.lower()]
print(f"[INTROSPECT] element-related attrs: {mat_attrs}")
print(f"[INTROSPECT] elements_i keys: {solver.elements_i.keys}")

mu_arr = solver.elements_i.mu.to_numpy()
lam_arr = solver.elements_i.lam.to_numpy()
print(f"[INTROSPECT] elements_i.mu: shape={mu_arr.shape} dtype={mu_arr.dtype} "
      f"unique={np.unique(mu_arr.round(2))[:5]}")
print(f"[INTROSPECT] elements_i.lam: shape={lam_arr.shape} unique={np.unique(lam_arr.round(2))[:5]}")
print(f"[INTROSPECT] material.mu={box.material.mu:.2f} material.lam={box.material.lam:.2f} (E={E0}, nu=0.45)")

# element centroids from el2v + init positions
el2v = solver.elements_i.el2v.to_numpy()  # (n_elements, 4) global vert indices
init_pos = box.init_positions
init_pos = init_pos.detach().cpu().numpy() if hasattr(init_pos, "detach") else np.asarray(init_pos)
# global vertex array for this (single) FEM entity starts at box.v_start
ent_el2v = el2v[box.el_start : box.el_start + box.n_elements] - box.v_start
centroids = init_pos[ent_el2v].mean(axis=1)  # (n_el, 3)

center = np.array([0.0, 0.0, 0.1])
inside = np.linalg.norm(centroids - center, axis=1) < 0.06
print(f"[INFO] elements inside central sphere r=0.06: {inside.sum()} / {box.n_elements}")

if mode == "hetero":
    mu_arr[box.el_start : box.el_start + box.n_elements][inside] *= 100.0
    lam_arr[box.el_start : box.el_start + box.n_elements][inside] *= 100.0
    solver.elements_i.mu.from_numpy(mu_arr)
    solver.elements_i.lam.from_numpy(lam_arr)
    chk = solver.elements_i.mu.to_numpy()
    print(f"[RESULT] wrote per-element mu: now {len(np.unique(chk.round(2)))} unique values, "
          f"max/min ratio={chk.max()/chk.min():.1f}")

p0 = box.get_state().pos
p0 = p0.detach().cpu().numpy().reshape(-1, 3)

t0 = time.time()
for i in range(60):
    scene.step()
print(f"[TIMING] 60 steps: {time.time()-t0:.1f}s")

p1 = box.get_state().pos
p1 = p1.detach().cpu().numpy().reshape(-1, 3)
disp = p1 - p0
print(f"[RESULT] mode={mode}: max|disp|={np.abs(disp).max():.5f}  max|dz|={np.abs(disp[:,2]).max():.5f}  "
      f"mean|dz|={np.abs(disp[:,2]).mean():.5f}  top-surface settle={p0[:,2].max()-p1[:,2].max():.5f}")
print(f"[RESULT] nan={np.isnan(p1).any()}")

# displacement of the central (stiffened) region's vertices specifically
vmask = np.linalg.norm(init_pos - center, axis=1) < 0.06
if vmask.any():
    print(f"[RESULT] central-region verts: mean|dz|={np.abs(disp[vmask,2]).mean():.5f} (n={vmask.sum()})")
print(f"[VERDICT] mode={mode} completed")
