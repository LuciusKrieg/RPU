> [FT2232HL, пассивный кварц Y3 и EEPROM U59](FT2232.md) · [Текущий лист 10](../validation/ft2232/USB.pdf) · [JTAG и UART1](../validation/ft2232/ft2232.html).

> [USB3320 и ULPI](ULPI.md) · [Лист 10 до изменения Y3](../validation/ulpi/USB.pdf) · [Цепи U6](../validation/ulpi/ulpi-local.csv)

> [Трассировка USB 3.0](USB3-ROUTING.md) · [Карта двух ориентаций USB-C](../validation/usb3/usb3.html) · [Актуальное размещение](../validation/usb3/placement.html).

> Историческая схема USB2. Текущая ревизия описана в [USB-PD.md](USB-PD.md) и [PORT-CONTROL.md](PORT-CONTROL.md). См. [текущую трассировку USB 2.0](USB2-ROUTING.md). Старые команды ниже записывают файлы в каталог исторических проверок.

# USB sheet implementation

Status: **PROPOSED electrical implementation**, checked with KiCad 9.0.7 native netlist/ERC. This is not a powered, enumerated or manufacturing-approved design. The owner approved USB-C → USB5744 → USB3320 + FT2232HL. This supersedes the earlier direct USB-C-to-PHY topology for this sheet.

The existing U4, U5 and J3 instances retain their original UUIDs. The sheet now contains 65 components: four ICs, one connector, six solder jumpers, three oscillators, fifteen resistors and thirty-six capacitors. PCB footprints have not been imported or routed; the existing three-BGA PCB is unchanged.

## Implemented circuits

| Block | Implementation and status |
|---|---|
| J3 input | USB2 UFP, independent 5.1 kΩ/1% Rd on CC1/CC2, 2.2 µF input capacitor, shield-to-ground 0 Ω engineering option. USB3/SBU unused. No PD or current detection implemented. |
| U7 | USBLC6-2SC6 pass-through protection: D− uses pins 1/6; D+ uses 3/4; 2=GND, 5=VBUS. Connector capacitance and actual eye diagram remain to be checked. |
| U5 hub | Upstream USB2 through U7; downstream P1 to U6, P2 to U4. P3/P4 disabled by both corresponding USB2 pins tied high. Non-removable P1/P2 and no battery charging selected by straps. No external SPI ROM or SMBus pull-ups. |
| Hub support | 12 kΩ/1% RBIAS, ATEST grounded, 43 kΩ / 49.9 kΩ VBUS divider, 10 kΩ / 10 µF reset network. All twelve supply pins explicit; individual 100 nF capacitors and bulk for each rail. |
| U6 PHY | Peripheral-only USB3320, 3.3 V ULPI bank, eight data signals + CLK/DIR/NXT/STP connected to actual existing PS MIO nets; reset to MIO52. 12 MHz reference, REFSEL[2:0]=010, 60 MHz CLKOUT. |
| PHY support | 8.06 kΩ/1% RBIAS, 10 kΩ VBUS sensing resistor, 2.2 µF VDD33 LDO capacitor, individual VDD18 and VDDIO bypass capacitors. ID high. VBAT requires protected 5 V, not raw negotiated VBUS. |
| U4 debug | Channel A allocated for host-selected MPSSE JTAG; B TX→PS RX and B RX←PS TX. 12 kΩ reference resistor, RESET pull-up, TEST grounded, local internal-LDO core supply and bypass capacitors. EEPROM omitted provisionally. |
| Debug isolation | JP2/3/4/5 are **open by default**. Before MPSSE configuration ADBUS2 is UART RTS output, potentially conflicting with target TDO. Qualify startup/direction handling before closing these bridges or replace them with controlled isolation. JP6/7 are closed UART disconnects; open JP6 before external UART TX drive. |
| Clocks | Separate SiT8008BI-12-33E-25.000000 and two SiT8008BI-12-33E-12.000000 oscillators, 3.3 V, ±25 ppm; each has wired OE high and local bypass. No assumed crystal load capacitors or unqualified shared-clock fanout. |

ULPI global net names retain the established PS allocation, including all non-contiguous data pin numbers. A native bus with eight entries connects the existing hierarchical data-bus port. Inter-block labels are local; actual inter-sheet PS/debug/power nets are global. Capacitor banks, oscillator bypass/OE, connector protection, divider and bias/reset circuits use physical wires.

## Power boundaries and remaining work

**The dongle is not ready to be powered from an arbitrary USB port.** Rd permits attach but does not identify the available source current. The prior full-system budget remains unresolved and does not yet include these new hub/debug loads. A hardware current qualification/load-gating decision is required before enabling the SoC/RF power tree. Total capacitance directly visible on VBUS, including the eventual regulator input, must respect the chosen USB attachment/inrush policy.

The sheet requires +3V3_USB, +1V2_USB_HUB, +5V_USB_PROTECTED, +1V8_AUX, +3V3_MIO and +3V3_CONFIG. U6's PHY_3V3_LDO and U4's FTDI_1V8_CORE are separate local regulator outputs. No supply-output short or fabricated PWR_FLAG was introduced. +1V2_USB_HUB needs a regulator on sheet 13; do not substitute Zynq 1.0 V or AD9364 1.3 V. Sequence U6's VDD18/VDDIO and prevent debug I/O back-powering an unpowered target.

HUB_PORT1_CTL / HUB_PORT2_CTL are local exported boundaries for device-enable/power/fault integration, not completed port switches. Neither the hub nor FTDI descriptors/suspend behavior have been qualified. USB3 portions require an explicit disable/configuration policy for this USB2 assembly; no OTP programming has been performed. External EEPROM or another configuration route may be necessary for persistent identity, descriptors, or that policy. Raw VBUS sensing and protection as drawn are for **5 V only**; adding PD above 5 V requires redesign of these circuits, not merely a firmware update. SuperSpeed implementation remains separate.

Passives have engineering values and package geometry; exact orderable R/C MPNs, DC-bias capacitance, resistor power/tolerance, oscillator jitter at 12/25 MHz, mechanical footprint approval, masks/paste/thermal vias, input protection, CC ESD, enclosure grounding and SI remain review items. Do not release Gerbers from this state.

## Sources and audit scope

- [Microchip USB3320 DS00001792F](https://ww1.microchip.com/downloads/aemDocuments/documents/UNG/ProductDocuments/DataSheets/USB3320-Data-Sheet-DS00001792.pdf): Table 2-1, Tables 3-1/3-2, Sections 5.3–5.6, Table 5-7, Table 5-10, Sections 8–9. Pin identity, bias, supplies, device-only sensing, reference straps and package pitch checked. The downloaded 0.508 mm-pitch footprint was rejected; local KiCad geometry is 0.5 mm with 3.3 mm exposed pad. Full land-pattern/stencil sign-off is still open.
- [Microchip USB5744 DS00001855E](https://ww1.microchip.com/downloads/en/DeviceDoc/00001855E.pdf): Table 3-1, strap Tables 3-11/3-12, supply and package sections. Package geometry corroborated by [DS00001855F, Figure 11-2](https://ww1.microchip.com/downloads/en/DeviceDoc/USB5744-Data-Sheet-DS00001855F.pdf): 7 mm body, 0.4 mm pitch, nominal 4.6 mm exposed pad. This is not a claim that E/F are the latest silicon documentation; the current manufacturer URL also exposes revision M.
- [Microchip USB5744 Hardware Design Checklist DS00002970C](https://ww1.microchip.com/downloads/aemDocuments/documents/UNG/ProductDocuments/DesignChecklist/USB5744-Hardware-Design-Checklist-DS00002970.pdf): Sections 3, 4.3–4.4, 5.1 and 7.3 used for bypass, port disable, protection, divider and reset. Its XTALO pin-number text conflicts with the pin table; the design uses verified **pin 53**, not the checklist typo 37.
- [FTDI FT_000061 v2.9](https://www.ftdichip.cn/Support/Documents/DataSheets/ICs/DS_FT2232H.pdf): Section 3.1 (64-pin LQFP), MPSSE/UART tables, Sections 6/7 and package drawings. This accessible copy was inspected; the FTDI index advertises v2.10, which was not retrievable. Default EEPROM-less mode, supply and clock requirements checked against v2.9.
- [ST USBLC6-2 DS4260 rev7](https://www.st.com/resource/en/datasheet/usblc6-2.pdf): functional pin diagram, characteristics and SOT23-6L package.
- [SiTime SiT8008B v1.08](https://www.sitime.com/datasheet/SiT8008): Tables 1/2, 2520 package pattern. Exact [12 MHz](https://www.sitime.com/parts/sit8008bi-12-33e-12000000) and [25 MHz](https://www.sitime.com/parts/sit8008bi-12-33e-25000000) configurations verified on manufacturer pages. Timing/jitter qualification at the selected frequencies remains open.

All component libraries are project-local under RPU_USB. Imported hub electrical types and hidden power-pin behavior were corrected. New pin fixtures check all 154 IC pin identities and footprint pad-number sets independently of the schematic construction code; see `docs/validation/usb-sheet/ic-pin-comparison.csv`. A pin-number PASS is not full footprint/process approval. KiCad copyright notices remain in `hardware/libraries/`; the user-provided hub library's redistribution license remains unconfirmed.

## Validation and reproduction

Fresh baseline: 434 findings (367 errors, 67 warnings); USB sheet 160 errors. Final native ERC: see `docs/validation/usb-sheet/RESULTS.md`. No errors were excluded or electrically downgraded for a clean report. Root schematic and other functional sheets were not edited. Rendering was checked through the KiCad MCP renderer; native XML verifies signal membership. MCP's symbol-add operation was used; native editing handled child-sheet relocation, explicit power-pin geometry and batch orthogonal functional wiring because MCP move/resize has no child-sheet selector. Existing identities were preserved.

```sh
mkdir -p docs/validation/usb-sheet/render
kicad-cli sch export netlist --format kicadxml -o docs/validation/usb-sheet/netlist.xml hardware/RPU-1.kicad_sch
python3 tests/audit_usb_library.py
python3 tests/validate_usb.py
python3 tests/validate_structure.py --netlist docs/validation/usb-sheet/netlist.xml
kicad-cli sch erc --format json -o docs/validation/usb-sheet/erc-after.json hardware/RPU-1.kicad_sch
kicad-cli sch export pdf -o docs/validation/usb-sheet/10_USB.pdf hardware/schematics/10_USB.kicad_sch
```

Construction scripts are one-shot records, not idempotent regeneration tools; do not rerun them over later user edits. ERC is reproducible; native export success is not enumeration or high-speed timing validation. PCB DRC remains 0 geometric findings / 299 unconnected items on the unchanged board, which does not yet contain USB components.
