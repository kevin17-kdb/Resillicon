"""Instruction-at-a-time oracle for the test harness's small Harvard memories."""

U = 0xFFFFFFFF


def sx(n, bits=32):
    t = 1 << (bits - 1)
    return (n & (2 * t - 1)) - (2 * t if n & t else 0)


def execute(words, stop_at=None, fetch_error=None):
    x = [0] * 32
    ram = bytearray(256)
    cs = {0x305: 0, 0x341: 0, 0x342: 0, 0x343: 0}
    pc = 0
    retired, stores = [], []
    traps = 0
    for _ in range(500):
        if pc == stop_at:
            break
        ins = words[pc // 4]
        op = ins & 127
        rd = ins >> 7 & 31
        ra = ins >> 15 & 31
        a, b = x[ra], x[ins >> 20 & 31]
        f = ins >> 12 & 7
        imm = sx(ins >> 20, 12)
        nxt = pc + 4
        result = None
        fault = None
        if pc == fetch_error:
            fault = (1, pc)
        elif op in (19, 51):
            v = b if op == 51 else imm & U
            alt = ins >> 30 & 1
            n = v % 32
            if (op == 51 and ins >> 25 not in ([0, 32] if f in (0, 5) else [0])) or (
                op == 19
                and ((f == 1 and ins >> 25) or (f == 5 and ins >> 25 not in (0, 32)))
            ):
                fault = (2, ins)
            else:
                result = [
                    a - v if alt and op == 51 else a + v,
                    a << n,
                    int(sx(a) < sx(v)),
                    int(a < v),
                    a ^ v,
                    (sx(a) if alt else a) >> n,
                    a | v,
                    a & v,
                ][f]
        elif op in (55, 23):
            result = (ins & 0xFFFFF000) + (pc if op == 23 else 0)
        elif op == 99 and f not in (2, 3):
            if [
                a == b,
                a != b,
                False,
                False,
                sx(a) < sx(b),
                sx(a) >= sx(b),
                a < b,
                a >= b,
            ][f]:
                nxt = pc + sx(
                    (ins >> 31 << 12)
                    | ((ins >> 7 & 1) << 11)
                    | ((ins >> 25 & 63) << 5)
                    | (rd & 30),
                    13,
                )
        elif op == 111:
            result = nxt
            nxt = pc + sx(
                (ins >> 31 << 20)
                | (ins & 0xFF000)
                | ((ins >> 20 & 1) << 11)
                | ((ins >> 21 & 1023) << 1),
                21,
            )
        elif op == 103 and f == 0:
            result, nxt = nxt, (a + imm) & ~1
        elif (op == 3 and f in (0, 1, 2, 4, 5)) or (op == 35 and f <= 2):
            width = 1 << (f % 4)
            addr = (a + (imm if op == 3 else sx((ins >> 25) * 32 + rd, 12))) & U
            pos = addr % 256
            if addr % width:
                fault = (4 if op == 3 else 6, addr)
            elif op == 3:
                result = int.from_bytes(ram[pos : pos + width], "little", signed=f < 4)
            else:
                ram[pos : pos + width] = b.to_bytes(4, "little")[:width]
                stores.append(
                    (addr, ((1 << width) - 1) << (pos % 4), (b << (8 * (pos % 4))) & U)
                )
        elif op == 15 and f == 0:
            pass
        elif ins == 0x30200073:
            nxt = cs[0x341]
        elif ins in (115, 0x100073):
            fault = (11 if ins == 115 else 3, 0)
        elif op == 115 and f % 4 and ins >> 20 in cs:
            key = ins >> 20
            result = cs[key]
            src = ra if f >= 4 else a
            cs[key] = [0, src, result | src, result & ~src][f % 4] & (
                ~3 if key in (0x305, 0x341) else U
            )
        else:
            fault = (2, ins)
        if nxt % 4:
            fault = (0, nxt & U)
        if fault:
            traps += 1
            cs[0x341] = pc
            cs[0x342], cs[0x343] = fault
            if not cs[0x305]:
                break
            pc = cs[0x305]
        else:
            retired.append(pc)
            if result is not None and rd:
                x[rd] = result & U
            pc = nxt & U
    else:
        raise RuntimeError("reference timeout")
    return [
        x,
        [int.from_bytes(ram[i : i + 4], "little") for i in range(0, 256, 4)],
        retired,
        stores,
        [traps, *list(cs.values())[1:]],
    ]
