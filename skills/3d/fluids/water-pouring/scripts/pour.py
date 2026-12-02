"""Deterministic, reduced pour model. Lengths in mm, time in seconds, z up."""

from dataclasses import dataclass
import math
import numpy as np

G = 9810.0
N = 144
A = np.arange(N) * 2 * np.pi / N
UNIT = np.column_stack((np.cos(A), np.sin(A)))


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def skin(rows, bottom=False, top=False):
    """Triangulate consecutive CCW rings. Optional caps face -z and +z."""
    n = rows.shape[1]
    i = np.arange(rows.shape[0] * n).reshape(-1, n)
    a, b = i[:-1].ravel(), np.roll(i[:-1], -1, axis=1).ravel()
    f = [np.c_[a, b, a + n], np.c_[b, b + n, a + n]]
    if bottom:
        f.append(np.c_[np.zeros(n - 2, int), i[0, 2:], i[0, 1:-1]])
    if top:
        f.append(np.c_[np.full(n - 2, i[-1, 0]), i[-1, 1:-1], i[-1, 2:]])
    return rows.reshape(-1, 3), np.vstack(f).astype("i4")


@dataclass(frozen=True)
class Settings:
    radius: float = 35.0  # inner half-width
    rim: float = 95.0  # height above inner floor
    exponent: float = 3.6  # 2 = cylinder
    gap: float = 125.0  # vertical outlet to rim
    tilt: float = 7.0  # degrees toward -y
    speed: float = 1400.0  # initial mm/s along the nozzle axis
    duration: float = 5.25  # valve-open interval including ramps
    headroom: float = 9.0  # at rest, excluding meniscus
    seed: int = 42


class Pour:
    start = 0.5

    def __init__(self, cfg=Settings()):
        self.cfg = cfg
        limits = dict(
            radius=(24, 50),
            rim=(60, 135),
            exponent=(2, 5),
            gap=(35, 210),
            tilt=(0, 12),
            speed=(850, 2200),
            duration=(3, 10),
            headroom=(7, 20),
        )
        for name, (low, high) in limits.items():
            if not low <= getattr(cfg, name) <= high:
                raise ValueError(f"{name} outside fixture range [{low}, {high}]")
        self.stop = self.start + cfg.duration
        self.H = cfg.rim - cfg.headroom
        self.Z = cfg.rim + cfg.gap
        self.vz = cfg.speed * np.cos(np.radians(cfg.tilt))
        self.vy = -cfg.speed * np.sin(np.radians(cfg.tilt))
        self.y0 = -0.16 * cfg.radius - self.vy * self.flight(0.5 * self.H)
        k = cfg.exponent
        self.unit = UNIT / np.sum(abs(UNIT) ** k, axis=1)[:, None] ** (1 / k)
        # Generic straight tumbler with a flat inner floor.
        self.area = (
            4 * cfg.radius**2 * math.gamma(1 + 1 / k) ** 2 / math.gamma(1 + 2 / k)
        )
        emit = np.linspace(self.start, self.stop, 4097)
        v = self.valve(emit)
        integrated = np.r_[0, np.cumsum((v[1:] + v[:-1]) * 0.5 * np.diff(emit))]
        self.height = self.H * integrated / integrated[-1]
        self.arrive = emit + self.flight(self.height)
        self.Q = self.area * self.H / integrated[-1]
        self.r0 = np.sqrt(self.Q / (np.pi * cfg.speed))
        if (
            max(abs(self.y(0)), abs(self.y(cfg.rim))) + 1.2 * self.r0
            > 0.75 * cfg.radius
        ):
            raise ValueError("Jet too near wall for this model")
        self.last = self.arrive[-1]
        self.end = self.last + 2.65
        self._seed()

    def flight(self, z):
        d = np.maximum(0, self.Z - z)
        return 2 * d / (self.vz + np.sqrt(self.vz**2 + 2 * G * d))

    def falling(self, t):
        return self.Z - self.vz * t - 0.5 * G * t * t

    def y(self, z):
        return self.y0 + self.vy * self.flight(z)

    def valve(self, t):
        return ease((t - self.start) / 0.135) * ease((self.stop - t) / 0.26)

    def level(self, t):
        return np.interp(t, self.arrive, self.height)

    def energy(self, t):
        return ease(self.level(t) / 14) * ease((self.last + 0.12 - t) / 0.44)

    def waves(self, x, y, t):
        R, h = self.cfg.radius, self.level(t)
        a = 18.7 * t + 0.7 * np.sin(4.1 * t)
        crest = np.exp(
            -(
                (
                    (
                        y
                        + 0.12 * x
                        - 0.48 * R
                        - 4 * np.sin(0.72 * a)
                        - 2 * np.sin(0.1 * x + 0.65 * a)
                    )
                    / (0.32 * R)
                )
                ** 2
            )
        )
        waves = (8 + 1.6 * np.sin(0.87 * a)) * (crest - 0.25)
        waves += 0.59 * np.sin(0.25 * x + 0.31 * y - 28 * t + np.cos(0.12 * y + 12 * t))
        waves += 0.42 * np.cos(0.37 * y + 31 * t + np.cos(0.13 * x + 18 * t))
        wash = 2 * np.sin(y / R * 1.6) * np.sin(a) + 1.1 * np.sin(x / R) * np.cos(
            1.23 * a
        )
        wash *= np.exp(-max(t - self.last, 0) * 2.8) * ease(
            (self.last + 2.12 - t) / 0.5
        )
        return (waves * self.energy(t) + wash * ease(h / 9)) * (
            1 - 0.63 * ease((h - self.H + 16) / 15)
        )

    def band(self, r, z, shift=0):
        xy = self.unit * r
        xy[:, 1] += shift
        return np.column_stack((xy, np.broadcast_to(z, N)))

    def glass(self, t):
        """Rows outside up, inside down. Wet and dry meet at one ring."""
        R, H, h = self.cfg.radius, self.cfg.rim, self.level(t)
        dry = [
            self.band(r, z)
            for r, z in [
                (0.04, -4),
                (R, -4),
                (R + 1.5, -3.6),
                (R + 2, -2),
                (R + 2, 0),
                (R + 2, H - 3),
                (R + 2, H - 2),
                (R + 1.9, H - 0.6),
                (R + 1, H),
                (R + 0.1, H - 0.6),
                (R, H - 1.2),
                (R, H - 1.5),
            ]
        ]
        x, y = (R * self.unit).T
        meniscus = 0.74 * ease(h / 3)
        if h < 1.5:
            # Initial footprint spreads out from the impact on the floor.
            q = max(0.005, (h / 1.5) ** 0.4)
            shift = self.y(0) * (1 - q)
            contact = self.band(R * q, 0, shift)
            dry.extend([self.band(R, 0.04), self.band(R, 0), contact])
            wet = [contact, self.band(0.03, 0, shift)]
        else:
            z = np.maximum(
                0.001, (h + self.waves(x, y, t) + meniscus) * ease((h - 1.5) / 1.6)
            )
            if z.max() >= H - 1.5:
                raise ValueError("Wash reaches the rolled rim")
            contact = self.band(R, z)
            dry.extend([self.band(R, z + 0.35 * (H - 1.5 - z)), contact])
            wet = [
                contact,
                self.band(R, np.minimum(0.08, z * 0.25)),
                self.band(R, 0),
                self.band(R - 0.07, 0),
                self.band(0.03, 0),
            ]
        return np.stack(dry), np.stack(wet), meniscus

    def jet(self, z, t):
        z = z[:, None]
        tau = self.flight(z)
        q = t - tau
        speed = np.sqrt(self.cfg.speed**2 + 2 * G * np.maximum(self.Z - z, 0))
        r = self.r0 * np.sqrt(self.valve(q) * self.cfg.speed / speed)
        texture = (
            0.053 * np.sin(2 * A + 159 * q + 1.4 * np.sin(63 * q))
            + 0.036 * np.sin(3 * A - 214 * q)
            + 0.025 * np.cos(6 * A - 424 * q + 2.6 * np.sin(82 * q))
            + 0.02 * np.cos(318 * q)
        )
        r = np.maximum(0.025, r * (1 + texture))
        drift = ease((self.Z - z) / 60) * np.minimum(r, 1)
        x = r * np.cos(A) + drift * 0.32 * np.sin(113 * q)
        y = r * np.sin(A) + self.y(z) + drift * 0.35 * np.cos(128 * q)
        return np.stack((x, y, np.broadcast_to(z, x.shape)), axis=-1)

    def surface(self, t, contact, meniscus):
        h = self.level(t)
        live = self.start < t < self.last
        top = self.Z + 0.3 if t < self.stop else self.falling(t - self.stop)
        if h <= 0:
            if not live:
                return None
            return skin(
                self.jet(np.linspace(self.falling(t - self.start), top, 140), t),
                True,
                True,
            )
        energy = self.energy(t)
        plunge = (
            min(0.67 * h, 16 + 1.7 * np.sin(29 * t) + 1.1 * np.sin(45 * t)) * energy
        )
        center = h - plunge + 1.2 * ease(h / 0.4) * ease((2.7 - h) / 1.5)
        if live:
            stalk = self.jet(np.linspace(center, top, 144), t)
            inner = stalk[0]
        else:
            inner = self.band(0.03, center, self.y(h))
        u = np.linspace(0, 1, 65)[:, None, None]
        pool = contact * (1 - u) + inner * u
        x, y = pool[:, :, :2].transpose(2, 0, 1)
        d = np.hypot(x - inner[:, 0], y - inner[:, 1])
        width = 4.7 + 0.85 * np.cos(3 * A + 23 * t) + 0.5 * np.sin(5 * A - 17 * t)
        bowl = np.exp(-((d / width) ** 1.52))
        wall = np.hypot(x - contact[:, 0], y - contact[:, 1])
        z = h + self.waves(x, y, t) + meniscus * np.exp(-wall / 1.25)
        z = z * (1 - bowl) + center * bowl
        z += (
            energy
            * np.exp(-(((d - 6) / 5) ** 2))
            * np.minimum(1, d / 2)
            * (
                0.79 * np.sin(0.94 * d + 3 * A - 41 * t)
                + 0.67 * np.sin(0.57 * d - 6 * A + 34 * t)
            )
        )
        radial = u[:, :, 0]
        lip = 1.42 * np.exp(-(((radial - 0.14) / 0.11) ** 2)) * ease(h / 0.4)
        shallow = center * (0.42 + 0.58 * radial) + lip
        fade = ease((h - 1.6) / 2)
        z = fade * z + (1 - fade) * shallow
        z += (contact[:, 2] - z[0]) * np.exp(-29 * radial)
        pool[:, :, 2] = np.maximum(0.00001, z)
        pool[0], pool[-1] = contact, inner
        return skin(np.concatenate([pool[:-1], stalk]) if live else pool, top=True)

    def _seed(self):
        rng = np.random.default_rng(self.cfg.seed)
        count = int(520 * self.cfg.duration)
        self.birth = np.sort(rng.uniform(self.arrive[0], self.last - 0.06, count))
        self.r = np.clip(rng.lognormal(-0.57, 0.52, count), 0.19, 2.1)
        self.random = rng.random((count, 5))
        D = self.level(self.birth)
        self.d0 = np.minimum(0.53 * D, 15) * ease(D / 10)
        self.reach = np.maximum(self.d0, (D - 3) * (0.53 + 0.46 * self.random[:, 0]))
        self.fall = np.maximum(
            0.035, (self.reach - self.d0) / (310 + 220 * self.random[:, 1])
        )
        self.life = np.minimum(
            2.0,
            self.fall
            + 0.055
            + self.reach / (42 + 99 * self.r**0.78) * (0.75 + 0.42 * self.random[:, 2]),
        )

    def air(self, t):
        """Return stable ids, centers and xyz radii for small entrained gas."""
        (ids,) = np.where((t > self.birth) & (t < self.birth + self.life))
        age = t - self.birth[ids]
        down = np.minimum(1, age / self.fall[ids])
        up = np.maximum(0, (age - self.fall[ids]) / (self.life[ids] - self.fall[ids]))
        a, b = self.random[ids, 3:].T
        D = self.level(self.birth[ids])
        radius = self.cfg.radius
        d0 = self.d0[ids]
        d = (d0 + (self.reach[ids] - d0) * np.sin(np.pi / 2 * down)) * (1 - up**1.36)
        theta = 2 * np.pi * b + 0.52 * up + 0.08 * np.sin(age * 16 + a * 5)
        width = 2 + radius * (0.18 + 0.64 * a) * ease(D / 24) * (
            0.38 * ease(down) + 0.68 * ease(up * 1.93)
        )
        x = width * np.cos(theta)
        y = self.y(D) - 2 * down + width * np.sin(theta) + 8 * ease(up)
        k = self.cfg.exponent
        bound = np.maximum(1, (abs(x) ** k + abs(y) ** k) ** (1 / k) / (radius - 3))
        x, y = x / bound, y / bound
        r = self.r[ids]
        z = np.maximum(1.3 + r, self.level(t) - d + self.waves(x, y, t) * ease(up))
        clearance = self.level(t) + self.waves(x, y, t) - z
        # Keep gas below the approximate air sleeve during active flow.
        distance = np.hypot(x, y - self.y(self.level(t)))
        clearance -= (
            self.energy(t)
            * min(0.69 * self.level(t), 19)
            * np.exp(-((np.maximum(0, distance - self.r0) / 6) ** 1.5))
        )
        r = r * ease(age / 0.047) * ease((1 - up) / 0.09) * ease((clearance - 0.85) / r)
        oblate = (
            1.03 + 0.11 * ease((r - 0.5) / 0.95) + 0.055 * np.sin(theta + age * 23.6)
        )
        keep = r > 0.035
        return (
            ids[keep],
            np.c_[x, y, z][keep],
            np.c_[r * oblate, r * oblate, r / oblate**2][keep],
        )
