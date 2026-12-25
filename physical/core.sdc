create_clock -name clk -period 10 [get_ports clk]
set_input_delay 0.2 -clock clk [get_ports {reset instruction* rdata* flip* force* rf_* ctrl_flip* lane*}]
set_output_delay 0.2 -clock clk [all_outputs]
