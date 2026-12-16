"""Directional reflections for the Crystal SVG frames."""

import math
from dataclasses import dataclass
from functools import cache

from components import CURSORS, POINTERS, component, roll_phase
from gemstones import (
    CROWN,
    CROWN_RATIO,
    CULET,
    GEMS,
    GIRDLE,
    Cut,
    Facet,
    Gem,
    Point,
    between,
    crown,
    pavilion,
    shade,
)
from static_trace import polished_curves

PREVIEW_ROLES = ("Arrow", "Hand", "AppStarting", "Wait")
PERIODS = [CURSORS[name].frames for name in PREVIEW_ROLES]


@dataclass(frozen=True)
class Light:
    angle: float
    energy: float

    def flash(self, direction: float, width: float) -> float:
        cos = math.cos(math.tau * (self.angle - direction))
        return self.energy * max(0, cos) ** (22 / width**2)


def paint_face(face: Facet, gem: Gem, light: Light, index: int, side: int) -> str:
    # Neighbouring planes return different parts of the same environment.
    direction = face.direction
    bias = math.sin(math.tau * direction + 0.42)
    pulse = light.flash(direction, gem.width)
    bounce = light.flash(direction + 0.45, gem.width * 1.9)
    exposure = 0.86 * bias + 4.1 * pulse - 1.85 * bounce
    palette = gem.tones
    if gem.cross_tones and math.cos(2 * math.tau * direction) < 0:
        palette = gem.cross_tones
    low = 1.24 * face.start - 0.94 + exposure
    high = 1.24 * face.end - 0.94 + exposure * 0.78
    start, end = shade(palette, low), shade(palette, high)
    vertices = face.vertices
    x, y = vertices[0]
    u, v = max(vertices, key=lambda p: math.dist(p, (x, y)))
    # A narrow environmental reflection breaks up the long mirror faces.
    edge = 0.48 + 0.25 * math.sin(index * 1.7) + 0.08 * bounce
    level = low + edge * (high - low)
    accent = 2.25 if index % 3 else -1.85
    coords = " ".join(f"{px:.1f},{py:.1f}" for px, py in vertices)
    name = f"f{side}_{index}"
    return (
        f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" '
        f'x1="{x:.1f}" y1="{y:.1f}" x2="{u:.1f}" y2="{v:.1f}">'
        f'<stop stop-color="{start}"/>'
        f'<stop offset="{edge:.3f}" stop-color="{shade(palette, level - 0.38)}"/>'
        f'<stop offset="{edge + 0.022:.3f}" stop-color="{shade(palette, level + accent)}"/>'
        f'<stop offset="1" stop-color="{end}"/></linearGradient>'
        f'<polygon points="{coords}" fill="url(#{name})"/>'
    )


@cache
def polish(gem):
    dark, shadow, mid, base, bright, pale, white = gem.tones
    return f"""<defs>
    <linearGradient id="side" x1="0" y1="0" x2=".7" y2="1">
      <stop stop-color="#{dark}"/><stop offset=".17" stop-color="#{bright}"/>
      <stop offset=".32" stop-color="#{shadow}"/><stop offset=".59" stop-color="#{dark}"/>
      <stop offset=".78" stop-color="#{mid}"/><stop offset=".85" stop-color="#{pale}"/>
      <stop offset="1" stop-color="#{shadow}"/>
    </linearGradient>
    <linearGradient id="rim" x1="0" y1="0" x2=".92" y2="1">
      <stop stop-color="#{pale}"/><stop offset=".16" stop-color="#{white}"/>
      <stop offset=".27" stop-color="#{bright}"/><stop offset=".48" stop-color="#{white}"/>
      <stop offset=".57" stop-color="#{mid}"/><stop offset=".72" stop-color="#{pale}"/>
      <stop offset=".88" stop-color="#{white}"/><stop offset="1" stop-color="#{bright}"/>
    </linearGradient>
    <linearGradient id="girdle" gradientUnits="userSpaceOnUse" x1="-48" x2="826" y1="0" y2="0">
      <stop stop-color="#{bright}"/><stop offset=".24" stop-color="#{white}"/>
      <stop offset=".48" stop-color="#{base}"/><stop offset=".63" stop-color="#{pale}"/>
      <stop offset=".72" stop-color="#{white}"/><stop offset="1" stop-color="#{bright}"/>
    </linearGradient>
    <linearGradient id="glass" x1=".42" y1="0" x2=".16" y2="1">
      <stop stop-color="#{dark}" stop-opacity=".35"/>
      <stop offset=".36" stop-color="#{base}" stop-opacity=".12"/>
      <stop offset=".38" stop-color="#{pale}" stop-opacity=".19"/>
      <stop offset="1" stop-color="#{bright}" stop-opacity=".08"/>
    </linearGradient>
    <radialGradient id="bloom">
      <stop stop-color="white"/><stop offset=".12" stop-color="white" stop-opacity=".96"/>
      <stop offset=".38" stop-color="#{pale}" stop-opacity=".5"/>
      <stop offset="1" stop-color="#{bright}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="spectrum" x1="0" y1=".12" x2=".32" y2=".84">
      <stop stop-color="#682bff"/><stop offset=".18" stop-color="#00deff"/>
      <stop offset=".39" stop-color="#93ffdf"/><stop offset=".57" stop-color="#ffffdb"/>
      <stop offset=".7" stop-color="#ffdb29"/><stop offset=".84" stop-color="#ff545e"/>
      <stop offset="1" stop-color="#fa13af"/>
    </linearGradient>
    </defs>"""


def dispersion(faces: tuple[Facet, ...], gem: Gem, light: Light) -> str:
    """Keep each spectral reflection within the plane that returned it."""
    pieces = []
    for index, face in enumerate(faces):
        if index % 4 != 1:
            continue
        flash = light.flash(face.direction, gem.width * 1.65)
        intensity = gem.fire * (0.48 + 1.05 * flash)
        a, b, c = face.vertices[:3]
        tip = between(b, c, 0.24 + 0.38 * gem.fire)
        coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in (a, b, tip))
        pieces.append(
            f'<polygon points="{coords}" fill="url(#spectrum)" opacity="{min(1, intensity):.3f}"/>'
        )
    return "".join(pieces)


def scintillation(gem: Gem, light: Light, highlights) -> str:
    pieces = []
    phase_offset = 0.033 * math.sin(math.tau * light.angle)
    for i, (x, y), side, visibility in highlights:
        flash = light.flash(i / 4 + phase_offset * side, gem.width)
        strength = visibility * ((0.09, 0.36, 0.3, 0.16)[i] + 1.08 * flash)
        # The refracted ray runs inward on its own crown.
        rotation = math.degrees(math.atan2(-y, CENTER_X - x))
        length = min(1, math.hypot(CENTER_X - x, y) / 205)
        fire = min(1, visibility * (0.13 + flash) * gem.fire * 1.65)
        pieces.append(f"""<g transform="translate({x} {y}) rotate({rotation:.2f}) scale({length:.3f} {side * length:.3f})" opacity="{fire:.3f}">
            <path d="M-15 0 L126 -42 L171 -26 L62 5 Z" fill="url(#spectrum)"/>
            <path d="M-34 2 L120 -4 L199 22 Z" fill="url(#spectrum)" opacity=".78"/>
            <path d="M-14 0 L161 -21 L113 -9 Z" fill="white"/>
        </g>""")
        # A tight core stays legible after resampling. All rays are body-clipped.
        scale = (0.77, 0.58, 1, 0.83)[i]
        pieces.append(f"""<g transform="translate({x} {y}) rotate({i * 17 - 61}) scale({scale})" opacity="{min(1, strength):.3f}">
            <circle r="140" fill="url(#bloom)"/>
            <path d="M0 -160 Q4 -10 12 -7 L107 0 Q8 5 6 10 L0 160
                     Q-5 11 -11 7 L-107 0 Q-8 -5 -6 -10 Z" fill="white"/>
            <path d="M-58 -58 L0 -4 L58 -58 L5 0 L58 58 L0 4 L-58 58 L-4 0 Z"
                  fill="white" opacity=".72"/>
            <circle r="13" fill="white"/>
        </g>""")
    return "".join(pieces)


# The long axis passes through the pointed end of the cursor. Heights are
# in the same units as the outline, on either side of the shared girdle.
AXIS = math.atan2(GIRDLE[2][1] - GIRDLE[0][1], GIRDLE[2][0] - GIRDLE[0][0])
AX, AY = math.cos(AXIS), math.sin(AXIS)
CROWN_HEIGHT = 112
SUMMIT_HEIGHT = 130
TRIMS = ((42, 46), (60, 68), (48, 62), (86, 104))


def axial(point: Point) -> Point:
    x, y = point[0] - 54, point[1] - 45
    return AX * x + AY * y, AX * y - AY * x


CENTER_X, CENTER_Y = axial(CULET)


@dataclass(frozen=True)
class Panel:
    side: int
    edge: int
    corners: tuple[Point, ...]
    facets: tuple[Facet, ...]


def facing(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def visible_panels(cut: Cut, roll: float) -> tuple[Panel, ...]:
    cos, sin = math.cos(roll), math.sin(roll)

    def project(p: Point, height: float) -> Point:
        x, y = axial(p)
        return x, y * cos + height * sin

    girdle = tuple(project(p, 0) for p in GIRDLE)
    panels = []
    for side in (1, -1):
        ring = tuple(project(p, side * CROWN_HEIGHT) for p in CROWN)
        summit = project(CULET, side * SUMMIT_HEIGHT)
        for i, a in enumerate(girdle):
            j = (i + 1) % 4
            b, p, q = girdle[j], ring[i], ring[j]
            # Subdivision commutes with the orthographic projection. Cull
            # the entire plane before cutting it to keep facets joined.
            if side * facing(a, b, p) > 0.001:
                panels.append(Panel(side, i, (a, b, q, p), crown(cut, ring, girdle, (i,))))
            if side * facing(p, q, summit) > 0.001:
                panels.append(Panel(side, i, (p, q, summit), pavilion(cut, summit, ring, (i,))))
    return tuple(panels)


@cache
def polished_ring(inset: int) -> tuple[Point, ...]:
    # Sample the master's tangent-continuous curves before projecting either face.
    curves = polished_curves(inset, points=GIRDLE, center=CULET, trims=TRIMS)
    ring = []
    for start, first, last, end in curves:
        for step in range(12):
            t = step / 12
            a = between(start, first, t)
            b = between(first, last, t)
            c = between(last, end, t)
            ring.append(axial(between(between(a, b, t), between(b, c, t), t)))
    return tuple(ring)


def closed_path(points) -> str:
    return "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in points) + "Z"


@cache
def outline(roll: float, inset: int = 0) -> str:
    # At oblique angles either crown can extend past the polished waist.
    cos, sin = math.cos(roll), math.sin(roll)
    ring = polished_ring(inset)
    points = [(x, y * cos) for x, y in ring]
    for side in (1, -1):
        depth = side * sin * (1 - inset / 500)
        for p in ring:
            x, y = between((CENTER_X, CENTER_Y), p, CROWN_RATIO)
            points.append((x, y * cos + CROWN_HEIGHT * depth))
        points.append((CENTER_X, CENTER_Y * cos + SUMMIT_HEIGHT * depth))
    points.sort()
    hull = []
    for chain in (points, reversed(points)):
        half = []
        for p in chain:
            while len(half) >= 2 and facing(half[-2], half[-1], p) <= 0.001:
                half.pop()
            half.append(p)
        hull.extend(half[:-1])

    # Seen edge-on, the curved rings collapse to straight spans. Round the
    # junctions of those spans while retaining the sampled curves elsewhere.
    path = []
    for i, p in enumerate(hull):
        a, b = hull[i - 1], hull[(i + 1) % len(hull)]
        incoming, outgoing = math.dist(a, p), math.dist(b, p)
        radius = 38 if p in (points[0], points[-1]) else 66
        trim = min(radius, max(0, min(incoming, outgoing) - radius))
        command = "M" if i == 0 else "L"
        if trim:
            x, y = between(p, a, trim / incoming)
            u, v = between(p, b, trim / outgoing)
            path.append(f"{command}{x:.2f},{y:.2f} Q{p[0]:.2f},{p[1]:.2f} {u:.2f},{v:.2f}")
        else:
            path.append(f"{command}{p[0]:.2f},{p[1]:.2f}")
    return "".join(path) + "Z"


def segment(a: Point, b: Point) -> str:
    return f"M{a[0]:.2f} {a[1]:.2f} L{b[0]:.2f} {b[1]:.2f}"


@cache
def double_cut(gem: Gem, roll: float, light: Light | None = None) -> str:
    if light is None:
        light = Light(0.5 + roll / math.tau, 0.65 + 0.42 * abs(math.sin(roll)))
    panels = visible_panels(gem.cut, roll)
    body, bevel, rim = (outline(roll, inset) for inset in (0, 29, 54))
    pieces = [
        polish(gem),
        f'<clipPath id="bodyClip"><path d="{body}"/></clipPath>',
        f'<path d="{body}" fill="url(#side)" stroke="#{gem.tones[0]}" stroke-width="16"/>',
        '<g clip-path="url(#bodyClip)">',
    ]
    shoulders, core, highlights = [], [], []
    for panel in panels:
        corners = panel.corners
        outer = len(corners) == 4
        if outer:
            a, b, q, p = corners
            shoulders.append(segment(p, q))
            visibility = min(1, abs(facing(a, b, p)) / 22000)
            highlights.append((panel.edge, p, panel.side, visibility))
        else:
            p, q, tip = corners
            core.append(segment(p, q) + f" L{tip[0]:.2f} {tip[1]:.2f}Z")
        # Keep reflection patterns tied to the same physical facet as other
        # panels turn away. Each sector has at most eight subdivisions.
        index = (0 if outer else 40) + panel.edge * 10
        glancing = 0.045 * panel.side * math.sin(roll)
        reflection = Light(light.angle + glancing, light.energy)
        pieces.extend(
            paint_face(face, gem, reflection, i, panel.side)
            for i, face in enumerate(panel.facets, index)
        )
        pieces.append(dispersion(panel.facets, gem, reflection))

    center = 387 + 360 * math.sin(math.tau * light.angle)
    core_path = " ".join(core)
    shoulder_path = " ".join(shoulders)
    girdle_path = closed_path((x, y * math.cos(roll)) for x, y in polished_ring(0))
    pieces.append(f"""<clipPath id="tableClip"><path d="{core_path}" fill-rule="evenodd"/></clipPath>
        <g clip-path="url(#tableClip)">
        <linearGradient id="beam" gradientUnits="userSpaceOnUse"
        x1="{center - 150:.1f}" y1="-130" x2="{center + 150:.1f}" y2="90">
        <stop stop-color="white" stop-opacity="0"/>
        <stop offset=".48" stop-color="white" stop-opacity=".22"/>
        <stop offset=".51" stop-color="white" stop-opacity=".04"/>
        <stop offset="1" stop-color="white" stop-opacity="0"/>
        </linearGradient>
        <rect x="-60" y="-300" width="900" height="600" fill="url(#glass)"/>
        <rect x="-60" y="-300" width="900" height="600" fill="url(#beam)"/></g>
        <path d="{shoulder_path}" stroke="url(#rim)" stroke-width="5" fill="none"/>
        <path d="{girdle_path}" stroke="#{gem.tones[0]}" stroke-width="10" opacity=".55" fill="none"/>
        <path d="{girdle_path}" stroke="url(#girdle)" stroke-width="6" fill="none"/>
        <path d="{body} {bevel}" fill="url(#side)" fill-rule="evenodd"/>
        <path d="{bevel} {rim}" fill="url(#rim)" fill-rule="evenodd"/>
        <path d="{rim}" stroke="white" stroke-width="3" opacity=".85" fill="none"/>
        {scintillation(gem, Light(1 - light.angle, light.energy), highlights)}
        <path d="{body}" stroke="#{gem.tones[0]}" stroke-width="6" fill="none"/>
        </g>""")
    return "".join(pieces)


def stone(gem: Gem, phase: float, role: str) -> str:
    travel = roll_phase(phase)
    arc = math.sin(math.tau * travel)
    roll = math.radians(arc * (38 + 10 * arc))
    foreshortening = 1 - 0.046 * min(0, arc) ** 2
    light = Light(0.5 + travel, 0.65 + 0.42 * math.sin(math.pi * travel))
    x, y = CURSORS[role].anchor
    angle = 51 + arc * (6.5 + 1.5 * arc)
    scale = 0.065
    width = 0.91
    if role == "UpArrow":
        angle, width = 90 + 3 * arc, 0.84
    elif role == "IBeam":
        x, y = 32, 5.25 + 1.86 * math.cos(math.tau * phase)
        angle, scale, width = 90 + 4.8 * arc, 0.020, 1.06
    elif role == "No":
        angle += 16 * math.sin(math.pi * phase) ** 2
    elif role not in ("Arrow", "Hand"):
        angle += 4
    pivot = (
        f"translate({x} {y:.3f}) rotate({angle:.4f}) "
        f"scale({scale * foreshortening:.7g} {width * scale:.6f})"
    )
    return f'<g transform="{pivot}">{double_cut(gem, roll, light)}</g>'


def document(role: str | int, frame: int, color: str = "IceBlue") -> str:
    if isinstance(role, int):
        role = PREVIEW_ROLES[role]
    count = CURSORS[role].frames
    phase = (frame % count) / count
    gem = GEMS[color]
    body = stone(gem, phase, role) if role in POINTERS or role == "IBeam" else ""
    if role not in ("Arrow", "UpArrow"):
        body += component(gem, role, phase)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 64 64">'
        + body
        + "</svg>"
    )
