"""Fastest multi-source shortest paths for up to 32 road networks.

Reads one input file from /input/<id>.in and writes one answer line per
map ("<reachable_count> <sum_of_shortest_distances>") to
/output/<id>.out.  If /input is missing or empty (local sample checks),
falls back to stdin -> stdout.

Speed choices (all benchmarked against a plain tuple-heapq Dijkstra):
  * Streaming parse: ``map(int, data.split())`` consumed lazily through
    ``itertools.islice``/``zip`` so no full integer list or stride slices
    are materialised; parsing and adjacency building interleave.
  * Edges packed into one int ``(w << 13) | v`` (N <= 5000 < 8192) in
    list-of-lists adjacency; self-loops kept (skipping them costs more
    than relaxing them).
  * Dense maps (M > 2*N*N, many parallel roads): keep only the minimum
    road per ordered pair in a row matrix, then build adjacency from it.
  * Small weights: the bitwise OR of all weights is tracked while
    building, abandoning the tracking as soon as it exceeds 8 (so
    ordinary maps pay almost nothing).  If the OR stays <= 8 every
    weight is <= 8 and a 9-bucket Dial's algorithm replaces the heap.
  * Otherwise Dijkstra from all hubs at once, lazy stale-entry skip,
    count/sum accumulated as nodes settle, early exit when all settle.
    Heap entries are packed ints ``(dist << 13) | node`` for large maps
    and plain ``(dist, node)`` tuples for smaller ones (measured
    crossover around N = 1600).  ``_heapq`` is imported directly to
    avoid compiling heapq.py on every run.
"""

import sys
from itertools import islice
from os import listdir

try:
    from _heapq import heappop, heappush
except ImportError:  # pragma: no cover - CPython always ships _heapq
    from heapq import heappop, heappush

INF = 1 << 62


def solve(data):
    """data: bytes of the whole input file. Returns the answer text."""
    it = map(int, data.split())
    push = heappush
    pop = heappop
    out = []
    for _ in range(next(it)):
        n = next(it)
        m = next(it)
        s = next(it)
        # Dedupe hubs: a repeated hub would otherwise settle (and be
        # counted) twice, triggering the all-settled early exit early.
        hubs = list(dict.fromkeys(islice(it, s)))
        adj = [[] for _ in range(n)]
        seg = islice(it, 3 * m)
        big = 0
        if m > 2 * n * n:
            # Dense: dedupe parallel roads, keeping the minimum per pair.
            rows = [[INF] * n for _ in range(n)]
            z = zip(seg, seg, seg)
            for u, v, w in z:
                row = rows[u]
                if w < row[v]:
                    row[v] = w
                big |= w
                if big > 8:
                    break
            for u, v, w in z:
                row = rows[u]
                if w < row[v]:
                    row[v] = w
            for u in range(n):
                au = adj[u]
                for v, w in enumerate(rows[u]):
                    if w != INF:
                        au.append((w << 13) | v)
        else:
            z = zip(seg, seg, seg)
            for u, v, w in z:
                adj[u].append((w << 13) | v)
                big |= w
                if big > 8:
                    break
            for u, v, w in z:
                adj[u].append((w << 13) | v)

        dist = [INF] * n
        cnt = 0
        tot = 0
        if big <= 8:
            # Every weight <= 8: Dial's algorithm, 9 circular buckets.
            buckets = [[] for _ in range(9)]
            appends = [b.append for b in buckets]
            for h in hubs:
                dist[h] = 0
                buckets[0].append(h)
            pending = len(hubs)
            d = 0
            bi = 0
            while pending:
                b = buckets[bi]
                if b:
                    while b:
                        u = b.pop()
                        pending -= 1
                        if dist[u] != d:
                            continue
                        cnt += 1
                        tot += d
                        if cnt == n:
                            pending = 0
                            break
                        for e in adj[u]:
                            v = e & 8191
                            w = e >> 13
                            nd = d + w
                            if nd < dist[v]:
                                dist[v] = nd
                                nb = bi + w
                                if nb >= 9:
                                    nb -= 9
                                appends[nb](v)
                                pending += 1
                    d += 1
                    bi += 1
                    if bi == 9:
                        bi = 0
                else:
                    # Jump over the empty distance gap to the next
                    # non-empty bucket (at most 8 steps ahead).
                    for k in range(1, 9):
                        nb = bi + k
                        if nb >= 9:
                            nb -= 9
                        if buckets[nb]:
                            d += k
                            bi = nb
                            break
                    else:  # pragma: no cover - pending > 0 prevents this
                        break
        elif n > 1600:
            heap = []
            for h in hubs:
                dist[h] = 0
                push(heap, h)
            while heap:
                e = pop(heap)
                u = e & 8191
                d = e >> 13
                if d != dist[u]:
                    continue
                cnt += 1
                tot += d
                if cnt == n:
                    break
                for e in adj[u]:
                    v = e & 8191
                    nd = d + (e >> 13)
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << 13) | v)
        else:
            heap = []
            for h in hubs:
                dist[h] = 0
                push(heap, (0, h))
            while heap:
                d, u = pop(heap)
                if d != dist[u]:
                    continue
                cnt += 1
                tot += d
                if cnt == n:
                    break
                for e in adj[u]:
                    v = e & 8191
                    nd = d + (e >> 13)
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd, v))
        out.append(f"{cnt} {tot}")
    return "\n".join(out) + "\n"


def main():
    try:
        names = [name for name in listdir("/input") if name.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        result = solve(data)
        with open("/output/" + name[:-3] + ".out", "w") as f:
            f.write(result)
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
