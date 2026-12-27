"""Exact set cover benchmark entry.

Reads one batch file from MAKEFUN_INPUT_DIR (or /input): the only *.in file
there. Format: T, then per instance "n m" followed by m lines "k e1 ... ek".
Writes one line per instance to MAKEFUN_OUTPUT_DIR (or /output): the fewest
subsets covering the universe {0..n-1}, or -1 when impossible.

Method: bitmask branch and bound in decision form (try k = lower bound,
k+1, ... until a cover of that size exists, so the first success is the
optimum). Dominated subsets are dropped up front. The search branches on
the uncovered element with the fewest candidate subsets, largest subsets
first, and prunes with a counting bound (uncovered elements against the
largest fresh coverage any subset offers) and a maximal-packing bound
(elements no single subset covers two of each need their own subset).
A visited-mask memo records budgets already proven infeasible.
"""
import os
import sys
sys.setrecursionlimit(100000)


def solve_instance(n, masks):
    full = (1 << n) - 1
    if full == 0:
        return 0
    sets = list({s & full for s in masks if s & full})
    union = 0
    for s in sets:
        union |= s
    if union != full:
        return -1
    # Drop dominated subsets, largest first (candidate lists below then
    # come out largest-first for free).
    sets.sort(key=lambda s: -s.bit_count())
    kept = []
    for s in sets:
        for k in kept:
            if s & ~k == 0:
                break
        else:
            kept.append(s)
    sets = kept
    by = [[] for _ in range(n)]
    for i, s in enumerate(sets):
        x = s
        while x:
            b = x & -x
            by[b.bit_length() - 1].append(i)
            x ^= b
    # conflict[e]: every element some subset covers together with e.
    conflict = [0] * n
    for e in range(n):
        u = 0
        for i in by[e]:
            u |= sets[i]
        conflict[e] = u
    pack_order = sorted(range(n), key=lambda e: conflict[e].bit_count())
    maxsz = sets[0].bit_count()

    # Greedy incumbent.
    unc = full
    ub = 0
    while unc:
        bi = max(range(len(sets)), key=lambda i: (sets[i] & unc).bit_count())
        unc &= ~sets[bi]
        ub += 1
    lb = (n + maxsz - 1) // maxsz
    cnt = 0
    rest = full
    for e in pack_order:
        if rest >> e & 1:
            cnt += 1
            rest &= ~conflict[e]
    if cnt > lb:
        lb = cnt
    if lb >= ub:
        return ub

    memo = {}
    S, BY, CF, PO = sets, by, conflict, pack_order

    def can(unc, k):
        if unc == 0:
            return True
        if k == 0:
            return False
        uc = unc.bit_count()
        if uc > k * maxsz:
            return False
        if uc > k * (maxsz - 1):
            mx = 0
            for s in S:
                c = (s & unc).bit_count()
                if c > mx:
                    mx = c
                    if uc <= k * mx:
                        break
            if uc > k * mx:
                return False
        cnt = 0
        rest = unc
        for e in PO:
            if rest >> e & 1:
                cnt += 1
                if cnt > k:
                    return False
                rest &= ~CF[e]
                if not rest:
                    break
        prev = memo.get(unc)
        if prev is not None and prev >= k:
            return False
        rest = unc
        cand = None
        bc = 99
        while rest:
            b = rest & -rest
            c = BY[b.bit_length() - 1]
            if len(c) < bc:
                bc = len(c)
                cand = c
                if bc <= 2:
                    break
            rest ^= b
        for i in cand:
            if can(unc & ~S[i], k - 1):
                return True
        if prev is None or k > prev:
            memo[unc] = k
        return False

    for k in range(lb, ub):
        if can(full, k):
            return k
    return ub


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [f for f in os.listdir(in_dir) if f.endswith(".in")]
    name = sorted(names)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = list(map(int, fh.read().split()))
    pos = 0
    t = data[pos]
    pos += 1
    out = []
    for _ in range(t):
        n, m = data[pos], data[pos + 1]
        pos += 2
        masks = []
        for _ in range(m):
            k = data[pos]
            pos += 1
            mk = 0
            for e in data[pos:pos + k]:
                if 0 <= e < n:
                    mk |= 1 << e
            pos += k
            masks.append(mk)
        out.append(str(solve_instance(n, masks)))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
