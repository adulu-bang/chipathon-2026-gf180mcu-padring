create_clock [get_ports clk] -name clk -period 100.0
set_clock_uncertainty 0.25 [get_clocks clk]
set_input_delay 10.0 -clock clk [get_ports {rst_n test_mode_en test_data_in data_serial_out_IN bist_flag_out_IN}]
set_output_delay 10.0 -clock clk [get_ports {data_serial_out_OUT bist_flag_out_OUT}]
set_false_path -from [get_ports rst_n]
