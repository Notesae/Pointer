"""Build one colour with the shared IceGem renderer."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
import icegem_render as core

# Keep the module API consumed by the native exporters and preview tools.
ANIMATIONS = core.ANIMATIONS
NAMES = core.NAMES
ROTATION_AMPLITUDES = core.ROTATION_AMPLITUDES
SIZES = core.SIZES
VERSION = core.VERSION
hotspot = core.hotspot
motion_phase = core.motion_phase
raster = core.raster

renderer = core.Renderer(ROOT)
STONE = renderer.stone
geometry = renderer.geometry
theme_svg = renderer.theme_svg
svg = renderer.svg
render = renderer.render
cur = renderer.cur
ani = renderer.ani
build = renderer.build

if __name__ == "__main__":
    core.main(renderer)
