#!/usr/bin/env python
"""acceptance_prompt_fidelity.py — scripted acceptance pass for prompt_to_spec.py
(rung 3-vL Wave B.1 fidelity punch list, items: Mickey distinct-ears canon,
sphere-outer never-silently-reinterpreted, mandatory interpretation notes).

One job: fire N = 6 scripted prompts (3 Mickey variants, 2 sphere-outer
requests, 1 generic) through samples/prompt_to_spec.py (the real CLI, the real
env-scrubbed claude shell-out, model claude-haiku-4-5) and assert GEOMETRIC
PREDICATES on every returned spec:

  Mickey   -> exactly 3 spherical regions (ONE 'blobs' inclusion, 3 blobs);
              each ear tangent-or-separated from the head
              (center distance >= (r_head + r_ear) * (1 - TANGENT_REL_TOL));
              ear/head radius ratio inside the canonical silhouette band
              (read from WAVE_B1_CONTRACT.md M.3: canonical ~0.6).
  sphere   -> outer_geometry == "sphere" (NOT hemisphere — the silent
              reinterpretation Vivek hit must never happen again).
  ALL      -> non-empty "notes" (the mandatory interpretation-note discipline:
              any reinterpretation is disclosed, never silent) and the
              machine-readable validator surface present.

LLM output is probabilistic: each failed prompt gets up to MAX_REROLLS = 2
bounded re-rolls; the run PASSES at >= PASS_MIN = 5 of 6 prompts. The
deterministic GUI banner is the safety net for residual misses.

HONESTY: a claude CLI AUTH failure (prompt_to_spec exit 2) ABORTS the run
immediately — transcripts and specs are never faked. Non-auth CLI errors
(exit 4; prompt_to_spec already retried once internally) count as a failed
roll and may be re-rolled (bounded).

Artifacts (all under this script's directory):
  runs/<prompt_id>/rollK_result.json   full prompt_to_spec result (transcript)
  runs/<prompt_id>/rollK_stderr.txt    CLI stderr, when non-empty
  runs/<prompt_id>/rollK_spec.json     the validated spec, when produced
  acceptance_results.json              machine-readable pass/fail table
  PASS_FAIL_TABLE.md                   human-readable pass/fail table

Exit codes: 0 overall PASS; 1 overall FAIL (pass rate < 5/6);
2 AUTH death (run aborted honestly, partial artifacts kept).

Run:  cd "<repo>" && .venv/bin/python \
        meta/build-rung-3-vl-wave-b-1ny9q0v/acceptance/acceptance_prompt_fidelity.py
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
META_DIR = HERE.parent
REPO = META_DIR.parent.parent
SAMPLES = REPO / "samples"
PROMPT_TO_SPEC = SAMPLES / "prompt_to_spec.py"
CONTRACT = META_DIR / "WAVE_B1_CONTRACT.md"
PY = REPO / ".venv" / "bin" / "python"
RUNS_DIR = HERE / "runs"

# ---------------------------------------------------------------------------
# Frozen bands (read from WAVE_B1_CONTRACT.md — never invented here)
# ---------------------------------------------------------------------------
# M.3 freezes the canonical Mickey silhouette: "canonical ear/head ratio
# ~ 0.6, tangent-or-separated". The ratio band is canonical +/- RATIO_HALFWIDTH
# (0.2), i.e. [0.4, 0.8]: wide enough to absorb LLM jitter around the 0.5-0.7
# range the prompt teaches, narrow enough to fail degenerate silhouettes
# (ears == head at 1.0; vestigial ears < 0.4). The contract states the
# tangency PREDICATE (center distance >= r_head + r_ear) without a numeric
# epsilon; TANGENT_REL_TOL = 0.02 (2% relative) is the frozen tolerance band
# of this acceptance gate so exact-tangency authored with rounded millimetre
# coordinates still counts as tangent.
RATIO_HALFWIDTH = 0.2
TANGENT_REL_TOL = 0.02
PASS_MIN = 5          # required passes out of N_PROMPTS
MAX_REROLLS = 2       # bounded re-rolls per failed prompt (<= 3 rolls total)
ROLL_TIMEOUT_S = 600  # generous: prompt_to_spec may use up to 4 LLM attempts

EXIT_PASS, EXIT_FAIL, EXIT_AUTH = 0, 1, 2


def read_canonical_ratio(contract_path: Path) -> float:
    """Read the frozen canonical ear/head ratio out of WAVE_B1_CONTRACT.md (M.3)."""
    text = contract_path.read_text()
    m = re.search(r"canonical ear/head ratio\s*[≈~]\s*([0-9.]+)", text)
    if not m:
        raise RuntimeError(
            f"WAVE_B1_CONTRACT.md no longer states the canonical ear/head ratio "
            f"(searched {contract_path}) — refusing to invent a band"
        )
    if "tangent-or-separated" not in text:
        raise RuntimeError(
            "WAVE_B1_CONTRACT.md no longer states 'tangent-or-separated' — "
            "refusing to assert a tangency predicate the contract dropped"
        )
    return float(m.group(1))


# ---------------------------------------------------------------------------
# The 6 scripted prompts
# ---------------------------------------------------------------------------

PROMPTS = [
    # >= 3 Mickey variants
    ("mickey_hemisphere", "mickey",
     "a hemisphere phantom with a stiff Mickey Mouse shaped inclusion in the middle"),
    ("mickey_dome_distinct", "mickey",
     "a soft 4 cm dome containing a hard Mickey-Mouse blob — a head with two "
     "clearly distinct ears"),
    ("mickey_cube", "mickey",
     "make me a Mickey Mouse phantom: a soft cube with a stiff mickey head and "
     "ears buried inside"),
    # >= 2 sphere-outer requests
    ("sphere_core", "sphere",
     "a sphere phantom, 1 cm radius, soft, with a small stiff sphere at its center"),
    ("ball_top", "sphere",
     "I want a soft ball resting on the ground with a stiff inclusion near the top"),
    # >= 1 generic
    ("generic_block", "generic",
     "a soft rectangular block with two stiff spheres at different depths"),
]


# ---------------------------------------------------------------------------
# Predicates (pure functions: spec -> list of failure strings)
# ---------------------------------------------------------------------------

def check_universal(result: dict) -> list[str]:
    """Every returned spec: ok, machine-readable validator surface, non-empty notes."""
    fails: list[str] = []
    if not result.get("ok"):
        fails.append(f"result.ok != true ({result.get('error_kind')}: "
                     f"{str(result.get('error'))[:200]})")
        return fails
    spec = result.get("spec") or {}
    validator = result.get("validator") or {}
    for key in ("warnings", "clamp_warnings", "n_warnings", "n_clamps"):
        if key not in validator:
            fails.append(f"validator surface missing key {key!r}")
    notes = spec.get("notes")
    if not (isinstance(notes, list) and notes
            and all(isinstance(n, str) and n.strip() for n in notes)):
        fails.append("notes empty/missing — interpretation-note discipline violated")
    return fails


def check_mickey(spec: dict, ratio_band: tuple[float, float]) -> list[str]:
    """Exactly 3 spherical regions; ears tangent-or-separated; ratio in band."""
    fails: list[str] = []
    incs = spec.get("inclusions") or []
    blob_incs = [i for i in incs if i.get("shape") == "blobs"]
    if len(blob_incs) != 1:
        fails.append(f"expected exactly ONE 'blobs' inclusion, got {len(blob_incs)} "
                     f"(shapes: {[i.get('shape') for i in incs]})")
        return fails
    blobs = (blob_incs[0].get("pose") or {}).get("blobs") or []
    if len(blobs) != 3:
        fails.append(f"expected exactly 3 spherical regions (blobs), got {len(blobs)}")
        return fails
    head = max(blobs, key=lambda b: b["radius_m"])
    ears = [b for b in blobs if b is not head]
    lo, hi = ratio_band
    for j, ear in enumerate(ears):
        d = math.dist(head["center_m"], ear["center_m"])
        need = (head["radius_m"] + ear["radius_m"]) * (1.0 - TANGENT_REL_TOL)
        if d < need:
            fails.append(
                f"ear[{j}] sunk into head: center distance {d*1e3:.3f} mm < "
                f"(r_head + r_ear)*(1-{TANGENT_REL_TOL:g}) = {need*1e3:.3f} mm")
        ratio = ear["radius_m"] / head["radius_m"]
        if not (lo <= ratio <= hi):
            fails.append(f"ear[{j}]/head radius ratio {ratio:.3f} outside the "
                         f"canonical band [{lo:.2f}, {hi:.2f}]")
    return fails


def check_sphere(spec: dict) -> list[str]:
    """Sphere requests come back as a FULL sphere outer — never a hemisphere."""
    outer = spec.get("outer_geometry")
    if outer != "sphere":
        return [f"outer_geometry == {outer!r}, expected 'sphere' "
                f"(silent reinterpretation forbidden)"]
    return []


def evaluate(kind: str, result: dict, ratio_band: tuple[float, float]) -> list[str]:
    fails = check_universal(result)
    if not result.get("ok"):
        return fails
    spec = result["spec"]
    if kind == "mickey":
        fails += check_mickey(spec, ratio_band)
    elif kind == "sphere":
        fails += check_sphere(spec)
    return fails


# ---------------------------------------------------------------------------
# One roll = one prompt_to_spec CLI invocation
# ---------------------------------------------------------------------------

class AuthDeath(RuntimeError):
    """claude CLI credential failure (prompt_to_spec exit 2) — abort honestly."""


def run_roll(prompt_id: str, text: str, roll: int) -> dict:
    out_dir = RUNS_DIR / prompt_id
    out_dir.mkdir(parents=True, exist_ok=True)
    result_path = out_dir / f"roll{roll}_result.json"
    cmd = [str(PY), str(PROMPT_TO_SPEC), text, "-o", str(result_path)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=ROLL_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error_kind": "cli_error",
                "error": f"acceptance harness timeout after {ROLL_TIMEOUT_S}s"}
    if proc.stderr.strip():
        (out_dir / f"roll{roll}_stderr.txt").write_text(proc.stderr)
    if proc.returncode == 2:
        raise AuthDeath(proc.stderr.strip()[:1000] or "prompt_to_spec exit 2")
    try:
        result = json.loads(result_path.read_text()) if result_path.exists() \
            else json.loads(proc.stdout)
    except (json.JSONDecodeError, ValueError):
        result = {"ok": False, "error_kind": "cli_error",
                  "error": f"unparseable prompt_to_spec output "
                           f"(exit {proc.returncode}): {proc.stdout[:500]}"}
    if result.get("ok"):
        (out_dir / f"roll{roll}_spec.json").write_text(
            json.dumps(result["spec"], indent=2) + "\n")
    return result


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    canonical = read_canonical_ratio(CONTRACT)
    ratio_band = (canonical - RATIO_HALFWIDTH, canonical + RATIO_HALFWIDTH)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    started = _dt.datetime.now(_dt.timezone.utc).isoformat()
    pts_sha = hashlib.sha256(PROMPT_TO_SPEC.read_bytes()).hexdigest()

    rows: list[dict] = []
    auth_death: str | None = None

    for prompt_id, kind, text in PROMPTS:
        row = {"prompt_id": prompt_id, "kind": kind, "text": text, "rolls": []}
        rows.append(row)
        try:
            for roll in range(1, MAX_REROLLS + 2):
                result = run_roll(prompt_id, text, roll)
                fails = evaluate(kind, result, ratio_band)
                row["rolls"].append({
                    "roll": roll,
                    "ok": bool(result.get("ok")),
                    "attempts": result.get("attempts"),
                    "n_clamps": (result.get("validator") or {}).get("n_clamps"),
                    "failures": fails,
                })
                print(f"[{prompt_id}] roll {roll}: "
                      f"{'PASS' if not fails else 'FAIL — ' + '; '.join(fails)}")
                if not fails:
                    break
        except AuthDeath as exc:
            auth_death = str(exc)
            row["rolls"].append({"roll": len(row["rolls"]) + 1, "ok": False,
                                 "failures": [f"AUTH death: {auth_death}"]})
            print(f"[{prompt_id}] AUTH FAILURE — aborting the acceptance run "
                  f"honestly (no transcripts are faked): {auth_death}")
            break
        row["passed"] = bool(row["rolls"]) and not row["rolls"][-1]["failures"]

    n_pass = sum(1 for r in rows if r.get("passed"))
    overall = (auth_death is None) and (n_pass >= PASS_MIN)

    summary = {
        "started_utc": started,
        "finished_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "prompt_to_spec_sha256": pts_sha,
        "contract": str(CONTRACT),
        "bands": {
            "canonical_ear_head_ratio": canonical,
            "ratio_band": list(ratio_band),
            "tangent_rel_tol": TANGENT_REL_TOL,
        },
        "pass_min": PASS_MIN, "max_rerolls": MAX_REROLLS,
        "n_prompts": len(PROMPTS), "n_pass": n_pass,
        "auth_death": auth_death,
        "overall": "PASS" if overall else ("AUTH_ABORT" if auth_death else "FAIL"),
        "prompts": rows,
    }
    (HERE / "acceptance_results.json").write_text(json.dumps(summary, indent=2) + "\n")

    lines = [
        "# Acceptance pass/fail table — prompt_to_spec fidelity (Wave B.1)",
        "",
        f"*Run started {started}; prompt_to_spec.py sha256 `{pts_sha[:16]}…`;*",
        f"*bands from WAVE_B1_CONTRACT.md M.3: canonical ear/head ratio "
        f"{canonical:g} → band [{ratio_band[0]:.2f}, {ratio_band[1]:.2f}]; "
        f"tangency tolerance {TANGENT_REL_TOL:g} (relative); "
        f"pass rate required ≥ {PASS_MIN}/{len(PROMPTS)}; "
        f"≤ {MAX_REROLLS} re-rolls per failed prompt.*",
        "",
        "| prompt | kind | rolls | verdict | last-roll failures |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        last = r["rolls"][-1]["failures"] if r["rolls"] else ["never ran"]
        lines.append(
            f"| `{r['prompt_id']}` | {r['kind']} | {len(r['rolls'])} | "
            f"{'**PASS**' if r.get('passed') else 'FAIL'} | "
            f"{'—' if r.get('passed') else '; '.join(last)} |")
    lines += [
        "",
        f"**Overall: {summary['overall']}** — {n_pass}/{len(PROMPTS)} prompts "
        f"passed (threshold {PASS_MIN}).",
        "",
        "The deterministic GUI banner (validator/clamp surface mirrored loudly) "
        "is the safety net for residual probabilistic misses.",
    ]
    if auth_death:
        lines += ["", f"**AUTH ABORT:** {auth_death} — run stopped honestly; "
                      "no transcript or spec was fabricated."]
    (HERE / "PASS_FAIL_TABLE.md").write_text("\n".join(lines) + "\n")

    print(f"\nOverall: {summary['overall']} ({n_pass}/{len(PROMPTS)})")
    if auth_death:
        return EXIT_AUTH
    return EXIT_PASS if overall else EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
