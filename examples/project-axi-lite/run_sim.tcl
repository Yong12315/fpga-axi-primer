# Run from the repository root:
# vivado -mode batch -nolog -nojournal -source examples/project-axi-lite/run_sim.tcl
source [file join [file dirname [info script]] create_project.tcl]

set sim [get_filesets sim_1]
set saved_tcl [get_property xsim.simulate.custom_tcl $sim]
set capture_script [file join $::project_axi_lite::example_dir capture_vcd.tcl]
set trace [file join $::project_axi_lite::build_dir "capture-[pid]-[clock clicks].vcd"]
set output [file join $::project_axi_lite::build_dir project-axi-lite.vcd]
set sim_log [file join $::project_axi_lite::project_dir project_axi_lite.sim sim_1 behav xsim simulate.log]
set saved_env [array get ::env AXI_PRIMER_PROJECT_VCD]
set ::env(AXI_PRIMER_PROJECT_VCD) $trace

set failed [catch {
    set_property xsim.simulate.custom_tcl $capture_script $sim
    launch_simulation
    close_sim
    set log_file [open $sim_log r]
    set log_text [read $log_file]
    close $log_file
    if {![regexp -line {^PASS: project register write, one-cycle start, and fixed register read under backpressure$} $log_text] ||
        [regexp -line {^(Fatal|ERROR|FAIL):} $log_text]} {
        error "Project AXI4-Lite testbench did not pass. See $sim_log"
    }
    if {![file isfile $trace] || [file size $trace] == 0} {
        error "XSim did not produce the requested VCD. See $sim_log"
    }
    file rename -force $trace $output
} message options]

if {$failed} {
    catch {close_sim}
}
set_property -dict [list xsim.simulate.custom_tcl $saved_tcl] $sim
unset ::env(AXI_PRIMER_PROJECT_VCD)
array set ::env $saved_env
close_project
if {$failed} {
    return -options $options $message
}
puts "Saved $output"
