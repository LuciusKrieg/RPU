# RPU-D1 PCB feasibility plan

Status: PRELIMINARY. Eight copper layers retained. Native board now contains a closed **80 × 35 mm study outline**, actual U1/U2/U3 audited BGA footprints and pad nets imported from the KiCad XML netlist. There are no tracks, vias, filled zones or fabrication outputs. Other subsystem boxes are drawing regions only. This is not placement completion or proof of routability.

Proposed left-to-right arrangement: two SMA launches at left; RF matching/baluns; AD9364 and quiet reference; central Zynq; two DDR3L devices adjacent to its DDR-facing escape; USB3320 and USB-C at right. PD/input protection and switchers are at the right edges. Internal debug/recovery pads stay accessible. Reserve shield attachment and enclosure contacts before routing.

U1 is rotated 270 degrees as an initial escape study, with U2/U3 beside its DDR side. Verify actual ball-bank orientation in the native board before freezing placement. Memory bodies are 8 × 14 mm and Zynq 17 × 17 mm, with significant escape/decoupling space still needed. The unplaced 2917/D-class bulk capacitor from UG933's conservative PDN baseline is a compactness risk. Deriving a smaller PDN needs impedance/current analysis, not silent capacitor deletion.

Layer allocation proposal: L1 RF/components/short signals; L2 solid GND; L3 high-speed; L4 solid GND; L5 power; L6 high-speed; L7 solid GND; L8 components/signals. Manufacturer dielectric heights, material, copper thickness, via rules and coupons remain OPEN. Existing generic board thickness is a file default, not an approved stack. No trace widths have been selected.

| Interface | Electrical target | Remaining closure |
|---|---|---|
| RF | 50 ohm single-ended | Selected connector launch, balun/matching, laminate loss to 6 GHz |
| USB D+/D− | 90 ohm differential | Connector orientation, ESD, common return, PHY routing guide |
| DDR3L | UG933 DDR3/3L 40-ohm-class SI/DCI study | Stack/package delays, IBIS, fly-by CA/CK and per-byte timing |
| RF CMOS | 1.8 V source-synchronous DDR | 61.44 MHz DATA_CLK, pin delay tuning and eye test |
| ULPI | 60 MHz source-synchronous | PHY setup/hold with package and board delays |
| LVDS alternative | Differential pair SI study | Re-audit FPGA supply/termination before replacing CMOS |

DDR DQ/DQS/DM travel by byte lane; CA/CK topology must be coherent with termination and controller training. No arbitrary mm/mil length tolerance is assigned. See DDR-ROUTING.md for timing equations and evidence gates.

Use continuous ground planes, ground-via stitching near RF/USB transitions, and no return-path cuts under interfaces. Separate switch-node geometry from RF/reference sections. Cooling through an aluminum enclosure needs an actual thermal stack and measured load test, accounting for commercial SoC 85°C maximum operating junction [DS187 v1.21 Table 2]. Eight layers alone do not solve BGA escape or heat flow.

The 80 × 35 mm target remains conditional. Required next placement evidence: add audited AD9364, PHY, QSPI, power and connectors; fit all decoupling and recovery pads; check courtyards/enclosure/launches; route representative BGA escape and DDR byte lanes before accepting the size. Ethernet is absent.
