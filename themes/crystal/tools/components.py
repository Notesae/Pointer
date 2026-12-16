"""Faceted accents and articulated indicators, in 64 px units."""

import math
from dataclasses import dataclass
from functools import cache

from gemstones import Cut, Gem, between, shade

TIP = (11, 11)
CENTER = (32, 32)


@dataclass(frozen=True)
class Cursor:
    label: str
    frames: int
    anchor: tuple[int, int] = CENTER


# Order in a Windows cursor scheme (including location and person select).
CURSORS = {
    "Arrow": Cursor("正常选择", 96, TIP),
    "Help": Cursor("帮助选择", 72, TIP),
    "AppStarting": Cursor("后台运行", 48, TIP),
    "Wait": Cursor("忙碌", 36),
    "Crosshair": Cursor("精确选择", 72),
    "IBeam": Cursor("文本选择", 96),
    "NWPen": Cursor("手写", 72, (16, 52)),
    "No": Cursor("不可用", 72, TIP),
    "SizeNS": Cursor("垂直调整", 48),
    "SizeWE": Cursor("水平调整", 48),
    "SizeNWSE": Cursor("西北 / 东南", 48),
    "SizeNESW": Cursor("东北 / 西南", 48),
    "SizeAll": Cursor("移动", 48),
    "UpArrow": Cursor("候选", 72, (32, 6)),
    "Hand": Cursor("链接选择", 48, TIP),
    "Pin": Cursor("位置选择", 72, TIP),
    "Person": Cursor("人员选择", 72, TIP),
}
POINTERS = {"Arrow", "Help", "AppStarting", "Hand", "No", "Pin", "Person", "UpArrow"}
AXES = {"SizeNS": 0, "SizeWE": 90, "SizeNWSE": -45, "SizeNESW": 45}


def hotspot(role: str, size: int) -> tuple[int, int]:
    # Match the Windows loader's 150% scaling for the upright point.
    if role == "UpArrow" and size == 48:
        return 24, 5
    # Aim at the first fully covered pixel, one pixel past the rotation pivot.
    anchor = CURSORS[role].anchor
    x, y = (10, 10) if anchor == TIP else anchor
    return x * size // 64, y * size // 64


def roll_phase(phase: float) -> float:
    # One revolution with matching front and back easing and a short rest.
    t = min(phase * 12 / 11, 1)
    return t - 0.24 * math.sin(2 * math.tau * t) / (2 * math.tau) if t < 1 else 0


def pulse(phase):
    return (1 - math.cos(math.tau * phase)) / 2


def group(transform, body):
    return f'<g transform="{transform}">{body}</g>'


def path(d, fill, stroke="none", weight=1):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>'


INK = "url(#edge)"
FLASH = "url(#glint)"
PALE = "url(#snow)"
CUT = "url(#cell)"
DARK = "url(#well)"


@cache
def finish(gem: Gem):
    def gradient(key, stops, x=1, y=1):
        colors = "".join(f'<stop offset="{p}" stop-color="{shade(gem.tones, v)}"/>' for p, v in stops)
        return f'<linearGradient id="{key}" x2="{x}" y2="{y}">{colors}</linearGradient>'

    # fine, transparent edges carry the hue of the corresponding stone
    return (
        "<defs>"
        + "".join(
            (
                gradient("edge", ((0, 1.35), (0.32, 0.08), (0.66, 0.8), (1, 0.25))),
                gradient("glint", ((0, 6), (0.32, 4), (0.48, 6), (0.61, 2.3), (0.86, 5.7), (1, 4))),
                gradient("snow", ((0, 6), (0.36, 4.8), (0.6, 6), (0.63, 4.2), (1, 2.1)), 0.25),
                gradient(
                    "cell", ((0, 5.8), (0.29, 2), (0.44, 3.3), (0.59, 1.1), (0.65, 4.3), (1, 5.4)), 0.48
                ),
                gradient("well", ((0, 3.1), (0.42, 0.3), (0.78, 1.7), (1, 4.4)), 0.8),
                gradient(
                    "stem",
                    ((0, 2), (0.14, 3.2), (0.31, 6), (0.47, 5), (0.59, 2.4), (0.8, 3.4), (1, 5.8)),
                    1,
                    0,
                ),
                f'<radialGradient id="gleam"><stop stop-color="white"/><stop offset=".24" stop-color="#{gem.tones[5]}" stop-opacity=".67"/><stop offset="1" stop-color="#{gem.tones[4]}" stop-opacity="0"/></radialGradient>',
                '<linearGradient id="rainbow" x2=".2" y2="1"><stop stop-color="#626bff"/><stop offset=".25" stop-color="#4ffff7"/><stop offset=".52" stop-color="#ffffe6"/><stop offset=".7" stop-color="#ffcb52"/><stop offset="1" stop-color="#ff5f87"/></linearGradient>',
            )
        )
        + "</defs>"
    )


def polygon(points, fill, stroke="none", weight=1):
    coords = " ".join(f"{x:.3f},{y:.3f}" for x, y in points)
    return path("M" + coords + "Z", fill, stroke, weight)


def glint(x, y, radius, strength):
    return group(
        f"translate({x:.3f} {y:.3f}) rotate(-12) scale({radius:.3f})",
        f'<g opacity="{strength:.3f}"><circle r="1" fill="url(#gleam)"/>'
        '<path d="M0 -1.35 Q.04 -.08 .13 -.07 L1 0 Q.06 .04 .06 .13 L0 1.35 Q-.04 .08 -.13 .07 L-1 0 Q-.06 -.04 -.06 -.13Z" fill="white"/></g>',
    )


def crystal(gem: Gem, phase, height, width, waist=0.57):
    """A small, independently turning stone. The girdle fits the final pixel footprint."""
    light = math.tau * phase
    tilt = math.sin(light)
    half = width * (0.5 - 0.12 * tilt**2)
    y = height * (waist - 0.5)
    girdle = ((0, -height / 2), (half, y), (0, height / 2), (-half, y))
    table_center = (half * 0.28 * tilt, y * 0.52)
    table = tuple(between(p, table_center, 0.41) for p in girdle)
    culet = (-half * 0.19 * tilt, y * 0.38)
    rim = min(1.85, 0.21 * width)
    parts = [polygon(girdle, DARK, INK, rim)]
    for i, a in enumerate(girdle):
        j = (i + 1) % 4
        b, u, v = girdle[j], table[i], table[j]
        brilliance = math.cos(light - i * math.pi / 2 - 0.51)
        palette = gem.cross_tones if gem.cross_tones and i % 2 else gem.tones
        broad = shade(palette, 2.3 + 2.1 * brilliance)
        flash = shade(palette, 4.35 - 2.7 * brilliance)
        ridge = between(a, b, 0.48)
        parts.append(polygon((a, b, v, u), broad))
        if gem.cut == Cut.STEP:
            parts.append(polygon((between(a, u, 0.38), between(b, v, 0.38), v, u), flash))
        elif gem.cut == Cut.SCISSOR:
            parts.append(polygon((a, v, u), flash))
            parts.append(polygon((ridge, b, between(u, v, 0.54)), PALE if i % 2 else DARK))
        else:
            peak = between(ridge, between(u, v), 0.56)
            parts.append(polygon((a, u, peak), flash))
            parts.append(polygon((b, v, peak), PALE if i % 2 else DARK))
            if gem.cut == Cut.ZIRCON:
                parts.append(polygon((a, ridge, peak), CUT))
        parts.append(polygon((u, v, culet), (DARK, PALE, CUT, FLASH)[i]))
        parts.append(polygon((between(u, v, 0.6), v, culet), broad))
    flare = polygon((table[1], between(table[0], table[3]), table[3]), "url(#rainbow)")
    parts.append(f'<g opacity="{gem.fire * (0.64 + 0.34 * math.cos(light)):.3f}">{flare}</g>')
    parts.append(polygon(table, "none", FLASH, 0.25))
    inset = [between(p, (0, y), 0.13) for p in girdle]
    parts.append(polygon(inset, "none", PALE, min(0.53, width * 0.07)))
    strength = 0.16 + 0.84 * max(0, math.cos(light + 0.23)) ** 6
    parts.append(glint(*table[1], min(width * 0.43, height * 0.31), strength))
    return "".join(parts)


def polished_line(d, width=3.2):
    return (
        path(d, "none", INK, width)
        + path(d, "none", FLASH, width * 0.58)
        + path(d, "none", "white", width * 0.13)
    )


def center_point(gem, phase):
    return crystal(gem, phase, 5.25, 5.25, 0.5)


def pedestal(gem: Gem, tilt: float) -> str:
    # The table catches the stone's reflection as it turns above the column.
    reflected = shade(gem.tones, 3.1 + 2.3 * tilt)
    opposite = shade(gem.tones, 2.4 - 1.65 * tilt)
    foot = (
        path("M-9.4 54 -6.2 51.8 -3.2 51 H3.2 L6.2 51.8 9.4 54 8.9 56 5 58 H-5 L-8.9 56Z", DARK, INK, 1)
        + path("M-9.4 54 -6.2 51.8 -3.2 51 H3.2 L6.2 51.8 9.4 54 5 55.8 H-5Z", PALE)
        + path("M-9.4 54 -4.3 52.5 0 54.6 -5 55.8Z", CUT)
        + path("M9.4 54 4.3 52.5 0 54.6 5 55.8Z", reflected)
        + path("M-9.4 54 -4.3 52.5 -5 55.8Z", opposite)
        + path("M9.4 54 4.3 52.5 5 55.8Z", PALE)
        + path("M-9.4 54 -5 55.8 -5 58 -8.9 56Z M5 55.8 9.4 54 8.9 56 5 58Z", CUT)
        + path("M-5 55.8 H5 L-1.8 58 H-5Z", opposite)
        + path("M-5 55.8 H2.3 L-1.8 58Z", FLASH)
        + path("M5 55.8 V58 H-1.8Z", reflected)
        + path("M-9.4 54 -5 55.8 H5 L9.4 54 M-8.7 56 -5 58 H5 L8.7 56", "none", PALE, 0.47)
    )
    collar = (
        path(
            "M-1.55 47 -2.3 49.5 -5.8 52.6 -2.3 53.8 0 54.2 2.3 53.8 5.8 52.6 2.3 49.5 1.55 47Z",
            CUT,
            INK,
            0.78,
        )
        + path("M-1.55 47 -2.3 49.5 -5.8 52.6 -2.3 53.8Z", PALE)
        + path("M1.55 47 2.3 49.5 5.8 52.6 2.3 53.8Z", DARK)
        + path("M0 48.8 -2.3 53.8 0 54.2Z", reflected)
        + path("M0 48.8 2.3 53.8 0 54.2Z", FLASH)
        + path("M-5.8 52.6 -2.3 53.8 0 54.2 2.3 53.8 5.8 52.6", "none", "white", 0.45)
    )
    return foot + collar + glint(tilt * 5, 55.85, 2.7, 0.58 + 0.3 * tilt)


def text_select(gem: Gem, phase: float) -> str:
    tilt = math.sin(math.tau * roll_phase(phase))
    lift = pulse(phase)
    column = (
        path("M-1.65 29 -1.3 40 -1.55 48.3 0 49.2 1.55 48.3 1.3 40 1.65 29Z", "url(#stem)", INK, 0.8)
        + path("M-1.55 29 0 30.8 -1.3 40Z M1.3 40 1.55 48.3 0 49.2Z", CUT)
        + path("M-.57 29 -.27 40 -.58 48.6", "none", "white", 0.35)
        + path("M-1.55 48.3 0 49.2 1.55 48.3", "none", FLASH, 0.42)
    )
    # The moving stone's point is reflected just inside the raised lip.
    cradle = (
        path("M-5.8 26.3 -2.2 25.25 H2.2 L5.8 26.3 4 28.8 0 31.2 -4 28.8Z", CUT, INK, 0.96)
        + path("M-5.8 26.3 -2.2 25.25 H2.2 L5.8 26.3 2.6 27.65 H-2.6Z", PALE)
        + path("M-4.4 26.4 -1.9 25.85 H1.9 L4.4 26.4 2.2 27.15 H-2.2Z", DARK)
        + path("M-5.8 26.3 -2.6 27.65 0 31.2 -4 28.8Z", DARK)
        + path("M5.8 26.3 2.6 27.65 0 31.2 4 28.8Z", FLASH)
        + path("M-2.6 27.65 0 28.9 2.6 27.65 0 31.2Z", PALE)
        + path("M-5.8 26.3 -2.6 27.65 H2.6 L5.8 26.3", "none", "white", 0.48)
        + glint(-1.4 * tilt, 26.6, 2.7 - lift, 0.95 - 0.6 * lift)
    )
    return group("translate(32 0)", pedestal(gem, tilt) + column + cradle)


def compass(gem, role, phase):
    # Open pairs leave just a pinpoint of glass on the actual target.
    axis = AXES.get(role, 0)
    cross = role == "Crosshair"
    four = role in ("Crosshair", "SizeAll")
    reach = 18.6 if cross else 22.8
    if axis in (-45, 45):
        reach = 25.5
    parts = []
    for angle in range(0, 360, 90 if four else 180):
        turn = phase + angle / 360
        lift = pulse(turn if four else phase)
        distance = reach + 4.2 * lift
        inner = (6.5 if cross else 3.6) + 1.8 * lift
        width = 5.5 if cross else 9.8
        tip = crystal(gem, turn, distance - inner, width, 0.68)
        jewel = group(f"translate(0 {-(inner + distance) / 2:.3f})", tip)
        wire = polished_line(f"M0 -1 V{-inner:.3f}", 1.62)
        parts.append(group(f"rotate({angle + axis})", wire + jewel))
    parts.append(center_point(gem, phase))
    return group("translate(32 32)", "".join(parts))


def waiting(gem, phase):
    parts = []
    for i, x in enumerate((15, 32, 49)):
        turn = phase - i / 3
        lift = pulse(turn + 0.5) ** 3
        y = 32 - 3.4 * lift
        size = 0.89 + 0.24 * lift
        parts.append(
            f'<ellipse cx="{x}" cy="45" rx="{6 - 2 * lift:.2f}" ry="1.5" fill="url(#gleam)" opacity=".28"/>'
        )
        stone = crystal(gem, turn, 21, 11.7, 0.53)
        parts.append(group(f"translate({x} {y:.3f}) scale({size:.3f})", stone))
    return "".join(parts)


def working(gem, phase):
    parts = []
    # Facets draw in toward the shoulder, then spread back into a three-stone orbit.
    orbit = 7.1 - 2.1 * pulse(phase) ** 3
    for i in range(3):
        turn = phase + i / 3
        angle = 360 * turn
        x = 51 + orbit * math.sin(math.radians(angle))
        y = 20 - orbit * math.cos(math.radians(angle))
        parts.append(
            group(f"translate({x:.3f} {y:.3f}) rotate({angle + 76:.2f})", crystal(gem, turn, 8.9, 5.2))
        )
    return "".join(parts)


def pen(gem, phase):
    # An elongated, pointed cut rotates about the writing tip.
    angle = 31 + 6 * math.sin(math.tau * phase) - 2 * pulse(phase)
    body = crystal(gem, phase, 48, 12.1, 0.24)
    nib = path("M-1.64 16 0 26 1.64 16 0 18Z", FLASH, INK, 1.1)
    nib += path("M-1.4 16.6 0 25.6 0 18Z", "white")
    x, y = CURSORS["NWPen"].anchor
    return group(f"translate({x + 0.7} {y + 0.55}) rotate({angle:.3f}) translate(0 -24)", body + nib)


def link_rays(gem, phase):
    rays = []
    for index, (angle, reach, length) in enumerate(((-16, 7, 14), (-135, 5, 6.1), (110, 7, 13))):
        turn = phase - 0.09 * index
        lift = pulse(turn)
        extent = length * (0.84 + 0.18 * lift)
        ray = crystal(gem, turn, extent, 4.2 if index != 1 else 3.45, 0.48)
        rays.append(
            group(
                f"rotate({angle + 3 * math.sin(math.tau * turn):.3f}) translate({reach + lift + extent / 2:.3f} 0) rotate(90)",
                ray,
            )
        )
    return group("translate(11 11)", "".join(rays))


def pin(gem, phase):
    outline = "M0 12 -6 -3 -4.4 -8 0 -10 4.4 -8 6 -3Z"
    bezel = (
        path(outline, CUT, INK, 1.65)
        + path("M-6 -3 -4.4 -8 0 -10 4.4 -8 6 -3 0 -6Z", PALE)
        + path("M-6 -3 0 0 0 12Z", DARK)
        + path("M0 12 0 0 6 -3Z", FLASH)
        + path("M-6 -3 0 1.2 6 -3", "none", PALE, 0.5)
    )
    return bezel + group("translate(0 -4)", crystal(gem, phase, 7.5, 7, 0.5))


def stop_ring(phase):
    ruby = """<defs><linearGradient id="ruby" x2=".42" y2="1">
        <stop stop-color="#ff507c"/><stop offset=".19" stop-color="#ffbece"/>
        <stop offset=".37" stop-color="#ff315a"/><stop offset=".65" stop-color="#bf1240"/>
        <stop offset=".72" stop-color="#ff5475"/><stop offset=".91" stop-color="#ff909b"/>
        <stop offset="1" stop-color="#f42056"/>
    </linearGradient></defs>"""
    ring = "M-8 0 A8 8 0 1 1 8 0 A8 8 0 1 1 -8 0Z M-5.7 5.7 5.7 -5.7"
    return group(
        f"rotate({-8 * pulse(phase):.2f})",
        ruby
        + path(ring, "none", "#7e1537", 3.33)
        + path(ring, "none", "url(#ruby)", 2.35)
        + path("M-8 .3 A8 8 0 0 1 .5 -8 M-4.7 4 4 -4.7 M3 7.6 Q7 6 7.6 2", "none", "#ffedf1", 0.61),
    )


def badge(gem, role, phase):
    lift = pulse(phase)
    if role == "Help":
        hook = polished_line("M-6 -5 Q-5 -10 0 -10 Q6 -10 6 -5 C6 0 0 -1 0 4")
        stone = group("translate(0 9)", crystal(gem, phase, 5.3, 5.1, 0.5))
        body = group(f"translate(0 {-2 * lift:.2f}) rotate({-8 * lift:.2f})", hook) + stone
    elif role == "Person":
        bust = polished_line("M-8 9 -6.8 4.2 0 1.2 6.8 4.2 8 9", 2.9)
        head = crystal(gem, phase, 10, 9.7, 0.52)
        body = (
            group(f"translate({-1.5 * lift:.2f} {-6 + lift:.2f}) rotate({16 * lift:.2f})", head) + bust
        )
    elif role == "Pin":
        body = group(f"translate(0 {-3 * lift:.2f})", pin(gem, phase))
    else:
        body = stop_ring(phase)
    return group("translate(52 20)", body)


def component(gem: Gem, role: str, phase: float) -> str:
    if role in AXES or role in ("Crosshair", "SizeAll"):
        body = compass(gem, role, phase)
    elif role == "IBeam":
        body = text_select(gem, phase)
    elif role == "NWPen":
        body = pen(gem, phase)
    elif role == "Wait":
        body = waiting(gem, phase)
    elif role == "AppStarting":
        body = working(gem, phase)
    elif role == "Hand":
        body = link_rays(gem, phase)
    else:
        body = badge(gem, role, phase)
    return finish(gem) + '<g stroke-linejoin="round" stroke-linecap="round">' + body + "</g>"
