"""Directional reflections for the Crystal SVG frames."""

import math
from dataclasses import dataclass
from functools import cache

from components import CURSORS, POINTERS, component, roll_phase
from gemstones import (
    CROWN,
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
    steps,
)
from static_trace import polished_outline

PREVIEW_ROLES = ("Arrow", "Hand", "AppStarting", "Wait")
PERIODS = [CURSORS[name].frames for name in PREVIEW_ROLES]


@dataclass(frozen=True)
class Light:
    angle: float
    energy: float

    def flash(self, direction: float, width: float) -> float:
        cos = math.cos(math.tau * (self.angle - direction))
        return self.energy * max(0, cos) ** (22 / width**2)


def paint_face(face: Facet, gem: Gem, light: Light, index: int) -> str:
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
    return (
        f'<linearGradient id="f{index}" gradientUnits="userSpaceOnUse" '
        f'x1="{x:.1f}" y1="{y:.1f}" x2="{u:.1f}" y2="{v:.1f}">'
        f'<stop stop-color="{start}"/>'
        f'<stop offset="{edge:.3f}" stop-color="{shade(palette, level - 0.38)}"/>'
        f'<stop offset="{edge + 0.022:.3f}" stop-color="{shade(palette, level + accent)}"/>'
        f'<stop offset="1" stop-color="{end}"/></linearGradient>'
        f'<polygon points="{coords}" fill="url(#f{index})"/>'
    )


@cache
def polish(gem):
    dark, shadow, mid, base, bright, pale, white = gem.tones
    return f"""<defs>
    <clipPath id="bodyClip"><path d="{OUTLINE}"/></clipPath>
    <clipPath id="tableClip"><path d="{TABLE}"/></clipPath>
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


def scintillation(gem: Gem, light: Light) -> str:
    pieces = []
    for i, (x, y) in enumerate(CROWN):
        flash = light.flash(i / 4, gem.width)
        strength = (0.09, 0.42, 0.3, 0.12)[i] + 1.08 * flash
        rotation = (28, 146, 201, -32)[i]
        fire = min(1, (0.13 + flash) * gem.fire * 1.65)
        pieces.append(f"""<g transform="translate({x} {y}) rotate({rotation})" opacity="{fire:.3f}">
            <path d="M-15 0 L126 -42 L171 -26 L62 5 Z" fill="url(#spectrum)"/>
            <path d="M-34 2 L120 -4 L199 22 Z" fill="url(#spectrum)" opacity=".78"/>
            <path d="M-14 0 L161 -21 L113 -9 Z" fill="white"/>
        </g>""")
        # A tight core stays legible after resampling. All rays are body-clipped.
        scale = (0.77, 0.58, 1, 0.83)[i]
        pieces.append(f"""<g transform="translate({x} {y}) rotate({i * 17 - 25}) scale({scale})" opacity="{min(1, strength):.3f}">
            <circle r="140" fill="url(#bloom)"/>
            <path d="M0 -160 Q4 -10 12 -7 L107 0 Q8 5 6 10 L0 160
                     Q-5 11 -11 7 L-107 0 Q-8 -5 -6 -10 Z" fill="white"/>
            <path d="M-58 -58 L0 -4 L58 -58 L5 0 L58 58 L0 4 L-58 58 L-4 0 Z"
                  fill="white" opacity=".72"/>
            <circle r="13" fill="white"/>
        </g>""")
    return "".join(pieces)


def girdle(inset=0, points=GIRDLE):
    return polished_outline(
        inset, points=points, center=CULET, trims=((42, 46), (42, 48), (36, 44), (70, 87))
    )


OUTLINE = girdle()
TABLE = polished_outline(table=True, points=CROWN)
SIDE = girdle(54)
BEVEL = girdle(29)


def roll_offset(height: float, slope: float, inset: float = 0) -> Point:
    # The enclosing transform scales the transverse axis by cos(roll),
    # so a vertex at height z moves by z * sin(roll) on screen.
    offset = height * slope + math.copysign(inset, slope)
    return -0.592 * offset, 0.806 * offset


def shifted(point: Point, offset: Point) -> Point:
    return point[0] + offset[0], point[1] + offset[1]


def flank(gem: Gem, light: Light, slope: float, first_id: int) -> str:
    if not slope:
        return ""

    # Both points stay on the roll axis. The pavilion below the waist
    # stays hidden until its projected depth exceeds the inward bevel.
    index = 1 if slope > 0 else 3
    shoulder = GIRDLE[index]
    waist = shifted(shoulder, roll_offset(-56, slope))
    depth, inset = 123, 28
    exposed = abs(slope) * depth > inset
    lower = shifted(waist, roll_offset(-depth, slope, inset)) if exposed else waist
    points = list(GIRDLE)
    points[index] = lower
    outline = girdle(points=points)
    girdle_faces, lower_faces = [], []
    for i in (0, 2):
        end = GIRDLE[i]
        angle = (index + i) / 4
        girdle_faces.append(Facet((end, shoulder, waist), 4.1, 1.7, angle + 0.45))
        if gem.cut == Cut.STEP:
            if exposed:
                lower_faces.extend(
                    steps(end, waist, lower, end, angle, ((0.28, 3.8, 1.6), (1, 0.5, 3.4)))
                )
            continue
        ridge = between(end, waist, 0.63)
        girdle_faces.append(
            Facet((between(end, shoulder, 0.45), shoulder, ridge), 0.9, 3.8, angle + 0.12)
        )
        if exposed:
            split = between(end, lower, 0.47)
            knee = between(end, lower, 0.75)
            lower_faces.extend(
                (
                    Facet((end, ridge, split), 3.1, 0.7, angle + 0.33),
                    Facet((split, ridge, knee), 3.6, 1.1, angle + 0.05),
                    Facet((ridge, waist, knee), 3.65, 1.1, angle + 0.18),
                    Facet((waist, lower, knee), 0.95, 4.1, angle - 0.21),
                )
            )
    side_light = Light(light.angle, 0.58 * light.energy)
    facets = "".join(
        paint_face(face, gem, side_light, i)
        for i, face in enumerate(girdle_faces + lower_faces, first_id)
    )
    return f"""<clipPath id="flankClip"><path d="{outline}"/></clipPath>
        <path d="{outline}" fill="url(#side)" stroke="#{gem.tones[0]}" stroke-width="14"/>
        <g clip-path="url(#flankClip)">{facets}
        <path d="{outline}" stroke="url(#rim)" stroke-width="12" fill="none"/></g>"""


def stone(gem: Gem, phase: float, role: str) -> str:
    # Orthographic roll around the long axis through the tip. The raised
    # table and the recessed culet travel in opposite directions.
    travel = roll_phase(phase)
    arc = math.sin(math.tau * travel)
    swing = arc * (6.5 + 1.5 * arc)
    roll = math.radians(arc * (38 + 10 * arc))
    foreshortening = 1 - 0.046 * min(0, arc) ** 2
    light = Light(0.5 + travel, 0.65 + 0.42 * math.sin(math.pi * travel))
    slope = math.tan(roll)
    table_offset = roll_offset(41, slope)
    dx, dy = table_offset
    table = tuple(shifted(p, table_offset) for p in CROWN)
    faces = crown(gem.cut, table)
    reflections = pavilion(gem.cut, shifted(CULET, roll_offset(-71.75, slope)))
    x, y = CURSORS[role].anchor
    angle = 51 + swing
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
    pivot = f"translate({x} {y:.3f}) rotate({angle:.4f}) scale({scale})"
    pieces = [
        polish(gem),
        (
            f'<g transform="{pivot} '
            f'scale({foreshortening:.5f} {width * math.cos(roll):.5f}) rotate(-36.27) translate(-54 -45)">'
        ),
        flank(gem, light, slope, len(faces) + len(reflections)),
        f'<path d="{OUTLINE}" fill="none" stroke="#{gem.tones[0]}" stroke-width="14"/>',
        '<g clip-path="url(#bodyClip)">',
        f'<path d="{OUTLINE}" fill="url(#side)"/>',
    ]
    pieces.extend(paint_face(f, gem, light, i) for i, f in enumerate(faces))
    pieces.append(dispersion(faces, gem, light))
    pieces.append(f'<g transform="translate({dx:.3f} {dy:.3f})"><g clip-path="url(#tableClip)">')
    pieces.extend(paint_face(f, gem, light, i) for i, f in enumerate(reflections, len(faces)))
    pieces.append(dispersion(reflections, gem, light))
    center = 422 + 292 * math.sin(math.tau * light.angle)
    pieces.append(f"""<linearGradient id="beam" gradientUnits="userSpaceOnUse"
        x1="{center - 150:.1f}" y1="250" x2="{center + 150:.1f}" y2="440">
        <stop stop-color="white" stop-opacity="0"/>
        <stop offset=".48" stop-color="white" stop-opacity=".22"/>
        <stop offset=".51" stop-color="white" stop-opacity=".04"/>
        <stop offset="1" stop-color="white" stop-opacity="0"/>
        </linearGradient>
        <path d="{TABLE}" fill="url(#glass)"/>
        <rect width="984" height="736" fill="url(#beam)"/></g>
        <path d="{TABLE}" stroke="url(#rim)" stroke-width="5" fill="none"/>
        </g>
        <path d="{OUTLINE} {BEVEL}" fill="url(#side)" fill-rule="evenodd"/>
        <path d="{BEVEL} {SIDE}" fill="url(#rim)" fill-rule="evenodd"/>
        <path d="{SIDE}" fill="none" stroke="white" stroke-width="3" opacity=".85"/>
        <g transform="translate({dx:.3f} {dy:.3f})">{scintillation(gem, light)}</g>
        <path d="{OUTLINE}" fill="none" stroke="#{gem.tones[0]}" stroke-width="10"/>
        </g></g>""")
    return "".join(pieces)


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
