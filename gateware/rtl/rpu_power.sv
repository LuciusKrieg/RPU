// FFT output power + threshold event counter. Same clock, elastic one-word register.
module rpu_power(input wire clk,resetn,
 input wire [31:0] s_axis_tdata,input wire s_axis_tvalid,s_axis_tlast,
 output wire s_axis_tready,
 output reg [31:0] m_axis_tdata,output reg m_axis_tvalid,m_axis_tlast,
 input wire m_axis_tready,input wire [31:0] threshold,output reg [31:0] events);
 wire signed [15:0] i=s_axis_tdata[15:0],q=s_axis_tdata[31:16];
 wire [31:0] p=$signed(i)*$signed(i)+$signed(q)*$signed(q);
 assign s_axis_tready=!m_axis_tvalid||m_axis_tready;
 always @(posedge clk) begin
  if(!resetn) begin m_axis_tvalid<=0;m_axis_tdata<=0;m_axis_tlast<=0;events<=0;end
  else if(s_axis_tready) begin
   m_axis_tvalid<=s_axis_tvalid;
   if(s_axis_tvalid) begin m_axis_tdata<=p;m_axis_tlast<=s_axis_tlast;if(p>threshold)events<=events+1;end
  end
 end
endmodule
