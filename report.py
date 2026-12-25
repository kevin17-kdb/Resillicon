import argparse, json, csv
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--area", type=float, default=45000)
parser.add_argument("--power", type=float, default=8)
parser.add_argument("--slack", type=float, default=0)
a = parser.parse_args()
data = json.loads(Path("results/sim.json").read_text())
ppa = json.loads(Path("results/ppa.json").read_text())
for d in ppa:
    rows = [r for r in data["rows"] if r["h"] == d["h"]]
    d["safe"] = sum(
        r["outcome"] in ("Recovered", "Unchanged", "ECC trap", "Safe halt")
        for r in rows
    )
    d["complete"] = sum(r["outcome"] in ("Recovered", "Unchanged") for r in rows)
    d["total"] = len(rows)


def vector(d):
    return (d["safe"], d["complete"], -d["area"], d["slack"], -d["mW"])


for d in ppa:
    d["pareto"] = not any(
        all(x >= y for x, y in zip(vector(b), vector(d))) and vector(b) != vector(d)
        for b in ppa
    )
valid = [
    d
    for d in ppa
    if d["area"] <= a.area and d["slack"] >= a.slack and d["mW"] <= a.power
]
print("Selected:", max(valid, key=vector, default="No feasible design"))
data["ppa"] = ppa
for name in ["ppa", "isa", "rows"]:
    with open("results/" + name + ".csv", "w") as f:
        writer = csv.DictWriter(f, list(data[name][0]))
        writer.writeheader()
        writer.writerows(data[name])
Path("ReSilicon.html").write_text(
    Path("dashboard.html.in")
    .read_text()
    .replace("__DATA__", json.dumps(data, separators=(",", ":")))
)
