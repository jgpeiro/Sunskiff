/*
 * axi_arbiter - shares one AXI4 memory port between NR readers and NW writers.
 *
 * Fixed priority, port 0 first (the video output must never starve). A grant
 * lasts for one burst: until the last read beat or the write response.
 */
`default_nettype none
module axi_arbiter #(
    parameter NR = 3, parameter NW = 2
) (
    input  wire             clk,
    input  wire             rst_n,
    // readers
    input  wire [NR-1:0]    r_arvalid, output wire [NR-1:0] r_arready, input wire [32*NR-1:0] r_araddr, input wire [8*NR-1:0] r_arlen,
    output wire [NR-1:0]    r_rvalid,  input  wire [NR-1:0] r_rready,
    // writers
    input  wire [NW-1:0]    w_awvalid, output wire [NW-1:0] w_awready, input wire [32*NW-1:0] w_awaddr, input wire [8*NW-1:0] w_awlen,
    input  wire [NW-1:0]    w_wvalid,  output wire [NW-1:0] w_wready,  input wire [64*NW-1:0] w_wdata, input wire [8*NW-1:0] w_wstrb, input wire [NW-1:0] w_wlast,
    output wire [NW-1:0]    w_bvalid,
    // memory (read data and last go to all readers directly)
    output wire             m_arvalid, input wire m_arready, output reg [31:0] m_araddr, output reg [7:0] m_arlen,
    input  wire             m_rvalid,  output wire m_rready, input wire m_rlast,
    output wire             m_awvalid, input wire m_awready, output reg [31:0] m_awaddr, output reg [7:0] m_awlen,
    output wire             m_wvalid,  input wire m_wready,  output reg [63:0] m_wdata, output reg [7:0] m_wstrb, output wire m_wlast,
    input  wire             m_bvalid,  output wire m_bready
);
    // ---- read side
    reg [NR-1:0] rg;                                // one-hot grant
    reg          raddr_sent;
    wire         rfree = rg == 0;
    assign m_arvalid = |(rg & r_arvalid) && !raddr_sent;
    assign r_arready = rg & {NR{m_arready && !raddr_sent}};
    assign r_rvalid  = rg & {NR{m_rvalid}};
    assign m_rready  = |(rg & r_rready);

    // ---- write side
    reg [NW-1:0] wg;
    reg          waddr_sent;
    wire         wfree = wg == 0;
    assign m_awvalid = |(wg & w_awvalid) && !waddr_sent;
    assign w_awready = wg & {NW{m_awready && !waddr_sent}};
    assign m_wvalid  = |(wg & w_wvalid);
    assign m_wlast   = |(wg & w_wlast);
    assign w_wready  = wg & {NW{m_wready}};
    assign w_bvalid  = wg & {NW{m_bvalid}};
    assign m_bready  = 1'b1;

    integer k;
    always @* begin
        m_araddr = 0; m_arlen = 0; m_awaddr = 0; m_awlen = 0; m_wdata = 0; m_wstrb = 0;
        for (k = 0; k < NR; k = k + 1) if (rg[k]) begin m_araddr = r_araddr[32*k +: 32]; m_arlen = r_arlen[8*k +: 8]; end
        for (k = 0; k < NW; k = k + 1) if (wg[k]) begin
            m_awaddr = w_awaddr[32*k +: 32]; m_awlen = w_awlen[8*k +: 8];
            m_wdata  = w_wdata[64*k +: 64];  m_wstrb = w_wstrb[8*k +: 8];
        end
    end

    always @(posedge clk) begin
        if (!rst_n) begin rg <= 0; wg <= 0; raddr_sent <= 1'b0; waddr_sent <= 1'b0; end
        else begin
            if (rfree) begin
                rg <= r_arvalid & (~r_arvalid + 1'b1);          // lowest set bit
                raddr_sent <= 1'b0;
            end else begin
                if (m_arvalid && m_arready) raddr_sent <= 1'b1;
                if (m_rvalid && m_rready && m_rlast) rg <= 0;
            end
            if (wfree) begin
                wg <= w_awvalid & (~w_awvalid + 1'b1);
                waddr_sent <= 1'b0;
            end else begin
                if (m_awvalid && m_awready) waddr_sent <= 1'b1;
                if (m_bvalid) wg <= 0;
            end
        end
    end
endmodule
`default_nettype wire
