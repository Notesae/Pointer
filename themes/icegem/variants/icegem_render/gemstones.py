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
        ("#102f59", "#125693", "#138fca", "#55dafa", "#b6faff", "#ffffff"),
        ("#7865ff", "#ffce55"),
        0.61,
        12,
        0.55,
    ),
    "Mint": Gemstone(
        "祖母绿",
        "step",
        ("#032e31", "#005444", "#008863", "#15ce91", "#8cfcd3", "#ffffff"),
        ("#7bfcff", "#dcff7c"),
        0.32,
        8,
        0.52,
    ),
    "Violet": Gemstone(
        "紫水晶",
        "chevron",
        ("#241448", "#402080", "#7534c8", "#ae6bf7", "#e6bfff", "#ffffff"),
        ("#74bfff", "#ff7fc7"),
        0.56,
        14,
        0.59,
    ),
    "RosePink": Gemstone(
        "粉色尖晶石",
        "brilliant",
        ("#57123a", "#90144d", "#da226b", "#ff6097", "#ffbad9", "#ffffff"),
        ("#b796ff", "#ffb350"),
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
    path = coords(outline)
    parts = [
        (
            f'<defs><clipPath id="girdle"><polygon points="{path}"/></clipPath>'
            '<radialGradient id="spark"><stop stop-color="#ffffff"/>'
            f'<stop offset=".32" stop-color="{stone.tint(0.94)}" stop-opacity=".72"/>'
            f'<stop offset="1" stop-color="{stone.tint(0.76)}" stop-opacity="0"/></radialGradient></defs>'
        ),
        f'<polygon points="{path}" fill="{stone.tint(0.32)}"/>',
        '<g clip-path="url(#girdle)">',
    ]

    def plane(points, tone, opacity=1):
        fill = stone.tint(tone) if isinstance(tone, (float, int)) else tone
        parts.append(f'<polygon points="{coords(points)}" fill="{fill}" fill-opacity="{opacity:.3f}"/>')

    def edge(points, tone, thickness, opacity):
        parts.append(
            f'<polyline points="{coords(points)}" fill="none" stroke="{stone.tint(tone)}" '
            f'stroke-width="{thickness}" stroke-opacity="{opacity:.3f}" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )

    def gradient(name, points, start, end, stops):
        colors = "".join(
            f'<stop offset="{offset}" stop-color="{stone.tint(value)}"/>' for offset, value in stops
        )
        parts.append(
            f'<defs><linearGradient id="{name}" gradientUnits="userSpaceOnUse" '
            f'x1="{start[0]:.3f}" y1="{start[1]:.3f}" x2="{end[0]:.3f}" y2="{end[1]:.3f}">'
            f"{colors}</linearGradient></defs>"
        )
        plane(points, f"url(#{name})")

    # Adjacent crown facets see different parts of the light source. A dark return
    # beside each reflection preserves contrast when the whole stone is 12 pixels wide.
    for i, bearing in enumerate((0.28, 2.25, 4.06, 5.16)):
        a, b = outline[i], outline[(i + 1) % 4]
        c, d = table[(i + 1) % 4], table[i]
        incidence = light - bearing
        flash = reflection(incidence, stone.polish)
        return_light = 0.5 + 0.5 * math.sin(incidence * 2)
        bright = 0.55 + 0.24 * return_light + 0.39 * flash
        shade = 0.10 + 0.22 * (1 - return_light) + 0.25 * reflection(incidence + 1.55, 5)
        if stone.cut == "step":
            u, v = mix(a, d, 0.49), mix(b, c, 0.49)
            gradient(f"step{i}", [a, b, v, u], a, b, ((0, bright), (0.6, bright - 0.18), (1, shade)))
            gradient(f"crown{i}", [u, v, c, d], d, c, ((0, shade), (0.68, shade + 0.15), (1, bright)))
            edge([u, v], 0.98, 0.15, 0.68)
        else:
            joint = mix(a, b, 0.57 if i in (0, 2) else 0.43)
            gradient(f"crown{i}", [a, b, c, d], a, b, ((0, shade), (0.52, shade + 0.16), (1, bright)))
            face = bright if i % 2 == 0 else shade
            gradient(f"mirror{i}", [joint, c, d], d, c, ((0, face - 0.17), (0.65, face + 0.11), (1, face)))
            plane([a, joint, d], 0.26 + 0.62 * (1 - return_light) if i % 2 else shade)
            if stone.cut in ("brilliant", "radiant"):
                plane([joint, mix(d, c, 0.55), c], 0.19 + 0.77 * return_light)
            if stone.cut == "radiant":
                plane([joint, b, mix(b, c, 0.55)], stone.spectrum[i % 2], 0.28 + 0.52 * flash)
        glint = reflection(incidence - 0.65, stone.polish)
        plane([mix(a, b, 0.08), mix(a, b, 0.92), mix(b, c, 0.4)], 0.99, 0.14 + 0.8 * glint)
        # The far crown returns a split image of the light. Keep its two colours
        # on opposite sides of a white seam instead of blending them together.
        energy = reflection(light - (i - 2) * math.pi / 2 - 0.09, stone.polish // 2)
        if energy > 0.01:
            start = mix(a, b, 0.38)
            end = mix(d, c, 0.84)
            parts.append(
                f'<defs><linearGradient id="prism{i}" gradientUnits="userSpaceOnUse" '
                f'x1="{start[0]:.3f}" y1="{start[1]:.3f}" x2="{end[0]:.3f}" y2="{end[1]:.3f}">'
                f'<stop offset=".14" stop-color="{stone.spectrum[0]}"/>'
                '<stop offset=".49" stop-color="#ffffff"/>'
                f'<stop offset=".81" stop-color="{stone.spectrum[1]}"/></linearGradient></defs>'
            )
            plane(
                [mix(a, b, 0.12), mix(a, b, 0.69), end, mix(c, d, 0.58)],
                f"url(#prism{i})",
                stone.fire * energy,
            )
        edge([a, d], 0.94, 0.18, 0.6)

    # The pavilion returns a moving band of colour through the table.
    sweep = 0.5 + 0.23 * math.sin(2 * light - 0.8)
    gradient(
        "window",
        table,
        top,
        bottom,
        ((0, 0.9), (sweep - 0.17, 0.51), (sweep, 0.83), (sweep + 0.16, 0.45), (1, 0.19)),
    )
    glow = reflection(light - 1.44, stone.polish)
    back = reflection(light - 3.35, stone.polish)
    if stone.cut == "step":
        inner = [mix(p, middle, 0.33) for p in table]
        for i, a in enumerate(table):
            j = (i + 1) % 4
            value = 0.46 + 0.34 * math.cos(light * 2 + i * math.pi / 2)
            plane([a, table[j], inner[j], inner[i]], value, 0.88)
        edge(inner + [inner[0]], 0.86, 0.14, 0.65)
    elif stone.cut == "scissor":
        plane([top, middle, west], 0.92 - 0.35 * back, 0.78)
        plane([top, east, middle], 0.33 + 0.60 * glow, 0.67)
        plane([east, bottom, middle], 0.86 - 0.56 * glow, 0.9)
        plane([west, bottom, middle], 0.24 + 0.60 * back, 0.85)
        plane([west, mix(top, east, 0.52), middle], 0.98, 0.62)
    elif stone.cut == "chevron":
        for i, offset in enumerate((0.38, 0.72, 1)):
            u, v = mix(top, west, offset), mix(top, east, offset)
            point_down = mix(top, bottom, offset * 0.82)
            plane([u, point_down, v], (0.38, 0.82, 0.28)[i] + 0.16 * math.sin(light + i), 0.86)
        plane([west, bottom, middle], stone.spectrum[1], 0.36 + 0.48 * back)
        plane([east, bottom, middle], 0.79 - 0.41 * glow, 0.86)
    else:
        for i, a in enumerate(table):
            b = table[(i + 1) % 4]
            joint = mix(a, b, 0.52)
            value = 0.5 + 0.5 * math.cos(2 * light + i * 1.7)
            plane([a, joint, middle], 0.20 + 0.68 * value, 0.9)
            plane([joint, b, middle], 0.95 - 0.66 * value, 0.94)

    # A narrow return from the pavilion travels across the table at an oblique angle.
    def section(t):
        if t < 0.5:
            return mix(top, west, t * 2), mix(top, east, t * 2)
        return mix(west, bottom, 2 * t - 1), mix(east, bottom, 2 * t - 1)

    near, far = section(sweep + 0.081)[0], section(sweep - 0.081)[1]
    end_left, end_right = section(sweep + 0.115)[0], section(sweep - 0.015)[1]
    plane([near, far, end_right, end_left], 1, 0.1 + 0.56 * glow + 0.32 * back)
    edge(table + [top], 0.99, 0.19, 0.64)
    edge([west, middle, east], 1, 0.21, 0.32 + 0.56 * glow)
    # Fire is confined to refracted wedges on the two sides of an illuminated junction.
    # Independent lobes let one junction fade before the next one lights up.
    for center, a, b, bearing in (
        (east, top, bottom, 0.24),
        (west, bottom, top, 2.33),
        (bottom, east, west, 4.34),
    ):
        incidence = light - bearing
        energy = reflection(incidence, stone.polish)
        for side_index, neighbor in enumerate((a, b)):
            sparkle = reflection(incidence + (0.17 if side_index else -0.17), stone.polish)
            plane(
                [center, mix(center, neighbor, 0.7), mix(center, middle, 0.28)],
                stone.spectrum[side_index],
                stone.fire * (0.10 + 0.90 * sparkle),
            )
            plane([center, mix(center, neighbor, 0.63), mix(center, middle, 0.10)], 1, sparkle * 0.82)
        if energy < 0.004:
            continue
        reach = 1.65 + energy * 2.35
        width_ray = 0.15 + 0.22 * energy
        x, y = center
        parts.append(
            f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{1.8 + 1.1 * energy:.3f}" '
            f'fill="url(#spark)" fill-opacity="{energy:.3f}"/>'
        )
        star = [
            (x, y - reach),
            (x + width_ray, y - width_ray * 0.6),
            (x + reach * 0.82, y),
            (x + width_ray, y + width_ray * 0.6),
            (x, y + reach),
            (x - width_ray, y + width_ray * 0.6),
            (x - reach * 0.82, y),
            (x - width_ray, y - width_ray * 0.6),
        ]
        plane(star, 1, min(1, energy * 1.55))
        parts.append(
            f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{0.32 + 0.48 * energy:.3f}" '
            f'fill="#ffffff" fill-opacity="{energy:.3f}"/>'
        )
    parts.append("</g>")
    edge(outline + [tip], 0.055, 0.64, 1)
    bevel = [mix(p, point(0, 0.61), 0.078) for p in outline]
    edge([bevel[3], bevel[0], bevel[1]], 0.98, 0.37, 0.96)
    edge([bevel[1], bevel[2], bevel[3]], 0.85, 0.27, 0.86)
    return "".join(parts)
