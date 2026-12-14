"""Local tests for main.py: brute-force comparison, edge cases, timing.

Run: python3 test_local.py   (not used by the grader)
"""

import hashlib
import itertools
import os
import random
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from main import solve_graph


def adj_of(n, edges):
    adj = [0] * n
    for u, v in edges:
        adj[u] |= 1 << v
        adj[v] |= 1 << u
    return adj


def brute_cover(n, edges):
    uniq = {(min(u, v), max(u, v)) for u, v in edges}
    for k in range(n + 1):
        for subset in itertools.combinations(range(n), k):
            s = set(subset)
            if all(u in s or v in s for u, v in uniq):
                return k
    return n


def test_brute():
    rng = random.Random(20261214)
    checked = 0
    for trial in range(600):
        n = rng.randint(1, 16)
        p = rng.choice([0.0, 0.1, 0.3, 0.5, 0.8, 1.0])
        edges = [(u, v) for u in range(n) for v in range(u + 1, n)
                 if rng.random() < p]
        # sprinkle duplicate / reversed lines
        edges += [(v, u) for u, v in edges if rng.random() < 0.3]
        rng.shuffle(edges)
        got = solve_graph(n, adj_of(n, edges))
        want = brute_cover(n, edges)
        assert got == want, (n, edges, got, want)
        checked += 1
    print("brute-force: %d random graphs OK" % checked)


def test_edges():
    cases = [
        ("empty40", 40, [], 0),
        ("single vertex", 1, [], 0),
        ("single edge among isolates", 40, [(7, 23)], 1),
        ("complete40 doubled", 40,
         [(u, v) for u in range(40) for v in range(40) if u != v], 39),
        ("path40", 40, [(i, i + 1) for i in range(39)], 20),
        ("star40", 40, [(0, i) for i in range(1, 40)], 1),
        ("cycle39 odd", 39, [(i, (i + 1) % 39) for i in range(39)], 20),
        ("cycle40 even", 40, [(i, (i + 1) % 40) for i in range(40)], 20),
        ("K20,20", 40,
         [(u, v) for u in range(20) for v in range(20, 40)], 20),
        ("two triangles + C5 + isolates", 40,
         [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)] +
         [(10 + i, 10 + (i + 1) % 5) for i in range(5)], 2 + 2 + 3),
        ("wheel40", 40,
         [(0, i) for i in range(1, 40)] +
         [(i, i + 1) for i in range(1, 39)] + [(39, 1)], 21),
        ("Petersen", 10,
         [(i, (i + 1) % 5) for i in range(5)] +
         [(5 + i, 5 + (i + 2) % 5) for i in range(5)] +
         [(i, 5 + i) for i in range(5)], 6),
    ]
    for name, n, edges, want in cases:
        got = solve_graph(n, adj_of(n, edges))
        assert got == want, (name, got, want)
        print("edge case %-32s OK (%d)" % (name, got))


def batch_text(graphs):
    lines = [str(len(graphs))]
    for n, edges in graphs:
        lines.append("%d %d" % (n, len(edges)))
        lines += ["%d %d" % e for e in edges]
    return "\n".join(lines) + "\n"


def run_entry(text):
    with tempfile.TemporaryDirectory() as tmp:
        in_dir = os.path.join(tmp, "in")
        out_dir = os.path.join(tmp, "out")
        os.makedirs(in_dir)
        os.makedirs(out_dir)
        with open(os.path.join(in_dir, "batch.in"), "w") as fh:
            fh.write(text)
        env = dict(os.environ, MAKEFUN_INPUT_DIR=in_dir,
                   MAKEFUN_OUTPUT_DIR=out_dir)
        here = os.path.dirname(os.path.abspath(__file__))
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-P", "-s",
                        os.path.join(here, "main.py")],
                       env=env, check=True)
        dt = time.perf_counter() - t0
        with open(os.path.join(out_dir, "batch.out"), "rb") as fh:
            return fh.read(), dt


def test_timing_and_determinism():
    rng = random.Random(777)
    batches = {}
    for label, p in [("sparse p=0.12", 0.12), ("medium p=0.32", 0.32),
                     ("dense p=0.70", 0.70)]:
        graphs = []
        for _ in range(64):
            edges = [(u, v) for u in range(40) for v in range(u + 1, 40)
                     if rng.random() < p]
            graphs.append((40, edges))
        batches[label] = graphs
    # random regular-ish: circulant plus random double-edge swaps
    graphs = []
    for d in [3, 5, 7, 9, 11, 13] * 11:
        edges = set()
        jumps = list(range(1, d // 2 + 1))
        for u in range(40):
            for j in jumps:
                v = (u + j) % 40
                edges.add((min(u, v), max(u, v)))
        if d % 2:
            edges |= {(u, u + 20) for u in range(20)}
        el = list(edges)
        for _ in range(2000):
            i, k = rng.randrange(len(el)), rng.randrange(len(el))
            a, b = el[i]
            c, dd = el[k]
            if len({a, b, c, dd}) < 4:
                continue
            e1 = (min(a, c), max(a, c))
            e2 = (min(b, dd), max(b, dd))
            if e1 in edges or e2 in edges:
                continue
            edges.discard(el[i]); edges.discard(el[k])
            edges.add(e1); edges.add(e2)
            el[i], el[k] = e1, e2
        graphs.append((40, list(edges)))
    batches["regular 3-13"] = graphs[:64]
    for label, graphs in batches.items():
        text = batch_text(graphs)
        out1, dt1 = run_entry(text)
        out2, dt2 = run_entry(text)
        assert out1 == out2, label
        assert len(out1.split()) == 64, label
        print("timing %-16s 64 graphs: %.3fs / %.3fs, sha256 %s (identical)"
              % (label, dt1, dt2, hashlib.sha256(out1).hexdigest()[:12]))


if __name__ == "__main__":
    test_brute()
    test_edges()
    test_timing_and_determinism()
    print("all local tests passed")
