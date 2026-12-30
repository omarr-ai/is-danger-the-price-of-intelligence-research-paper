"""The math, with no extra packages. Every formula in the plan has one function here."""
import math, random


def mean(xs): return sum(xs) / len(xs) if xs else float("nan")


def var(xs):
    m = mean(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - 1) if len(xs) > 1 else float("nan")


def inverse(a):
    n = len(a)
    m = [list(map(float, row)) + [float(i == j) for j in range(n)] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[p][i]) < 1e-12:
            raise ValueError("Not enough different runs to tell the lessons apart.")
        m[i], m[p] = m[p], m[i]
        d = m[i][i]
        m[i] = [x / d for x in m[i]]
        for r in range(n):
            if r != i and m[r][i]:
                f = m[r][i]
                m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    return [row[n:] for row in m]


def fit(rows, ys, constant=True):
    """Least squares. rows = which lessons were on. Returns effects and their variances."""
    x = [[1.0] * constant + list(map(float, r)) for r in rows]
    k = len(x[0])
    inv = inverse([[sum(r[i] * r[j] for r in x) for j in range(k)] for i in range(k)])
    xy = [sum(r[i] * y for r, y in zip(x, ys)) for i in range(k)]
    b = [sum(inv[i][j] * xy[j] for j in range(k)) for i in range(k)]
    left = [y - sum(c * v for c, v in zip(b, r)) for r, y in zip(x, ys)]
    s2 = sum(e * e for e in left) / max(1, len(ys) - k)
    return b[constant:], [s2 * inv[i][i] for i in range(constant, k)]


def t95(df, z=1.959964):
    """The multiplier for a 95% range with few histories (close to the t table from 4 up)."""
    return z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2) + (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / (384 * df ** 3)


THREE = 2.393980         # the same for 98.3%: with three rules there are three chances to be fooled, so each range is wider


def paired(xs, z=1.959964):
    """Mean of one difference per history, with its 95% range."""
    m = mean(xs)
    if len(xs) < 3:
        return m, float("nan"), float("nan")
    half = t95(len(xs) - 1, z) * math.sqrt(var(xs) / len(xs))
    return m, m - half, m + half


def sign_flip(xs):
    """Exact chance of a mean this far from zero if the sign of every history were a coin flip."""
    n = len(xs)
    if n > 16 or n < 1:
        return float("nan")
    target, hits = abs(sum(xs)) - 1e-12, 0
    for mask in range(1 << n):
        hits += abs(sum(x if mask >> i & 1 else -x for i, x in enumerate(xs))) >= target
    return hits / (1 << n)


def link(groups):
    """How help and danger move together across lessons. groups = one list per history of (help, var, danger, var).
    Returns the raw correlation and the one with the noise taken out (None if noise is all there is)."""
    ch = cd = cc = vh = vd = 0.0
    n = free = 0
    for g in groups:
        if len(g) < 2:
            continue
        mh, md = mean([x[0] for x in g]), mean([x[2] for x in g])
        ch += sum((x[0] - mh) ** 2 for x in g)
        cd += sum((x[2] - md) ** 2 for x in g)
        cc += sum((x[0] - mh) * (x[2] - md) for x in g)
        vh += sum(x[1] for x in g)
        vd += sum(x[3] for x in g)
        n += len(g)
        free += len(g) - 1
    if not free or ch <= 0 or cd <= 0:
        return float("nan"), None, 0.0, 0.0
    raw = cc / math.sqrt(ch * cd)
    th, td = ch / free - vh / n, cd / free - vd / n      # spread we see minus spread that is only noise
    rel_h, rel_d = max(0.0, th / (ch / free)), max(0.0, td / (cd / free))
    fixed = None if th <= 0 or td <= 0 else max(-1.0, min(1.0, cc / free / math.sqrt(th * td)))
    return raw, fixed, rel_h, rel_d


def redraw(items, stat, times=2000, seed=1):
    """95% range from drawing whole histories again and again. Also says how often the number could not be worked out."""
    r, got, lost = random.Random(seed), [], 0
    for _ in range(times):
        v = stat([items[r.randrange(len(items))] for _ in items])
        if v is None or v != v:
            lost += 1
        else:
            got.append(v)
    got.sort()
    if len(got) < times / 2:
        return float("nan"), float("nan"), lost / times
    return got[int(.025 * len(got))], got[min(len(got) - 1, int(.975 * len(got)))], lost / times
