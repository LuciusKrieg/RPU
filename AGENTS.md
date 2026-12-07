# RPU-D1 engineering instructions

Work only inside this RPU-1 workspace unless explicitly authorized. Preserve the separate `sdr` project. Files and annotations use English. Keep `hardware/RPU-1.*` native filenames; product is RPU-D1 per ADR-002.

Current scope is schematic, audited libraries and preliminaryPCB. Owner explicitly deferred Vivado during Task002; do not request its installation or claim tool/resource/timing validation. Existing gateware drafts are unexecuted. Required hardware timing/controller gates still apply before manufacturing.

Prefer KiCad MCP. Select `hardware/` as the KiCad project directory so local tables resolve. If a tool cannot safely perform an edit, retain evidence and use a native-file fallback followed by CLI validation. Do not disable preservation guards. Never overwrite user files without inspection.

Never invent pin/ball maps, component values, source revisions, RF matching or package mappings. Mark VERIFIED / PROPOSED / ASSUMED / OPEN separately. Critical ICs require official manufacturer pin and footprint audits before population. No placeholder BGA/RF footprints. Preserve copied KiCad/upstream license notices.

Primary assembly: XC7Z020-1CLG400C, AD9364, proposed1.8V CMOS DDR 1R1T, PS DDR3L x32. OptionalXC7Z010 must not constrain020. MIO0/1 proposed3.3V, DDR1.35V, RFPL banks34/35 at1.8V. No Ethernet, RF cartridges, auxiliary MCU, speculative switches or partial reconfiguration.

Continuous RF input cannot obey arbitraryTREADY. Count sample slots through loss and expose overflow/discontinuity/timestamp/epoch metadata. USB2 cannot stream full-rate raw SC16.

The native schema contains incomplete circuits and the PCB only3audited BGA footprints. Use `tests/validate_structure.py` against a fresh native netlist; run actual ERC/DRC and classify findings. Never rename shared power nets from a single signal assignment; explicitly test GND, reserved/CFGBVS/PUDC ties and DDR lane membership. Do not suppress electrical errors or add flags merely to obtain a clean report.

Mutation scripts in `scripts/` are Task002 construction records, some one-shot; inspect before rerunning against an already populated project. Validation scripts/checks must not overwrite evidence from Task001. No final routing, fabrication export, publication, orders or manufacturing release. Task002 stops for engineering review; open items are not completed by documenting them.
