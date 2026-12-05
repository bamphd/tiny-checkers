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


FW0 = ((7, NA), (9, NH))
FW1 = ((-7, NH), (-9, NA))


def gc(bm, bk, wm, wk, sd, em=None):
    mv = []
    if sd == 0:
        om_, ok, fm, fk = bm, bk, wm, wk
        fw = FW0
        cr = R8
    else:
        om_, ok, fm, fk = wm, wk, bm, bk
        fw = FW1
        cr = R1
    if em is None:
        em = ~(bm | bk | wm | wk) & FU
    foe = fm | fk
    # bit-parallel starter sets: pieces that have at least one jump
    sm = 0
    if om_:
        for d, mk in fw:
            if d > 0:
                mid = ((om_ & mk) << d) & foe
                land = ((mid & mk) << d) & em
                sm |= land >> (2 * d)
            else:
                mid = ((om_ & mk) >> -d) & foe
                land = ((mid & mk) >> -d) & em
                sm |= land << (-2 * d)
    sk = 0
    if ok:
        for d, mk in AD:
            if d > 0:
                mid = ((ok & mk) << d) & foe
                land = ((mid & mk) << d) & em
                sk |= land >> (2 * d)
            else:
                mid = ((ok & mk) >> -d) & foe
                land = ((mid & mk) >> -d) & em
                sk |= land << (-2 * d)
    if not (sm | sk):
        return mv

    def dfs(sq, king, fm_, fk_, em_, path, cv, cmask):
        foe_ = fm_ | fk_
        bit = 1 << sq
        for d, mk in (AD if king else fw):
            if not bit & mk:
                continue
            mid = (bit << d) if d > 0 else (bit >> -d)
            if not mid & foe_ or not mid & mk:
                continue
            land = (mid << d) if d > 0 else (mid >> -d)
            if not land & em_:
                continue
            ls = land.bit_length() - 1
            nc = cv + (300 if mid & fk_ else 100)
            nfm, nfk = fm_ & ~mid, fk_ & ~mid
            nem = (em_ | bit | mid) & ~land
            nmask = cmask | mid
            path.append(ls)
            if not king and land & cr:
                mv.append((tuple(path), nc, nmask, True, king))
            else:
                n0 = len(mv)
                dfs(ls, king, nfm, nfk, nem, path, nc, nmask)
                if len(mv) == n0:
                    mv.append((tuple(path), nc, nmask, False, king))
            path.pop()

    x = sm
    while x:
        l = x & -x
        s0 = l.bit_length() - 1
        dfs(s0, False, fm, fk, em, [s0], 0, 0)
        x ^= l
    x = sk
    while x:
        l = x & -x
        s0 = l.bit_length() - 1
        dfs(s0, True, fm, fk, em, [s0], 0, 0)
        x ^= l
    return mv


def apply(bm, bk, wm, wk, sd, mv):
    path, _, capmask, crowned, wask = mv
    st = 1 << path[0]
    land = 1 << path[-1]
    if sd == 0:
        nbm, nbk = bm & ~st, bk & ~st
        if wask or crowned:
            nbk |= land
        else:
            nbm |= land
        return nbm, nbk, wm & ~capmask, wk & ~capmask
    nwm, nwk = wm & ~st, wk & ~st
    if wask or crowned:
        nwk |= land
    else:
        nwm |= land
    return bm & ~capmask, bk & ~capmask, nwm, nwk


def gq(bm, bk, wm, wk, sd, em=None):
    if em is None:
        em = ~(bm | bk | wm | wk) & FU
    out = []
    if sd == 0:
        men, kings = bm, bk
        fw = FW0
        cr = R8
    else:
        men, kings = wm, wk
        fw = FW1
        cr = R1
    for d, mk in fw:
        tg = (((men & mk) << d) if d > 0 else ((men & mk) >> -d)) & em
        while tg:
            l = tg & -tg
            ts = l.bit_length() - 1
            sq = ts - d
            crowned = bool(l & cr)
            out.append(((sq, ts), 0, 0, crowned, False))
            tg ^= l
    for d, mk in AD:
        tg = (((kings & mk) << d) if d > 0 else ((kings & mk) >> -d)) & em
        while tg:
            l = tg & -tg
            ts = l.bit_length() - 1
            sq = ts - d
            out.append(((sq, ts), 0, 0, False, True))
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
    em = ~(bm | bk | wm | wk) & FU
    caps = gc(bm, bk, wm, wk, sd, em)
    if caps:
        return caps, True
    return gq(bm, bk, wm, wk, sd, em), False


def hasq(bm, bk, wm, wk, sd):
    em = ~(bm | bk | wm | wk) & FU
    if sd == 0:
        men, kings = bm, bk
        if ((men & NA) << 7) & em or ((men & NH) << 9) & em:
            return True
    else:
        men, kings = wm, wk
        if ((men & NH) >> 7) & em or ((men & NA) >> 9) & em:
            return True
    return bool((((kings & NA) << 7) | ((kings & NH) << 9)
                 | ((kings & NH) >> 7) | ((kings & NA) >> 9)) & em)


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


def _zt():
    x = 88172645463325252
    out = []
    for _ in range(257):
        x ^= (x << 13) & FU
        x ^= x >> 7
        x ^= (x << 17) & FU
        out.append(x)
    return out


_Z = _zt()
ZB = [_Z[i * 64:(i + 1) * 64] for i in range(4)]
ZS = _Z[256]


def estate(bm, bk, wm, wk):
    pstb = 0
    x = bm
    while x:
        l = x & -x
        pstb += PM[l.bit_length() - 1]
        x ^= l
    x = bk
    while x:
        l = x & -x
        pstb += PK[l.bit_length() - 1]
        x ^= l
    pstw = 0
    x = wm
    while x:
        l = x & -x
        pstw += PMW[l.bit_length() - 1]
        x ^= l
    x = wk
    while x:
        l = x & -x
        pstw += PKW[l.bit_length() - 1]
        x ^= l
    h = 0
    for board, zt in ((bm, ZB[0]), (bk, ZB[1]), (wm, ZB[2]), (wk, ZB[3])):
        x = board
        while x:
            l = x & -x
            h ^= zt[l.bit_length() - 1]
            x ^= l
    return (bc(bm), bc(bk), bc(wm), bc(wk), pstb, pstw, h)


def leaf(st, nc):
    cbm, cbk, cwm, cwk, pstb, pstw = st[:6]
    nb = cbm + cbk
    nw = cwm + cwk
    kv = KV + (24 - nb - nw) * 3
    mat = (cbm - cwm) * MV + (cbk - cwk) * kv
    s = mat + pstb - pstw
    if mat:
        s += mat * (24 - nb - nw) // 60
    if nc > 20:
        s = s * (40 - nc) // 20 if nc < 40 else 0
    return s


def apply2(bm, bk, wm, wk, sd, mv, st):
    cbm, cbk, cwm, cwk, pstb, pstw, h = st
    path, _, capmask, crowned, wask = mv
    f, t = path[0], path[-1]
    st_bit = 1 << f
    land = 1 << t
    if sd == 0:
        nbm, nbk = bm & ~st_bit, bk & ~st_bit
        if wask or crowned:
            nbk |= land
        else:
            nbm |= land
        nwm, nwk = wm & ~capmask, wk & ~capmask
        h ^= ZB[1 if wask else 0][f] ^ ZB[1 if (wask or crowned) else 0][t]
        if wask:
            pstb += PK[t] - PK[f]
        elif crowned:
            cbm -= 1
            cbk += 1
            pstb += PK[t] - PM[f]
        else:
            pstb += PM[t] - PM[f]
        x = capmask
        while x:
            l = x & -x
            sq = l.bit_length() - 1
            if wk & l:
                cwk -= 1
                pstw -= PKW[sq]
                h ^= ZB[3][sq]
            else:
                cwm -= 1
                pstw -= PMW[sq]
                h ^= ZB[2][sq]
            x ^= l
    else:
        nwm, nwk = wm & ~st_bit, wk & ~st_bit
        if wask or crowned:
            nwk |= land
        else:
            nwm |= land
        nbm, nbk = bm & ~capmask, bk & ~capmask
        h ^= ZB[3 if wask else 2][f] ^ ZB[3 if (wask or crowned) else 2][t]
        if wask:
            pstw += PKW[t] - PKW[f]
        elif crowned:
            cwm -= 1
            cwk += 1
            pstw += PKW[t] - PMW[f]
        else:
            pstw += PMW[t] - PMW[f]
        x = capmask
        while x:
            l = x & -x
            sq = l.bit_length() - 1
            if bk & l:
                cbk -= 1
                pstb -= PK[sq]
                h ^= ZB[1][sq]
            else:
                cbm -= 1
                pstb -= PM[sq]
                h ^= ZB[0][sq]
            x ^= l
    return nbm, nbk, nwm, nwk, (cbm, cbk, cwm, cwk, pstb, pstw, h)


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
KIL2 = {}
HIS = {}
ND = [0]
CAP = 21000
BUDGET = [21000]
MOBW = 2
ASPW = 60
EXT_CAP = 1
HIST_FT = 0
KIL2_ON = 0
PHASE_BUDGET = 0
QS_MARGIN = 0
QS_TT = 0
FUT_MARGIN = 0
BURST = 0


def hk(path):
    return (path[0], path[-1]) if HIST_FT else path


class Abort(Exception):
    pass


def qs(bm, bk, wm, wk, sd, alpha, beta, nc, ply, st, caps=None):
    ND[0] += 1
    if ND[0] > BUDGET[0]:
        raise Abort()
    if nc >= 40:
        return 0
    alpha0 = alpha
    key = None
    if QS_TT:
        key = st[6] ^ (ZS if sd else 0)
        ent = TT.get(key)
        if ent is not None and ent[0] == 0:
            _, flag, es, _ = ent
            if flag == 0:
                return es
            if flag == 1 and es > alpha:
                alpha = es
            elif flag == 2 and es < beta:
                beta = es
            if alpha >= beta:
                return es
    if caps is None:
        caps = gc(bm, bk, wm, wk, sd)
    if not caps:
        e = leaf(st, nc)
        if sd == 1:
            e = -e
        e += md(bm, bk, wm, wk, sd) * MOBW
        if QS_TT:
            TT[key] = (0, 0, e, None)
        return e
    caps.sort(key=lambda m: m[1], reverse=True)
    e0 = None
    if QS_MARGIN:
        e0 = leaf(st, nc)
        if sd == 1:
            e0 = -e0
        e0 += md(bm, bk, wm, wk, sd) * MOBW
    best = -INF
    bp = caps[0][0]
    searched = False
    for mv in caps:
        if QS_MARGIN and searched and e0 + mv[1] + QS_MARGIN <= alpha:
            break
        searched = True
        nbm, nbk, nwm, nwk, nst = apply2(bm, bk, wm, wk, sd, mv, st)
        sc = -qs(nbm, nbk, nwm, nwk, 1 - sd, -beta, -alpha, 0, ply + 1, nst)
        if sc > best:
            best, bp = sc, mv[0]
            if sc > alpha:
                alpha = sc
                if alpha >= beta:
                    break
    if QS_TT:
        flag = 2 if best <= alpha0 else (1 if best >= beta else 0)
        TT[key] = (0, flag, best, bp)
    return best


def om(moves, ttm, ply):
    kil = KIL.get(ply)
    kil2 = KIL2.get(ply) if KIL2_ON else None
    hg = HIS.get

    def key(mv):
        path = mv[0]
        s = mv[1] * 10 + hg(hk(path), 0)
        if path == ttm:
            s += 10 ** 7
        if path == kil:
            s += 10 ** 5
        elif path == kil2:
            s += 5 * 10 ** 4
        return -s
    moves.sort(key=key)
    return moves


def sr(bm, bk, wm, wk, sd, depth, alpha, beta, nc, ply, st):
    ND[0] += 1
    if ND[0] > BUDGET[0]:
        raise Abort()
    if nc >= 40:
        return 0
    key = st[6] ^ (ZS if sd else 0)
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
        return qs(bm, bk, wm, wk, sd, alpha, beta, nc, ply, st,
                  moves if iscap else [])
    if FUT_MARGIN and depth == 1 and not iscap:
        e0 = leaf(st, nc)
        if sd == 1:
            e0 = -e0
        e0 += md(bm, bk, wm, wk, sd) * MOBW
        if e0 + FUT_MARGIN <= alpha:
            return e0
    moves = om(moves, ttm, ply)
    best = -INF
    bp = moves[0][0]
    a = alpha
    for i, mv in enumerate(moves):
        path = mv[0]
        nbm, nbk, nwm, nwk, nst = apply2(bm, bk, wm, wk, sd, mv, st)
        nnc = 0 if iscap else nc + 1
        ext = 0
        if path[-1] // 8 == (7 if sd == 0 else 0) and (1 << path[0]) & (bm if sd == 0 else wm):
            ext = 1
        if iscap and EXT_CAP:
            ext = 1
        if i == 0:
            sc = -sr(nbm, nbk, nwm, nwk, 1 - sd, depth - 1 + ext, -beta, -a, nnc, ply + 1, nst)
        else:
            sc = -sr(nbm, nbk, nwm, nwk, 1 - sd, depth - 1 + ext, -a - 1, -a, nnc, ply + 1, nst)
            if a < sc < beta:
                sc = -sr(nbm, nbk, nwm, nwk, 1 - sd, depth - 1 + ext, -beta, -a, nnc, ply + 1, nst)
        if sc > best:
            best, bp = sc, path
            if sc > a:
                a = sc
                if a >= beta:
                    if not iscap:
                        if KIL2_ON and KIL.get(ply) != path:
                            KIL2[ply] = KIL.get(ply)
                        KIL[ply] = path
                        k = hk(path)
                        HIS[k] = HIS.get(k, 0) + depth * depth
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
    BUDGET[0] = CAP
    if PHASE_BUDGET:
        np_ = bc(bm | bk | wm | wk)
        if np_ <= 6:
            BUDGET[0] = CAP * 3
        elif np_ <= 10:
            BUDGET[0] = CAP * 2
    base_budget = BUDGET[0]
    if len(TT) > 500000:
        TT.clear()
    bp = moves[0][0]
    st0 = estate(bm, bk, wm, wk)
    depth = 1
    ps = 0
    while depth <= 40:
        try:
            if depth >= 4:
                lo, hi = ps - ASPW, ps + ASPW
            else:
                lo, hi = -INF, INF
            while True:
                alpha = lo
                cb, cs = bp, -INF
                for mv in om(list(moves), bp, 0):
                    path = mv[0]
                    nbm, nbk, nwm, nwk, nst = apply2(bm, bk, wm, wk, sd, mv, st0)
                    nnc = 0 if iscap else nc + 1
                    sc = -sr(nbm, nbk, nwm, nwk, 1 - sd, depth - 1, -hi, -alpha, nnc, 1, nst)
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
            if BURST and cb != bp and depth >= 4:
                BUDGET[0] = int(base_budget * 1.5)
            bp = cb
            ps = cs
            depth += 1
            if ND[0] > BUDGET[0] // 2:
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
        TT.clear()
        KIL.clear()
        KIL2.clear()
        HIS.clear()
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
