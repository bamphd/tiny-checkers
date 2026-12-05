import json
import os
import sys
import urllib.error
import urllib.request

NA = 0xFEFEFEFEFEFEFEFE
NH = 0x7F7F7F7F7F7F7F7F
FU = 0xFFFFFFFFFFFFFFFF
R8 = 0xFF00000000000000
R1 = 0xFF
FL = "abcdefgh"
bc = int.bit_count
AD = [(7, NA), (9, NH), (-7, NH), (-9, NA)]


def bits(b):
    while b:
        l = b & -b
        yield l.bit_length() - 1
        b ^= l


def gc(bm, bk, wm, wk, sd):
    mv = []
    if sd == 0:
        om_, ok, fm, fk = bm, bk, wm, wk
        fw = [(7, NA), (9, NH)]
        cr = R8
    else:
        om_, ok, fm, fk = wm, wk, bm, bk
        fw = [(-7, NH), (-9, NA)]
        cr = R1
    em = ~(bm | bk | wm | wk) & FU

    def emit(path, nfm, nfk, nc, crowned, ls, wask):
        st, land = 1 << path[0], 1 << ls
        if sd == 0:
            nbm, nbk = bm & ~st, bk & ~st
            if wask or crowned:
                nbk |= land
            else:
                nbm |= land
            mv.append((path, nbm, nbk, nfm, nfk, nc))
        else:
            nwm, nwk = wm & ~st, wk & ~st
            if wask or crowned:
                nwk |= land
            else:
                nwm |= land
            mv.append((path, nfm, nfk, nwm, nwk, nc))

    def dfs(sq, king, fm_, fk_, em_, path, cv):
        foe = fm_ | fk_
        bit = 1 << sq
        for d, mk in (AD if king else fw):
            if not bit & mk:
                continue
            mid = (bit << d) if d > 0 else (bit >> -d)
            if not mid & foe or not mid & mk:
                continue
            land = (mid << d) if d > 0 else (mid >> -d)
            if not land & em_:
                continue
            ls = land.bit_length() - 1
            nc = cv + (300 if mid & fk_ else 100)
            nfm, nfk = fm_ & ~mid, fk_ & ~mid
            nem = (em_ | bit | mid) & ~land
            if not king and land & cr:
                emit(path + (ls,), nfm, nfk, nc, True, ls, king)
            else:
                n0 = len(mv)
                dfs(ls, king, nfm, nfk, nem, path + (ls,), nc)
                if len(mv) == n0:
                    emit(path + (ls,), nfm, nfk, nc, False, ls, king)

    x = om_
    while x:
        l = x & -x
        dfs(l.bit_length() - 1, False, fm, fk, em, (l.bit_length() - 1,), 0)
        x ^= l
    x = ok
    while x:
        l = x & -x
        dfs(l.bit_length() - 1, True, fm, fk, em, (l.bit_length() - 1,), 0)
        x ^= l
    return mv


def gq(bm, bk, wm, wk, sd):
    em = ~(bm | bk | wm | wk) & FU
    out = []
    if sd == 0:
        men, kings = bm, bk
        fw = [(7, NA), (9, NH)]
        cr = R8
    else:
        men, kings = wm, wk
        fw = [(-7, NH), (-9, NA)]
        cr = R1
    for d, mk in fw:
        tg = (((men & mk) << d) if d > 0 else ((men & mk) >> -d)) & em
        while tg:
            l = tg & -tg
            ts = l.bit_length() - 1
            sq = ts - d
            crowned = bool(l & cr)
            if sd == 0:
                out.append(((sq, ts), bm & ~(1 << sq) if crowned else (bm & ~(1 << sq)) | l,
                            bk | l if crowned else bk, wm, wk, 0))
            else:
                out.append(((sq, ts), bm, bk,
                            wm & ~(1 << sq) if crowned else (wm & ~(1 << sq)) | l,
                            wk | l if crowned else wk, 0))
            tg ^= l
    for d, mk in AD:
        tg = (((kings & mk) << d) if d > 0 else ((kings & mk) >> -d)) & em
        while tg:
            l = tg & -tg
            ts = l.bit_length() - 1
            sq = ts - d
            if sd == 0:
                out.append(((sq, ts), bm, (bk & ~(1 << sq)) | l, wm, wk, 0))
            else:
                out.append(((sq, ts), bm, bk, wm, (wk & ~(1 << sq)) | l, 0))
            tg ^= l
    return out


def hc(bm, bk, wm, wk, sd):
    em = ~(bm | bk | wm | wk) & FU
    if sd == 0:
        men, kings, foe = bm, bk, wm | wk
        for d, mk in ((7, NA), (9, NH)):
            mid = ((men & mk) << d) & foe
            if ((mid & mk) << d) & em:
                return True
    else:
        men, kings, foe = wm, wk, bm | bk
        for d, mk in ((-7, NH), (-9, NA)):
            mid = ((men & mk) >> -d) & foe
            if ((mid & mk) >> -d) & em:
                return True
    for d, mk in ((7, NA), (9, NH)):
        mid = ((kings & mk) << d) & foe
        if ((mid & mk) << d) & em:
            return True
    for d, mk in ((-7, NH), (-9, NA)):
        mid = ((kings & mk) >> -d) & foe
        if ((mid & mk) >> -d) & em:
            return True
    return False


def gm(bm, bk, wm, wk, sd):
    if hc(bm, bk, wm, wk, sd):
        return gc(bm, bk, wm, wk, sd), True
    return gq(bm, bk, wm, wk, sd), False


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


PM = _pm()
PK = _pk()
MV, KV = 100, 175


def mir(sq):
    return (7 - sq // 8) * 8 + sq % 8


PMW = [PM[mir(sq)] for sq in range(64)]
PKW = [PK[mir(sq)] for sq in range(64)]


def ev(bm, bk, wm, wk, nc=0):
    s = 0
    cbm, cbk, cwm, cwk = bc(bm), bc(bk), bc(wm), bc(wk)
    nb = cbm + cbk
    nw = cwm + cwk
    kv = KV + (24 - nb - nw) * 3
    pm, pk, pmw, pkw = PM, PK, PMW, PKW
    x = bm
    while x:
        l = x & -x
        s += MV + pm[l.bit_length() - 1]
        x ^= l
    x = bk
    while x:
        l = x & -x
        s += kv + pk[l.bit_length() - 1]
        x ^= l
    x = wm
    while x:
        l = x & -x
        s -= MV + pmw[l.bit_length() - 1]
        x ^= l
    x = wk
    while x:
        l = x & -x
        s -= kv + pkw[l.bit_length() - 1]
        x ^= l
    mat = (cbm - cwm) * MV + (cbk - cwk) * kv
    if mat:
        s += mat * (24 - nb - nw) // 60
    if nc > 20:
        s = s * (40 - nc) // 20 if nc < 40 else 0
    return s


def md(bm, bk, wm, wk, sd):
    em = ~(bm | bk | wm | wk) & FU
    bmob = bc(((bm & NA) << 7) & em) + bc(((bm & NH) << 9) & em)
    wmob = bc(((wm & NH) >> 7) & em) + bc(((wm & NA) >> 9) & em)
    for kings, acc in ((bk, "b"), (wk, "w")):
        n = (bc(((kings & NA) << 7) & em) + bc(((kings & NH) << 9) & em)
             + bc(((kings & NH) >> 7) & em) + bc(((kings & NA) >> 9) & em))
        if acc == "b":
            bmob += n
        else:
            wmob += n
    return (bmob - wmob) if sd == 0 else (wmob - bmob)


INF = 10 ** 9
MATE = 100000
TT = {}
KIL = {}
HIS = {}
ND = [0]
CAP = 15000
MOBW = 2


class Abort(Exception):
    pass


def qs(bm, bk, wm, wk, sd, alpha, beta, nc, ply):
    ND[0] += 1
    if ND[0] > CAP:
        raise Abort()
    if nc >= 40:
        return 0
    caps = gc(bm, bk, wm, wk, sd) if hc(bm, bk, wm, wk, sd) else []
    if not caps:
        e = ev(bm, bk, wm, wk, nc)
        if sd == 1:
            e = -e
        e += md(bm, bk, wm, wk, sd) * MOBW
        return e
    best = -INF
    for mv in caps:
        _, nbm, nbk, nwm, nwk, _ = mv
        sc = -qs(nbm, nbk, nwm, nwk, 1 - sd, -beta, -alpha, 0, ply + 1)
        if sc > best:
            best = sc
            if sc > alpha:
                alpha = sc
                if alpha >= beta:
                    break
    return best


def om(moves, ttm, ply):
    def key(mv):
        path = mv[0]
        s = mv[5] * 10
        if ttm is not None and path == ttm:
            s += 10 ** 7
        if KIL.get(ply) == path:
            s += 10 ** 5
        s += HIS.get(path, 0)
        return -s
    moves.sort(key=key)
    return moves


def sr(bm, bk, wm, wk, sd, depth, alpha, beta, nc, ply):
    ND[0] += 1
    if ND[0] > CAP:
        raise Abort()
    if nc >= 40:
        return 0
    key = (bm, bk, wm, wk, sd)
    ent = TT.get(key)
    ttm = None
    if ent is not None:
        ed, flag, es, ttm = ent
        if ed >= depth and ply > 0:
            if flag == 0:
                return es
            if flag == 1 and es > alpha:
                alpha = es
            elif flag == 2 and es < beta:
                beta = es
            if alpha >= beta:
                return es
    moves, iscap = gm(bm, bk, wm, wk, sd)
    if not moves:
        return -MATE + ply
    if depth <= 0:
        return qs(bm, bk, wm, wk, sd, alpha, beta, nc, ply)
    moves = om(moves, ttm, ply)
    best = -INF
    bp = moves[0][0]
    a = alpha
    for i, mv in enumerate(moves):
        path, nbm, nbk, nwm, nwk, _ = mv
        nnc = 0 if iscap else nc + 1
        ext = 0
        if path[-1] // 8 == (7 if sd == 0 else 0) and (1 << path[0]) & (bm if sd == 0 else wm):
            ext = 1
        if i == 0:
            sc = -sr(nbm, nbk, nwm, nwk, 1 - sd, depth - 1 + ext, -beta, -a, nnc, ply + 1)
        else:
            sc = -sr(nbm, nbk, nwm, nwk, 1 - sd, depth - 1 + ext, -a - 1, -a, nnc, ply + 1)
            if a < sc < beta:
                sc = -sr(nbm, nbk, nwm, nwk, 1 - sd, depth - 1 + ext, -beta, -a, nnc, ply + 1)
        if sc > best:
            best, bp = sc, path
            if sc > a:
                a = sc
                if a >= beta:
                    if not iscap:
                        KIL[ply] = path
                        HIS[path] = HIS.get(path, 0) + depth * depth
                    break
    if best <= alpha:
        flag = 2
    elif best >= beta:
        flag = 1
    else:
        flag = 0
    TT[key] = (depth, flag, best, bp)
    return best


def cm(bm, bk, wm, wk, sd, nc):
    moves, iscap = gm(bm, bk, wm, wk, sd)
    if len(moves) == 1:
        return moves[0][0]
    ND[0] = 0
    bp = moves[0][0]
    depth = 1
    ps = 0
    while depth <= 40:
        try:
            if depth >= 4:
                lo, hi = ps - 60, ps + 60
            else:
                lo, hi = -INF, INF
            while True:
                alpha = lo
                cb, cs = bp, -INF
                for mv in om(list(moves), bp, 0):
                    path, nbm, nbk, nwm, nwk, _ = mv
                    nnc = 0 if iscap else nc + 1
                    sc = -sr(nbm, nbk, nwm, nwk, 1 - sd, depth - 1, -hi, -alpha, nnc, 1)
                    if sc > cs:
                        cs, cb = sc, path
                        if sc > alpha:
                            alpha = sc
                if cs <= lo and lo > -INF:
                    lo = -INF
                    continue
                if cs >= hi and hi < INF:
                    hi = INF
                    continue
                break
            bp = cb
            ps = cs
            depth += 1
            if ND[0] > CAP // 2:
                break
        except Abort:
            break
    return bp


ENV_URL = os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL is not set")


def po(path, body):
    req = urllib.request.Request(
        ENV_URL + path,
        data=json.dumps(body).encode(),
        headers={"content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        sys.exit(f"{path}: HTTP {e.code} {e.read().decode(errors='replace')}")


def pp(position):
    parts = position.split()
    bm = bk = wm = wk = 0
    for i, ch in enumerate(parts[0]):
        rank = i // 4
        file = (i % 4) * 2 + rank % 2
        bit = 1 << (rank * 8 + file)
        if ch == "b":
            bm |= bit
        elif ch == "B":
            bk |= bit
        elif ch == "w":
            wm |= bit
        elif ch == "W":
            wk |= bit
    sd = 0 if parts[1] == "b" else 1
    nc = int(parts[2]) if len(parts) > 2 else 0
    return bm, bk, wm, wk, sd, nc


def ms(path):
    return "".join(FL[sq % 8] + str(sq // 8 + 1) for sq in path)


def main():
    while True:
        g = po("/game", {})
        if g["status"] == "done":
            break
        while g["status"] == "your_move":
            bm, bk, wm, wk, sd, nc = pp(g["position"])
            mv = ms(cm(bm, bk, wm, wk, sd, nc))
            if mv not in g["legal_moves"]:
                mv = g["legal_moves"][0]
            g = po("/move", {"game": g["game"], "move": mv})
        print(f"game {g['game']}: {g['outcome']} by {g['reason']}", file=sys.stderr)
    print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost", file=sys.stderr)


if __name__ == "__main__":
    main()
