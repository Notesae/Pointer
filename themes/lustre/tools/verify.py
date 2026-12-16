"""Compare Lustre materials and expose the shared Windows cursor checks."""

import sys
from itertools import combinations
from pathlib import Path
from statistics import correlation

from PIL import ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from windows_cursor_verify import chunks, native, verify

__all__ = ["chunks", "native", "verify", "verify_materials", "verify_tip"]


def verify_tip(frame, hotspot):
    """Check the silhouette at desktop size, ignoring the translucent reflection."""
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
