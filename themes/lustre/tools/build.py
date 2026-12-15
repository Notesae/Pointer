"""Build the six Windows cursor schemes and their previews."""

import hashlib
import itertools
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from motion import Animation, artwork
from PIL import Image, ImageDraw, ImageFont
from verify import verify, verify_materials

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from windows_cursor import encode_ani, encode_cur

ROOT = Path(__file__).resolve().parents[1]
SIZES = (32, 48, 64)
GEMS = {
    "Ruby": "红宝石",
    "YellowDiamond": "黄钻",
    "Emerald": "祖母绿",
    "Paraiba": "帕拉伊巴碧玺",
    "Sapphire": "蓝宝石",
    "Amethyst": "紫水晶",
}
FINISHES = {
    "Ruby": "玫瑰切面 · 深红内反光",
    "YellowDiamond": "放射切面 · 棱边色散",
    "Emerald": "阶梯切面 · 逐层映光",
    "Paraiba": "水滴弧面 · 流动高光",
    "Sapphire": "弧形晶面 · 六线星光",
    "Amethyst": "斜切盾形 · 紫白色带",
}

# Order in HKCU\Control Panel\Cursors\Schemes. Times are in 1/60 s.
ROLES = {
    "Arrow": ("正常选择", 96, 2),
    "Help": ("帮助", 48, 3),
    "AppStarting": ("后台运行", 96, 2),
    "Wait": ("忙碌", 48, 2),
    "Crosshair": ("精确选择", 48, 4),
    "IBeam": ("文本", 48, 4),
    "NWPen": ("手写", 48, 4),
    "No": ("不可用", 72, 2),
    "SizeNS": ("垂直调整", 48, 2),
    "SizeWE": ("水平调整", 48, 2),
    "SizeNWSE": ("左斜调整", 48, 2),
    "SizeNESW": ("右斜调整", 48, 2),
    "SizeAll": ("移动", 48, 2),
    "UpArrow": ("候选", 48, 3),
    "Hand": ("链接", 48, 2),
    "Pin": ("位置", 48, 3),
    "Person": ("人员", 48, 3),
}

DEMO = (
    ("Ruby", "Hand"),
    ("YellowDiamond", "AppStarting"),
    ("Emerald", "Wait"),
    ("Paraiba", "IBeam"),
    ("Sapphire", "Crosshair"),
    ("Amethyst", "SizeWE"),
    ("Sapphire", "SizeAll"),
    ("Emerald", "NWPen"),
)


def hotspot(role, size):
    if role in {"Arrow", "Help", "AppStarting", "Pin", "Person"}:
        return (2, 2) if size == 64 else (1, 1)
    if role == "Hand":
        return 5 * size // 16, size // 16
    if role == "NWPen":
        return {32: (3, 29), 48: (4, 43), 64: (5, 58)}[size]
    if role == "UpArrow":
        return size // 2, size // 16
    return size // 2, size // 2


def cur(role, images):
    return encode_cur(images, {size: hotspot(role, size) for size in images})


def encode(svg, role, hero):
    _, count, rate = ROLES[role]
    frames = []
    animation = Animation(svg, count * rate / 60)
    for i in range(count):
        supersampled = animation.render(i * rate / 60, 320 if role == "Arrow" else 192)
        if role == "Arrow":
            hero.append(supersampled.resize((184, 184), Image.Resampling.LANCZOS))
        images = {
            n: supersampled.resize((n, n), Image.Resampling.LANCZOS) for n in SIZES
        }
        frames.append(cur(role, images))
    return encode_ani(frames, rate)


def build_gem(bundle, gem):
    master = (ROOT / "art/Lustre.svg").read_text(encoding="utf-8")
    directory = bundle / gem
    directory.mkdir()
    svg_dir = bundle / "SVG" / gem
    svg_dir.mkdir(parents=True)
    hashes, samples, demo, hero = {}, {}, {}, []
    for role, (_, count, rate) in ROLES.items():
        svg = artwork(master, gem, role, count * rate / 60)
        (svg_dir / f"{role}.svg").write_text(svg, "utf-8", newline="\n")
        target = directory / f"{role}.ani"
        data = encode(svg, role, hero)
        target.write_bytes(data)
        if (gem, role) in DEMO:
            demo[gem, role] = []
        samples[gem, role] = verify(
            target, count, rate, SIZES, hotspot, demo.get((gem, role))
        )
        hashes[f"{gem}/{role}.ani"] = hashlib.sha256(data).hexdigest()
    print(f"{gem} verified", flush=True)
    return hashes, samples, demo, hero


def materials(folder, heroes, samples, title, label):
    sheet = Image.new("RGB", (1032, 536), "#f6f7fa")
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 345, sheet.width, sheet.height), fill="#141723")
    for y, caption in ((114, "彩色"), (263, "灰度")):
        draw.text((44, y), caption, fill="#39405b", font=label, anchor="mm")
    rows = {32: 375, 48: 432, 64: 497}
    for size, y in rows.items():
        draw.text((44, y), f"{size} px", fill="#e0e4f0", font=label, anchor="mm")
    for j, (gem, name) in enumerate(GEMS.items()):
        x = 162 + j * 156
        draw.text((x, 26), name, fill="#1d2539", font=title, anchor="mm")
        icon = heroes[gem][0].resize((142, 142), Image.Resampling.LANCZOS)
        sheet.paste(icon, (x - 62, 49), icon)
        sheet.paste(icon.convert("L"), (x - 62, 198), icon)
        for size, y in rows.items():
            frame = samples[gem, "Arrow"][size]
            sheet.paste(frame, (x - round(size * 0.44), y - size // 2), frame)
    sheet.save(folder / "Materials.png")


def previews(folder, heroes, samples, demo):
    font_path = Path(os.environ["WINDIR"]) / "Fonts/msyh.ttc"
    title = ImageFont.truetype(str(font_path), 18)
    label = ImageFont.truetype(str(font_path), 14)
    materials(folder, heroes, samples, title, label)
    base = Image.new("RGB", (864, 634), "#10131e")
    text = ImageDraw.Draw(base)
    for j, (gem, name) in enumerate(GEMS.items()):
        x, y = 144 + j % 3 * 288, 206 + j // 3 * 249
        text.text((x, y), name, fill="#f6f8ff", font=title, anchor="mm")
        text.text((x, y + 26), FINISHES[gem], fill="#a2abc3", font=label, anchor="mm")
    text.rectangle((0, 518, base.width, base.height), fill="#f5f6fb")
    for j, (_, role) in enumerate(DEMO):
        text.text(
            (54 + j * 108, 611), ROLES[role][0], fill="#283148", font=label, anchor="mm"
        )
    _, count, rate = ROLES["Arrow"]
    pages = []
    for k in range(count):
        page = base.copy()
        for j, gem in enumerate(GEMS):
            icon = heroes[gem][(k + 9 * j + 4) % count]
            page.paste(icon, (65 + j % 3 * 288, 17 + j // 3 * 249), icon)
        for j, key in enumerate(DEMO):
            _, frames, delay = ROLES[key[1]]
            icon = demo[key][k * rate // delay % frames]
            page.paste(icon, (22 + j * 108, 531), icon)
        pages.append(page)
    ticks = [round(i * rate * 1000 / 60) for i in range(count + 1)]
    pages[0].save(
        folder / "Lustre.webp",
        save_all=True,
        append_images=pages[1:],
        loop=0,
        quality=93,
        method=4,
        duration=[b - a for a, b in itertools.pairwise(ticks)],
    )

    sheet = Image.new("RGB", (1394, 890), "#f7f8fc")
    draw = ImageDraw.Draw(sheet)
    for y0, size, bg, fg in [
        (0, 64, "#f7f8fc", "#252842"),
        (496, 32, "#090d1c", "#edeff9"),
    ]:
        draw.rectangle((0, y0, sheet.width, sheet.height), fill=bg)
        draw.text((23, y0 + 30), f"{size} px", font=title, fill=fg, anchor="lm")
        for j, (role, (name, _, _)) in enumerate(ROLES.items()):
            x = 151 + j * 75
            draw.text((x, y0 + 30), name, font=label, fill=fg, anchor="mm")
            for i, (gem, stone) in enumerate(GEMS.items()):
                y = y0 + (84 + i * 74 if size == 64 else 76 + i * 55)
                if j == 0:
                    draw.text((23, y), stone, font=label, fill=fg, anchor="lm")
                icon = samples[gem, role][size]
                sheet.paste(icon, (x - size // 2, y - size // 2), icon)
    sheet.save(folder / "States.png")


def package(work):
    bundle = work / "Lustre"
    bundle.mkdir()
    samples, hashes, demo, heroes = {}, {}, {}, {}
    with ProcessPoolExecutor(max_workers=len(GEMS)) as pool:
        jobs = {gem: pool.submit(build_gem, bundle, gem) for gem in GEMS}
        for gem, job in jobs.items():
            digests, images, clips, heroes[gem] = job.result()
            hashes.update(digests)
            samples.update(images)
            demo.update(clips)
    verify_materials({gem: samples[gem, "Arrow"] for gem in GEMS})
    manifest = {"gems": GEMS, "roles": list(ROLES), "files": hashes}
    (bundle / "Lustre.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), "utf-8"
    )
    for script in ("Install.cmd", "Install.ps1"):
        (bundle / script).write_text(
            (ROOT / "tools" / script).read_text("ascii"), "ascii", newline="\r\n"
        )
    previews(bundle, heroes, samples, demo)
    vectors = work / "Lustre-SVG.zip"
    with ZipFile(vectors, "w", ZIP_DEFLATED) as out:
        for file in sorted((bundle / "SVG").rglob("*.svg")):
            out.write(file, file.relative_to(bundle))
    archive = work / "Lustre-Windows.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=6) as out:
        for file in sorted(bundle.rglob("*")):
            if file.is_file():
                out.write(file, file.relative_to(work))
    with ZipFile(archive) as check:
        names = set(check.namelist())
        if check.testzip() or any(f"Lustre/{name}" not in names for name in hashes):
            raise ValueError("Corrupt Windows package")
        with ZipFile(vectors) as source:
            for gem in GEMS:
                for role in ROLES:
                    name = f"SVG/{gem}/{role}.svg"
                    if source.read(name) != check.read("Lustre/" + name):
                        raise ValueError(f"SVG mismatch for {name}")
    for directory in ("dist", "preview"):
        (ROOT / directory).mkdir(exist_ok=True)
    for name in ("Lustre.webp", "Materials.png", "States.png"):
        (bundle / name).replace(ROOT / "preview" / name)
    vectors.replace(ROOT / "dist" / vectors.name)
    archive.replace(ROOT / "dist" / archive.name)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        workspace = Path(directory)
        package(workspace)
