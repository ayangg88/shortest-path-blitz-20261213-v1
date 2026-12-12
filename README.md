# Shortest Path Blitz: Fastest Solver Wins

![make.fun bounty](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)
![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/ayangg88/shortest-path-blitz-20261213-v1/reward.svg)

A Python 3.13 (standard library only) solver for the
[Shortest Path Blitz](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
make.fun bounty: exact single-source shortest paths on large sparse
directed graphs with non-negative integer weights.

## How it runs

The grader places one case in `/input/<id>.in`; `main.py` reads it and
writes one answer per query to `/output/<id>.out`. Input is `N M Q`,
then `M` directed edges `u v w`, then `Q` queries `s t`. Each answer is
the exact minimum total weight from `s` to `t`, or `-1` if unreachable.
Run by hand with no `/input`, it falls back to stdin/stdout.

## Why it is fast

- **One-pass parsing**: every integer is converted with
  `map(int, data.split())`, then strided slices split edges and queries
  without a Python-level scanning loop.
- **Packed edges**: each edge is a single integer `(weight << 15) | target`
  (node ids stay below 2^15), so adjacency building allocates no tuples
  and relaxation decodes with a shift and a mask.
- **Queries grouped by source**: parallel target/index lists mean each
  distinct source runs Dijkstra once, however many of the up to 50,000
  queries repeat it or repeat a pair.
- **Packed heap keys**: heap entries are `(distance << 15) | node`
  integers, avoiding tuple allocation and comparison in the hot loop.
- **Early stop**: a search ends the moment every distinct target of its
  source is settled, never exploring past the last answer needed.
- **Dial buckets for tiny weights**: when all weights are at most 128
  (the many-ties style graphs), a circular-bucket Dial search replaces
  the heap; tentative distances lie within one max-weight window, so
  bucket index `distance & mask` is exact and push/pop are plain list
  operations.
- **Shared state for many sources**: when hundreds of sources each reach
  only a small component, one distance list is reused across searches and
  only touched nodes are reset, instead of allocating a size-N list per
  source.
- **Exact arithmetic**: distances are Python integers end to end, so
  answers past 2^53 (paths up to about 10^16) stay precise. Zero-weight
  edges and cycles, self-loops, and parallel edges need no special cases.

## Local checks

Verified against a plain heapq Dijkstra reference on hand-made edge
cases (single node, `s = t`, one-way edges, parallel edges, zero-weight
cycles, unreachable targets, answers above 2^53, no edges) and on
synthetic graphs shaped like the described tests: random sparse,
long chain with shortcuts, road grid, many-ties small weights, hub
fan-out, many small sources, and 50,000 repeated query pairs. All
answers matched the reference exactly.

## License

MIT, see [LICENSE](LICENSE).

Built for make.fun by @ayangg88. Referral code: `ye9vf8mj`
(https://make.fun/?ref=ye9vf8mj).
