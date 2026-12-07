# RPU-D1 Task002 engineering review

Date:2026-12-07. **Status: PARTIAL — acceptance criteria are not all satisfied.** This pass produced an inspectable hardware implementation, not a working SDR or a manufacturing release. During work the owner requested schematic/PCB focus and explicitly deferred Vivado. No files in the separate `sdr` project were modified, no installation/order was performed, and no final routing/Gerbers were generated.

## 1. Completed work

- Audited available tools/environment; selected the actual KiCad project via MCP. KiCad9.0.7/MCP4.22.6,223system symbol libraries/155footprint directories;3D models unavailable. Full inventory/dependency state is recorded.
- Updated architecture to RPU-D1: removed active Ethernet sheet and associated active BOM/PCB/interface requirements; retained internal debug/recovery/sync/reference/optionalSD; externalUSB-C+RX/TXSMA+LEDs;8-layer80×35mm feasibility target. Existing project filenames preserved.
- Obtained both official400-position CLG400 maps; made machine-readable master data, per-column comparison and explicit allocation/status tables.
- Created audited local XC7Z020400-pin/multipart and DDR3L96-pin libraries with matching footprints and source comparison reports. Copied upstream KiCad notices. Staged a separate144-pin AD9364 symbol without footprint/registration;39 digital endpoints cross-check against it.
- Populated all400physical U1 pins in10units and both DDR packages. Wired32DQ/fourDQS byte lanes, all shared address/command/clock/reset nets and source-backed calibration/reference components. No bit/lane swaps.
- Added7×20k source-backed boot straps, a documented QSPI/JTAG assembly selector, internal JTAG/UART headers,53AMD baseline decoupling caps and the PLL bead/filter plus2capacitors. Native netlist contains76components. Core/reset/config/DDR completion is explicitly still open.
- Added preliminary native80×35mm outline and three actual audited BGA footprints,592pads, current netlist-derived pad nets. U1 orientation270° faces its DDR escape toward memory. No tracks/vias/zones. RF/USB/power/connector regions are drawings only.
- Ran native/MCP ERC and DRC, exported15schematic pages as SVG/PDF and native PCB SVG; executed structural/all-ball/lane/configuration/PCB-parity checks. Retained findings and earlier tool failures.

## 2. Files created and modified

Open [native project](../../hardware/RPU-1.kicad_pro), [schematic PDF](task002/RPU-D1-schematic-review.pdf), [PCB overview](task002/pcb.svg). Full path/hash/change inventory is [TASK-002-FILE-MANIFEST.json](TASK-002-FILE-MANIFEST.json); changes are compared with the Task001 manifest where available.

| Group | Main paths |
|---|---|
| Native hardware | `hardware/RPU-1.kicad_sch`, `RPU-1.kicad_pcb`; retained `RPU-1.kicad_pro`; active child schematics under `hardware/schematics/`; formerEthernet child archived under Task002 baseline |
| Pin databases | `hardware/pinout/xc7z020_clg400.csv`, `xc7z010_clg400.csv`, `mt41k256m16tw.csv`, `ad9364_bbcz.csv`, `ad9364-digital-allocation.csv`, `assignments.json`, `symbol-pins.json` |
| Local libraries | `hardware/sym-lib-table`, `fp-lib-table`, `hardware/libraries/symbols/RPU_Zynq.kicad_sym`, `RPU_Memory.kicad_sym`, `RPU_Passive.kicad_sym`, stagedAD9364, `RPU_BGA.pretty`, `RPU_Passive.pretty`, upstream copyright notices |
| Architecture | ADR-002; updatedSYSTEM-ARCHITECTURE,INTERFACES,PIN-ALLOCATION,MEMORY,POWER-TREE,PCB-PLAN; newDDR-ROUTING,BOOT-RECOVERY,power-budget.csv; updatedSVG diagrams andADR-001 amendment |
| Setup/references | REQUIRED-DEPENDENCIES, environment-audit.json, dependency-manifest.json, kicad-mcp-tools.json; official normalized package files; source-lock/reference update; original ownerPDFs preserved |
| Validation | COMPONENT-LIBRARY-AUDIT,ZYNQ-PACKAGE-COMPATIBILITY,TASK-002-VALIDATION,OPEN-ISSUES; machine-readable comparisons/netlist/rails/ERC/DRC and render/execution artifacts in `docs/validation/task002/` |
| Automation | `scripts/` native construction records/audit helpers, current `tests/validate_structure.py`; construction records are not blindly rerunnable |
| Deferred gateware | DraftPS/feasibilityTcl, RTL and preliminaryXDC under `gateware/`; unexecuted; retained after owner deferral |
| Project guidance | README,AGENTS,ROADMAP,preliminary-components.csv |

## 3. Architectural changes

ADR-002 replaces desktop/Ethernet/external-power-connector assumptions. XC7Z020-1CLG400C is the required assembly,010 optional. MIO0/1 are proposed3.3V (ULPI-capable and optionalSD/UART friendly), DDR1.35V, RFPL34/35 at1.8V; no direct3.3V-to-RF logic. RF proposal is dual-port CMOS DDR1R1T with swapped P1RX/P0TX. Eight layers preferred;80×35mm and passive enclosure cooling remain feasibility targets. USB2 throughput limits remain explicit.

## 4. Component and library results

| Part | Qty | Current result |
|---|---:|---|
| XC7Z020-1CLG400C |1|400names/numbers and pad geometry checked; active in schematic/PCB; power/reset/config incomplete |
| MT41K256M16TW-107:P |2|Exact commercial candidate,1GiB total;96-pin symbol/footprint checked; active directx32connection; termination/PDN/controller incomplete |
| AD9364BBCZ |1planned|144-pin transcription staged;39 digital endpoints allocated; footprint gate not closed; not placed |
| USB3320C-EZK |1planned|Exact candidate verified in Microchip ordering guide; full pin/land/supply/clock audit pending; not placed |
| W25Q256JVEIQ |1candidate|256Mbit3.3V SON8x6mm candidate; fullpackage/EP/QE/reset/boot audit pending; not placed |
| TUSB320LAI / STUSB4500 |alternative candidates|CC detection versus autonomousPD; choose one coherent power architecture, not both by default |
| Regulators / supervisor / oscillators |TBD|Voltage/sequence/noise constraints recorded; exact parts not selected |
| R/C/bead/headers/jumper |source-backed generic|Wired with local geometry; exactMPNs, capacitor bias/ESR and330µF footprint open |

All critical audit limitations are in COMPONENT-LIBRARY-AUDIT.md. Package/pin checks are not full assembly/SI approval. Official manufacturer documents are the authority, not community CAD libraries. Micron manufacturer-authored RevR was accessed via a mirror; retain an authorized binary/hash before release.3D model/enclosure verification is incomplete.

Primary verified references: AMD official020/010 package texts; localUG865v1.9/UG933v1.13.1/DS187v1.21; onlineUG585v1.15 Boot Mode/MIO sections; Micron catalog and RevR pin/mechanical tables; AD9364RevC/UG570RevA digital timing and ports; corrected ADRV9364-Z7020 reference sheet5; MicrochipDS00001792F; TI SLLSEQ8D and STPD product documentation. URLs, exact sections and provenance limitations are in REFERENCE-DESIGNS.md and the dependency list. No floating repository HEAD is treated as a pinned executable design.

## 5. Pin allocation

400/400package positions audited.020/010:375identical pin names,25bank13 I/O versusNC differences. Power/ground/configuration/PS/DDR names match; this is not unconditional dual-device approval. Test coverage checks reserved ties, CFGBVS, VCCBATT/PUDC/GND and all real exported DDR data/strobe nets. AD9364 endpoint balls are traced to RevC; FPGA clock input K17 is MRCC. No RF timing closure or final bank placement feasibility is claimed. See the allocation CSVs and compatibility report.

## 6–7. Vivado and FPGA resource validation

**Deferred by owner; not executed.** No successful PS7 validation, HDL simulation, synthesis utilization or post-route timing report exists. Prepared Tcl/RTL are drafts with explicit caveats in `gateware/vivado/README.md`; the radio source is a single-domain model, not a realAD936x I/O implementation. Resource figures in the architecture remain estimates. Current work does not request Vivado installation. These checks must be revisited before manufacturing; avoiding them now does not prove DDR/RF timing.

## 8. ERC / DRC / native validation

- **ERC:210errors +63warnings =273findings**, versus Task00187errors/0warnings on an empty skeleton. Counts reflect newly exposed unallocated pins/missing drivers plus unfinished contracts; they are not a pass or an apples-to-apples quality score.
- Types:146pin-not-connected,49dangling hierarchy labels,63dangling globals,4undriven input and11undriven power-net findings. Detailed native-sheet classification and causes are in TASK-002-VALIDATION.md. No errors were suppressed, no flags added to conceal missing supplies, and spare pins were not blanket-markedNC.
- **PCB DRC:0geometric violations and299unconnected items** for3placedBGAdevices. The missing-outline baseline finding is resolved by the preliminary contour. No routing or full-board component completeness is implied. MCP correctly returnsFAIL for outstanding connectivity.
- Structural/netlist checks pass:14children/60matchingport names, UUID uniqueness,400SoC positions,32DQ/fourDQS mapping, protected configuration/ground invariants,592BGA pad/net parity and local paths. NativePDF15pages andSVG exports execute without parser errors. Live GUI interaction was unavailable; successful opening is evidenced by native loaders/exporters/MCP project resolution.

Checks caught and corrected a shared-ground label rename and nativePCB net declaration order; regression invariants cover both. See final execution logs, not earlier failed attempts. The PCB net-parity test covers existing placedBGAdevices; it is not a full schematic-to-PCB assembly parity approval.

## 9. Manual inputs and dependency state

See REQUIRED-DEPENDENCIES.md for exact names, versions when known, official URLs, paths and retrieval/installation instructions. Hardware needs: complete retained UG585/UG470/UG480 sources, authorized Micron/source/layout archives, AD9364 land evidence, selected flash/USB/clock/power datasheets and actual fabricator/assembler stack rules. Some are available online but final independent audits/retained binary provenance are pending; they are **not falsely labeled unavailable**. Account-gated/download restrictions are distinguished from unfinished engineering work.3D models are absent. No privileged installation was performed. Vivado-related tooling is owner-deferred.

## 10. Open decisions and major risks

The power assumption model predicts startup6.37W, RX5.06W, full-duplex7.25W, maxDSP10.61W and combined peak15.27W at the input before additional cable/inrush margin. These are assumptions, not measured or XPE results. Default USB current cannot be assumed sufficient to boot; nominal5V/3A is inadequate for the modeled combined peak. Choose a verified limited5V operating envelope or a suitablePD power+data source/contract. PD9V/2A is a candidate, not final approval.

Other material risks: DDR termination/quietVREF versusVTT and localPDN; missing POR/config/XADC circuitry; RF61.44MSPS port/timing validation; flash addressing/recovery and32MiB image sizing; unplaced critical RF/USB/power parts; BGA escape and conservative bulk-cap fit; passive enclosure thermal limits. BOOT-RECOVERY proposes an8MiBboot/7MiBkernel/14MiBrootfs+runtime/2MiBreserve layout plus1MiBenv/config; actual artifacts must fit and no full redundantLinux recovery image is guaranteed. No universalUSB-host compatibility is claimed.

## 11. Recommended Task003 and stopping point

**Hardware closure and full placement feasibility:** finish source-audited critical libraries, POR/config/XADC/JTAG pulls and qualified power sequencing, DDR termination/VTT/VREF/local decoupling, QSPI boot/reset and recovery circuit, USB3320/USB-C/CC-or-PD protection and clocking. Add those real footprints and all decoupling/connectors, then verify80×35mm escape/enclosure feasibility. Keep RF matching reference-derived and separately reviewed. Re-run subsystem netlist tests/ERC after each block. Resume FPGA/PS timing/resource checks only when requested, but before a manufacturing decision.

Task002 stops here for engineering review. Unfinished work above remains **OPEN/PENDING**, not completed merely because it is documented. No manufacturing exports or orders are authorized by this report.
