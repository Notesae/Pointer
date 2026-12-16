"""Project the faceted SVG cuts into self-contained SMIL animations."""

import math
import re
import xml.etree.ElementTree as ET
from functools import cache
from itertools import pairwise
from statistics import mean

SVG = "http://www.w3.org/2000/svg"
NUMBER = re.compile(r"[-+]?(?:\d*\.\d+|\d+)")


def pose(phase, bank):
    # Match the eased bank in the SVG. Pitch continues through each bank
    # reversal so the two sides of the stroke present different facets.
    roll = math.radians(-2.4 * bank)
    angle = math.tau * phase
    pitch = math.radians(8 * (1 - math.cos(angle - 0.38 * math.sin(angle))))
    return math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch)


def local_light(bank, orientation):
    """Transform a fixed light/view half-vector into the stone's tangent plane."""
    # The source is 16 degrees towards the tip at rest. Undo the SVG bank,
    # then the projected pitch and roll in reverse order.
    cy, sy, cx, sx = orientation
    angle = math.radians(bank)
    tilt = math.radians(8)
    x = -math.sin(tilt) * math.sin(angle)
    y = -math.sin(tilt) * math.cos(angle)
    z = math.cos(tilt)
    y, z = cx * y + sx * z, cx * z - sx * y
    x = cy * x - sy * z
    # The elongated cut has steeper facets across its width than along it.
    return x / math.sin(math.radians(15)), y / math.sin(tilt)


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


def reflect_facets(cut, lights):
    """Sample each facet's angular response and the travel of its spectrum."""
    aperture = math.sin(math.radians(float(cut.attrib["data-spread"])))
    sweeps = {}
    for group in cut.findall(".//*[@data-bearing]"):
        angle = math.radians(float(group.attrib["data-bearing"]))
        nx, ny = math.cos(angle), math.sin(angle)
        samples = []
        for x, y in lights:
            # Along the normal the return peaks at alignment. Across it the
            # same signed offset selects both the flash and the spectral split.
            facing = x * nx + y * ny
            strength = math.exp(-5 * (facing - 1) ** 2) if facing > 0 else 0
            offset = max(-1, min(1, (y * nx - x * ny) / aperture))
            samples.append((offset, strength))
        name = group.attrib["id"].removesuffix("-facets")
        sweeps[name] = [0.625 * offset for offset, _ in samples]
        for path in group:
            # Four interior samples between the two dark limits of the facet.
            response = path.attrib.pop("data-response")
            profile = [0, *map(float, response.split()), 0]
            values = []
            for offset, strength in samples:
                position = (offset + 1) * (len(profile) - 1) / 2
                i = min(int(position), len(profile) - 2)
                value = profile[i] + (profile[i + 1] - profile[i]) * (position - i)
                values.append(f"{strength * value:.3f}" if value and strength else "0")
            animate(path, "opacity", values)

    for node in cut.findall(".//*[@data-polish]"):
        unlit = float(node.attrib["opacity"])
        lit = float(node.attrib.pop("data-polish"))
        focus = float(node.attrib.pop("data-focus", "9"))
        if node.tag == f"{{{SVG}}}path":
            xs, ys = zip(*vertices(node), strict=True)
            angle = math.atan2(0.62 * (mean(ys) - 32), mean(xs))
            nx, ny = math.cos(angle), math.sin(angle)
        else:
            # The sapphire's six-rayed star appears as the table tips forward.
            nx, ny = 0, 1
        values = []
        for x, y in lights:
            gloss = math.exp(-focus * ((x - nx) ** 2 + (y - ny) ** 2))
            values.append(f"{unlit + (lit - unlit) * gloss:.3f}")
        animate(node, "opacity", values)
    return sweeps


def project_cut(groups, gem, turn):
    cut = groups[f"{gem}-cut"]
    phases = [i / 48 for i in range(48)]
    banks = [turn.interpolate(t)[0] for t in phases]
    poses = [pose(t, bank) for t, bank in zip(phases, banks, strict=True)]
    lights = [local_light(bank, p) for bank, p in zip(banks, poses, strict=True)]
    sweeps = reflect_facets(cut, lights)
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
        if not name.startswith(f"{gem}-") or "data-travel" not in gradient.attrib:
            continue
        dx, dy = map(float, gradient.attrib.pop("data-travel").split())
        shifts = [f"{x * dx:.4f} {y * dy:.4f}" for x, y in lights]
        animate(gradient, "gradientTransform", shifts, "translate")

    for name, offsets in sweeps.items():
        gradient = groups[name]
        x1, y1, x2, y2 = (float(gradient.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
        z = height((x1 + x2) / 2, (y1 + y2) / 2)
        start, end = trajectory(x1, y1, z), trajectory(x2, y2, z)
        # Disperse along the projected facet, never along a fixed screen axis.
        for i, axis in enumerate("xy"):
            shifts = [
                (b[i] - a[i]) * offset
                for a, b, offset in zip(start, end, offsets, strict=True)
            ]
            for n, points in enumerate((start, end), 1):
                values = [
                    f"{p[i] + shift:.3f}"
                    for p, shift in zip(points, shifts, strict=True)
                ]
                animate(gradient, f"{axis}{n}", values)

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
