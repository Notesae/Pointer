"""Compare Lustre materials and expose the shared Windows cursor checks."""

import sys
from itertools import combinations
from pathlib import Path
from statistics import correlation

from motion import XLINK
from PIL import ImageChops, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from windows_cursor_verify import chunks, native, verify

__all__ = [
    "chunks",
    "native",
    "verify",
    "verify_cut_motion",
    "verify_materials",
    "verify_reflections",
    "verify_text_stem",
    "verify_tip",
]


def verify_cut_motion(animation):
    """The tip pivots a single cut containing both the crown and the table."""
    geometry = [
        track
        for track in animation.tracks
        if track.attr in {"transform", "d", "points", "x", "y"}
    ]
    if [track.transform for track in geometry] != ["rotate", "scale"]:
        raise ValueError("The table and crown must move together as a single cut")
    pivot, facets = geometry
    if (
        not pivot.node.get("id", "").endswith("-cut")
        or len(pivot.node) != 1
        or pivot.node[0].get(f"{{{XLINK}}}href") != f"#{facets.node.get('id')}"
    ):
        raise ValueError("The pointer pivot must carry the complete facet group")


def verify_text_stem(frame):
    """Keep the 32px I-beam on the same two columns through the text line."""
    stem = frame.getchannel("A").crop((0, 10, 32, 22))
    mask = stem.point([0] * 128 + [255] * 128)
    if mask.getbbox() != (15, 0, 17, 12) or mask.histogram()[255] != 24:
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
    if (left, top) != hotspot or not mask.getpixel(hotspot):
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
