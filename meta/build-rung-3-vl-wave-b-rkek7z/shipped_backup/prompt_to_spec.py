#!/usr/bin/env python
"""prompt_to_spec.py — natural language -> schema-valid phantom spec (rung 3-vL Wave B).

One job: turn a free-form description (typed text or a voice transcript) into ONE
sample-library spec that passes sample_schema.json (jsonschema) AND
ceiling_validator.validate_spec, returning the validated spec plus the machine-
readable clamp/warn surface for the GUI panel.

Pipeline (composition only — no shipped file is touched):
  1. Build a prompt embedding samples/sample_schema.json plus four FEW-SHOT
     examples (Wave A box+sphere; new-outer cylinder+hole+inclusion; a
     canonical MICKEY-MOUSE blobs composition with DISTINCT tangent-or-separated
     ears, WAVE_B1_CONTRACT M.3 silhouette; a Wave B.1 SPHERE-OUTER example —
     a sphere request is honored as a full sphere, never silently reinterpreted
     as a hemisphere). The prompt makes interpretation notes MANDATORY: any
     reinterpretation/substitution/approximation is disclosed in "notes",
     never silent.
  2. Shell out to the locally-authenticated claude CLI:
       env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT claude -p <prompt> --model claude-haiku-4-5
  3. Extract the JSON block; validate with jsonschema; on invalid output retry
     up to 3 times, appending the validation error to the retry prompt.
  4. Pass the result through ceiling_validator.validate_spec and return
     {spec, warnings, clamp_warnings, attempts, ...}.

Exit codes (CLI): 0 success; 2 AUTH (claude CLI credential failure);
3 INVALID (model never produced a valid spec within the retry budget);
4 CLI_ERROR (claude CLI failed for a non-auth reason, after one transient retry).

Usage:
  .venv/bin/python samples/prompt_to_spec.py "<text>" [-o out.json]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import jsonschema

SAMPLES_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = SAMPLES_DIR / "sample_schema.json"

sys.path.insert(0, str(SAMPLES_DIR))
from ceiling_validator import SpecValidationError, clamp_warnings, validate_spec  # noqa: E402

DEFAULT_MODEL = "claude-haiku-4-5"
DEFAULT_TIMEOUT_S = 120
MAX_ATTEMPTS = 4  # 1 initial call + up to 3 retries on invalid output

EXIT_OK, EXIT_AUTH, EXIT_INVALID, EXIT_CLI = 0, 2, 3, 4

_AUTH_MARKERS = (
    "not logged in", "please run /login", "/login", "log in", "login",
    "authentication", "unauthorized", "401", "invalid api key", "api key",
    "credit balance", "billing", "oauth", "token has expired", "credentials",
    "subscription",
)


class ClaudeCliError(RuntimeError):
    """The claude CLI itself failed (non-auth: crash, timeout, bad invocation)."""


class ClaudeAuthError(ClaudeCliError):
    """The claude CLI failed with a credential/auth-shaped error."""


# ---------------------------------------------------------------------------
# Few-shot examples (lean; E as plain requested numbers — pre-validation form)
# ---------------------------------------------------------------------------

FEW_SHOT = [
    (
        "a 1 cm soft cube with a hard 2 mm sphere buried just under the top face",
        {
            "name": "wave_a_box_sphere",
            "outer_geometry": "box",
            "dimensions": {"size_m": [0.01, 0.01, 0.01]},
            "E_matrix": 100000.0,
            "nu": 0.45,
            "inclusions": [
                {
                    "shape": "sphere",
                    "pose": {"center_m": [0.005, 0.005, 0.0075], "radius_m": 0.002},
                    "E": 1000000.0,
                }
            ],
            "route": "fem_internals",
            "boundary": {"bottom_face_fixed": True},
            "notes": [
                "Wave A pattern: box spec frame [0,L]^3, bottom face z=0 fixed; "
                "sphere fully interior, 10x contrast (validator-clean)."
            ],
        },
    ),
    (
        "a wide flat cylinder with a coaxial through-hole and a stiff sphere "
        "touching the side wall near the top",
        {
            "name": "cylinder_hole_inclusion",
            "outer_geometry": "cylinder",
            "dimensions": {"radius_m": 0.055, "height_m": 0.032},
            "E_matrix": 10000.0,
            "nu": 0.45,
            "inclusions": [
                {
                    "shape": "sphere",
                    "role": "inclusion",
                    "pose": {"center_m": [0.044, 0.0, 0.023], "radius_m": 0.009},
                    "E": 100000.0,
                },
                {
                    "shape": "cake",
                    "role": "hole",
                    "pose": {
                        "tiers": [
                            {
                                "base_center_m": [0.0, 0.0, 0.0],
                                "radius_m": 0.027,
                                "height_m": 0.032,
                            }
                        ]
                    },
                    "E": 1000.0,
                },
            ],
            "route": "fem_internals",
            "boundary": {"bottom_face_fixed": True},
            "notes": [
                "New-outer pattern: cylinder axis +z through (0,0), base disk z=0. "
                "A hole is a region with role 'hole' and E exactly 1000 Pa (the floor); "
                "the hole anchors the 100x contrast cap, so every E here is in [1e3, 1e5] Pa."
            ],
        },
    ),
    (
        "a hemisphere phantom with a Mickey-Mouse-shaped stiff inclusion inside",
        {
            "name": "hemisphere_mickey_mouse",
            "outer_geometry": "hemisphere",
            "dimensions": {"radius_m": 0.04},
            "E_matrix": 100000.0,
            "nu": 0.45,
            "inclusions": [
                {
                    "shape": "blobs",
                    "pose": {
                        "blobs": [
                            {"center_m": [0.0, 0.0, 0.018], "radius_m": 0.008},
                            {"center_m": [-0.0085, 0.0, 0.0285], "radius_m": 0.005},
                            {"center_m": [0.0085, 0.0, 0.0285], "radius_m": 0.005},
                        ]
                    },
                    "E": 1000000.0,
                }
            ],
            "route": "fem_internals",
            "boundary": {"bottom_face_fixed": True},
            "notes": [
                "CANONICAL MICKEY-MOUSE silhouette (WAVE_B1_CONTRACT M.3): exactly "
                "THREE spheres in ONE 'blobs' inclusion — one head plus two smaller "
                "DISTINCT ears. Each ear is tangent-or-separated from the head: "
                "center distance 13.51 mm >= r_head + r_ear = 13 mm, so the ears "
                "read as ears, never sunk into the head. Ear/head radius ratio "
                "5/8 = 0.625 (canonical ~0.6). All blobs strictly inside the "
                "dome-up hemisphere (flat base z=0, apex z=R). Request honored "
                "exactly; no substitutions."
            ],
        },
    ),
    (
        "a soft 1 cm ball resting on the ground with a hard 2.5 mm core at its "
        "center",
        {
            "name": "sphere_outer_core",
            "outer_geometry": "sphere",
            "dimensions": {"radius_m": 0.01},
            "E_matrix": 100000.0,
            "nu": 0.45,
            "inclusions": [
                {
                    "shape": "sphere",
                    "pose": {"center_m": [0.0, 0.0, 0.01], "radius_m": 0.0025},
                    "E": 1000000.0,
                }
            ],
            "route": "fem_internals",
            "boundary": {"bottom_face_fixed": True},
            "notes": [
                "SPHERE OUTER is supported DIRECTLY (WAVE_B1_CONTRACT Contract M): "
                "a request for a sphere/ball/orb body is a FULL sphere tangent to "
                "the ground plane at z=0 — center (0,0,R), z in [0, 2R] — NEVER "
                "reinterpreted as a hemisphere. 'bottom_face_fixed' on a sphere "
                "means the pinned tangent patch at z=0, not a body-shape change. "
                "Inclusion at the sphere center (0,0,R), strictly interior. "
                "Request honored exactly; no substitutions."
            ],
        },
    ),
]


# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

def build_prompt(text: str, schema: dict, error_feedback: str | None = None) -> str:
    parts = [
        "You convert a natural-language phantom description into ONE JSON spec "
        "for a soft-body elastography sample library.",
        "",
        "OUTPUT RULES (binding):",
        "- Reply with EXACTLY one fenced code block ```json ... ``` containing one "
        "JSON object, and nothing else. No prose before or after the block.",
        "- The object MUST validate against the JSON Schema below. "
        "ALWAYS emit a schema-valid spec, no matter what the input says.",
        "- Never refuse and never ask questions. Interpret arbitrary, rambling, or "
        "off-topic speech LOOSELY as a phantom description: extract whatever "
        "geometric or material hints exist; if none exist at all, fall back to a "
        "1 cm box with a centered sphere inclusion and record your interpretation "
        "in the \"notes\" array.",
        "",
        "AUTHORING RULES:",
        "- All lengths are SI metres. With no sizes given, use a centimetre-scale "
        "body (0.01-0.1 m).",
        "- Frame: z up. Box: spec frame [0,Lx]x[0,Ly]x[0,Lz], bottom face z=0. "
        "Cylinder/hemisphere/hyperboloid: axis +z through (x,y)=(0,0), bottom of "
        "the body at z=0; the hemisphere is DOME-UP (flat base z=0, apex z=R). "
        "Sphere: a FULL ball tangent to the ground plane — center (0,0,R), "
        "z from 0 to 2R.",
        "- outer_geometry 'sphere' is FULLY SUPPORTED: when the user asks for a "
        "sphere / ball / orb / globe BODY, emit outer_geometry \"sphere\" with "
        "dimensions {\"radius_m\": R}. NEVER substitute \"hemisphere\" (or any "
        "other outer) for a requested sphere.",
        "- Every inclusion must lie strictly inside the outer body.",
        "- Young's moduli are Pa: positive numbers in [1e3, 1e6] with pairwise "
        "ratio <= 100x. If the user gives unitless/relative stiffness values "
        "(e.g. background 1, inclusion 10), PRESERVE THEIR RATIO and map into the "
        "band (e.g. 1e5 and 1e6 Pa). Write plain numbers, not {requested, applied} "
        "pairs.",
        "- A hole/cavity/void is an inclusion with \"role\": \"hole\" and E exactly "
        "1000 (the floor); holes force every other E to stay <= 1e5 Pa (100x cap).",
        "- Composite named shapes (Mickey Mouse, snowman, dumbbell, ...) are ONE "
        "\"blobs\" inclusion whose spheres compose the shape.",
        "- MICKEY MOUSE canon (binding silhouette, WAVE_B1_CONTRACT M.3): exactly "
        "THREE spheres in ONE \"blobs\" inclusion — one head plus two smaller "
        "DISTINCT ears placed symmetrically above/beside it. Each ear must be "
        "tangent to or separated from the head: center distance >= r_head + "
        "r_ear (ears NEVER sink into the head — merged ears destroy the "
        "silhouette). Ear/head radius ratio in 0.5-0.7 (canonical ~0.6). The "
        "two ears must not overlap each other.",
        "- Always: \"nu\": 0.45, \"route\": \"fem_internals\", "
        "\"boundary\": {\"bottom_face_fixed\": true}, and a short slug \"name\".",
        "- INTERPRETATION NOTES ARE MANDATORY: always emit a non-empty \"notes\" "
        "array. ANY reinterpretation, substitution, or approximation of the "
        "user's request — geometry swapped or simplified, sizes invented, "
        "stiffness values remapped into the legal band, unsupported features "
        "dropped, ambiguity resolved by assumption — MUST be disclosed there "
        "explicitly. SILENT reinterpretation is forbidden. If the request was "
        "honored exactly, say so in notes.",
        "",
        "JSON SCHEMA (the spec must validate against this):",
        json.dumps(schema, indent=2),
        "",
        "FEW-SHOT EXAMPLES:",
    ]
    for i, (user, spec) in enumerate(FEW_SHOT, 1):
        parts += [
            "",
            f"Example {i} — description:",
            user,
            f"Example {i} — spec:",
            "```json",
            json.dumps(spec, indent=2),
            "```",
        ]
    if error_feedback:
        parts += [
            "",
            "YOUR PREVIOUS OUTPUT FAILED VALIDATION. The validation error was:",
            error_feedback,
            "Emit a corrected, fully schema-valid spec this time.",
        ]
    parts += ["", "Now convert this description:", text.strip(), "", "Spec:"]
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# claude CLI call
# ---------------------------------------------------------------------------

def _looks_like_auth(blob: str) -> bool:
    low = blob.lower()
    return any(m in low for m in _AUTH_MARKERS)


def call_claude(prompt: str, model: str = DEFAULT_MODEL,
                timeout_s: int = DEFAULT_TIMEOUT_S) -> str:
    """One claude CLI call. Raises ClaudeAuthError / ClaudeCliError on failure."""
    cmd = [
        "env", "-u", "CLAUDECODE", "-u", "CLAUDE_CODE_ENTRYPOINT",
        "claude", "-p", prompt, "--model", model,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired as exc:
        raise ClaudeCliError(f"claude CLI timed out after {timeout_s}s") from exc
    except FileNotFoundError as exc:
        raise ClaudeCliError("claude CLI not found on PATH") from exc
    if proc.returncode != 0:
        blob = (proc.stderr or "") + "\n" + (proc.stdout or "")
        msg = f"claude CLI exited {proc.returncode}: {blob.strip()[:2000]}"
        if _looks_like_auth(blob):
            raise ClaudeAuthError(msg)
        raise ClaudeCliError(msg)
    if not proc.stdout.strip():
        raise ClaudeCliError("claude CLI exited 0 but produced empty output")
    return proc.stdout


# ---------------------------------------------------------------------------
# JSON extraction + validation
# ---------------------------------------------------------------------------

_FENCE_RE = re.compile(r"```(?:json)?\s*\n(.*?)```", re.DOTALL)


def extract_json(text: str) -> dict:
    """Pull the first JSON object out of model output (fenced block, else raw scan)."""
    for block in _FENCE_RE.findall(text):
        try:
            obj = json.loads(block)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            continue
    decoder = json.JSONDecoder()
    for pos in (m.start() for m in re.finditer(r"\{", text)):
        try:
            obj, _ = decoder.raw_decode(text, pos)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            continue
    raise ValueError("no JSON object found in model output")


def schema_check(spec: dict, schema: dict) -> None:
    """Raise jsonschema.ValidationError with the best (deepest) error if invalid."""
    validator = jsonschema.Draft202012Validator(schema)
    errors = list(validator.iter_errors(spec))
    if errors:
        best = jsonschema.exceptions.best_match(errors)
        raise best


# ---------------------------------------------------------------------------
# Core API
# ---------------------------------------------------------------------------

def prompt_to_spec(text: str, model: str = DEFAULT_MODEL,
                   max_attempts: int = MAX_ATTEMPTS,
                   timeout_s: int = DEFAULT_TIMEOUT_S) -> dict:
    """NL text -> validated spec + clamp/warn surface (machine-readable).

    Returns {"ok": True, "spec", "validator": {warnings, clamp_warnings, ...},
    "attempts", ...} on success.  Raises ClaudeAuthError / ClaudeCliError when
    the CLI itself fails (one transient retry on non-auth CLI errors), and
    ValueError when the model never produced a valid spec within the budget.
    """
    schema = json.loads(SCHEMA_PATH.read_text())
    feedback: str | None = None
    last_error = "no attempt ran"
    transient_retried = False
    attempt = 0
    while attempt < max_attempts:
        attempt += 1
        prompt = build_prompt(text, schema, error_feedback=feedback)
        try:
            raw = call_claude(prompt, model=model, timeout_s=timeout_s)
        except ClaudeAuthError:
            raise  # credential death: never retried, never faked
        except ClaudeCliError:
            if transient_retried:
                raise
            transient_retried = True  # one transient retry, same attempt budget
            attempt -= 1
            continue
        try:
            candidate = extract_json(raw)
            schema_check(candidate, schema)
            validated, warnings = validate_spec(candidate)
            schema_check(validated, schema)  # post-validator form must also validate
        except (ValueError, SpecValidationError, jsonschema.ValidationError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            feedback = last_error[:2000]
            continue
        return {
            "ok": True,
            "source_text": text,
            "model": model,
            "attempts": attempt,
            "spec": validated,
            "validator": {
                "warnings": warnings,
                "clamp_warnings": clamp_warnings(warnings),
                "n_warnings": len(warnings),
                "n_clamps": len(clamp_warnings(warnings)),
            },
        }
    raise ValueError(
        f"model produced no schema-valid spec in {max_attempts} attempts; "
        f"last error: {last_error}"
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Natural-language phantom description -> validated sample spec."
    )
    ap.add_argument("text", help="the description (typed text or a voice transcript)")
    ap.add_argument("-o", "--output", type=Path, default=None,
                    help="write the result JSON here (also printed to stdout)")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--max-attempts", type=int, default=MAX_ATTEMPTS)
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S,
                    help="per-CLI-call timeout in seconds")
    args = ap.parse_args(argv)

    try:
        result = prompt_to_spec(args.text, model=args.model,
                                max_attempts=args.max_attempts,
                                timeout_s=args.timeout)
        code = EXIT_OK
    except ClaudeAuthError as exc:
        result = {"ok": False, "error_kind": "auth", "error": str(exc)}
        print(f"AUTH FAILURE (claude CLI credentials): {exc}", file=sys.stderr)
        code = EXIT_AUTH
    except ClaudeCliError as exc:
        result = {"ok": False, "error_kind": "cli_error", "error": str(exc)}
        print(f"CLI ERROR (claude CLI, non-auth): {exc}", file=sys.stderr)
        code = EXIT_CLI
    except ValueError as exc:
        result = {"ok": False, "error_kind": "invalid", "error": str(exc)}
        print(f"INVALID OUTPUT (model never validated): {exc}", file=sys.stderr)
        code = EXIT_INVALID

    blob = json.dumps(result, indent=2)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(blob + "\n")
    print(blob)
    return code


if __name__ == "__main__":
    sys.exit(main())
