/*
 * axil_interconnect - one AXI4-Lite master to N slaves.
 *
 * A slave is selected when (address & MASK) == BASE. The master has at most one
 * access in flight (PicoRV32), so responses can simply be merged. Accesses to
 * unmapped addresses are answered with zero by the interconnect itself.
 */
`default_nettype none
module axil_interconnect #(
    parameter N = 5,
    parameter [32*N-1:0] BASE = 0,
    parameter [32*N-1:0] MASK = 0
) (
    input  wire            clk,
    input  wire            rst_n,
    // master side
    input  wire            m_awvalid, output wire m_awready, input wire [31:0] m_awaddr,
    input  wire            m_wvalid,  output wire m_wready,  input wire [31:0] m_wdata, input wire [3:0] m_wstrb,
    output wire            m_bvalid,  input  wire m_bready,
    input  wire            m_arvalid, output wire m_arready, input wire [31:0] m_araddr,
    output wire            m_rvalid,  input  wire m_rready,  output reg  [31:0] m_rdata,
    // slave side, address and data are shared
    output wire [31:0]     s_awaddr, s_wdata, s_araddr,
    output wire [3:0]      s_wstrb,
    output wire [N-1:0]    s_awvalid, s_wvalid, s_bready, s_arvalid, s_rready,
    input  wire [N-1:0]    s_awready, s_wready, s_bvalid, s_arready, s_rvalid,
    input  wire [32*N-1:0] s_rdata
);
    wire [N-1:0] wsel, rsel;
    genvar g;
    generate for (g = 0; g < N; g = g + 1) begin : dec
        assign wsel[g] = (m_awaddr & MASK[32*g +: 32]) == BASE[32*g +: 32];
        assign rsel[g] = (m_araddr & MASK[32*g +: 32]) == BASE[32*g +: 32];
    end endgenerate

    assign s_awaddr = m_awaddr;
    assign s_araddr = m_araddr;
    assign s_wdata  = m_wdata;
    assign s_wstrb  = m_wstrb;
    // address and data travel together, so the address also steers the data
    wire both = m_awvalid && m_wvalid;
    assign s_awvalid = wsel & {N{both}};
    assign s_wvalid  = wsel & {N{both}};
    assign s_arvalid = rsel & {N{m_arvalid}};
    assign s_bready  = {N{m_bready}};
    assign s_rready  = {N{m_rready}};

    reg  none_b, none_r;                            // answers for unmapped addresses
    wire wmiss = both && wsel == 0 && !none_b, rmiss = m_arvalid && rsel == 0 && !none_r;
    assign m_awready = |(s_awready & wsel) | wmiss;
    assign m_wready  = |(s_wready & wsel) | wmiss;
    assign m_bvalid  = |s_bvalid | none_b;
    assign m_arready = |(s_arready & rsel) | rmiss;
    assign m_rvalid  = |s_rvalid | none_r;

    integer k;
    always @* begin
        m_rdata = 32'd0;
        for (k = 0; k < N; k = k + 1) if (s_rvalid[k]) m_rdata = m_rdata | s_rdata[32*k +: 32];
    end
    always @(posedge clk) begin
        none_b <= rst_n && (wmiss || (none_b && !m_bready));
        none_r <= rst_n && (rmiss || (none_r && !m_rready));
    end
endmodule
`default_nettype wire
