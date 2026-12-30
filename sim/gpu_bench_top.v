/*
 * gpu_bench_top - GPU plus memory model, driven by sim/gpu_bench.cpp.
 */
`default_nettype none
module gpu_bench_top (
    input  wire        clk, rst_n,
    input  wire        awvalid, output wire awready, input wire [31:0] awaddr,
    input  wire [31:0] wdata,   output wire bvalid,
    input  wire        arvalid, output wire arready, input wire [31:0] araddr,
    output wire        rvalid,  output wire [31:0] rdata
);
    wire        arv, arr, rv, rr, rl, awv, awr, wv, wr, wl, bv, br;
    wire [31:0] ara, awa;
    wire [7:0]  arl, awl, ws;
    wire [63:0] rd, wd;
    wire        wready;
    gpu_top gpu (
        .clk(clk), .rst_n(rst_n), .s_awvalid(awvalid), .s_awready(awready), .s_awaddr(awaddr), .s_wvalid(awvalid), .s_wready(wready),
        .s_wdata(wdata), .s_wstrb(4'hF), .s_bvalid(bvalid), .s_bready(1'b1), .s_arvalid(arvalid), .s_arready(arready), .s_araddr(araddr),
        .s_rvalid(rvalid), .s_rready(1'b1), .s_rdata(rdata),
        .m_arvalid(arv), .m_arready(arr), .m_araddr(ara), .m_arlen(arl), .m_rvalid(rv), .m_rready(rr), .m_rdata(rd), .m_rlast(rl),
        .m_awvalid(awv), .m_awready(awr), .m_awaddr(awa), .m_awlen(awl), .m_wvalid(wv), .m_wready(wr), .m_wdata(wd), .m_wstrb(ws), .m_wlast(wl),
        .m_bvalid(bv), .m_bready(br));
    axi_ram ram (
        .clk(clk), .rst_n(rst_n), .arvalid(arv), .arready(arr), .araddr(ara), .arlen(arl), .rvalid(rv), .rready(rr), .rdata(rd), .rlast(rl),
        .awvalid(awv), .awready(awr), .awaddr(awa), .awlen(awl), .wvalid(wv), .wready(wr), .wdata(wd), .wstrb(ws), .wlast(wl), .bvalid(bv), .bready(br));
endmodule
`default_nettype wire
