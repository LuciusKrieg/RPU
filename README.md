# RPU-D1 — Radio Processing Unit Dongle

Compact Linux SDR research platform: XC7Z020 + AD9364, resident FPGA DSP blocks and runtime stream routing. External interfaces: USB-C USB2 power/control/data, RX SMA, TX SMA,1–2LEDs. Internal JTAG/UART/PPS/trigger/reference and optional microSD. No Ethernet.

**Task002 hardware pass is PARTIAL. This is not a working or manufacturing-ready board.** Owner requested schematic/PCB focus and deferred Vivado. Source-verified SoC/DDR pin/footprint data, real native connections, boot straps, internal debug, baseline decoupling and a preliminary80×35mm8-layer PCB exist; reset/power, DDR termination/PDN, QSPI/USB/RF libraries/circuits and full placement remain incomplete.

USB sheet update: the owner-approved USB-C → USB5744 → USB3320 + FT2232HL circuit is wired with support passives and clocks. See [USB implementation](docs/architecture/USB-IMPLEMENTATION.md), [validation](docs/validation/usb-sheet/RESULTS.md) and [sheet PDF](docs/validation/usb-sheet/10_USB.pdf). USB power admission/regulators and debug startup isolation remain incomplete; no USB components have been placed on the PCB.

Open [hardware/RPU-1.kicad_pro](hardware/RPU-1.kicad_pro) in KiCad9.0.7. The existing project filenames remain stable. The14child-sheet hierarchy is navigable. Local symbol and footprint tables are in `hardware/`. Only U1/U2/U3 are physically placed; other PCB blocks are planning drawings and no copper is routed.

Start with [Task002 review](docs/validation/TASK-002-REPORT.md), [open issues](docs/validation/OPEN-ISSUES.md), [architecture decision](docs/decisions/ADR-002-dongle-architecture.md), [component audit](docs/validation/COMPONENT-LIBRARY-AUDIT.md), [dependencies](docs/setup/REQUIRED-DEPENDENCIES.md) and [roadmap](docs/ROADMAP.md). Original Task001 reports remain historical evidence.

Reproduce electrical exports and structural checks from repository root:

```sh
kicad-cli sch export netlist --format kicadxml -o docs/validation/task002/core-netlist.xml hardware/RPU-1.kicad_sch
python3 scripts/sync_bga_nets.py
python3 tests/validate_structure.py
kicad-cli sch erc --format json --output docs/validation/task002/native-erc.json hardware/RPU-1.kicad_sch
kicad-cli pcb drc --format json --output docs/validation/task002/native-drc.json hardware/RPU-1.kicad_pcb
```

Read report contents: CLI exit0 alone does not mean ERC/DRC passed. `sync_bga_nets.py` updates current preliminary BGA pad nets from the exported schematic without moving them. Construction scripts are not a released replay/build system; inspect before reuse. No files in the separate `sdr` workspace were modified. Licensing is pending under LICENSE-STATUS.md; copied local KiCad assets retain their upstream notices.
