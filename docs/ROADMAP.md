# RPU-D1 roadmap

| Task | Status / scope | Exit evidence |
|---|---|---|
|001| Historical architecture baseline retained | Native hierarchy and original87-error ERC report |
|002 hardware pass| **PARTIAL**, revised to dongle;400-ball package audit, local SoC/DDR libraries, wired PS/DDR endpoints, straps/debug/PDN, preliminary80×35PCB | Current Task002 report; remaining critical circuit/audit gaps explicitly open |
|003 Hardware closure| Complete audited RF/USB/QSPI/power/reference libraries; reset/config/XADC; DDRVTT/VREF/termination/local decoupling; boot flash; USB-C/CC/PD protection; full decoupling and connector placement | Circuit-specific netlist checks, classified ERC, complete library audits and coherent power/recovery operation |
|004 Stack/placement/SI| Select manufacturer8-layer stack and assembly process; complete80×35mm fit/escape study and thermal enclosure | Controlled stack, verified impedance/time constraints, DDR/RF/USB escape and enclosure review |
|005 FPGA/toolchain validation| **Deferred by owner for now**; PS preset, full AD936x interface, CDC/DMA and resident DSP resource/timing checks | Executed tool reports and tested boot/DDR artifacts, before manufacturing |
|006 PCB routing/review| Only after electrical/placement gates close | No unexplained ERC/DRC, topology/timing reports and independent RF/DDR/power review |
|007 Prototype release| Separate engineering and manufacturing approval | Reviewed fabrication/assembly package and procurement authorization |
|008 Bring-up/runtime| Protected power → clocks/reset → JTAG/UART → DDR/boot → USB → RF BIST/cabled loopback → runtime graph routing | Measured power/thermal/rate/loss data and reproducible firmware |
|009 Thesis validation| Configurable graph examples and navigation correlation experiments | Resource/throughput/latency comparison, open-source provenance and documented limitations |

Task003 is a recommendation for review, not automatic permission to route, manufacture or order. Preserve `sdr`; continue this existing repository and native project. Ethernet is not an active subsystem.
