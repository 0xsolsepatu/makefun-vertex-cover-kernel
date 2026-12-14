# Minimum Vertex Cover — fast exact solver

[![make.fun · u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![rank](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/0xsolsepatu/makefun-vertex-cover-kernel/rank.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![reward](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/0xsolsepatu/makefun-vertex-cover-kernel/reward.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)

An exact minimum vertex cover solver for batches of small graphs
(up to 64 graphs, up to 40 vertices each), written for the make.fun
bounty linked above. Pure Python 3 standard library, single file,
deterministic output.

## How it runs

The grader runs `python3 -P -s main.py` once per test case. The program
reads the single batch file from the directory named by
`MAKEFUN_INPUT_DIR` (falling back to `/input`) and writes one integer
per graph — the size of a minimum vertex cover, in input order — to
the same file name with a `.out` extension in `MAKEFUN_OUTPUT_DIR`
(falling back to `/output`). Standard input and output are not used.

Input format: first line `T`, then per graph a line `N M` followed by
`M` edge lines `u v`. Edges are undirected and may be listed more than
once in either order; duplicates collapse in the adjacency bitmasks.

To try it locally:

```sh
mkdir -p /tmp/in /tmp/out
cp your-batch.in /tmp/in/
MAKEFUN_INPUT_DIR=/tmp/in MAKEFUN_OUTPUT_DIR=/tmp/out python3 -P -s main.py
cat /tmp/out/your-batch.out
```

## Algorithm

Minimum vertex cover = (vertices that touch an edge) − (maximum
independent set), so each connected component is solved for its
independence number α and the pieces are summed. Isolated vertices
never enter a cover.

α is computed exactly with a bitmask branch-and-bound — the classic
BBMC maximum-clique search run on the complement graph, phrased
directly on the original adjacency bitmasks (Python integers, one bit
per vertex):

- **Colour bound.** A greedy clique cover of the candidate set orders
  the vertices colour class by colour class; a vertex's colour number
  bounds how many of the vertices up to it an independent set can
  still take, which prunes the branch loop.
- **Lower bound.** A greedy independent set seeds the incumbent before
  the search starts.
- **Reductions.** A vertex of degree at most 1, or of degree 2 whose
  two neighbours are adjacent, belongs to some maximum independent
  set; taking such vertices repeatedly (and re-splitting the component
  whenever it disconnects) disposes of trees, paths, stars, crowns and
  other reducible structure without branching.
- **Direct cases.** Components of maximum degree at most 2 are paths
  or cycles and are answered by formula; universal vertices (adjacent
  to their whole component, e.g. a wheel's hub) are dropped first,
  since they sit in no independent set larger than one.
- **Relabelling.** Sparse irregular graphs are relabelled by increasing
  degree, which makes both the greedy colouring and the greedy
  independent set meet low-degree vertices first and tightens the
  bounds where the search would otherwise be widest.

Parsing is a single `bytes.split` + `map(int, ...)` over the whole
batch, with adjacency built by OR-ing bitmasks, so duplicate or
reversed edge lines cost nothing extra.

Worst-case running time is exponential in the component size (the
problem is NP-hard), but with N ≤ 40 the colour bound keeps the search
small in practice: on this machine a 64-graph batch of random regular
graphs of 40 vertices solves in a few hundredths of a second, and
dense, bipartite, planted, symmetric and trap-shaped batches are
faster still. Memory use is a few kilobytes beyond the input.

## Local tests

`test_local.py` (not used by the grader) checks the solver against
brute-force subset enumeration on 600 seeded random small graphs
(including duplicate/reversed edge lines), against hand-computed
answers for edge cases (empty graph, single vertex, complete graph on
40 vertices with every edge doubled, path/star/cycles, K20,20, wheel,
Petersen graph, disjoint unions with isolated vertices), and times
64-graph batches of sparse/medium/dense random and random-regular
40-vertex graphs through the real file interface, verifying that two
runs produce byte-identical output. All tests pass; each timed batch
finishes in roughly 0.1 s including interpreter start, far inside the
1.9 s per-test cap. The three public examples from the bounty kit also
match their reference outputs exactly.

## License

MIT — see [LICENSE](LICENSE).
