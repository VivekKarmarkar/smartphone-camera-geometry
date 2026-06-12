"""Test 2: TWO MPM ENTITIES, DIFFERENT E — small stiff box embedded inside soft host box.

Phase A: small box fully interior to host volume (overlapping/embedded).
Question: does build() accept it, do they move together (bonded via shared grid),
or blow up / tunnel?
"""
import time
import numpy as np
import genesis as gs

t0 = time.time()
try:
    gs.init(backend=gs.gpu)
    backend_used = "gpu"
except Exception as e:
    print(f"[FALLBACK] GPU init failed: {e!r}")
    gs.init(backend=gs.cpu)
    backend_used = "cpu"
print(f"[TIMING] gs.init({backend_used}): {time.time()-t0:.1f}s")

scene = gs.Scene(
    sim_options=gs.options.SimOptions(dt=4e-3, substeps=10),
    mpm_options=gs.options.MPMOptions(
        lower_bound=(-0.5, -0.5, 0.0),
        upper_bound=(0.5, 0.5, 1.0),
        grid_density=64,
    ),
    show_viewer=False,
)

plane = scene.add_entity(morph=gs.morphs.Plane())

# Host: soft box, 20 cm cube, center at z=0.25 (resting just above plane after settle)
host = scene.add_entity(
    material=gs.materials.MPM.Elastic(E=1e4, nu=0.3),
    morph=gs.morphs.Box(pos=(0.0, 0.0, 0.25), size=(0.2, 0.2, 0.2)),
)

# Inclusion: stiff smaller box, 6 cm cube, FULLY INSIDE host volume (same center)
inclusion = scene.add_entity(
    material=gs.materials.MPM.Elastic(E=1e6, nu=0.3),
    morph=gs.morphs.Box(pos=(0.0, 0.0, 0.25), size=(0.06, 0.06, 0.06)),
)

t0 = time.time()
try:
    scene.build()
    print(f"[RESULT] scene.build() ACCEPTED overlapping/embedded MPM entities ({time.time()-t0:.1f}s)")
except Exception as e:
    print(f"[RESULT] scene.build() REJECTED overlap: {e!r}")
    raise SystemExit(1)

print(f"[INFO] host particles: {host.n_particles}, inclusion particles: {inclusion.n_particles}")


def stats(name, ent):
    p = ent.get_particles_pos()
    p = p.detach().cpu().numpy() if hasattr(p, "detach") else np.asarray(p)
    p = p.reshape(-1, 3)
    return p


def report(tag):
    hp = stats("host", host)
    ip = stats("inclusion", inclusion)
    print(
        f"[{tag}] host  center={hp.mean(0).round(4)} zmin={hp[:,2].min():.4f} zmax={hp[:,2].max():.4f} "
        f"nan={np.isnan(hp).any()}"
    )
    print(
        f"[{tag}] incl  center={ip.mean(0).round(4)} zmin={ip[:,2].min():.4f} zmax={ip[:,2].max():.4f} "
        f"nan={np.isnan(ip).any()}"
    )
    # is inclusion still inside host bbox?
    inside = (
        (ip[:, 0].min() >= hp[:, 0].min()) and (ip[:, 0].max() <= hp[:, 0].max())
        and (ip[:, 1].min() >= hp[:, 1].min()) and (ip[:, 1].max() <= hp[:, 1].max())
        and (ip[:, 2].min() >= hp[:, 2].min()) and (ip[:, 2].max() <= hp[:, 2].max())
    )
    print(f"[{tag}] inclusion inside host bbox: {inside}")
    return hp, ip


report("t=0")
t0 = time.time()
for i in range(100):
    scene.step()
    if (i + 1) % 25 == 0:
        report(f"step {i+1}")
print(f"[TIMING] 100 steps: {time.time()-t0:.1f}s")

hp, ip = report("final")
blowup = np.isnan(hp).any() or np.isnan(ip).any() or (np.abs(ip).max() > 5.0)
print(f"[VERDICT] blow-up={blowup}; inclusion z-center={ip[:,2].mean():.4f}, host z-center={hp[:,2].mean():.4f}")
