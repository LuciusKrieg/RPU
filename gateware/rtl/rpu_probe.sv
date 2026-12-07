// Task 002 feasibility model. Single DSP clock; NOT an AD936x pad interface.
// SC16: I[15:0], Q[31:16]. Arithmetic wraps; production saturation is future work.
module rpu_probe(
 input wire clk, input wire resetn,
 input wire [31:0] rf_data, input wire rf_valid,
 input wire [31:0] phase_step, input wire [5:0] decim_minus_one,
 input wire [3:0] route, input wire [31:0] threshold,
 input wire coeff_we, input wire [3:0] coeff_index, input wire signed [15:0] coeff_data,
 output wire [31:0] m_axis_tdata, output wire m_axis_tvalid,
 input wire m_axis_tready, output wire m_axis_tlast,
 output reg [63:0] sample_time, output reg [31:0] dropped,
 output reg [31:0] event_count
);
 // Live radio cannot stall: account for every source sample and drop newest on overflow.
 reg [63:0] fifo[0:1023]; reg [31:0] phase; reg [9:0] wp,rp; reg [10:0] count;
 wire pop=(count!=0) && stage_ready;
 wire push=rf_valid && ((count<1024)||pop);
 wire [31:0] head=fifo[rp][31:0];
 always @(posedge clk) begin
  if(!resetn) begin wp<=0;rp<=0;count<=0;sample_time<=0;dropped<=0;phase<=0;end
  else begin
   if(rf_valid) begin sample_time<=sample_time+1;phase<=phase+phase_step;end
   if(rf_valid && !push) dropped<=dropped+1;
   if(push) begin fifo[wp]<={phase,rf_data};wp<=wp+1;end
   if(pop) rp<=rp+1;
   case({push,pop}) 2'b10:count<=count+1;2'b01:count<=count-1;default:count<=count;endcase
  end
 end
 wire signed [15:0] cs,sn;
 rpu_sincos lut(.address(fifo[rp][63:56]),.cosine(cs),.sine(sn));
 wire signed [15:0] ii=head[15:0], qq=head[31:16];
 wire signed [32:0] mi=$signed(ii)*$signed(cs)-$signed(qq)*$signed(sn);
 wire signed [32:0] mq=$signed(ii)*$signed(sn)+$signed(qq)*$signed(cs);
 // CIC, three integrators and three combs; 40-bit modulo accumulators, R <= 64.
 reg signed [39:0] i1,i2,i3,q1,q2,q3,di1,di2,di3,dq1,dq2,dq3;
 wire signed [39:0] ni1=i1+$signed(mi>>>15), nq1=q1+$signed(mq>>>15);
 wire signed [39:0] ni2=i2+ni1,nq2=q2+nq1,ni3=i3+ni2,nq3=q3+nq2;
 wire signed [39:0] ci1=ni3-di1,cq1=nq3-dq1,ci2=ci1-di2,cq2=cq1-dq2,ci3=ci2-di3,cq3=cq2-dq3;
 reg [5:0] dec_count;reg [31:0] dec_data;reg dec_valid;
 wire dec_ready=!fir_valid||m_axis_tready;
 wire stage_ready=!dec_valid||dec_ready;
 always @(posedge clk) begin
  if(!resetn) begin
   dec_count<=0;dec_valid<=0;dec_data<=0;
   i1<=0;i2<=0;i3<=0;q1<=0;q2<=0;q3<=0;di1<=0;di2<=0;di3<=0;dq1<=0;dq2<=0;dq3<=0;
  end else begin
   if(dec_ready) dec_valid<=0;
   if(pop) begin
    i1<=ni1;i2<=ni2;i3<=ni3;q1<=nq1;q2<=nq2;q3<=nq3;
    if(route[0] || dec_count==decim_minus_one) begin
     dec_count<=0;dec_valid<=1;
     dec_data<=route[0]?head:{cq3[15:0],ci3[15:0]};
     di1<=ni3;di2<=ci1;di3<=ci2;dq1<=nq3;dq2<=cq1;dq3<=cq2;
    end else dec_count<=dec_count+1;
   end
  end
 end
 // 16-tap complex FIR, shared real coefficients, 32 multipliers. Runtime coefficient writes.
 reg signed [15:0] hi[0:14],hq[0:14],coef[0:15];
 reg signed [39:0] ai,aq;integer j;
 always @* begin
  ai=$signed(dec_data[15:0])*$signed(coef[0]);
  aq=$signed(dec_data[31:16])*$signed(coef[0]);
  for(integer k=1;k<16;k=k+1) begin ai=ai+hi[k-1]*coef[k];aq=aq+hq[k-1]*coef[k];end
 end
 reg [31:0] fir_data;reg fir_valid;reg [9:0] frame;
 assign m_axis_tdata=fir_data;
 assign m_axis_tvalid=fir_valid;
 assign m_axis_tlast=(frame==1023);
 wire signed [15:0] fi=fir_data[15:0],fq=fir_data[31:16];
 wire [31:0] energy=$signed(fi)*$signed(fi)+$signed(fq)*$signed(fq);
 always @(posedge clk) begin
  if(!resetn) begin
   fir_valid<=0;fir_data<=0;frame<=0;event_count<=0;
   for(j=0;j<15;j=j+1) begin hi[j]<=0;hq[j]<=0;end
   for(j=0;j<16;j=j+1) coef[j]<=(j==0)?16'sh7fff:0;
  end else begin
   if(coeff_we) coef[coeff_index]<=coeff_data;
   if(fir_valid&&m_axis_tready) begin frame<=frame+1;if(energy>threshold) event_count<=event_count+1;end
   if(dec_ready) begin
    fir_valid<=dec_valid;
    if(dec_valid) begin
     fir_data<=route[1]?dec_data:{aq[30:15],ai[30:15]};
     hi[0]<=dec_data[15:0];hq[0]<=dec_data[31:16];
     for(j=1;j<15;j=j+1) begin hi[j]<=hi[j-1];hq[j]<=hq[j-1];end
    end
   end
  end
 end
endmodule
