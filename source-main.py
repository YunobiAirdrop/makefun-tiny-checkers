# tiny-checkers candidate v4: English draughts engine. Fixed node
# budget, never a clock. TT/killers/history persist across a game's
# moves; piece lists (PL) make gen/scans iterate only the side's
# pieces. Vs the submitted engine: (1) persistent TT/killers/history;
# (2) faster generation via piece lists + jump table + cheap scans
# (~1.5x NPS); (3) more aggressive LMR (r=1 from move 3, r=2 at
# depth>=5 from move 5, r=3 at depth>=8 from move 9 -- depth@26k
# 12.2 vs 10.7, nodes-to-depth-10 -39%); (4) opponent-aware budgets
# (half vs depth-4 and below, full vs depth-6, x1.2 vs depth-8+).
# Base caps are the v2 candidate's (proven ~230 s trial clock).

import json, os, random, sys, urllib.request
from bisect import insort

ENV_URL = os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL is not set")


def _tables():
    nbr = []
    for i in range(32):
        r, k = divmod(i, 4)
        f = 2 * k + (r & 1)
        row = []
        for df, dr in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
            nf, nr = f + df, r + dr
            row.append(nr * 4 + nf // 2 if 0 <= nf < 8 and 0 <= nr < 8 else -1)
        nbr.append(tuple(row))
    return tuple(nbr)


NBR = _tables()
JMPT = tuple(
    tuple((NBR[i][d], NBR[NBR[i][d]][d] if NBR[i][d] >= 0 else -1)
          for d in range(4))
    for i in range(32)
)
NAME = tuple("abcdefgh"[2 * (i % 4) + (i // 4 & 1)] + str(i // 4 + 1) for i in range(32))
MP = (6, 9, 9, 6, 4, 7, 7, 4, 6, 10, 10, 6, 8, 13, 13, 8,
           11, 17, 17, 11, 16, 23, 23, 16, 26, 34, 34, 26, 0, 0, 0, 0)
KP = (0, 3, 3, 0, 3, 7, 7, 3, 3, 9, 9, 3, 5, 12, 12, 5,
            5, 12, 12, 5, 3, 9, 9, 3, 3, 7, 7, 3, 0, 3, 3, 0)
MV, KV = 100, 305
_rng = random.Random(0xC4EC)
gr = _rng.getrandbits
ZOB = tuple(tuple(gr(64) for _ in range(5)) for _ in range(32))
ZS = gr(64)


def _jumps(B, i, p, side, path, caps, out):
    dirs = (0, 1, 2, 3) if p in (2, 4) else ((0, 1) if side == 0 else (2, 3))
    grew = False
    for d in dirs:
        mid, land = JMPT[i][d]
        if land < 0:
            continue
        q = B[mid]
        if q == 0 or (q < 3) == (side == 0) or B[land] != 0:
            continue
        B[i] = 0
        B[mid] = 0
        B[land] = p
        grew = True
        if land >= 28 if side == 0 else land < 4:
            out.append((path + (land,), caps + (mid,)))
        else:
            _jumps(B, land, p, side, path + (land,), caps + (mid,), out)
        B[i] = p
        B[mid] = q
        B[land] = 0
    if not grew and len(path) > 1:
        out.append((path, caps))


def _scan(B, side, jump):
    black = side == 0
    for i in PL[side]:
        p = B[i]
        ds = (0, 1, 2, 3) if p in (2, 4) else ((0, 1) if black else (2, 3))
        for d in ds:
            if jump:
                mid, land = JMPT[i][d]
                if land < 0:
                    continue
                q = B[mid]
                if q and (q < 3) != black and B[land] == 0:
                    return True
            else:
                to = NBR[i][d]
                if to >= 0 and B[to] == 0:
                    return True
    return False


def gen(B, side):
    moves = []
    jumpers = []
    black = side == 0
    for i in PL[side]:
        p = B[i]
        nbr_i = NBR[i]
        jmpt_i = JMPT[i]
        ds = (0, 1, 2, 3) if p in (2, 4) else ((0, 1) if black else (2, 3))
        can_jump = False
        for d in ds:
            to = nbr_i[d]
            if to >= 0 and B[to] == 0:
                moves.append(((i, to), ()))
            mid, land = jmpt_i[d]
            if land >= 0:
                q = B[mid]
                if q and (q < 3) != black and B[land] == 0:
                    can_jump = True
        if can_jump:
            jumpers.append((i, p))
    if jumpers:
        caps = []
        for i, p in jumpers:
            _jumps(B, i, p, side, (i,), (), caps)
        return caps
    return moves


H = 0  # zobrist hash of board + side to move
UNDO = []
PL = [[], []]


def do(B, move, side):
    global H
    path, caps = move
    src, dst = path[0], path[-1]
    p = B[src]
    taken = [B[c] for c in caps]
    H ^= ZOB[src][p]
    B[src] = 0
    own = PL[side]
    foe = PL[1 - side]
    own.remove(src)
    insort(own, dst)
    for c, q in zip(caps, taken):
        H ^= ZOB[c][q]
        B[c] = 0
        foe.remove(c)
    placed = p
    if p == 1 and dst >= 28:
        placed = 2
    elif p == 3 and dst < 4:
        placed = 4
    B[dst] = placed
    H ^= ZOB[dst][placed] ^ ZS
    UNDO.append((move, taken, p, placed))


def undo(B):
    global H
    move, taken, p, placed = UNDO.pop()
    path, caps = move
    src, dst = path[0], path[-1]
    side = 0 if p < 3 else 1
    H ^= ZOB[dst][placed] ^ ZS
    B[dst] = 0
    B[src] = p
    H ^= ZOB[src][p]
    own = PL[side]
    foe = PL[1 - side]
    own.remove(dst)
    insort(own, src)
    for c, q in zip(caps, taken):
        B[c] = q
        H ^= ZOB[c][q]
        insort(foe, c)


def ev(B, side):
    mat = pst = pieces = 0
    for i in range(32):
        p = B[i]
        if p == 1:
            mat += MV
            pst += MP[i]
            pieces += 1
        elif p == 2:
            mat += KV
            pst += KP[i]
            pieces += 1
            for nb in NBR[i]:
                if nb >= 0 and B[nb] == 0:
                    pst += 2
        elif p == 3:
            mat -= MV
            pst -= MP[31 - i]
            pieces += 1
        elif p == 4:
            mat -= KV
            pst -= KP[31 - i]
            pieces += 1
            for nb in NBR[i]:
                if nb >= 0 and B[nb] == 0:
                    pst -= 2
    if pieces <= 14:
        mat = mat * (28 - pieces) // 14
    s = mat + pst
    return s if side == 0 else -s


INF = 10 ** 7; MATE = 10 ** 6
NODES = 0; BUDGET = 6000
TT = {}
KILL = [[None, None] for _ in range(128)]
HIST = [0] * 1024


class Abort(Exception):
    pass


def order(B, moves, tt_move, ply):
    if len(moves) == 1:
        return moves
    scored = []
    ap = scored.append
    for m in moves:
        path, caps = m
        if m == tt_move:
            sc = 1 << 30
        elif caps:
            v = sum(KV if B[c] in (2, 4) else MV for c in caps)
            sc = (1 << 20) + (v << 4) - (KV if B[path[0]] in (2, 4) else MV)
        else:
            k = KILL[ply if ply < 128 else 127]
            if m == k[0]:
                sc = 1 << 18
            elif m == k[1]:
                sc = 1 << 17
            else:
                sc = HIST[(path[0] << 5) + path[-1]]
        ap((sc, m))
    scored.sort(key=lambda t: -t[0])
    return [m for _, m in scored]


def qs(B, side, alpha, beta, ply, ncap):
    global NODES
    _gen, _do, _undo, _order, _ev = gen, do, undo, order, ev
    NODES += 1
    if NODES >= BUDGET:
        raise Abort()
    if ncap >= 40:
        return 0
    if not _scan(B, side, 1):
        if not _scan(B, side, 0):
            return -MATE + ply
        return _ev(B, side)
    best = -INF
    for m in _order(B, _gen(B, side), None, ply):
        _do(B, m, side)
        s = -qs(B, 1 - side, -beta, -alpha, ply + 1, 0)
        _undo(B)
        if s > best:
            best = s
        if s > alpha:
            alpha = s
        if alpha >= beta:
            break
    return best


def search(B, side, depth, alpha, beta, ply, ncap):
    global NODES
    _gen, _do, _undo, _order, _qs = gen, do, undo, order, qs
    _TTget = TT.get
    NODES += 1
    if NODES >= BUDGET:
        raise Abort()
    if ncap >= 40:
        return 0
    if depth <= 0:
        return _qs(B, side, alpha, beta, ply, ncap)
    ent = _TTget(H)
    tt_move = None
    if ent is not None:
        ed, ef, es, em = ent
        tt_move = em
        if ed >= depth and ply > 0:
            if ef == 0:
                return es
            if ef == 1:
                alpha = max(alpha, es)
            elif es < beta:
                beta = es
            if alpha >= beta:
                return es
    moves = _gen(B, side)
    if not moves:
        return -MATE + ply
    best = -INF
    best_move = None
    a0 = alpha
    for idx, m in enumerate(_order(B, moves, tt_move, ply)):
        _do(B, m, side)
        nxt = 0 if m[1] else ncap + 1
        if idx == 0:
            s = -search(B, 1 - side, depth - 1, -beta, -alpha, ply + 1, nxt)
        else:
            if depth >= 8 and idx >= 8 and not m[1]:
                r = 3
            elif depth >= 5 and idx >= 4 and not m[1]:
                r = 2
            elif depth >= 3 and idx >= 2 and not m[1]:
                r = 1
            else:
                r = 0
            s = -search(B, 1 - side, depth - 1 - r, -alpha - 1, -alpha, ply + 1, nxt)
            if r and s > alpha:
                s = -search(B, 1 - side, depth - 1, -alpha - 1, -alpha, ply + 1, nxt)
            if s > alpha and s < beta:
                s = -search(B, 1 - side, depth - 1, -beta, -alpha, ply + 1, nxt)
        _undo(B)
        if s > best:
            best = s
            best_move = m
        if s > alpha:
            alpha = s
        if alpha >= beta:
            if not m[1]:
                k = KILL[ply if ply < 128 else 127]
                if k[0] != m:
                    k[1] = k[0]
                    k[0] = m
                HIST[(m[0][0] << 5) + m[0][-1]] += depth * depth
            break
    flag = 2 if best <= a0 else (1 if best >= beta else 0)
    TT[H] = (depth, flag, best, best_move)
    return best


def new_game():
    TT.clear()
    for k in KILL:
        k[0] = k[1] = None
    HIST[:] = [0] * 1024


def choose(B, side, ncap, budget):
    # PL is re-synced from the board handed in (an aborted search
    # unwinds without undoing its path).
    global NODES, BUDGET, H
    PL[0] = [i for i in range(32) if B[i] in (1, 2)]
    PL[1] = [i for i in range(32) if B[i] in (3, 4)]
    BUDGET = budget
    moves = gen(B, side)
    if not moves:
        return None
    if len(moves) == 1:
        return moves[0]
    if len(TT) > 500000:
        TT.clear()
    H = 0
    for i, p in enumerate(B):
        if p:
            H ^= ZOB[i][p]
    if side == 1:
        H ^= ZS
    NODES = 0
    chosen = moves[0]
    depth = 1
    try:
        while depth <= 64:
            search(B, side, depth, -INF, INF, 0, ncap)
            ent = TT.get(H)
            if ent is not None and ent[3] is not None:
                chosen = ent[3]
            depth += 1
            if NODES >= BUDGET:
                break
    except Abort:
        pass
    return chosen


def budget(B, ncap=0, opp=0):
    # Base caps = v2's (proven ~230 s trial clock); LMR3 depth is the
    # strength lever, not bigger caps. Opponent-aware: half vs <=911,
    # full vs depth-6, x1.2 vs depth-8+.
    pieces = sum(p != 0 for p in B)
    b = 30000 if pieces <= 8 else 22000 if pieces <= 12 else 24000 if pieces <= 16 else 26000
    if opp:
        if opp <= 911:
            b //= 2
        elif opp > 1087:
            b = b * 6 // 5
    if ncap >= 16:
        b //= 2
    return b


def post(path, body):
    req = urllib.request.Request(ENV_URL + path, data=json.dumps(body).encode(), headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req) as res:
            return json.load(res)
    except Exception as e:
        sys.exit(f"{path}: {e}")


def parse_pos(position):
    fields = position.split()
    B = [0] * 32
    PL[0] = []
    PL[1] = []
    for i, ch in enumerate(fields[0]):
        p = {"b": 1, "B": 2, "w": 3, "W": 4}.get(ch)
        if p:
            B[i] = p
            PL[0 if p < 3 else 1].append(i)
    return B, (0 if fields[1] == "b" else 1), (int(fields[2]) if len(fields) > 2 else 0)


def mname(move):
    return "".join(NAME[i] for i in move[0])


def main():
    while True:
        g = post("/game", {})
        if g["status"] == "done":
            print("done", g.get("wins"), g.get("draws"), g.get("losses"), file=sys.stderr)
            return
        new_game()
        while g["status"] == "your_move":
            B, side, ncap = parse_pos(g["position"])
            mv = choose(B, side, ncap, budget(B, ncap, g.get("opponent_rating") or 0))
            if mv is None:
                post("/resign", {"game": g["game"]})
                break
            name = mname(mv)
            legal = g.get("legal_moves") or [name]
            if name not in legal:
                name = legal[0]
            g = post("/move", {"game": g["game"], "move": name})


if __name__ == "__main__":
    main()
