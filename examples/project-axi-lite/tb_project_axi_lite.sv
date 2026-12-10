`timescale 1ns/1ps

module tb_project_axi_lite;
    localparam [5:0] CONTROL = 6'h04;

    reg aclk = 0;
    always #5 aclk = ~aclk;
    reg aresetn = 0;
    reg [5:0] awaddr = 0, araddr = 0;
    reg [31:0] wdata = 0;
    reg [3:0] wstrb = 0;
    reg awvalid = 0, wvalid = 0, bready = 0, arvalid = 0, rready = 0;
    wire awready, wready, bvalid, arready, rvalid;
    wire [1:0] bresp, rresp;
    wire [31:0] rdata;
    wire start_pulse, control_bit;

    DroneID_axi_reg_S dut (
        .Start(start_pulse), .Ready(1'b0),
        .S_AXI_ACLK(aclk), .S_AXI_ARESETN(aresetn),
        .S_AXI_AWADDR(awaddr), .S_AXI_AWPROT(3'b0),
        .S_AXI_AWVALID(awvalid), .S_AXI_AWREADY(awready),
        .S_AXI_WDATA(wdata), .S_AXI_WSTRB(wstrb),
        .S_AXI_WVALID(wvalid), .S_AXI_WREADY(wready),
        .S_AXI_BRESP(bresp), .S_AXI_BVALID(bvalid), .S_AXI_BREADY(bready),
        .S_AXI_ARADDR(araddr), .S_AXI_ARPROT(3'b0),
        .S_AXI_ARVALID(arvalid), .S_AXI_ARREADY(arready),
        .S_AXI_RDATA(rdata), .S_AXI_RRESP(rresp),
        .S_AXI_RVALID(rvalid), .S_AXI_RREADY(rready)
    );
    assign control_bit = dut.slv_reg1[0];

    integer aw_count = 0, w_count = 0, b_count = 0;
    integer ar_count = 0, r_count = 0, start_count = 0;
    always @(posedge aclk) begin
        if (aresetn) begin
            if (awvalid && awready) begin
                aw_count = aw_count + 1;
                $display("AW %0d ns addr=0x%02h", $time, awaddr);
            end
            if (wvalid && wready) begin
                w_count = w_count + 1;
                $display("W  %0d ns data=0x%08h strb=%04b", $time, wdata, wstrb);
            end
            if (bvalid && bready) begin
                b_count = b_count + 1;
                $display("B  %0d ns resp=%02b", $time, bresp);
            end
            if (arvalid && arready) begin
                ar_count = ar_count + 1;
                $display("AR %0d ns addr=0x%02h", $time, araddr);
            end
            if (rvalid && rready) begin
                r_count = r_count + 1;
                $display("R  %0d ns data=0x%08h resp=%02b", $time, rdata, rresp);
            end
            if (start_pulse) start_count = start_count + 1;
        end
    end

    task automatic write_control;
        fork
            begin
                @(negedge aclk);
                awaddr = CONTROL; awvalid = 1;
                do @(posedge aclk); while (!awready);
                @(negedge aclk); awvalid = 0;
            end
            begin
                repeat (4) @(negedge aclk);
                if (control_bit !== 0 || start_pulse !== 0)
                    $fatal(1, "Control changed before write data was offered");
                wdata = 1; wstrb = 4'b0001; wvalid = 1;
                do @(posedge aclk); while (!wready);
                @(negedge aclk); wvalid = 0;
            end
        join

        if (control_bit !== 1 || start_pulse !== 1)
            $fatal(1, "Accepted write must set the bit and start its pulse");
        while (bvalid !== 1'b1) @(negedge aclk);
        repeat (3) begin
            @(posedge aclk);
            if (bvalid !== 1 || bresp !== 2'b00)
                $fatal(1, "Write response changed under backpressure");
        end
        @(negedge aclk);
        if (start_pulse !== 0 || start_count != 1)
            $fatal(1, "Expected one clock of start pulse before B handshake");
        bready = 1;
        @(posedge aclk);
        if (!bvalid || bresp !== 2'b00) $fatal(1, "Bad B handshake");
        @(negedge aclk); bready = 0;
    endtask

    task automatic read_register(input [5:0] address, input [31:0] expected);
        @(negedge aclk);
        araddr = address; arvalid = 1;
        do @(posedge aclk); while (!arready);
        @(negedge aclk); arvalid = 0;
        while (rvalid !== 1'b1) @(negedge aclk);

        repeat (4) begin
            @(posedge aclk);
            if (rvalid !== 1'b1 || rresp !== 2'b00 || rdata !== expected)
                $fatal(1, "Read payload changed while RREADY was low");
        end
        @(negedge aclk); rready = 1;
        @(posedge aclk);
        if (rvalid !== 1'b1 || rresp !== 2'b00 || rdata !== expected)
            $fatal(1, "Bad R handshake");
        @(negedge aclk); rready = 0;
    endtask

    initial begin
        repeat (5) @(negedge aclk);
        aresetn = 1;
        write_control();
        repeat (2) @(negedge aclk);
        read_register(6'h00, 32'h2026_1231);
        repeat (2) @(negedge aclk);
        if (aw_count != 1 || w_count != 1 || b_count != 1 ||
            ar_count != 1 || r_count != 1 || start_count != 1)
            $fatal(1, "Unexpected transaction counts");
        $display("PASS: project register write, one-cycle start, and fixed register read under backpressure");
        $finish;
    end

    initial begin
        #1000;
        $fatal(1, "Timed out waiting for AXI handshakes");
    end
endmodule
