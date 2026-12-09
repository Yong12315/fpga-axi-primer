open_vcd amd-axi-lite.vcd
foreach signal {clk resetn awaddr awvalid awready wdata wstrb wvalid wready bresp bvalid bready araddr arvalid arready rdata rresp rvalid rready} {
    log_vcd [get_objects /tb_amd_axi_lite/$signal]
}
run all
close_vcd
quit
