import os, subprocess as sp, pathlib, concurrent.futures, json, re, hashlib

P = pathlib.Path
lib = os.environ["LIB"]


def run(h):
    base = f"build/h{h}"
    script = f"""read_verilog -sv rtl/protection.v rtl/core.v
chparam -set H {h} core
hierarchy -top core
{"flatten core/guard" if h==0 else ""}
synth -top core -noabc
dfflibmap -liberty {lib}
abc -liberty {lib}
clean
stat -liberty {lib}
write_verilog -noattr -noexpr {base}.v"""
    if not os.getenv("STA_ONLY"):
        with open(base + ".log", "w") as log:
            sp.run(["yosys", "-p", script], stdout=log, stderr=sp.STDOUT, check=True)
    data = P(base + ".log").read_text()
    area = float(re.findall(r"Chip area for (?:top )?module .*?:\s*([\d.]+)", data)[-1])
    tcl = f"""read_liberty {lib}
read_verilog {base}.v
link_design core
create_clock -period 10 [get_ports clk]
set_input_delay 0.2 -clock clk [get_ports {{reset instruction* rdata* flip* force* rf_* ctrl_flip* lane*}}]
set_output_delay 0.2 -clock clk [all_outputs]
report_checks -path_delay max
report_power
exit"""
    report = sp.run(
        ["sta", "-no_init", "-exit"],
        input=tcl,
        text=True,
        stdout=sp.PIPE,
        stderr=sp.STDOUT,
    ).stdout
    P(f"results/h{h}.sta").write_text(report.replace(lib, "Nangate.lib"))
    print(h, area, flush=True)
    assert not re.search("Error:|wrong #|invalid command|^Error", report, re.M)
    slack = float(re.findall(r"([-\d.]+)\s+slack \(", report)[-1])
    power = (
        float(re.findall(r"^Total\s+\S+\s+\S+\s+\S+\s+(\S+)", report, re.M)[-1]) * 1000
        if re.search("^Total ", report, re.M)
        else None
    )
    cells = int(re.findall(r"Number of cells:\s+(\d+)", data)[-1])
    P(f"results/h{h}.area").write_text(
        data[data.rfind("=== design hierarchy") :].split("Executing Verilog backend")[0]
    )
    assert power is not None
    return dict(h=h, area=area, slack=slack, mW=power, cells=cells)


with concurrent.futures.ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(run, [0, 1, 3, 7, 8, 15]))
P("results/ppa.json").write_text(json.dumps(rows, indent=2))
P("results/library.sha256").write_text(
    hashlib.sha256(P(lib).read_bytes()).hexdigest() + "  Nangate.lib\n"
)
