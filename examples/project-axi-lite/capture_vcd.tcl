# XSim runtime script for run_sim.tcl. Trace only external transaction signals.
open_vcd $::env(AXI_PRIMER_PROJECT_VCD)
foreach signal {
    aclk aresetn
    awaddr awvalid awready wdata wstrb wvalid wready bresp bvalid bready
    araddr arvalid arready rdata rresp rvalid rready
} {
    set object [get_objects /tb_project_axi_lite/$signal]
    if {[llength $object] != 1} {
        error "Expected one waveform object for $signal"
    }
    log_vcd $object
}
run all
close_vcd
