#!/usr/bin/env python
"""ai_suggest.py — AI-suggested library entries (rung 3-vL Wave B.3, Phase 6).

One job: ask the locally-authenticated claude CLI for ONE novel phantom
description that is distinct from every entry already in the sample library,
then (optionally) push it through the EXISTING shipped pipeline — running the
shipped modules AS-IS, never re-implementing them:

  suggestion (this module, creative brief -> one-line description)
    -> .venv/bin/python samples/prompt_to_spec.py "<description>"   (spec + validate)
    -> save spec to samples/specs/<name>.json  (tag auto, category "C" FORCED —
       customs are the deletable category; benchmarks stay protected, O-C3/O-C5)
    -> .venv/bin/python samples/builder.py <spec.json>              (Genesis build)
    -> .venv/bin/python samples/knife.py <entry>                    (3 cross-section PNGs)

Reuse discipline (binding):
  * The claude CLI call is the EXACT shipped invocation — `call_claude` is
    IMPORTED from samples/prompt_to_spec.py (env -u CLAUDECODE -u
    CLAUDE_CODE_ENTRYPOINT claude -p <prompt> --model claude-haiku-4-5),
    same model default, same timeout, same auth/CLI error taxonomy.
  * Diversity context comes from library_meta.filter_entries: every existing
    entry (benchmark = protected, custom = deletable) is listed in the brief
    and the model is required to propose a NEW (outer body, region shapes)
    combination.
  * Bounded retry: if a generated description fails the downstream spec
    validation (prompt_to_spec exit 3), a NEW description is requested with
    the validation error as feedback — at most MAX_SUGGEST_ATTEMPTS (3)
    attempts, then a clean error. NEVER an infinite loop. Auth (exit 2) and
    CLI (exit 4) failures surface immediately, never retried here.
  * Builds are STRICTLY SERIAL: one GPU, one Genesis build at a time; the
    first kernel compile takes ~22 s — a build is never killed before ~120 s
    (BUILD_TIMEOUT_S is generous: 1800 s).

CLI:
  .venv/bin/python samples/ai_suggest.py                 # ONE suggestion (prints the prompt text)
  .venv/bin/python samples/ai_suggest.py --build         # suggest + spec + validate + build + knife
  .venv/bin/python samples/ai_suggest.py --batch N --build   # N serial end-to-end cycles

Exit codes: 0 success; 2 AUTH (claude CLI credentials); 3 INVALID (no valid
spec within the retry budget); 4 CLI_ERROR (claude CLI non-auth failure);
5 BUILD failure (builder nonzero / NaN / missing record); 6 KNIFE failure.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SAMPLES_DIR.parent
VENV_PY = str(PROJECT_DIR / ".venv" / "bin" / "python")
PROMPT_TO_SPEC = str(SAMPLES_DIR / "prompt_to_spec.py")
BUILDER = str(SAMPLES_DIR / "builder.py")
KNIFE = str(SAMPLES_DIR / "knife.py")
SPECS_DIR = SAMPLES_DIR / "specs"
BUILD_LOG_PATH = SAMPLES_DIR / "build_log.json"

if str(SAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(SAMPLES_DIR))

# The EXACT shipped claude -p invocation (env-scrubbed subprocess, model,
# flags) — imported, not re-implemented (prompt_to_spec.py is byte-frozen).
from prompt_to_spec import (  # noqa: E402
    DEFAULT_MODEL,
    DEFAULT_TIMEOUT_S,
    ClaudeAuthError,
    ClaudeCliError,
    call_claude,
)
import library_meta  # noqa: E402  — tag/category/roster policy (stdlib-only)

MAX_SUGGEST_ATTEMPTS = 3      # bounded retry on downstream validation failure
DEFAULT_TAG = "ai_suggested"  # headless auto-tag; category "C" is FORCED regardless
BUILD_TIMEOUT_S = 1800        # generous — never kill a Genesis build before ~120 s
KNIFE_TIMEOUT_S = 600

EXIT_OK, EXIT_AUTH, EXIT_INVALID, EXIT_CLI, EXIT_BUILD, EXIT_KNIFE = 0, 2, 3, 4, 5, 6

# prompt_to_spec.py CLI exit codes (its shipped contract)
P2S_OK, P2S_AUTH, P2S_INVALID, P2S_CLI = 0, 2, 3, 4

_FENCE_EDGE_RE = re.compile(r"^```[A-Za-z]*\s*|\s*```$")


class SuggestError(RuntimeError):
    """A clean, surfaced failure of the suggest/build pipeline."""

    def __init__(self, message: str, exit_code: int):
        super().__init__(message)
        self.exit_code = exit_code


# ---------------------------------------------------------------------------
# Diversity context — the current library, with category semantics
# ---------------------------------------------------------------------------

def _entry_line(entry_id: str, protected: bool) -> str:
    """One brief line per existing entry: outer body + region shapes (+roles)."""
    try:
        spec = library_meta.read_spec(entry_id)
    except (FileNotFoundError, json.JSONDecodeError):
        return f"- {entry_id} [{'benchmark' if protected else 'custom'}]"
    outer = spec.get("outer_geometry", "box")
    regions = ", ".join(
        f"{inc.get('shape', '?')}"
        + (f"({inc['role']})" if inc.get("role", "inclusion") != "inclusion" else "")
        for inc in (spec.get("inclusions") or [])
    ) or "homogeneous"
    kind = "benchmark (protected)" if protected else "custom (deletable)"
    return f"- {entry_id} [{kind}]: outer={outer}; regions={regions}"


def library_context_lines() -> list[str]:
    """Every entry in samples/specs/, benchmark-vs-custom per library_meta policy."""
    bench = set(library_meta.filter_entries("benchmark"))
    return [_entry_line(eid, protected=(eid in bench))
            for eid in library_meta.filter_entries("all")]


# ---------------------------------------------------------------------------
# Creative brief + suggestion call
# ---------------------------------------------------------------------------

def build_brief(entry_lines: list[str], session_lines: list[str],
                feedback: str | None = None) -> str:
    parts = [
        "You are the creative director of a soft-body elastography sample "
        "library: synthetic phantoms for continuum-mechanics simulation "
        "(finite-element soft bodies with internal stiffness contrast).",
        "",
        "TASK: propose exactly ONE new phantom as a short natural-language "
        "description — one sentence, under 50 words, plain text. A separate "
        "text-to-spec compiler will turn your sentence into a JSON spec, so "
        "be concrete: outer body shape and approximate size, plus one or two "
        "internal regions with placement and relative stiffness "
        "(soft/stiff, or a ratio of at most 100x).",
        "",
        "SUPPORTED VOCABULARY (the compiler supports ONLY these):",
        "- outer body: box, cylinder, hemisphere (dome-up), hyperboloid, "
        "sphere (a full ball resting on the ground)",
        "- internal regions: sphere, cone, torus, cake (stacked-disk tiers), "
        "blobs (a composition of spheres, e.g. snowman or dumbbell), or a "
        "hole/cavity (a void region)",
        "- sizes: centimetre scale (bodies roughly 1-10 cm)",
        "",
        "NOVELTY (binding): the library already contains the entries below. "
        "Your proposal must differ from EVERY listed entry in its "
        "(outer body, region shapes) combination — never re-propose a "
        "combination that already exists.",
        "",
        "EXISTING ENTRIES:",
        *entry_lines,
    ]
    if session_lines:
        parts += [
            "",
            "ALREADY PROPOSED IN THIS SESSION (these combinations are also "
            "taken — do not repeat them):",
            *session_lines,
        ]
    if feedback:
        parts += [
            "",
            "YOUR PREVIOUS PROPOSAL FAILED downstream spec validation:",
            feedback,
            "Propose a DIFFERENT and geometrically SIMPLER phantom this time "
            "(same output rules).",
        ]
    parts += [
        "",
        "OUTPUT RULES (binding):",
        "- Output ONLY the one-sentence description. No JSON, no markdown, "
        "no quotation marks, no preamble, no explanation.",
    ]
    return "\n".join(parts)


def _clean_suggestion(raw: str) -> str:
    """Normalize model output to one plain line (defensive against fences/quotes)."""
    text = _FENCE_EDGE_RE.sub("", raw.strip()).strip()
    text = " ".join(text.split())
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    if not text:
        raise ClaudeCliError("claude CLI returned an empty suggestion")
    return text


def suggest_description(entry_lines: list[str], session_lines: list[str],
                        model: str = DEFAULT_MODEL,
                        timeout_s: int = DEFAULT_TIMEOUT_S,
                        feedback: str | None = None) -> str:
    """ONE creative-brief claude call -> one-line phantom description."""
    brief = build_brief(entry_lines, session_lines, feedback=feedback)
    return _clean_suggestion(call_claude(brief, model=model, timeout_s=timeout_s))


# ---------------------------------------------------------------------------
# Shipped-module subprocess steps (run AS-IS, strictly serial)
# ---------------------------------------------------------------------------

def run_prompt_to_spec(description: str, model: str,
                       timeout_s: int) -> tuple[int, dict]:
    """Run the shipped prompt_to_spec.py CLI on a description. Returns (code, result)."""
    with tempfile.NamedTemporaryFile(mode="r", suffix=".json",
                                     prefix="ai_suggest_spec_") as tmp:
        cmd = [VENV_PY, PROMPT_TO_SPEC, description, "-o", tmp.name,
               "--model", model, "--timeout", str(timeout_s)]
        # prompt_to_spec makes up to 4 claude calls of timeout_s each
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=4 * timeout_s + 120)
        blob = Path(tmp.name).read_text().strip()
    try:
        result = json.loads(blob) if blob else {}
    except json.JSONDecodeError:
        result = {}
    if not result:
        result = {"ok": False, "error_kind": "cli_error",
                  "error": (proc.stderr or proc.stdout or "no output")[-2000:]}
    return proc.returncode, result


def unique_spec_path(name: str) -> Path:
    """Never clobber an existing library spec: suffix _1, _2, ... if taken."""
    path = SPECS_DIR / f"{name}.json"
    n = 0
    while path.exists():
        n += 1
        path = SPECS_DIR / f"{name}_{n}.json"
    return path


def save_custom_spec(result: dict, tag: str) -> Path:
    """Persist a validated spec as a CUSTOM library entry (category 'C' FORCED)."""
    spec = dict(result["spec"])
    path = unique_spec_path(spec.get("name", "ai_suggestion"))
    spec["tag"] = tag
    spec["category"] = library_meta.CUSTOM_CATEGORY  # FORCED: deletable custom (O-C3)
    spec["name"] = path.stem                         # spec name == file stem (artifact key)
    path.write_text(json.dumps(spec, indent=2) + "\n")
    return path


def _tail(text: str, n: int = 1200) -> str:
    return (text or "").strip()[-n:]


def run_builder(spec_path: Path) -> dict:
    """Run the shipped builder.py serially; verify the build_log record, zero NaNs."""
    entry = spec_path.stem
    print(f"[AI-SUGGEST] $ builder.py {spec_path.name}  "
          "(serial Genesis build; first kernel compile ~22 s)", file=sys.stderr)
    proc = subprocess.run([VENV_PY, BUILDER, str(spec_path)],
                          capture_output=True, text=True, timeout=BUILD_TIMEOUT_S)
    if proc.returncode != 0:
        raise SuggestError(
            f"builder.py failed for {entry!r} (exit {proc.returncode}):\n"
            f"{_tail(proc.stderr) or _tail(proc.stdout)}", EXIT_BUILD)
    log = json.loads(BUILD_LOG_PATH.read_text()) if BUILD_LOG_PATH.exists() else {}
    record = log.get(entry)
    if record is None:
        raise SuggestError(
            f"builder.py exited 0 but build_log.json has no record for {entry!r}",
            EXIT_BUILD)
    if record.get("nan_detected"):
        raise SuggestError(
            f"NaN detected during settle for {entry!r} "
            f"(step {record.get('nan_step')})", EXIT_BUILD)
    return record


def run_knife(entry: str) -> None:
    """Run the shipped knife.py (3 preset cross-section PNGs)."""
    print(f"[AI-SUGGEST] $ knife.py {entry}", file=sys.stderr)
    proc = subprocess.run([VENV_PY, KNIFE, entry],
                          capture_output=True, text=True, timeout=KNIFE_TIMEOUT_S)
    if proc.returncode != 0:
        raise SuggestError(
            f"knife.py failed for {entry!r} (exit {proc.returncode}):\n"
            f"{_tail(proc.stderr) or _tail(proc.stdout)}", EXIT_KNIFE)


# ---------------------------------------------------------------------------
# One end-to-end cycle: suggest -> spec -> validate (bounded retry) [-> build -> knife]
# ---------------------------------------------------------------------------

def suggest_validated(entry_lines: list[str], session_lines: list[str],
                      model: str, timeout_s: int,
                      max_attempts: int = MAX_SUGGEST_ATTEMPTS) -> tuple[str, dict]:
    """Description + validated spec result, within a bounded retry budget.

    Validation failures (prompt_to_spec exit 3) trigger a NEW suggestion with
    the error as feedback, at most max_attempts times total. Auth/CLI failures
    surface immediately. Raises SuggestError after the budget — never loops.
    """
    feedback = None
    last_error = "no attempt ran"
    for attempt in range(1, max_attempts + 1):
        description = suggest_description(entry_lines, session_lines,
                                          model=model, timeout_s=timeout_s,
                                          feedback=feedback)
        print(f"[AI-SUGGEST] attempt {attempt}/{max_attempts} suggestion: "
              f"{description}", file=sys.stderr)
        code, result = run_prompt_to_spec(description, model, timeout_s)
        if code == P2S_OK and result.get("ok"):
            return description, result
        last_error = result.get("error", f"prompt_to_spec exit {code}")
        if code == P2S_AUTH:
            raise SuggestError(f"claude CLI auth failure: {last_error}", EXIT_AUTH)
        if code == P2S_INVALID:
            feedback = str(last_error)[:1500]   # bounded retry: NEW suggestion
            continue
        raise SuggestError(f"prompt_to_spec CLI failure: {last_error}", EXIT_CLI)
    raise SuggestError(
        f"no AI suggestion produced a schema-valid spec in {max_attempts} "
        f"attempts; last validation error: {last_error}", EXIT_INVALID)


def run_cycle(entry_lines: list[str], session_lines: list[str], model: str,
              timeout_s: int, tag: str, build: bool) -> dict:
    """One serial suggest[->build->knife] cycle. Returns a machine-readable summary."""
    description, result = suggest_validated(entry_lines, session_lines,
                                            model, timeout_s)
    summary = {"description": description,
               "spec_attempts": result.get("attempts"),
               "clamp_warnings": result.get("validator", {}).get("clamp_warnings", [])}
    if not build:
        return summary
    spec_path = save_custom_spec(result, tag)
    entry = spec_path.stem
    print(f"[AI-SUGGEST] saved spec -> {spec_path}  (tag={tag!r}, category='C')",
          file=sys.stderr)
    record = run_builder(spec_path)     # serial: returns only when the GPU is free
    run_knife(entry)
    summary.update({
        "entry": entry,
        "spec": str(spec_path),
        "category": library_meta.get_category(entry),
        "n_elements": record.get("n_elements"),
        "nan_detected": bool(record.get("nan_detected")),
    })
    return summary


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="AI-suggested phantom-library entries (creative brief -> "
                    "shipped spec/validate/build/knife pipeline, strictly serial).")
    ap.add_argument("--build", action="store_true",
                    help="also run the shipped build chain (spec save -> "
                         "builder.py -> knife.py) for each suggestion")
    ap.add_argument("--batch", type=int, default=1, metavar="N",
                    help="number of serial suggestion cycles (default 1)")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S,
                    help="per-claude-call timeout in seconds")
    ap.add_argument("--tag", default=DEFAULT_TAG,
                    help=f"auto tag for saved customs (default {DEFAULT_TAG!r}; "
                         "category 'C' is always forced)")
    args = ap.parse_args(argv)
    if args.batch < 1:
        ap.error("--batch must be >= 1")

    session_lines: list[str] = []
    cycles: list[dict] = []
    try:
        for i in range(args.batch):
            entry_lines = library_context_lines()  # re-read: fresh builds count too
            if args.batch > 1:
                print(f"[AI-SUGGEST] === cycle {i + 1}/{args.batch} (serial) ===",
                      file=sys.stderr)
            summary = run_cycle(entry_lines, session_lines, args.model,
                                args.timeout, args.tag, args.build)
            cycles.append(summary)
            taken = summary.get("entry", summary["description"])
            session_lines.append(f"- {taken}: {summary['description']}")
            if not args.build:
                print(summary["description"])  # the prompt text IS the product
    except SuggestError as exc:
        print(f"[AI-SUGGEST] FAILED: {exc}", file=sys.stderr)
        if cycles:
            print(json.dumps({"ok": False, "error": str(exc),
                              "completed_cycles": cycles}, indent=2))
        return exc.exit_code
    except ClaudeAuthError as exc:
        print(f"[AI-SUGGEST] AUTH FAILURE (claude CLI credentials): {exc}",
              file=sys.stderr)
        return EXIT_AUTH
    except ClaudeCliError as exc:
        print(f"[AI-SUGGEST] CLI ERROR (claude CLI, non-auth): {exc}",
              file=sys.stderr)
        return EXIT_CLI

    if args.build:
        print(json.dumps({"ok": True,
                          "mode": "batch" if args.batch > 1 else "single",
                          "entries": [c["entry"] for c in cycles],
                          "cycles": cycles}, indent=2))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
