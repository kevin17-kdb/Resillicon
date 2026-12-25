"""Prove the flattened Yosys miter by reducing its output to a constant."""

import json, subprocess
from pathlib import Path
from dd.cudd import BDD

subprocess.run(["yosys", "-q", "-s", "verification/prove.ys"], check=True)
net = json.loads(Path("build/p.json").read_text())["modules"]["proof"]
bdd = BDD()
bdd.configure(reordering=False)
values = {"0": bdd.false, "1": bdd.true}
for name in ["n", "err", "bitno", "other", "data"]:
    for index, wire in enumerate(net["ports"][name]["bits"]):
        var = name + str(index)
        bdd.add_var(var)
        values[wire] = bdd.var(var)
drivers = {
    c["connections"]["Y"][0]: c
    for c in net["cells"].values()
    if c["type"] != "$scopeinfo"
}


def read(wire):
    if wire not in values:
        cell = drivers[wire]

        def pin(key):
            return read(cell["connections"][key][0])

        op = cell["type"][2:-1].lower()
        if op == "mux":
            v = bdd.ite(pin("S"), pin("B"), pin("A"))
        elif op == "not":
            v = ~pin("A")
        else:
            v = bdd.apply(op, pin("A"), pin("B"))
        values[wire] = v
    return values[wire]


out = read(net["ports"]["ok"]["bits"][0])
if out != bdd.true:
    raise SystemExit(str(bdd.pick(~out)))
print("PASS | Yosys gate miter + CUDD | ok = constant 1")
print("All data words, 39 single errors, 741 distinct pairs, all retry policy inputs.")
print("Scope: combinational ECC and policy only. No temporal or CPU equivalence claim.")
