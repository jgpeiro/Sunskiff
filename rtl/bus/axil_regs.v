/*
 * axil_regs - AXI4-Lite slave front end shared by all register blocks.
 *
 * Turns bus transfers into simple strobes. Write: wr pulses with waddr/wdata; the
 * block may delay it with wstall. Read: raddr is stable for one clock before the
 * registered rdata is taken. One transfer at a time per direction.
 */
`default_nettype none
module axil_regs #(
    parameter AW = 8
) (
    input  wire          clk,
    input  wire          rst_n,
    input  wire          s_awvalid, output wire s_awready, input wire [31:0] s_awaddr,
    input  wire          s_wvalid,  output wire s_wready,  input wire [31:0] s_wdata, input wire [3:0] s_wstrb,
    output reg           s_bvalid,  input  wire s_bready,
    input  wire          s_arvalid, output wire s_arready, input wire [31:0] s_araddr,
    output reg           s_rvalid,  input  wire s_rready,  output wire [31:0] s_rdata,
    output wire          wr,
    output wire [AW-1:0] waddr,
    output wire [31:0]   wdata,
    input  wire          wstall,
    output wire          rd,
    output reg  [AW-1:0] raddr,
    input  wire [31:0]   rdata                      // registered by the block: valid one clock after raddr
);
    // write: address and data are taken together
    assign waddr     = s_awaddr[AW-1:0];
    assign wdata     = s_wdata;
    assign wr        = s_awvalid && s_wvalid && !s_bvalid && !wstall;
    assign s_awready = wr;
    assign s_wready  = wr;

    // read: address -> block register -> response
    reg [1:0] rs;
    assign s_arready = rs == 2'd0 && !s_rvalid;
    assign rd        = rs == 2'd1;
    assign s_rdata   = rdata;

    always @(posedge clk) begin
        if (!rst_n) begin s_bvalid <= 1'b0; s_rvalid <= 1'b0; rs <= 2'd0; end
        else begin
            if (wr) s_bvalid <= 1'b1; else if (s_bready) s_bvalid <= 1'b0;
            if (s_arvalid && s_arready) begin raddr <= s_araddr[AW-1:0]; rs <= 2'd1; end
            else if (rs == 2'd1) begin rs <= 2'd0; s_rvalid <= 1'b1; end
            if (s_rvalid && s_rready) s_rvalid <= 1'b0;
        end
    end
    wire _unused = &{1'b0, s_wstrb, s_awaddr[31:AW], s_araddr[31:AW]};
endmodule
`default_nettype wire
