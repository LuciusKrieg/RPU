# Task 002 Vivado checks

Status: PREPARED, NOT EXECUTED. Vivado was not found. Scripts target Vivado **2025.1**, `xc7z020clg400-1`; IP property names and interface inference remain unvalidated until this exact tool runs. No utilization numbers or timing closure are claimed.

From the RPU-1 repository root, using the installed Vivado executable:

```sh
vivado -mode batch -source gateware/vivado/ps_config.tcl -log gateware/ps-config.log -journal gateware/ps-config.jou
vivado -mode batch -source gateware/vivado/feasibility.tcl -log gateware/feasibility.log -journal gateware/feasibility.jou
```

Do not run as root. Existing build directories cause an intentional stop to preserve previous results. Archive them inside the repository before rebuilding. Native Vivado user preferences/cache may be written outside the repository by Vivado itself; the owner should control that installation/runtime environment. No installer was run in Task 002.

`ps_config.tcl` saves the proposed PS configuration, then stops until `gateware/constraints/ddr_verified.tcl` exists. That reviewed file must configure the exact memory timings/geometry/speed bin and PCB/package delays; it is deliberately absent. Final `validate_bd_design` runs only after that prerequisite. SD0 is an internal optional development slot at 3.3 V. SPI0 and GPIO use EMIO, independent of 3.3 V MIO and 1.8 V PL banks. Clock proposal: 33.333333 MHz PS input; FCLK0 100 MHz control, FCLK1 125 MHz DSP, FCLK2 150 MHz memory. Frequencies require actual PS7 validation.

`feasibility.tcl` uses an explicitly modeled non-stallable SC16 RF input in the **same** 125 MHz clock domain, 1024-word input FIFO with drop counter/sample counter and per-sample NCO phase, four-product complex mixer, 3-stage CIC R=1..64, 16-tap programmable-coefficient complex FIR, 1024-point AMD FFT, power/threshold event block, AXI-Lite controlled 2:1 stream switch, stream FIFO, and AXI DMA with independent exposed AXI memory ports for PS HP integration. AXI GPIO provides control registers. Firmware writes coefficients with `coeff_we` pulses; mode changes require reset/quiescence. The second router input is a test injection/bypass port. This is a resource harness, not the runtime graph protocol.

Expected reports are under `gateware/build/feasibility/`: synthesis/route utilization and timing, IP status and DRC. Clock is constrained to 8 ns; external AXI model ports are not board pads and need testbench drivers. DMA reset/clock associations and any catalog validation errors must be resolved before accepting reports. OOC timing says nothing about RF I/O or DDR board closure.

Known prototype limitations: CIC output truncates/wraps without automatic gain normalization; FIR wraps instead of saturating; FFT scaling schedule is deliberately a feasibility setting, not an amplitude calibration; input drops preserve sample count and NCO phase but reset/discontinuity metadata is not yet carried through the filter history. No true AD936x IDDR/ODDR/IDELAY interface or asynchronous RF CDC is synthesized by this harness. Production design must add those before PCB release. No RTL simulation was executed: no simulator was found.

AMD PS7, AXI DMA/GPIO/switch/FIFO, constants/slices and FFT depend on the proprietary Vivado tool/IP catalog. Check generated `report_ip_status` and current AMD license terms; no FFT export/source redistribution entitlement is implied. Original RTL is local work under the repository's pending license policy. No ADI HDL source has been copied into this harness.
