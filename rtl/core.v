// Synchronous reset. Harvard buses are combinational reads, rising-edge stores.
// H bits: 0 dual execution, 1 control, 2 instruction ECC, 3 register TMR.
module core #(parameter H=15)(
 input clk,reset,input [38:0] instruction, input [31:0] rdata,
 output reg [31:0] pc,output [31:0] address,wdata, output [3:0] strobes,
 input [31:0] flip,force0,force1,rf_flip,input [1:0] lane,input [4:0] rf_index,input [15:0] ctrl_flip,
 output reg halted,output [5:0] events,output reg [31:0] mepc,mcause,mtval,
 output retire, output [31:0] retired_pc);
 wire [31:0] corrected,raw;
 wire one,two;
 decode ecc(instruction,corrected,raw,one,two);
 wire [31:0] fetched=(H&4)?corrected:raw;
 reg dv,xv,mv,wv,de,xe,ds,xs;
 reg [31:0] di,xi,dp,xp,mp,wp,mval,mdata,wval;
 reg [4:0] mr,wr;
 reg [2:0] mf;
 reg ml,ms,mwe,wwe;
 reg [1:0] tries;
 reg [31:0] mtvec;
 reg [15:0] tag;
 function [15:0] control(input [31:0] ins);
  control={ins[30],ins[6:0],ins[14:12],ins[11:7]};
 endfunction
 wire [15:0] ctrl=tag^ctrl_flip;
 wire [6:0] op=ctrl[14:8];
 wire [2:0] f=ctrl[7:5];
 wire [4:0] rd=ctrl[4:0],ra=xi[19:15],rb=xi[24:20];
 wire [6:0] hi=xi[31:25];
 wire imm=op==19, load=op==3, store=op==35, arith=imm||op==51;
 wire [31:0] ii={{20{xi[31]}},xi[31:20]};
 wire [31:0] si={{20{xi[31]}},hi,xi[11:7]};
 wire [31:0] bi={{19{xi[31]}},xi[31],xi[7],xi[30:25],xi[11:8],1'b0};
 wire [31:0] ji={{11{xi[31]}},xi[31],xi[19:12],xi[20],xi[30:21],1'b0};
 reg [31:0] bank0[0:31],bank1[0:31],bank2[0:31];
 wire [31:0] voted[0:31];
 wire [31:0] dirty;
 assign voted[0]=0;
 assign dirty[0]=0;
 wire write=wv&&wwe&&wr!=0;
 genvar g;
 generate for(g=1;g<32;g=g+1) begin: banks
  wire [31:0] p=bank0[g],q=bank1[g],r=bank2[g];
  assign voted[g]=(H&8)?((p&q)|(q&r)|(r&p)):p;
  assign dirty[g]=(H&8)&&((p!=q)||(q!=r));
  wire [31:0] next=(write&&wr==g)?wval:voted[g];
  always @(posedge clk) begin
   bank0[g]<=reset?0:next^((lane==0&&rf_index==g)?rf_flip:0);
   bank1[g]<=reset?0:next^((lane==1&&rf_index==g)?rf_flip:0);
   bank2[g]<=reset?0:next^((lane==2&&rf_index==g)?rf_flip:0);
  end
 end endgenerate
 wire [31:0] a=voted[ra],b=voted[rb];
 wire [31:0] rhs=store?si:(load||imm)?ii:b;
 wire [3:0] fn=arith?{ctrl[15]&&(f==5||(!imm&&f==0)),f}:0;
 wire [31:0] first,second;
 alu primary(a,rhs,fn,first);
 // Distinct checker input mux for address operations.
 alu #(.CHECK(1)) checker_alu(a,load?ii:store?si:imm?ii:b,fn,second);
 wire [31:0] y=((first^flip)&~force0)|force1;
 wire badalu=(H&1)&&(arith||load||store)&&(y!=second);
 wire badcontrol=(H&2)&&(ctrl!=control(xi));
 wire accept,replay,stop;
 policy guard(badalu||badcontrol,tries,accept,replay,stop);
 reg [31:0] result,target,cause,detail,oldcsr;
 reg redirect,trap,we,csrwrite,validcsr,take;
 wire [11:0] csr=xi[31:20];
 wire [31:0] src=f[2]?{27'b0,ra}:a;
 wire [31:0] newcsr=f[1:0]==1?src:f[1:0]==2?oldcsr|src:oldcsr&~src;
 always @* begin
  validcsr=1;
  case(csr)
   'h305:oldcsr=mtvec; 'h341:oldcsr=mepc; 'h342:oldcsr=mcause; 'h343:oldcsr=mtval;
   default:begin oldcsr=0; validcsr=0; end
  endcase
  case(f)
   0:take=a==b;1:take=a!=b;4:take=$signed(a)<$signed(b);
   5:take=$signed(a)>=$signed(b);6:take=a<b;default:take=a>=b;
  endcase
  result=y; target=xp+4; redirect=0; trap=0; cause=2; detail=xi; we=1; csrwrite=0;
  case(op)
   51:trap=hi!=0 && !(hi==32&&(f==0||f==5));
   19:trap=(f==1&&hi!=0)||(f==5&&hi!=0&&hi!=32);
   55:result={xi[31:12],12'b0};
   23:result=xp+{xi[31:12],12'b0};
   111:begin result=xp+4;target=xp+ji;redirect=1;end
   103:begin result=xp+4;target=(a+ii)&~1;redirect=1;trap=f!=0;end
   99:begin we=0;redirect=take;target=xp+bi;trap=f==2||f==3;end
   3,35:begin
    we=load;
    if(f==3||f>5||(store&&f>2)) trap=1;
    else if((f[1:0]==1&&y[0])||(f==2&&|y[1:0])) begin trap=1;cause=load?4:6;detail=y;end
   end
   15:begin we=0;trap=f!=0;end
   115:begin
    if(xi==32'h30200073) begin redirect=1;target=mepc;we=0;end
    else if(xi==115||xi==32'h100073) begin trap=1;cause=xi==115?11:3;detail=0;end
    else begin trap=!validcsr||f[1:0]==0;result=oldcsr;csrwrite=f[1:0]==1||ra!=0;end
   end
   default:trap=1;
  endcase
  if(!trap&&redirect&&|target[1:0]) begin trap=1;cause=0;detail=target;end
  if(xe) begin trap=1;cause=1;detail=xp;end
 end
 // Stall on unresolved dependencies. WB writes before the next EX cycle.
 function depends(input [4:0] dest);
  depends=dest!=0&&(di[19:15]==dest||di[24:20]==dest);
 endfunction
 wire stall=dv&&((xv&&we&&depends(rd))||(mv&&mwe&&depends(mr)));
 wire [4:0] shift={mval[1:0],3'b0};
 wire [31:0] aligned=rdata>>shift;
 wire [31:0] loaded=mf[1:0]==0?{{24{!mf[2]&&aligned[7]}},aligned[7:0]}:
                        mf[1:0]==1?{{16{!mf[2]&&aligned[15]}},aligned[15:0]}:aligned;
 assign address=mval;
 assign wdata=mdata<<shift;
 assign strobes=mv&&ms?((mf==0?4'd1:mf==1?4'd3:4'd15)<<mval[1:0]):0;
 assign retire=wv;
 assign retired_pc=wp;
 assign events={xv&&accept&&trap,|dirty,xv&&xe,xv&&xs,xv&&badcontrol,xv&&badalu};
 always @(posedge clk) begin
  if(reset) begin
   pc<=0;dv<=0;xv<=0;mv<=0;wv<=0;tries<=0;halted<=0;
   mtvec<=0;mepc<=0;mcause<=0;mtval<=0;
  end else begin
   // Older instructions drain even on a younger fault.
   wv<=mv;wp<=mp;wr<=mr;wwe<=mwe;wval<=ml?loaded:mval;
   mv<=xv&&accept&&!trap;mp<=xp;mr<=rd;mwe<=we;ms<=store;ml<=load;
   mf<=f;mval<=result;mdata<=b;
   if(xv&&replay) tries<=tries+1;
   else begin
    tries<=0;
    if(xv&&(stop||trap||redirect)) begin
     dv<=0;xv<=0;
     if(stop) halted<=1;
     else if(trap) begin
      mepc<=xp;mcause<=cause;mtval<=detail;pc<=mtvec;
      if(mtvec==0) halted<=1;
     end else pc<=target;
    end else if(!halted) begin
     if(xv&&csrwrite) case(csr)
      'h305:mtvec<=newcsr&~3; 'h341:mepc<=newcsr&~3;
      'h342:mcause<=newcsr; 'h343:mtval<=newcsr;
     endcase
     xv<=dv&&!stall;
     if(!stall) begin
      xi<=di;xp<=dp;xe<=de;xs<=ds;tag<=control(di);
      dv<=1;di<=fetched;dp<=pc;de<=(H&4)&&two;ds<=(H&4)&&one;pc<=pc+4;
     end
    end
   end
  end
 end
endmodule
