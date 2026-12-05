# A/B self-play harness for tiny-checkers grinding (untracked tooling).
# Loads two engine module instances (separate TT/CAP/params), plays paired
# games from seeded random openings, reports score% + Elo diff for A vs B.
# Usage: python3 tc_ab.py [--games 20] [--cap 3000] [--plies 6] [--seed 1]
#        [--a engine.py] [--b engine.py] [--pa KV=175] [--pb KV=130]
import argparse
import importlib.util
import math
import os
import random
import sys
import time

os.environ.setdefault("MAKEFUN_ENV_URL", "http://127.0.0.1:9")


def load(path, name, params):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for k, v in params.items():
        setattr(m, k, v)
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


def play_game(A, B, a_black, rng, open_plies):
    # returns score for A: 1 win, 0.5 draw, 0 loss
    bm, bk, wm, wk = start()
    sd, nc = 0, 0
    # random opening plies for diversity (same generator for move gen)
    for _ in range(open_plies):
        moves, _ = A.gm(bm, bk, wm, wk, sd)
        if not moves or nc >= 40:
            break
        mv = rng.choice(moves)
        bm, bk, wm, wk = do_apply(A, bm, bk, wm, wk, sd, mv)
        cv = capval(A, mv)
        nc = 0 if cv else nc + 1
        sd = 1 - sd
    for ply in range(400):
        if nc >= 40:
            return 0.5
        eng = A if (sd == 0) == a_black else B
        moves, _ = eng.gm(bm, bk, wm, wk, sd)
        if not moves:
            loser_is_a = (sd == 0) == a_black
            return 0.0 if loser_is_a else 1.0
        path = eng.cm(bm, bk, wm, wk, sd, nc)
        mv = next(m for m in moves if m[0] == path)
        bm, bk, wm, wk = do_apply(eng, bm, bk, wm, wk, sd, mv)
        cv = capval(eng, mv)
        nc = 0 if cv else nc + 1
        sd = 1 - sd
    return 0.5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=20)
    ap.add_argument("--cap", type=int, default=3000)
    ap.add_argument("--plies", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--a", default="engine.py")
    ap.add_argument("--b", default="engine.py")
    ap.add_argument("--pa", action="append", default=[])
    ap.add_argument("--pb", action="append", default=[])
    a = ap.parse_args()

    def parse_params(items):
        d = {"CAP": a.cap}
        for it in items:
            k, _, v = it.partition("=")
            d[k] = float(v) if "." in v else int(v)
        return d

    A = load(a.a, "engA", parse_params(a.pa))
    B = load(a.b, "engB", parse_params(a.pb))
    rng = random.Random(a.seed)
    wins = draws = losses = 0
    t0 = time.time()
    pairs = a.games // 2
    for i in range(pairs):
        for a_black in (True, False):
            for m in (A, B):
                m.TT.clear(); m.KIL.clear(); m.HIS.clear()
                if hasattr(m, "KIL2"):
                    m.KIL2.clear()
                if hasattr(m, "LEDGER"):
                    m.LEDGER[0] = m.TRIAL_NODES
            # same opening seed per pair: reseed per game from pair index
            grng = random.Random(a.seed * 100003 + i)
            s = play_game(A, B, a_black, grng, a.plies)
            if s == 1.0:
                wins += 1
            elif s == 0.5:
                draws += 1
            else:
                losses += 1
        done = (i + 1) * 2
        sc = (wins + 0.5 * draws) / done
        print(f"[{done}/{a.games}] W{wins} D{draws} L{losses} "
              f"score={sc:.3f} {time.time()-t0:.0f}s", flush=True)
    n = wins + draws + losses
    sc = (wins + 0.5 * draws) / n
    if 0 < sc < 1:
        elo = -400 * math.log10(1.0 / sc - 1.0)
    else:
        elo = 999.0 if sc == 1 else -999.0
    # rough 95% CI on score via normal approx on game outcomes
    var = (wins * (1 - sc) ** 2 + draws * (0.5 - sc) ** 2 +
           losses * sc ** 2) / n
    se = math.sqrt(var / n)
    print(f"RESULT A vs B: W{wins} D{draws} L{losses} score={sc:.3f} "
          f"(+-{1.96*se:.3f}) elo={elo:+.0f} cap={a.cap} "
          f"wall={time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
