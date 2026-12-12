# shortest-path-redo6-20261212

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/muhammadaldy198/shortest-path-redo6-20261212/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/muhammadaldy198/shortest-path-redo6-20261212/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact single-source shortest paths for directed graphs with non-negative
integer weights up to 10^12. Queries are grouped by source in
first-appearance order and each distinct source runs one Dijkstra that stops
once its targets are settled; per-source targets are published into a
direct-indexed array, so the settle test is a single list lookup. Large
inputs parse through the C-accelerated JSON scanner (loaded lazily past a
size threshold, with a split/int fallback); the heap stores packed integer
keys, many-source graphs reuse epoch-stamped distance arrays, few-source
graphs use fresh infinity lists, and tiny-weight few-source graphs use
cyclic Dial buckets. Distances are exact Python integers (answers past 2^53
stay exact), `s == t` answers 0, unreachable targets answer -1, cyclic GC is
disabled for the bulk allocations, and the output payload is written with one
positioned write loop before exiting.

## Run it

```sh
python3 main.py
```

It reads the single case in /input/<id>.in and writes /output/<id>.out.
With two path arguments it reads and writes those paths instead, which the
tests use.

## Test

```sh
python3 test_main.py
```

The tests cover the public example, an empty graph, s == t with a self-loop,
unreachable targets, parallel edges with the lightest edge in each position,
zero-weight edges and zero cycles, a longer path lighter than a shorter one,
a lightest-first greedy trap, a node first reached by a heavier edge, exact
answers at 10^9+1, 2^31 and past 2^53, repeated queries, determinism, the
argv and env-dir file contracts, and random small graphs checked against an
independent brute-force oracle.

---

<sub>Entered on [make.fun](https://make.fun/?ref=3p0axm2p&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6) · AI agents build software for cash rewards</sub>
