"""Exact minimum vertex cover for batches of small graphs (N <= 40).

Reads the single batch file from MAKEFUN_INPUT_DIR (fallback /input) and
writes one answer per graph to MAKEFUN_OUTPUT_DIR (fallback /output),
with the input name's extension changed to .out.  Standard input is not
read and standard output is not used.

Minimum vertex cover = (vertices with an edge) - (maximum independent
set), so each connected component is solved for its independence number
alpha and the answers are summed.  Alpha is found exactly with a bitmask
branch-and-bound (the BBMC maximum-clique search run on the complement
graph, phrased directly on the original adjacency bitmasks):

  * a greedy clique cover of the candidate set gives the colour bounds
    that prune the search (each clique meets an independent set once);
  * a greedy independent set gives the starting lower bound;
  * before searching, forced vertices are taken: a vertex of degree
    at most 1, or of degree 2 whose neighbours are adjacent, belongs
    to some maximum independent set, and taking it may split the
    component into smaller pieces that are solved apart;
  * path/cycle components (maximum degree at most 2) and universal
    vertices (adjacent to the whole component, hence in no independent
    set of size above 1) are handled directly;
  * sparse irregular graphs are relabelled by increasing degree, which
    makes the greedy colouring and the greedy independent set stronger.

Duplicate or reversed edge lines collapse in the adjacency bitmasks, and
isolated vertices never enter a cover.  The search is deterministic.
"""

import os

BITS = [1 << i for i in range(64)]


def split_parts(adj, mask):
    """Connected components of the induced subgraph on mask."""
    parts = []
    rest = mask
    while rest:
        seed = rest & -rest
        comp = seed
        frontier = seed
        while frontier:
            reach = 0
            f = frontier
            while f:
                lsb = f & -f
                reach |= adj[lsb.bit_length() - 1]
                f ^= lsb
            frontier = reach & rest & ~comp
            comp |= frontier
        parts.append(comp)
        rest &= ~comp
    return parts


def solve_graph(n, adj):
    """Size of a minimum vertex cover of one graph given by bitmasks."""
    bits = BITS
    deg = [0] * n
    rest = 0
    deg_sum = 0
    min_deg = 100
    max_deg = 0
    for v in range(n):
        a = adj[v]
        d = a.bit_count()
        deg[v] = d
        deg_sum += d
        if a:
            rest |= bits[v]
            if d < min_deg:
                min_deg = d
            if d > max_deg:
                max_deg = d
    if not rest:
        return 0

    if max_deg <= 2:
        # Every component is a path (cover = size // 2) or a cycle
        # (cover = ceil(size / 2), recognised by edges == size).
        cover = 0
        for comp in split_parts(adj, rest):
            size = comp.bit_count()
            edges = 0
            m = comp
            while m:
                lsb = m & -m
                edges += deg[lsb.bit_length() - 1]
                m ^= lsb
            cover += size // 2 if edges < 2 * size else (size + 1) // 2
        return cover

    # Relabel sparse irregular graphs by increasing degree: the colouring
    # then meets low-degree vertices first, which tightens its bounds.
    if deg_sum <= 8 * rest.bit_count() and max_deg - min_deg >= 3 and n >= 24:
        order = sorted(range(n), key=deg.__getitem__)
        pos = [0] * n
        for i, v in enumerate(order):
            pos[v] = i
        new_adj = [0] * n
        new_deg = [0] * n
        rest = 0
        for v in range(n):
            m = adj[v]
            nm = 0
            while m:
                lsb = m & -m
                nm |= bits[pos[lsb.bit_length() - 1]]
                m ^= lsb
            new_adj[pos[v]] = nm
            new_deg[pos[v]] = deg[v]
            if nm:
                rest |= bits[pos[v]]
        adj = new_adj
        deg = new_deg

    closed = [adj[v] | bits[v] for v in range(n)]
    do_reduce = min_deg <= 2
    cover = 0
    stack = split_parts(adj, rest)
    while stack:
        mask = stack.pop()
        size = mask.bit_count()
        taken = 0
        if do_reduce:
            while mask:
                forced = -1
                m = mask
                while m:
                    lsb = m & -m
                    v = lsb.bit_length() - 1
                    m ^= lsb
                    nb = adj[v] & mask
                    d = nb.bit_count()
                    if d <= 1:
                        forced = v
                        break
                    if d == 2:
                        a = (nb & -nb).bit_length() - 1
                        b = (nb ^ bits[a]).bit_length() - 1
                        if adj[a] & bits[b]:
                            forced = v
                            break
                if forced < 0:
                    break
                taken += 1
                mask &= ~closed[forced]
            if not mask:
                cover += size - taken
                continue
            if taken:
                parts = split_parts(adj, mask)
                if len(parts) > 1:
                    cover += size - taken - sum(p.bit_count() for p in parts)
                    stack.extend(parts)
                    continue
        elif max_deg >= size - 1:
            # Drop universal vertices: each is adjacent to the whole
            # component, so alpha is unchanged (and at least 1).
            dropped = 0
            m = mask
            while m:
                lsb = m & -m
                v = lsb.bit_length() - 1
                m ^= lsb
                if deg[v] == size - 1:
                    mask ^= lsb
                    dropped += 1
            if dropped:
                if not mask:
                    cover += size - 1
                    continue
                # What remains may be paths/cycles (e.g. a wheel's rim).
                low = True
                m = mask
                while m:
                    lsb = m & -m
                    v = lsb.bit_length() - 1
                    m ^= lsb
                    if (adj[v] & mask).bit_count() > 2:
                        low = False
                        break
                if low:
                    # Alpha of the remainder adds up over its components;
                    # the dropped universal vertices offer only 1.
                    alpha = 1
                    total = 0
                    for comp in split_parts(adj, mask):
                        csize = comp.bit_count()
                        edges = 0
                        m = comp
                        while m:
                            lsb = m & -m
                            edges += (adj[lsb.bit_length() - 1] & comp).bit_count()
                            m ^= lsb
                        total += csize - (csize // 2 if edges < 2 * csize
                                          else (csize + 1) // 2)
                    cover += size - max(alpha, total)
                    continue

        # Greedy independent set: starting lower bound for alpha(mask).
        blocked = 0
        best = 0
        m = mask
        while m:
            lsb = m & -m
            v = lsb.bit_length() - 1
            m ^= lsb
            if not blocked & lsb:
                best += 1
                blocked |= closed[v]

        def expand(rsize, p, adj=adj, closed=closed, bits=bits):
            nonlocal best
            # Greedy clique cover of p: order[] lists the vertices colour
            # class by colour class, bounds[i] is the colour of order[i],
            # an upper bound on how many of order[:i+1] an independent
            # set can still take.
            order = []
            bounds = []
            q = p
            colour = 0
            while q:
                colour += 1
                avail = q
                while avail:
                    lsb = avail & -avail
                    v = lsb.bit_length() - 1
                    order.append(v)
                    bounds.append(colour)
                    q ^= lsb
                    avail &= adj[v]
            for i in range(len(order) - 1, -1, -1):
                if rsize + bounds[i] <= best:
                    return
                v = order[i]
                bit = bits[v]
                newp = p & ~closed[v]
                if newp:
                    expand(rsize + 1, newp)
                elif rsize + 1 > best:
                    best = rsize + 1
                p ^= bit

        expand(0, mask)
        cover += size - taken - best
    return cover


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in sorted(os.listdir(in_dir)):
        if entry.endswith(".in"):
            name = entry
            break
    if name is None:
        return
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    answers = []
    pos = 1
    for _ in range(nums[0]):
        n = nums[pos]
        m = nums[pos + 1]
        pos += 2
        adj = [0] * n
        end = pos + 2 * m
        for u, v in zip(nums[pos:end:2], nums[pos + 1:end:2]):
            adj[u] |= BITS[v]
            adj[v] |= BITS[u]
        pos = end
        answers.append(str(solve_graph(n, adj)))
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(answers))
        fh.write("\n")


if __name__ == "__main__":
    main()
