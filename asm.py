import argparse
import re
import sys

import refmodel as rm


def reg(tok):
    m = re.fullmatch(r"[rR](\d+)", tok)
    if not m or not 0 <= int(m.group(1)) <= 31:
        raise ValueError(f"bad register '{tok}'")
    return int(m.group(1))


def num(tok, lo, hi):
    v = int(tok, 0)
    if not lo <= v <= hi:
        raise ValueError(f"value {tok} out of range {lo}..{hi}")
    return v


def parse_line(line):
    line = re.split(r"[;#]", line)[0].strip()
    if not line:
        return None
    t = re.split(r"[\s,]+", line)
    name, a = t[0].lower(), t[1:]

    def need(n):
        if len(a) != n:
            raise ValueError(f"'{name}' takes {n} operands, got {len(a)}")

    if name == "li":
        need(3)
        return dict(kind="li", rd=reg(a[0]), slot=num(a[1], 0, 7), imm=num(a[2], 0, 0xFFFF))
    if name == "nop":
        need(0)
        return dict(kind="r3", name="nop", rd=0, rs1=0, rs2=0)
    if name in rm.R3:
        if name in rm.R3_ONE_SRC:
            need(2)
            return dict(kind="r3", name=name, rd=reg(a[0]), rs1=reg(a[1]), rs2=0)
        if name == "mlhcu":
            need(3)
            i5 = num(a[2], 0, 31)
            return dict(kind="r3", name=name, rd=reg(a[0]), rs1=reg(a[1]), rs2=i5, imm5=i5)
        need(3)
        return dict(kind="r3", name=name, rd=reg(a[0]), rs1=reg(a[1]), rs2=reg(a[2]))
    if name in rm.R4:
        need(4)
        return dict(kind="r4", name=name, rd=reg(a[0]), rs1=reg(a[1]),
                    rs2=reg(a[2]), rs3=reg(a[3]))
    raise ValueError(f"unknown mnemonic '{name}'")


def encode(i):
    if i["kind"] == "li":
        w = (0 << 24) | (i["slot"] << 21) | (i["imm"] << 5) | i["rd"]
    elif i["kind"] == "r3":
        w = (0b11 << 23) | (rm.R3[i["name"]] << 15) | (i["rs2"] << 10) | (i["rs1"] << 5) | i["rd"]
    else:
        w = (0b10 << 23) | (rm.R4[i["name"]] << 20) | (i["rs3"] << 15) | (i["rs2"] << 10) \
            | (i["rs1"] << 5) | i["rd"]
    return w


def assemble(text):
    prog = []
    for n, line in enumerate(text.splitlines(), 1):
        try:
            ins = parse_line(line)
        except ValueError as e:
            sys.exit(f"line {n}: {e}")
        if ins:
            ins["src"] = line.strip()
            prog.append(ins)
    if len(prog) > 60:
        sys.exit("program too long: the buffer holds 64 instructions and the pipeline needs NOP room")
    return prog


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("asm")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--expect")
    ap.add_argument("--listing", action="store_true")
    args = ap.parse_args()

    prog = assemble(open(args.asm).read())

    with open(args.out, "w") as f:
        for i in prog:
            f.write(format(encode(i), "025b") + "\n")

    if args.listing:
        for k, i in enumerate(prog):
            print(f"{k:2d}  {encode(i):07X}  {format(encode(i), '025b')}  {i['src']}")

    if args.expect:
        regs = rm.run(prog)
        with open(args.expect, "w") as f:
            for v in regs:
                f.write(f"{v:032X}\n")

    print(f"{len(prog)} instructions -> {args.out}")


if __name__ == "__main__":
    main()
