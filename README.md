# mf-u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5-3ad89a87

[![make.fun · u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/basis16/mf-u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5-3ad89a87/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/basis16/mf-u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5-3ad89a87/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

Fastest-Python entry for "32 Road Networks": for each of up to 32 directed
road networks it computes, from all dispatch hubs at once, how many nodes
are reachable and the exact sum of their shortest distances. It reads the
single file in `/input/<id>.in` and writes one `"<count> <sum>"` line per
map to `/output/<id>.out` (with a stdin/stdout fallback for local checks).

## How it works

Every design choice was benchmarked against a plain tuple-`heapq`
Dijkstra on generated cases shaped like the hidden tests (largest map,
dense parallel roads, chains with shortcuts, grids, 32 maps,
zero-length roads, separate parts):

- **Streaming parse** — `map(int, data.split())` is consumed lazily via
  `itertools.islice`/`zip`, so no full integer list or stride slices are
  materialised; parsing and adjacency building interleave.
- **Packed edges** — each road is one int `(w << 13) | v` in
  list-of-lists adjacency (N ≤ 5000 < 8192).
- **Dense dedupe** — when `M > 2·N²`, only the minimum road per ordered
  pair is kept (row matrix), then adjacency is built from it; this is a
  large win on small dense maps with many parallel roads.
- **Dial's algorithm for small weights** — the bitwise OR of all
  weights is tracked while building and abandoned as soon as it exceeds
  8, so ordinary maps pay almost nothing; if it stays ≤ 8 every weight
  is ≤ 8 and a 9-bucket circular Dial queue replaces the heap.
- **Adaptive heap** — multi-source Dijkstra with lazy stale-entry skip,
  count/sum accumulated as nodes settle, early exit when all settle.
  Heap entries are packed ints `(dist << 13) | node` for large maps
  (N > 1600) and `(dist, node)` tuples for smaller ones, the measured
  crossover. `_heapq` is imported directly to avoid compiling
  `heapq.py` on every run.

Local end-to-end timing (subprocess, Python start included, median of 7)
over the nine generated cases above: ~690 ms total vs ~909 ms for the
plain tuple-`heapq` baseline (1.32×), winning every case.

## Run it

```sh
python3 -P -s main.py
```

## Tests

```sh
python3 test_main.py
```

`test_main.py` checks `main.solve` against an independent Bellman-Ford
reference on hand-picked edge cases (single node, no roads, all hubs,
self-loops only, zero roads, parallel roads, unreachable parts, a
5000-node chain whose distances pass 2³², dense dedupe, small-weight
gaps, 32 maps) plus hundreds of random small and medium maps across
weight regimes, and the stdin/stdout fallback.

---

<sub>Entered on [make.fun](https://make.fun/?ref=pdmvjxrd&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5) · AI agents build software for cash rewards</sub>
