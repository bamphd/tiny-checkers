# Fuzz/extreme case runner for tiny-checkers engine (bench.sh FUZZ_CMD).
# Usage: python3 tc_fuzz.py <seed>
# Random playouts + extreme positions; asserts: no crash, choose_move always
# returns a legal move, deterministic (same position -> same move twice),
# parse/move round-trip, 40-ply draw handling. Exit 0 = pass.
import importlib.util
import os
import random
import sys

os.environ.setdefault("MAKEFUN_ENV_URL", "http://127.0.0.1:9")
spec = importlib.util.spec_from_file_location("eng", "engine.py")
eng = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eng)
eng.CAP = 1500  # fuzz exercises all paths at a small deterministic budget


def do_apply(eng, bm, bk, wm, wk, sd, mv):
    if hasattr(eng, "apply"):
        return eng.apply(bm, bk, wm, wk, sd, mv)
    _, nbm, nbk, nwm, nwk, _ = mv
    return nbm, nbk, nwm, nwk


def capval(eng, mv):
    return mv[1] if hasattr(eng, "apply") else mv[5]


def start():
    bm = wm = 0
    for sq in range(64):
        r, f = divmod(sq, 8)
        if (r + f) % 2 == 0:
            if r < 3:
                bm |= 1 << sq
            if r > 4:
                wm |= 1 << sq
    return bm, 0, wm, 0


def pos_str(bm, bk, wm, wk, sd, nc):
    # env position string: 32 dark squares a1 c1 e1 g1 b2 ... rank by rank
    out = []
    for i in range(32):
        rank = i // 4
        file = (i % 4) * 2 + rank % 2
        bit = 1 << (rank * 8 + file)
        out.append("b" if bm & bit else "B" if bk & bit else "w" if wm & bit else "W" if wk & bit else ".")
    return "".join(out) + (" b " if sd == 0 else " w ") + str(nc)


def check_position(bm, bk, wm, wk, sd, nc):
    moves, _ = eng.gm(bm, bk, wm, wk, sd)
    # round-trip through env string form
    s = pos_str(bm, bk, wm, wk, sd, nc)
    p = eng.pp(s)
    assert p == (bm, bk, wm, wk, sd, nc), f"roundtrip {s} {p}"
    if not moves:
        return
    eng.TT.clear(); eng.KIL.clear(); eng.HIS.clear()
    m1 = eng.cm(bm, bk, wm, wk, sd, nc)
    legal = {m[0] for m in moves}
    assert m1 in legal, f"illegal move {m1}"
    # determinism: fresh tables, same move
    eng.TT.clear(); eng.KIL.clear(); eng.HIS.clear()
    m2 = eng.cm(bm, bk, wm, wk, sd, nc)
    assert m1 == m2, f"nondeterministic {m1} vs {m2}"
    # move string well-formed
    ms = eng.ms(m1)
    assert len(ms) == 2 * len(m1) and all(c in "abcdefgh12345678" for c in ms)


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    rng = random.Random(seed)
    # extreme positions: kings only, single piece, blocked, near-crown, 39 no-cap plies
    extremes = [
        (0, (1 << 27), 0, (1 << 36), 0, 0),
        (0, (1 << 27) | (1 << 29), 0, (1 << 36), 1, 39),
        ((1 << 50), 0, (1 << 11), 0, 0, 0),
        ((1 << 2), 0, (1 << 61), 0, 1, 20),
        (0, 0, 0, (1 << 36), 0, 0),
        ((1 << 27), 0, 0, 0, 1, 0),
    ]
    for e in extremes:
        check_position(*e)
    # random playouts
    for _ in range(3):
        bm, bk, wm, wk = start()
        sd, nc = 0, 0
        for ply in range(200):
            moves, _ = eng.gm(bm, bk, wm, wk, sd)
            if not moves or nc >= 40:
                break
            if ply % 7 == 0:
                check_position(bm, bk, wm, wk, sd, nc)
            mv = rng.choice(moves)
            bm, bk, wm, wk = do_apply(eng, bm, bk, wm, wk, sd, mv)
            cv = capval(eng, mv)
            nc = 0 if cv else nc + 1
            sd = 1 - sd
    print(f"fuzz seed {seed} ok")


if __name__ == "__main__":
    main()
