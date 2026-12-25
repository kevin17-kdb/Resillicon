# Roadmap crosswalk

These are logical stages in one integrated rebuild. There are no historical stage snapshots. Test names refer to verification/programs.py and results/isa.csv. Fault names refer to results/rows.csv. RTL is in rtl/core.v unless otherwise indicated.

| Stage | Rebuilt scope | Evidence or remaining work |
|---|---|---|
|1|Harvard instruction and data ports|verification/tb.sv|
|2|Sequential PC and decode|checksum|
|3|Integer arithmetic|rtl/protection.v, integer|
|4|Register and instruction integration|zero, checksum|
|5|Shifts, comparisons, immediates|integer, immediate|
|6|Branches, links, upper immediates|branches, jump, upper|
|7|Load and store alignment and strobes|bytes, halves|
|8|Data path integration|checksum|
|9|Unsupported encoding traps|illegal, reserved-shift|
|10|Direct machine trap vector|return, ecall|
|11|Ordered FENCE and FENCE.TSO encoding|fence, no concurrent memory agents|
|12|Five pipeline stages|results/demo.vcd|
|13|Signed and unsigned narrow reads|bytes, halves|
|14|Precise misalignment|load-align, store-align|
|15|Instruction regression|verification/run.py|
|16|Redirects and dependency stalls|loop, jump|
|17|Unaligned jump trap|jump-align|
|18|Four CSRs and MRET|csr, return, unknown-csr|
|19|Simulation injection ports|verification/tb.sv|
|20|Dual arithmetic comparison|Pulse|
|21|Stop issue and drain older writes|Store halt|
|22|Two retries|Persistent, results/formal.txt|
|23|Latency benchmark|checksum vs Pulse|
|24|Triplicated register voting and scrub|Register|
|25|Instruction word SECDED|rtl/protection.v, SECDED, Double|
|26|16-bit control tag check|Control|
|27|Six event lines|events bits 0–5 indicate ALU, tag, single, double, scrub and trap|
|28|Multi-site corruption|Combined|
|29|Response and performance metrics|results/rows.csv|
|30|Six standard cell mappings and setup reports|results/h*.area and h*.sta|
|31|Python interpreter comparison|verification/model.py, 32 programs|
|32|Integrated regeneration|make verify, formal, map|
|33|Evidence and research note|docs/study.md, SHA256SUMS|
|34|Demo and presentation|README.md, docs/talk.html|
|35|Distribution|Source archive only, no publication|
|36|Baseline snapshot|Manifest and tool versions, no containerized rebuild|
|37|Physical implementation|ORFS configuration only, routing pending|
|38|PPA comparison|Pre-layout estimates only|
|39|Fault campaign|1914 simulations, single-workload scope|
|40|Replay and store suppression|Prefix checks, no general checkpointing|
|41|Formal checks|Combinational policy and ECC, temporal proofs pending|
|42|Selective hardening|report.py ranks six measured alternatives|
|43|Common benchmarks|Same programs per configuration|
|44|Offline dashboard|ReSilicon.html|
|45|Research package|Local paper draft and presentation, no public release or peer review|
