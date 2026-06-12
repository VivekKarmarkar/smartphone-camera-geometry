"""Test 5: FEM HOLLOW CUBE — does tetrahedralization accept a mesh with an internal cavity?
Hollow cube = 0.2 box minus 0.1 box (trimesh boolean, manifold3d backend), saved as STL.
Also checks whether tetgen carved the cavity or filled it (element centroids inside cavity?).
"""
import time
import numpy as np
import genesis as gs

gs.init(backend=gs.gpu)

scene = gs.Scene(
    sim_options=gs.options.SimOptions(dt=1 / 60, substeps=2),
    fem_options=gs.options.FEMOptions(use_implicit_solver=True),
    show_viewer=False,
)
scene.add_entity(morph=gs.morphs.Plane())
t0 = time.time()
try:
    shell = scene.add_entity(
        morph=gs.morphs.Mesh(file="/tmp/hollow_cube.stl", pos=(0.0, 0.0, 0.12), nobisect=False),
        material=gs.materials.FEM.Elastic(E=1e4, nu=0.45, model="linear_corotated"),
    )
    print(f"[RESULT] add_entity (tetrahedralization) ACCEPTED hollow mesh ({time.time()-t0:.1f}s)")
except Exception as e:
    print(f"[RESULT] add_entity REJECTED hollow mesh: {e!r}")
    raise SystemExit(1)

print(f"[INFO] n_elements={shell.n_elements}, n_vertices={shell.n_vertices}")

t0 = time.time()
scene.build()
print(f"[TIMING] build: {time.time()-t0:.1f}s")

# Did tetgen fill the cavity? cavity (local frame) = |x|,|y|,|z| < 0.05 around mesh origin
solver = shell.solver
el2v = solver.elements_i.el2v.to_numpy()[shell.el_start : shell.el_start + shell.n_elements] - shell.v_start
init_pos = shell.init_positions
init_pos = init_pos.detach().cpu().numpy() if hasattr(init_pos, "detach") else np.asarray(init_pos)
cent = init_pos[el2v].mean(axis=1) - np.array([0.0, 0.0, 0.12])
in_cavity = (np.abs(cent) < 0.0499).all(axis=1)
print(f"[RESULT] element centroids inside cavity region: {in_cavity.sum()} / {shell.n_elements} "
      f"({'cavity FILLED by tets' if in_cavity.sum() > 0 else 'cavity PRESERVED (hollow)'})")

p0 = shell.get_state().pos.detach().cpu().numpy().reshape(-1, 3)
for i in range(30):
    scene.step()
p1 = shell.get_state().pos.detach().cpu().numpy().reshape(-1, 3)
print(f"[RESULT] 30 steps ok, nan={np.isnan(p1).any()}, max|disp|={np.abs(p1-p0).max():.5f}")
print("[VERDICT] hollow-mesh FEM entity completed")
