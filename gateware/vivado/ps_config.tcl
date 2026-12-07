# Draft PS7 configuration. Run from the repository root with Vivado 2025.1.
# No copied DDR preset or package delays from a different board.
set repo [file normalize [file join [file dirname [info script]] ../..]]
set build [file join $repo gateware/build/ps]
if {[file exists $build]} {error "Build already exists: $build; inspect/archive it before rebuilding"}
create_project rpu_d1_ps $build -part xc7z020clg400-1
create_bd_design ps_core
set ps [create_bd_cell -type ip -vlnv xilinx.com:ip:processing_system7:5.5 ps7]
set_property -dict [list \
 CONFIG.PCW_PRESET_BANK0_VOLTAGE {LVCMOS 3.3V} \
 CONFIG.PCW_PRESET_BANK1_VOLTAGE {LVCMOS 3.3V} \
 CONFIG.PCW_ENET0_PERIPHERAL_ENABLE 0 CONFIG.PCW_ENET1_PERIPHERAL_ENABLE 0 \
 CONFIG.PCW_QSPI_PERIPHERAL_ENABLE 1 CONFIG.PCW_QSPI_GRP_SINGLE_SS_ENABLE 1 \
 CONFIG.PCW_USB0_PERIPHERAL_ENABLE 1 CONFIG.PCW_USB0_USB0_IO {MIO 28 .. 39} \
 CONFIG.PCW_USB0_RESET_ENABLE 1 CONFIG.PCW_USB0_RESET_IO {MIO 52} \
 CONFIG.PCW_UART1_PERIPHERAL_ENABLE 1 CONFIG.PCW_UART1_UART1_IO {MIO 48 .. 49} \
 CONFIG.PCW_SPI0_PERIPHERAL_ENABLE 1 CONFIG.PCW_SPI0_SPI0_IO EMIO \
 CONFIG.PCW_GPIO_EMIO_GPIO_ENABLE 1 CONFIG.PCW_GPIO_EMIO_GPIO_IO 32 \
 CONFIG.PCW_SD0_PERIPHERAL_ENABLE 1 CONFIG.PCW_SD0_SD0_IO {MIO 40 .. 45} \
 CONFIG.PCW_USE_M_AXI_GP0 1 CONFIG.PCW_USE_S_AXI_HP0 1 CONFIG.PCW_USE_S_AXI_HP1 1 \
 CONFIG.PCW_EN_CLK0_PORT 1 CONFIG.PCW_EN_CLK1_PORT 1 CONFIG.PCW_EN_CLK2_PORT 1 \
 CONFIG.PCW_EN_RST0_PORT 1 CONFIG.PCW_EN_RST1_PORT 1 CONFIG.PCW_EN_RST2_PORT 1 \
 CONFIG.PCW_FPGA0_PERIPHERAL_FREQMHZ 100.0 \
 CONFIG.PCW_FPGA1_PERIPHERAL_FREQMHZ 125.0 \
 CONFIG.PCW_FPGA2_PERIPHERAL_FREQMHZ 150.0 \
 CONFIG.PCW_CRYSTAL_PERIPHERAL_FREQMHZ 33.333333 \
 CONFIG.PCW_UIPARAM_DDR_BUS_WIDTH {32 Bit} \
 CONFIG.PCW_UIPARAM_DDR_FREQ_MHZ 400.0 \
 CONFIG.PCW_UIPARAM_DDR_RAM_HIGHADDR 0x3FFFFFFF \
 CONFIG.PCW_UIPARAM_DDR_USE_INTERNAL_VREF 0 \
 CONFIG.PCW_UIPARAM_DDR_TRAIN_WRITE_LEVEL 1 \
 CONFIG.PCW_UIPARAM_DDR_TRAIN_READ_GATE 1 \
 CONFIG.PCW_UIPARAM_DDR_TRAIN_DATA_EYE 1] $ps
# DDR exact timing, speed bin, row/column geometry, board/package delays must be reviewed.
# Do not substitute the Pluto x16 preset or silently accept PS7 default memory.
set ddr [file join $repo gateware/constraints/ddr_verified.tcl]
report_property -all $ps -file [file join $build proposed-ps7-properties.txt]
write_bd_tcl -force [file join $build proposed-ps7.tcl]
save_bd_design
if {![file exists $ddr]} {
 error "BLOCKED: missing gateware/constraints/ddr_verified.tcl (audited MT41K256M16TW timing/geometry and board delays). PS proposal saved; NOT validated."
}
source $ddr
# External hardware boundaries, clocks, resets and AXI ports are deliberately exposed.
foreach intf {DDR FIXED_IO SPI_0 GPIO_0 M_AXI_GP0 S_AXI_HP0 S_AXI_HP1} {
 make_bd_intf_pins_external [get_bd_intf_pins ps7/$intf]
}
foreach pin {FCLK_CLK0 FCLK_CLK1 FCLK_CLK2 FCLK_RESET0_N FCLK_RESET1_N FCLK_RESET2_N M_AXI_GP0_ACLK S_AXI_HP0_ACLK S_AXI_HP1_ACLK} {
 make_bd_pins_external [get_bd_pins ps7/$pin]
}
validate_bd_design
save_bd_design
write_bd_tcl -force [file join $build validated-ps7.tcl]
report_property -all $ps -file [file join $build validated-ps7-properties.txt]
puts "PS7 validation completed; DDR board SI and boot still require hardware validation."
