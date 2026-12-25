# ReSilicon · fault-tolerant RV32I research core

Open **ReSilicon.html** locally. No server, board or account is required. The dashboard replays actual Icarus traces. Use the command line for fresh experiments. This is a new implementation based on the supplied roadmap. None of its measurements come from the historical stages.

## Five-minute demo on Windows with Ubuntu WSL or on Linux

Extract the ZIP. In a terminal inside the extracted ReSilicon directory, run the following. Tested with Icarus 12, Python 3.12 and GNU Make. On Windows, opening the extracted folder in Explorer and entering `wsl` in its address bar starts an installed WSL shell there.

```sh
sudo apt update
sudo apt install make python3 python3-venv iverilog
make check
make demo FAULT=""
make demo
make demo FAULT="+mask=1 +mode=1"
make demo FAULT="+mask=1 +mode=1 +site=12"
make verify
```

The M row lists cycles, mismatches, retries, register scrubs, corrected instructions, traps, retired instructions, stores, mepc, mcause and mtval in that order. T rows are cycle, IF/ID/EX/MEM/WB PCs, four valid bits for ID through WB, event mask and retry count. Ignore invalid PCs. R is retired PC. S is byte address, byte enables and shifted bus data. X and D are final registers and memory in index order. The clean program ends via EBREAK with cause 3, seven retirements and two stores. The protected pulse takes 20 cycles vs 19 clean. A persistent ADD fault gives three alarms, two retries and zero stores. The last demo targets the store address instead. Open build/core.vcd in GTKWave after any demo, or inspect results/demo.vcd for the supplied pulse.

The checksum program sets x1=5 and x2=7, adds them, stores 12, reloads it, subtracts 2 and stores 10. The chosen bit flips 12 into 13. At cycle 6 the checker blocks it. At cycle 7 the instruction succeeds. Compare Pulse with Persistent in the dashboard, then change the optimizer area ceiling to 20000. For slides open docs/talk.html.

## Experiments and layout

- rtl/core.v contains the pipeline, operand interlocks, CSR path, register voting, fault events and replay. rtl/protection.v contains both ECC directions, ALU and retry policy.
- verification/tb.sv models 256 instruction words and 64 data words. Test-only byte addresses wrap at 1024 and 256 respectively. Instructions are encoded before simulated corruption. No memory macros are included in mapping.
- verification/programs.py defines the benchmark and tests. Add a named program ending in EBREAK to programs() for regression. verification/model.py is a separate instruction interpreter. verification/run.py generates stimulus and compares results. Keep Python assertions enabled. Run one build at a time as the program file is shared.
- The default site is byte PC 8. Masks are hexadecimal. Try `make demo FAULT="+ecc=3"`, `+ctl=1`, or `+rf=10 +lane=2`. Mode 0 XORs on the first attempt, 1 on every attempt, 2 forces selected bits low on the first attempt and 3 forces high. RF injection flips the selected x1 replica at writeback. ECC corruption is applied on fetch at the selected address. The waveform shows all ports.
- results/isa.csv and rows.csv contain per-run observations. results/sim.json includes traces for the first bit of each fault family. results/ppa.csv gives the optimizer inputs and Pareto membership. Run `python3 report.py --area 20000 --slack 0 --power 5` to print a constrained selection. The HTML opens with the default budgets. Edit dashboard.html.in and run `make report` to regenerate it.
- docs/stages.md maps the roadmap to files and checks. docs/study.md describes methods, measurements and limitations. SHA256SUMS verifies the delivered snapshot before regeneration.

## Formal and synthesis

Tested with Yosys 0.52 including ABC, OpenSTA 2.0.17 (sta), and dd 0.6.0 with CUDD on Linux x86-64. Tool versions can change mapping and report formats. The supplied area parser expects Yosys 0.52 statistics.

```sh
sudo apt install yosys opensta curl
python3 -m venv .venv
. .venv/bin/activate
pip install dd==0.6.0
make formal
curl -fL https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD-flow-scripts/master/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib -o Nangate.lib
sha256sum -c results/library.sha256
export LIB="$PWD/Nangate.lib"
make map
```

Use a path without spaces for mapping. Check the Liberty digest before rerunning. The external library is not bundled. The mapping job uses four workers. The mapped netlists are regenerated in build/ and the six area and timing reports in results/. If only verification changes, make verify reuses the supplied PPA results. Rerun mapping after any RTL changes. The formal job flattens verification/proof.v and the real encoder, decoder and policy to primitive logic, then reduces their combined property to a constant via binary decision diagrams.

## Optional physical implementation

physical/config.mk and core.sdc are an **untested starting configuration** for OpenROAD-flow-scripts. In a separately configured ORFS environment run `make route FLOW_HOME=/absolute/path/to/OpenROAD-flow-scripts/flow`. Check hierarchy preservation, pin feasibility, utilization, clocks, routing violations, extraction, setup and hold before reporting layout results. This release has no routed layout, GDS, DRC/LVS or signoff. Do not treat fault injection pins as production interfaces. Redundant paths need preservation constraints and a new netlist audit if the pins are tied off.
