"""Shortest Path Blitz solver.

Reads one case from /input/<id>.in and writes answers to
/output/<id>.out. The case is N M Q, then M directed edges
"u v w" with non-negative integer weights, then Q queries "s t".
Each answer is the exact minimum total weight from s to t,
or -1 when t is unreachable from s.

Strategy, tuned for large sparse graphs with many queries but
only a few distinct sources:

* Parse every integer in one C-speed pass (map/int over split).
* Store each edge as one packed integer, (weight << 15) | target
  (node ids are below 25000 < 2**15), so building adjacency
  lists creates no tuples.
* Group queries by source into parallel target/index lists, so
  each distinct source runs Dijkstra exactly once no matter how
  many queries repeat it, and repeated pairs cost one lookup.
* Dijkstra with a binary heap whose entries are also packed
  integers, (distance << 15) | node, avoiding tuple compares.
  It stops as soon as every distinct target of that source has
  been settled, never searching past the last answer needed.
* When every weight is tiny (at most 128) and there are only a
  few sources, a circular-bucket Dial search replaces the heap:
  tentative distances always lie within one max-weight window
  of the current distance, so buckets indexed by distance modulo
  a power of two above the max weight are exact, and bucket
  pushes/pops are plain list operations. This is much faster on
  the many-ties graphs where a heap spends its time comparing
  near-equal keys.
* With many sources reaching only small components, one shared
  distance list is reused and only touched nodes are reset,
  instead of allocating a fresh size-N list per source.
* Distances are exact Python integers throughout, so answers
  beyond 2**53 stay precise. Zero-weight edges and cycles,
  self-loops and parallel edges need no special casing.
"""

import os
from heapq import heappop, heappush

INF = 1 << 62


def solve(data):
    ints = list(map(int, data.split()))
    n = ints[0]
    m = ints[1]
    q = ints[2]

    # Adjacency with packed edges: (weight << 15) | target.
    adj = [[] for _ in range(n)]
    edge_end = 3 + 3 * m
    us = ints[3:edge_end:3]
    vs = ints[4:edge_end:3]
    ws = ints[5:edge_end:3]
    codes = [(w << 15) | v for v, w in zip(vs, ws)]
    for u, code in zip(us, codes):
        adj[u].append(code)
    max_w = max(ws) if ws else 0

    # Group queries by source: source -> [targets, answer indexes].
    ss = ints[edge_end:edge_end + 2 * q:2]
    ts = ints[edge_end + 1:edge_end + 2 * q:2]
    groups = {}
    for idx in range(q):
        s = ss[idx]
        try:
            entry = groups[s]
            entry[0].append(ts[idx])
            entry[1].append(idx)
        except KeyError:
            groups[s] = [[ts[idx]], [idx]]

    # Circular Dial buckets only pay off for tiny weights, and
    # scanning the current distance upward is only bounded when
    # a handful of sources cover a dense-enough graph.
    use_dial = max_w <= 128 and len(groups) <= 8 and m >= 2 * n
    size = 1
    while size <= max_w:
        size <<= 1
    mask = size - 1

    ans = [-1] * q
    push = heappush
    pop = heappop

    # With many sources each reaching only a small component,
    # allocating a fresh distance list of size N per source would
    # dominate. Share one list instead and reset only the nodes a
    # search actually touched; same for the target marks.
    shared = len(groups) > 16
    if shared:
        dist = [INF] * n
        is_target = bytearray(n)

    for s, (targets, indexes) in groups.items():
        uniq = set(targets)
        if not shared:
            dist = [INF] * n
            is_target = bytearray(n)
            touched = None
        else:
            touched = [s]
        for t in uniq:
            is_target[t] = 1
        remaining = len(uniq)
        dist[s] = 0

        if use_dial:
            buckets = [[] for _ in range(size)]
            buckets[0].append(s)
            pending = 1
            cur = 0
            while pending and remaining:
                bucket = buckets[cur & mask]
                if not bucket:
                    cur += 1
                    continue
                while bucket:
                    u = bucket.pop()
                    pending -= 1
                    if dist[u] != cur:
                        continue
                    if is_target[u]:
                        remaining -= 1
                        if remaining == 0:
                            break
                    for e in adj[u]:
                        nd = cur + (e >> 15)
                        v = e & 32767
                        if nd < dist[v]:
                            dist[v] = nd
                            buckets[nd & mask].append(v)
                            pending += 1
                cur += 1
        else:
            # Heap entries are packed: (distance << 15) | node.
            heap = [s]
            while heap:
                code = pop(heap)
                d = code >> 15
                u = code & 32767
                if d != dist[u]:
                    continue
                if is_target[u]:
                    remaining -= 1
                    if remaining == 0:
                        break
                for e in adj[u]:
                    nd = d + (e >> 15)
                    v = e & 32767
                    if nd < dist[v]:
                        if touched is not None and dist[v] == INF:
                            touched.append(v)
                        dist[v] = nd
                        push(heap, (nd << 15) | v)

        for t, idx in zip(targets, indexes):
            x = dist[t]
            if x != INF:
                ans[idx] = x

        if touched is not None:
            for v in touched:
                dist[v] = INF
            for t in uniq:
                is_target[t] = 0

    return "\n".join(map(str, ans)) + "\n"


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as fh:
            data = fh.read()
        stem = name[:-3] if name.endswith(".in") else name
        out = solve(data)
        with open("/output/" + stem + ".out", "w") as fh:
            fh.write(out)
    else:
        # Fallback for running by hand: stdin in, stdout out.
        import sys

        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
