# RPU-D1 preliminary power architecture

Status: voltages/source requirements VERIFIED where cited; currents ASSUMED; regulator choice and hardware sequencing OPEN. No XPE or load measurements. Owner deferred Vivado. Source CSV: `power-budget.csv`; reproducible calculation: `python3 scripts/power_budget.py`.

## Power path and enable policy

USB-C VBUS → qualified Type-C/PD sink + protection/reverse blocking/current limit → intermediate rail(s) → sequenced PS/PL/DDR and RF rails. Keep the CC/PD detection circuit alive within the attach-current allowance; enable Zynq only after a sufficient source contract. Linux cannot enforce the power limit before its own boot. A charger with sufficient power does not automatically provide a USB host/data connection.

No external power connector is part of the active design. TUSB320LAI is a Type-C CC/current detector (default/1.5A/3A), **not a PD controller** [TI SLLSEQ8D, Features and Type-C current mode]. A configurable autonomous PD sink, for example STUSB4500, is a candidate for9V operation without an auxiliary MCU [ST product documentation]. NVM provisioning, power FETs, discharge/OVP/reverse blocking and fault behavior must be designed and audited. This is a candidate, not an approved controller circuit.

## Supply requirements and estimates

Currents below are initial sizing **allocations**, not datasheet maxima or guarantees. Full per-mode assumptions are in the CSV. Do not count “equivalent” grouping rows as pin-level regulator outputs.

| Required domain | Nominal V | Typical RX allocation / combined peak A | Allowed supply range / sensitivity | Regulator and sequencing proposal |
|---|---:|---:|---|---|
| VCCPINT |1.0|0.90 /1.50|0.95–1.05V; transient sensitive [DS187 Table2]| Buck; PS first stage |
| VCCINT |1.0|0.65 /4.00|0.95–1.05V [DS187 Table2]| High-current buck; PL first stage |
| VCCBRAM |1.0|0.12 /0.50|0.95–1.05V [DS187 Table2]| May share PL core with verified load/PDN |
| VCCPAUX, VCCAUX |1.8|0.15 /0.30 combined|1.71–1.89V [DS187 Table2]| Buck; PS/PL staging respected |
| VCCPLL |1.8|part of clock/PLL group|1.71–1.89V; jitter sensitive [DS187/UG865]| Filtered auxiliary; UG865 Table1-5:120Ω@100MHz bead +10µF and local0.47–4.7µF; not yet implemented |
| VCCO_DDR + two memories |1.35|0.55 /1.50 combined| Micron1.283–1.45V; chosen DC/transient target tighter after SI [Micron RevR]| Buck shared with DDR VDD/VDDQ; trained controller |
| DDR_VTT |0.675 tracking|0.15 /0.35 allowance| Must track half VDDQ and source/sink; tolerance from selected regulator/memory spec OPEN| Dedicated DDR termination regulator; not quiet VREF pin |
| DDR_VREF |0.675 tracking| mA-class, exact load OPEN| Low noise; derive tracking tolerance from Micron input-reference requirements| Buffered/reference output, separate from loaded VTT |
| VCCO_MIO0/1, VCCO0, flash/SD |3.3|0.08 /0.20 grouped| Supply/logic standard-specific; PS max3.465V [DS187 Table2]| Buck; VMODE straps low; no overvoltage before AUX |
| PL VCCO34/35/13 |1.8|0.07 /0.18| I/O standard limits; bank-consistent LVCMOS18| Buck or shared1.8 rail; RF reset held safe |
| VCCADC |1.8| up to25mA separate pin allowance [DS187 Table3]|1.71–1.89V, analog sensitive| Filter/reference/unused-XADC policy OPEN |
| AD9364 VDDA/VDDD |1.3|0.40 /1.20|1.267–1.33V [AD9364 RevC supply table]| Separate analog/digital filters or low-noise LDOs after efficient preregulator |
| AD9364 VDD_INTERFACE |1.8|0.06 /0.12| Nominal setting±5% [AD9364 RevC]| Match FPGA1.8V logic; no back-powering |
| AD9364 VDD_GPO |1.3 if unused| included in RF allowance| Unused GPO supply must still be1.3V [RevC Table13/supply table]| Not omitted; tie policy verified with mode |
| USB3320 VDD18 |1.8| part of equivalent PHY group| Exact limits DS00001792F Table3-2; 1.8V pins are mandatory| 1.8 supply with local100nF at each input |
| USB3320 VDDIO |3.3 proposed| part of equivalent PHY group|1.8–3.3V nominal support [Table2-1]| Match PS bank501; avoid powered IO with dead VDD18 |
| USB3320 VBAT/VDD33 |regulated input /3.3 internal output| PHY equivalent0.10 /0.13A at3.3V for budgeting| VBAT/VDD33 connection by chosen power mode [DS00001792F]| Do not feed9V VBUS directly;2.2µF VDD33 bypass required |
| Reference oscillator / sync |MPN-dependent| grouped0.04 /0.07A at1.8V equivalent| Noise/phase-noise and actual supply OPEN| Low-noise source/filter near RF, not switch nodes |

Equivalent group currents must be replaced by exact per-pin rail models after component selection. Ethernet PHY/core/analog rails and25MHz PHY reference are absent.

## Scenario calculation

The model adds0.10W housekeeping, uses85% aggregate conversion efficiency normally and80% for combined peak. RF datasheet reference: at2.4GHz/20MHz FDD/+7dBm, typical1.3V current620mA [AD9364 RevC Table9 p9]. The model's0.9A full-duplex and1.2A peak allowances account provisionally for higher bandwidth/activity; they are not manufacturer worst cases. Zynq currents need utilization/clock/temperature-based estimation or measurement. DS187 Table6 startup currents are quiescent-dependent lower requirements, not universal startup maxima. Input capacitor charging and current-limit dynamics are additional unresolved loads.

See the generated `power-scenarios.json` for numerical totals. Source-capacity comparisons use connector voltage/current, not merely nominal15W printed on a supply:

| Source mode | Nominal input ceiling | Initial operating policy |
|---|---:|---|
| Default USB2, before configuration | normally100mA allowance | Housekeeping only; no assumption Zynq can enumerate within this |
| Default USB2, configured | up to500mA if authorized | Insufficient for normal full-system operation in this model |
| Type-C1.5A advertisement |7.5W at5V nominal| Only a proven reduced-load mode; qualify startup and cable drop |
| Type-C3A advertisement |15W at5V nominal| Typical RX/duplex may fit; combined peak is not guaranteed, especially near4.5V at load |
| PD9V/2A target |18W nominal| Candidate full-function input if measured peaks, converter limits and margin fit |
| PD9V/3A alternative |27W nominal| More source headroom if needed; thermal dissipation still limits operation |

Do not draw3A on a default-current port. A5V/3A-only design needs enforceable DSP/TX/current admission limits; software-only late detection is insufficient for startup. A full-power PD option needs a data-capable host/hub supplying the requested contract. Normal bus-powered operation on every USB2 host is not established by this architecture.

## Sequence, thermal and closure

DS187 v1.21 pp8–9: recommended PS sequence VCCPINT → VCCPAUX/VCCPLL → PS VCCO, PL VCCINT/VCCBRAM → VCCAUX → VCCO; reverse on shutdown. PS and PL supply regions are independent but shared external I/O must not back-power. With3.3V I/O, respect the stated2.625V AUX-to-I/O differential time limit. Ramp requirements are per DS187 Table7, not a fabricated generic delay.

Hold PS_POR_B low until required PS rails and PS_CLK are valid. During shutdown, satisfy DS187/UG865 eFUSE protection conditions until VCCPINT falls below0.40V. Implement supervisor/discharge/enable behavior before declaring the core bootable. Hold RF RESETB and enables safe despite PL configuration pullups. Internal RF VCO LDO outputs connect only to their documented local loads, never the main1.3V rail.

UG933 conservative SoC PDN has been populated as53 baseline caps plus2PLL caps, with HRIO bulk consolidation permitted by Table3-1 note3. Values are source-backed; effective capacitance, ESR, DC bias, exact MPNs,330µF footprint and placement need qualification. Memory local decoupling, XADC treatment is still incomplete; the source-backed PLL filter is populated but its bead MPN/current/impedance qualification remains open.

No thermal simulation or enclosure test was performed. Require measured rail currents for startup/idle/RX/TX/duplex/max DSP; verify transient droop/inrush and cable losses, enclosure skin temperature, die junction and RF drift. Passive cooling on80×35mm cannot be promised from layer count alone. Final regulator implementation remains a separate decision until these assumptions are narrowed.
# USB hub/debug integration update

The newly wired 10_USB sheet adds USB5744 and FT2232HL loads; the scenario CSV below has **not** yet been recalculated for them. See [USB-IMPLEMENTATION.md](USB-IMPLEMENTATION.md). Required new domains are +3V3_USB, +1V2_USB_HUB and protected +5V_USB_PROTECTED. FTDI's internal 1.8 V output remains isolated from +1V8_AUX; the PHY's internal 3.3 V output remains local.

The USB schematic currently uses two Rd resistors for a **5 V-only** UFP attachment. Current detection and main-load admission are not implemented. This is an unresolved integration boundary with the previous PD/full-system budget, not approval to run the dongle at default USB current. Do not negotiate higher VBUS until the sensing/protection circuits are redesigned. Hub regulator sizing, port enables/fault behavior, startup/suspend/descriptor policy and debug back-powering require closure on sheet 13 and the USB sheet before power-up.

