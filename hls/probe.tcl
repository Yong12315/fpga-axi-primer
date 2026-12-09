open_project probe
set_top axis_off_probe
add_files axis_off_probe.cpp
open_solution solution1
set_part {xc7z020clg400-1}
create_clock -period 10
csynth_design
exit
