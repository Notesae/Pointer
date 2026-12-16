"""Sample the SMIL tracks in the editable SVG masters for the Windows encoder."""

import io
import math
import re
import xml.etree.ElementTree as ET
from bisect import bisect_right
from itertools import pairwise

import resvg_py
from PIL import Image
from projection import NUMBER, SVG, project_cut

XLINK = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", XLINK)
REFERENCE = re.compile(r"(?:url\(#|href=\"#)([\w-]+)")

# Shared edges and functional glyphs use the master's blue palette.
PALETTES = {
    "Sapphire": "263462 394d83 182657 142b79 2544a9 3464f0 4461e2 5294ff 83ddff 91a0ff b6f4ff e3fcff",
    "Ruby": "53253f 84405c 471b3c 76133c b71e4a e52a56 ce2360 ff647b ffadbc ff7baa ffe4d6 fff5ed",
    "YellowDiamond": "523724 81542d 483021 8a3913 b15913 ec9026 e87a11 ffb329 ffe998 ffab70 fff6bf fffff0",
    "Emerald": "113e40 216157 0d303c 005552 007960 00a77f 158e84 1bc596 83f2ce 41d2be cbffe2 f1ffed",
    "Paraiba": "173b56 23607c 123454 05547c 037eb0 00bcd2 009ab7 15e0e0 7affed 5dd9ff bffff7 e6ffff",
    "Amethyst": "392459 603e80 311855 431678 652da7 9454e6 7647d6 b080ff ecb4ff 9c98ff fcddff fff3ff",
}


def artwork(master, gem, role, period):
    """Extract one self-contained vector, keeping only its transitive SVG references."""
    palette = dict(
        zip(PALETTES["Sapphire"].split(), PALETTES[gem].split(), strict=True)
    )
    # Each material provides its own cuts, optical tracks and miniature stone.
    source = master.replace('href="#Sapphire-', f'href="#{gem}-')
    source = re.sub(
        r"#([0-9a-f]{6})\b", lambda m: "#" + palette.get(m[1], m[1]), source
    )
    library = ET.fromstring(source).find(f"{{{SVG}}}defs")
    groups = {item.attrib["id"]: item for item in library}
    needed = set()

    def collect(element):
        markup = ET.tostring(element, encoding="unicode")
        for ref in REFERENCE.findall(markup):
            if ref in groups and ref not in needed:
                needed.add(ref)
                collect(groups[ref])

    collect(groups[role])
    if f"{gem}-cut" in needed and "data-crown-height" in groups[f"{gem}-cut"].attrib:
        cut = groups[f"{gem}-cut"]
        turn = Track(cut, cut.find(f"{{{SVG}}}animateTransform"))
        project_cut(groups, gem, turn)
    root = ET.Element(f"{{{SVG}}}svg", width="64", height="64", viewBox="0 0 64 64")
    ET.SubElement(root, f"{{{SVG}}}title").text = f"Lustre · {gem} · {role}"
    defs = ET.SubElement(root, f"{{{SVG}}}defs")
    defs.extend(item for name, item in groups.items() if name in needed)
    root.append(groups[role])
    ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
    if len(set(ids)) != len(ids) or not any(name.startswith(gem + "-") for name in ids):
        raise ValueError(f"{gem}/{role} has duplicate IDs or missing material artwork")
    for node in root.iter():
        if "dur" in node.attrib:
            fraction = float(node.attrib["dur"].removesuffix("s")) / 3.2
            node.set("dur", f"{period * fraction:.10g}s")
    ET.indent(root, space="  ")
    result = ET.tostring(root, encoding="unicode") + "\n"
    unresolved = set(REFERENCE.findall(result)).difference(ids)
    if unresolved:
        raise ValueError(f"{gem}/{role} has unresolved SVG references: {unresolved}")
    return result


class Track:
    def __init__(self, node, motion):
        self.node = node
        self.attr = motion.attrib["attributeName"]
        self.transform = motion.get("type")
        self.duration = float(motion.attrib["dur"].removesuffix("s"))
        values = [value.strip() for value in motion.attrib["values"].split(";")]
        self.points = [tuple(map(float, NUMBER.findall(value))) for value in values]
        self.pattern = NUMBER.sub("{}", values[0])
        if any(NUMBER.sub("{}", value) != self.pattern for value in values):
            raise ValueError(f"Non-interpolable keyframes in {self.attr}: {values}")
        if motion.get("keyTimes"):
            self.times = list(map(float, motion.attrib["keyTimes"].split(";")))
        else:
            self.times = [i / (len(values) - 1) for i in range(len(values))]
        if len(self.times) != len(values) or self.times[0] != 0 or self.times[-1] != 1:
            raise ValueError("Invalid keyTimes")
        if any(a >= b for a, b in pairwise(self.times)):
            raise ValueError("Non-increasing keyTimes")
        self.curves = []
        if motion.get("calcMode") == "spline":
            self.curves = [
                tuple(map(float, curve.split()))
                for curve in motion.attrib["keySplines"].split(";")
            ]
            if len(self.curves) != len(values) - 1:
                raise ValueError("Invalid spline count")
        elif motion.get("calcMode", "linear") != "linear":
            raise ValueError("Unsupported SVG interpolation")

    def interpolate(self, phase):
        if phase == 1:
            return self.points[-1]
        i = bisect_right(self.times, phase) - 1
        t = (phase - self.times[i]) / (self.times[i + 1] - self.times[i])
        if self.curves:
            t = ease(t, *self.curves[i])
        start, end = self.points[i], self.points[i + 1]
        return tuple(a + (b - a) * t for a, b in zip(start, end, strict=True))

    def sample(self, seconds):
        numbers = self.interpolate((seconds / self.duration) % 1)
        value = self.pattern.format(*(f"{number:.4f}" for number in numbers))
        if self.transform:
            value = f"{self.transform}({value})"
        self.node.set(self.attr, value)


def ease(t, x1, y1, x2, y2):
    def bezier(u, a, b):
        return 3 * (1 - u) * u * ((1 - u) * a + u * b) + u**3

    if t in (0, 1):
        return t
    lo, hi = 0.0, 1.0
    for _ in range(16):
        u = (lo + hi) / 2
        if bezier(u, x1, x2) < t:
            lo = u
        else:
            hi = u
    return bezier(u, y1, y2)


class Animation:
    def __init__(self, svg, period):
        self.root = ET.fromstring(svg)
        self.tracks = []
        for parent in self.root.iter():
            for node in list(parent):
                if node.tag in (f"{{{SVG}}}animateTransform", f"{{{SVG}}}animate"):
                    track = Track(parent, node)
                    loops = period / track.duration
                    if not math.isclose(loops, round(loops)):
                        raise ValueError(f"Broken loop: {period}s / {track.duration}s")
                    self.tracks.append(track)
                    parent.remove(node)

    def render(self, seconds, width=192):
        for track in self.tracks:
            track.sample(seconds)
        document = ET.tostring(self.root, encoding="unicode")
        png = resvg_py.svg_to_bytes(
            svg_string=document, width=width, height=width, skip_system_fonts=True
        )
        return Image.open(io.BytesIO(png)).convert("RGBA")
