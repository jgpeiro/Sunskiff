/*
 * gamepad_regs - AXI4-Lite view of the gamepad Pmod.
 *
 *   00 R  {19'b0, present, B, Y, Select, Start, Up, Down, Left, Right, A, X, L, R}
 */
`default_nettype none
module gamepad_regs (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        pmod_data, pmod_clk, pmod_latch,
    input  wire        s_awvalid, output wire s_awready, input wire [31:0] s_awaddr,
    input  wire        s_wvalid,  output wire s_wready,  input wire [31:0] s_wdata, input wire [3:0] s_wstrb,
    output wire        s_bvalid,  input  wire s_bready,
    input  wire        s_arvalid, output wire s_arready, input wire [31:0] s_araddr,
    output wire        s_rvalid,  input  wire s_rready,  output wire [31:0] s_rdata
);
    wire [11:0] pad;
    gamepad_pmod_driver #(.BIT_WIDTH(12)) driver (
        .rst_n(rst_n), .clk(clk), .pmod_data(pmod_data), .pmod_clk(pmod_clk), .pmod_latch(pmod_latch), .data_reg(pad));

    wire       present = pad != 12'hFFF;            // all ones = nothing connected
    reg [31:0] q;
    always @(posedge clk) q <= {19'd0, present, present ? pad : 12'd0};

    axil_regs #(.AW(4)) regs (
        .clk(clk), .rst_n(rst_n),
        .s_awvalid(s_awvalid), .s_awready(s_awready), .s_awaddr(s_awaddr), .s_wvalid(s_wvalid), .s_wready(s_wready),
        .s_wdata(s_wdata), .s_wstrb(s_wstrb), .s_bvalid(s_bvalid), .s_bready(s_bready),
        .s_arvalid(s_arvalid), .s_arready(s_arready), .s_araddr(s_araddr), .s_rvalid(s_rvalid), .s_rready(s_rready), .s_rdata(s_rdata),
        .wr(), .waddr(), .wdata(), .wstall(1'b0), .rd(), .raddr(), .rdata(q));
endmodule
`default_nettype wire
