# Smartphone Camera Geometry

Extract physics from a single monocular photo — first *what an object is*, then *its measurements*, then *how it deforms and what forces act on it* — as a ladder of increasingly hard inference problems, each needing exactly one more piece of machinery than the last.

## Overview

Point a consumer smartphone camera — noisy sensor, dirty lens, one view — at an everyday object and ask a sequence of questions a camera shouldn't be able to answer. This repository is the working research program for that ladder. Its current center of gravity is **Rung 3**, where the hard question ("can passive video recover a deformation and force field?") is recursively decomposed into a tractable first step: *prove one instance of the training-data tuple is manufacturable in simulation.*

The concrete artifact built here is a **heterogeneous phantom sample-library platform** in the [Genesis](https://github.com/Genesis-Embodied-AI/Genesis) physics engine: compliant solids with spatially-varying stiffness (a known per-element modulus field — the answer key for the downstream inverse problem), rendered and cross-sectioned, and **validated by perceptual comparison against the published figures** of the rung-3 reference apparatus (Xiang et al., *IEEE Transactions on Robotics*, 2025, DOI [10.1109/tro.2025.3577024](https://doi.org/10.1109/tro.2025.3577024)).

## The ladder

| Rung | Question | Status |
|---|---|---|
| **1 — Name the shape** | Does the object fit a standard named shape? | ✅ Solved by inspection (any VLM) |
| **2 — Measure the shape** | Metric parameters (radius in cm) and volume (mL), for named shapes and arbitrary blobs | 🟡 Specced — SAM-2 → metric depth → RANSAC/superquadric fit, two output tracks routed by fit residual |
| **3 — Manufacture the data** | Prove one `(video, deformation field, force field, pose, stiffness map)` tuple is manufacturable in simulation | 🟢 **Sample-library platform built & verified (this repo)** |
| **4 — 4P / 4F** | Video → deformation + force fields (visible region, then full surface) | ⚪ Designed; white-space niche confirmed |
| **5 — Inverse problem** | Video → interior stiffness map (4-track bake-off incl. Neural Inverse Operators extended to elasticity) | ⚪ Designed |

`RUNGS.md` is the canonical, detailed map of all five rungs and the rationale behind each. `current_snapshot.md` records the precise point-in-time state.

## What's built (Rung 3-vL — the sample library)

A phantom is **data, not code** — a JSON spec `{outer geometry, dimensions, matrix modulus, inclusions: [{shape, pose, modulus}]}` — built into a heterogeneous finite-element body. Delivered across five verified waves (A → B → B.1 → B.2 → B.3):

### Features

- **Heterogeneous FEM builder (`builder.py`)** — per-element Lamé parameters written directly into the live Genesis solver before the first step ("Route-1": `to_numpy → centroid-mask → from_numpy`), giving an exact, known per-element modulus field — the same representation a stiffness-recovery inverse solver targets.
- **Stiffness-ceiling validator (`ceiling_validator.py`)** — hard modulus bounds and a contrast cap enforced in the spec schema itself; any entry path clamps and warns, and the spec records both *requested* and *applied* values (the JSON never silently lies).
- **The knife (`knife.py`)** — a PyVista clip-plane cross-section viewer colored by the per-element modulus map (the *same array* fed to the solver — single source of truth), with axial / sagittal / coronal presets. The library's verification instrument: inclusions are invisible from outside.
- **Two paper-matched renderers** — `impressionist.py` (translucent volumetric scatter, matching the reference paper's 3-D point-cloud idiom) and `meshless.py` (flat in-plane modulus cross-sections, matching its 2-D slice panels, with an empirically-sampled colormap).
- **GTK sample-library GUI (`gui_sample_library.py`)** — browse, build, and inspect entries; build new phantoms from a typed or spoken natural-language prompt; **AI-suggest** and **AI-batch-generate** novel samples; Normal ⟷ Impressionist ⟷ Meshless render toggles; tag/category filtering with guarded delete (benchmark entries protected).
- **Perceptual-loss validation gate (`perceptual_score.py`, `slice_prep_v2.py`)** — every rendered phantom is scored (1 − SSIM, registration-aware) against the matching ground-truth subplot of the reference paper, atom by atom, into a driven-toward-zero scoreboard. The 3-D scatter family and the cross-section family both reach matched-calibration grade.
- **Natural-language → spec (`prompt_to_spec.py`, `ai_suggest.py`)** — a prompt like *"hemisphere, soft matrix, three-blob inclusion at 5× stiffness"* becomes a schema-valid spec via an LLM parsing step, then a heterogeneous build.
- **Re-runnable verifiers (`verify_all.py`, `verify_wave_b*.py`)** — each wave ships a machine-checkable stopping-criterion verifier; shipped verifiers are kept byte-identical across waves (SHA-snapshot enforced) so regressions are caught immediately.

## Getting started

### Prerequisites

- **Python 3.10**, NVIDIA GPU (developed on an RTX 2000 Ada, 8 GB).
- **Genesis** (`genesis-world` 1.1.1), **PyVista** 0.48.4, **scikit-image** 0.25.2, **PyGObject** (GTK3, system package) for the GUI.
- **PyTorch pinned to `2.11.0+cu128`** — see the caveat below.

> ⚠️ **Torch pin (do not skip):** on a CUDA 12.8 driver, the default PyPI torch wheel is built for cu13x and silently falls back to CPU. Install torch from the cu128 index and pin it:
> ```bash
> pip install torch==2.11.0+cu128 --index-url https://download.pytorch.org/whl/cu128
> ```

### Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install torch==2.11.0+cu128 --index-url https://download.pytorch.org/whl/cu128
pip install genesis-world==1.1.1 pyvista==0.48.4 scikit-image==0.25.2 jsonschema
# GTK3 / PyGObject for the GUI is a system package, e.g. on Debian/Ubuntu:
#   sudo apt install python3-gi gir1.2-gtk-3.0
```

### Usage

Inspect a phantom's interior with the knife:

```bash
.venv/bin/python samples/knife.py model1_shallow --interactive
```

Launch the sample-library GUI (uses the **system** `python3` — GTK/cairo are system packages; render/build subprocesses use the venv):

```bash
DISPLAY=:1 python3 samples/gui_sample_library.py
```

Build a phantom from a spec, or run the verifiers:

```bash
.venv/bin/python samples/builder.py samples/specs/model2_deep.json
.venv/bin/python samples/verify_all.py            # Wave A
.venv/bin/python samples/verify_wave_b3.py        # latest wave (checks a–h)
```

## Project structure

```
RUNGS.md                       canonical ladder map (all five rungs)
current_snapshot.md            point-in-time project state
SESSION_HANDOFF.md             live frontier / resume notes
samples/                       the phantom factory
  ├─ sample_schema.json        spec schema
  ├─ builder.py                Route-1 heterogeneous FEM builder
  ├─ ceiling_validator.py      stiffness-bound validator (clamp + provenance)
  ├─ knife.py / impressionist.py / meshless.py   three renderers
  ├─ gui_sample_library.py     GTK sample-library platform
  ├─ prompt_to_spec.py / ai_suggest.py           NL → spec / AI generation
  ├─ perceptual_score.py / slice_prep_v2.py      perceptual-loss gate
  ├─ specs/                    library entries (benchmark + custom)
  └─ verify_all.py, verify_wave_b*.py            per-wave verifiers
perceptual_loss/               manifest + scoreboards (text/data)
research/                      design + literature analyses
meta/                          per-wave plans + audit trails
hetero_tests/                  Genesis heterogeneity validation scripts
```

## Tech stack

Genesis (FEM / MPM soft-body simulation, GPU-resident), PyTorch (cu128), PyVista (VTK rendering), scikit-image (SSIM scoring), PyGObject / GTK3 (GUI), NumPy / jsonschema. Phantom builds run on the GPU; rendering and scoring are offscreen.

## How it was built

Each wave was specified, generated, and executed as a self-verifying autonomous workflow that loops to a machine-checkable stopping criterion before handing back to a human checkpoint. The generated workflow scripts live in `.claude/workflows/`. Shipped code is never modified in place — new capability lands as new, modular files, with byte-identical regression on prior verifiers.

## Note on excluded content

For copyright and privacy reasons this public repository **excludes**: the Python virtualenv, all reference-paper PDFs and figure/text extractions (the papers are cited by DOI), large binary build artifacts (meshes, render galleries, caches), and personal files. See `.gitignore`. The reference apparatus is Xiang et al., *IEEE T-RO* 2025, DOI [10.1109/tro.2025.3577024](https://doi.org/10.1109/tro.2025.3577024).

## License

No license file is currently included; all rights reserved by the author pending a license decision. Open an issue if you'd like to use this work.
