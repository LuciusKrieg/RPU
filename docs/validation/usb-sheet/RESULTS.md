# USB schematic validation results

KiCad 9.0.7. Native exports and checks executed; ERC is **not clean**.

| Scope | Before errors / warnings | After errors / warnings |
|---|---:|---:|
| Whole project | 367 / 67 | 207 / 51 |
| /10_USB/ | 160 / 0 | 3 / 0 |

USB sheet has exactly three `power_pin_not_driven` errors: +1V2_USB_HUB (U5 pin5), +5V_USB_PROTECTED (U6 pin21), +3V3_USB (U4 pin4). Their regulators/input power path are unimplemented. No PWR_FLAG, ERC exclusion or artificial driver was added. Other existing supply errors are reported on the SoC power sheet. No dangling IC pins remain on 10_USB; documented unused pins carry deliberate NC markers.

| Remaining whole-project class | Errors | Warnings |
|---|---:|---:|
| global_label_dangling | 0 | 51 |
| label_dangling | 47 | 0 |
| pin_not_connected | 142 | 0 |
| pin_not_driven | 4 | 0 |
| power_pin_not_driven | 14 | 0 |

## Executed checks

`python3 tests/audit_usb_library.py`

```text
PASS: 154 USB IC pin identities and matching footprint pad-number sets; mechanical/process sign-off remains OPEN.
```

`python3 tests/validate_usb.py`

```text
PASS: USB2 polarity/topology; 13 PS ULPI/reset endpoints; distinct supply domains; JTAG/UART directions and disconnects; clocks/OE; 311 pin dispositions; preserved user UUIDs.
```

`python3 tests/validate_structure.py --netlist docs/validation/usb-sheet/netlist.xml`

```text
PASS:14 child sheets, 60 matching ports, unique UUIDs;400 SoC balls;32 DQ/4 DQS lanes; reserved/config ties;3 PCB footprints/592pad net parity; local library paths. Electrical completeness NOT asserted.
```

The structural checker now compares sheet/port identity independent of GUI serialization order and accepts an explicitly selected fresh netlist. The root snapshot matches the root file byte for byte. Historical Task001/Task002 reports were not replaced. Native PDF/SVG export and KiCad MCP PNG render succeeded.

PCB: native DRC actually executed: 0 geometric violations, 299 unconnected items. This is the unchanged three-BGA board; it does not validate a USB layout. There is no USB placement/routing or manufacturing release.

## Artifacts

- `10_USB.pdf`, `render/10_USB.svg`, `render/10_USB.png`: final USB schematic review exports.
- `netlist.xml`, `erc-before.json`, `erc-after.json`, `drc-existing-board.json`: native evidence.
- `intended-pin-nets.csv`: all311 USB pin dispositions; checked against native XML.
- `ic-pin-comparison.csv`, `component-audit.json`:154 manufacturer pin identities and pad checks; full mechanical/stencil approval remains open.
- `10_USB.before.kicad_sch`, `root.before.kicad_sch`: pre-edit snapshots.
- `../../architecture/USB-IMPLEMENTATION.md`: sources, exact scope, power/debug/configuration risks.

## Changed files

- `hardware/schematics/10_USB.kicad_sch`
- `hardware/sym-lib-table`, `hardware/fp-lib-table`
- `hardware/libraries/symbols/RPU_USB.kicad_sym`
- `hardware/libraries/footprints/RPU_USB.pretty/*.kicad_mod` (11 local footprint files)
- `hardware/bom/usb-sheet.csv`
- `scripts/implement_usb_sheet.py`, `scripts/refine_usb_sheet.py` (one-shot construction records)
- `tests/audit_usb_library.py`, `tests/validate_usb.py`, `tests/validate_structure.py`
- `docs/architecture/USB-IMPLEMENTATION.md`, `INTERFACES.md`, `POWER-TREE.md`
- `docs/validation/COMPONENT-LIBRARY-AUDIT.md`, `OPEN-ISSUES.md` and this evidence folder
- `README.md`, `LICENSE-STATUS.md`

## Required next hardware actions

Close USB input protection/current qualification, the three missing rail sources, sequencing/back-powering, hub PRT_CTL/device-enable behavior and USB2-only hub configuration. Qualify MPSSE direction transitions before closing JTAG bridges. Review exact R/C MPNs, 12/25MHz oscillator jitter, all critical land/mask/paste/thermal-via details and connector mechanics; then place USB circuitry on the PCB and verify fit/SI. No claim of bench operation, enumeration, USB compliance, thermal approval or manufacturing readiness.
