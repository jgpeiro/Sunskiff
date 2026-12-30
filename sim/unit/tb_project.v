/* tb_project - gpu_project against 64-bit integer arithmetic. */
`timescale 1ns/1ps
module tb_project;
    reg clk = 0, rst_n = 0, start = 0;
    always #5 clk = !clk;
    reg signed [27:0] x, y, z; wire done; wire signed [15:0] sx, sy; wire [23:0] zi;
    gpu_project dut (.clk(clk), .rst_n(rst_n), .start(start), .x(x), .y(y), .z(z), .done(done), .sx(sx), .sy(sy), .zi(zi));
    integer i, bad = 0; reg signed [63:0] ex, ey, ez, lx, ly, lz;
    initial begin
        repeat (3) @(posedge clk); rst_n = 1;
        for (i = 0; i < 3000; i = i + 1) begin
            z = 2048 + ({$random} % (1 << (12 + i % 13)));
            x = $signed({$random} % (2 * z)) - z; y = $signed({$random} % (2 * z)) - z;
            if (i % 3 == 0) x = x * 2;
            lx = x; ly = y; lz = z;
            ex = 10240 + lx * 10240 / lz; ey = 7680 - ly * 10240 / lz; ez = 64'h4_0000_0000 / lz;
            @(negedge clk) start = 1; @(negedge clk) start = 0;
            while (!done) @(negedge clk);
            if (sx !== ex[15:0] || sy !== ey[15:0] || zi !== ez[23:0]) begin bad = bad + 1; $display("%0d %0d %0d -> %0d %0d %0d, expected %0d %0d %0d", x, y, z, sx, sy, zi, ex, ey, ez); end
        end
        $display("tb_project: %s (%0d points)", bad ? "FAILED" : "PASSED", i); $finish;
    end
endmodule
