# Entry bench: perft(6) + one choose_move timing (bench.sh ENTRY_CMD).
import importlib.util
import os
import time

os.environ.setdefault("MAKEFUN_ENV_URL", "http://127.0.0.1:9")
spec = importlib.util.spec_from_file_location("eng", "engine.py")
eng = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eng)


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


def perft(bm, bk, wm, wk, sd, depth):
    if depth == 0:
        return 1
    moves, _ = eng.gm(bm, bk, wm, wk, sd)
    if depth == 1:
        return len(moves)
    n = 0
    for mv in moves:
        nbm, nbk, nwm, nwk = do_apply(eng, bm, bk, wm, wk, sd, mv)
        n += perft(nbm, nbk, nwm, nwk, 1 - sd, depth - 1)
    return n


bm, bk, wm, wk = start()
t = time.time()
n = perft(bm, bk, wm, wk, 0, 6)
assert n == 36768, n
print(f"perft6={n} {time.time()-t:.2f}s")
eng.ND[0] = 0
t = time.time()
mv = eng.cm(bm, bk, wm, wk, 0, 0)
dt = time.time() - t
print(f"start move={eng.ms(mv)} nodes={eng.ND[0]} time={dt:.3f}s nps={eng.ND[0]/max(dt,1e-9):.0f}")
