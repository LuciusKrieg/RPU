# Task 001 validation record

Date: 2026-12-07. KiCad CLI/pcbnew 9.0.7; KiCad MCP Pro 4.22.6, schematic_authoring profile, write mode. Live PCB/schematic IPC unavailable. This is a structural architecture baseline, **not an electrically complete or manufacturing-ready design**.

## Executed checks

| Check | Actual result | Meaning |
|---|---|---|
| MCP project initialization | Created native project/schematic/board | Initial files subsequently normalized/extended; originals in separate legacy sdr project untouched |
| MCP library discovery | 223 symbol and 155 footprint libraries reported | DDR symbol found; XC7Z020 and AD9364 symbols not found; no critical components populated |
| Native hierarchy export | `kicad-cli sch export svg` exit 0; 16 SVG pages | KiCad parsed root + all 15 children and resolved sheet files |
| MCP hierarchy inspection | 15 child sheets listed | File-backed MCP sees intended hierarchy |
| Repository structure checker | PASS, 69 parent/child contract ports matched, UUID uniqueness | Does not claim package mapping, circuit continuity or electrical correctness |
| MCP ERC | FAIL: 87 findings | Intentional unconnected architecture ports/labels; no exclusions added |
| Direct native ERC | Exit 5 with `--exit-code-violations`; 87 errors | 31 `pin_not_connected`, 56 `label_dangling`; independently confirms findings |
| MCP DRC | FAIL: 1 finding | No finalized Edge.Cuts outline |
| Direct native DRC | Exit 5; 1 `invalid_outline`; 0 unconnected items | Planning drawing has no populated copper; cannot establish circuit manufacturability |
| Native PCB parser | Loaded/saved with pcbnew 9.0.7 | 8 copper layers; only Dwgs.User graphics/text; no pads, footprints, tracks or zones |

Native report files: [native-erc.json](artifacts/native-erc.json), [native-drc.json](artifacts/native-drc.json). MCP report files: [erc_report.json](artifacts/erc_report.json), [drc_report.json](artifacts/drc_report.json). All intentionally remain visible as failures. No ERC/DRC severity was lowered or violation excluded to produce a pass.

## Reproduction

From repository root:

```bash
python3 tests/validate_structure.py
kicad-cli sch export svg --output docs/validation/artifacts/svg hardware/RPU-1.kicad_sch
kicad-cli sch erc --format json --units mm --severity-all --exit-code-violations -o docs/validation/artifacts/native-erc.json hardware/RPU-1.kicad_sch
kicad-cli pcb drc --format json --units mm --severity-all --exit-code-violations -o docs/validation/artifacts/native-drc.json hardware/RPU-1.kicad_pcb
```

The final two commands are expected to exit nonzero for the unpopulated skeleton. GUI interaction was not available; successful native parsing/export is the evidence for openability, not a claim that a person navigated the GUI.

## Tool limitations and fallbacks

- MCP `sch_create_sheet` initially rejected a safe addition with a structural-preservation guard. A minimal native root allowed the first two sheets; a later addition failed again. The guard was not disabled. Remaining hierarchy was generated as native S-expressions, then inspected through MCP and exported with KiCad CLI. No user-authored circuit was overwritten.
- MCP project creation generated a nested directory; its three newly created files were inspected and moved to the requested `hardware/` level. Schematic version was normalized to KiCad 9's writer dialect. pcbnew generated the planning PCB because general PCB editing operations are not exposed in this profile.
- Initial MCP reports were rejected because output lay outside the configured `hardware/` workspace root. During checks the MCP workspace root was set to the RPU repository root, with explicit schematic/board paths. This corrected path configuration without bypassing server guards. Final active project uses hardware/ with an internal output directory.
- MCP `sch_render_png` reports `empty_sheet` for this hierarchy-only root. Native CLI exports all 16 pages correctly; SVG rasterization is a local preview fallback. See `artifacts/svg/` and `hierarchy.png`.
- `cairosvg` is absent locally; ImageMagick is used for preview conversion. No installation or escalation was performed.
- Shell network DNS failed; web access was used for primary source/repository review. No upstream build/archive fetch, firmware build, pin-archive diff or source checkout is falsely reported.
- Raw ERC report positions in this KiCad build do not match schematic-coordinate scale in the inspected example; use UUIDs/native schematic locations for review, not report coordinates as a pin-placement source. Finding types/counts agree between native and MCP runs.

## Validation scope that remains open

All component pin counts, symbol-to-footprint contracts, power ERC, DDR net membership, RF matching, impedance, length/timing constraints and meaningful circuit DRC remain **not applicable/unverified** until Task 002/003 populates audited circuitry. FPGA synthesis/timing, Linux boot and hardware measurements were not run.
