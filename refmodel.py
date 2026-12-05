M8, M16, M32, M64 = (1 << 8) - 1, (1 << 16) - 1, (1 << 32) - 1, (1 << 64) - 1


def sgn(v, w):
    v &= (1 << w) - 1
    return v - (1 << w) if v >> (w - 1) else v


def lanes(x, w, n):
    return [(x >> (w * i)) & ((1 << w) - 1) for i in range(n)]


def pack(vals, w):
    return sum((v & ((1 << w) - 1)) << (w * i) for i, v in enumerate(vals))


def sat(v, w):
    hi, lo = (1 << (w - 1)) - 1, -(1 << (w - 1))
    return max(lo, min(hi, v))


def sat16_ahs(v):
    # ALU.vhd: > 32767 -> 7FFF ; < -32768 -> 8000 ; else the value (same as clamping to int16)
    if v > 32767:
        return 0x7FFF
    if v < -32768:
        return 0x8000
    return v & M16


def rotr32(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32


# ---- R3 ops: name -> (opcode, number of register sources read) ----
R3 = {
    "nop": 0b0000, "absdb": 0b0001, "au": 0b0010, "cnt1w": 0b0011,
    "ahs": 0b0100, "and": 0b0101, "bcw": 0b0110, "maxws": 0b0111,
    "minws": 0b1000, "mlhu": 0b1001, "mlhcu": 0b1010, "or": 0b1011,
    "cntlz": 0b1100, "rotw": 0b1101, "sfwu": 0b1110, "sfhs": 0b1111,
}
R3_ONE_SRC = {"bcw", "cnt1w", "cntlz"}          # rs1 only
R4 = {
    "simals": 0b000, "simahs": 0b001, "simsls": 0b010, "simshs": 0b011,
    "slmals": 0b100, "slmahs": 0b101, "slmsls": 0b110, "slmshs": 0b111,
}


def r3_exec(name, a, b, imm5):
    A, B = lanes(a, 32, 4), lanes(b, 32, 4)
    if name == "and":
        return a & b
    if name == "or":
        return a | b
    if name == "au":
        return pack([x + y for x, y in zip(A, B)], 32)
    if name == "sfwu":
        return pack([y - x for x, y in zip(A, B)], 32)
    if name == "bcw":
        return pack([A[0]] * 4, 32)
    if name == "maxws":
        return pack([x if sgn(x, 32) > sgn(y, 32) else y for x, y in zip(A, B)], 32)
    if name == "minws":
        return pack([x if sgn(x, 32) < sgn(y, 32) else y for x, y in zip(A, B)], 32)
    if name == "rotw":
        return pack([rotr32(x, y & 31) for x, y in zip(A, B)], 32)
    if name == "ahs":
        H, G = lanes(a, 16, 8), lanes(b, 16, 8)
        return pack([sat16_ahs(sgn(x, 16) + sgn(y, 16)) for x, y in zip(H, G)], 16)
    if name == "sfhs":
        H, G = lanes(a, 16, 8), lanes(b, 16, 8)
        return pack([sat16_ahs(sgn(y, 16) - sgn(x, 16)) for x, y in zip(H, G)], 16)
    if name == "mlhu":
        return pack([(x & M16) * (y & M16) for x, y in zip(A, B)], 32)
    if name == "mlhcu":
        return pack([(x & M16) * imm5 for x in A], 32)
    if name == "cnt1w":
        return pack([bin(x).count("1") for x in A], 32)
    if name == "cntlz":
        return pack([32 - x.bit_length() for x in A], 32)
    if name == "absdb":
        return pack([abs(x - y) for x, y in zip(lanes(a, 8, 16), lanes(b, 8, 16))], 8)
    if name == "nop":
        return None
    raise ValueError(name)


def r4_exec(name, a, b, c):
    """a = rs1 (accumulator), b = rs2, c = rs3"""
    op = R4[name]
    sub = op & 0b010
    hi = op & 0b001
    if op < 4:                                   # 32-bit lanes, 16x16 products
        out = []
        for x, y, z in zip(lanes(a, 32, 4), lanes(b, 32, 4), lanes(c, 32, 4)):
            if hi:
                p = sgn(z >> 16, 16) * sgn(y >> 16, 16)
            else:
                p = sgn(z & M16, 16) * sgn(y & M16, 16)
            acc = sgn(x, 32) - p if sub else sgn(x, 32) + p
            out.append(sat(acc, 32))
        return pack(out, 32)
    out = []                                      # 64-bit lanes, 32x32 products
    for x, y, z in zip(lanes(a, 64, 2), lanes(b, 64, 2), lanes(c, 64, 2)):
        if hi:
            p = sgn(z >> 32, 32) * sgn(y >> 32, 32)
        else:
            p = sgn(z & M32, 32) * sgn(y & M32, 32)
        acc = sgn(x, 64) - p if sub else sgn(x, 64) + p
        out.append(sat(acc, 64))
    return pack(out, 64)


def run(program):
    """program: list of dicts from asm.parse(); returns the 32 final register values."""
    regs = [0] * 32
    for ins in program:
        k = ins["kind"]
        if k == "li":
            old = regs[ins["rd"]]
            lanes16 = lanes(old, 16, 8)
            lanes16[ins["slot"]] = ins["imm"]
            regs[ins["rd"]] = pack(lanes16, 16)
        elif k == "r3":
            if ins["name"] == "nop":
                continue
            a = regs[ins["rs1"]]
            b = regs[ins["rs2"]] if ins["name"] not in R3_ONE_SRC | {"mlhcu"} else 0
            regs[ins["rd"]] = r3_exec(ins["name"], a, b, ins.get("imm5", 0))
        elif k == "r4":
            regs[ins["rd"]] = r4_exec(ins["name"], regs[ins["rs1"]],
                                      regs[ins["rs2"]], regs[ins["rs3"]])
    return regs
