#!/usr/bin/env python3
"""Exact 0/1 knapsack solver (Python 3.13, standard library only).

Reads one test batch from /input/<id>.in and writes the answers to
/output/<id>.out.  Standard input is closed and standard output is not read.

Per case the solver picks the cheapest exact method the case's bounds allow:
  * every usable item fits          -> sum of values
  * n * W small                      -> DP over capacities
  * n * total value small            -> DP over values (min weight per value)
  * n <= 30                          -> meet in the middle
  * otherwise (should not happen)    -> Pareto-frontier DP
"""

import os
from bisect import bisect_right
from collections import Counter

INF = 1 << 62  # larger than any possible total weight (<= 20000 * 10**12)


def compress_duplicates(items, W):
    """Collapse runs of identical items via binary splitting.

    k copies of (w, v) become O(log k) 0/1 pseudo-items (w, v), (2w, 2v),
    (4w, 4v), ... which admit exactly the same achievable (weight, value)
    pairs. Pseudo-items heavier than W can never be taken and are dropped.
    This turns duplicate-heavy cases (e.g. 20,000 equal items) from O(k)
    items into O(log k).
    """
    out = []
    for (w, v), c in Counter(items).items():
        k = 1
        while c > 0:
            take = k if k < c else c
            if w * take <= W:
                out.append((w * take, v * take))
            c -= take
            k <<= 1
    return out


def solve_capacity(items, W):
    """DP over capacities. dp[w] = best value with total weight exactly <= w."""
    dp = [0] * (W + 1)
    for wt, val in items:
        d = dp
        for w in range(W, wt - 1, -1):
            nv = d[w - wt] + val
            if nv > d[w]:
                d[w] = nv
    return dp[W]


def solve_value(items, total_value, W):
    """DP over values. dp[v] = min weight achieving value v (INF if impossible)."""
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for wt, val in items:
        d = dp
        for v in range(total_value, val - 1, -1):
            nw = d[v - val] + wt
            if nw < d[v]:
                d[v] = nw
    for v in range(total_value, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _subsets(part, W):
    """All (weight, value) pairs of subsets of part with weight <= W."""
    res = [(0, 0)]
    for wt, val in part:
        res += [(w + wt, v + val) for w, v in res if w + wt <= W]
    return res


def solve_mitm(items, W):
    """Meet in the middle for n <= 30."""
    half = len(items) // 2
    left = _subsets(items[:half], W)
    right = _subsets(items[half:], W)
    right.sort()
    rw = []
    rv = []
    best = -1
    for w, v in right:
        if v > best:
            best = v
            rw.append(w)
            rv.append(v)
    ans = 0
    # Pareto-prune the left list too: sorted by weight, keep only entries
    # whose value strictly increases, so the bisect loop skips dominated ones.
    left.sort()
    best = -1
    pruned = []
    for w, v in left:
        if v > best:
            best = v
            pruned.append((w, v))
    for w, v in pruned:
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > ans:
                ans = tot
    return ans


def solve_pareto(items, W):
    """Exact fallback: keep the Pareto frontier of (weight, value) pairs."""
    frontier = [(0, 0)]
    for wt, val in items:
        cand = [(w + wt, v + val) for w, v in frontier if w + wt <= W]
        if not cand:
            continue
        merged = sorted(frontier + cand)
        new = []
        best = -1
        for w, v in merged:
            if v > best:
                best = v
                new.append((w, v))
        frontier = new
    return frontier[-1][1] if frontier else 0


def solve_case(items, W):
    """items: list of (weight, value). Returns the max total value."""
    usable = []
    total_w = 0
    total_v = 0
    for w, v in items:
        if w <= W and v:
            usable.append((w, v))
            total_w += w
            total_v += v
    n = len(usable)
    if n == 0:
        return 0
    if total_w <= W:
        return total_v
    usable = compress_duplicates(usable, W)
    n = len(usable)
    if n == 0:
        return 0
    cost_cap = n * W
    cost_val = n * total_v
    # Meet in the middle costs about 2**(n/2) subset enumerations.
    if n <= 30:
        cost_mitm = 1 << (n // 2 + 1)
    else:
        cost_mitm = None
    if cost_cap <= 2_000_000 and (cost_mitm is None or cost_cap <= cost_mitm) \
            and cost_cap <= cost_val:
        return solve_capacity(usable, W)
    if cost_val <= 2_000_000 and (cost_mitm is None or cost_val <= cost_mitm):
        return solve_value(usable, total_v, W)
    if cost_mitm is not None:
        return solve_mitm(usable, W)
    if cost_cap <= 2_000_000:
        return solve_capacity(usable, W)
    if cost_val <= 2_000_000:
        return solve_value(usable, total_v, W)
    return solve_pareto(usable, W)


def main():
    in_dir = os.environ.get("KNAPSACK_INPUT_DIR", "/input")
    out_dir = os.environ.get("KNAPSACK_OUTPUT_DIR", "/output")
    names = [nm for nm in os.listdir(in_dir) if nm.endswith(".in")]
    names.sort()
    in_path = os.path.join(in_dir, names[0])
    stem = names[0][:-3]
    with open(in_path, "rb") as fh:
        nums = list(map(int, fh.read().split()))
    idx = 0
    t = nums[idx]
    idx += 1
    answers = []
    for _ in range(t):
        n = nums[idx]
        w_cap = nums[idx + 1]
        idx += 2
        items = list(zip(nums[idx:idx + 2 * n:2], nums[idx + 1:idx + 2 * n:2]))
        idx += 2 * n
        answers.append(str(solve_case(items, w_cap)))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, stem + ".out"), "w") as fh:
        fh.write("\n".join(answers))
        fh.write("\n")


if __name__ == "__main__":
    main()
