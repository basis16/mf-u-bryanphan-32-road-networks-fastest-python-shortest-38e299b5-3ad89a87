"""Correctness tests for main.solve against an independent reference.

Run: python3 test_main.py
"""

import random
import subprocess
import sys

from main import solve


def reference(maps):
    """Plain Bellman-Ford per map; maps = [(N, hubs, [(u, v, w), ...])]."""
    lines = []
    for n, hubs, edges in maps:
        dist = [None] * n
        for h in hubs:
            dist[h] = 0
        for _ in range(n):
            changed = False
            for u, v, w in edges:
                if dist[u] is not None and (dist[v] is None or dist[u] + w < dist[v]):
                    dist[v] = dist[u] + w
                    changed = True
            if not changed:
                break
        reached = [d for d in dist if d is not None]
        lines.append(f"{len(reached)} {sum(reached)}")
    return "\n".join(lines) + "\n"


def encode(maps):
    out = [str(len(maps))]
    for n, hubs, edges in maps:
        out.append(f"{n} {len(edges)} {len(hubs)}")
        out.append(" ".join(map(str, hubs)))
        out += [f"{u} {v} {w}" for u, v, w in edges]
    return ("\n".join(out) + "\n").encode()


def check(maps, label):
    got = solve(encode(maps))
    want = reference(maps)
    assert got == want, f"{label}:\ngot  {got!r}\nwant {want!r}"


def main():
    # Hand-picked edge cases.
    check([(1, [0], [])], "single node, no roads")
    check([(5, [2], [])], "no roads")
    check([(4, [0, 1, 2, 3], [(0, 1, 7), (1, 2, 7)])], "every node a hub")
    check([(3, [0], [(0, 0, 0), (1, 1, 5), (2, 2, 9)])], "self-loops only")
    check([(3, [0], [(1, 2, 4)])], "hub has no road out")
    check([(4, [0], [(0, 1, 0), (1, 2, 0), (2, 3, 0), (0, 3, 5)])], "zero roads")
    check([(2, [0], [(0, 1, 9), (0, 1, 3), (0, 1, 7), (1, 0, 1)])], "parallel roads")
    check([(6, [0, 5], [(0, 1, 2), (5, 4, 3), (4, 3, 3)])], "unreachable middle")
    # Repeated hubs must settle once (Dial and heap paths alike).
    check([(3, [0, 0], [(0, 1, 5), (1, 2, 5)])], "duplicate hub, small weights")
    check([(3, [0, 0, 1], [(0, 2, 100), (1, 2, 100)])], "duplicate hub, big weights")
    check([(5, [2, 2, 2], [])], "duplicate hub, no roads")
    # Distances past 2**32 and a sum past 10**13: long chain of 1e6 roads.
    n = 5000
    chain = [(i, i + 1, 1_000_000) for i in range(n - 1)]
    check([(n, [0], chain)], "long chain, dist > 2^32")
    # Dense small map: exercises the parallel-road dedupe path.
    rng = random.Random(1)
    dense = [(rng.randrange(20), rng.randrange(20), rng.randint(0, 50))
             for _ in range(3000)]
    check([(20, [0, 7], dense)], "dense dedupe")
    dense_zero = [(rng.randrange(15), rng.randrange(15), rng.randint(0, 5))
                  for _ in range(2000)]
    check([(15, [3], dense_zero)], "dense small weights")
    # Small-weight chain with distance gaps (Dial bucket jumping).
    gap = [(i, i + 1, 8) for i in range(200)]
    check([(201, [0], gap)], "small-weight chain gaps")
    # 32 maps at once.
    check([(3, [0], [(0, 1, 1), (1, 2, 2)])] * 32, "32 maps")

    # Random small maps across weight regimes.
    for trial in range(600):
        rng = random.Random(1000 + trial)
        maps = []
        for _ in range(rng.randint(1, 6)):
            n = rng.randint(1, 40)
            s = rng.randint(1, min(10, n))
            hubs = rng.sample(range(n), s)
            m = rng.randint(0, 200)
            regime = trial % 4
            edges = []
            for _ in range(m):
                if regime == 0:
                    w = rng.randint(0, 5)
                elif regime == 1:
                    w = 0 if rng.random() < 0.8 else rng.randint(1, 5)
                elif regime == 2:
                    w = rng.randint(700_000, 1_000_000)
                else:
                    w = rng.randint(0, 1_000_000)
                edges.append((rng.randrange(n), rng.randrange(n), w))
            maps.append((n, hubs, edges))
        check(maps, f"random trial {trial}")

    # Random medium maps (both heap modes + Dial).
    for trial in range(60):
        rng = random.Random(5000 + trial)
        n = rng.choice([300, 1700, 2500])
        m = rng.randint(0, 8000)
        hubs = rng.sample(range(n), rng.randint(1, 10))
        wmax = rng.choice([5, 8, 100, 1_000_000])
        edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, wmax))
                 for _ in range(m)]
        check([(n, hubs, edges)], f"medium trial {trial} n={n} wmax={wmax}")

    # stdin -> stdout fallback (no /input in the test environment assumed
    # only when it does not exist; skip the subprocess check otherwise).
    import os
    if not os.path.isdir("/input"):
        data = encode([(3, [0], [(0, 1, 4), (1, 2, 6), (0, 2, 20)])])
        proc = subprocess.run(
            [sys.executable, "-P", "-s", "main.py"],
            input=data, capture_output=True, timeout=30,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout == b"3 14\n", proc.stdout

    print("all tests passed")


if __name__ == "__main__":
    main()
