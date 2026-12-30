/*
 * tb_bus - AXI4-Lite interconnect, bridge, arbiter and memory model together.
 * The CPU side writes and reads memory at random while a second reader and a
 * second writer keep the arbiter busy with bursts. Unmapped addresses read 0.
 */
`timescale 1ns/1ps
module tb_bus;
    reg clk = 0, rst_n = 0;
    always #5 clk = !clk;
    reg awv = 0, wv = 0, arv = 0; reg [31:0] awa, wd, ara; reg [3:0] ws; wire awr, wr, bv, arr, rv; wire [31:0] rd;
    wire [31:0] sawa, swd, sara; wire [3:0] sws; wire [1:0] sawv, sawr, swv, swr, sbv, sbr, sarv, sarr, srv, srr; wire [63:0] srd;
    axil_interconnect #(.N(2), .BASE({32'h80000000, 32'h10030000}), .MASK({32'h80000000, 32'hFFFF0000})) bus (
        .clk(clk), .rst_n(rst_n), .m_awvalid(awv), .m_awready(awr), .m_awaddr(awa), .m_wvalid(wv), .m_wready(wr), .m_wdata(wd), .m_wstrb(ws), .m_bvalid(bv), .m_bready(1'b1),
        .m_arvalid(arv), .m_arready(arr), .m_araddr(ara), .m_rvalid(rv), .m_rready(1'b1), .m_rdata(rd),
        .s_awaddr(sawa), .s_wdata(swd), .s_araddr(sara), .s_wstrb(sws), .s_awvalid(sawv), .s_wvalid(swv), .s_bready(sbr), .s_arvalid(sarv), .s_rready(srr),
        .s_awready(sawr), .s_wready(swr), .s_bvalid(sbv), .s_arready(sarr), .s_rvalid(srv), .s_rdata(srd));
    sys_regs sys (.clk(clk), .rst_n(rst_n), .switches(8'h5A), .con_valid(), .con_data(), .mbox(),
        .s_awvalid(sawv[0]), .s_awready(sawr[0]), .s_awaddr(sawa), .s_wvalid(swv[0]), .s_wready(swr[0]), .s_wdata(swd), .s_wstrb(sws), .s_bvalid(sbv[0]), .s_bready(sbr[0]),
        .s_arvalid(sarv[0]), .s_arready(sarr[0]), .s_araddr(sara), .s_rvalid(srv[0]), .s_rready(srr[0]), .s_rdata(srd[31:0]));
    // port 0: burst traffic from this bench, port 1: CPU bridge
    reg b_arv = 0, b_awv = 0, b_wv = 0; reg [31:0] b_ara, b_awa; reg [63:0] b_wd; reg b_wl = 0;
    wire [1:0] rarr, rrv, wawr, wwr, wbv; wire c_arv, c_rr, c_awv, c_wv, c_wl; wire [31:0] c_ara, c_awa; wire [7:0] c_arl, c_awl, c_ws; wire [63:0] c_wd;
    wire m_arv, m_arr, m_rv, m_rr, m_rl, m_awv, m_awr, m_wv, m_wr, m_wl, m_bv, m_br; wire [31:0] m_ara, m_awa; wire [7:0] m_arl, m_awl, m_ws; wire [63:0] m_rd, m_wd;
    axil_to_axi bridge (.clk(clk), .rst_n(rst_n), .s_awvalid(sawv[1]), .s_awready(sawr[1]), .s_awaddr(sawa), .s_wvalid(swv[1]), .s_wready(swr[1]), .s_wdata(swd), .s_wstrb(sws),
        .s_bvalid(sbv[1]), .s_bready(sbr[1]), .s_arvalid(sarv[1]), .s_arready(sarr[1]), .s_araddr(sara), .s_rvalid(srv[1]), .s_rready(srr[1]), .s_rdata(srd[63:32]),
        .m_awvalid(c_awv), .m_awready(wawr[1]), .m_awaddr(c_awa), .m_awlen(c_awl), .m_wvalid(c_wv), .m_wready(wwr[1]), .m_wdata(c_wd), .m_wstrb(c_ws), .m_wlast(c_wl), .m_bvalid(wbv[1]), .m_bready(),
        .m_arvalid(c_arv), .m_arready(rarr[1]), .m_araddr(c_ara), .m_arlen(c_arl), .m_rvalid(rrv[1]), .m_rready(c_rr), .m_rdata(m_rd));
    axi_arbiter #(.NR(2), .NW(2)) arb (.clk(clk), .rst_n(rst_n), .r_arvalid({c_arv, b_arv}), .r_arready(rarr), .r_araddr({c_ara, b_ara}), .r_arlen({c_arl, 8'd15}), .r_rvalid(rrv), .r_rready({c_rr, 1'b1}),
        .w_awvalid({c_awv, b_awv}), .w_awready(wawr), .w_awaddr({c_awa, b_awa}), .w_awlen({c_awl, 8'd7}), .w_wvalid({c_wv, b_wv}), .w_wready(wwr), .w_wdata({c_wd, b_wd}), .w_wstrb({c_ws, 8'hFF}), .w_wlast({c_wl, b_wl}), .w_bvalid(wbv),
        .m_arvalid(m_arv), .m_arready(m_arr), .m_araddr(m_ara), .m_arlen(m_arl), .m_rvalid(m_rv), .m_rready(m_rr), .m_rlast(m_rl), .m_awvalid(m_awv), .m_awready(m_awr), .m_awaddr(m_awa), .m_awlen(m_awl),
        .m_wvalid(m_wv), .m_wready(m_wr), .m_wdata(m_wd), .m_wstrb(m_ws), .m_wlast(m_wl), .m_bvalid(m_bv), .m_bready(m_br));
    axi_ram #(.AW(12), .LATENCY(6)) ram (.clk(clk), .rst_n(rst_n), .arvalid(m_arv), .arready(m_arr), .araddr(m_ara), .arlen(m_arl), .rvalid(m_rv), .rready(m_rr), .rdata(m_rd), .rlast(m_rl),
        .awvalid(m_awv), .awready(m_awr), .awaddr(m_awa), .awlen(m_awl), .wvalid(m_wv), .wready(m_wr), .wdata(m_wd), .wstrb(m_ws), .wlast(m_wl), .bvalid(m_bv), .bready(m_br));

    integer i, k, n, bad = 0, bursts = 0; reg [31:0] model [0:1023]; reg [31:0] got; reg stop = 0;
    task write(input [31:0] a, d, input [3:0] s);
        reg ga, gw;
        begin
            @(negedge clk) awv = 1; wv = 1; awa = a; wd = d; ws = s;
            while (awv || wv) begin #1 ga = awr; gw = wr; @(negedge clk); if (ga) awv = 0; if (gw) wv = 0; end
            while (!bv) @(negedge clk);
            @(negedge clk);
        end
    endtask
    task read(input [31:0] a, output [31:0] d);
        reg g;
        begin
            @(negedge clk) arv = 1; ara = a;
            while (arv) begin #1 g = arr; @(negedge clk); if (g) arv = 0; end
            while (!rv) @(negedge clk);
            d = rd; @(negedge clk);
        end
    endtask
    // write 8 beats, read 16 beats (two bursts) and compare, again and again
    integer j, q, aw; reg [31:0] base, hi, lo; reg hs;
    task mk(input [31:0] a, c); b_wd = {a, c}; endtask
    initial begin
        wait (rst_n);
        while (!stop) begin
            base = 32'h4000 + 128 * ({$random} % 64);
            for (q = 0; q < 2; q = q + 1) begin
                @(negedge clk) b_awv = 1; b_awa = base + 64 * q; b_wv = 1; j = 0; mk(base + q, j); b_wl = 0;
                while (b_awv || b_wv) begin
                    #1 hs = wwr[0]; aw = wawr[0]; @(negedge clk);
                    if (aw) b_awv = 0;
                    if (hs) begin if (j == 7) b_wv = 0; j = j + 1; mk(base + q, j); b_wl = j == 7; end
                end
                while (!wbv[0]) @(negedge clk);
            end
            @(negedge clk) b_arv = 1; b_ara = base;
            while (b_arv) begin #1 hs = rarr[0]; @(negedge clk); if (hs) b_arv = 0; end
            for (j = 0; j < 16; ) begin
                if (rrv[0]) begin hi = base + j / 8; lo = j % 8; if (m_rd !== {hi, lo}) begin bad = bad + 1; $display("burst beat %0d: %h", j, m_rd); end j = j + 1; end
                @(negedge clk);
            end
            bursts = bursts + 1;
        end
    end
    initial begin
        repeat (3) @(posedge clk); rst_n = 1;
        for (i = 0; i < 1024; i = i + 1) begin model[i] = 0; ram.mem[i] = 0; end
        for (i = 0; i < 1500; i = i + 1) begin
            k = {$random} % 1024;
            if (i % 2) begin
                write(32'h80000000 + 4 * k, 32'h01010101 * i, i % 6 == 1 ? 4'b0110 : 4'b1111);
                if (i % 6 == 1) begin end else model[k] = 32'h01010101 * i;
                if (i % 6 == 1) begin got = 32'h01010101 * i; model[k][23:8] = got[23:8]; end
            end else begin
                read(32'h80000000 + 4 * k, got);
                if (got !== model[k]) begin bad = bad + 1; $display("word %0d: %h, expected %h", k, got, model[k]); end
            end
        end
        write(32'h10030044, 32'hCAFE1234, 4'hF); read(32'h10030044, got); if (got !== 32'hCAFE1234) begin bad = bad + 1; $display("mailbox %h", got); end
        read(32'h10030008, got); if (got !== 32'h5A) begin bad = bad + 1; $display("switches %h", got); end
        write(32'h20000000, 1, 4'hF); read(32'h20000000, got); if (got !== 0) begin bad = bad + 1; $display("unmapped %h", got); end
        stop = 1;
        $display("tb_bus: %s (%0d CPU accesses, %0d burst groups)", bad ? "FAILED" : "PASSED", i, bursts); $finish;
    end
    initial #40000000 begin $display("tb_bus: FAILED (timeout)"); $finish; end
endmodule
