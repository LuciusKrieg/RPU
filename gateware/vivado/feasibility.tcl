# Original RPU-D1 feasibility harness; Vivado 2025.1 IP catalog required.
# Out-of-context only: explicit MODEL RF input, not a validated AD9364 interface.
set repo [file normalize [file join [file dirname [info script]] ../..]]
set build [file join $repo gateware/build/feasibility]
if {[file exists $build]} {error "Build exists: $build; inspect/archive before running again"}
create_project rpu_d1_feasibility $build -part xc7z020clg400-1
add_files [glob [file join $repo gateware/rtl *.sv]]
set_property target_language Verilog [current_project]
create_bd_design feasibility
set clk [create_bd_port -dir I -type clk clk]
set_property CONFIG.FREQ_HZ 125000000 $clk
set rst [create_bd_port -dir I -type rst resetn]
set_property CONFIG.POLARITY ACTIVE_LOW $rst
create_bd_cell -type module -reference rpu_probe dsp
create_bd_cell -type module -reference rpu_power power
foreach {name ip} {fft xfft fifo axis_data_fifo dma axi_dma ctrl axi_gpio threshold axi_gpio mux axis_switch} {
 create_bd_cell -type ip -vlnv xilinx.com:ip:$ip:* $name
}
set_property -dict [list CONFIG.Transform_Length 1024 CONFIG.Implementation_Options {Pipelined_Streaming_IO} CONFIG.Data_Format {Fixed_Point} CONFIG.Input_Width 16 CONFIG.Phase_Factor_Width 16 CONFIG.Scaling_Options {Scaled}] [get_bd_cells fft]
set_property -dict [list CONFIG.TDATA_NUM_BYTES 4 CONFIG.HAS_TLAST 1 CONFIG.FIFO_DEPTH 1024] [get_bd_cells fifo]
set_property -dict [list CONFIG.c_include_sg 0 CONFIG.c_include_mm2s 1 CONFIG.c_include_s2mm 1 CONFIG.c_s_axis_s2mm_tdata_width 32 CONFIG.c_m_axis_mm2s_tdata_width 32 CONFIG.c_addr_width 32] [get_bd_cells dma]
set_property -dict [list CONFIG.C_GPIO_WIDTH 32 CONFIG.C_IS_DUAL 1 CONFIG.C_GPIO2_WIDTH 32 CONFIG.C_ALL_OUTPUTS 1 CONFIG.C_ALL_OUTPUTS_2 1] [get_bd_cells ctrl]
set_property -dict [list CONFIG.C_GPIO_WIDTH 32 CONFIG.C_ALL_OUTPUTS 1] [get_bd_cells threshold]
# Two inputs: FFT path or bypass stream, independently externally driven for router tests.
# Select is AXI4-Lite controlled; router is not an unconstrained crossbar.
set_property -dict [list CONFIG.NUM_SI 2 CONFIG.NUM_MI 1 CONFIG.TDATA_NUM_BYTES 4 CONFIG.HAS_TLAST 1 CONFIG.ROUTING_MODE 1] [get_bd_cells mux]
connect_bd_intf_net [get_bd_intf_pins dsp/m_axis] [get_bd_intf_pins fft/S_AXIS_DATA]
connect_bd_intf_net [get_bd_intf_pins fft/M_AXIS_DATA] [get_bd_intf_pins power/s_axis]
connect_bd_intf_net [get_bd_intf_pins power/m_axis] [get_bd_intf_pins mux/S00_AXIS]
connect_bd_intf_net [get_bd_intf_pins mux/M00_AXIS] [get_bd_intf_pins fifo/S_AXIS]
connect_bd_intf_net [get_bd_intf_pins fifo/M_AXIS] [get_bd_intf_pins dma/S_AXIS_S2MM]
connect_bd_net [get_bd_pins ctrl/gpio_io_o] [get_bd_pins dsp/phase_step]
connect_bd_net [get_bd_pins threshold/gpio_io_o] [get_bd_pins power/threshold] [get_bd_pins dsp/threshold]
# Slice coefficient/mode control word. Change only while reset or graph is quiescent.
foreach {name high low dst} {route 3 0 route decim 9 4 decim_minus_one cidx 13 10 coeff_index cdata 29 14 coeff_data cwe 30 30 coeff_we} {
 create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:* $name
 set_property -dict [list CONFIG.DIN_WIDTH 32 CONFIG.DIN_FROM $high CONFIG.DIN_TO $low CONFIG.DOUT_WIDTH [expr {$high-$low+1}]] [get_bd_cells $name]
 connect_bd_net [get_bd_pins ctrl/gpio2_io_o] [get_bd_pins $name/Din]
 connect_bd_net [get_bd_pins $name/Dout] [get_bd_pins dsp/$dst]
}
# A fixed forward FFT configuration; frame/scaling bits must be checked in generated IP report.
create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:* fft_cfg
set cfgpin [get_bd_intf_pins fft/S_AXIS_CONFIG]
set cfgdata [get_bd_pins fft/s_axis_config_tdata]
set cfgwidth [expr {[get_property LEFT $cfgdata]-[get_property RIGHT $cfgdata]+1}]
set_property -dict [list CONFIG.CONST_WIDTH $cfgwidth CONFIG.CONST_VAL 1] [get_bd_cells fft_cfg]
connect_bd_net [get_bd_pins fft_cfg/dout] $cfgdata
create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:* one
set_property -dict [list CONFIG.CONST_WIDTH 1 CONFIG.CONST_VAL 1] [get_bd_cells one]
connect_bd_net [get_bd_pins one/dout] [get_bd_pins fft/s_axis_config_tvalid]
# External AXI master/DDR model ports stand in for PS GP/HP; no PS or DDR implementation here.
foreach {cell intf} {ctrl S_AXI threshold S_AXI mux S_AXI_CTRL dma S_AXI_LITE dma M_AXI_S2MM dma M_AXI_MM2S dma M_AXIS_MM2S mux S01_AXIS} {
 make_bd_intf_pins_external [get_bd_intf_pins $cell/$intf]
}
foreach pin [get_bd_pins -hier -filter {TYPE == clk}] {connect_bd_net $clk $pin}
foreach pin [get_bd_pins -hier -filter {TYPE == rst}] {
 if {![string match *aresetn* $pin] && ![string match *resetn* $pin]} {error "Review reset polarity for $pin"}
 connect_bd_net $rst $pin
}
foreach pin {rf_data rf_valid sample_time dropped event_count} {make_bd_pins_external [get_bd_pins dsp/$pin]}
make_bd_pins_external [get_bd_pins power/events]
validate_bd_design
save_bd_design
write_bd_tcl -force [file join $build generated-feasibility.tcl]
generate_target all [get_files *.bd]
set wrapper [make_wrapper -files [get_files *.bd] -top]
add_files -norecurse $wrapper
set_property top feasibility_wrapper [current_fileset]
update_compile_order -fileset sources_1
synth_design -top feasibility_wrapper -part xc7z020clg400-1 -mode out_of_context
create_clock -period 8.000 [get_ports clk]
report_utilization -hierarchical -file [file join $build utilization-synthesis.rpt]
report_timing_summary -file [file join $build timing-synthesis.rpt]
report_ip_status -file [file join $build ip-status.rpt]
write_checkpoint -force [file join $build synthesis.dcp]
# OOC implementation is a fabric feasibility check, not board/AD9364 timing closure.
opt_design
place_design
route_design
report_utilization -file [file join $build utilization-route.rpt]
report_timing_summary -file [file join $build timing-route.rpt]
report_drc -file [file join $build drc.rpt]
write_checkpoint -force [file join $build routed.dcp]
