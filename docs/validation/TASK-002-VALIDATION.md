# Task002 native validation

Status: **NOT electrically complete / ERC and DRC findings remain**. KiCad CLI9.0.7 and MCP4.22.6 were actually executed. No exclusions or artificial power flags were added. No Vivado operation was executed; owner deferred it.

ERC: **210 errors + 63 warnings = 273 findings**. Task001 baseline: **87 errors + 0 warnings = 87 findings**. The change populates76 real components, including all400 SoC pins, rather than the former empty hierarchy. Raw totals are not directly a completeness score.

| Native sheet classification | Errors | Warnings | Types |
|---|---:|---:|---|
| / | 83 | 63 | pin_not_connected: 34, label_dangling: 49, global_label_dangling: 63 |
| /02_Zynq_PS/ | 29 | 0 | pin_not_connected: 26, pin_not_driven: 3 |
| /03_Zynq_PL/ | 79 | 0 | pin_not_connected: 79 |
| /04_Zynq_Power/ | 12 | 0 | power_pin_not_driven: 11, pin_not_connected: 1 |
| /14_Debug/ | 7 | 0 | pin_not_connected: 6, pin_not_driven: 1 |

Root-level locations in the CLI report include flattened hierarchical-label/global-label diagnostics from multiple children. Classify their items by native UUID rather than interpreting all root locations as root circuitry. Report coordinate formatting is not used to drive geometry edits.

| Finding | Cause and resolution |
|---|---|
| pin_not_connected | Unwired hierarchy contracts and unallocated/unused SoC pins; review intended unused-pin policy, power/XADC and peripheral completion. No blanket NC marking. |
| label_dangling | Historical interface contracts remain explicitly unwired in unfinished sheets; complete their circuits before declaring connectivity. |
| global_label_dangling | Implemented endpoints reserved for absent radio/USB/clock/reset/peripherals. Label presence alone is not circuit completion. |
| pin_not_driven | Missing clock/reset/config drivers. Internal passive debug headers do not create active drive sources. |
| power_pin_not_driven | Regulators/input circuitry absent; includes ground without a power-source connector declaration and unimplemented XADC supply. Not silenced by PWR_FLAG. |

PCB DRC: **0 geometric violations, 299 unconnected items**. Outline is now closed; the historical invalid-outline finding is resolved by a preliminary80×35mm contour. No copper routing exists. This is **not DRC PASS** or release approval; MCP returns FAIL for unrouted connections. DRC schematic-parity checking was not enabled; exported-netlist pad parity was separately checked only for the three placed BGA devices. All other schematic components remain unplaced.

Actually checked: native project selection;15native schematic pages exported as SVG/PDF; fresh XML netlist;14-child hierarchy/60matchingports; UUID uniqueness;400-ball identity;32DQ/fourDQS lane membership; reserved/CFGBVS/PUDC/GND invariants;592physicalBGA pad-net memberships; local library paths. Both native file loaders run without parser errors in the final execution logs.

The checks caught and corrected two construction issues before final export: unsafe shared-ground alias renaming and PCB net declarations appearing after footprint pad references. Regression checks now cover both. Earlier failed native attempts do not count as validation success. Final evidence: erc-execution.txt, drc-execution.txt, pdf-execution.txt, pcb_svg-execution.txt, native-erc.json, native-drc.json, core-netlist.xml and validation-summary.json.

MCP checks were rerun after selecting `hardware/` and an output directory inside that root. Its preservation guard initially rejected output into sibling `docs/`; it was respected, not bypassed. MCP results match native counts. Reports are copied under Task002 evidence; live MCP artifacts remain ignored under `hardware/.kicad-mcp/task002/`.

Reproduction commands are in README.md. Refresh netlist first, run sync_bga_nets.py, then structure/net checks and native ERC/DRC. CLI exit0 alone does not prove a clean report. Construction scripts are one-shot records, not idempotent build scripts.
