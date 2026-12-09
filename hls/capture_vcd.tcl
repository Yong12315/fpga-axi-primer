# Run from probe/solution1/sim/verilog after cosim.
set top /apatb_axis_off_probe_top/AESL_inst_axis_off_probe
set names {
    ap_clk ap_rst_n ap_start ap_done
    src_V_TVALID src_V_TREADY src_V_TDATA
    m_axi_gmem_AWVALID m_axi_gmem_AWREADY m_axi_gmem_AWADDR m_axi_gmem_AWLEN
    m_axi_gmem_WVALID m_axi_gmem_WREADY m_axi_gmem_WDATA m_axi_gmem_WSTRB m_axi_gmem_WLAST
    m_axi_gmem_BVALID m_axi_gmem_BREADY m_axi_gmem_BRESP
}
open_vcd hls-cosim.vcd
foreach name $names {
    set obj [get_objects "$top/$name"]
    if {[llength $obj] != 1} { error "Signal not found: $name" }
    log_vcd $obj
}
run all
close_vcd
exit
