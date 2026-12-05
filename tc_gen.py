# Dataset generator for Texel tuning: self-play games, record quiet
# positions (no capture available) with game result from Black perspective.
# Usage: python3 tc_gen.py <engine> <cap> <games> <seed> <out.npz>
import importlib.util
import os
import random
import sys

import numpy as np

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


def main():
    engine_path, cap, games, seed, out = (sys.argv[1], int(sys.argv[2]),
                                          int(sys.argv[3]), int(sys.argv[4]),
                                          sys.argv[5])
    eng = load(engine_path, "gen")
    eng.CAP = cap
    rng = random.Random(seed)
    rows = []
    for g in range(games):
        bm, bk, wm, wk = start()
        sd, nc = 0, 0
        # random opening plies
        for _ in range(rng.randint(4, 10)):
            moves, _ = eng.gm(bm, bk, wm, wk, sd)
            if not moves or nc >= 40:
                break
            mv = rng.choice(moves)
            bm, bk, wm, wk = eng.apply(bm, bk, wm, wk, sd, mv)
            nc = 0 if mv[1] else nc + 1
            sd = 1 - sd
        eng.TT.clear(); eng.KIL.clear(); eng.HIS.clear()
        game_pos = []
        result = 0.5
        for ply in range(400):
            if nc >= 40:
                result = 0.5
                break
            moves, iscap = eng.gm(bm, bk, wm, wk, sd)
            if not moves:
                result = 0.0 if sd == 0 else 1.0
                break
            if not iscap and ply >= 6 and ply % 3 == 0:
                game_pos.append((bm, bk, wm, wk, sd, nc))
            path = eng.cm(bm, bk, wm, wk, sd, nc)
            mv = next(m for m in moves if m[0] == path)
            bm, bk, wm, wk = eng.apply(bm, bk, wm, wk, sd, mv)
            nc = 0 if mv[1] else nc + 1
            sd = 1 - sd
        else:
            result = 0.5
        for (pbm, pbk, pwm, pwk, psd, pnc) in game_pos:
            rows.append((pbm, pbk, pwm, pwk, psd, pnc, result))
        if (g + 1) % 20 == 0:
            print(f"game {g+1}/{games} positions={len(rows)}", flush=True)
    arr = np.array(rows, dtype=np.float64)
    # boards exceed float64 exact int range? 2^64 > 2^53 — store as uint64 separately
    boards = np.array([[r[0], r[1], r[2], r[3]] for r in rows], dtype=np.uint64)
    meta = np.array([[r[4], r[5], r[6]] for r in rows], dtype=np.float64)
    np.savez_compressed(out, boards=boards, meta=meta)
    print(f"saved {out}: {len(rows)} positions")


if __name__ == "__main__":
    main()
