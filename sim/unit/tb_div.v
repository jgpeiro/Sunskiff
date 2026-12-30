/* tb_div - gpu_div against Verilog division, random and corner values. */
`timescale 1ns/1ps
module tb_div;
    reg clk = 0, rst_n = 0, start = 0;
    always #5 clk = !clk;
    reg [41:0] num; reg [27:0] den; wire busy; wire [16:0] q;
    gpu_div #(.NW(42), .DW(28), .QW(17)) dut (.clk(clk), .rst_n(rst_n), .start(start), .num(num), .den(den), .busy(busy), .quot(q));
    integer i, bad = 0; reg [41:0] e;
    initial begin
        repeat (3) @(posedge clk); rst_n = 1;
        for (i = 0; i < 4000; i = i + 1) begin
            num = {$random, $random}; den = $random;
            if (i % 4 == 1) den = den >> 14;
            if (i % 4 == 2) num = num >> 20;
            if (i == 8) den = 0;
            if (i == 9) num = 0;
            if (den == 0) e = 17'h1FFFF; else begin e = num / den; if (e > 17'h1FFFF) e = 17'h1FFFF; end
            @(negedge clk) start = 1; @(negedge clk) start = 0;
            while (busy) @(negedge clk);
            if (q !== e[16:0]) begin bad = bad + 1; $display("%0d / %0d = %0d, expected %0d", num, den, q, e); end
        end
        $display("tb_div: %s (%0d cases)", bad ? "FAILED" : "PASSED", i); $finish;
    end
endmodule
