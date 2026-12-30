/*
 * soc_top - the complete Sunskiff console without the external memory.
 *
 * Connect m_* to a memory controller (64-bit AXI4), clk to 100 MHz and clk_pix
 * to 25 MHz from the same clock manager. The external memory must hold
 * assets/assets.hex at address 0 before reset is released.
 */
`default_nettype none
module soc_top #(
    parameter FIRMWARE = "build/firmware.hex"
) (
    input  wire         clk,
    input  wire         clk_pix,
    input  wire         rst_n,
    // gamepad Pmod
    input  wire         pmod_data, pmod_clk, pmod_latch,
    input  wire [7:0]   switches,
    // video
    output wire         hsync, vsync, de,
    output wire [7:0]   r, g, b,
    output wire [7:0]   vga_pmod,
    // debug
    output wire         con_valid,
    output wire [7:0]   con_data,
    output wire [511:0] mbox,
    output wire         trap,
    // external memory, AXI4
    output wire         m_arvalid, input wire m_arready, output wire [31:0] m_araddr, output wire [7:0] m_arlen,
    input  wire         m_rvalid,  output wire m_rready, input wire [63:0] m_rdata, input wire m_rlast,
    output wire         m_awvalid, input wire m_awready, output wire [31:0] m_awaddr, output wire [7:0] m_awlen,
    output wire         m_wvalid,  input wire m_wready,  output wire [63:0] m_wdata, output wire [7:0] m_wstrb, output wire m_wlast,
    input  wire         m_bvalid,  output wire m_bready
);
    localparam N = 5, GPU = 0, VID = 1, PAD = 2, SYS = 3, MEM = 4;

    // ---------------------------------------------------------- CPU and control bus
    wire        awv, awr, wv, wr, bv, br, arv, arr, rv, rr;
    wire [31:0] awa, wd, ara, rd;
    wire [3:0]  ws;
    cpu_subsystem #(.FIRMWARE(FIRMWARE)) cpu (
        .clk(clk), .rst_n(rst_n), .trap(trap), .m_awvalid(awv), .m_awready(awr), .m_awaddr(awa), .m_wvalid(wv), .m_wready(wr),
        .m_wdata(wd), .m_wstrb(ws), .m_bvalid(bv), .m_bready(br), .m_arvalid(arv), .m_arready(arr), .m_araddr(ara),
        .m_rvalid(rv), .m_rready(rr), .m_rdata(rd));

    wire [31:0]     sawa, swd, sara;
    wire [3:0]      sws;
    wire [N-1:0]    sawv, sawr, swv, swr, sbv, sbr, sarv, sarr, srv, srr;
    wire [32*N-1:0] srd;
    axil_interconnect #(
        .N(N),
        .BASE({32'h8000_0000, 32'h1003_0000, 32'h1002_0000, 32'h1001_0000, 32'h1000_0000}),
        .MASK({32'h8000_0000, 32'hFFFF_0000, 32'hFFFF_0000, 32'hFFFF_0000, 32'hFFFF_0000})
    ) bus (
        .clk(clk), .rst_n(rst_n), .m_awvalid(awv), .m_awready(awr), .m_awaddr(awa), .m_wvalid(wv), .m_wready(wr), .m_wdata(wd), .m_wstrb(ws),
        .m_bvalid(bv), .m_bready(br), .m_arvalid(arv), .m_arready(arr), .m_araddr(ara), .m_rvalid(rv), .m_rready(rr), .m_rdata(rd),
        .s_awaddr(sawa), .s_wdata(swd), .s_araddr(sara), .s_wstrb(sws), .s_awvalid(sawv), .s_wvalid(swv), .s_bready(sbr), .s_arvalid(sarv), .s_rready(srr),
        .s_awready(sawr), .s_wready(swr), .s_bvalid(sbv), .s_arready(sarr), .s_rvalid(srv), .s_rdata(srd));

`define AXIL(i) .s_awvalid(sawv[i]), .s_awready(sawr[i]), .s_awaddr(sawa), .s_wvalid(swv[i]), .s_wready(swr[i]), .s_wdata(swd), .s_wstrb(sws), \
    .s_bvalid(sbv[i]), .s_bready(sbr[i]), .s_arvalid(sarv[i]), .s_arready(sarr[i]), .s_araddr(sara), .s_rvalid(srv[i]), .s_rready(srr[i]), .s_rdata(srd[32*i +: 32])

    // ---------------------------------------------------------- memory ports: 0 video, 1 meshes, 2 CPU / 0 tiles, 1 CPU
    wire [2:0]   rarv, rarr, rrv, rrr;
    wire [95:0]  rara;
    wire [23:0]  rarl;
    wire [1:0]   wawv, wawr, wwv, wwr, wwl, wbv, wbr;
    wire [63:0]  wawa;
    wire [15:0]  wawl, wws;
    wire [127:0] wwd;

    gpu_top gpu (
        .clk(clk), .rst_n(rst_n), `AXIL(GPU),
        .m_arvalid(rarv[1]), .m_arready(rarr[1]), .m_araddr(rara[63:32]), .m_arlen(rarl[15:8]), .m_rvalid(rrv[1]), .m_rready(rrr[1]), .m_rdata(m_rdata), .m_rlast(m_rlast),
        .m_awvalid(wawv[0]), .m_awready(wawr[0]), .m_awaddr(wawa[31:0]), .m_awlen(wawl[7:0]), .m_wvalid(wwv[0]), .m_wready(wwr[0]),
        .m_wdata(wwd[63:0]), .m_wstrb(wws[7:0]), .m_wlast(wwl[0]), .m_bvalid(wbv[0]), .m_bready(wbr[0]));

    video_out video (
        .clk(clk), .rst_n(rst_n), .clk_pix(clk_pix), .hsync(hsync), .vsync(vsync), .de(de), .r(r), .g(g), .b(b), .vga_pmod(vga_pmod), `AXIL(VID),
        .m_arvalid(rarv[0]), .m_arready(rarr[0]), .m_araddr(rara[31:0]), .m_arlen(rarl[7:0]), .m_rvalid(rrv[0]), .m_rready(rrr[0]), .m_rdata(m_rdata), .m_rlast(m_rlast));

    gamepad_regs pad (.clk(clk), .rst_n(rst_n), .pmod_data(pmod_data), .pmod_clk(pmod_clk), .pmod_latch(pmod_latch), `AXIL(PAD));

    sys_regs sys (.clk(clk), .rst_n(rst_n), .switches(switches), .con_valid(con_valid), .con_data(con_data), .mbox(mbox), `AXIL(SYS));

    axil_to_axi bridge (
        .clk(clk), .rst_n(rst_n), `AXIL(MEM),
        .m_awvalid(wawv[1]), .m_awready(wawr[1]), .m_awaddr(wawa[63:32]), .m_awlen(wawl[15:8]), .m_wvalid(wwv[1]), .m_wready(wwr[1]),
        .m_wdata(wwd[127:64]), .m_wstrb(wws[15:8]), .m_wlast(wwl[1]), .m_bvalid(wbv[1]), .m_bready(wbr[1]),
        .m_arvalid(rarv[2]), .m_arready(rarr[2]), .m_araddr(rara[95:64]), .m_arlen(rarl[23:16]), .m_rvalid(rrv[2]), .m_rready(rrr[2]), .m_rdata(m_rdata));

    axi_arbiter #(.NR(3), .NW(2)) arbiter (
        .clk(clk), .rst_n(rst_n), .r_arvalid(rarv), .r_arready(rarr), .r_araddr(rara), .r_arlen(rarl), .r_rvalid(rrv), .r_rready(rrr),
        .w_awvalid(wawv), .w_awready(wawr), .w_awaddr(wawa), .w_awlen(wawl), .w_wvalid(wwv), .w_wready(wwr), .w_wdata(wwd), .w_wstrb(wws), .w_wlast(wwl), .w_bvalid(wbv),
        .m_arvalid(m_arvalid), .m_arready(m_arready), .m_araddr(m_araddr), .m_arlen(m_arlen), .m_rvalid(m_rvalid), .m_rready(m_rready), .m_rlast(m_rlast),
        .m_awvalid(m_awvalid), .m_awready(m_awready), .m_awaddr(m_awaddr), .m_awlen(m_awlen), .m_wvalid(m_wvalid), .m_wready(m_wready),
        .m_wdata(m_wdata), .m_wstrb(m_wstrb), .m_wlast(m_wlast), .m_bvalid(m_bvalid), .m_bready(m_bready));
    wire _unused = &{1'b0, wbr};
endmodule
`default_nettype wire
