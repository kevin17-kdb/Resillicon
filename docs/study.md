# Selective protection of a five-stage RV32I core

## Research question

How many injected cases can a processor complete or contain within a cell area, timing and power budget? We compared six implementations of the same in-order core. Under the tested injections, full protection produced 247 correct completions and 72 controlled stops at 2.32 times the baseline cell area. Dual execution alone cost about 7.5% extra area and handled 191 cases including masked cases. These are deterministic experiments. The class frequencies do not represent field failure probabilities.

## Architecture

Fetch accepts a 39-bit extended Hamming word. Six power-of-two positions hold parity and bit 39 supplies overall parity. The decoder uses syndrome and parity to correct a single error or flag a double error. The raw path strips parity with no correction. Decode captures instruction, PC, ECC status and a 16-bit tag. Execute checks the tag against instruction fields, reads the voted registers and evaluates two instances of the same arithmetic design. The tag covers bit 30, opcode, funct3 and destination bits. Both the ALU comparison and tag have shared inputs and can miss common-mode faults. The netlist may share tag storage. This is a check on selected control fields, not a complete independent decoder.

The front end stalls on pending register writers in execute or memory. Conservative checks can stall on immediate fields. Taken control flow flushes younger stages. On a mismatch the controller holds the instruction and injects a bubble into memory while older work drains. The third mismatch stops issue. Memory writes require a valid accepted store. Writeback updates all register banks. A bitwise majority drives reads and refreshes the banks every cycle. A one-lane upset is repaired on the next edge. No checkpoint rollback or arbitrary fault isolation is implemented.

Trap entry saves mepc, mcause and mtval. A zero mtvec ends the run by convention. A nonzero direct vector dispatches a handler. MRET returns to mepc. The implementation omits interrupts, full privileged state and virtual memory. FENCE acts as an ordering no-op with this in-order, zero-wait Harvard interface. There is no independent ISA certification, malicious fault-resistance claim or side-channel evaluation.

## Method and results

Twenty directed programs and twelve seeded programs run on each design. The latter use random register ALU, immediate and aligned load/store instructions. Each run compares all 32 voted registers, 64 RAM words, ordered stores including addresses and byte enables, retirement PC sequence, trap count and final trap CSRs. All 192 matched. Tests share a custom workload generator and independent Python decoder. Final state and traffic checks can miss transient internal errors.

| H | Design | Cells | Area µm² | Slack ns | mW | Correct completion | Correct or contained |
|---|---|---:|---:|---:|---:|---:|---:|
| 0 | Baseline | 10701 | 18376.61 | +1.72 | 3.50 | 62 | 62 |
| 1 | Dual ALU | 11979 | 19747.84 | +3.22 | 3.97 | 158 | 191 |
| 3 | Add control | 12149 | 19901.59 | −0.67 | 4.02 | 174 | 207 |
| 7 | Add ECC | 12057 | 19873.92 | −0.41 | 4.06 | 204 | 276 |
| 8 | TMR only | 24921 | 41308.20 | +2.93 | 6.75 | 73 | 73 |
| 15 | All four | 26096 | 42675.44 | +2.31 | 7.18 | 247 | 319 |

Per design, seven classes each cover 32 bits. These are ADD pulse, persistent ADD, force-low, force-high, combined, store-address pulse and register corruption. The forced values last for one attempt. Other cases cover 16 control bits, 39 single instruction errors, 39 neighboring double errors including wraparound and one persistent store fault. Combined cases flip one register lane, one instruction code bit, a control bit and an ALU output bit in the same run. Events need not coincide in one clock. All runs use the checksum program. Register injections affect lane zero only without TMR, so other lane selections can be inactive. Data RAM aliases high addresses, but store comparisons include the complete address.

Of 319 full-design cases, 215 matched after a detected event, 32 were unchanged with no alarm, 33 halted at the correct prefix and 39 delivered the precise instruction fault. A matching prefix includes older committed state and excludes the faulting operation. The optimizer first maximizes these four outcomes together, then correct completions, then minimizes area, maximizes slack and minimizes power. Counting unchanged cases rewards masking and inactive sites. Use per-family rows for decisions that depend on exposure. No statistical extrapolation is justified. H7 handles more cases than H1 but misses timing. At 20000 µm², 5 mW and nonnegative slack, H1 wins. With a 45000 µm² and 8 mW budget H15 wins.

## Evidence boundaries

Yosys and ABC mapped a core with external memory buses, monitor and injection hooks using Nangate45 typical. H0 folds its unused retry guard before synthesis. The common ALU instances retain separate hierarchy in the protected netlists. OpenSTA uses a 10 ns clock, 0.2 ns I/O delays, ideal wires and default activity estimates. Reported power is vectorless. Small nonmonotonic area changes can arise from optimization and mapping. Neither absolute power nor relative timing predicts routed silicon.

The formal miter quantifies over all data, all in-range single and distinct double positions and all combinational retry inputs. A failed comparison cannot receive the policy's accept output. For counts zero and one it produces replay, for two or greater it stops. Processor-wide bounded progress and side-effect suppression are simulation checks. The next experiments should add randomized multi-cycle bus latency, RVFI comparison, temporal assertions, post-synthesis fault campaigns and routed activity-based PPA.
