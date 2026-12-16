"""Compare Lustre materials and expose the shared Windows cursor checks."""

import sys
from itertools import combinations, groupby
from pathlib import Path
from statistics import correlation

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
    "verify_text_cursor",
    "verify_tip",
]


def verify_cut_motion(animation):
    """Roll the entire stone about its long axis with a fixed tip and length."""
    geometry = [
        track
        for track in animation.tracks
        if track.attr in {"transform", "d", "points", "x", "y"}
    ]
    if len(geometry) != 1 or geometry[0].transform != "scale":
        raise ValueError("The table and crown must move together as a single cut")
    roll = geometry[0]
    cut = roll.node.get("id", "")
    gem = cut.removesuffix("-cut")
    clips = {node.get("clip-path") for node in roll.node.iter()}
    required = {f"url(#{gem}-shape)", f"url(#{gem}-face)"}
    if not cut.endswith("-cut") or not required <= clips:
        raise ValueError("The moving cut must contain both the crown and the table")
    if (
        not roll.curves
        or roll.points[0] != roll.points[-1]
        or any(width <= 0 or length != 1 for width, length in roll.points)
    ):
        raise ValueError("The stone must ease through a closed roll at constant length")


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
