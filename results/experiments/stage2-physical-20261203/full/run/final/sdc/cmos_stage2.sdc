###############################################################################
# Created by write_sdc
###############################################################################
current_design cmos_stage2
###############################################################################
# Timing Constraints
###############################################################################
create_clock -name clk_i -period 100.0000 [get_ports {clk_i}]
set_clock_transition 0.2000 [get_clocks {clk_i}]
set_clock_uncertainty 0.5000 clk_i
set_propagated_clock [get_clocks {clk_i}]
set_input_delay 0.5000 -clock [get_clocks {clk_i}] -min -add_delay [get_ports {rst_i}]
set_input_delay 20.0000 -clock [get_clocks {clk_i}] -max -add_delay [get_ports {rst_i}]
set_output_delay 0.5000 -clock [get_clocks {clk_i}] -min -add_delay [get_ports {done_o}]
set_output_delay 20.0000 -clock [get_clocks {clk_i}] -max -add_delay [get_ports {done_o}]
set_output_delay 0.5000 -clock [get_clocks {clk_i}] -min -add_delay [get_ports {fault_o}]
set_output_delay 20.0000 -clock [get_clocks {clk_i}] -max -add_delay [get_ports {fault_o}]
set_output_delay 0.5000 -clock [get_clocks {clk_i}] -min -add_delay [get_ports {success_o}]
set_output_delay 20.0000 -clock [get_clocks {clk_i}] -max -add_delay [get_ports {success_o}]
###############################################################################
# Environment
###############################################################################
set_load -pin_load 0.0200 [get_ports {done_o}]
set_load -pin_load 0.0200 [get_ports {fault_o}]
set_load -pin_load 0.0200 [get_ports {success_o}]
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin {Y} -input_transition_rise 0.0000 -input_transition_fall 0.0000 [get_ports {clk_i}]
set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin {Y} -input_transition_rise 0.0000 -input_transition_fall 0.0000 [get_ports {rst_i}]
###############################################################################
# Design Rules
###############################################################################
set_max_transition 0.7500 [current_design]
set_max_capacitance 0.2000 [current_design]
set_max_fanout 10.0000 [current_design]
