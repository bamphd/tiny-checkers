# Texel v2: v1 features + passed-man by rank (8), back-rank guard (1),
# tempo (1). Usage: python3 tc_texel2.py data.npz...
import sys

import numpy as np

NA = 0xFEFEFEFEFEFEFEFE
NH = 0x7F7F7F7F7F7F7F7F
FU = 0xFFFFFFFFFFFFFFFF
R8 = 0xFF00000000000000
R1 = 0xFF


def mir(sq):
    return (7 - sq // 8) * 8 + sq % 8


DARK = [sq for sq in range(64) if (sq // 8 + sq % 8) % 2 == 0]
DIDX = {sq: i for i, sq in enumerate(DARK)}


def popcnt(x):
    return bin(x).count("1")


def ahead_mask(sq, black):
    r, f = divmod(sq, 8)
    m = 0
    for r2 in range(8):
        for f2 in range(8):
            if (r2 + f2) % 2 != 0:
                continue
            if black and r2 > r and abs(f2 - f) <= r2 - r:
                m |= 1 << (r2 * 8 + f2)
            if not black and r2 < r and abs(f2 - f) <= r - r2:
                m |= 1 << (r2 * 8 + f2)
    return m


AHEAD_B = [ahead_mask(sq, True) for sq in range(64)]
AHEAD_W = [ahead_mask(sq, False) for sq in range(64)]


def mobility(bm, bk, wm, wk):
    em = ~(bm | bk | wm | wk) & FU
    bmob = popcnt(((bm & NA) << 7) & em) + popcnt(((bm & NH) << 9) & em)
    wmob = popcnt(((wm & NH) >> 7) & em) + popcnt(((wm & NA) >> 9) & em)
    for kings, is_b in ((bk, True), (wk, False)):
        n = (popcnt(((kings & NA) << 7) & em) + popcnt(((kings & NH) << 9) & em)
             + popcnt(((kings & NH) >> 7) & em) + popcnt(((kings & NA) >> 9) & em))
        if is_b:
            bmob += n
        else:
            wmob += n
    return bmob - wmob


def features(boards, meta):
    n = len(boards)
    # PM[32] PK[32] KV RAMP MATSCALE MOBW PASS[8] BACKRANK TEMPO
    X = np.zeros((n, 32 + 32 + 4 + 8 + 2))
    y = meta[:, 2]
    for i in range(n):
        bm, bk, wm, wk = (int(v) for v in boards[i])
        sd = int(meta[i, 0])
        cbm, cbk, cwm, cwk = popcnt(bm), popcnt(bk), popcnt(wm), popcnt(wk)
        nb, nw = cbm + cbk, cwm + cwk
        for sq in DARK:
            bit = 1 << sq
            mbit = 1 << mir(sq)
            if bm & bit:
                X[i, DIDX[sq]] += 1
            if wm & mbit:
                X[i, DIDX[sq]] -= 1
            if bk & bit:
                X[i, 32 + DIDX[sq]] += 1
            if wk & mbit:
                X[i, 32 + DIDX[sq]] -= 1
        X[i, 64] = cbk - cwk
        X[i, 65] = (cbk - cwk) * (24 - nb - nw)
        mat = (cbm - cwm) * 100 + (cbk - cwk) * 175
        X[i, 66] = mat * (24 - nb - nw) / 100.0
        X[i, 67] = mobility(bm, bk, wm, wk)
        # passed men by rank (black perspective; white mirrored rank)
        foe_b = wm | wk
        foe_w = bm | bk
        x = bm
        while x:
            l = x & -x
            sq = l.bit_length() - 1
            if not (AHEAD_B[sq] & foe_b):
                X[i, 68 + sq // 8] += 1
            x ^= l
        x = wm
        while x:
            l = x & -x
            sq = l.bit_length() - 1
            if not (AHEAD_W[sq] & foe_w):
                X[i, 68 + (7 - sq // 8)] -= 1
            x ^= l
        X[i, 76] = min(popcnt(bm & R1), 2) - min(popcnt(wm & R8), 2)
        X[i, 77] = 1.0 if sd == 0 else -1.0
    return X, y


def init_weights():
    def _pm():
        t = [0] * 64
        for sq in range(64):
            r, f = divmod(sq, 8)
            v = r * 5
            if r >= 5:
                v += (r - 4) * 12
            if 2 <= f <= 5 and 2 <= r <= 5:
                v += 6
            if r == 0:
                v += 5
            if f in (0, 7):
                v -= 3
            t[sq] = v
        return t

    def _pk():
        t = [0] * 64
        for sq in range(64):
            r, f = divmod(sq, 8)
            t[sq] = (3 - abs(3.5 - f)) * 2 + (3 - abs(3.5 - r)) * 2
        return t

    pm, pk = _pm(), _pk()
    w = np.zeros(78)
    for sq in DARK:
        w[DIDX[sq]] = pm[sq]
        w[32 + DIDX[sq]] = pk[sq]
    w[64] = 175.0
    w[65] = 3.0
    w[66] = 100.0 / 60.0
    w[67] = 2.0
    return w


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def main():
    boards, metas = [], []
    for path in sys.argv[1:]:
        d = np.load(path)
        boards.append(d["boards"])
        metas.append(d["meta"])
    boards = np.concatenate(boards)
    meta = np.concatenate(metas)
    keep = meta[:, 1] <= 20
    boards, meta = boards[keep], meta[keep]
    print(f"positions: {len(boards)}")
    X, y = features(boards, meta)
    base = np.zeros(len(y))
    for i in range(len(y)):
        bm, bk, wm, wk = (int(v) for v in boards[i])
        base[i] = (popcnt(bm) - popcnt(wm)) * 100
    rng = np.random.RandomState(0)
    idx = rng.permutation(len(y))
    cut = int(0.85 * len(y))
    tr, va = idx[:cut], idx[cut:]
    w0 = init_weights()
    bestK, bestL = None, 1e9
    for K in [60, 80, 100, 130, 170, 220, 300]:
        ev = X[va] @ w0 + base[va]
        l = np.mean((sigmoid(ev / K) - y[va]) ** 2)
        if l < bestL:
            bestL, bestK = l, K
    print(f"K={bestK} init val loss={bestL:.5f}")
    K = bestK
    lam = 1e-4
    w = w0.copy()
    m = np.zeros_like(w)
    v = np.zeros_like(w)
    lr = 0.5
    for epoch in range(400):
        ev = X[tr] @ w + base[tr]
        p = sigmoid(ev / K)
        err = p - y[tr]
        g = X[tr].T @ (2 * err * p * (1 - p) / K) / len(tr) \
            + 2 * lam * (w - w0) / len(w)
        m = 0.9 * m + 0.1 * g
        v = 0.999 * v + 0.001 * g ** 2
        mh = m / (1 - 0.9 ** (epoch + 1))
        vh = v / (1 - 0.999 ** (epoch + 1))
        w -= lr * mh / (np.sqrt(vh) + 1e-8)
        if epoch % 100 == 99:
            evv = X[va] @ w + base[va]
            lv = np.mean((sigmoid(evv / K) - y[va]) ** 2)
            print(f"epoch {epoch+1}: val {lv:.5f}")
    evv = X[va] @ w + base[va]
    lv = np.mean((sigmoid(evv / K) - y[va]) ** 2)
    ev0 = X[va] @ w0 + base[va]
    l0 = np.mean((sigmoid(ev0 / K) - y[va]) ** 2)
    print(f"final val loss: init {l0:.5f} -> tuned {lv:.5f}")
    pm = [0] * 64
    pk = [0] * 64
    for sq in DARK:
        pm[sq] = int(round(w[DIDX[sq]]))
        pk[sq] = int(round(w[32 + DIDX[sq]]))
    print("PM =", pm)
    print("PK =", pk)
    print(f"KV = {w[64]:.1f} RAMP = {w[65]:.3f} MATSCALE/100 = {w[66]:.3f} "
          f"(divisor {100.0/max(w[66],1e-9):.1f}) MOBW = {w[67]:.2f}")
    print("PASSB =", [round(float(x), 1) for x in w[68:76]])
    print(f"BACKRANK = {w[76]:.2f} TEMPO = {w[77]:.2f}")
    np.savez("/tmp/tc-texel2-weights.npz", w=w, pm=np.array(pm), pk=np.array(pk))


if __name__ == "__main__":
    main()
