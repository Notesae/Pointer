"""Compare Lustre materials and expose the shared Windows cursor checks."""

import sys
from itertools import combinations, groupby, pairwise
from pathlib import Path
from statistics import correlation, mean

from PIL import Image, ImageChops, ImageFilter
from projection import SVG, vertices

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from windows_cursor_verify import chunks, native, verify

__all__ = [
    "chunks",
    "native",
    "verify",
    "verify_cut_motion",
    "verify_desktop_swing",
    "verify_materials",
    "verify_reflections",
    "verify_text_cursor",
    "verify_tip",
]


def verify_cut_motion(animation):
    """Check the projected cut for fixed contact, shared edges and a two-axis turn."""
    cut = animation.root.find(".//*[@data-crown-height]")
    if cut is None:
        raise ValueError("The stone needs a raised table")
    gem = cut.attrib["id"].removesuffix("-cut")
    crown = cut.find(f".//*[@clip-path='url(#{gem}-shape)']")
    rim = animation.root.find(f".//*[@id='{gem}-shape']")[0]
    table = animation.root.find(f".//*[@id='{gem}-face']")[0]
    tracks = {t.node: t for t in animation.tracks if t.attr == "d"}
    transforms = {
        (t.node.get("id"), t.transform): t
        for t in animation.tracks
        if t.attr == "transform"
    }
    allowed = {(cut.attrib["id"], "rotate"), (f"{gem}-star", "translate")}
    turn = transforms.get((cut.attrib["id"], "rotate"))
    if not turn or not transforms.keys() <= allowed:
        raise ValueError("The cut cannot stretch or move its facets separately")

    # A vertex shared by the table, its clip and its neighbours must coincide
    # at every pose, including the seam between loops.
    shared = {}
    for path in [rim, table, *crown.iter(f"{{{SVG}}}path")]:
        track = tracks.get(path)
        if not track or track.points[0] != track.points[-1]:
            raise ValueError("Every facet must follow a closed path")
        if track.times != tracks[rim].times or track.duration != turn.duration:
            raise ValueError("Every facet must use the same motion clock")
        for i, vertex in enumerate(vertices(path)):
            positions = [frame[2 * i : 2 * i + 2] for frame in track.points]
            if shared.setdefault(vertex, positions) != positions:
                raise ValueError(f"Detached facet at {vertex}")

    # The table's centre relative to the girdle sweeps out an area. A width
    # pulse or a single-axis slide traces a line with zero enclosed area.
    offsets = []
    widths = []
    for outer, inner in zip(tracks[rim].points, tracks[table].points, strict=True):
        if outer[:2] != (0, 0):
            raise ValueError("The tip must stay at the origin")
        widths.append(max(outer[::2]) - min(outer[::2]))
        offsets.append(
            (mean(inner[::2]) - mean(outer[::2]), mean(inner[1::2]) - mean(outer[1::2]))
        )
    area = abs(sum(x * v - y * u for (x, y), (u, v) in pairwise(offsets))) / 2
    if area < 0.35 or min(widths) < 0.93 * max(widths):
        raise ValueError("Expected a two-axis turn with less than 7% foreshortening")

    # Positive SVG rotation moves the tail to the left. Keep parallax in
    # phase with that movement and below one pixel at the 32px desktop size.
    bank = [turn.interpolate(t)[0] for t in tracks[rim].times]
    lateral = [x for x, _ in offsets]
    if max(lateral) - min(lateral) > 2 or correlation(bank, lateral) > -0.98:
        raise ValueError("The table must follow the body without sliding across it")
    verify_fire(animation, cut, tracks[rim], bank, offsets)


def verify_fire(animation, cut, rim, bank, offsets):
    """Compare the visible fire against the actual motion of the exported cut."""
    opacity = {}
    for track in animation.tracks:
        if track.attr in {"d", "transform"}:
            continue
        if track.times != rim.times or track.duration != rim.duration:
            raise ValueError("Light and geometry must use the same poses")
        if track.points[0] != track.points[-1]:
            raise ValueError("The reflection must close at the loop seam")
        if track.attr == "opacity":
            opacity[track.node] = track.points

    # Use local facet positions so a moving silhouette with a fixed highlight
    # cannot pass. Ignore the dark intervals between specular returns.
    facets = []
    for group in cut.findall(".//*[@data-bearing]"):
        for path in group:
            xs, ys = zip(*vertices(path), strict=True)
            facets.append((mean(xs), mean(ys), opacity[path]))
    visible = []
    for i, rotation in enumerate(bank[:-1]):
        total = sum(values[i][0] for _, _, values in facets)
        if total < 0.75:
            continue
        x = sum(u * values[i][0] for u, _, values in facets) / total
        y = sum(v * values[i][0] for _, v, values in facets) / total
        visible.append((rotation, -offsets[i][1], x, y))
    if len(visible) < (len(bank) - 1) / 2:
        raise ValueError("Too few illuminated facets to follow the turn")
    roll, pitch, x, y = zip(*visible, strict=True)
    if correlation(roll, x) < 0.85 or correlation(pitch, y) < 0.85:
        raise ValueError("The fire must follow both axes of the stone's turn")


def verify_desktop_swing(frames):
    """Measure motion of the 32px silhouette independently of facet brightness."""
    centers = []
    for frame in frames:
        alpha = frame.getchannel("A")
        columns = alpha.resize((frame.width, 1), Image.Resampling.BOX).tobytes()
        centers.append(sum(x * a for x, a in enumerate(columns)) / sum(columns))
    if max(centers) - min(centers) < 2:
        raise ValueError("The 32px stone must turn visibly as a whole")


def verify_text_cursor(frame):
    """Keep the crystal clear of its socket and the stem on the insertion point."""
    mask = frame.getchannel("A").point([0] * 128 + [255] * 128)
    size = frame.width
    center = size // 2
    axis = (
        bool(mask.getpixel((center - 1, y)) or mask.getpixel((center, y)))
        for y in range(center)
    )
    # Top margin, crystal, air gap, then a continuous seat and stem.
    if [solid for solid, _ in groupby(axis)] != [False, True, False, True]:
        raise ValueError(f"The crystal needs space above its seat at {size}px")

    stem = mask.crop((0, center, size, center + 3 * size // 16))
    half = 1 if size == 32 else 2
    bounds = (center - half, 0, center + half, stem.height)
    if stem.getbbox() != bounds or stem.histogram()[255] != 2 * half * stem.height:
        raise ValueError("The text stem moved or obscured the surrounding letters")


def verify_reflections(frame):
    """Reject detached pools of light beyond the antialiased stone edges."""
    alpha = frame.getchannel("A")
    solid = alpha.point([0] * 128 + [255] * 128)
    # Allow two pixels for resampling. The old projected shadows peaked at 33–53.
    margin = solid.filter(ImageFilter.MaxFilter(5))
    outside = ImageChops.subtract(alpha, margin)
    if outside.getextrema()[1] > 16:
        raise ValueError(f"Stray light outside the {frame.width}px cursor silhouette")


def verify_tip(frame, hotspot):
    """Check the silhouette and click pixel at desktop size."""
    mask = frame.getchannel("A").point([0] * 128 + [255] * 128)
    left, top, right, _ = mask.getbbox()
    # During the turn a shoulder may extend left of the tip. The leading
    # pixel of the top row is the actual contact point.
    tip = mask.crop((0, top, frame.width, top + 1)).getbbox()[0]
    if (tip, top) != hotspot or left < tip - 1:
        raise ValueError("The pointer tip moved away from the click pixel")
    if right - left > 18:
        raise ValueError("The main stone exceeds 18 pixels on the 32px canvas")


def verify_materials(arrows):
    """Catch palette-only variants by comparing light patterns in opaque pixels."""
    for (a, left), (b, right) in combinations(arrows.items(), 2):
        for size, first in left.items():
            second = right[size]
            overlap = ImageChops.darker(first.getchannel("A"), second.getchannel("A"))
            pairs = [
                (x, y)
                for x, y, alpha in zip(
                    first.convert("L").tobytes(),
                    second.convert("L").tobytes(),
                    overlap.tobytes(),
                    strict=True,
                )
                if alpha > 245
            ]
            # The previous recoloured designs scored 0.886–0.986 across sizes.
            if correlation(*zip(*pairs)) >= 0.8:
                raise ValueError(f"{a} and {b} share a light pattern at {size}px")
