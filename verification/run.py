from programs import programs, work
from model import execute
import json, subprocess as sp
from pathlib import Path


def load(p):
    Path("build/program.hex").write_text(
        "".join(f"{i:08x}\n" for i in p + [0] * (256 - len(p)))
    )


def sim(h, **args):
    out = sp.check_output(
        ["vvp", f"build/t{h}", "+trace"]
        + [
            f"+{k}={v:x}" if k not in ["site", "mode", "lane"] else f"+{k}={v}"
            for k, v in args.items()
        ],
        text=True,
    )
    lines = [s.split() for s in out.splitlines() if s]

    def get(tag):
        return [s[1:] for s in lines if s[0] == tag]

    m = list(map(int, get("M")[0]))
    state = [[int(s[0], 16) for s in get(t)] for t in ["X", "D", "R"]]
    state.extend([[tuple(int(i, 16) for i in s) for s in get("S")], [m[5], *m[-3:]]])
    return (
        state,
        dict(
            zip(
                "cycles alarms retries scrubs fixes traps retired stores ep cause val".split(),
                m,
            )
        ),
        get("T"),
    )


def cases():
    for bit in range(32):
        b = 1 << bit
        yield "Pulse", bit, dict(mask=b)
        yield "Persistent", bit, dict(mask=b, mode=1)
        yield "Stuck low", bit, dict(mask=b, mode=2)
        yield "Stuck high", bit, dict(mask=b, mode=3)
        yield "Combined", bit, dict(mask=b, rf=b, ecc=b, ctl=1 << (bit % 16))
        yield "Store address", bit, dict(mask=b, site=12)
        yield "Register", bit, dict(rf=b, lane=bit % 3)
    for bit in range(16):
        yield "Control", bit, dict(ctl=1 << bit)
    for bit in range(39):
        yield "SECDED", bit, dict(ecc=1 << bit)
        yield "Double", bit, dict(ecc=(1 << bit) | (1 << ((bit + 1) % 39)))
    yield "Store halt", 0, dict(mask=1, site=12, mode=1)


Path("build").mkdir(exist_ok=True)
isa = []
rows = []
traces = {}
gold = execute(work)
for h in [15, 0, 1, 3, 7, 8]:
    sp.run(
        [
            "iverilog",
            "-g2012",
            "-s",
            "tb",
            f"-Ptb.H={h}",
            "-o",
            f"build/t{h}",
            "rtl/protection.v",
            "rtl/core.v",
            "verification/tb.sv",
        ],
        check=True,
    )
    for name, p in programs():
        load(p)
        state, m, t = sim(h)
        expected = execute(p)
        assert (
            state == expected
            and not any(m[k] for k in ["alarms", "fixes", "scrubs", "retries"])
            and m["cycles"] < 1000
        ), (h, name, m, [(a, b) for a, b in zip(state, expected) if a != b])
        isa.append(dict(h=h, name=name, **m))
        if h == 15 and name == "checksum":
            traces["Clean"] = t
    load(work)
    for kind, bit, args in cases():
        state, m, t = sim(h, **args)
        if h == 15 and bit == 0:
            traces[kind] = t
        same = state == gold
        alarm = m["alarms"] + m["scrubs"] + m["fixes"] > 0
        if same:
            outcome = "Recovered" if alarm else "Unchanged"
        elif m["alarms"] == 3 and state == execute(work, stop_at=args.get("site", 8)):
            outcome = "Safe halt"
        elif m["cause"] == 1 and state == execute(work, fetch_error=8):
            outcome = "ECC trap"
        elif m["cycles"] >= 1000:
            outcome = "Timeout"
        elif state[-1] != gold[-1]:
            outcome = "Diverged trap"
        else:
            outcome = "Diverged"
        if h == 15:
            masked = (kind == "Stuck low" and not (12 >> bit & 1)) or (
                kind == "Stuck high" and (12 >> bit & 1)
            )
            want = (
                "Unchanged"
                if masked
                else (
                    "Safe halt"
                    if kind in ["Persistent", "Store halt"]
                    else "ECC trap" if kind == "Double" else "Recovered"
                )
            )
            assert outcome == want and m["cycles"] < 1000, (kind, bit, m, outcome, want)
            assert m["retries"] == (
                2
                if want == "Safe halt"
                else int(want == "Recovered" and kind not in ["Register", "SECDED"])
            ), (kind, m)
            if kind in ["Register", "Combined"]:
                assert m["scrubs"] == 1
            if kind in ["SECDED", "Combined"]:
                assert m["fixes"] == 1
        rows.append(dict(h=h, kind=kind, bit=bit, outcome=outcome, args=args, **m))
    print("H", h, "verified", flush=True)
Path("results/sim.json").write_text(json.dumps(dict(isa=isa, rows=rows, traces=traces)))
