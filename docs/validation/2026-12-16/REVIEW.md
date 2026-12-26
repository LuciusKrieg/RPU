# RPU-1 architecture review, 2026-12-16

Snapshot 2dedad5, KiCad 9.0.7. Engineering review only. The handoff describes a proposed extension of RPU-D1. ADR-002 and AGENTS.md still exclude Ethernet. Keep the existing design until a superseding decision resolves the product scope, enclosure, power source and layer target.

## First decision required for the extended design

* [AMD UG585 v1.15, RGMII](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Gigabit-Ethernet-Controller-using-MIO) maps GEM0 to MIO16–27 (unused here) and GEM1 to MIO28–39 (occupied by USB0 ULPI).
* [UG585, MDIO](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/MDIO-Interface-Signals-via-MIO-and-EMIO) maps MDC/MDIO to MIO52/53. C10/MIO52 already drives USB_PHY_RESET_B at U6.27. Compare moving reset to a qualified reset circuit with using EMIO for management. Check reset availability before PL configuration.
* [DS187 v1.21](../../references/ds187-XC7Z010-XC7Z020-Data-Sheet.pdf), Table 36 notes 1–2, excludes LVCMOS33 at gigabit speed. VCCO_MIO1_501 is +3V3_MIO. [TI SNLS484I §8.2](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf) PHY voltage options alone cannot qualify this combination. Evaluate a lower bank voltage, including ULPI, reset pull-ups, UART B, SD0, boot straps and level translation. Do not globally rename +3V3_MIO. Confirm PAP pinout, RGMII delay budget and PS mux before allocation.

## Verified scope

[400-ball snapshot](balls.csv) joins the fresh U1 netlist with hardware/pinout CSVs. Both CSV pin-name maps match the AMD xc7z0{10,20}clg400pkg.web.txt files dated 2012-09-18. other_pins lists non-U1 endpoints for PL IO and MIO only. An isolated RF label does not connect an AD9364. Proposal columns are inherited, not validated electrical constraints.

| PL bank | XC7Z020 IO | Assigned | Unassigned | XC7Z010 |
|---|---:|---:|---:|---|
| 13 | 25 | 0 | 25 | All 25 NC |
| 34 | 50 | 18 | 32 | Same names |
| 35 | 50 | 28 | 22 | Same names |

54 unassigned common IO are a count only. Check FT601 data, byte enables, controls, clock-capable input, VCCO and timing together. No FT601 pins reserved. No dual-device approval.

U1 TCK/TDI/TDO/TMS = F9/G6/F6/J6, CFGBVS M6 tied to +3V3_CONFIG, PS_CLK E7. DS187 Table 20 permits 30–60 MHz, duty 40–60%, rise/fall up to 6 ns. 33.333 MHz remains a proposal. [UG865 v1.9](../../references/ug865-Zynq-7000-Pkg-Pinout.pdf), Fig. 4-2 and Table A-1. Checked all 400 CLG400 library and PCB pad coordinates on a 0.8 mm grid, diameter 0.40 mm, footprint mask expansion 0.05 mm per side. Fabrication process remains open.

## Implementation gaps

* 141 schematic references, 65 on 10_USB. [Microchip DS00001855F p.1](https://ww1.microchip.com/downloads/en/DeviceDoc/USB5744-Data-Sheet-DS00001855F.pdf) confirms a four-port Gen 1 hub in 56-pin 7×7 mm VQFN. U5 is USB5744/2G, handoff proposes USB5744-I/2G. Current USB2 P1 = USB3320, P2 = FT2232HL, P3/P4 disabled. Handoff proposes P1 = FT601, P2 = USB3320, P3 = FT2232HL. Revisit straps, port power and USB2 fallback before changing nets. SS pairs unused, no orientation switch or current detection. Separate 12/12/25 MHz sources exist. Shared clocks need electrical and startup checks.
* JP2–5 open, no EEPROM. Verify startup contention, target sensing, OE, external debug isolation and AMD programming support. USB power admission and regulators unresolved. Old 15.27 W peak estimate predates added loads. Recalculate before deciding on bus versus external power.
* U1 commercial suffix C in repo, C/I open in handoff. U2/U3 match the proposed DDR3L pair. VTT/VREF, termination, bypass and timing remain open. W25Q256JVEIQ in preliminary BOM differs from W25Q256JVBIQ. Verify ordering code, package and boot addressing. Preliminary USB PHY status predates usb-sheet.csv. No populated AD9364, flash, SD socket or Ethernet PHY in netlist. Finish reset, sequencing, RF and reference clocks.
* PCB is an unrouted 80×35 mm eight-layer study. Four layers require a separate escape, return-path, impedance and placement study. No demonstrated fit at either layer count. Source lock remains false. Vivado deferred.

## Recheck results

Temporary copies preserved original evidence. Saved and autosaved USB variants exported identical reference/value/footprint/sheet and pin-to-net maps. Graphical equivalence was not tested.

* validate_structure.py passed on fresh XML, 14 child sheets, 60 ports, DDR lanes, configuration ties and 592 PCB pad nets.
* validate_usb.py passed 311 pin dispositions. audit_usb_library.py passed 154 IC pin identities against repository tables and pad numbering. Independent manufacturer land-pattern, EP, paste and mask audits remain open for USB.
* ERC 207 errors (142 pin_not_connected, 47 label_dangling, 14 power_pin_not_driven, 4 pin_not_driven), 51 global_label_dangling warnings. USB supply errors include +1V2_USB_HUB, +5V_USB_PROTECTED and +3V3_USB.
* DRC 0 geometric violations, 299 unconnected items. Only U1–U3 placed. No production or SI sign-off.
