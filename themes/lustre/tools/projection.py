"""Project the faceted SVG cuts into self-contained SMIL animations."""

import math
import re
import xml.etree.ElementTree as ET
from functools import cache
from itertools import pairwise

SVG = "http://www.w3.org/2000/svg"
NUMBER = re.compile(r"[-+]?(?:\d*\.\d+|\d+)")


def pose(phase, bank):
    # The raised table turns with the silhouette. Pitch peaks as the stone
    # passes through the middle of the stroke, then eases back to level.
    roll = math.radians(-2.4 * bank)
    pitch = math.radians(16 * math.sin(math.pi * phase) ** 4)
    return math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch)


def vertices(path):
    # The stone paths use absolute M/L/Q coordinate pairs and Z.
    data = path.attrib["d"]
    if re.search(r"[^MLQZ\d\s.,+-]", data):
        raise ValueError("A gemstone path needs absolute coordinate pairs")
    coords = iter(map(float, NUMBER.findall(data)))
    return list(zip(coords, coords, strict=True))


def inset(x, y, polygon):
    """Signed distance to the nearest supporting line of a clockwise convex cut."""
    return min(
        ((u - x) * (q - y) - (v - y) * (p - x)) / math.hypot(p - u, q - v)
        for (u, v), (p, q) in pairwise(polygon + polygon[:1])
    )


def animate(node, attribute, samples, transform=None):
    tag = "animateTransform" if transform else "animate"
    track = ET.SubElement(
        node,
        f"{{{SVG}}}{tag}",
        attributeName=attribute,
        values=";".join([*samples, samples[0]]),
        dur="3.2s",
        repeatCount="indefinite",
    )
    if transform:
        track.set("type", transform)


def project_cut(groups, gem, turn):
    cut = groups[f"{gem}-cut"]
    phases = (i / 48 for i in range(48))
    poses = [pose(t, turn.interpolate(t)[0]) for t in phases]
    rise = float(cut.attrib["data-crown-height"])
    rim = groups[f"{gem}-shape"][0]
    face = groups[f"{gem}-face"][0]
    outline, table = vertices(rim), vertices(face)

    @cache
    def height(x, y):
        # Interpolate the bevel between the girdle (z=0) and the flat table.
        outer = max(0, inset(x, y, outline))
        inner = max(0, -inset(x, y, table))
        return rise * outer / (outer + inner)

    @cache
    def trajectory(x, y, z):
        # Orthographic projection after turning about Y, then X, with the tip at (0,0,0).
        return [
            (x * cy + z * sy, y * cx + (x * sy - z * cy) * sx)
            for cy, sy, cx, sx in poses
        ]

    def project_path(path, points):
        pattern = NUMBER.sub("{:.3f}", path.attrib["d"])
        tracks = [trajectory(*point) for point in points]
        frames = [
            pattern.format(*(value for xy in frame for value in xy))
            for frame in zip(*tracks, strict=True)
        ]
        animate(path, "d", frames)

    # The same vertex drives both adjacent facets, their clipping paths and their fire.
    for path in [rim, face, *cut.iter(f"{{{SVG}}}path")]:
        project_path(path, [(x, y, height(x, y)) for x, y in vertices(path)])

    # The star is a reusable SVG symbol anchored on the sapphire table.
    star = cut.find(f".//*[@id='{gem}-star']")
    if star is not None:
        x, y = map(float, NUMBER.findall(star.attrib["transform"]))
        positions = [f"{u:.3f} {v:.3f}" for u, v in trajectory(x, y, rise)]
        animate(star, "transform", positions, "translate")

    for name, gradient in groups.items():
        if not name.startswith(f"{gem}-fire-"):
            continue
        # Carry the gradient with the facet while its own dispersion track plays.
        x1, y1, x2, y2 = (float(gradient.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
        z = height((x1 + x2) / 2, (y1 + y2) / 2)
        for end, x, y in ((1, x1, y1), (2, x2, y2)):
            points = trajectory(x, y, z)
            animate(gradient, f"x{end}", [f"{u:.3f}" for u, _ in points])
            animate(gradient, f"y{end}", [f"{v:.3f}" for _, v in points])

    # A thin band below the girdle exposes the side facets as the stone tips.
    base = cut.find(f"{{{SVG}}}path")
    band = ET.Element(f"{{{SVG}}}g")
    cut.insert(list(cut).index(base), band)
    front = [(x, y, 0) for x, y in outline]
    back = [(x, y, -1.55 if y else 0) for x, y in outline]
    for ring in (back, front):
        path = ET.SubElement(band, base.tag, base.attrib)
        project_path(path, ring)
    del base.attrib["stroke"], base.attrib["stroke-width"]
    for i in range(len(outline)):
        a, b = front[i - 1], front[i]
        c, d = back[i - 1], back[i]
        for triangle, finish in [((a, b, c), "shade"), ((c, d, b), "mirror")]:
            if len(set(triangle)) < 3:
                continue
            data = "M" + " ".join(f"{x} {y}" for x, y, _ in triangle) + "Z"
            path = ET.SubElement(band, base.tag, d=data, fill=f"url(#{gem}-{finish})")
            project_path(path, triangle)
