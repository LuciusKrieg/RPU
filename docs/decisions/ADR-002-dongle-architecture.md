# ADR-002: RPU-D1 dongle architecture

Status: ACCEPTED architectural direction, electrical implementation IN PROGRESS. Date: 2026-12-07. Supersedes the connector, Ethernet, size and input-power assumptions of Task 001; its historical validation reports remain unchanged.

RPU-D1 retains XC7Z020-1CLG400C, AD9364BBCZ, Linux, resident DSP blocks and runtime stream routing. Keep the existing `hardware/RPU-1.*` filenames and project identity for continuity. The product name and active documentation are RPU-D1.

External interfaces are one USB Type-C UFP (USB **2.0** power/control/data), RX SMA, TX SMA, and one or two status LEDs. Remove GEM, Ethernet PHY, magnetics, RJ45, PHY clock and PHY rails from the active design. The former child sheet is archived under Task 002 baseline evidence; it is absent from the active hierarchy.

Retain internal JTAG/UART, PPS, trigger I/O, external RF reference and optional microSD. Their voltages, protection and recovery behavior must remain explicit. No MCU, RF cartridges, or FPGA partial reconfiguration is introduced.

Baseline: eight-layer controlled-impedance PCB, approximately 80 × 35 mm, two x16 4-Gbit DDR3L devices in one x32 rank (1 GiB), 256-Mbit QSPI, USB3320C. The native PCB has a **preliminary** 80 × 35 mm outline and three audited BGA footprints with netlist-derived pad nets. Other subsystem boxes are drawings, not installed components or verified fit. No routing is authorized here.

Bank 500 and 501 are proposed at 3.3 V, removing Ethernet's old 1.8 V MIO constraint and the need to translate ordinary SD/UART connections. USB3320 Rev F supports 1.8–3.3 V I/O. PL banks 34/35 are separately 1.8 V. Exact reset/boot treatment and PS mux validation remain gates; identical bank names are not a voltage conversion mechanism.

Use a single USB-C power input. A default-current host cannot be assumed to boot this board. Qualify current/PD before enabling the main rails. Evaluate a 5 V/3 A source with a power-limited operating envelope versus autonomous PD sink operation (for example STUSB4500, not yet selected) and a suitable power+data host/hub. TUSB320LAI detects Type-C current; it cannot request PD voltages. Regulators remain unselected pending the power study and electrical review.

Passive aluminum enclosure cooling is a requirement, not a proven thermal solution. Provide SoC contact area and strain-controlled thermal interfaces; the commercial SoC junction range is 0–85°C [DS187 v1.21 Table 2]. RF/reference isolation and x32 DDR escape take priority over freezing the 80 × 35 mm envelope.

Owner steering during Task 002: **focus on schematic and PCB; defer Vivado for now**. Prepared gateware drafts are retained but no further Vivado work, installation, synthesis or validation is required in this hardware-focused pass. Hardware sign-off must still close RF timing and DDR controller consistency before manufacturing.
