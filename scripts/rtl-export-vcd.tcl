open_vcd axi_lite.vcd
foreach signal {aclk aresetn awaddr awvalid awready wdata wstrb wvalid wready bresp bvalid bready araddr arvalid arready rdata rresp rvalid rready} {
    log_vcd [get_objects /tb_axi_lite_demo/$signal]
}
run all
close_vcd
quit
