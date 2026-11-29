# P05.04 V2.2 — GPT independent review and V2.2.1 handoff

2026-11-29 | ZYD HALO Rev 3.0 Route A
Disposition: PARTIAL ARCHIVE / CANDIDATE PLAN UNDER REVIEW / NOT FROZEN / NOT DISPATCHED / NOT FOR FAB.

## Source integrity and scope
Independently opened the actual uploaded ZYD_HALO_P05.04_V2.2_Release_Package.zip (59,163 bytes; SHA256 20ea83d40fb99c346d0f6683ddc9d205b631fd4e3b6466e5f59fb061a801e904). ZIP CRC passed; 9 entries; all six substantive V2.2 payload hashes matched the embedded checksum list. Recovered V2.1 ZIP (21,295 bytes; SHA256 cdc666420d162470a2b7dde05d88715caf936eb7e8ec5d3222de1b6086325295) and original V2.1 execution plan (23,567 bytes; SHA256 80754e55470eb904fc67b7142b28ee5882cf18660db3aaf1f75aa105152ab255) matched their historical hashes locally. R3 raw engineering ZIP remains missing from the available working directory and repository. Expected R3 SHA256: e13f9c561d41a15b1e98c227dfa79cb3954a9f87edf6ff767878d47ecdf4695a; size 131,513 bytes; 110 entries, 98 part SCAD definitions.

Three original text payloads are archived here only after matching their locally calculated Git blob SHA-1: MANIFEST.md (8f6224d1e8ee4b6b6e71f03cf57c3bdba11d7ae1), SHA256SUMS.txt (ddd3bb6dbbd99c2d7bca736c9602c807382d0fbd), and P05.04_CHANGELOG_V2.1_TO_V2.2.md (cc30591fc6231a289261e14cfa5f442681d62eda). The remaining four V2.2 source files, recovered V2.1 original plan and both binary ZIPs are not included in this commit: the authorized GitHub connector does not directly ingest local file paths. Original hashes and sizes remain recorded in the source manifest. The embedded SHA256SUMS is a source package manifest, not a checksum manifest of the partial remote directory; missing entries must not be represented as uploaded or verified remotely. The original manifest's synchronization statements describe the time of Gemini's delivery.

## Useful V2.2 changes to retain
Keep seven work packages, no repeat of P05.03 or V2.0/V2.1 audits:
- WP1: restore original R3 bytes, repair OpenSCAD parameter scope, verify individual meshes and master assembly; prohibit arbitrary uniform Boolean offsets; preserve per-feature dimension changes.
- WP2: constant physical FPC length, endpoint curvature, common geometry source; remove absolute zero cross-tool vertex error; retain material and fatigue blockers.
- WP3: actual mechanical stops, separate cover/8-Pin seal geometry, supplier-dependent compression/groove parameters and physical IP65 testing.
- WP4: unique pin mapping, real spring-contact supplier specifications, applicable clearance/creepage calculations; no unsupported 0.15 mm compliance claim.
- WP5: full pair/path coverage including same-side deformation, CCD or conservative motion bounds, explicit mating-pair checks, measured benchmark instead of arbitrary 60-second deadline.
- WP6: feature-based tolerance chains and per-component mass evidence/uncertainty; no blanket +8% or residual mass normalization.
- WP7: QTY=1 cash BOM and mutually exclusive cost scenarios; traceable cost evidence. User-confirmed 50 g limit applies to glasses body including its side of connectors and wiring; detachable 600 mAh pack excluded from that weight, separately itemized and included in A0 budget if configured.

## Residual corrections (V2.2.1 only)
1. WP5: scalar d_min/R_max bound is insufficient as stated. Define conservative relative motion bounds for both hinge DOFs (radians), deforming FPC, mesh/discretization error and minimum required clearance. Certify 2D configuration cells and paths with CCD or conservative bounds, adaptive subdivision and explicit unresolved cells; distinguish authorized mating contacts. Validate on synthetic known collision/no-collision/near-contact cases, not as product verification.
2. WP1: distinguish individual solid topology failures/undefined variables from multi-body assembly contact warnings. Strict individual builds and raw stderr logs; validate assembly by component instances/transforms and classify any warning individually. Never silence geometry defects or union bodies merely to remove warnings.
3. WP2: define JSON/CSV -> generated SCAD parameter/polyhedron or common mesh pipeline with stable units, transforms and hashes. Compare surfaces with bounded bidirectional error, not just vertex lists. Justify provisional tolerances and arc-length error/curvature bounds; no supplier compliance or fatigue claims.
4. WP2/WP3/WP4: establish shared hinge/FPC/8-Pin ICD and controlled interface revision before parallel geometry changes. WP4 pin pitch and connector envelope must feed WP3 seal groove. Changes trigger targeted regressions; not independent unconditional parallel tracks.
5. WP3: distinguish nominal geometric contact and theoretical seal compression from structural load capacity and physical sealing. Define stop torque/load cases, allowable stress/material/safety-factor source, worst-case groove compression and aging/temperature assumptions. Unavailable evidence remains blocked.
6. WP6/WP7: define feature IDs/datums and actual WC/RSS assumptions and source tolerances; provide early clearance budgets, then repeat WP5 for tolerance/geometry changes. Use explicit cost formula and traceable risk scope, quote currency/date/expiry/MOQ/pack size/NRE/transport/tax; distinguish quote-based budget feasibility from actual paid cash. Check historical scenario arithmetic and avoid double count. Separate internal CAD closure from external/physical evidence gates: no requirement to obtain physical IP65, fatigue or weigh actual prototypes during a prohibited procurement/prototyping stage.

## State and blockers
The V2.2 original register has 24 data rows, 23 BLOCKED and one VERIFIED (BLK-ASSET-02). BLK-SYNC-01 remains open for missing originals; no claim of full sync. BLK-ASSET-01 and BLK-ENV-WP1 are direct WP1 entry blockers. All previously unresolved root and technical gates retain their status. R3 historical failures (344 warnings, FPC +79.8% length change, incomplete collision evidence, stop/seal/Pin6 defects) are not resolved by documents. Prior independent plan-quality judgment 81/100 is subjective, not engineering completion.

## Next deliverable
One focused V2.2.1 amendment, referencing only affected WP sections and existing blocker IDs, plus runnable synthetic tests for the collision/geometry pipeline if the execution environment supports them and a checksum manifest. No whole-plan re-audit, no new stages, no repeated inventory. Search for the exact R3 ZIP once in available attachments/workspace; if absent, stop asset recovery and retain BLOCKED. Real WP1 start requires raw engineering input, target toolchain and explicit user dispatch. Do not alter STATE.md, original V2.2, old formal repository, or start EDA, procurement, prototyping, tooling, fabrication or P06.

