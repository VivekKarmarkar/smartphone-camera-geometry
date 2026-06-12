# Wave B.1 — Schema Evolution + Tag Migration Notes (additive only)

*2026-06-10. Stage: WAVE_B1_CONTRACT clause (f) / Contract O, schema-first ordering (O-C1).*

## 1. Schema edit (`samples/sample_schema.json`) — additive

- `outer_geometry` enum: `"sphere"` appended (Contract M.1); new top-level `allOf`
  branch: sphere ⇒ `dimensions.radius_m` required, all other dim keys excluded
  (the existing allOf pattern).
- New OPTIONAL top-level properties (never added to `required`, per O-C1):
  - `tag`: `{"type": "string", "minLength": 1}`
  - `category`: `{"enum": ["B", "C"]}`
- Proof of non-regression: all 14 existing specs re-validated with `jsonschema`
  (`.venv/bin/python`, Draft 2020-12) immediately after the edit — **14/14 valid,
  identical to the pre-edit baseline (14/14)**. Negative probes confirmed the new
  branches bind (sphere+`size_m` rejected, empty `tag` rejected, `category:"X"`
  rejected, tag/category absence still valid).

## 2. Tag migration (all 14 `samples/specs/*.json`)

- ROSTER read at runtime from `samples/wave_b_manifest.json` (12 ids — single
  source of truth, never hardcoded a second time): each got `tag: "B"`,
  `category: "B"` (O-C2).
- The 2 live-test customs got `category: "C"` with the default tag (O-C3):

| spec | category | tag (DEFAULT) |
|---|---|---|
| `hemisphere_deep_sphere` | C | `hemisphere_deep_sphere` |
| `hemisphere_mickey_mouse_inclusion` | C | `hemisphere_mickey_mouse_inclusion` |

> **FLAGGED FOR THE HUMAN CHECKPOINT (O-C3):** the custom tags above are
> DEFAULTS — set to the entry name because no user tag exists for these two
> pre-B.1 live-test saves. Vivek should confirm or replace them at the final
> GUI walkthrough. Per Contract O the tag is free-form; only non-emptiness is
> enforced. Changing them later is a one-key JSON edit + re-run of the gate.

## 3. Witness-compatibility (purely additive, byte-level proof)

- Every spec file was verified to round-trip byte-identically through
  `json.dumps(spec, indent=2, ensure_ascii=True) + "\n"` BEFORE editing, and for
  every file it was asserted that deleting the two added keys from the migrated
  dict and re-dumping reproduces the ORIGINAL bytes exactly — i.e. the edit is
  purely additive: no reordering, no reformatting, no whitespace drift beyond
  the two appended keys (and the comma JSON requires on the preceding line).
- `ceiling_validator.validate_spec` deep-copies and passes the unknown
  `tag`/`category` keys through unchanged, so `verify_wave_b`'s bit-identical
  re-validation witnesses (`revalidated == spec`, zero clamp warnings) are
  insensitive to the additive keys (O-I4) — confirmed by the gate below.

## 4. Regression gate (both shipped verifiers, byte-identical per
`SHIPPED_VERIFIER_SHAS.txt` — sha256 OK before this stage)

| stage | verify_all | verify_wave_b | EXIT |
|---|---|---|---|
| baseline (pre-edit) | 146/146 | 144/144 | 0 |
| after schema edit | 146/146 | 144/144 | 0 |
| after tag migration | 146/146 | 144/144 | 0 |

Shipped-verifier sha256 re-checked OK after gate #2 (`samples/verify_all.py`,
`samples/verify_wave_b.py` byte-identical).
