# Eval equivalence: engine4 leaf(estate) == engine ev(); incremental apply2
# state == estate(new boards) along random playouts.
import importlib.util
import os
import random

os.environ.setdefault("MAKEFUN_ENV_URL", "http://127.0.0.1:9")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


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


e4 = load("engine4.py", "e4")
ref = load("engine.py", "ref")
rng = random.Random(7)
checked = 0
for g in range(40):
    bm, bk, wm, wk = start()
    sd, nc = 0, 0
    st = e4.estate(bm, bk, wm, wk)
    for ply in range(200):
        for ncv in (0, 10, 25, 39):
            assert e4.leaf(st, ncv) == ref.ev(bm, bk, wm, wk, ncv), (bm, bk, wm, wk, ncv)
        moves, _ = e4.gm(bm, bk, wm, wk, sd)
        if not moves or nc >= 40:
            break
        mv = rng.choice(moves)
        bm, bk, wm, wk, st = e4.apply2(bm, bk, wm, wk, sd, mv, st)
        assert st == e4.estate(bm, bk, wm, wk), (bm, bk, wm, wk, st)
        checked += 1
        nc = 0 if mv[1] else nc + 1
        sd = 1 - sd
print(f"eval equivalence OK ({checked} incremental steps)")
