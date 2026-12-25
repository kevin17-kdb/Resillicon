import random


def I(rd, a, v, f=0, op=19):
    return ((v & 4095) << 20) | (a << 15) | (f << 12) | (rd << 7) | op


def R(rd, a, b, f=0, alt=0):
    return I(rd, a, b + 1024 * alt, f, 51)


def S(b, v, f=2):
    return ((v >> 5) << 25) | (b << 20) | (f << 12) | ((v & 31) << 7) | 35


def B(a, b, v, f):
    return (
        ((v >> 12 & 1) << 31)
        | ((v >> 5 & 63) << 25)
        | (b << 20)
        | (a << 15)
        | (f << 12)
        | ((v & 30) << 7)
        | ((v >> 11 & 1) << 7)
        | 99
    )


end = 0x100073
work = [
    I(1, 0, 5),
    I(2, 0, 7),
    R(3, 1, 2),
    S(3, 0),
    I(4, 0, 0, 2, 3),
    I(5, 4, -2),
    S(5, 4),
    end,
]


def programs():
    yield "checksum", work
    yield "integer", [I(1, 0, -13), I(2, 0, 3)] + [
        R(f + 3, 1, 2, f) for f in range(8)
    ] + [R(11, 1, 2, 0, 1), R(12, 1, 2, 5, 1), end]
    yield "immediate", [I(1, 0, -34)] + [
        I(f + 2, 1, 4 if f in (1, 5) else -4, f) for f in range(8)
    ] + [I(12, 1, 1026, 5), end]
    yield "upper", [0xABCDE0B7, 0xFFFFF117, end]
    yield "bytes", [I(1, 0, -124), S(1, 3, 0), I(2, 0, 3, 0, 3), I(3, 0, 3, 4, 3), end]
    yield "halves", [I(1, 0, -8), S(1, 2, 1), I(2, 0, 2, 1, 3), I(3, 0, 2, 5, 3), end]
    yield "loop", [I(1, 0, 10), R(2, 2, 1), I(1, 1, -1), B(1, 0, -8, 1), S(2, 20), end]
    yield "branches", [I(1, 0, -1), I(2, 0, 2)] + sum(
        (
            [B(a, b, 8, f), I(3, 3, 1)]
            for f in [0, 1, 4, 5, 6, 7]
            for a, b in [(1, 2), (2, 1), (1, 1)]
        ),
        [],
    ) + [end]
    yield "jump", [0x008000EF, S(0, 0), I(2, 0, 20), I(3, 2, 1, 0, 103), S(2, 4), end]
    yield "fence", [15, 0x8330000F, end]
    yield "zero", [I(0, 0, 11), R(0, 0, 0), end]
    yield "csr", [I(1, 0, 44)] + [
        I(f + 2, 1, 0x343, f, 115) for f in [1, 2, 3, 5, 6, 7]
    ] + [end]
    yield "return", [
        I(1, 0, 24),
        I(0, 1, 0x305, 1, 115),
        115,
        I(0, 0, 0x305, 1, 115),
        end,
        0,
        I(2, 0, 0x341, 2, 115),
        I(2, 2, 4),
        I(0, 2, 0x341, 1, 115),
        0x30200073,
    ]
    for name, ins in [
        ("illegal", 0xFFFFFFFF),
        ("load-align", I(1, 0, 3, 2, 3)),
        ("store-align", S(1, 1)),
        ("jump-align", 0x002000EF),
        ("unknown-csr", I(2, 0, 7, 2, 115)),
        ("ecall", 115),
        ("reserved-shift", I(1, 1, 75, 1)),
    ]:
        yield name, [I(1, 0, 3), ins, S(1, 4), end]
    for seed in range(12):
        r = random.Random(seed)
        p = [I(i, 0, r.randrange(-2048, 2048)) for i in range(1, 16)]
        for _ in range(48):
            d, a, b, f = (
                r.randrange(32),
                r.randrange(16),
                r.randrange(16),
                r.randrange(8),
            )
            p.append(
                r.choice(
                    [R(d, a, b, f), I(d, a, b, f), S(b, a * 4), I(d, 0, a * 4, 2, 3)]
                )
            )
        yield "seed-" + str(seed), p + [end]
