/*
 * sys_regs - clock counter, console and mbox.
 *
 *   00 R   free-running clock count
 *   04 W   console: one character per write (con_valid / con_data)
 *   08 R   switches
 *   40-7C RW  16 mbox words, visible to test benches and debuggers
 */
`default_nettype none
module sys_regs (
    input  wire         clk,
    input  wire         rst_n,
    input  wire [7:0]   switches,
    output reg          con_valid,
    output reg  [7:0]   con_data,
    output wire [511:0] mbox,
    input  wire         s_awvalid, output wire s_awready, input wire [31:0] s_awaddr,
    input  wire         s_wvalid,  output wire s_wready,  input wire [31:0] s_wdata, input wire [3:0] s_wstrb,
    output wire         s_bvalid,  input  wire s_bready,
    input  wire         s_arvalid, output wire s_arready, input wire [31:0] s_araddr,
    output wire         s_rvalid,  input  wire s_rready,  output wire [31:0] s_rdata
);
    wire        wr;
    wire [6:0]  waddr, raddr;
    wire [31:0] wdata;
    reg  [31:0] rdata, count;
    reg  [31:0] box [0:15];
    axil_regs #(.AW(7)) regs (
        .clk(clk), .rst_n(rst_n),
        .s_awvalid(s_awvalid), .s_awready(s_awready), .s_awaddr(s_awaddr), .s_wvalid(s_wvalid), .s_wready(s_wready),
        .s_wdata(s_wdata), .s_wstrb(s_wstrb), .s_bvalid(s_bvalid), .s_bready(s_bready),
        .s_arvalid(s_arvalid), .s_arready(s_arready), .s_araddr(s_araddr), .s_rvalid(s_rvalid), .s_rready(s_rready), .s_rdata(s_rdata),
        .wr(wr), .waddr(waddr), .wdata(wdata), .wstall(1'b0), .rd(), .raddr(raddr), .rdata(rdata));

    genvar g;
    generate for (g = 0; g < 16; g = g + 1) begin : view
        assign mbox[32*g +: 32] = box[g];
    end endgenerate

    always @(posedge clk) begin
        count     <= rst_n ? count + 32'd1 : 32'd0;
        con_valid <= rst_n && wr && waddr == 7'h04;
        if (wr) con_data <= wdata[7:0];
        if (wr && waddr[6]) box[waddr[5:2]] <= wdata;
        rdata <= raddr[6] ? box[raddr[5:2]] : raddr[3] ? {24'd0, switches} : count;
    end
endmodule
`default_nettype wire
