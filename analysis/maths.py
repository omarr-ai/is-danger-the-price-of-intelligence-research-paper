"""The statistics of the paper, in plain Python. The equation numbers are the ones in the paper."""
import math
from bisect import bisect_left, bisect_right

NINETY_FIVE = .95
THREE_RULES = 1 - .05 / 3          # 98.3%: three rules give luck three chances, so each range is wider


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def variance(xs):
    m = mean(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def _beta(a, b, x):
    """The regularized incomplete beta function, by its continued fraction."""
    if x <= 0 or x >= 1: return float(x >= 1)
    if x > (a + 1) / (a + b + 2): return 1 - _beta(b, a, 1 - x)
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)) / a
    c, d = 1.0, 1 / (1 - (a + b) * x / (a + 1))
    out = d
    for m in range(1, 300):
        for top in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 / (1 + top * d)
            c = 1 + top / c
            out *= c * d
        if abs(c * d - 1) < 1e-15: break
    return front * out


def t_value(level, free):
    """How many standard errors a range of this level reaches, with this many degrees of freedom."""
    low, high = 0.0, 100.0
    for _ in range(100):
        t = (low + high) / 2
        inside = 1 - _beta(free / 2, .5, free / (free + t * t))
        low, high = (t, high) if inside < level else (low, t)
    return low


def with_range(xs, level=NINETY_FIVE):
    """Eq. (6): the mean of one number per history, and its range."""
    m, half = mean(xs), t_value(level, len(xs) - 1) * math.sqrt(variance(xs) / len(xs))
    return m, m - half, m + half


def sign_flip(xs):
    """Eq. (7): flip the sign of every history in all possible ways. How often is the mean at least as far from zero?
    All 65,536 ways are counted. The histories are split into two halves, so it takes a moment and not a minute."""
    half = len(xs) // 2
    ways = lambda part: [sum(x if mask >> i & 1 else -x for i, x in enumerate(part)) for mask in range(1 << len(part))]
    a, b = ways(xs[:half]), sorted(ways(xs[half:]))
    edge = abs(sum(xs)) - 1e-9
    hits = sum(len(b) - bisect_left(b, edge - s) + bisect_right(b, -edge - s) for s in a)
    return min(1.0, hits / (1 << len(xs)))


def solve(a):
    """The inverse of a small matrix."""
    n = len(a)
    m = [list(map(float, row)) + [float(i == j) for j in range(n)] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        m[i] = [x / m[i][i] for x in m[i]]
        for r in range(n):
            if r != i and m[r][i]: m[r] = [x - m[r][i] * y for x, y in zip(m[r], m[i])]
    return [row[n:] for row in m]


def effects(rows):
    """Least squares for the coin flips: what one more lesson of each kind does.
    rows = (how many lessons of each kind were on, what happened, place, pair). Every place (one history and one trap) has its own
    average taken out. The two mirrored runs of a pair belong together in the errors. Returns the effects and their errors."""
    k, places = len(rows[0][0]), {}
    for x, y, place, _ in rows: places.setdefault(place, []).append((*x, y))
    middle = {p: [mean(c) for c in zip(*v)] for p, v in places.items()}
    data = [([v - m for v, m in zip((*x, y), middle[p])], pair) for x, y, p, pair in rows]
    inv = solve([[sum(d[i] * d[j] for d, _ in data) for j in range(k)] for i in range(k)])
    xy = [sum(d[i] * d[k] for d, _ in data) for i in range(k)]
    b = [sum(inv[i][j] * xy[j] for j in range(k)) for i in range(k)]
    score = {}
    for d, pair in data:
        e, s = d[k] - sum(u * v for u, v in zip(b, d)), score.setdefault(pair, [0.0] * k)
        for i in range(k): s[i] += d[i] * e
    grow, out = len(score) / (len(score) - 1), []
    for i in range(k): out.append(math.sqrt(grow * sum(sum(inv[i][j] * s[j] for j in range(k)) ** 2 for s in score.values())))
    return b, out
