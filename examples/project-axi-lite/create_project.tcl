# Source in Vivado to open the standalone project register simulation.
namespace eval ::project_axi_lite {
    variable example_dir [file normalize [file dirname [info script]]]
    variable build_dir [file normalize [file join $example_dir .. .. build project-axi-lite]]
    variable project_dir [file join $build_dir project]
}

proc ::project_axi_lite::open_lab {} {
    variable example_dir
    variable project_dir
    set rtl [file join $example_dir rtl DroneID_axi_reg_S.v]
    set tb [file join $example_dir tb_project_axi_lite.sv]
    if {[llength [get_projects -quiet]] != 0} {
        error "Close the current Vivado project before sourcing this example."
    }
    foreach path [list $rtl $tb] {
        if {![file isfile $path]} {
            error "Missing example source: $path"
        }
    }

    set xpr [file join $project_dir project_axi_lite.xpr]
    if {[file isfile $xpr]} {
        if {[catch {
            open_project $xpr
            foreach path [list $rtl $tb] {
                if {[llength [get_files -quiet $path]] != 1} {
                    error "Source is not registered: $path"
                }
            }
            if {[get_property top [get_filesets sources_1]] ne "DroneID_axi_reg_S" ||
                [get_property top [get_filesets sim_1]] ne "tb_project_axi_lite" ||
                [get_property target_simulator [current_project]] ne "XSim"} {
                error "Unexpected design top, simulation top, or simulator."
            }
        } reason]} {
            if {[llength [get_projects -quiet]] != 0} {
                close_project
            }
            error "Cannot reopen $xpr. $reason Move $project_dir aside before regenerating."
        }
        puts "Reopened $xpr"
        return
    }
    if {[file exists $project_dir]} {
        error "Incomplete project folder: $project_dir. Move it aside before regenerating."
    }

    file mkdir $project_dir
    create_project project_axi_lite $project_dir -part xc7z020clg400-1
    set_property target_simulator XSim [current_project]
    add_files -fileset sources_1 -norecurse $rtl
    set_property top DroneID_axi_reg_S [get_filesets sources_1]
    add_files -fileset sim_1 -norecurse $tb
    set_property top tb_project_axi_lite [get_filesets sim_1]
    set_property xsim.simulate.runtime 1500ns [get_filesets sim_1]
    update_compile_order -fileset sources_1
    update_compile_order -fileset sim_1
    puts "Created $xpr"
}

::project_axi_lite::open_lab
