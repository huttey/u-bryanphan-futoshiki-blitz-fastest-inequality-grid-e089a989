import os
import sys

# Domain of a cell is a bitmask: bit (v - 1) set means value v is possible.
# Lookup tables for every mask up to 8 bits keep propagation branch-light.
_POP = [bin(i).count("1") for i in range(256)]
_MIN = [(i & -i).bit_length() if i else 0 for i in range(256)]
_MAX = [i.bit_length() for i in range(256)]
# _ABOVE[m]: values > m.  _BELOW[b]: values < b.
_ABOVE = [0xFF & ~((1 << m) - 1) for m in range(9)]
_BELOW = [(1 << (b - 1)) - 1 if b else 0 for b in range(9)]
_DIGITS = ("", "1", "2", "3", "4", "5", "6", "7", "8")
_GEOMETRY = {}


def _geometry(n):
    g = _GEOMETRY.get(n)
    if g is None:
        peers = []
        for r in range(n):
            base = r * n
            for c in range(n):
                lst = [base + j for j in range(n) if j != c]
                lst += [i * n + c for i in range(n) if i != r]
                peers.append(tuple(lst))
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        g = (tuple(peers), tuple(units))
        _GEOMETRY[n] = g
    return g


def _propagate(dom, queue, peers, succ, pred):
    """Queue-driven propagation. Returns False on contradiction.

    A cell is (re)queued only when it becomes a singleton or one of its
    bounds moves, since those are the only changes that can force others:
    a singleton leaves its row/column, and for a < b the bound of each
    side trims the other (b > min(a), a < max(b)) -- including the ends,
    so b loses 1 when min(a) is 1 and a loses N when max(b) is N, which
    carries longest-chain bounds through empty cells.
    """
    inq = bytearray(len(dom))
    for x in queue:
        inq[x] = 1
    minv = _MIN
    maxv = _MAX
    while queue:
        x = queue.pop()
        inq[x] = 0
        d = dom[x]
        if d & (d - 1) == 0:
            nb = ~d
            for p in peers[x]:
                old = dom[p]
                if old & d:
                    nd = old & nb
                    if not nd:
                        return False
                    dom[p] = nd
                    if not inq[p] and (
                        nd & (nd - 1) == 0
                        or minv[nd] != minv[old]
                        or maxv[nd] != maxv[old]
                    ):
                        inq[p] = 1
                        queue.append(p)
        s = succ[x]
        if s:
            keep = _ABOVE[minv[d]]
            for b in s:
                old = dom[b]
                nd = old & keep
                if nd != old:
                    if not nd:
                        return False
                    dom[b] = nd
                    if not inq[b] and (
                        nd & (nd - 1) == 0
                        or minv[nd] != minv[old]
                        or maxv[nd] != maxv[old]
                    ):
                        inq[b] = 1
                        queue.append(b)
        pr = pred[x]
        if pr:
            keep = _BELOW[maxv[d]]
            for a in pr:
                old = dom[a]
                nd = old & keep
                if nd != old:
                    if not nd:
                        return False
                    dom[a] = nd
                    if not inq[a] and (
                        nd & (nd - 1) == 0
                        or minv[nd] != minv[old]
                        or maxv[nd] != maxv[old]
                    ):
                        inq[a] = 1
                        queue.append(a)
    return True


def _search(dom, peers, units, succ, pred, degree):
    # Hidden singles: a value with exactly one home in a row/column is
    # forced there. once/twice/sing are bit-parallel tallies per unit.
    while True:
        queue = []
        for unit in units:
            once = 0
            twice = 0
            sing = 0
            for i in unit:
                d = dom[i]
                twice |= once & d
                once |= d
                if d & (d - 1) == 0:
                    sing |= d
            hid = once & ~twice & ~sing
            while hid:
                bit = hid & -hid
                hid ^= bit
                for i in unit:
                    if dom[i] & bit:
                        if dom[i] != bit:
                            dom[i] = bit
                            queue.append(i)
                        break
                else:
                    return None
        if not queue:
            break
        if not _propagate(dom, queue, peers, succ, pred):
            return None

    # Branch on the open cell with fewest candidates (MRV), ties broken
    # by inequality degree.
    best = -1
    best_cnt = 99
    best_deg = -1
    pop = _POP
    for i, d in enumerate(dom):
        cnt = pop[d]
        if cnt > 1 and (cnt < best_cnt or (cnt == best_cnt and degree[i] > best_deg)):
            best = i
            best_cnt = cnt
            best_deg = degree[i]
    if best < 0:
        return dom

    d = dom[best]
    bits = []
    while d:
        bit = d & -d
        d ^= bit
        bits.append(bit)
    if len(bits) > 1:
        # Least-constraining value first: fewest open peers holding it.
        peer_list = peers[best]

        def score(bit, dom=dom, peer_list=peer_list):
            s = 0
            for p in peer_list:
                dp = dom[p]
                if dp & bit and dp & (dp - 1):
                    s += 1
            return s

        bits.sort(key=score)
    for bit in bits:
        child = dom[:]
        child[best] = bit
        if _propagate(child, [best], peers, succ, pred):
            solved = _search(child, peers, units, succ, pred, degree)
            if solved is not None:
                return solved
    return None


def _solve_one(n, givens, ineq):
    cells = n * n
    full = (1 << n) - 1
    dom = [full] * cells
    for i, v in enumerate(givens):
        if v:
            dom[i] = 1 << (v - 1)
    succ = [[] for _ in range(cells)]
    pred = [[] for _ in range(cells)]
    for a, b in ineq:
        succ[a].append(b)
        pred[b].append(a)
    succ = [tuple(s) for s in succ]
    pred = [tuple(s) for s in pred]
    peers, units = _geometry(n)
    degree = [len(succ[i]) + len(pred[i]) for i in range(cells)]
    queue = [
        i
        for i in range(cells)
        if dom[i] & (dom[i] - 1) == 0 or succ[i] or pred[i]
    ]
    if not _propagate(dom, queue, peers, succ, pred):
        return dom
    solved = _search(dom, peers, units, succ, pred, degree)
    return solved if solved is not None else dom


def solve(data):
    it = iter(map(int, data.split()))
    try:
        t = next(it)
    except StopIteration:
        return ""
    out = []
    append = out.append
    digits = _DIGITS
    for _ in range(t):
        n = next(it)
        k = next(it)
        givens = [next(it) for _ in range(n * n)]
        ineq = []
        for _ in range(k):
            r1 = next(it)
            c1 = next(it)
            r2 = next(it)
            c2 = next(it)
            ineq.append((r1 * n + c1, r2 * n + c2))
        dom = _solve_one(n, givens, ineq)
        for r in range(n):
            base = r * n
            append(" ".join(digits[dom[base + c].bit_length()] for c in range(n)))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    name = None
    try:
        for entry in os.listdir(in_dir):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        result = solve(data)
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError:
            pass
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
            f.write(result)
    else:
        data = sys.stdin.buffer.read()
        if data:
            sys.stdout.write(solve(data))


if __name__ == "__main__":
    main()
