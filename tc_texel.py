# Texel tuning: fit PM/PK/KV/ramp/mobility weights to self-play results.
# Model: P(black) = sigmoid(eval / K), eval linear in features (black-white).
# MV fixed at 100 (scale anchor). L2 pull toward initial weights.
# Usage: python3 tc_texel.py /tmp/tc-data-a.npz /tmp/tc-data-b.npz
import sys

import numpy as np

NA = 0xFEFEFEFEFEFEFEFE
NH = 0x7F7F7F7F7F7F7F7F
FU = 0xFFFFFFFFFFFFFFFF


def mir(sq):
    return (7 - sq // 8) * 8 + sq % 8


# dark squares in engine bit order (sq where (r+f)%2==0)
DARK = [sq for sq in range(64) if (sq // 8 + sq % 8) % 2 == 0]
DIDX = {sq: i for i, sq in enumerate(DARK)}


def popcnt(x):
    return bin(x).count("1")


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
    # params: PM[32], PK[32], KV, RAMP (king ramp per missing piece),
    #         MATSCALE (material advantage scaling), MOBW
    X = np.zeros((n, 32 + 32 + 4))
    y = meta[:, 2]
    for i in range(n):
        bm, bk, wm, wk = (int(v) for v in boards[i])
        cbm, cbk, cwm, cwk = popcnt(bm), popcnt(bk), popcnt(wm), popcnt(wk)
        nb, nw = cbm + cbk, cwm + cwk
        for sq in DARK:
            bit = 1 << sq
            msq = mir(sq)
            mbit = 1 << msq
            if bm & bit:
                X[i, DIDX[sq]] += 1
            if wm & mbit:
                X[i, DIDX[sq]] -= 1
            if bk & bit:
                X[i, 32 + DIDX[sq]] += 1
            if wk & mbit:
                X[i, 32 + DIDX[sq]] -= 1
        X[i, 64] = cbk - cwk                       # KV
        X[i, 65] = (cbk - cwk) * (24 - nb - nw)    # RAMP
        mat = (cbm - cwm) * 100 + (cbk - cwk) * 175
        X[i, 66] = mat * (24 - nb - nw) / 100.0    # MATSCALE (scaled)
        X[i, 67] = mobility(bm, bk, wm, wk)        # MOBW
    return X, y


def init_weights():
    # current engine PM/PK on dark squares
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
    w = np.zeros(68)
    for sq in DARK:
        w[DIDX[sq]] = pm[sq]
        w[32 + DIDX[sq]] = pk[sq]
    w[64] = 175.0   # KV
    w[65] = 3.0     # RAMP
    w[66] = 100.0 / 60.0  # MATSCALE: engine mat*(24-n)/60 with feature /100
    w[67] = 2.0     # MOBW
    return w


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def loss_grad(w, X, y, K, w0, lam):
    ev = X @ w
    p = sigmoid(ev / K)
    err = p - y
    loss = np.mean(err ** 2) + lam * np.mean((w - w0) ** 2)
    g = X.T @ (2 * err * p * (1 - p) / K) / len(y) + 2 * lam * (w - w0) / len(w)
    return loss, g


def main():
    boards, metas = [], []
    for path in sys.argv[1:]:
        d = np.load(path)
        boards.append(d["boards"])
        metas.append(d["meta"])
    boards = np.concatenate(boards)
    meta = np.concatenate(metas)
    # filter nc<=20 (draw scaling region excluded)
    keep = meta[:, 1] <= 20
    boards, meta = boards[keep], meta[keep]
    print(f"positions: {len(boards)}")
    X, y = features(boards, meta)
    # material base (fixed MV=100) added to eval outside tuned weights:
    base = np.zeros(len(y))
    for i in range(len(y)):
        bm, bk, wm, wk = (int(v) for v in boards[i])
        base[i] = (popcnt(bm) - popcnt(wm)) * 100
    Xb = np.column_stack([X, base])  # last col fixed weight 1
    rng = np.random.RandomState(0)
    idx = rng.permutation(len(y))
    cut = int(0.85 * len(y))
    tr, va = idx[:cut], idx[cut:]
    w0 = init_weights()
    # tune K on init weights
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
    # Adam
    m = np.zeros_like(w)
    v = np.zeros_like(w)
    lr = 0.5
    for epoch in range(300):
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
        if epoch % 50 == 49:
            evv = X[va] @ w + base[va]
            lv = np.mean((sigmoid(evv / K) - y[va]) ** 2)
            evt = X[tr] @ w + base[tr]
            lt = np.mean((sigmoid(evt / K) - y[tr]) ** 2)
            print(f"epoch {epoch+1}: train {lt:.5f} val {lv:.5f}")
    evv = X[va] @ w + base[va]
    lv = np.mean((sigmoid(evv / K) - y[va]) ** 2)
    ev0 = X[va] @ w0 + base[va]
    l0 = np.mean((sigmoid(ev0 / K) - y[va]) ** 2)
    print(f"final val loss: init {l0:.5f} -> tuned {lv:.5f}")
    # emit engine tables
    pm = [0] * 64
    pk = [0] * 64
    for sq in DARK:
        pm[sq] = int(round(w[DIDX[sq]]))
        pk[sq] = int(round(w[32 + DIDX[sq]]))
    print("PM =", pm)
    print("PK =", pk)
    print(f"KV = {w[64]:.1f} RAMP = {w[65]:.3f} MATSCALE/100 = {w[66]:.3f} "
          f"(engine divisor {100.0/max(w[66],1e-9):.1f}) MOBW = {w[67]:.2f}")
    np.savez("/tmp/tc-texel-weights.npz", w=w, pm=np.array(pm), pk=np.array(pk))


if __name__ == "__main__":
    main()
