"""Crystal cuts in the approved master’s coordinate system."""

from dataclasses import dataclass
from enum import Enum
from functools import cache

from static_trace import A, B, D

Point = tuple[float, float]
# The two crowns meet on this outline and share a common axis.
GIRDLE = (A, B, (720, 533), D)
CULET = (443, 316)


class Cut(Enum):
    SCISSOR = "剪式切割"
    STEP = "阶梯切割"
    MIXED = "混合切割"
    BRILLIANT = "明亮式切割"
    ZIRCON = "改良明亮式切割"


@dataclass(frozen=True)
class Gem:
    name: str
    cut: Cut
    # Reflected colours from extinction to white. Fire and flash width are
    # relative art controls for cursor scale, not gemological measurements.
    tones: tuple[str, ...]
    fire: float
    width: float
    cross_tones: tuple[str, ...] = ()


GEMS = {
    "IceBlue": Gem(
        "海蓝宝",
        Cut.SCISSOR,
        ("061849", "103b84", "137ac7", "4abeef", "87e6ff", "cdfaff", "ffffff"),
        0.42,
        1.12,
    ),
    "Mint": Gem(
        "祖母绿",
        Cut.STEP,
        ("001c21", "004136", "00755b", "00ba80", "3cf7b0", "a4ffde", "ffffff"),
        0.22,
        1.55,
    ),
    "Violet": Gem(
        "坦桑石",
        Cut.MIXED,
        ("110937", "301174", "6322c9", "9153fa", "be8aff", "edcfff", "ffffff"),
        0.52,
        1.05,
        ("050942", "102193", "2845df", "526bff", "8ea8ff", "dceaff", "ffffff"),
    ),
    "RosePink": Gem(
        "粉色尖晶石",
        Cut.BRILLIANT,
        ("480627", "880241", "cc0357", "ff3480", "ff81aa", "ffceda", "ffffff"),
        0.55,
        0.78,
    ),
    "Amber": Gem(
        "金色锆石",
        Cut.ZIRCON,
        ("44102a", "90300b", "de5700", "ff9d0a", "ffd348", "fff39f", "ffffff"),
        1,
        0.87,
    ),
}


@cache
def rgb(color):
    return bytes.fromhex(color)


def shade(palette, value):
    value = max(0, min(6, value))
    i = min(5, int(value))
    a, b = rgb(palette[i]), rgb(palette[i + 1])
    return "#" + bytes(round(x + (y - x) * (value - i)) for x, y in zip(a, b)).hex()


def between(a: Point, b: Point, t=0.5) -> Point:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


# Parallel corresponding edges keep each cut plane flat during rotation.
CROWN_RATIO = 0.55
CROWN = tuple(between(CULET, corner, CROWN_RATIO) for corner in GIRDLE)


@dataclass(frozen=True)
class Facet:
    vertices: tuple[Point, ...]
    start: float
    end: float
    direction: float  # azimuth in turns


def scissors(a, b, c, d, angle):
    # The diagonal pairs share a crossing point on each elongated facet.
    left, right = between(a, b, 0.58), between(d, c, 0.42)
    for i, (p, q, r, s) in enumerate(((a, left, right, d), (left, b, c, right))):
        cross = between(between(p, r), between(q, s), 0.35)
        yield Facet((p, q, cross), 4.9 - 4 * i, 2.3 + 3 * i, angle + 0.07)
        yield Facet((q, r, cross), 1.3 + 4 * i, 3.7, angle + 0.26)
        yield Facet((r, s, cross), 4.1, 0.4 + 5 * i, angle - 0.04)
        yield Facet((s, p, cross), 0.5 + 4 * i, 2.8 + 3 * i, angle + 0.44)


def steps(a, b, c, d, angle, levels):
    for i, (t, low, high) in enumerate(levels):
        p, q = between(a, d, t), between(b, c, t)
        # Each step has a small clipped end that reflects the adjacent side.
        yield Facet((a, between(a, b, 0.87), q, p), low, high, angle + 0.11 * i)
        yield Facet((between(a, b, 0.87), b, q), high, 1.2, angle - 0.08 * i)
        a, b = p, q


def brilliant(a, b, c, d, angle, split):
    # Star, kite and paired upper girdle facets.
    waist = between(a, b)
    peak = between(waist, between(d, c), 0.48)
    yield Facet((d, c, peak), 5.9, 2.3, angle)
    for i, (end, corner) in enumerate(((a, d), (b, c))):
        shoulder = between(end, waist, 0.68 if split else 0.45)
        yield Facet((end, shoulder, peak), 0.45 + 4 * i, 3.5 + 2 * i, angle + 0.24 * i)
        yield Facet((shoulder, waist, peak), 5.8 - 4 * i, 4.3, angle - 0.14 * i)
        if split:
            mid = between(end, corner, 0.67)
            yield Facet((end, peak, mid), 3.6, 0.25 + i, angle + 0.37)
            yield Facet((mid, peak, corner), 1.7 + 4 * i, 5.7 - 4 * i, angle - 0.09)
        else:
            yield Facet((end, peak, corner), 5.6 - 5 * i, 1.2 + 3 * i, angle + 0.42)


def crown(cut: Cut, table=CROWN, girdle=GIRDLE, edges=range(4)) -> tuple[Facet, ...]:
    faces = []
    for i in edges:
        j = (i + 1) % 4
        a, b, c, d = girdle[i], girdle[j], table[j], table[i]
        angle = i / 4
        if cut == Cut.SCISSOR:
            faces.extend(scissors(a, b, c, d, angle))
        elif cut == Cut.STEP:
            levels = ((0.24, 0.8, 4.5), (0.43, 5.8, 3.3), (1, 0.2, 2.6))
            faces.extend(steps(a, b, c, d, angle, levels))
        elif cut == Cut.MIXED:
            p, q = between(a, d, 0.32), between(b, c, 0.32)
            faces.extend(steps(a, b, q, p, angle, ((1, 0.5, 4.9),)))
            faces.extend(brilliant(p, q, c, d, angle, False))
        else:
            faces.extend(brilliant(a, b, c, d, angle, cut == Cut.ZIRCON))
    return tuple(faces)


def pavilion(cut: Cut, culet=CULET, table=CROWN, edges=range(4)) -> tuple[Facet, ...]:
    """Inner facets converging at the summit of either crown."""
    faces = []
    for i in edges:
        a, b = table[i], table[(i + 1) % 4]
        angle = 0.125 + i / 4
        if cut == Cut.STEP:
            levels = ((0.14, 5.4, 2), (0.21, 0.3, 3), (0.32, 4.7, 1.5), (1, 1.3, 3.9))
            faces.extend(steps(a, b, culet, culet, angle, levels))
        elif cut == Cut.SCISSOR:
            shoulder = between(a, b, 0.68 if i % 2 else 0.32)
            keel = between(a, culet, 0.56)
            faces.extend(
                (
                    Facet((a, shoulder, keel), 1.5, 5.6, angle + 0.2),
                    Facet((keel, shoulder, culet), 5.6, 2.5, angle),
                    Facet((shoulder, b, culet), 1.1 + 3 * (i % 2), 4.7, angle - 0.08),
                )
            )
        elif cut == Cut.MIXED:
            shoulder = between(a, b, 0.39)
            knee = between(shoulder, culet, 0.4)
            faces.extend(
                (
                    Facet((a, shoulder, knee), 5.9, 2.6, angle),
                    Facet((shoulder, b, knee), 2, 0.2, angle + 0.18),
                    Facet((b, culet, knee), 4.3, 1, angle + 0.31),
                    Facet((a, knee, culet), 0.5, 4.7, angle - 0.11),
                )
            )
        else:
            for j in range(2):
                p, q = between(a, b, j / 2), between(a, b, (j + 1) / 2)
                split = between(p, q, 0.65 if j else 0.35)
                direction = angle + j / 8
                faces.append(Facet((p, split, culet), 1.9 + 3 * j, 0.1, direction))
                # Eight extra lower facets in the modified zircon cut.
                if cut == Cut.ZIRCON:
                    lower = between(split, culet, 0.56)
                    faces.append(Facet((split, q, lower), 0.8, 5.9, direction + 0.4))
                    split = lower
                faces.append(Facet((split, q, culet), 5.9 - 3 * j, 3.8, direction + 0.29))
    return tuple(faces)
