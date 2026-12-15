"""Rasterize a Crystal SVG at the requested canvas size."""

import io

import resvg_py
from PIL import Image, ImageOps


def render(svg: str, width: int, height: int | None = None) -> Image.Image:
    png = resvg_py.svg_to_bytes(
        svg_string=svg, width=width, height=height or width, skip_system_fonts=True
    )
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    # resvg fits the artwork itself. The archived 984×736 master needs a
    # centred transparent margin on square cursor canvases.
    size = (width, height or width)
    return image if image.size == size else ImageOps.pad(image, size)
