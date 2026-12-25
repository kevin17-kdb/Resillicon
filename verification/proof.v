module proof(input [31:0] data,input [5:0] bitno,other,input [1:0] n,input err,output ok);
 wire [38:0] c;
 encode encoder(data,c);
 wire [31:0] out,raw,d2,r2;
 wire single,fatal,s2,f2;
 wire [38:0] e=39'b1<<bitno;
 decode d(c^e,out,raw,single,fatal);
 decode dd(c^e^(39'b1<<other),d2,r2,s2,f2);
 wire commit,retry,halt;
 policy p(err,n,commit,retry,halt);
 assign ok=(!err?commit&&!retry&&!halt:
              !commit&&(n<2?retry&&!halt:halt&&!retry))
          && (bitno>=39 || (single&&!fatal&&out==data))
          && (bitno>=39 || other>=39 || other==bitno || (f2&&!s2));
endmodule
