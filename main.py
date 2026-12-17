"""Futoshiki Blitz solver.

Bitmask domains per cell, queue-driven propagation (singleton elimination
in row/column, inequality bound trimming through empty cells), hidden
singles in every row/column, and branching on the cell with the fewest
remaining values, largest value first. Reads /input/<id>.in and writes
/output/<id>.out; falls back to stdin/stdout when run by hand.
"""
import os
import sys

# Tables over 8-bit domain masks (bit v-1 set means value v is possible).
POP = [bin(i).count("1") for i in range(256)]
# TRIM_UP[m]: bits above m's smallest value (a cell that must exceed a
# cell with domain m keeps only these). TRIM_DOWN[m]: bits below m's
# largest value (a cell that must stay under m keeps only these).
# KEY[m]: m's smallest and largest bits packed; propagation effects of a
# cell depend only on those two bounds, so an unchanged key means the
# cell needs no reprocessing.
TRIM_UP = [0] * 256
TRIM_DOWN = [0] * 256
KEY = [0] * 256
for _m in range(1, 256):
    _lo = _m & -_m
    _hi = 1 << (_m.bit_length() - 1)
    TRIM_UP[_m] = (0xFF << (_lo.bit_length())) & 0xFF
    TRIM_DOWN[_m] = _hi - 1
    KEY[_m] = _lo | (_hi << 8)

# Solved-mask byte -> digit character, for bytes.translate output.
_mask_digit = bytearray(256)
for _v in range(1, 9):
    _mask_digit[1 << (_v - 1)] = 48 + _v
MASK_DIGIT = bytes(_mask_digit)

_STRUCT = {}  # N -> (peers, units)


def structure(n):
    got = _STRUCT.get(n)
    if got is not None:
        return got
    peers = []
    for r in range(n):
        for c in range(n):
            ps = [r * n + cc for cc in range(n) if cc != c]
            ps += [rr * n + c for rr in range(n) if rr != r]
            peers.append(tuple(ps))
    units = [tuple(r * n + c for c in range(n)) for r in range(n)]
    units += [tuple(r * n + c for r in range(n)) for c in range(n)]
    got = (peers, units)
    _STRUCT[n] = got
    return got


def solve(n, nums, pos, k):
    """nums[pos:pos+n*n] are the givens (0 empty), followed by k groups of
    four indices r1 c1 r2 c2 meaning cell (r1,c1) < cell (r2,c2).
    Returns the solved domain masks (one bit set per cell)."""
    peers, units = structure(n)
    cells = n * n
    full = (1 << n) - 1
    less = [None] * cells     # less[i]: cells that must exceed i
    greater = [None] * cells  # greater[i]: cells below i
    degree = [0] * cells
    seed = []
    q = pos + cells
    for _ in range(k):
        a = nums[q] * n + nums[q + 1]
        b = nums[q + 2] * n + nums[q + 3]
        q += 4
        la = less[a]
        if la is None:
            less[a] = [b]
        else:
            la.append(b)
        gb = greater[b]
        if gb is None:
            greater[b] = [a]
        else:
            gb.append(a)
        degree[a] += 1
        degree[b] += 1
        seed.append(a)
    dom0 = [full] * cells
    for i in range(cells):
        v = nums[pos + i]
        if v:
            dom0[i] = 1 << (v - 1)
            seed.append(i)

    pop = POP
    trim_up = TRIM_UP
    trim_down = TRIM_DOWN
    key_of = KEY

    def propagate(dom, prev, stack):
        # Duplicate queue entries are harmless: the prev-key check
        # below skips any cell whose bounds have not moved.
        push = stack.append
        pop_stack = stack.pop
        peers_l = peers
        less_l = less
        greater_l = greater
        trim_up_l = trim_up
        trim_down_l = trim_down
        key_l = key_of
        while stack:
            i = pop_stack()
            m = dom[i]
            if m == 0:
                return False
            key = key_l[m]
            if key == prev[i]:
                continue
            prev[i] = key
            if m & (m - 1) == 0:
                nmask = ~m
                for p in peers_l[i]:
                    pm = dom[p]
                    if pm & m:
                        nm = pm & nmask
                        if nm == 0:
                            return False
                        dom[p] = nm
                        push(p)
            li = less_l[i]
            if li:
                keep = trim_up_l[m]
                for j in li:
                    jm = dom[j]
                    nm = jm & keep
                    if nm != jm:
                        if nm == 0:
                            return False
                        dom[j] = nm
                        push(j)
            gi = greater_l[i]
            if gi:
                keep = trim_down_l[m]
                for j in gi:
                    jm = dom[j]
                    nm = jm & keep
                    if nm != jm:
                        if nm == 0:
                            return False
                        dom[j] = nm
                        push(j)
        return True

    def hidden_singles(dom):
        """Assign values that fit in only one cell of a row/column.
        Returns list of changed cells, or None on contradiction."""
        changed = []
        push = changed.append
        for unit in units:
            once = 0
            twice = 0
            multi = 0
            for i in unit:
                m = dom[i]
                twice |= once & m
                once |= m
                if m & (m - 1):
                    multi |= m
            if once != full:
                return None
            hid = once & ~twice & multi
            if hid:
                for i in unit:
                    m = dom[i]
                    h = m & hid
                    if h and h != m:
                        if h & (h - 1):
                            return None
                        dom[i] = h
                        push(i)
        return changed

    def search(dom, prev, stack):
        while True:
            if not propagate(dom, prev, stack):
                return None
            changed = hidden_singles(dom)
            if changed is None:
                return None
            if not changed:
                break
            stack = changed
        # Branch on the most constrained undecided cell.
        best = -1
        best_key = 99
        best_deg = -1
        for i in range(cells):
            c = pop[dom[i]]
            if 1 < c < best_key or (c == best_key and degree[i] > best_deg):
                best = i
                best_key = c
                best_deg = degree[i]
        if best < 0:
            return dom
        m = dom[best]
        while m:
            bit = 1 << (m.bit_length() - 1)
            m ^= bit
            child = dom[:]
            child[best] = bit
            got = search(child, prev[:], [best])
            if got is not None:
                return got
        return None

    return search(dom0, [0] * cells, seed)


def run(data):
    nums = list(map(int, data.split()))
    pos = 1
    out = bytearray()
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        cells = n * n
        solved = solve(n, nums, pos, k)
        pos += cells + 4 * k
        raw = bytes(solved).translate(MASK_DIGIT)
        buf = bytearray(b" " * (2 * cells))
        buf[0::2] = raw
        for r in range(n):
            buf[2 * n * (r + 1) - 1] = 10
        out += buf
    return bytes(out)


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    src = None
    for name in names:
        if name.endswith(".in"):
            src = name
            break
    if src is not None:
        with open("/input/" + src, "rb") as fh:
            data = fh.read()
        result = run(data)
        with open("/output/" + src[:-3] + ".out", "wb") as fh:
            fh.write(result)
    else:
        sys.stdout.buffer.write(run(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
