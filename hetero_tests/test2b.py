"""Test 2b: OFFSET inclusion — stiff small box fully interior but off-center in soft host.
Also tracks inclusion's own bbox extent (stiffness indicator) and relative offset to host center.
"""
import time
import numpy as np
import genesis as gs

gs.init(backend=gs.gpu)

scene = gs.Scene(
    sim_options=gs.options.SimOptions(dt=4e-3, substeps=10),
    mpm_options=gs.options.MPMOptions(
        lower_bound=(-0.5, -0.5, 0.0), upper_bound=(0.5, 0.5, 1.0), grid_density=64
    ),
    show_viewer=False,
)
scene.add_entity(morph=gs.morphs.Plane())
host = scene.add_entity(
    material=gs.materials.MPM.Elastic(E=1e4, nu=0.3),
    morph=gs.morphs.Box(pos=(0.0, 0.0, 0.25), size=(0.2, 0.2, 0.2)),
)
# offset inclusion: host spans x[-0.1,0.1], z[0.15,0.35]; this spans x[0.01,0.07], z[0.26,0.32]
inclusion = scene.add_entity(
    material=gs.materials.MPM.Elastic(E=1e6, nu=0.3),
    morph=gs.morphs.Box(pos=(0.04, 0.0, 0.29), size=(0.06, 0.06, 0.06)),
)
scene.build()
print(f"[INFO] host particles: {host.n_particles}, inclusion particles: {inclusion.n_particles}")


def get(ent):
    p = ent.get_particles_pos()
    p = p.detach().cpu().numpy() if hasattr(p, "detach") else np.asarray(p)
    return p.reshape(-1, 3)


def report(tag):
    hp, ip = get(host), get(inclusion)
    rel = ip.mean(0) - hp.mean(0)
    ext = ip.max(0) - ip.min(0)
    inside = np.all(ip.min(0) >= hp.min(0) - 1e-4) and np.all(ip.max(0) <= hp.max(0) + 1e-4)
    print(
        f"[{tag}] incl rel-offset to host center={rel.round(4)}, incl extent={ext.round(4)}, "
        f"inside host bbox={inside}, nan={np.isnan(ip).any() or np.isnan(hp).any()}"
    )


report("t=0")
t0 = time.time()
for i in range(150):
    scene.step()
    if (i + 1) % 50 == 0:
        report(f"step {i+1}")
print(f"[TIMING] 150 steps: {time.time()-t0:.1f}s")
