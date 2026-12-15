"""Crystal settings and the articulated Windows cursor silhouettes, in 64 px units."""

import math
from dataclasses import dataclass

from gemstones import Cut, Gem

TIP = (3, 11)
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
    "NWPen": Cursor("手写", 72, (8, 56)),
    "No": Cursor("不可用", 72),
    "SizeNS": Cursor("垂直调整", 48),
    "SizeWE": Cursor("水平调整", 48),
    "SizeNWSE": Cursor("西北 / 东南", 48),
    "SizeNESW": Cursor("东北 / 西南", 48),
    "SizeAll": Cursor("移动", 48),
    "UpArrow": Cursor("候选", 72, (32, 6)),
    "Hand": Cursor("链接选择", 48, (11, 11)),
    "Pin": Cursor("位置选择", 72, TIP),
    "Person": Cursor("人员选择", 72, TIP),
}
POINTERS = {"Arrow", "Help", "AppStarting", "Hand", "Pin", "Person"}
AXES = {"SizeNS": 0, "SizeWE": 90, "SizeNWSE": -45, "SizeNESW": 45}


def hotspot(role: str, size: int) -> tuple[int, int]:
    # The Win32 loader rounds the 64 px candidate tip up at 150% scaling.
    if role == "UpArrow" and size == 48:
        return 24, 5
    x, y = CURSORS[role].anchor
    return x * size // 64, y * size // 64


def pulse(phase):
    return (1 - math.cos(math.tau * phase)) / 2


def group(transform, body):
    return f'<g transform="{transform}">{body}</g>'


def path(d, fill, stroke="none", weight=1):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>'


def setting(d, fill="url(#cut)", weight=3.6):
    # Silver lip against dark surfaces, an ink edge on white.
    return path(d, INK, "url(#ink)", weight) + path(d, fill, "url(#silver)", 1.25)


def finish(gem: Gem, phase: float):
    dark, shadow, mid, base, bright, pale, white = ("#" + tone for tone in gem.tones)
    blue = "#" + (gem.cross_tones or gem.tones)[3]

    azimuth = math.tau * phase
    gleam = 0.39 + 0.19 * math.cos(azimuth)
    tint = "#" + (gem.cross_tones or gem.tones)[4]

    def gradient(name, colors, x2=1, y2=1):
        stops = "".join(f'<stop offset="{pos}" stop-color="{color}"/>' for pos, color in colors)
        return f'<linearGradient id="{name}" x2="{x2}" y2="{y2}">{stops}</linearGradient>'

    return (
        "<defs>"
        + "".join(
            (
                gradient("ink", [(0, dark), (1, "#080e24")]),
                gradient(
                    "silver",
                    [(0, white), (0.26, pale), (0.44, white), (0.53, bright), (0.75, pale), (1, white)],
                ),
                gradient(
                    "metal",
                    [
                        (0, shadow),
                        (0.14, pale),
                        (0.32, white),
                        (0.45, bright),
                        (0.55, mid),
                        (0.7, dark),
                        (0.85, bright),
                        (1, pale),
                    ],
                    1,
                    0,
                ),
                gradient(
                    "cut",
                    [
                        (0, pale),
                        (0.13, bright),
                        (gleam - 0.06, mid),
                        (gleam - 0.01, bright),
                        (gleam, white),
                        (gleam + 0.025, shadow),
                        (gleam + 0.15, blue),
                        (0.76, dark),
                        (0.88, base),
                        (1, pale),
                    ],
                    0.82 + 0.17 * math.sin(azimuth),
                    1,
                ),
                gradient(
                    "foil",
                    [
                        (0, white),
                        (0.12, tint),
                        (0.17, base),
                        (0.42, pale),
                        (0.55, white),
                        (0.58, bright),
                        (0.79, base),
                        (1, mid),
                    ],
                    0.33 + 0.31 * math.sin(azimuth),
                    1,
                ),
                gradient(
                    "deep",
                    [
                        (0, tint),
                        (0.21, blue),
                        (0.42, shadow),
                        (0.57, dark),
                        (0.75, mid),
                        (0.78, bright),
                        (0.89, base),
                        (1, shadow),
                    ],
                    0.63,
                    0.71 + 0.28 * math.cos(azimuth),
                ),
                gradient(
                    "prism",
                    [
                        (0, pale),
                        (0.25, "#66fbff"),
                        (0.47, "#fff6a9"),
                        (0.65, "#ff7d63"),
                        (0.84, "#c778ff"),
                        (1, base),
                    ],
                ),
            )
        )
        + "</defs>"
    )


INK = "url(#ink)"
EDGE = "url(#silver)"
LIGHT = "url(#foil)"
BAND = "url(#metal)"
DEEP = "url(#deep)"
CUT = "url(#cut)"


def facets(*planes):
    return "".join(path(d, fill) for d, fill in planes)


def jewel(gem: Gem, x, y, radius, angle=0):
    """Clawless setting with a different table and girdle for each cut."""
    if gem.cut == Cut.STEP:
        corners = [(-5, -9), (5, -9), (9, -5), (9, 5), (5, 9), (-5, 9), (-9, 5), (-9, -5)]
    else:
        sides = {Cut.SCISSOR: 6, Cut.MIXED: 8, Cut.BRILLIANT: 10, Cut.ZIRCON: 12}[gem.cut]
        corners = [
            (10 * math.sin(i * math.tau / sides), -10 * math.cos(i * math.tau / sides))
            for i in range(sides)
        ]

    def polygon(points):
        return "M" + " ".join(f"{a:.2f},{b:.2f}" for a, b in points) + "Z"

    border = polygon(corners)
    pieces = [setting(border, DEEP, 4.5)]
    for i, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        p = ((a[0] + b[0]) * 0.31, (a[1] + b[1]) * 0.31)
        bias = math.cos(math.radians(angle) + math.tau * i / len(corners))
        glint = (LIGHT, EDGE, DEEP, CUT)[i % 4]
        pieces.append(path(polygon((a, b, p)), "white" if bias < -0.86 else glint))
        pieces.append(path(polygon((a, p, (0, 0))), (CUT, "white", DEEP)[i % 3]))
    if gem.cut == Cut.STEP:
        pieces.append(group("scale(.56)", path(border, CUT, EDGE, 1.4)))
    elif gem.cut == Cut.MIXED:
        pieces.append(group("scale(.48)", path(border, LIGHT, DEEP, 1.2)))
    else:
        pieces.append(path("M-5 -2 0 -7 3 -3 -1 2Z", LIGHT))
    pieces.append(f'<path d="M-7 3 L1 6 7 1 2 9 Z" fill="url(#prism)" opacity="{gem.fire}"/>')
    pieces.append(path("M-5 -10 -4 -5 1 -4 -4 -3 -5 2 -6 -3 -10 -4 -6 -5Z", "white"))
    return group(f"translate({x} {y}) rotate({angle:.2f}) scale({radius / 10:.4f})", "".join(pieces))


def text_select(gem, phase):
    # The axis stays on the insertion point while the terminal wings unfold.
    pieces = [setting("M30.55 12 H33.45 V52 H30.55Z", BAND, 2.45)]
    wing = setting("M1 0 L6 -3 16 -4 13 1 15 3 9 4 4 2.4Z")
    wing += facets(
        ("M1 0 16 -4 9 0Z", "white"),
        ("M16 -4 9 0 13 1Z", LIGHT),
        ("M9 0 9 4 1 0Z", DEEP),
        ("M9 0 15 3 9 4Z", EDGE),
    )
    for sign, offset in ((1, 0), (-1, 0.09)):
        opening = pulse(phase - offset) ** 1.6
        joint = 10.5 + 1.4 * opening
        pair = []
        for side in (1, -1):
            pair.append(
                group(
                    f"scale({side} 1) rotate({6 - 21 * opening:.2f}) translate({1.9 * opening:.2f} 0)",
                    wing,
                )
            )
        pair.append(setting("M-4 2 H4 L2 8 H-2Z", BAND, 2.3))
        pair.append(path("M-2.7 6 H2.7", "none", EDGE, 1.2))
        pair.append(jewel(gem, 0, 0, 5.4, 18 * opening))
        pieces.append(
            group(f"translate(32 32) scale(1 {sign}) translate(0 {joint - 32:.2f})", "".join(pair))
        )
    return "".join(pieces)


def spear():
    blade = setting("M0 0 L10 14 3.6 12 0 15 -3.6 12 -10 14Z")
    return blade + facets(
        ("M0 0 -1.9 8 -10 14Z", LIGHT),
        ("M0 0 2.6 8.2 10 14Z", DEEP),
        ("M0 0 -1.9 8 2.6 8.2Z", "white"),
        ("M-10 14 -1.9 8 0 10.7Z", DEEP),
        ("M-1.9 8 2.6 8.2 0 15Z", LIGHT),
        ("M10 14 2.6 8.2 0 10.7Z", EDGE),
    )


def resize(gem, role, phase):
    compass = role == "SizeAll"
    span = 90 if compass else 180
    axis = AXES.get(role, 0)
    # Allow diagonal heads to use the otherwise empty corners of the canvas.
    reach = 34 if axis in (-45, 45) else 25
    pieces = []
    for angle in range(0, 360, span):
        lift = pulse(phase + (angle / 360 if compass else 0))
        distance = reach + 4.1 * lift
        shaft = setting(f"M-2 0 V{-distance + 7:.2f} H2 V0Z", BAND, 2.8)
        neck = setting("M-4 10 H4 L3 14.8 H-3Z", BAND, 2)
        neck += path("M-3.2 13.9 H3.2", "none", EDGE, 1.3)
        scale = 0.8 if compass else 0.89
        head = group(f"translate(0 {-distance:.2f}) scale({scale})", neck + spear())
        pieces.append(group(f"rotate({angle + axis})", shaft + head))
    pieces.append(jewel(gem, 0, 0, 7.1 if compass else 5.8, axis + 41 * pulse(phase)))
    return group("translate(32 32)", "".join(pieces))


def precision(gem, phase):
    aperture = pulse(phase)
    parts = []
    bow = setting("M5 -15 A16 16 0 0 1 15 -5 L12 -6 A13 13 0 0 0 6 -12Z", LIGHT, 2.7)
    bow += path("M5 -15 L11 -11 6 -12Z", DEEP)
    needle = setting("M0 -29 L3.1 -21 0 -7 -3.1 -21Z", DEEP, 2.6)
    needle += facets(("M0 -29 0 -7 -3.1 -21Z", LIGHT), ("M0 -29 3.1 -21 0 -19Z", "white"))
    for angle in range(0, 360, 90):
        parts.append(
            group(
                f"rotate({angle + 90 * phase:.2f}) translate({2 * aperture:.2f} {-2 * aperture:.2f})",
                bow,
            )
        )
    for angle in range(0, 360, 90):
        parts.append(group(f"rotate({angle}) translate(0 {3.8 * aperture:.2f})", needle))
    parts.append(jewel(gem, 0, 0, 3.4, 45))
    return group("translate(32 32)", "".join(parts))


def iris(gem, phase, compact=False):
    count = 6 if compact else 8
    blade = setting("M-3 -7 L-5 -18 Q-4 -25 5 -28 L9 -21 7 -14 1 -6 Z", CUT, 3.15)
    blade += facets(
        ("M-5 -18 5 -28 0 -17Z", EDGE),
        ("M0 -17 5 -28 9 -21Z", DEEP),
        ("M0 -17 9 -21 7 -14Z", LIGHT),
        ("M-5 -18 0 -17 1 -6Z", DEEP),
        ("M1 -6 0 -17 7 -14Z", EDGE),
    )
    blades = []
    opening = pulse(phase)
    for i in range(count):
        angle = 360 * (i / count + phase)
        hinge = 18 * opening - 9
        length = 0.8 + 0.2 * opening
        blades.append(
            group(
                f"rotate({angle:.3f}) translate(0 {-3.1 * opening:.3f}) rotate({hinge:.3f} 0 -7) scale(1 {length:.3f})",
                blade,
            )
        )
    core = jewel(gem, 0, 0, 10.3 - 3 * opening, -360 * phase)
    return group(
        "translate(48 44) scale(.445)" if compact else "translate(32 32) scale(.93)",
        "".join(blades) + core,
    )


def forbidden(gem, phase):
    # A locking bar closes across six moving stones in a channel setting.
    arc = setting("M-11.5 -22.6 A25.4 25.4 0 0 1 11.5 -22.6 L7.7 -15 A17 17 0 0 0 -7.7 -15Z", CUT, 3.25)
    arc += facets(
        ("M-11.5 -22.6 0 -20 -7.7 -15Z", LIGHT),
        ("M-11.5 -22.6 Q-3 -26 3 -25 L0 -20Z", "white"),
        ("M0 -20 3 -25 11.5 -22.6Z", DEEP),
        ("M0 -20 11.5 -22.6 7.7 -15Z", EDGE),
        ("M0 -20 1 -17 -7.7 -15Z", DEEP),
    )
    pieces = []
    for i in range(6):
        lift = 3.4 * pulse(phase + i / 3)
        pieces.append(group(f"rotate({i * 60 + 60 * pulse(phase):.2f}) translate(0 {-lift:.2f})", arc))
    bar = setting("M-24 -3.8 H24 L27 0 24 3.8 H-24 L-27 0Z")
    bar += facets(
        ("M-24 -3.8 H24 L-17 -.4Z", LIGHT),
        ("M-17 -.4 24 -3.8 15 2.9Z", DEEP),
        ("M-24 3.8 15 2.9 -17 -.4Z", EDGE),
        ("M15 2.9 24 -3.8 24 3.8Z", LIGHT),
    )
    for x in (-21, 21):
        bar += group(f"translate({x} 0)", setting("M-1.4 -4.2 H1.4 V4.2 H-1.4Z", BAND, 1.8))
    pieces.append(group(f"rotate({45 + 5 * math.sin(math.tau * phase):.3f})", bar))
    return group("translate(32 32)", "".join(pieces))


def alternate(gem, phase):
    lift = pulse(phase)
    # The point remains still as the two vanes turn out of the shaft.
    parts = [setting("M-3 17 H3 V44 L0 54 -3 44Z", BAND)]
    for side in (-1, 1):
        vane = setting("M1 26 L11 34 9 46 3 42Z")
        vane += facets(
            ("M1 26 11 34 5 36Z", LIGHT), ("M5 36 9 46 11 34Z", DEEP), ("M3 42 5 36 9 46Z", EDGE)
        )
        parts.append(group(f"scale({side} 1) rotate({1 - 17 * lift:.2f} 1 26)", vane))
    parts.append(group(f"scale({1.68 + 0.19 * lift:.2f} 1.55)", spear()))
    parts.append(jewel(gem, 0, 25, 6.4, -30 * lift))
    return group("translate(32 4)", "".join(parts))


def pen(gem, phase):
    # Pose the barrel about the iridium point, with the cap on a sprung collar.
    turn = pulse(phase)
    parts = [setting("M0 2 L-7 -15 -4 -25 H4 L7 -15Z", BAND, 2.8)]
    parts.extend(
        (
            facets(
                ("M-7 -15 -1 -10 0 2Z", "white"),
                ("M7 -15 1 -10 0 2Z", DEEP),
                ("M-7 -15 -4 -25 0 -12Z", LIGHT),
            ),
            path("M0 0 V-13", "none", "#13152f", 1.8),
            '<circle cy="-13" r="2.2" fill="#101b37"/>',
            setting("M-6 -20 -8 -30 -8 -56 -5 -62 H5 L8 -56 8 -30 6 -20Z"),
            facets(
                ("M-8 -56 -1 -60 -4 -34Z", LIGHT),
                ("M-4 -34 -1 -60 3 -46Z", "white"),
                ("M3 -46 8 -56 8 -30Z", DEEP),
                ("M-4 -34 3 -46 5 -24Z", LIGHT),
                ("M-8 -30 -4 -34 5 -24Z", DEEP),
            ),
            setting("M-7 -20 H7 L8 -25 H-8Z", BAND, 2.7),
            setting("M-8 -56 H8 V-60 H-8Z", BAND, 2),
            group(f"translate(0 {-2.8 * turn:.3f})", jewel(gem, 0, -64, 7.2, 24 * turn)),
            setting("M4 -56 H7 L6 -36 4 -33 3 -37Z", BAND, 1.9),
        )
    )
    angle = 45 + 5.2 * math.sin(math.tau * phase) - 2 * turn
    return group(f"translate(8 56) rotate({angle:.3f}) scale(.902)", "".join(parts))


def link_rays(phase):
    # Three loose, bevelled shards fan out around the active tip.
    shard = setting("M0 0 L5 -2.35 12 0 5 2.35Z", DEEP, 2.45)
    shard += facets(
        ("M0 0 5 -2.35 12 0Z", LIGHT),
        ("M0 0 5 2.35 6 0Z", CUT),
        ("M0 0 5 -2.35 6 0Z", "white"),
    )
    rays = []
    for i, (angle, reach, length) in enumerate(((-18, 6.8, 0.94), (-135, 5.1, 0.48), (108, 6.8, 0.94))):
        lift = pulse(phase - i * 0.09) ** 1.35
        turn = angle + 3 * math.sin(math.tau * (phase - i * 0.09))
        rays.append(
            group(
                f"rotate({turn:.2f}) translate({reach + 1.3 * lift:.2f} 0) scale({length * (0.8 + 0.28 * lift):.2f} {0.87 + 0.16 * lift:.2f})",
                shard,
            )
        )
    return group("translate(11 11)", "".join(rays))


def badge(gem, role, phase):
    lift = pulse(phase) ** 2
    if role == "Help":
        hook = setting(
            "M-12 -6 Q-12 -16 0 -16 Q12 -16 12 -7 Q12 -1 6 2 L3 4 V7 H-3 V3 "
            "Q-3 0 2 -3 Q8 -9 1 -10 Q-5 -11 -5 -6Z"
        )
        hook += facets(
            ("M-12 -6 Q-12 -15 0 -16 L-5 -10Z", LIGHT),
            ("M0 -16 9 -12 1 -10Z", EDGE),
            ("M9 -12 12 -7 4 -2Z", DEEP),
            ("M4 -2 12 -7 6 2 0 3Z", LIGHT),
        )
        body = group(f"translate(0 {-5 * lift:.2f}) rotate({-12 * lift:.2f})", hook)
        body += jewel(gem, 0, 14 - 1.5 * pulse(phase - 0.17), 4.5, 32 * lift)
        return group("translate(49 42)", body)
    if role == "Pin":
        pin = setting(
            "M0 17 Q-13 2 -13 -4 A13 13 0 1 1 13 -4 Q13 2 0 17Z M5 -4 A5 5 0 1 0 -5 -4 A5 5 0 1 0 5 -4Z"
        )
        pin += facets(
            ("M-13 -4 Q-12 -14 0 -17 L-5 -8Z", LIGHT),
            ("M0 -17 9 -13 2 -10Z", "white"),
            ("M9 -13 13 -4 6 -6Z", DEEP),
            ("M-13 -4 -5 -2 0 17Z", DEEP),
            ("M0 17 -5 -2 0 3Z", EDGE),
            ("M13 -4 0 17 5 1Z", LIGHT),
        )
        return group(
            f"translate(48.5 {43 - 5 * lift:.2f}) rotate({9 * math.sin(math.tau * phase):.2f}) scale(.933)",
            pin,
        )
    shoulders = setting("M-14 13 Q-12 2 0 2 Q12 2 14 13 L10 16 H-10Z")
    shoulders += facets(
        ("M-14 13 -5 4 0 14Z", LIGHT), ("M14 13 5 4 0 14Z", DEEP), ("M-5 4 5 4 0 11Z", EDGE)
    )
    head = jewel(gem, -3 * lift, -8 + 2.6 * lift, 9, -20 * lift)
    return group(f"translate(47 {45 - 2 * lift:.2f})", shoulders + head)


def component(gem: Gem, role: str, phase: float) -> str:
    if role in AXES or role == "SizeAll":
        body = resize(gem, role, phase)
    elif role in ("AppStarting", "Wait"):
        body = iris(gem, phase, role == "AppStarting")
    elif role == "Hand":
        body = link_rays(phase)
    elif role in POINTERS:
        body = badge(gem, role, phase)
    else:
        draw = {
            "Crosshair": precision,
            "IBeam": text_select,
            "NWPen": pen,
            "No": forbidden,
            "UpArrow": alternate,
        }[role]
        body = draw(gem, phase)
    return finish(gem, phase) + '<g stroke-linejoin="round" stroke-linecap="round">' + body + "</g>"
