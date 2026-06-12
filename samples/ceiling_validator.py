"""Stiffness-ceiling validator — Contract C of FORMAL_CONTRACT.md (rung 3-vL Wave A).

One job: validate-and-clamp every Young's modulus in a sample-spec dict to the
documented Genesis FEM-safe envelope, recording {requested, applied} provenance.

Semantics (binding, FORMAL_CONTRACT.md Contract C — order of steps is BINDING):
  Step 0  reject unclampable garbage loudly (E <= 0, NaN, inf, non-numeric)
          -> SpecValidationError. Clampable input NEVER raises and is never
          silently rejected or silently passed through.
  Step 1  per-component bounds clamp into [E_FLOOR, E_CEILING] = [1e3, 1e6] Pa;
          one warning per changed value (E_BELOW_FLOOR / E_ABOVE_CEILING).
  Step 2  contrast cap: anchor a = post-bounds MINIMUM; E'' = min(E', 100 * a);
          one CONTRAST_CAP_APPLIED warning per changed value. A final ratio in
          (10, 100] additionally emits the value-free CONTRAST_ABOVE_DEFAULT
          advisory (warn-only, no clamp; ratio exactly 10 — the Wave-A
          1e5/1e6 case — is clean).
  Bounds strictly precede contrast: the reversed order destroys contrast
  (witness C-I5: {1, 1e4} contrast-first collapses to {1e3, 1e3}; bounds-first
  yields {1e3, 1e4}, ratio 10, contrast preserved).

The returned spec stores EVERY E (matrix and each inclusion) as
{"requested": <verbatim>, "applied": <clamped>}. `requested` is never
overwritten by re-validation (the JSON never lies); the builder may consume
`applied` only. Idempotent on spec data: V(V(s)) == V(s) (proof: FORMAL
CONTRACT C.4; the value-free advisory may legitimately re-fire).

Pure stdlib. Shape validation lives in sample_schema.json (jsonschema); this
module fires on every programmatic spec load (C-C5), not in any GUI.
"""

from __future__ import annotations

import copy
import math

E_FLOOR = 1.0e3        # Pa — positivity/conditioning floor (paper's 0.001 MPa lower bound)
E_CEILING = 1.0e6      # Pa — top of the documented Genesis FEM-stable envelope (issues #903/#1384)
CONTRAST_CAP = 100.0   # hard cap, exactly 100x (SPEC_CHECKLIST item 52 resolution)
CONTRAST_DEFAULT = 10.0  # advisory threshold — warn-only above it, no clamp

_CLAMP_CODES = ("E_BELOW_FLOOR", "E_ABOVE_CEILING", "CONTRAST_CAP_APPLIED")


class SpecValidationError(ValueError):
    """Unclampable garbage (E <= 0, NaN, inf, non-numeric): rejected loudly (C step 0)."""


def _is_positive_finite(x) -> bool:
    return (
        isinstance(x, (int, float))
        and not isinstance(x, bool)
        and math.isfinite(x)
        and x > 0
    )


def _e_fields(spec: dict):
    """Yield (label, container, key) for every E field, in spec order: matrix, then inclusions."""
    yield "E_matrix", spec, "E_matrix"
    for i, inc in enumerate(spec.get("inclusions") or []):
        yield f"inclusions[{i}].E", inc, "E"


def clamp_warnings(warnings: list[dict]) -> list[dict]:
    """Subset of warnings recording an actual value change (excludes value-free advisories)."""
    return [w for w in warnings if w["code"] in _CLAMP_CODES]


def validate_spec(spec: dict) -> tuple[dict, list[dict]]:
    """Validate-and-clamp all Young's moduli in `spec`. Returns (validated_spec, warnings).

    Never mutates the input. Never raises on clampable input; raises
    SpecValidationError on unclampable garbage. Idempotent on spec data.
    Each E field on output is the pair {"requested": verbatim, "applied": clamped}.
    """
    out = copy.deepcopy(spec)
    fields = list(_e_fields(out))

    # Step 0 — extract {requested, input} per field; reject unclampable garbage loudly.
    requested: dict[str, object] = {}
    value_in: dict[str, object] = {}
    problems: list[str] = []
    for label, container, key in fields:
        raw = container.get(key)
        if isinstance(raw, dict):
            req, app = raw.get("requested"), raw.get("applied")
            if not _is_positive_finite(req):
                problems.append(f"{label}.requested = {req!r}")
            if not _is_positive_finite(app):
                problems.append(f"{label}.applied = {app!r}")
        else:
            req = app = raw
            if not _is_positive_finite(raw):
                problems.append(f"{label} = {raw!r}")
        requested[label], value_in[label] = req, app
    if problems:
        raise SpecValidationError(
            "unclampable Young's modulus value(s) — each E must be a positive finite "
            "number in Pa (Contract C step 0 schema rejection): " + "; ".join(problems)
        )

    warnings: list[dict] = []

    # Step 1 — per-component bounds clamp (MUST precede contrast; see module docstring).
    e_bounded: dict[str, float] = {}
    for label, _, _ in fields:
        x = value_in[label]
        y = min(max(x, E_FLOOR), E_CEILING)
        if y != x:
            warnings.append({
                "code": "E_BELOW_FLOOR" if x < E_FLOOR else "E_ABOVE_CEILING",
                "field": label,
                "before": x,
                "after": y,
                "rule": f"bounds clamp into [{E_FLOOR:g}, {E_CEILING:g}] Pa",
            })
        e_bounded[label] = y

    # Step 2 — contrast cap, anchored at the post-bounds minimum (softest material).
    anchor = min(e_bounded.values())
    cap = CONTRAST_CAP * anchor
    e_applied: dict[str, float] = {}
    for label, _, _ in fields:
        x = e_bounded[label]
        y = min(x, cap)
        if y != x:
            warnings.append({
                "code": "CONTRAST_CAP_APPLIED",
                "field": label,
                "before": x,
                "after": y,
                "rule": f"contrast capped at {CONTRAST_CAP:g}x anchor {anchor:g} Pa",
            })
        e_applied[label] = y

    ratio = max(e_applied.values()) / min(e_applied.values())
    if CONTRAST_DEFAULT < ratio <= CONTRAST_CAP:
        warnings.append({
            "code": "CONTRAST_ABOVE_DEFAULT",
            "field": "*",
            "ratio": ratio,
            "rule": (
                f"advisory only — contrast {ratio:g}x exceeds the "
                f"{CONTRAST_DEFAULT:g}x default; no value changed"
            ),
        })

    # Write provenance pairs back: requested verbatim, applied clamped (C-C4).
    for label, container, key in fields:
        container[key] = {"requested": requested[label], "applied": e_applied[label]}

    return out, warnings


# ----------------------------------------------------------------------------
# Self-test (SPEC_CHECKLIST item 11; FORMAL_CONTRACT C.5 cases C-I1..C-I7)
# ----------------------------------------------------------------------------

def _spec(e_matrix, e_inclusion) -> dict:
    """Minimal Wave-A-shaped spec for the self-test."""
    return {
        "name": "selftest",
        "outer_geometry": "box",
        "dimensions": {"size_m": [0.01, 0.01, 0.01]},
        "E_matrix": e_matrix,
        "nu": 0.45,
        "inclusions": [{
            "shape": "sphere",
            "pose": {"center_m": [0.005, 0.005, 0.0075], "radius_m": 0.002},
            "E": e_inclusion,
        }],
        "route": "fem_internals",
        "boundary": {"bottom_face_fixed": True},
    }


def _assert_noop(validated_spec: dict, case: str) -> None:
    """Re-validation must be a data no-op with zero clamp warnings (C-I6 idempotence)."""
    again, w = validate_spec(validated_spec)
    assert again == validated_spec, f"{case}: V(V(s)) != V(s)"
    assert not clamp_warnings(w), f"{case}: re-validation emitted clamp warnings: {w}"


def _selftest() -> None:
    # (i) C-I1 — in-bounds Wave-A values (ratio exactly 10): applied == requested, zero warnings.
    s1, w1 = validate_spec(_spec(1e5, 1e6))
    assert w1 == [], f"(i) expected zero warnings, got {w1}"
    assert s1["E_matrix"] == {"requested": 1e5, "applied": 1e5}, s1["E_matrix"]
    assert s1["inclusions"][0]["E"] == {"requested": 1e6, "applied": 1e6}
    _assert_noop(s1, "(i)/C-I1")

    # (ii) C-I2 — over-ceiling inclusion (5e6 Pa): clamped to 1e6, warned, both values recorded.
    s2, w2 = validate_spec(_spec(1e5, 5e6))
    assert s2["inclusions"][0]["E"] == {"requested": 5e6, "applied": 1e6}, s2["inclusions"][0]["E"]
    assert s2["E_matrix"] == {"requested": 1e5, "applied": 1e5}
    assert [w["code"] for w in w2] == ["E_ABOVE_CEILING"], f"(ii) warnings {w2}"
    assert w2[0]["field"] == "inclusions[0].E"
    assert w2[0]["before"] == 5e6 and w2[0]["after"] == 1e6

    # (iii) re-validating (ii)'s output is a no-op: identical data, zero warnings.
    s3, w3 = validate_spec(s2)
    assert s3 == s2, "(iii) re-validation changed the spec"
    assert w3 == [], f"(iii) expected zero warnings, got {w3}"

    # C-I3 — below-floor matrix (10 Pa): lifted to 1e3, warned, both recorded.
    s4, w4 = validate_spec(_spec(10, 1e4))
    assert s4["E_matrix"] == {"requested": 10, "applied": 1e3}
    assert [w["code"] for w in w4] == ["E_BELOW_FLOOR"], f"C-I3 warnings {w4}"
    _assert_noop(s4, "C-I3")

    # C-I4 — contrast cap {1e3, 5e5}: max capped to 100 * 1e3 = 1e5, min untouched; advisory at 100x.
    s5, w5 = validate_spec(_spec(1e3, 5e5))
    assert s5["E_matrix"] == {"requested": 1e3, "applied": 1e3}
    assert s5["inclusions"][0]["E"] == {"requested": 5e5, "applied": 1e5}
    assert [w["code"] for w in w5] == ["CONTRAST_CAP_APPLIED", "CONTRAST_ABOVE_DEFAULT"], \
        f"C-I4 warnings {w5}"
    _assert_noop(s5, "C-I4")

    # C-I5 — order-of-operations witness {1, 1e4} -> {1e3, 1e4}: contrast PRESERVED
    # ({1e3, 1e3} is the reversed-order failure signature).
    s6, w6 = validate_spec(_spec(1, 1e4))
    assert s6["E_matrix"] == {"requested": 1, "applied": 1e3}
    assert s6["inclusions"][0]["E"] == {"requested": 1e4, "applied": 1e4}, \
        "C-I5: contrast destroyed — reversed-order failure signature"
    assert [w["code"] for w in w6] == ["E_BELOW_FLOOR"], f"C-I5 warnings {w6}"
    _assert_noop(s6, "C-I5")

    # C-I7 — unclampable garbage rejected loudly (never clamped, never silent).
    for bad in (-5, 0, float("nan"), float("inf"), "soft", None, True):
        try:
            validate_spec(_spec(bad, 1e6))
        except SpecValidationError:
            pass
        else:
            raise AssertionError(f"C-I7: garbage E_matrix {bad!r} was not rejected")

    print(
        "ceiling_validator self-test: PASS "
        "(C-I1 in-bounds untouched; C-I2 over-ceiling clamp+warn+record; "
        "(iii) re-validation no-op; C-I3 floor; C-I4 contrast cap; "
        "C-I5 order-of-operations witness; C-I6 idempotence on every case; "
        "C-I7 garbage rejection)"
    )


if __name__ == "__main__":
    _selftest()
