# Run with: vivado -mode tcl -source scripts/create_vivado_project.tcl
# Or, in a clean Vivado GUI session: source {path/to/scripts/create_vivado_project.tcl}
set script_dir [file dirname [file normalize [info script]]]
set repo_dir [file dirname $script_dir]
set project_dir [file join $repo_dir build vivado-axi-lite]
set project_name axi_lite_lab
set project_file [file join $project_dir ${project_name}.xpr]

# Do not close or alter an unrelated open project.
if {[llength [get_projects -quiet]] != 0} {
    set opened [current_project]
    if {[get_property NAME $opened] eq $project_name &&
        [file normalize [get_property DIRECTORY $opened]] eq [file normalize $project_dir]} {
        puts "AXI4-Lite project is already open."
        return
    }
    error "Close the current Vivado project before opening the AXI4-Lite lab."
}
if {[file isfile $project_file]} {
    open_project $project_file
    puts "AXI4-Lite project reopened: $project_file"
    return
}

set design_source [file join $repo_dir rtl axi_lite_demo.sv]
set sim_source [file join $repo_dir rtl tb_axi_lite_demo.sv]
foreach source_file [list $design_source $sim_source] {
    if {![file isfile $source_file]} {
        error "Missing lab source: $source_file"
    }
}

create_project $project_name $project_dir -part xc7z020clg400-1
set_property target_simulator XSim [current_project]

# Keep a self-contained copy in the generated project directory. The original
# exercises remain under rtl/ and are never edited by this script.
set bundled_dir [file join $project_dir lab_sources]
file mkdir $bundled_dir
set design_copy [file join $bundled_dir [file tail $design_source]]
set sim_copy [file join $bundled_dir [file tail $sim_source]]
file copy $design_source $design_copy
file copy $sim_source $sim_copy

add_files -norecurse -fileset sources_1 $design_copy
add_files -norecurse -fileset sim_1 $sim_copy
set_property top axi_lite_demo [get_filesets sources_1]
set_property top tb_axi_lite_demo [get_filesets sim_1]
set_property xsim.simulate.runtime 1000ns [get_filesets sim_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
puts "AXI4-Lite project ready: $project_file"
puts "In Vivado GUI: Flow Navigator > Simulation > Run Simulation > Run Behavioral Simulation."
