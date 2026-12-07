# Task 001 engineering review report

Date: 2026-12-07. State: architecture baseline prepared for review; no circuit/PCB release.

## 1. Completed work

Created a separate local Git repository at `/home/Lucius/Git/RPU-1`, leaving `/home/Lucius/Git/sdr` intact. Initialized the requested hardware/gateware/firmware/software/tests/docs structure. Created a native KiCad project with root index plus 15 navigable child sheets, 69 matching parent/child interface-contract ports, a planning PCB, system block diagram and floorplan SVGs. No unverified component circuits or critical placeholder footprints were added.

## 2. Created / modified files

All RPU-1 files are new relative to the user's previous workspace. Task-internal edits updated the MCP-created native project, root schematic and board. The complete file list and hashes are in FILE-MANIFEST.json.

Primary files:

- README.md, AGENTS.md, LICENSE-STATUS.md, .gitignore.
- hardware/RPU-1.kicad_pro, RPU-1.kicad_sch, RPU-1.kicad_pcb, sym-lib-table, fp-lib-table.
- hardware/schematics/01_System through 15_Synchronization `.kicad_sch` files.
- docs/architecture/SYSTEM-ARCHITECTURE.md, RPU-FABRIC.md, POWER-TREE.md, INTERFACES.md, PIN-ALLOCATION.md, MEMORY.md, PCB-PLAN.md, sheet-contracts.json, system-block-diagram.svg, floorplan.svg.
- docs/decisions/ADR-001-zynq-selection.md.
- docs/references/REFERENCE-DESIGNS.md.
- docs/validation/OPEN-ISSUES.md, TASK-001-VALIDATION.md, TASK-001-REPORT.md and artifacts.
- docs/ROADMAP.md, hardware/bom/preliminary-components.csv, tests/validate_structure.py.
- Empty implementation/manufacturing/library directories have .gitkeep markers; no gateware or production BOM is implied.

## 3. Architecture decisions

Primary XC7Z020 CLG400; conditional smaller XC7Z010 assembly only after complete common-ball audit. AD9364 1R1T, 1.8 V CMOS DDR proposal. Two x16 DDR3L devices form x32/1 GiB, rather than a constrained single-device x16 design. Runtime routing among pre-synthesized DSP blocks, AXI4-Stream payload and AXI4-Lite control, no partial reconfiguration. Independent radio and 125 MHz DSP domains with CDC. USB 2.0 Type-C UFP plus Gigabit Ethernet; neither is full-rate raw-I/Q transport. External regulated 5 V is the full-function baseline. Eight-layer stack study preferred, six-layer cost alternative; final stack and outline unapproved.

## 4. Verified reference sources

All ten requested reference pages/repositories were reachable and assessed for relevance; observed license/revision evidence and fetch failures are documented. Primary electrical evidence is AD9364 Rev C, UG-570 Rev A, corrected D1-linked SOM drawing (internal D2 title blocks), AMD DS190/DS187/UG865/UG933, Micron, Microchip and TI documentation. Official errata for ENABLE/EN_AGC naming was identified. Community layouts are comparative references only. Full repository SHAs/tool tuple, pin archive and source licensing are not build/release locked.

## 5. Preliminary component table

| Function | Candidate | Status |
|---|---|---|
| SoC | XC7Z020-1CLG400C/I | Primary proposal; exact grade and all-ball audit pending |
| Alternative | XC7Z010-1CLG400C/I | Conditional reduced gateware only |
| Radio | AD9364BBCZ | Primary proposal |
| DDR | 2 x MT41K256M16TW-class 4-Gbit x16 | 1 GiB total; exact suffix/availability/IDD pending |
| QSPI | W25Q256JV family | 32 MiB/3.3 V; boot/address mode and suffix pending |
| USB PHY | USB3320C family | ULPI; exact circuit/suffix pending |
| Ethernet PHY | DP83867IRRGZ | 1.8 V I/O proposal; primary data sheet available |
| Type-C CC | TUSB320LAI | Sink/current detection candidate; no PD negotiation |
| SD translation | TXS0206A | Candidate; package/clock/DFM review pending |
| Reference clocks | Low-noise 40 MHz RF, 33.333 MHz class PS | Exact MPNs OPEN |
| Power | Sequenced bucks, RF LDOs, DDR termination regulator | Classes selected; exact parts OPEN |

## 6. KiCad validation results

KiCad 9.0.7 exported all 16 schematic pages. Structure test passed with 69 matched contract ports. Native PCB parsing succeeded. ERC **failed with 87 errors** (56 dangling labels, 31 unconnected sheet pins), expected because interface-intent ports have no circuit. DRC **failed with one missing/invalid-outline error** because the final outline is deliberately absent. No errors were hidden/excluded and no pass was claimed. GUI open/navigation was not directly exercised; CLI parsing/export and MCP sheet enumeration establish structural openability.

MCP write/inspection/check operations were used where supported. Structural guard failures required a native hierarchy fallback; general PCB editing was unavailable in the selected profile, so pcbnew created non-electrical drawing regions. MCP hierarchy-only rendering reported empty; native SVG export succeeded. Detailed logs/commands are in TASK-001-VALIDATION.md.

## 7. Unresolved engineering questions

Exact common package balls/NCs and audited libraries; source/tool revision lock; memory timing and PS preset; regulator ratings/noise/sequencing; exact clock MPN and external-reference levels; RF port/balun/matching; Type-C power path; SD translation and flash recovery; manufacturer stack and dimensions; adopted licenses. These are explicit Task 002/003 gates, not undocumented defaults.

## 8. Major technical risks

Package/power mistakes, DDR stability, wideband RF performance, stream loss under stalls, insufficient DDR service under copies, FPGA resource/timing limits, USB supply brownout, return-path discontinuity and nonreproducible donor/tool versions. OPEN-ISSUES.md contains 19 risk entries with severity, consequence and closure gates. Current budgets are assumptions requiring XPE/synthesis/measurement.

## 9. Recommended next development task

Task 002: verified pin/library import and boot-power subsystem design. Deliver official 400-ball diff, audited symbols and footprints, separate 7020/7010 I/O plans, exact memory/flash/PHY ordering choices, PS preset, power-state timing/XPE and the wired PS/DDR/boot/debug schematic. This is the shortest controlled path to hardware implementation; final RF circuits and PCB routing follow their own gates. Stop here for Task 001 engineering review.
