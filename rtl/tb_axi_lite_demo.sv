`timescale 1ns/1ps
module tb_axi_lite_demo;
    logic aclk = 0;
    always #5 aclk = ~aclk;
    logic aresetn = 0;
    logic [7:0] awaddr = 0, araddr = 0;
    logic [31:0] wdata = 0;
    logic [3:0] wstrb = 0;
    logic awvalid = 0, wvalid = 0, bready = 0, arvalid = 0, rready = 0;
    wire awready, wready, bvalid, arready, rvalid;
    wire [1:0] bresp, rresp;
    wire [31:0] rdata;
    axi_lite_demo dut (.*);

    task automatic send_aw(input [7:0] addr);
        @(negedge aclk); awaddr = addr; awvalid = 1;
        do @(posedge aclk); while (!awready);
        @(negedge aclk); awvalid = 0;
    endtask

    task automatic send_w(input [31:0] data, input [3:0] strb);
        @(negedge aclk); wdata = data; wstrb = strb; wvalid = 1;
        do @(posedge aclk); while (!wready);
        @(negedge aclk); wvalid = 0;
    endtask

    task automatic no_write_response_yet;
        repeat (2) begin
            @(negedge aclk);
            if (bvalid !== 1'b0) $fatal(1, "B asserted before AW and W");
        end
    endtask

    task automatic check_b(input [1:0] expected);
        do @(negedge aclk); while (!bvalid);
        repeat (3) begin
            if (bvalid !== 1'b1 || bresp !== expected)
                $fatal(1, "B response changed or incorrect");
            @(negedge aclk);
        end
        bready = 1;
        @(negedge aclk); bready = 0;
        if (bvalid !== 1'b0) $fatal(1, "Duplicate write response");
    endtask

    task automatic check_read(input [7:0] addr, input [31:0] expected,
                              input [1:0] expected_resp);
        @(negedge aclk); araddr = addr; arvalid = 1;
        do @(posedge aclk); while (!arready);
        @(negedge aclk); arvalid = 0;
        repeat (3) begin
            if (rvalid !== 1'b1 || rdata !== expected || rresp !== expected_resp)
                $fatal(1, "R response changed or incorrect at %h: %h", addr, rdata);
            @(negedge aclk);
        end
        rready = 1;
        @(negedge aclk); rready = 0;
        if (rvalid !== 1'b0) $fatal(1, "Duplicate read response");
    endtask

    initial begin
        repeat (3) @(negedge aclk);
        aresetn = 1;
        check_read(8'h00, 32'h0, 2'b00);
        send_aw(8'h00);
        no_write_response_yet();
        send_w(32'h11223344, 4'b1111);
        check_b(2'b00);
        check_read(8'h00, 32'h11223344, 2'b00);
        send_w(32'h00AA0055, 4'b0101);
        no_write_response_yet();
        send_aw(8'h00);
        check_b(2'b00);
        check_read(8'h00, 32'h11AA3355, 2'b00);
        fork
            send_aw(8'h04);
            send_w(32'hFFFFFFFF, 4'b1111);
        join
        check_b(2'b10);
        check_read(8'h04, 32'h41584934, 2'b00);
        check_read(8'h08, 32'h00000000, 2'b10);
        $display("PASS: AXI4-Lite register lab");
        $finish;
    end

    initial begin
        #10000;
        $fatal(1, "AXI-Lite test timed out");
    end
endmodule
