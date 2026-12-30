/*
 * axi_ram - simulation model of the external memory (AXI4, 64-bit).
 *
 * Reads and writes share one data bus, as in a real DDR interface. Every burst
 * costs LATENCY clocks before its first beat. On the FPGA this block is replaced
 * by the vendor's memory controller.
 */
`default_nettype none
module axi_ram #(
    parameter AW      = 20,                         // 2^AW words of 64 bits
    parameter LATENCY = 14,
    parameter INIT    = ""
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        arvalid, output wire arready, input wire [31:0] araddr, input wire [7:0] arlen,
    output wire        rvalid,  input  wire rready,  output wire [63:0] rdata, output wire rlast,
    input  wire        awvalid, output wire awready, input wire [31:0] awaddr, input wire [7:0] awlen,
    input  wire        wvalid,  output wire wready,  input wire [63:0] wdata, input wire [7:0] wstrb, input wire wlast,
    output reg         bvalid,  input  wire bready
);
    reg [63:0] mem [0:(1<<AW)-1] /*verilator public_flat_rw*/;
    initial if (INIT != "") $readmemh(INIT, mem);

    localparam IDLE = 2'd0, WAIT = 2'd1, READ = 2'd2, WRITE = 2'd3;
    reg [1:0]    st;
    reg          is_read, turn;                     // turn: fairness between directions
    reg [AW-1:0] a;
    reg [7:0]    left;
    reg [5:0]    cnt;
    wire         pick_r = arvalid && (!awvalid || turn);

    assign arready = st == IDLE && pick_r;
    assign awready = st == IDLE && !pick_r && awvalid && !bvalid;
    assign rvalid  = st == READ;
    assign rdata   = mem[a];
    assign rlast   = left == 8'd0;
    assign wready  = st == WRITE;

    integer k;
    always @(posedge clk) begin
        if (bvalid && bready) bvalid <= 1'b0;
        if (!rst_n) begin st <= IDLE; bvalid <= 1'b0; turn <= 1'b1; end
        else case (st)
            IDLE: if (arready || awready) begin
                is_read <= pick_r; turn <= !pick_r;
                a    <= pick_r ? araddr[AW+2:3] : awaddr[AW+2:3];
                left <= pick_r ? arlen : awlen;
                cnt  <= LATENCY[5:0]; st <= WAIT;
            end
            WAIT: begin cnt <= cnt - 6'd1; if (cnt <= 6'd1) st <= is_read ? READ : WRITE; end
            READ: if (rready) begin a <= a + 1'b1; left <= left - 8'd1; if (rlast) st <= IDLE; end
            WRITE: if (wvalid) begin
                for (k = 0; k < 8; k = k + 1) if (wstrb[k]) mem[a][8*k +: 8] <= wdata[8*k +: 8];
                a <= a + 1'b1; left <= left - 8'd1;
                if (wlast) begin st <= IDLE; bvalid <= 1'b1; end
            end
        endcase
    end
endmodule
`default_nettype wire
