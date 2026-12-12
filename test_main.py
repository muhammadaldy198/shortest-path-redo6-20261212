"""Tests for main.py: public pack shapes, edge semantics, oracle cross-check.

Run: python3.13 test_main.py  (from repo root; PYTHONDONTWRITEBYTECODE=1 recommended)
Independent oracle below is written from RULES text only (plain Dijkstra over
raw edge list) and shares no code with the solver.
"""
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main  # noqa: E402


def oracle(n, edges, queries):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
    out = []
    cache = {}
    for s, t in queries:
        if s == t:
            out.append(0)
            continue
        if s not in cache:
            dist = {s: 0}
            done = set()
            import heapq
            h = [(0, s)]
            while h:
                d, u = heapq.heappop(h)
                if u in done:
                    continue
                done.add(u)
                for v, w in adj[u]:
                    nd = d + w
                    if v not in dist or nd < dist[v]:
                        dist[v] = nd
                        heapq.heappush(h, (nd, v))
            cache[s] = dist
        out.append(cache[s].get(t, -1))
    return out


def solve_in(n, edges, queries):
    lines = [f"{n} {len(edges)} {len(queries)}"]
    lines += [f"{u} {v} {w}" for u, v, w in edges]
    lines += [f"{s} {t}" for s, t in queries]
    return main.solve_text("\n".join(lines) + "\n")


def check(name, got, want):
    assert got == want, f"{name}: got {got} want {want}"
    print(f"ok {name}")


def main_tests():
    check("brief", solve_in(4, [(0, 1, 5), (1, 2, 3), (0, 2, 20), (2, 3, 7)],
                            [(0, 3), (3, 0)]), [15, -1])
    check("noedges", solve_in(5, [], [(0, 0), (1, 2), (4, 4)]), [0, -1, 0])
    check("single", solve_in(1, [], [(0, 0)]), [0])
    check("self-loop-st", solve_in(2, [(0, 0, 7), (0, 1, 3)], [(0, 0), (0, 1)]), [0, 3])
    check("parallel-first", solve_in(3, [(0, 1, 1), (0, 1, 9), (0, 1, 5)], [(0, 1)]), [1])
    check("parallel-mid", solve_in(3, [(0, 1, 9), (0, 1, 1), (0, 1, 5)], [(0, 1)]), [1])
    check("parallel-last", solve_in(3, [(0, 1, 9), (0, 1, 5), (0, 1, 1)], [(0, 1)]), [1])
    check("zero-cycle", solve_in(4, [(0, 1, 0), (1, 0, 0), (1, 2, 4)], [(0, 2), (2, 0)]), [4, -1])
    check("zero-edge-kept", solve_in(3, [(0, 1, 0)], [(0, 1)]), [0])
    check("longer-lighter", solve_in(4, [(0, 1, 100), (0, 2, 1), (2, 3, 1), (3, 1, 1)], [(0, 1)]), [3])
    check("greedy-trap", solve_in(4, [(0, 1, 1), (1, 3, 100), (0, 2, 2), (2, 3, 2)], [(0, 3)]), [4])
    check("first-reach-heavier", solve_in(4, [(0, 1, 50), (0, 2, 1), (2, 1, 1)], [(0, 1)]), [2])
    check("big-1e9+1", solve_in(3, [(0, 1, 10**9), (1, 2, 1)], [(0, 2)]), [10**9 + 1])
    check("big-2^31", solve_in(3, [(0, 1, 2**31 - 1), (1, 2, 1)], [(0, 2)]), [2**31])
    check("big-2e13", solve_in(6, [(i, i + 1, 10**12) for i in range(5)], [(0, 5)]), [5 * 10**12])
    # past 2^53: 10000 edges x 1e12 = 1e16 (per-edge bound respected)
    chain = [(i, i + 1, 10**12) for i in range(10000)]
    check("past-2^53", solve_in(10001, chain, [(0, 10000)]), [10**16])
    check("repeat-queries", solve_in(3, [(0, 1, 2), (1, 2, 2)], [(0, 2), (0, 2), (0, 2)]), [4, 4, 4])
    # same target from two sources must not share cache by target alone
    check("two-sources-one-target",
          solve_in(4, [(0, 3, 5), (1, 3, 9)], [(0, 3), (1, 3)]), [5, 9])

    # seeded random small graphs vs independent oracle (>=300)
    rng = random.Random(20261212)
    for trial in range(350):
        n = rng.randint(1, 14)
        m = rng.randint(0, 30)
        edges = []
        for _ in range(m):
            u = rng.randrange(n)
            v = rng.randrange(n)
            w = rng.choice([0, 1, 2, 3, 7, 10**9, 10**12])
            edges.append((u, v, w))
        qs = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(1, 12))]
        got = solve_in(n, edges, qs)
        want = oracle(n, edges, qs)
        assert got == want, f"random trial {trial}: {got} != {want} case={(n, edges, qs)}"
    print("ok random350-vs-oracle")

    # positivity / s==t invariant on randoms already covered; explicit:
    assert all(a == -1 or a >= 0 for a in solve_in(3, [(0, 1, 0)], [(0, 1), (1, 0)]))
    print("ok positivity")

    # file contract: argv paths + env dirs + determinism (byte-identical twice)
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, "case.in")
        outp = os.path.join(td, "case.out")
        with open(inp, "w") as f:
            f.write("4 4 2\n0 1 5\n1 2 3\n0 2 20\n2 3 7\n0 3\n3 0\n")
        here = os.path.dirname(os.path.abspath(__file__))
        env = dict(os.environ)
        env.pop("MAKEFUN_INPUT_DIR", None)
        env.pop("MAKEFUN_OUTPUT_DIR", None)
        r1 = subprocess.run([sys.executable, os.path.join(here, "main.py"), inp, outp],
                            env=env, capture_output=True, timeout=30)
        assert r1.returncode == 0, r1.stderr
        with open(outp, "rb") as f:
            b1 = f.read()
        assert b1 == b"15\n-1\n", b1
        r2 = subprocess.run([sys.executable, os.path.join(here, "main.py"), inp, outp],
                            env=env, capture_output=True, timeout=30)
        assert r2.returncode == 0, r2.stderr
        with open(outp, "rb") as f:
            assert f.read() == b1
        print("ok argv-file-contract+determinism")
        # env-dir contract: /input fallback shape via env vars
        idir = os.path.join(td, "in")
        odir = os.path.join(td, "out")
        os.mkdir(idir); os.mkdir(odir)
        with open(os.path.join(idir, "x.in"), "w") as f:
            f.write("1 0 1\n0 0\n")
        env2 = dict(env, MAKEFUN_INPUT_DIR=idir, MAKEFUN_OUTPUT_DIR=odir)
        r3 = subprocess.run([sys.executable, os.path.join(here, "main.py")],
                            env=env2, capture_output=True, timeout=30)
        assert r3.returncode == 0, r3.stderr
        with open(os.path.join(odir, "x.out"), "rb") as f:
            assert f.read() == b"0\n", f.read() if False else b"?"
        print("ok env-dir-contract")
    print("ALL PASS")


if __name__ == "__main__":
    main_tests()
