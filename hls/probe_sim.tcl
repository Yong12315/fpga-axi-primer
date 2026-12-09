open_project -reset probe
set_top axis_off_probe
add_files axis_off_probe.cpp
add_files -tb axis_off_probe_tb.cpp
open_solution -reset solution1
set_part {xc7z020clg400-1}
create_clock -period 10
csim_design
csynth_design
cosim_design -rtl verilog -tool xsim -trace_level all
exit
