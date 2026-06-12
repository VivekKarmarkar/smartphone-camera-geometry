# Does Fixing ν Make the Elasticity Inverse Problem's Uniqueness Clean?

**Date:** 2026-06-10 · **Basis:** read both Nakamura–Uhlmann papers in full (cited verbatim below).
**Papers on disk:** `papers/10.1007_BF01231541.pdf` (NU 1994, Inventiones 118:457-474, the long original — via Sci-Hub, paywalled) · `papers/10.1007_s00222-002-0276-1.pdf` (NU 2003 erratum, Inventiones 152:205-207 — via Unpaywall, clean OA).
**Vivek's question:** download both, and check whether fixing ν (e.g. to 0.3, or 0.45) makes the uniqueness problem clean/easy.

## The headline twist the papers themselves reveal (verbatim)

NU 1994 CLAIMED global uniqueness: "The DN map determines λ, μ in dimensions n ≥ 3" (Theorem 0.7, p. 458), for smooth Lamé parameters λ, μ ∈ C^∞(Ω) under strong convexity (μ>0, nλ+2μ>0).

**The 2003 erratum RETRACTS the global claim, verbatim (p. 205):** "The proof of Theorem 0.7 in [NU1] is incorrect. ... Unfortunately, we have not been able to prove the global result stated in [NU1]." The corrected **Theorem 1** holds only under an EXTRA hypothesis: "there exist ε > 0 and m ∈ ℕ such that **if ‖∇μ_i‖_{C^m(Ω)} < ε** ... we have λ1=λ2, μ1=μ2." Plain English (their closing line, p. 207): "we can uniquely identify the Lamé parameters **if μ is a-priori close to a constant.**"

So even the FULL-data, smooth-coefficient elasticity uniqueness result is conditional — μ must be near-constant. This is the genuinely-harder-than-Calderón fact I flagged earlier, now confirmed from the source.

## Does fixing ν help? Honest answer: partially, and NOT into the proven regime.

**The reparameterization:** E, ν ↔ Lamé via μ = E/(2(1+ν)), λ = Eν/((1+ν)(1−2ν)). Fix ν constant ⇒ λ = μ·[2ν/(1−2ν)], i.e. **λ becomes a fixed scalar multiple of μ, and the only unknown FIELD is E(x)** (equivalently μ(x)). Two unknown fields collapse to one.

**What fixing ν genuinely buys (real):**
1. Single unknown scalar field instead of two — matches NIO's single-coefficient-field decoder output exactly; no λ–μ disentanglement / cross-talk.
2. Strong convexity auto-satisfied for any physical ν ∈ (−1, 0.5) with E>0 — forward problem stays well-posed.

**What fixing ν does NOT buy (the honest caveat — my analysis, not a theorem in the papers):**
1. **It does NOT make μ near-constant.** NU-corrected needs ∇μ small; our phantoms have 10× stiffness inclusions ⇒ μ varies by 10× ⇒ ∇μ is large (in fact discontinuous). Fixing ν leaves E(x) (hence μ(x)) free to jump. So our samples sit OUTSIDE the proven-uniqueness hypothesis.
2. **It does NOT remove the system/vector nature.** Both NU papers' difficulty is that elasticity is a vector PDE system — the whole erratum is about CGO solutions for SYSTEMS (the "intertwining property," Eskin's result on solving ∂A + NA = 0 for invertible A). Fixing ν changes the count of unknown fields, not the vector structure. The hard part stays.
3. Both theorems assume C^∞ coefficients; our phantoms are piecewise-constant (discontinuous), outside both hypotheses on a second axis.

## Why this does NOT block us (the reframing that matters)

We do not need a uniqueness theorem to proceed, for three reasons:
1. **We have full-coverage data and SET the ground truth.** Injectivity is verified empirically — does the trained operator reconstruct held-out phantoms? Uniqueness theory only tells us the map is injective *in principle*; we can measure it directly.
2. **The relevant practical theory is inclusion DETECTION, not full-field recovery** — the enclosure/factorization-method lineage (Ikehata; Nakamura–Uhlmann themselves have enclosure-method elasticity results) handles discontinuous, high-contrast inclusions, which is closer to what our phantoms actually are.
3. **The Tactile Elastography paper reconstructs discontinuous-inclusion E-maps empirically** (their Figs. 4–5) with no uniqueness theorem in hand — it works in practice; uniqueness rigor is a "why it should work," not a gate.

## Practical recommendation on the ν value

- Fix ν to a constant: YES — standard, collapses to one unknown field, the right move.
- **0.3 vs 0.45 — a numerical-conditioning flag (my analysis):** λ/μ = 2ν/(1−2ν). At ν=0.45 → λ=9μ (stiff in dilatation, approaching the ν→0.5 incompressible singularity where λ→∞). At ν=0.3 → λ=1.5μ (far milder, better-conditioned). Our Wave-A/B phantoms used ν=0.45 (soft-tissue-like). **Tradeoff: realism (tissues/fruit are near-incompressible, ν≈0.45–0.5) vs numerical conditioning (ν=0.3 is gentler for the FEM solve and likely the NIO training data).** Worth a deliberate choice; 0.3 is the safer default for the learning pipeline, 0.45 the more physically faithful. Could even make ν a known per-sample scalar input rather than a hard constant.

## Bottom line for Vivek's question

Fixing ν is correct and helpful — one unknown field, clean NIO output, well-posed forward problem — but it is honest to say it does **NOT** make uniqueness "proven clean": the elasticity system's only rigorous global uniqueness result (NU, corrected 2003) requires μ near-constant, which our high-contrast discontinuous inclusions deliberately violate, and the vector-system difficulty survives reparameterization. We proceed anyway because we verify injectivity empirically on set ground truth, the inclusion-detection theory covers our discontinuous regime, and the elastography paper already demonstrates it works. If this ever heads to a paper, cite NU-1994 + the 2003 erratum honestly (don't cite the retracted global claim), and lean on Calderón/inclusion-detection analogies for the rigor.
