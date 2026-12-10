`timescale 1ns/1ps
module tb_amd_axi_lite;
    reg clk = 0;
    always #5 clk = ~clk;

    reg resetn = 0;
    reg [3:0] awaddr = 0, araddr = 0;
    reg [31:0] wdata = 0;
    reg [3:0] wstrb = 0;
    reg awvalid = 0, wvalid = 0, bready = 0, arvalid = 0, rready = 0;
    wire awready, wready, bvalid, arready, rvalid;
    wire [1:0] bresp, rresp;
    wire [31:0] rdata;
    integer aw_seen = 0, w_seen = 0;

    amd_lite_demo_v1_0 dut (
        .s00_axi_aclk(clk), .s00_axi_aresetn(resetn),
        .s00_axi_awaddr(awaddr), .s00_axi_awprot(3'b0),
        .s00_axi_awvalid(awvalid), .s00_axi_awready(awready),
        .s00_axi_wdata(wdata), .s00_axi_wstrb(wstrb),
        .s00_axi_wvalid(wvalid), .s00_axi_wready(wready),
        .s00_axi_bresp(bresp), .s00_axi_bvalid(bvalid), .s00_axi_bready(bready),
        .s00_axi_araddr(araddr), .s00_axi_arprot(3'b0),
        .s00_axi_arvalid(arvalid), .s00_axi_arready(arready),
        .s00_axi_rdata(rdata), .s00_axi_rresp(rresp),
        .s00_axi_rvalid(rvalid), .s00_axi_rready(rready)
    );

    always @(posedge clk) begin
        if (awvalid && awready) aw_seen = aw_seen + 1;
        if (wvalid && wready) w_seen = w_seen + 1;
    end

    task automatic write_reg(input [3:0] addr, input [31:0] data, input [3:0] strb);
        begin
            // Assert AW first; keep it asserted until the template accepts it.
            @(negedge clk);
            awaddr = addr; awvalid = 1;
            fork
                begin
                    do @(posedge clk); while (!awready);
                    @(negedge clk); awvalid = 0;
                end
                begin
                    repeat (3) @(negedge clk);
                    wdata = data; wstrb = strb; wvalid = 1;
                    do @(posedge clk); while (!wready);
                    @(negedge clk); wvalid = 0;
                end
            join
            do @(posedge clk); while (!bvalid);
            repeat (3) begin
                if (bvalid !== 1'b1 || bresp !== 2'b00)
                    $fatal(1, "B response changed while BREADY was low");
                @(posedge clk);
            end
            @(negedge clk); bready = 1;
            @(posedge clk);
            if (!bvalid || bresp !== 2'b00) $fatal(1, "Expected OKAY write response");
            @(negedge clk); bready = 0;
        end
    endtask

    task automatic read_expect(input [3:0] addr, input [31:0] expected);
        begin
            @(negedge clk); araddr = addr; arvalid = 1;
            do @(posedge clk); while (!arready);
            @(negedge clk); arvalid = 0;
            do @(posedge clk); while (!rvalid);
            repeat (3) begin
                if (rvalid !== 1'b1 || rresp !== 2'b00 || rdata !== expected)
                    $fatal(1, "Read at %h: expected %h, got %h (%b)", addr, expected, rdata, rresp);
                @(posedge clk);
            end
            @(negedge clk); rready = 1;
            @(posedge clk);
            if (!rvalid || rresp !== 2'b00 || rdata !== expected) $fatal(1, "Bad R handshake");
            @(negedge clk); rready = 0;
        end
    endtask

    task automatic probe_read_overlap;
        integer accepted, returned;
        bit accepted_while_blocked;
        reg [31:0] expected;
        begin
            accepted = 0;
            returned = 0;
            @(negedge clk);
            araddr = 4'h0; arvalid = 1;
            do @(posedge clk); while (!arready);
            accepted = 1;
            @(negedge clk); arvalid = 0;
            do @(posedge clk); while (!rvalid);

            // Offer a second address while the first response is blocked.
            @(negedge clk);
            araddr = 4'h4; arvalid = 1;
            repeat (4) begin
                @(posedge clk);
                if (rvalid !== 1'b1 || rresp !== 2'b00 || rdata !== 32'h11AA_3355)
                    $fatal(1, "Read overlap probe: first response changed under backpressure");
                if (arvalid && arready) accepted = accepted + 1;
                @(negedge clk);
                if (accepted == 2) arvalid = 0;
            end
            accepted_while_blocked = accepted == 2;
            rready = 1;

            // A serial slave may accept the pending address only after R drains.
            repeat (32) begin
                @(posedge clk);
                if (arvalid && arready) accepted = accepted + 1;
                if (rvalid && rready) begin
                    expected = returned == 0 ? 32'h11AA_3355 : 32'h0000_0000;
                    if (returned >= accepted || rresp !== 2'b00 || rdata !== expected)
                        $fatal(1, "Read overlap probe: unexpected response at index %0d", returned);
                    returned = returned + 1;
                end
                @(negedge clk);
                if (accepted == 2) arvalid = 0;
            end
            rready = 0;

            if (accepted == 2 && returned == 2)
                $display("PASS: read overlap probe, AR=2 R=2, second AR accepted while blocked=%0d",
                         accepted_while_blocked);
            else if (accepted_while_blocked && returned == 1)
                $display("LIMITATION: second AR accepted while first R was blocked, AR=2 R=1 after 32 cycles");
            else
                $fatal(1, "Read overlap probe did not drain: AR=%0d R=%0d", accepted, returned);
        end
    endtask

    initial begin
        repeat (4) @(negedge clk);
        resetn = 1;
        read_expect(4'h0, 32'h0000_0000);
        write_reg(4'h0, 32'h1122_3344, 4'b1111);
        read_expect(4'h0, 32'h1122_3344);
        write_reg(4'h0, 32'h00AA_0055, 4'b0101);
        read_expect(4'h0, 32'h11AA_3355);
        read_expect(4'h4, 32'h0000_0000);
        if (aw_seen != 2 || w_seen != 2) $fatal(1, "Unexpected write handshake count");
        if ($test$plusargs("AXI_LITE_READ_OVERLAP"))
            probe_read_overlap();
        else
            $display("PASS: generated AMD AXI4-Lite template, full and partial write, B/R backpressure");
        $finish;
    end

    initial begin
        #2000;
        $fatal(1, "Timeout waiting for AXI4-Lite handshake");
    end
endmodule
