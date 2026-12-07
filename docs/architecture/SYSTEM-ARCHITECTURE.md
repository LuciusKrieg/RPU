# RPU-D1 system architecture

Status: architectural baseline ACCEPTED; hardware implementation PARTIAL. ADR-002 supersedes Task 001 desktop/Ethernet assumptions. FPGA/Vivado work is deferred by owner instruction in Task 002.

```mermaid
flowchart LR
 RX[RX SMA] --> RF[AD9364 1R1T]
 RF --> TX[TX SMA]
 RF <-->|1.8 V CMOS DDR| PL[XC7Z020 PL: resident DSP and stream routing]
 PL <-->|AXI HP / GP| PS[ARM PS / Linux]
 PS <--> DDR[2 x MT41K256M16TW-107:P: x32 / 1 GiB]
 PS <--> FLASH[32 MiB QSPI]
 PS <--> PHY[USB3320C ULPI]
 PHY <--> USB[USB-C UFP: USB 2.0]
 USB --> POWER[Current-qualified power / sequencing]
 PS <--> DBG[Internal JTAG / UART / optional SD]
 PL <--> SYNC[Internal PPS / trigger]
 REF[Internal RF reference / optional external] --> RF
```

XC7Z020-1CLG400C is primary. Optional XC7Z010 is not a requirement: 400-position comparison finds 375 identical names and 25 XC7Z020 bank-13 I/O positions that are NC on XC7Z010. The shared PCB is not automatically approved for both assemblies. Power/configuration maps compare equal, but available PL resources, timing, boot artifacts and decoupling differ.

PS DDR is a dedicated x32 bank-502 interface, not PL GPIO. U2 holds DQ[15:0], U3 holds DQ[31:16]; both use common command/address, CS, CKE, ODT and clock. No lane swaps are implemented. Native wires are checked from KiCad's exported netlist. VTT/VREF generation, termination, local memory decoupling, boot/reset circuits and peripheral implementation remain open.

USB 2.0 high-speed is 480 Mbit/s physical signaling: raw 61.44 MSPS SC16 payload is 245.76 MB/s per direction, so full-rate host streaming is impossible. Perform FPGA processing/decimation or finite DDR recording. Internal simultaneous RX/TX remains a target, not a host-throughput promise. Maximum RF bandwidth and tuning range do not imply flat analog response or sustained USB throughput.

Native project: `hardware/RPU-1.kicad_pro`; 14 active functional child sheets. Library and pin evidence are under `hardware/pinout/` and `docs/validation/task002/`. See MEMORY.md, INTERFACES.md, POWER-TREE.md, PCB-PLAN.md and the Task 002 review report for implementation boundaries.
