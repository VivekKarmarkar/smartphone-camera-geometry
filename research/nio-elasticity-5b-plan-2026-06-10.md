# Rung 5b Plan: NIO Extended to Elasticity, Fed by the v0/v1 Factory

**Date:** 2026-06-10 · **Basis:** deep read of NIO (Molinaro et al., ICML 2023, arXiv 2301.11167) appendices + main text; all page-cited.
**Vivek's questions:** how does data collection work via 3-v0/v1 (no camera)? what does the dataset look like? same architecture or tweaks? training time on the 8 GB laptop?

## 1. What NIO actually does (verified specifics)

- **One training sample** = (Λa, a): the operator Λa sampled by **L = 20 boundary input/output function pairs** (Calderón: 20 prescribed Dirichlet boundary values g_ℓ and their measured responses Ψ_ℓ = Λa g_ℓ — p. 7), paired with the coefficient field a on a grid (70×70 used for wave scattering FD; p. 25).
- **Architecture (p. 6, eq. 25-26):** each Ψ_ℓ goes through a DeepONet branch (conv nets per benchmark); the trunk takes interior coordinates z; the L per-measurement representations f_ℓ are combined by a **permutation-invariant mean** R = (1/L)Σ D_ℓ f_ℓ + Ez; an FNO M then maps to the coefficient a(z). Explicit design goals: invariance to permutations of measurements, and to the NUMBER of measurements (they redraw a random subset size L̂ each training iteration — p. 7).
- **Dataset sizes:** 4096 training samples, 1600-2048 test (pp. 7-8). **Crucially, Figure 16 (p. 21): even 512 training samples retains accuracy** — their own ablation.
- **Training (p. 19, D.2):** ADAM, 1000 epochs (250 for seismic), batch 256, L1 loss, step LR decay, MinMax normalization. **Hardware/wall-clock for training is NOT stated anywhere.** The famous timing numbers are INFERENCE: NIO 0.1 s on CPU vs 8.5 hours for the classical method (p. 33) — this is what Vivek's "8 hours on a laptop GPU" memory was (a misattribution: it's the classical baseline's inference, not NIO's training).

## 2. Data collection via 3-v0/v1 — no camera involved

One press at location k on phantom i, executed by the spring-constraint press (v0) or the gel indenter (v1):
- **Input function g_k:** the applied surface traction — KNOWN everywhere by construction (spring law on the patch, identically zero elsewhere). 3-vector field on the surface.
- **Output function u_k:** the surface displacement — read from solver state (`get_state().pos − init_positions` restricted to surface vertices). 3-vector field on the surface. Full coverage, exact, no camera, no observation problem.
- **One operator sample** = the set {(g_k, u_k)}_{k=1..L} from L presses at sampled locations (match NIO: L = 20; their random-subset training trick means variable press counts are handled natively).
- **Label** = the phantom's per-element E-map (we SET it) rasterized to a 3D grid.

So the recipe: the spec generator (Wave B's prompt_to_spec machinery, run in pure-random mode — randomized outer geometry, inclusion shapes/poses/counts, E values within the validator envelope) mints phantom i → builder builds → press loop runs L=20 quasi-static presses at sampled surface points → record (g_k, u_k) pairs + E-map. This is precisely 3-vD's first concrete production order.

## 3. Dataset shape (concrete)

Per sample i: tensor pack
- `tractions[i]`: (L=20, n_surf, 3) — or compactly (L, patch params) since g_k is parametric
- `displacements[i]`: (L=20, n_surf, 3)
- `surface_coords[i]`: (n_surf, 3) in the phantom's template frame
- `emap[i]`: (G³,) coefficient grid, G ∈ {32, 48} to start
Phase-1 dataset: **512 phantoms** (NIO's own ablation says this works) → stretch to 4096 in phase 2.

## 4. Architecture: same, with four deltas (tweaks, not redesign)

1. **Scalar→vector boundary functions:** branch input channels 1→3 (traction) and the response likewise — a parameterization change; their seismic benchmark already used 2D-structured inputs, so the branch-conv pattern transfers.
2. **Boundary domain 1D→2D surface:** their Calderón boundary is a 1D curve (square's edge); ours is a 2D closed surface in 3D. Branch becomes a small surface network (2D conv on a chart, or a point-set encoder over (coords, g, u) — the cleaner mesh-free choice given irregular surfaces).
3. **Output FNO 2D→3D:** FNO3D on G³ grids. Memory is the binding constraint on 8 GB → start G=32, batch 32-64 (not their 256), gradient accumulation if needed.
4. **Press-basis inputs:** delta-like tractions instead of their trigonometric basis — irrelevant since we train from scratch; keep their random-L̂ subset trick (it directly buys robustness to "how many presses did we do").
Everything else transfers verbatim: permutation-invariant mean over presses, L1 loss, MinMax normalization, ADAM + step decay.

## 5. Cost estimates (honest, laptop = RTX 2000 Ada 8 GB)

**Data generation (the real bottleneck):**
- Per phantom: build + settle ≈ 10-30 s (measured: kernel-cached builds ~5 s, settle 60 steps ~2 s; new-geometry tet meshing dominates) + 20 presses × ~2-4 s ≈ 60-110 s total.
- 512 phantoms ≈ **9-16 hours — one overnight run.** 4096 phantoms ≈ 3-5 days (phase 2, or rent nothing — just let it run across nights).
**Training:**
- NIO-class model ≈ 5-30 M params; phase-1 tensors are small (20×surface pairs, 32³ outputs). On the laptop GPU: ≈ **2-6 hours** for 1000 epochs at reduced batch (FNO3D at 32³ is the heavy block; if tight, drop to 250-500 epochs first — their seismic ran at 250).
- NOT 8 hours of mystery: the 8.5 h figure was the classical baseline's inference. Our inference will be their headline property: sub-second per phantom.
**Total 5b MVP: a weekend** — one overnight data run + one training day + eval. All on the laptop. No new hardware, no rented GPUs.

## 6. Risks / open items

- FNO3D memory at G=48+ on 8 GB → start 32³, profile, consider factorized FNO variants if needed.
- Press-location sampling policy for training data: uniform-random over the upper surface first; the paper's Bayesian policy is for INFERENCE-time efficiency, not training-data generation — don't conflate.
- Elasticity has 2 material params (E, ν): fix ν=0.45 (as the elastography paper effectively does — they reconstruct E only, ν assumed; journal entry [1]) — reconstruct E-map only.
- Multi-component coupling: elastic NtD is a tensor operator (3-vector→3-vector); richer than EIT's scalar DtN — strictly MORE information per press, which should help, but verify the branch has capacity.
- Validation anchor: run the trained NIO on the 12 benchmark phantoms (never in training) and compare reconstructions to the elastography paper's published SSIM/PSNR class.
