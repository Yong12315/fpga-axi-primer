`timescale 1ns/1ps
// One outstanding response per direction; 32-bit teaching peripheral.
module axi_lite_demo (
    input logic aclk, aresetn,
    input logic [7:0] awaddr,
    input logic awvalid,
    output wire awready,
    input logic [31:0] wdata,
    input logic [3:0] wstrb,
    input logic wvalid,
    output wire wready,
    output logic [1:0] bresp,
    output logic bvalid,
    input logic bready,
    input logic [7:0] araddr,
    input logic arvalid,
    output wire arready,
    output logic [31:0] rdata,
    output logic [1:0] rresp,
    output logic rvalid,
    input logic rready
);
    logic have_aw, have_w;
    logic [7:0] saved_addr;
    logic [31:0] saved_data, scratch;
    logic [3:0] saved_strb;
    localparam [1:0] OKAY = 2'b00, SLVERR = 2'b10;

    assign awready = aresetn && !have_aw && !bvalid;
    assign wready  = aresetn && !have_w  && !bvalid;
    assign arready = aresetn && !rvalid;

    integer i;
    always_ff @(posedge aclk) begin
        if (!aresetn) begin
            have_aw <= 0;
            have_w <= 0;
            saved_addr <= 0;
            saved_data <= 0;
            saved_strb <= 0;
            scratch <= 0;
            bvalid <= 0;
            bresp <= OKAY;
            rvalid <= 0;
            rdata <= 0;
            rresp <= OKAY;
        end else begin
            if (awvalid && awready) begin
                saved_addr <= awaddr;
                have_aw <= 1;
            end
            if (wvalid && wready) begin
                saved_data <= wdata;
                saved_strb <= wstrb;
                have_w <= 1;
            end
            if (have_aw && have_w && !bvalid) begin
                if (saved_addr == 8'h00) begin
                    for (i = 0; i < 4; i = i + 1)
                        if (saved_strb[i])
                            scratch[8*i +: 8] <= saved_data[8*i +: 8];
                    bresp <= OKAY;
                end else begin
                    bresp <= SLVERR;
                end
                have_aw <= 0;
                have_w <= 0;
                bvalid <= 1;
            end else if (bvalid && bready) begin
                bvalid <= 0;
            end

            if (arvalid && arready) begin
                rvalid <= 1;
                rresp <= OKAY;
                case (araddr)
                    8'h00: rdata <= scratch;
                    8'h04: rdata <= 32'h41584934;
                    default: begin
                        rdata <= 0;
                        rresp <= SLVERR;
                    end
                endcase
            end else if (rvalid && rready) begin
                rvalid <= 0;
            end
        end
    end
endmodule
