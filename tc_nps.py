# Aggregate nps over 6 varied positions (opening/mid/endgame, capture-rich).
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


path = sys.argv[1]
eng = load(path, "engN")
positions = []
for seed, plies in [(42, 14), (7, 20), (123, 26), (5, 34), (99, 44), (2024, 18)]:
    bm, bk, wm, wk = start()
    sd, nc = 0, 0
    rng = random.Random(seed)
    ok = True
    for _ in range(plies):
        moves, _ = eng.gm(bm, bk, wm, wk, sd)
        if not moves or nc >= 40:
            ok = False
            break
        mv = rng.choice(moves)
        bm, bk, wm, wk = do_apply(eng, bm, bk, wm, wk, sd, mv)
        cv = capval(eng, mv)
        nc = 0 if cv else nc + 1
        sd = 1 - sd
    if ok:
        moves, _ = eng.gm(bm, bk, wm, wk, sd)
        if len(moves) >= 3:
            positions.append((bm, bk, wm, wk, sd, nc))
tot_n = 0
tot_t = 0.0
for args in positions:
    eng.TT.clear(); eng.KIL.clear(); eng.HIS.clear()
    eng.ND[0] = 0
    t = time.time()
    eng.cm(*args)
    dt = time.time() - t
    tot_n += eng.ND[0]
    tot_t += dt
print(f"{path}: positions={len(positions)} nodes={tot_n} time={tot_t:.2f}s "
      f"nps={tot_n/max(tot_t,1e-9):.0f}")
