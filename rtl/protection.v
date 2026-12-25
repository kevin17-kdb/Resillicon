// Extended Hamming, positions 1..38 plus overall parity at 39.
module encode(input [31:0] d, output reg [38:0] code);
 integer i,j,k;
 always @* begin
  code=0; k=0;
  for(i=1;i<=38;i=i+1) if((i&(i-1))!=0) begin code[i-1]=d[k]; k=k+1; end
  for(j=1;j<=32;j=j*2)
   for(i=1;i<=38;i=i+1) if((i&j)!=0 && i!=j) code[j-1]=code[j-1]^code[i-1];
  code[38]=^code[37:0];
 end
endmodule

module decode(input [38:0] code, output reg [31:0] d,raw, output single, fatal);
 integer i,k;
 reg [5:0] syndrome;
 always @* begin
  syndrome=0;
  for(i=1;i<=38;i=i+1) if(code[i-1]) syndrome=syndrome^i[5:0];
  k=0; d=0; raw=0;
  for(i=1;i<=38;i=i+1) if((i&(i-1))!=0) begin
    raw[k]=code[i-1];
    d[k]=code[i-1]^((^code)&&(syndrome==i)); k=k+1;
  end
 end
 assign single=(^code)&&(syndrome<=38);
 assign fatal=(!(^code)&&syndrome!=0)||syndrome>38;
endmodule

module policy(input mismatch,input [1:0] attempts,output accept,replay,stop);
 assign accept=!mismatch;
 assign replay=mismatch && attempts<2;
 assign stop=mismatch && attempts>=2;
endmodule

module alu #(parameter CHECK=0)(input [31:0] a,b,input [3:0] op,output reg [31:0] y);
 always @* case(op)
  0:y=CHECK?b+a:a+b; 8:y=a-b; 1:y=a<<b[4:0];
  2:y=$signed(a)<$signed(b); 3:y=a<b; 4:y=a^b;
  5:y=a>>b[4:0]; 13:y=$signed(a)>>>b[4:0]; 6:y=a|b; default:y=a&b;
 endcase
endmodule
