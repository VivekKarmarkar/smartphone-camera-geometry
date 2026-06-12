"""Test 4: RIGID-IN-SOFT — free rigid sphere fully inside an MPM soft host box.
Does build() accept it? Does the sphere stay embedded or fall through?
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
# rigid sphere fully interior: host spans z [0.15, 0.35]; sphere r=0.03 at z=0.29
sphere = scene.add_entity(
    material=gs.materials.Rigid(rho=2000.0),
    morph=gs.morphs.Sphere(pos=(0.0, 0.0, 0.29), radius=0.03, fixed=False),
)
t0 = time.time()
try:
    scene.build()
    print(f"[RESULT] build() ACCEPTED rigid sphere embedded in MPM host ({time.time()-t0:.1f}s)")
except Exception as e:
    print(f"[RESULT] build() REJECTED: {e!r}")
    raise SystemExit(1)


def host_pts():
    p = host.get_particles_pos()
    p = p.detach().cpu().numpy() if hasattr(p, "detach") else np.asarray(p)
    return p.reshape(-1, 3)


def sphere_pos():
    q = sphere.get_pos()
    q = q.detach().cpu().numpy() if hasattr(q, "detach") else np.asarray(q)
    return q.reshape(-1)


def report(tag):
    hp = host_pts()
    sp = sphere_pos()
    inside = (
        hp[:, 0].min() <= sp[0] <= hp[:, 0].max()
        and hp[:, 1].min() <= sp[1] <= hp[:, 1].max()
        and hp[:, 2].min() <= sp[2] <= hp[:, 2].max()
    )
    print(
        f"[{tag}] sphere center={sp.round(4)}, host z-range=[{hp[:,2].min():.4f},{hp[:,2].max():.4f}], "
        f"sphere inside host bbox={inside}, nan={np.isnan(hp).any() or np.isnan(sp).any()}"
    )
    return sp, hp


report("t=0")
t0 = time.time()
for i in range(200):
    scene.step()
    if (i + 1) % 50 == 0:
        report(f"step {i+1}")
print(f"[TIMING] 200 steps: {time.time()-t0:.1f}s")

sp, hp = report("final")
fell_through = sp[2] < hp[:, 2].min() - 0.01 or sp[2] < 0.03
print(f"[VERDICT] sphere z={sp[2]:.4f}; fell-through-host={fell_through}")
