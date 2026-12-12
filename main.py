"""Shortest paths, one Dijkstra per distinct query source (RULES).

Parse: large inputs scan through the C-accelerated _json scanner (loaded
lazily, only past a size threshold); small inputs use split/int.
Kernel: packed-int heap keys, epoch-stamped distances for many sources,
fresh INF lists for few sources, cyclic Dial buckets for tiny weights with
few sources. Per-source targets live in a direct-indexed array of answer
lists (cleared after each source), so the settle test is one list lookup.
Directed edges, weights 0..10^12 incl. zero; exact ints past 2^53.
"""

import os
import sys
from heapq import heappop, heappush

_TR = {32: 44, 10: 44}
_scan = None


def _ints(raw):
    global _scan
    if len(raw) >= 16384:
        try:
            if _scan is None:
                import _json as _j

                class _Ctx:
                    strict = True
                    object_hook = None
                    object_pairs_hook = None
                    memo = {}
                    parse_string = _j.scanstring
                    parse_int = int
                    parse_float = float
                    parse_constant = lambda s: {
                        "NaN": float("nan"),
                        "Infinity": float("inf"),
                        "-Infinity": float("-inf"),
                    }[s]
                    parse_object = staticmethod(lambda pairs, memo=None: dict(pairs))
                    parse_array = staticmethod(lambda items: items)

                _scan = _j.make_scanner(_Ctx())
            text = raw.decode().translate(_TR)
            if text.endswith(","):
                text = text[:-1]
            return _scan("[" + text + "]", 0)[0]
        except Exception:
            pass
    return list(map(int, raw.split()))


def _solve(data):
    n, m, q = data[0], data[1], data[2]
    ans = [-1] * q
    if q == 0:
        return ans
    p = 3
    adj = [[] for _ in range(n)]
    maxw = 0
    for _ in range(m):
        u = data[p]
        w = data[p + 2]
        adj[u].append((data[p + 1], w))
        if w > maxw:
            maxw = w
        p += 3
    # Group query indices by source in first-appearance order; per source keep
    # (target -> [indices]) in a dict, then publish into the target array.
    order = []
    by = {}
    for i in range(q):
        s = data[p + 2 * i]
        t = data[p + 2 * i + 1]
        if s == t:
            ans[i] = 0
            continue
        d = by.get(s)
        if d is None:
            by[s] = {t: [i]}
            order.append(s)
        else:
            lst = d.get(t)
            if lst is None:
                d[t] = [i]
            else:
                lst.append(i)
    if not by or m == 0:
        return ans
    use_dial = maxw <= 64 and len(by) <= 4
    # Many distinct sources: one epoch-stamped pair serves every source, so
    # no per-source list is allocated. Few sources: a fresh INF list each is
    # cheaper than stamp checks in the relax loop.
    use_epoch = not use_dial and len(by) > 4
    shift = n.bit_length()
    mask = (1 << shift) - 1
    inf = 1 << 62
    hp = heappop
    hpush = heappush
    tarr = [None] * n
    if use_epoch:
        dist = [0] * n
        stamp = [0] * n
        epoch = 0
    else:
        dist = None
        stamp = None
        epoch = 0
    for s in order:
        targets = by[s]
        for tnode, idxs in targets.items():
            tarr[tnode] = idxs
        remaining = len(targets)
        if use_epoch:
            epoch += 1
            ep = epoch
            dist[s] = 0
            stamp[s] = ep
        elif not use_dial:
            dist = [inf] * n
            dist[s] = 0
        else:
            dist = [None] * n
            dist[s] = 0
        if use_dial:
            size = maxw + 1
            buckets = [[] for _ in range(size)]
            buckets[0].append(s)
            queued = 1
            cur = 0
            settled = bytearray(n)
            while queued and remaining:
                b = buckets[cur % size]
                if not b:
                    cur += 1
                    continue
                u = b.pop()
                queued -= 1
                if settled[u]:
                    continue
                settled[u] = 1
                d = dist[u]
                hit = tarr[u]
                if hit is not None:
                    tarr[u] = None
                    for i in hit:
                        ans[i] = d
                    remaining -= 1
                    if not remaining:
                        break
                for v, w in adj[u]:
                    nd = d + w
                    dv = dist[v]
                    if dv is None or nd < dv:
                        dist[v] = nd
                        buckets[nd % size].append(v)
                        queued += 1
        elif use_epoch:
            h = [s]
            while h and remaining:
                key = hp(h)
                u = key & mask
                d = key >> shift
                if stamp[u] != ep or dist[u] != d:
                    continue
                hit = tarr[u]
                if hit is not None:
                    tarr[u] = None
                    for i in hit:
                        ans[i] = d
                    remaining -= 1
                    if not remaining:
                        break
                for v, w in adj[u]:
                    nd = d + w
                    if stamp[v] != ep or nd < dist[v]:
                        stamp[v] = ep
                        dist[v] = nd
                        hpush(h, (nd << shift) | v)
        else:
            h = [s]
            while h and remaining:
                key = hp(h)
                u = key & mask
                d = key >> shift
                if dist[u] != d:
                    continue
                hit = tarr[u]
                if hit is not None:
                    tarr[u] = None
                    for i in hit:
                        ans[i] = d
                    remaining -= 1
                    if not remaining:
                        break
                for v, w in adj[u]:
                    nd = d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        hpush(h, (nd << shift) | v)
        for tnode in targets:
            tarr[tnode] = None
    return ans


def solve_text(text):
    return _solve(_ints(text.encode()))


def _paths():
    a = sys.argv
    if len(a) >= 3:
        return a[1], a[2]
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in sorted(os.listdir(in_dir)):
        if entry.endswith(".in"):
            name = entry
            break
    if name is None:
        name = sorted(os.listdir(in_dir))[0]
    return (
        os.path.join(in_dir, name),
        os.path.join(out_dir, os.path.splitext(name)[0] + ".out"),
    )


def main():
    import gc

    gc.disable()
    in_path, out_path = _paths()
    with open(in_path, "rb") as f:
        raw = f.read()
    ans = _solve(_ints(raw))
    payload = ("\n".join(map(str, ans)) + ("\n" if ans else "")).encode()
    fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
    try:
        view = memoryview(payload)
        while view:
            view = view[os.write(fd, view):]
    finally:
        os.close(fd)
    os._exit(0)


if __name__ == "__main__":
    main()
