# Generate a fresh AMD AXI4-Lite peripheral using Vivado's wizard commands.
set repo [file normalize [file join [file dirname [info script]] ..]]
set lab [file join $repo build amd-axi-lite-lab]
set part xc7z020clg400-1
set ipdir [file join $lab ip]
set hdl [file join $ipdir amd_lite_demo_1.0 hdl]
set sources [list [file join $hdl amd_lite_demo_v1_0.v] \
                  [file join $hdl amd_lite_demo_v1_0_S00_AXI.v]]
set testbench [file join $repo rtl tb_amd_axi_lite.sv]
if {[llength [get_projects -quiet]] != 0} {
    error "Close the current Vivado project before running this script."
}
set project_file [file join $lab project amd_axi_lite.xpr]
if {[file isfile $project_file]} {
    if {[catch {
        open_project $project_file
        foreach file [concat $sources [list $testbench]] {
            if {![file isfile $file] || [llength [get_files -quiet $file]] != 1} {
                error "Missing required source: $file"
            }
        }
        if {[get_property top [get_filesets sources_1]] ne "amd_lite_demo_v1_0" ||
            [get_property top [get_filesets sim_1]] ne "tb_amd_axi_lite"} {
            error "Unexpected design or simulation top."
        }
    } reason]} {
        if {[llength [get_projects -quiet]] != 0} {
            close_project
        }
        error "Cannot reuse $project_file: $reason Move $lab aside before regenerating."
    }
    set sim [get_filesets sim_1]
    if {[get_property xsim.simulate.runtime $sim] eq "1000ns"} {
        set_property xsim.simulate.runtime 2500ns $sim
    }
    puts "Reopened $project_file"
    return
}
if {[file exists $lab]} {
    error "Incomplete output: $lab. Move it aside before regenerating."
}
file mkdir $lab
create_project amd_axi_lite [file join $lab project] -part $part
set p [create_peripheral example.com user amd_lite_demo 1.0 -dir $ipdir]
add_peripheral_interface S00_AXI -interface_mode slave -axi_type lite $p
generate_peripheral -driver -bfm_example_design $p
write_peripheral $p
foreach file $sources {
    if {![file isfile $file]} {
        error "Expected generated Verilog source: $file"
    }
}
add_files -norecurse $sources
set_property top amd_lite_demo_v1_0 [current_fileset]
update_compile_order -fileset sources_1
puts "AMD AXI4-Lite template written to $hdl"
add_files -fileset sim_1 -norecurse $testbench
set_property top tb_amd_axi_lite [get_filesets sim_1]
set_property xsim.simulate.runtime 2500ns [get_filesets sim_1]
update_compile_order -fileset sim_1
puts "Open [file join $lab project amd_axi_lite.xpr] and run Behavioral Simulation."
