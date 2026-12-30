/*
 * gpu_div - unsigned sequential divider, one quotient bit per clock.
 *
 * quot = num / den, saturated to all ones when it does not fit in QW bits (or
 * den = 0). Takes QW clocks after start; busy is high meanwhile.
 */
`default_nettype none
module gpu_div #(
    parameter NW = 42,                  // numerator bits
    parameter DW = 28,                  // denominator bits
    parameter QW = 17                   // quotient bits
) (
    input  wire          clk,
    input  wire          rst_n,
    input  wire          start,
    input  wire [NW-1:0] num,
    input  wire [DW-1:0] den,
    output reg           busy,
    output wire [QW-1:0] quot
);
    localparam HW = (NW - QW > DW) ? NW - QW : DW;     // remainder bits

    reg  [HW-1:0] rem;
    reg  [HW-1:0] d;
    reg  [QW-1:0] q;                                   // numerator bits out, quotient bits in
    reg  [5:0]    left;
    reg           sat;

    wire [HW:0]   part = {rem, q[QW-1]};
    wire [HW:0]   diff = part - {1'b0, d};
    wire          fits = !diff[HW];                    // part >= d (rem < d holds)
    wire [HW-1:0] high = {{(HW-NW+QW){1'b0}}, num[NW-1:QW]};
    wire [HW-1:0] wden = {{(HW-DW){1'b0}}, den};

    assign quot = sat ? {QW{1'b1}} : q;

    always @(posedge clk) begin
        if (!rst_n) busy <= 1'b0;
        else if (start) begin
            busy <= 1'b1;
            left <= QW[5:0];
        end else if (busy) begin
            left <= left - 6'd1;
            if (left == 6'd1) busy <= 1'b0;
        end
        if (start) begin
            rem <= high;
            d   <= wden;
            q   <= num[QW-1:0];
            sat <= high >= wden;
        end else if (busy) begin
            rem <= fits ? diff[HW-1:0] : part[HW-1:0];
            q   <= {q[QW-2:0], fits};
        end
    end
endmodule
`default_nettype wire
