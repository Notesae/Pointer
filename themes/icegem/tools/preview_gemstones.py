"""Show the five cuts at large scale and the actual native cursor sizes."""

import importlib.util
import struct
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
STONES = {
    "IceBlue": "Aquamarine",
    "Mint": "Emerald",
    "Violet": "Amethyst",
    "RosePink": "Pink Spinel",
    "Amber": "Golden Zircon",
}


def load(color):
    spec = importlib.util.spec_from_file_location(color, ROOT / f"variants/{color}/tools/build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def font(size, bold=False):
    for name in ("msyhbd.ttc", "NotoSansCJK-Bold.ttc") if bold else ("msyh.ttc", "NotoSansCJK-Regular.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def native_frames(renderer, size, role):
    data = (renderer.ROOT / f"cursors/{size}/icegem-{role}.ani").read_bytes()
    pos = data.index(b"fram") + 4
    for _ in renderer.ANIMATIONS[role]:
        tag, length = struct.unpack_from("<4sI", data, pos)
        if tag != b"icon":
            raise ValueError("Missing ANI image frame")
        offset = struct.unpack_from("<I", data, pos + 8 + 18)[0]
        pixels = pos + 8 + offset + 40
        yield Image.frombytes(
            "RGBA", (size, size), data[pixels : pixels + size * size * 4], "raw", "BGRA", 0, -1
        )
        pos += 8 + length + length % 2


def animation(renderers, role, target):
    center = 0.39 if role == "normal" else 0.5
    native = {(r, size): native_frames(r, size, role) for r in renderers for size in r.SIZES}
    width = 204
    template = Image.new("RGB", (width * 5, 444), "#101b2b")
    draw = ImageDraw.Draw(template)
    draw.rectangle((0, 342, template.width, 443), fill="#f3f6fa")
    title, label, small = font(20, True), font(14), font(12)
    for index, (renderer, english) in enumerate(zip(renderers, STONES.values())):
        x = width * index + width // 2
        draw.text((x, 203), renderer.STONE.name, font=title, fill="#f0f6ff", anchor="mm")
        draw.text((x, 232), english, font=label, fill="#a7bcd4", anchor="mm")
        for offset, size in zip((-62, -5, 58), renderer.SIZES):
            draw.text((x + offset, 422), f"{size} px", font=small, fill="#50627a", anchor="mm")

    frames = []
    durations = []
    elapsed = 0
    for frame, rate in enumerate(renderers[0].ANIMATIONS[role]):
        sheet = template.copy()
        for index, renderer in enumerate(renderers):
            x = width * index + width // 2
            ops = renderer.geometry(role, frame)
            enlarged = renderer.render(ops, 202)
            sheet.paste(enlarged, (x - round(center * 202), -1), enlarged)
            for offset, size in zip((-62, -5, 58), renderer.SIZES):
                cursor = next(native[renderer, size])
                for y in (296, 378):
                    sheet.paste(cursor, (x + offset - round(center * size), y - round(0.47 * size)), cursor)
        frames.append(sheet)
        durations.append(round((elapsed + rate) * 1000 / 60) - round(elapsed * 1000 / 60))
        elapsed += rate
    name = "gemstones" if role == "normal" else role
    stem = f"{name}-{renderers[0].VERSION}"
    if role == "normal":
        frames[0].save(target / f"{stem}.png")
    frames[0].save(
        target / f"{stem}.webp",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        lossless=True,
        method=4,
    )


def compare(renderers, target):
    """Render the same resting pose from the previous package and the new SVGs."""
    previous = "4.6"
    version = renderers[0].VERSION
    sheet = Image.new("RGB", (1130, 524), "#101b2b")
    draw = ImageDraw.Draw(sheet)
    title = font(21, True)
    small = font(13)
    draw.line((32, 285, 1098, 285), "#314059")
    with ZipFile(ROOT / f"dist/IceGem-{previous}-Color-Collection.zip") as archive:
        for index, renderer in enumerate(renderers):
            x = 206 + index * 201
            draw.text((x, 37), renderer.STONE.name, font=title, fill="#e0ebf8", anchor="mm")
            source = f"IceGem-Colors/{renderer.ROOT.name}/src/svg/icegem-normal.svg"
            original = archive.read(source).decode()
            current = renderer.svg(renderer.geometry("normal"))
            for y, svg in ((56, original), (288, current)):
                enlarged = renderer.raster(svg, 230)
                sheet.paste(enlarged, (x - 110, y), enlarged)
                for size, offset in ((32, 52), (64, 112)):
                    native = renderer.raster(svg, size)
                    sheet.paste(native, (x + 62 - round(0.39 * size), y + offset), native)
                    draw.text(
                        (x + 62, y + offset + size + 7), f"{size} px", font=small, fill="#9eb0c7", anchor="mm"
                    )
    draw.text((64, 170), previous, font=title, fill="#adc0d7", anchor="mm")
    draw.text((64, 402), version, font=title, fill="#72e9ff", anchor="mm")
    sheet.save(target / f"gemstones-{previous}-vs-{version}.png")


def states(renderer, target):
    sheet = Image.new("RGB", (1080, 630), "#101b2b")
    draw = ImageDraw.Draw(sheet)
    label = font(15, True)
    for i, (name, cn, _) in enumerate(renderer.NAMES):
        x, y = i % 6 * 180, i // 6 * 210
        draw.rectangle((x, y + 158, x + 179, y + 209), fill="#eff4fa")
        frame = {"working": 71, "busy": 4}.get(name, 0)
        ops = renderer.geometry(name, frame)
        icon = renderer.render(ops, 154)
        offset = 15 if name in ("normal", "link", "alternate") else 0
        sheet.paste(icon, (x + 13 + offset, y + 3), icon)
        native = renderer.render(ops, 32)
        sheet.paste(native, (x + 16, y + 10 + 158), native)
        draw.text((x + 60, y + 184), cn, font=label, fill="#23395a", anchor="lm")
    sheet.save(target / f"states-{renderer.VERSION}.png")


def preview():
    target = ROOT / "preview"
    target.mkdir(exist_ok=True)
    renderers = [load(color) for color in STONES]
    compare(renderers, target)
    states(renderers[0], target)
    for role in ("normal", "busy", "working"):
        animation(renderers, role, target)
        print(f"Rendered {role}", flush=True)


if __name__ == "__main__":
    preview()
