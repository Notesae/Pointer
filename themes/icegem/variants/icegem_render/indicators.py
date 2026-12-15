"""Small cursor indicators with shared jewel colours and native-pixel proportions."""

import math

from .gemstones import Gemstone, Optics, miniature_svg, mix, reflection, spark_gradient


def waiting_svg(stone: Gemstone, phase: float) -> str:
    """Three stones take turns lifting, catching the light and settling back."""
    gradients = (
        f'<defs>{spark_gradient(stone)}<radialGradient id="pulse">'
        f'<stop stop-color="{stone.tint(0.79)}" stop-opacity=".86"/>'
        f'<stop offset=".58" stop-color="{stone.tint(0.6)}" stop-opacity=".36"/>'
        f'<stop offset="1" stop-color="{stone.tint(0.45)}" stop-opacity="0"/></radialGradient></defs>'
    )
    parts = [gradients]
    outline = [(0, -5.45), (3.22, 0), (0, 5.45), (-3.22, 0)]
    for index, x in enumerate((7.8, 16, 24.2)):
        progress = (phase * 3 - index) % 3
        rise = min(progress / 0.42, (1 - progress) / 0.58)
        pulse = math.sin(max(0, rise) * math.pi / 2) ** 2
        angle = (progress - 0.42) * math.tau / 3
        scale = 0.85 + 0.29 * pulse
        y = 16 - 1.52 * pulse
        optics = Optics(stone, angle, f"bead{index}_")
        shift = 0.34 * math.sin(angle)
        table = [(0, -3.42), (1.89 + shift, -0.1), (0, 3.42), (-1.89 + shift, 0.1)]
        center = (0.5 * math.sin(angle), 0.39 * math.cos(angle))
        optics.plane(outline, 0.24)
        for i, a in enumerate(outline):
            j = (i + 1) % 4
            b, u, v = outline[j], table[i], table[j]
            ridge = mix(a, b, 0.51)
            bearing = i * math.pi / 2 + 0.33
            optics.facet([a, b, v, u], bearing, 0.15, 0.74)
            optics.facet([ridge, u, v], bearing + 1.47, 0.84 - 0.65 * (i % 2))
            optics.facet([ridge, b, v], bearing - 0.83, 0.27 + 0.54 * (i % 2))
        optics.pavilion(table, center)
        top, east, bottom, west = table
        optics.dispersion(east, mix(top, west, 0.48), mix(west, bottom, 0.19), angle + 0.19)
        optics.dispersion(west, bottom, mix(bottom, outline[3], 0.56), angle - 0.39)
        optics.edge(table + [top], 1, 0.13, 0.8)
        optics.edge(outline + [outline[0]], 0.04, 0.52, 1)
        bevel = [mix(v, (0, 0), 0.14) for v in outline]
        optics.edge(bevel + [bevel[0]], 0.96, 0.18, 0.95)
        optics.sparkle(east, angle, 0.59, -12)
        optics.sparkle(mix(top, west, 0.51), angle - 0.64, 0.32, 16)
        parts.append(
            f'<ellipse cx="{x}" cy="22.6" rx="{3.25 - pulse:.3f}" ry=".92" '
            f'fill="url(#pulse)" opacity="{0.41 - 0.18 * pulse:.3f}"/>'
            f'<g transform="translate({x} {y:.3f}) scale({scale:.3f})">'
            f'<ellipse rx="5.6" ry="7.1" fill="url(#pulse)" opacity="{0.16 + pulse * 0.66:.3f}"/>'
            + "".join(optics.parts)
            + "</g>"
        )
    return "".join(parts)


def satellite_svg(stone, frame, transform, prefix, tilt):
    """Broad, contrasting faces keep each orbiting crystal legible at 2–3 px wide."""
    angle = math.radians(tilt) + 0.68 * math.sin(math.tau * frame / 96)
    outline = [(5.7, 2.2), (21.1, 16.6), (17.3, 27.8), (5.6, 21.5)]
    optics = Optics(stone, angle, prefix)
    optics.parts.append(miniature_svg(stone, outline, angle, prefix))
    optics.edge(outline + [outline[0]], 0.05, 1.62, 1)
    inner = [mix(v, (12, 16), 0.2) for v in outline]
    optics.edge(inner + [inner[0]], 0.96, 0.78, 0.94)
    optics.sparkle((15.2, 16.6), angle, 2.15, -8)
    optics.sparkle((10.3, 12.8), angle + 1.15, 1.37, 14)
    return f'<g transform="{transform}">' + "".join(optics.parts) + "</g>"


def polished_stroke(optics, path, start, end, width):
    """A dark edge around a reflective core reads against light and dark backgrounds."""
    enamel = optics.gradient(
        start, end, ((0, 0.69), (0.26, 1), (0.43, 0.52), (0.67, 0.84), (0.87, 0.46), (1, 0.91))
    )
    optics.parts.append(
        '<g fill="none" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="{path}" stroke="{optics.stone.tint(0.06)}" stroke-width="{width}"/>'
        f'<path d="{path}" stroke="{enamel}" stroke-width="{width - 0.72}"/>'
        f'<path d="{path}" stroke="#ffffff" stroke-opacity=".65" stroke-width=".18"/></g>'
    )


def badge_svg(stone, name, phase):
    optics = Optics(stone, phase * math.tau, "badge_")
    if name == "help":
        polished_stroke(
            optics, "M22 10 C22 6.1 29 6.1 29 10 C29 12.3 25.6 12.2 25.6 14.5", (22, 7), (28, 14), 1.72
        )
        jewel = [(25.6, 15.9), (26.86, 17.36), (25.6, 18.82), (24.34, 17.36)]
    elif name == "person":
        polished_stroke(optics, "M21 18 L21.72 15.72 L25 14.28 L28.28 15.72 L29 18", (21, 14), (29, 17), 1.56)
        jewel = [(25, 7.55), (27.52, 10.2), (25, 12.85), (22.48, 10.2)]
    elif name == "location":
        pin = [(25, 8), (27.72, 9.47), (28.43, 12.39), (25, 19.4), (21.57, 12.39), (22.28, 9.47)]
        ring = [mix(v, (25, 12), 0.55) for v in pin]
        for i, a in enumerate(pin):
            j = (i + 1) % len(pin)
            optics.facet([a, pin[j], ring[j], ring[i]], i * math.pi / 3, 0.18, 0.85)
            optics.facet([a, ring[i], ring[j]], i * math.pi / 3 + 1.6, 0.82 - 0.6 * (i % 2))
        optics.edge(pin + [pin[0]], 0.06, 0.55, 1)
        optics.edge([pin[5], pin[0], pin[1]], 0.94, 0.19, 1)
        jewel = [(25, 10.28), (26.76, 12.03), (25, 13.78), (23.24, 12.03)]
        optics.plane(ring, 0.12)
    else:
        raise ValueError(name)

    optics.parts.append(miniature_svg(stone, jewel, optics.light, "center_"))
    optics.edge(jewel + [jewel[0]], 0.08, 0.41, 1)
    optics.edge([jewel[3], jewel[0], jewel[1]], 0.99, 0.19, 0.93)
    return "".join(optics.parts)


def link_svg(stone, phase):
    optics = Optics(stone, phase * math.tau, "ray_")
    for i, (start, end) in enumerate(
        (((1.04, 1.06), (3.9, 2.67)), ((10, 2), (17.17, 2)), ((1.36, 12.1), (3.64, 5.87)))
    ):
        length = math.dist(start, end)
        radius = 1.19 if i else 1.02
        dx, dy = (end[1] - start[1]) * radius / length, (start[0] - end[0]) * radius / length
        x, y = mix(start, end, 0.47)
        upper, lower = (x + dx, y + dy), (x - dx, y - dy)
        outline = [start, upper, end, lower]
        optics.facet([start, end, upper], i * 1.6, 0.96, 0.57)
        optics.facet([start, end, lower], i * 1.6 + 2.42, 0.29, 0.66)
        optics.edge(outline + [start], 0.04, 0.64, 1)
        optics.edge([start, upper, end], 0.98, 0.26, 0.97)
        flash = reflection(optics.light - i * 1.6, stone.polish)
        optics.plane([start, end, mix((x, y), lower, 0.48)], 1, 0.32 + 0.68 * flash)
    return "".join(optics.parts)


UNAVAILABLE = """<defs>
<linearGradient id="ruby" x1="0" y1="0" x2="0.65" y2="1">
<stop stop-color="#ff8298"/><stop offset=".3" stop-color="#ffc2c6"/>
<stop offset=".34" stop-color="#ff5b6e"/><stop offset=".7" stop-color="#ee294b"/>
<stop offset=".74" stop-color="#ff99ac"/><stop offset="1" stop-color="#ed3554"/>
</linearGradient></defs>
<g fill="none" stroke-linecap="round">
<g stroke="#751332" stroke-width="1.72"><circle cx="25.5" cy="12" r="4.4"/><path d="M22.5 15L28.5 9"/></g>
<g stroke="url(#ruby)" stroke-width="1.13"><circle cx="25.5" cy="12" r="4.4"/><path d="M22.5 15L28.5 9"/></g>
<path d="M21.36 12A4.14 4.14 0 0 1 25.5 7.86 M22.59 14.66L25.8 11.45 M26.1 16.1L27 15.88"
 stroke="#ffedef" stroke-width=".24"/></g>"""
