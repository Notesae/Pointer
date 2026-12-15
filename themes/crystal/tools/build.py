"""Build and verify the five Crystal Windows cursor sets and installer."""

import hashlib
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from components import CURSORS, hotspot
from gemstones import GEMS
from preview_motion import ROOT, SIZES, THEME, frames_for

sys.path.insert(0, str(ROOT.parent))
from windows_cursor import encode_ani, encode_cur
from windows_cursor_verify import native, verify

ARCHIVE = ROOT / THEME["windows"]["archive"]
ROLES = THEME["windows"]["roles"]
LOOSE = ROOT / "cursors"
INSTALLER = ("Install.cmd", "Install.ps1")
TICKS = 2  # Windows counts in 1/60 s.


def export_color(bundle: Path, color: str):
    folder = bundle / color
    folder.mkdir()
    for name in ROLES:
        anchors = {size: hotspot(name, size) for size in SIZES}
        frames = [encode_cur(images, anchors) for images in frames_for(color, name)]
        still, loop = folder / f"{name}.cur", folder / f"{name}.ani"
        still.write_bytes(frames[0])
        loop.write_bytes(encode_ani(frames, TICKS))
        verify(loop, CURSORS[name].frames, TICKS, SIZES, hotspot)
        for size in SIZES:
            native(still, size, 1, anchors[size])
    print(f"{color} verified", flush=True)


def package(bundle: Path, archive: Path):
    files = sorted(bundle.glob("*/*"))
    if len(files) != len(GEMS) * len(ROLES) * 2:
        raise ValueError("Incomplete Crystal package")
    manifest = {
        "version": THEME["version"],
        "gems": {name: gem.name for name, gem in GEMS.items()},
        "roles": ROLES,
        "files": {
            file.relative_to(bundle).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
            for file in files
        },
    }
    index = bundle / "Crystal.json"
    index.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")
    files.append(index)
    with ZipFile(archive, "w") as output:
        for file in files:
            name = file.relative_to(bundle).as_posix()
            output.writestr(ZipInfo(f"Crystal/{name}"), file.read_bytes(), ZIP_DEFLATED)
        for name in INSTALLER:
            output.writestr(ZipInfo(f"Crystal/{name}"), (LOOSE / name).read_bytes(), ZIP_DEFLATED)
    with ZipFile(archive) as check:
        if check.testzip() or len(check.namelist()) != len(files) + len(INSTALLER):
            raise ValueError("Invalid Crystal archive")
    return files


def build():
    if ROLES != list(CURSORS):
        raise ValueError("Windows scheme order differs from the cursor definitions")
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        stage = Path(directory)
        bundle = stage / "Crystal"
        bundle.mkdir()
        with ProcessPoolExecutor(max_workers=len(GEMS)) as workers:
            jobs = [workers.submit(export_color, bundle, color) for color in GEMS]
            for job in jobs:
                job.result()
        archive = stage / ARCHIVE.name
        for file in package(bundle, archive):
            target = LOOSE / file.relative_to(bundle)
            target.parent.mkdir(parents=True, exist_ok=True)
            file.replace(target)
        ARCHIVE.parent.mkdir(exist_ok=True)
        archive.replace(ARCHIVE)
        print(ARCHIVE)


if __name__ == "__main__":
    build()
