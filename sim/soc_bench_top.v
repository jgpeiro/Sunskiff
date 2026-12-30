/*
 * soc_bench_top - the complete console with the memory model, for Verilator.
 */
`default_nettype none
module soc_bench_top (
    input  wire         clk, clk_pix, rst_n, pmod_data, pmod_clk, pmod_latch,
    output wire         hsync, vsync, de, output wire [7:0] r, g, b, vga_pmod,
    output wire         con_valid, output wire [7:0] con_data, output wire [511:0] mbox, output wire trap
);
    wire        arv, arr, rv, rr, rl, awv, awr, wv, wr, wl, bv, br;
    wire [31:0] ara, awa;
    wire [7:0]  arl, awl, ws;
    wire [63:0] rd, wd;
    soc_top soc (
        .clk(clk), .clk_pix(clk_pix), .rst_n(rst_n), .pmod_data(pmod_data), .pmod_clk(pmod_clk), .pmod_latch(pmod_latch), .switches(8'd0),
        .hsync(hsync), .vsync(vsync), .de(de), .r(r), .g(g), .b(b), .vga_pmod(vga_pmod), .con_valid(con_valid), .con_data(con_data), .mbox(mbox), .trap(trap),
        .m_arvalid(arv), .m_arready(arr), .m_araddr(ara), .m_arlen(arl), .m_rvalid(rv), .m_rready(rr), .m_rdata(rd), .m_rlast(rl),
        .m_awvalid(awv), .m_awready(awr), .m_awaddr(awa), .m_awlen(awl), .m_wvalid(wv), .m_wready(wr), .m_wdata(wd), .m_wstrb(ws), .m_wlast(wl),
        .m_bvalid(bv), .m_bready(br));
    axi_ram #(.INIT("assets/assets.hex")) ram (
        .clk(clk), .rst_n(rst_n), .arvalid(arv), .arready(arr), .araddr(ara), .arlen(arl), .rvalid(rv), .rready(rr), .rdata(rd), .rlast(rl),
        .awvalid(awv), .awready(awr), .awaddr(awa), .awlen(awl), .wvalid(wv), .wready(wr), .wdata(wd), .wstrb(ws), .wlast(wl), .bvalid(bv), .bready(br));
endmodule
`default_nettype wire
