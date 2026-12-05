# Generic engine check: perft 1-6 exact, differential movegen vs engine.py
# on random playout positions, nps on start+midgame. Usage:
#   python3 tc_check.py <engine_file>
import importlib.util
import os
import random
import sys
import time

os.environ.setdefault("MAKEFUN_ENV_URL", "http://127.0.0.1:9")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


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


def perft(eng, bm, bk, wm, wk, sd, depth):
    if depth == 0:
        return 1
    moves, _ = eng.gm(bm, bk, wm, wk, sd)
    if depth == 1:
        return len(moves)
    n = 0
    for mv in moves:
        nbm, nbk, nwm, nwk = do_apply(eng, bm, bk, wm, wk, sd, mv)
        n += perft(eng, nbm, nbk, nwm, nwk, 1 - sd, depth - 1)
    return n


def main():
    path = sys.argv[1]
    eng = load(path, "engX")
    ref = load("engine.py", "engRef")
    bm, bk, wm, wk = start()
    expect = [7, 49, 302, 1469, 7361, 36768]
    for d in range(1, 7):
        n = perft(eng, bm, bk, wm, wk, 0, d)
        assert n == expect[d - 1], (d, n)
    print("perft1-6 exact")
    # differential movegen on random playouts
    rng = random.Random(99)
    checked = 0
    for g in range(30):
        bm, bk, wm, wk = start()
        sd, nc = 0, 0
        for ply in range(160):
            m1, c1 = eng.gm(bm, bk, wm, wk, sd)
            m2, c2 = ref.gm(bm, bk, wm, wk, sd)
            n1 = sorted((m[0],) + do_apply(eng, bm, bk, wm, wk, sd, m)
                        for m in m1)
            n2 = sorted((m[0],) + do_apply(ref, bm, bk, wm, wk, sd, m)
                        for m in m2)
            assert c1 == c2 and n1 == n2, (bm, bk, wm, wk, sd)
            checked += 1
            if not m1 or nc >= 40:
                break
            mv = rng.choice(m1)
            bm, bk, wm, wk = do_apply(eng, bm, bk, wm, wk, sd, mv)
            cv = capval(eng, mv)
            nc = 0 if cv else nc + 1
            sd = 1 - sd
    print(f"differential movegen OK on {checked} positions")
    # nps: start + midgame, CAP default
    bm, bk, wm, wk = start()
    for label, args in [("start", (bm, bk, wm, wk, 0, 0))]:
        eng.TT.clear(); eng.KIL.clear(); eng.HIS.clear()
        eng.ND[0] = 0
        t = time.time()
        mv = eng.cm(*args)
        dt = time.time() - t
        print(f"{label} move={eng.ms(mv)} nodes={eng.ND[0]} "
              f"time={dt:.3f}s nps={eng.ND[0]/max(dt,1e-9):.0f}")


if __name__ == "__main__":
    main()
