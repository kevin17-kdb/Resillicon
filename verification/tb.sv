module tb;
 parameter H=15;
 reg clk=0,reset=1;
 reg [31:0] rom[0:255],mem[0:63];
 wire [31:0] pc,addr,wd,ep,cause,val,rpc;
 wire [3:0] be;
 wire [5:0] ev;
 wire halted,retire;
 integer cycle,i,k,alarms,repairs,corrected,traps,retries,retired,stores;
 integer site,mode,lane,wave,trace;
 reg [31:0] mask,rf;
 reg [15:0] ctl;
 reg [38:0] corruption;
 wire [38:0] word;
 encode enc(rom[pc[9:2]],word);
 wire hit=dut.xv&&dut.xp==site;
 wire active=hit&&(mode==1||dut.tries==0);
 wire [31:0] injection=active?mask:0;
 core #(.H(H)) dut(clk,reset,word^((pc==site)?corruption:39'b0),mem[addr[7:2]],
 pc,addr,wd,be,mode<2?injection:0,mode==2?injection:0,mode==3?injection:0,
 (dut.write&&dut.wr==1)?rf:0,lane[1:0],5'd1,active?ctl:16'b0,
 halted,ev,ep,cause,val,retire,rpc);
 always #5 clk=!clk;
 always @(posedge clk) if(!reset) begin
  if(|be) begin
   stores=stores+1;
   $display("S %08h %h %08h",addr,be,wd);
   for(k=0;k<4;k=k+1) if(be[k]) mem[addr[7:2]][8*k+:8]<=wd[8*k+:8];
  end
  if(retire) begin retired=retired+1; $display("R %08h",rpc); end
  if(|ev[1:0]) alarms=alarms+1;
  if(ev[4]) repairs=repairs+1;
  if(ev[2]&&dut.tries==0) corrected=corrected+1;
  if(ev[5]) traps=traps+1;
  if(dut.xv&&dut.replay) retries=retries+1;
  if(trace) $display("T %d %h %h %h %h %h %b %b %b %b %h %d",cycle,pc,dut.dp,dut.xp,dut.mp,rpc,dut.dv,dut.xv,dut.mv,retire,ev,dut.tries);
 end
 initial begin
  if(!$value$plusargs("site=%d",site)) site=8;
  if(!$value$plusargs("mode=%d",mode)) mode=0;
  if(!$value$plusargs("mask=%h",mask)) mask=0;
  if(!$value$plusargs("rf=%h",rf)) rf=0;
  if(!$value$plusargs("lane=%d",lane)) lane=0;
  if(!$value$plusargs("ctl=%h",ctl)) ctl=0;
  if(!$value$plusargs("ecc=%h",corruption)) corruption=0;
  trace=$test$plusargs("trace");
  if($test$plusargs("wave")) begin $dumpfile("build/core.vcd");$dumpvars(0,tb);end
  $readmemh("build/program.hex",rom);
  for(i=0;i<64;i=i+1) mem[i]=0;
  cycle=0;alarms=0;repairs=0;corrected=0;traps=0;retries=0;retired=0;stores=0;
  repeat(2) @(negedge clk);reset=0;
  while((!halted||dut.mv||dut.wv)&&cycle<1000) begin @(negedge clk);cycle=cycle+1;end
  $display("M %d %d %d %d %d %d %d %d %d %d %d",cycle,alarms,retries,repairs,corrected,traps,retired,stores,ep,cause,val);
  for(i=0;i<32;i=i+1) $display("X %h",dut.voted[i]);
  for(i=0;i<64;i=i+1) $display("D %h",mem[i]);
  $finish;
 end
endmodule
