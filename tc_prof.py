# Profile: cProfile of choose_move on start + a midgame position.
import cProfile
import importlib.util
import os
import pstats
import random

os.environ.setdefault("MAKEFUN_ENV_URL", "http://127.0.0.1:9")
spec = importlib.util.spec_from_file_location("eng", "engine.py")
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


def midgame():
    bm, bk, wm, wk = start()
    sd, nc = 0, 0
    rng = random.Random(42)
    for _ in range(24):
        moves, _ = eng.gm(bm, bk, wm, wk, sd)
        if not moves:
            break
        mv = rng.choice(moves)
        _, bm, bk, wm, wk, cv = mv
        nc = 0 if cv else nc + 1
        sd = 1 - sd
    return bm, bk, wm, wk, sd, nc


bm, bk, wm, wk = start()
mbm, mbk, mwm, mwk, msd, mnc = midgame()


def run():
    eng.cm(bm, bk, wm, wk, 0, 0)
    eng.cm(mbm, mbk, mwm, mwk, msd, mnc)


pr = cProfile.Profile()
pr.enable()
run()
pr.disable()
st = pstats.Stats(pr)
st.sort_stats("tottime")
st.print_stats(16)
