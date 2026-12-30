/*
 * tb_io - gamepad_regs with a serial Pmod model, and video_out with a test
 * picture: every pixel of a frame is compared, and hsync/vsync are measured.
 */
`timescale 1ns/1ps
module tb_io;
    reg clk = 0, clk_pix = 0, rst_n = 0;
    always #5 clk = !clk;
    always #20 clk_pix = !clk_pix;
    integer bad = 0;
    // ---- one register reader for both blocks
    reg arv = 0, sel = 0, awv = 0; reg [31:0] ara = 0, wd = 0; wire [1:0] arr, rv, awr; wire [31:0] rd0, rd1;
    reg pd = 1, pc = 0, pl = 0;
    gamepad_regs pad (.clk(clk), .rst_n(rst_n), .pmod_data(pd), .pmod_clk(pc), .pmod_latch(pl), .s_awvalid(1'b0), .s_awready(awr[0]), .s_awaddr(32'd0), .s_wvalid(1'b0), .s_wready(), .s_wdata(32'd0), .s_wstrb(4'd0),
        .s_bvalid(), .s_bready(1'b1), .s_arvalid(arv && !sel), .s_arready(arr[0]), .s_araddr(ara), .s_rvalid(rv[0]), .s_rready(1'b1), .s_rdata(rd0));
    wire hs, vs, de; wire [7:0] r, g, b, pm; wire marv; reg marr = 0, mrv = 0, mrl = 0; wire [31:0] mara; reg [63:0] mrd;
    video_out vid (.clk(clk), .rst_n(rst_n), .clk_pix(clk_pix), .hsync(hs), .vsync(vs), .de(de), .r(r), .g(g), .b(b), .vga_pmod(pm), .s_awvalid(awv), .s_awready(awr[1]), .s_awaddr(32'd0), .s_wvalid(awv), .s_wready(), .s_wdata(wd), .s_wstrb(4'hF),
        .s_bvalid(), .s_bready(1'b1), .s_arvalid(arv && sel), .s_arready(arr[1]), .s_araddr(ara), .s_rvalid(rv[1]), .s_rready(1'b1), .s_rdata(rd1),
        .m_arvalid(marv), .m_arready(marr), .m_araddr(mara), .m_arlen(), .m_rvalid(mrv), .m_rready(), .m_rdata(mrd), .m_rlast(mrl));
    // memory: the pixel value is a hash of its number, so any wrong address shows
    function [15:0] pix(input [31:0] a); reg [31:0] n; begin n = (a - 32'h200000) >> 1; pix = n[15:0] ^ (n[18:16] * 16'h2491); end endfunction
    integer i; reg [31:0] a;
    always @(posedge clk) if (marv && !marr) begin
        a = mara; marr <= 1; @(posedge clk) marr <= 0; repeat (12) @(posedge clk);
        for (i = 0; i < 16; i = i + 1) begin
            mrv <= 1; mrl <= i == 15; mrd <= {pix(a + 8 * i + 6), pix(a + 8 * i + 4), pix(a + 8 * i + 2), pix(a + 8 * i)}; @(posedge clk);
        end
        mrv <= 0; mrl <= 0;
    end
    task read(input s, input [31:0] ad, output [31:0] d); begin
        @(negedge clk) sel = s; ara = ad; arv = 1; #1 while (!arr[s]) @(negedge clk); @(negedge clk) arv = 0; while (!rv[s]) @(negedge clk); d = s ? rd1 : rd0; @(negedge clk); end endtask
    task pad_send(input [23:0] w); integer k; begin
        for (k = 23; k >= 0; k = k - 1) begin pd = w[k]; #500 pc = 1; #500 pc = 0; end
        #500 pl = 1; #500 pl = 0; #500; end endtask
    reg [31:0] v; integer k, n, p, hlow, vlow; reg [15:0] e; reg hs0;
    initial begin
        repeat (5) @(posedge clk); rst_n = 1; repeat (5) @(posedge clk);
        read(0, 0, v); if (v !== 0) begin bad = bad + 1; $display("pad should be absent: %h", v); end
        for (k = 0; k < 12; k = k + 1) begin
            pad_send({12'hFFF, 12'd1 << k}); read(0, 0, v);
            if (v !== (32'h1000 | 1 << k)) begin bad = bad + 1; $display("button %0d: %h", k, v); end
        end
        pad_send(24'hFFFFFF); read(0, 0, v); if (v !== 0) begin bad = bad + 1; $display("unplugged pad: %h", v); end
        $display("tb_io gamepad: %s", bad ? "FAILED" : "PASSED"); n = bad; bad = 0;
        // ---- one complete frame
        @(negedge clk) wd = 32'h200000; awv = 1; @(negedge clk) awv = 0;
        @(negedge vs); @(posedge vs); p = 0; hlow = 0; vlow = 0; hs0 = 1;
        while (vs) begin
            @(negedge clk_pix);
            if (de) begin
                e = pix(32'h200000 + 2 * p);
                if ({r[7:3], g[7:2], b[7:3]} !== e) begin bad = bad + 1; if (bad < 5) $display("pixel %0d,%0d: %h expected %h", p % 640, p / 640, {r[7:3], g[7:2], b[7:3]}, e); end
                p = p + 1;
            end
            if (!hs) hlow = hlow + 1;
            if (hs0 && !hs) vlow = vlow + 1;
            hs0 = hs;
        end
        if (p != 307200) begin bad = bad + 1; $display("%0d pixels", p); end
        if (vlow != 523 || hlow != 523 * 96) begin bad = bad + 1; $display("sync: %0d lines, %0d clocks low", vlow, hlow); end
        read(1, 4, v); if (v < 2) begin bad = bad + 1; $display("blank counter %0d", v); end
        $display("tb_io video: %s (%0d pixels)", bad ? "FAILED" : "PASSED", p); $finish;
    end
endmodule
