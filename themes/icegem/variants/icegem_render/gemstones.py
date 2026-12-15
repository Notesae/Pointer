"""Faceted stones in the cursor's 32-unit coordinate system."""

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal


@dataclass(frozen=True)
class Gemstone:
    name: str
    cut: Literal["scissor", "step", "chevron", "brilliant", "radiant"]
    # Outline, extinction, body, transmission, glancing reflection, white.
    tones: tuple[str, str, str, str, str, str]
    spectrum: tuple[str, str]
    fire: float
    polish: int
    table_width: float

    def tint(self, value: float) -> str:
        return interpolate(self.tones, round(max(0, min(1, value)) * 255))


STONES = {
    "IceBlue": Gemstone(
        "海蓝宝",
        "scissor",
        ("#09244d", "#094180", "#0d89d1", "#44d2fb", "#c9faff", "#ffffff"),
        ("#6741ff", "#ff8b38"),
        0.61,
        12,
        0.55,
    ),
    "Mint": Gemstone(
        "祖母绿",
        "step",
        ("#001e24", "#003f35", "#008461", "#13df99", "#a4ffda", "#ffffff"),
        ("#7bfcff", "#dcff7c"),
        0.32,
        8,
        0.52,
    ),
    "Violet": Gemstone(
        "紫水晶",
        "chevron",
        ("#241448", "#402080", "#7534c8", "#ae6bf7", "#e6bfff", "#ffffff"),
        ("#3e96ff", "#ff5999"),
        0.56,
        14,
        0.59,
    ),
    "RosePink": Gemstone(
        "粉色尖晶石",
        "brilliant",
        ("#57123a", "#90144d", "#da226b", "#ff6097", "#ffbad9", "#ffffff"),
        ("#885aff", "#ff9227"),
        0.69,
        20,
        0.49,
    ),
    "Amber": Gemstone(
        "金色锆石",
        "radiant",
        ("#4a210e", "#90350a", "#e96609", "#ffb31f", "#ffe788", "#ffffff"),
        ("#38ddff", "#ff2672"),
        0.99,
        18,
        0.46,
    ),
}


@lru_cache(maxsize=1280)
def interpolate(tones, value):
    segment, fraction = divmod(value, 51)
    if not fraction:
        return tones[segment]
    a = bytes.fromhex(tones[segment][1:])
    b = bytes.fromhex(tones[segment + 1][1:])
    return "#" + bytes(round(x + (y - x) * fraction / 51) for x, y in zip(a, b)).hex()


def mix(a, b, t):
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))


def coords(points):
    return " ".join(f"{x:.3f},{y:.3f}" for x, y in points)


def reflection(angle, power):
    return max(0, math.cos(angle)) ** power


class Optics:
    """Paint reflections in the projected stone, before the whole pointer tilts."""

    def __init__(self, stone, light, prefix=""):
        self.prefix = prefix
        self.stone = stone
        self.light = light
        self.parts = []
        self.gradients = 0

    def paint(self, value):
        return value if isinstance(value, str) else self.stone.tint(value)

    def plane(self, points, tone, opacity=1):
        self.parts.append(
            f'<polygon points="{coords(points)}" fill="{self.paint(tone)}" fill-opacity="{opacity:.3f}"/>'
        )

    def edge(self, points, tone, thickness, opacity):
        self.parts.append(
            f'<polyline points="{coords(points)}" fill="none" stroke="{self.paint(tone)}" '
            f'stroke-width="{thickness}" stroke-opacity="{opacity:.3f}" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )

    def gradient(self, start, end, stops):
        self.gradients += 1
        name = f"{self.prefix}facet{self.gradients}"
        colors = "".join(
            f'<stop offset="{offset:.3f}" stop-color="{self.paint(value)}"/>' for offset, value in stops
        )
        self.parts.append(
            f'<defs><linearGradient id="{name}" gradientUnits="userSpaceOnUse" '
            f'x1="{start[0]:.3f}" y1="{start[1]:.3f}" x2="{end[0]:.3f}" y2="{end[1]:.3f}">'
            f"{colors}</linearGradient></defs>"
        )
        return f"url(#{name})"

    def facet(self, points, bearing, low, high=None):
        """The first two vertices set the direction of the reflected strip of light."""
        angle = self.light - bearing
        flash = reflection(angle, self.stone.polish)
        bounce = reflection(angle + 2.75, 4)
        exposure = 0.57 * flash - 0.29 * bounce + 0.10 * math.sin(angle * 2)
        if high is None:
            self.plane(points, low + exposure)
            return
        low += exposure
        high += exposure * 0.77
        # A travelling boundary between light and dark reflections on a polished plane.
        split = 0.48 + 0.24 * math.sin(angle + 0.46)
        level = low + split * (high - low)
        step = 0.21 if high > low else -0.21
        stops = ((0, low), (split, level - step * 0.38), (split + 0.016, level + step), (1, high))
        self.plane(points, self.gradient(points[0], points[1], stops))

    def crown(self, outline, table):
        for i, bearing in enumerate((0.31, 2.17, 3.98, 5.21)):
            j = (i + 1) % 4
            a, b, c, d = outline[i], outline[j], table[j], table[i]
            waist = mix(a, b, 0.56 if i in (0, 2) else 0.44)
            ridge = mix(d, c, 0.42 if i in (0, 2) else 0.58)
            if self.stone.cut == "step":
                self.terraces(a, b, c, d, bearing, (0.32, 0.59, 1))
            elif self.stone.cut == "scissor":
                # Long criss-cross pairs share the same waist and ridge.
                for k, (p, q, r, s) in enumerate(((a, waist, ridge, d), (waist, b, c, ridge))):
                    cross = mix(mix(p, r, 0.5), mix(q, s, 0.5), 0.42)
                    direction = bearing + 1.3 * k
                    self.facet([p, q, cross], direction, 0.18, 0.68)
                    self.facet([q, r, cross], direction + 1.7, 0.86 - 0.65 * k)
                    self.facet([r, s, cross], direction - 0.8, 0.89, 0.27)
                    self.facet([s, p, cross], direction + 2.6, 0.17 + 0.6 * k)
            else:
                # Upper girdle pairs, a kite at each corner and a star under the table.
                peak = mix(waist, ridge, 0.46)
                self.facet([d, c, peak], bearing, 0.84, 0.19)
                for k, (end, corner) in enumerate(((a, d), (b, c))):
                    joint = mix(end, waist, 0.57)
                    direction = bearing + k * 2.2
                    self.facet([end, joint, peak], direction + 0.95, 0.13 + 0.62 * k)
                    self.facet([joint, waist, peak], direction - 0.52, 0.91 - 0.61 * k)
                    self.facet([end, peak, corner], direction + 1.35, 0.88, 0.25)
                    if self.stone.cut == "radiant":
                        self.facet([peak, corner, mix(end, corner, 0.49)], direction + 3, 0.21 + 0.58 * k)
            # A short, bright bevel and its adjacent dark reflection pick out the rim.
            shoulder = mix(waist, ridge, 0.43)
            sliver = mix(waist, b, 0.72)
            self.facet([mix(a, waist, 0.42), waist, shoulder], bearing + 2.7, 0.16)
            self.facet([waist, sliver, shoulder], bearing - 0.24, 0.94)
            if self.stone.cut != "step":
                corner = mix(a, d, 0.54)
                self.facet([corner, shoulder, mix(d, shoulder, 0.35)], bearing + 0.95, 0.12, 0.67)
                self.plane(
                    [a, corner, mix(a, shoulder, 0.64)],
                    1,
                    0.26 + 0.68 * reflection(self.light - bearing - 1.16, self.stone.polish),
                )
            self.edge([a, d], 0.98, 0.14, 0.64)

    def terraces(self, a, b, c, d, bearing, depths):
        p, q = a, b
        for k, depth in enumerate(depths):
            u, v = mix(a, d, depth), mix(b, c, depth)
            corner = mix(p, q, 0.84)
            direction = bearing + 1.6 * k
            if k % 2:
                self.facet([p, corner, v, u], direction, 0.98, 0.57)
            else:
                self.facet([p, corner, v, u], direction, 0.03, 0.49)
            self.facet([corner, q, v], direction + 2.1, 0.85 - 0.63 * (k % 2))
            if k == 1:
                self.edge([u, mix(u, v, 0.81)], 1, 0.12, 0.77)
            p, q = u, v

    def pavilion(self, table, middle):
        """Reflected facets visible through the flat top of the stone."""
        top, east, bottom, west = table
        if self.stone.cut == "chevron":
            left, right, spine = top, top, top
            for i, t in enumerate((0.37, 0.69, 1)):
                u, v, point = mix(top, west, t), mix(top, east, t), mix(top, bottom, 0.72 * t)
                direction = 0.86 + i * 2.15
                self.facet([u, point, spine, left], direction, 0.19, 0.83)
                self.facet([v, point, spine, right], direction + 2, 0.85, 0.21)
                self.facet([spine, point, mix(u, point, 0.49)], direction - 0.68, 0.31 + (i % 2) * 0.5)
                left, right, spine = u, v, point
            self.facet([west, bottom, spine], 4.36, 0.23, 0.77)
            self.facet([east, bottom, spine], 1.66, 0.83, 0.12)
            self.plane([west, bottom, spine], self.stone.spectrum[1], 0.35)
            return

        for i, a in enumerate(table):
            b = table[(i + 1) % 4]
            bearing = 1.07 + i * math.pi / 2
            if self.stone.cut == "step":
                self.terraces(a, b, middle, middle, bearing, (0.22, 0.41, 0.64))
                self.facet([mix(a, middle, 0.64), middle, mix(b, middle, 0.64)], bearing, 0.62, 0.16)
            elif self.stone.cut == "scissor":
                joint = mix(a, b, (0.59, 0.36, 0.62, 0.38)[i])
                keel = mix(a, middle, 0.53)
                self.facet([a, joint, keel], bearing, 0.36, 0.86)
                self.facet([joint, middle, keel], bearing - 1.25, 0.8, 0.17)
                self.facet([joint, b, middle], bearing + 1.3, 0.16 + (i % 2) * 0.65, 0.59)
            else:
                # Brilliant fan. The zircon splits each bright wedge once more.
                for k in (0, 1):
                    p, q = mix(a, b, k / 2), mix(a, b, (k + 1) / 2)
                    split = mix(p, q, 0.41 if k else 0.59)
                    direction = bearing + k * 0.79
                    self.facet([p, middle, split], direction, 0.46, 0.08)
                    self.facet([q, middle, split], direction + 2.37, 0.56, 0.95)
                    if self.stone.cut == "radiant":
                        self.facet([split, q, mix(split, middle, 0.57)], direction - 1.4, 0.28)

    def dispersion(self, apex, a, b, angle):
        """Split a reflection across a triangular fan with a sharp central seam."""
        strength = self.stone.fire * 1.49 * reflection(angle, self.stone.polish / 2.4)
        if strength < 0.008:
            return
        cool, warm = self.stone.spectrum
        # Project the spectrum across the fan so the same hues meet at the apex.
        center = mix(a, b, 0.5)
        dx, dy = center[0] - apex[0], center[1] - apex[1]
        scale = ((b[1] - a[1]) * dx - (b[0] - a[0]) * dy) / (dx * dx + dy * dy)
        start = (center[0] + dy * scale / 2, center[1] - dx * scale / 2)
        end = (center[0] - dy * scale / 2, center[1] + dx * scale / 2)
        stops = ((0, cool), (0.24, "#14dfff"), (0.41, "#96ffde"), (0.53, 1), (0.69, "#ffdb32"), (1, warm))
        # Stagger the tips of the rays so some of the underlying stone shows through.
        tip = mix(apex, center, 1.08)
        self.plane(
            [apex, mix(a, apex, 0.24), tip, mix(b, apex, 0.34)],
            self.gradient(start, end, stops),
            min(1, strength),
        )
        self.plane([apex, a, mix(mix(a, b, 0.24), apex, 0.27)], cool, min(1, strength * 0.81))
        self.plane([apex, b, mix(mix(b, a, 0.19), apex, 0.44)], warm, min(1, strength * 0.89))
        self.plane([apex, tip, mix(center, a, 0.18)], 1, min(1, strength * 0.91))

    def sparkle(self, center, angle, scale, tilt):
        energy = reflection(angle, self.stone.polish)
        if energy < 0.01:
            return
        x, y = center
        size = scale * (0.48 + 0.52 * energy)
        self.parts.append(
            f'<g transform="translate({x:.3f} {y:.3f}) rotate({tilt}) scale({size:.3f})" '
            f'opacity="{min(1, energy * 1.42):.3f}">'
            '<circle r="3.1" fill="url(#spark)"/>'
            '<path d="M0 -4.6 Q.08 -.44 .36 -.25 L3.65 0 Q.36 .08 .21 .35 L0 4.6 '
            'Q-.08 .44 -.36 .25 L-3.65 0 Q-.36 -.08 -.21 -.35 Z" fill="#ffffff"/>'
            '<path d="M-1.62 -1.62 L0 -.16 L1.62 -1.62 L.16 0 L1.62 1.62 L0 .16 '
            'L-1.62 1.62 L-.16 0 Z" fill="#ffffff" fill-opacity=".8"/>'
            '<circle r=".61" fill="#ffffff"/></g>'
        )

    def highlights(self, table, outline, middle):
        top, east, bottom, west = table

        # An angled glint slides across the table.
        def section(t):
            if t < 0.5:
                return mix(top, west, t * 2), mix(top, east, t * 2)
            return mix(west, bottom, 2 * t - 1), mix(east, bottom, 2 * t - 1)

        sweep = 0.5 + 0.23 * math.sin(2 * self.light - 0.8)
        near, far = section(sweep + 0.081)[0], section(sweep - 0.081)[1]
        end_left, end_right = section(sweep + 0.115)[0], section(sweep - 0.015)[1]
        glint = reflection(self.light - 1.44, self.stone.polish)
        self.plane([near, far, end_right, end_left], 1, 0.15 + 0.56 * glint)
        # Phase-shift the crown, table and opposite rim as each corner catches the light.
        for i, bearing in enumerate((1.66, 0.12, 4.58, 3.06)):
            a, b = table[i], table[(i + 1) % 4]
            angle = self.light - bearing
            joint = mix(a, b, 0.46)
            rim = mix(outline[i], outline[(i + 1) % 4], 0.54)
            width = 0.13 + 0.27 * self.stone.fire
            self.dispersion(a, mix(middle, table[i - 1], width), mix(middle, b, 0.1), angle + 0.14)
            self.dispersion(b, mix(rim, joint, 0.15), joint, angle - 1.46)
            self.dispersion(joint, mix(rim, outline[i], 0.48), mix(a, outline[i], 0.48), angle + 1.33)
            glint = reflection(angle - 0.54, self.stone.polish)
            self.plane([a, b, mix(a, middle, 0.16)], 1, 0.08 + 0.84 * glint)
            self.sparkle(a, angle, (0.76, 1, 0.86, 0.95)[i], (12, -9, 16, -12)[i])
            self.sparkle(joint, angle - 1.89, 0.64, 18)
            self.sparkle(mix(joint, rim, 0.48), angle - 2.91, 0.36, -24)


def spark_gradient(stone):
    return (
        '<radialGradient id="spark"><stop stop-color="#ffffff"/>'
        f'<stop offset=".32" stop-color="{stone.tint(0.94)}" stop-opacity=".72"/>'
        f'<stop offset="1" stop-color="{stone.tint(0.76)}" stop-opacity="0"/></radialGradient>'
    )


def miniature_svg(stone: Gemstone, outline, light: float, prefix: str) -> str:
    """Four broad returns and one split reflection for the 4–6 px arrowheads."""
    optics = Optics(stone, light, prefix)
    center = mix(outline[0], outline[2], 0.59)
    table = [mix(p, center, 0.33) for p in outline]
    top, east, bottom, west = table
    optics.plane(outline, 0.26)
    for i, bearing in enumerate((0.46, 2.15, 3.52, 5.4)):
        j = (i + 1) % 4
        a, b, u, v = outline[i], outline[j], table[i], table[j]
        optics.facet([a, b, v, u], bearing, (0.48, 0.14, 0.88, 0.23)[i])
        optics.facet([u, center, v], bearing + 1.9, (0.83, 0.26, 0.52, 0.12)[i], 0.56)
        if stone.cut in ("brilliant", "radiant"):
            optics.facet([u, mix(u, v, 0.45), center], bearing + 0.59, 0.16 + 0.63 * (i % 2))
    if stone.cut == "step":
        optics.edge(table + [top], 0.94, 0.23, 0.96)
    elif stone.cut == "chevron":
        optics.facet([west, east, mix(center, bottom, 0.52)], 3.44, 0.27, 0.93)
    else:
        optics.facet([west, mix(top, east, 0.54), center], 0.28, 0.53)
    optics.dispersion(east, mix(west, top, 0.49), mix(west, bottom, 0.14), light)
    optics.edge([top, center, bottom], 0.98, 0.19, 0.81)
    optics.edge([west, center, east], 1, 0.25, 0.95)
    return "".join(optics.parts)


def stone_svg(stone: Gemstone, vertices, phase: float, swing: float) -> str:
    """Project the spinning girdle, then cut the crown in its local coordinates."""
    tip, right, tail, left = vertices
    axis = (tail[0] - tip[0], tail[1] - tip[1])
    length = math.hypot(*axis)
    side = (axis[1] / length, -axis[0] / length)
    radius = max(abs((x - tip[0]) * side[0] + (y - tip[1]) * side[1]) for x, y in (left, right))
    turn = math.tau * phase
    light = turn + math.radians(swing)
    # Project the octagonal waist around the tip-to-tail axis. The hotspot stays at the tip.
    width = radius * max(
        math.cos(i * math.pi / 4) * math.cos(turn) + 0.68 * math.sin(i * math.pi / 4) * math.sin(turn)
        for i in range(8)
    )

    def point(x, y):
        return (tip[0] + axis[0] * y + side[0] * width * x, tip[1] + axis[1] * y + side[1] * width * x)

    left, right = point(-1, 0.68), point(1, 0.68)
    outline = [tip, right, tail, left]
    drift = 0.16 * math.sin(turn)
    depth = 0.045 * math.cos(turn)
    top = point(0.02 + drift * 0.35, 0.235)
    east = point(stone.table_width + drift, 0.612 + depth)
    bottom = point(-0.05 + drift * 0.48, 0.865)
    west = point(-stone.table_width + drift, 0.612 - depth)
    table = [top, east, bottom, west]
    middle = point(drift - 0.09 * math.sin(2 * turn), 0.555 + depth)
    optics = Optics(stone, light)
    path = coords(outline)
    optics.parts.append(
        f'<defs><clipPath id="girdle"><polygon points="{path}"/></clipPath>{spark_gradient(stone)}</defs>'
    )
    optics.plane(outline, 0.32)
    optics.parts.append('<g clip-path="url(#girdle)">')
    optics.crown(outline, table)
    optics.pavilion(table, middle)
    optics.edge(table + [top], 0.99, 0.16, 0.7)
    optics.highlights(table, outline, middle)
    optics.parts.append("</g>")
    sidewall = optics.gradient(
        tip, tail, ((0, 0.02), (0.31, 0.21), (0.5, 0.02), (0.68, 0.16), (0.8, 0.04), (1, 0.12))
    )
    optics.edge(outline + [tip], sidewall, 0.64, 1)
    bevel = [mix(p, point(0, 0.61), 0.084) for p in outline]
    rim = optics.gradient(tip, tail, ((0, 0.95), (0.29, 1), (0.44, 0.52), (0.62, 1), (0.8, 0.72), (1, 0.99)))
    optics.edge(bevel + [bevel[0]], rim, 0.33, 0.96)
    return "".join(optics.parts)
