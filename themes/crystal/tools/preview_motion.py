"""Build Crystal’s colour gallery and four-state motion previews."""

import json
import math
from pathlib import Path

from components import CURSORS
from gemstones import GEMS
from optics import PERIODS, PREVIEW_ROLES, document
from PIL import Image, ImageDraw, ImageFont
from raster import render

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "preview"
THEME = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))
SIZES = THEME["preview_sizes"]
SAMPLES = tuple(zip((-70, -6, 68), SIZES, strict=True))
LABELS = ["常态", "链接", "后台运行", "忙碌"]
CADENCE = (30, 30, 40)


def font(size, bold=False):
    faces = ("msyhbd.ttc", "NotoSansCJK-Bold.ttc") if bold else ("msyh.ttc", "NotoSansCJK-Regular.ttc")
    for face in faces:
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            continue
    raise OSError("Crystal previews require Microsoft YaHei or Noto Sans CJK")


def frames_for(color, role, enlarged=None):
    frames = []
    dimensions = (*SIZES, enlarged) if enlarged else SIZES
    previous = None
    if isinstance(role, int):
        role = PREVIEW_ROLES[role]
    for frame in range(CURSORS[role].frames):
        svg = document(role, frame, color)
        if svg != previous:
            source = render(svg, 384)
            sizes = {n: source.resize((n, n), Image.Resampling.LANCZOS) for n in dimensions}
            previous = svg
        frames.append(sizes)
    return frames


def place(sheet, images, x, y, enlarged, rows):
    image = images[enlarged]
    sheet.paste(image, (x - enlarged // 2, y - enlarged // 2), image)
    for dx, size in SAMPLES:
        cursor = images[size]
        for row in rows:
            sheet.paste(cursor, (x + dx - size // 2, row - size // 2), cursor)


def size_labels(draw, x, y, face, fill):
    for dx, size in SAMPLES:
        draw.text((x + dx, y), f"{size} px", font=face, fill=fill, anchor="mm")


def save_webp(path, frames):
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=list(CADENCE) * (len(frames) // 3),
        lossless=True,
        method=4,
        loop=0,
    )


def gallery():
    stones = OUT / "gemstones"
    stones.mkdir(exist_ok=True)
    width = 258
    template = Image.new("RGB", (width * len(GEMS), 452), "#101624")
    draw = ImageDraw.Draw(template)
    draw.rectangle((0, 343, template.width, 452), fill="#f1f5fa")
    title, subtitle, small = font(20, True), font(15), font(13)
    columns = []
    for index, (color, gem) in enumerate(GEMS.items()):
        x = width * index + width // 2
        draw.text((x, 222), gem.name, font=title, fill="white", anchor="mm")
        draw.text((x, 252), gem.cut.value, font=subtitle, fill="#" + gem.tones[4], anchor="mm")
        size_labels(draw, x, 429, small, "#485568")
        column = frames_for(color, 0, 212)
        columns.append((x, column))
        (stones / f"{color}.svg").write_text(document(0, 0, color), encoding="utf-8")
        save_webp(stones / f"{color}.webp", [images[64] for images in column])
        print(f"{color} ready", flush=True)

    frames = []
    for tick in range(PERIODS[0]):
        sheet = template.copy()
        for x, column in columns:
            place(sheet, column[tick], x, 106, 212, (303, 381))
        frames.append(sheet)
    frames[0].save(OUT / "gemstones.png")
    save_webp(OUT / "gemstones.webp", frames)


def states():
    columns = [frames_for("IceBlue", role, 168) for role in range(len(PERIODS))]
    title, small = font(18, True), font(13)
    for dark in (False, True):
        bg, fg = ("#101624", "#e9f3ff") if dark else ("#f1f5fa", "#273951")
        template = Image.new("RGB", (960, 324), bg)
        draw = ImageDraw.Draw(template)
        for role, label in enumerate(LABELS):
            x = 120 + role * 240
            draw.text((x, 26), f"{label}  ·  {PERIODS[role] / 30:g} s", font=title, fill=fg, anchor="mm")
            size_labels(draw, x, 300, small, fg)

        # Use one palette across the loop to keep text and edges stable in GIF.
        frames = []
        count = math.lcm(*PERIODS)
        name = "crystal-motion-prototype" + ("-dark" if dark else "")
        for tick in range(count):
            sheet = template.copy()
            for role, column in enumerate(columns):
                place(sheet, column[tick % len(column)], 120 + role * 240, 125, 168, (249,))
            if tick == 0:
                palette = sheet.quantize(colors=256)
            if tick == 14:
                sheet.save(OUT / f"{name}.png")
            frames.append(sheet.quantize(palette=palette, dither=Image.Dither.NONE))
        frames[0].save(
            OUT / f"{name}.gif",
            save_all=True,
            append_images=frames[1:],
            duration=list(CADENCE) * (count // 3),
            loop=0,
        )


def build():
    OUT.mkdir(exist_ok=True)
    gallery()
    states()


if __name__ == "__main__":
    build()
