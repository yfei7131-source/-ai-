# Archive and governance note — P05.04 V2.1

- Source package SHA256: `cdc666420d162470a2b7dde05d88715caf936eb7e8ec5d3222de1b6086325295`
- Source package size: 21,295 bytes
- ZIP CRC: PASS; 4 entries.
- Three substantive payload SHA256 checks against the ZIP's embedded `SHA256SUMS.txt`: 3/3 PASS.
- Extracted payloads are archived unchanged.
- The source ZIP container is not stored as a binary blob; its exact size and SHA256 are recorded in the integrity folder.
- `STATE.md` and all formal baseline files remain unchanged.

## Important review reservation

The V2.1 source report uses wording that the plan is approved/frozen as a formal baseline. This is not authorized by the user's instruction. The report is preserved unchanged for traceability, but that statement has no governance effect.

The package is archived only. Current status: `ARCHIVED / UNDER INDEPENDENT REVIEW / NOT FROZEN / NOT DISPATCHED / NOT FOR FAB`.

Known technical items requiring correction before any dispatch:
1. WP5 discrete pose sampling may miss transient collisions; the 60-second limit is not yet supported by a target-machine benchmark.
2. WP2 FPC arc-length tolerances and the exact 0.000 mm cross-tool vertex requirement need a defensible numerical tolerance model.
3. WP3 seal compression targets need material, groove, tolerance and supplier evidence; CAD compression is not an IP65 test.
4. WP4's 0.15 mm clearance assertion is not sufficient to establish IEC 62368-1 compliance without the applicable electrical/environmental assumptions.
5. WP1's generic 0.01 mm Boolean penetration workaround must not be applied without per-feature tolerance and wall-thickness review.
6. WP6's blanket +8% mass margin requires traceable uncertainty justification.
7. WP7 cost totals and risk-tree arithmetic need explicit formula and overlap reconciliation.

No work package is authorized to start by this archive commit.
