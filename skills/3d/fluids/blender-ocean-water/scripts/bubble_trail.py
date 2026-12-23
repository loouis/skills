"""The trail of bubbles behind a surfboard, seen from under the water. Plain Python with numpy; no Blender needed.

    line = Line(ages, centre, up)             where the water that touched the tail `age` seconds ago is NOW (see follow())
    places, radii, number = trail(line, t, fins=[(-.09, .10, .09, .14), (.09, .10, .09, .14)])
    height = folds(line, t, side, age, fins)  thin folds in the skin of the water: move the water mesh by this along `up`

What a real one looks like, and what each part is for: references/under-water.md.
The rule that keeps it alive: a bubble is numbered from the start of the film. All that is random about it hangs on its number and on the moment it left the board, never on the frame. So it is the same bubble in every picture."""
import numpy as np

SET = dict(life=.50,        # seconds of film a bubble is followed
           half=.19,        # half the width of the trail at full width, metres
           tail=.15,        # half the width of the board's tail
           size=.00062,     # middle radius, metres
           low=900000, high=450000, band=700000, fin=2000000, rope=60000, big=3500,   # bubbles alive at once, before the thinning
           amount=1.,       # a share of all those; the size grows to match, so a quick look keeps its brightness but turns grainy
           widen=2.6,       # how fast it opens with age
           wander=.26,      # how far the water has wandered sideways when it is old: the whole trail bends together
           free=.95,        # metres behind the board (half its length) where each strand starts to go its own way
           loose=.10,       # how far a strand strays from its neighbours, metres
           edge=.062, rope_width=.055, deep=.095,
           gap=.9, gap_at=.50, gap_width=.34,   # the dark stripe between the two edges
           far=.32,         # what is left of the crowd far back
           seed=3)


def of(number, k, s=0):
    """A random number from 0 to 1 that belongs to a bubble."""
    x = np.asarray(number, np.int64).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15) + np.uint64((k * 0xBF58476D1CE4E5B9 + s * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF)
    x ^= x >> np.uint64(30); x *= np.uint64(0xBF58476D1CE4E5B9); x ^= x >> np.uint64(27); x *= np.uint64(0x94D049BB133111EB); x ^= x >> np.uint64(31)
    return (x >> np.uint64(11)).astype(np.float64) / 2 ** 53


def bell(number, k, s=0):
    return np.sqrt(-2 * np.log(np.maximum(of(number, k, s), 1e-12))) * np.cos(2 * np.pi * of(number, k + 50, s))


def soft(a, b, c, s):
    """Smooth noise, -1 to 1."""
    f = [np.floor(v).astype(np.int64) for v in np.broadcast_arrays(a, b, c)]
    w = [v - q for v, q in zip(np.broadcast_arrays(a, b, c), f)]
    w = [q * q * q * (q * (q * 6 - 15) + 10) for q in w]
    out = 0
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                out = out + (w[0] if i else 1 - w[0]) * (w[1] if j else 1 - w[1]) * (w[2] if k else 1 - w[2]) * (2 * of((f[0] + i) * 73856093 ^ (f[1] + j) * 19349663 ^ (f[2] + k) * 83492791, 7, s) - 1)
    return out


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Line:
    def __init__(self, ages, centre, up):
        """ages (n,) from 0 up; centre (n, 3): the middle of the trail now, at the surface; up (n, 3): out of the water. Give it smooth: a dent right behind the board puts a kink in every strand.
        centre[0] lies on the tail edge, not behind it, and the line leaves level: its first direction is carried on under the board to the fins."""
        self.ages, self.c = np.asarray(ages, float), np.asarray(centre, float)
        self.up = unit(np.asarray(up, float))
        self.way = unit(np.gradient(self.c, self.ages, axis=0))   # the way the trail runs, away from the board
        self.up = unit(self.up - (self.up * self.way).sum(1, keepdims=True) * self.way)
        self.side = np.cross(self.up, self.way)
        self.speed = float(np.linalg.norm(self.c[1] - self.c[0]) / (self.ages[1] - self.ages[0]))   # metres a second, just behind the tail

    def at(self, age):
        """Age below 0 = still ahead of the tail, under the board: that is where the fins are."""
        g = lambda q: np.stack([np.interp(age, self.ages, q[:, i]) for i in range(3)], 1)
        ahead = np.minimum(np.asarray(age) - self.ages[0], 0)[:, None] * self.speed * self.way[0]
        return g(self.c) + ahead, unit(g(self.up)), unit(g(self.side))


def follow(start, speed, up, ages, steps=40):
    """Lines through the water's own speed. start(age) = where the tail was `age` seconds ago; speed(places) and up(places) come from the surface, evened out over about 20 cm. Returns the centre line for Line()."""
    out = []
    for age in ages:
        q, n = np.array(start(age), float)[None], max(1, int(np.ceil(steps * age / max(ages[-1], 1e-9))))
        for _ in range(n if age > 0 else 0):
            h = age / n
            q = q + speed(q + speed(q) * h * .5) * h
        out.append(q[0])
    c = np.array(out)
    return Line(ages, c, up(c))


def born(count, life, t):
    """The bubbles in the water at time t: their numbers, ages, and the moments they left."""
    rate = count / life
    i = np.arange(int(np.ceil((t - life) * rate)), int(np.floor(t * rate)) + 1)
    left = (i + of(i, 99) - .5) / rate
    return i, np.clip(t - left, 0, life), left


def wander(P):
    """How far the water has wandered sideways: more with age. Water that left together moves together, so it is a wave in the strand and not a cloud."""
    grow = lambda age: P['wander'] * (1 - np.exp(-(age / .17) ** 1.7))
    return lambda age, left, s, q=0.: grow(age) * (.8 * soft(left * 15 + q * .31, age * 2.5 + q, 0 * left, s) + .55 * soft(left * 36, age * 4 + q * 1.7, 0 * left, s + 1) + .26 * soft(left * 85, age * 6 + q * 2.3, 0 * left, s + 2) * ss(.05, .3, age))


def trail(line, t, fins=(), **settings):
    """fins: (side, depth, tip, root) for each fin, in metres seen from the middle of the tail edge. tip and root: how far AHEAD of the tail the lower and the upper end of its trailing edge are.
    The line has to start on the tail edge itself. Returns places (n, 3), radii (n,), number (n,). The same number is the same bubble in every frame."""
    P = {**SET, **settings}
    T, h, sd, wav, out = P['life'], P['half'], P['seed'], wander(P), []
    tail = min(P['tail'] / h, 1.)
    wide = lambda age: (tail + (1 - tail) * ss(0, .12, age)) * (1 + P['widen'] * age)   # as wide as the tail at the tail
    end = lambda age, a=.55: (P['far'] + (1 - P['far']) * np.exp(-age / .13)) * (1 - ss(a * T, T, age))   # thins out with age

    count_of = lambda k: max(1, int(P[k] * P['amount']))

    metres = lambda age: age * line.speed   # behind the tail
    slim = lambda age: .30 + .70 * ss(0, .6, metres(age))   # a strand is a thread where it leaves the board

    def begin(f, s, age):   # no two strands start alike. Six in ten are there on the edge itself; the rest come in within the first hand's width. A common fade-in would draw a straight upright edge with a gap in front of it
        late, ramp, there = .09 * of(f, 41, s) ** 2, .02 + .10 * of(f, 42, s), np.where(of(f, 44, s) < .6, .45 + .55 * of(f, 45, s), 0)
        return (.30 + 1.0 * of(f, 43, s)) * (there + (1 - there) * ss(late, late + ramp, metres(age)))

    def stray(f, s, age, left, k):   # each strand goes its own way, so they cross and part and do not run side by side like a comb
        free = P['loose'] * ss(.35 * P['free'], 1.9 * P['free'], metres(age))
        return free * (1.5 * soft(left * 8 + f * 1.93, age * 2, f * .77 + .5, s + 20 + k) + .7 * soft(left * 21 + f * 2.71, age * 4, f * 1.31 + .5, s + 21 + k))

    def put(i, s, age, side, deep, size, keep):
        c, up, sd_ = line.at(age)
        r = size * P['size'] / np.sqrt(min(P['amount'], 1.)) * (.45 + 1.1 * of(i, 31, s) ** 2.2)
        m = of(i, 32, s) < keep
        out.append(((c + sd_ * side[:, None] - up * np.maximum(deep, .0015)[:, None])[m], r[m], (i * 64 + s % 64)[m]))

    def strands(i, s, left, age, many):   # a bubble rides in a strand: random dots look like snow
        f = np.floor(of(i, 3, s) * many)
        return f, soft(f * 3.71 + .5, left * 26, age * 3, s + 4), np.clip(.36 + 1.15 * soft(f * 5.13 + .5, left * 11, 0 * left, s + 5) + .6 * soft(f * 2.17, left * 48, age * 4, s + 6) * ss(0, .12, age), .02, 1.3)

    def depth(i, s, f, age, left, k):   # each strand at a depth of its own: a flat band vanishes when seen edge on
        return .002 + np.maximum(.45 * wav(age, left, s + 50, f * .05), 0) + (.006 + k * P['deep'] * ss(-.05, .30, age)) * np.clip(of(f + 7 * s, 12, s) ** 1.4 + .35 * soft(f * 2.9 + .5, left * 22, age * 3, s + 8) * ss(0, .2, age) + .10 * bell(i, 2, s) * slim(age), 0, 1.6) + np.abs(stray(f, s, age, left, 3)) * .8

    for lane, crowd, s, thin, thick in ((-1., count_of('low'), 11, .010, P['edge']), (.95, count_of('high'), 21, .007, P['edge'] * .6)):   # the two pale edges
        i, age, left = born(crowd, T, t)
        f, q, m = strands(i, s, left, age, 16)
        w = thin + thick * ss(.02, .45, age)
        side = lane * wide(age) * h - lane * np.abs(bell(f + 17 * s, 8, s)) * w * 1.3 * (1 - ss(0, .10, age)) + bell(f + 17 * s, 8, s) * w * .8 * ss(0, .10, age) + q * w * 1.1 + bell(i, 1, s) * w * np.where(of(i, 9, s) < .6, .16, .75) * slim(age) + wav(age, left, s) * .8 + stray(f, s, age, left, 0)
        put(i, s, age, side, depth(i, s, f, age, left, 1.), 1., m * end(age) * begin(f, s, age))
    i, age, left = born(count_of('band'), T, t)   # fine strands between them, with the dark stripe left open
    f, q, m = strands(i, sd, left, age, 46)
    l = ((f + .5 + 1.6 * (of(f, 46, sd) - .5)) / 46 * 2 - 1) * (.98 + .05 * ss(0, .1, age)) + q * .16 * ss(0, .25, age) + bell(i, 1, sd) * np.where(of(i, 9, sd) < .6, .012, .05) * slim(age)
    stripe = 1 - P['gap'] * np.exp(-((l + P['gap_at']) / P['gap_width']) ** 2) * ss(0, .03, age)
    put(i, sd, age, l * wide(age) * h + wav(age, left, 43, l * 1.3) * .7 + stray(f, sd, age, left, 0), depth(i, sd, f, age, left, .8), .85, m * (.35 + .65 * np.abs(np.clip(l, -1, 1)) ** 1.6) * stripe * end(age) * begin(f, sd, age))
    for j, fin in enumerate(fins):   # the brightest part: air the fin tips pull down. It hangs at their depth, so from a low angle this is the lower edge you see, with a gap up to the surface
        at, deep, tip_at, root_at = (*fin, 0., 0.)[:4]
        s = 30 + j
        i, age, left = born(count_of('fin'), T, t)
        f = np.floor(of(i, 3, s) * 12)
        tip = of(i, 14, s) < .82
        down_edge = np.where(tip, 1 - .35 * of(f + 5 * s, 17, s) ** 2, of(i, 15, s))   # where on the trailing edge it leaves: 0 at the board, 1 at the tip
        lead = (root_at + (tip_at - root_at) * down_edge) / line.speed   # the fin stands ahead of the tail, so its bubbles start there
        behind, left = age - lead, left + lead
        age = np.maximum(behind, 0)   # everything else is counted from the tail, so that bubbles and folds stay together
        f, q, m = strands(i, s, left, age, 12)
        w = .004 + P['rope_width'] * 1.3 * ss(0, .30, age)
        tall = deep * (.45 + .55 * np.exp(-age / .22)) + .35 * wav(age, left, s + 3)
        side = at * wide(age) / tail + (bell(f + 9 * s, 8, s) * .7 + q * .9 + bell(i, 1, s) * np.where(of(i, 9, s) < .45, .2, .8) * slim(age)) * w * .6 + wav(age, left, s) * 1.25 + stray(f, s, age, left, 0) * .8
        down = tall * down_edge + np.where(tip, (.002 + .045 * ss(0, .30, age)) * (.6 * bell(f + 5 * s, 11, s) + np.where(of(i, 9, s) < .5, .15, .8) * bell(i, 13, s)), 0) + stray(f, s, age, left, 3) * .55
        put(i, s, behind, side, down, .95, begin(f, s, behind + lead) * m * np.where(tip, .62 + .38 * np.exp(-age / .08), .16 + .7 * np.exp(-age / .05)) * end(age, .50))
        s = 45 + j   # in the middle of it, the thin rope the spinning water gathers
        i, age, left = born(count_of('rope'), T, t)
        behind, left = age - tip_at / line.speed, left + tip_at / line.speed
        age = np.maximum(behind, 0)
        r = .0016 + P['rope_width'] * .42 * ss(0, .40, age)
        turn = (i % 2) * np.pi + left * 2 * np.pi * 16 + 9. * (1 - np.exp(-age / .12))
        a, b = np.cos(turn) * .6 * r + bell(i, 5, s) * r * .4, np.sin(turn) * .6 * r + bell(i, 6, s) * r * .4
        put(i, s, behind, at * wide(age) / tail + a + wav(age, left, 30 + j) * 1.25, deep * np.exp(-age / .12) + .010 + .02 * ss(.1, .4, age) + b, .9, np.clip(.55 + .9 * soft(left * 21, 0 * left, age * 2, s + 5), .04, 1) * end(age, .35))
    i, age, left = born(count_of('big'), T, t)   # a few larger ones that sparkle
    put(i, 60, age, (2.7 * of(i, 3, 9) - 1.35) * h * wide(age) + wav(age, left, 71), .004 + .05 * of(i, 4, 9) ** 2, 2.4, end(age))
    return tuple(np.concatenate([o[k] for o in out]) for k in range(3))


def folds(line, t, side, age, fins=(), **settings):
    """Height in metres (mostly downwards) for points of the water mesh at `side` metres from the middle line and `age` seconds behind the tail: one thin fold for each fin, which grows wavy, and the broad shallow furrow of the board.
    From below they are the dark wavy threads and the darker stripe. The mesh needs cells of about 5 mm there."""
    P = {**SET, **settings}
    h, wav, left, tail = P['half'], wander(P), t - age, min(P['tail'] / P['half'], 1.)
    wide = (tail + (1 - tail) * ss(0, .12, age)) * (1 + P['widen'] * age)
    w, z = .007 + .016 * ss(0, .25, age), 0 * side
    for j, fin in enumerate(fins):
        at = fin[0]
        e = (side - at * wide / tail - wav(age, left, 30 + j) * 1.25) / w
        z = z + (-np.exp(-e * e) + .45 * np.exp(-((np.abs(e) - 1.7) / .8) ** 2)) * .011 * (.45 + .8 * np.abs(soft(left * 9, 0 * left, 0 * left, 39 + j)))
    b = h * (1 + P['widen'] * age)
    e = (side + P['gap_at'] * b) / (P['gap_width'] * b * .75)
    z = z + .012 * (-np.exp(-e * e) + .5 * np.exp(-((np.abs(e) - 1.6) / .6) ** 2)) * ss(.01, .08, age)
    return z * ss(0, .012, age) * (1 - ss(.37 * P['life'], .68 * P['life'], age)) * ss(.42, .33, np.abs(side)) * (age > 0)
