# TT growth check: play self-play games at CAP 15000 without clearing TT
# (as main() does across a trial), report len(TT) per game.
import importlib.util
import os
import random
import resource

os.environ.setdefault("MAKEFUN_ENV_URL", "http://127.0.0.1:9")
spec = importlib.util.spec_from_file_location("eng", "engine4.py")
eng = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eng)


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


rng = random.Random(5)
for g in range(4):
    bm, bk, wm, wk = start()
    sd, nc = 0, 0
    for _ in range(6):
        moves, _ = eng.gm(bm, bk, wm, wk, sd)
        if not moves:
            break
        mv = rng.choice(moves)
        bm, bk, wm, wk = eng.apply(bm, bk, wm, wk, sd, mv)
        nc = 0 if mv[1] else nc + 1
        sd = 1 - sd
    for ply in range(400):
        if nc >= 40:
            break
        moves, _ = eng.gm(bm, bk, wm, wk, sd)
        if not moves:
            break
        path = eng.cm(bm, bk, wm, wk, sd, nc)
        mv = next(m for m in moves if m[0] == path)
        bm, bk, wm, wk = eng.apply(bm, bk, wm, wk, sd, mv)
        nc = 0 if mv[1] else nc + 1
        sd = 1 - sd
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    print(f"game {g}: TT={len(eng.TT)} HIS={len(eng.HIS)} maxrss={rss}MB",
          flush=True)
