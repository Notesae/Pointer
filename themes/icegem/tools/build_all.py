"""Rebuild all IceGem variants and validate the generated CUR/ANI files."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--text-only", action="store_true", help="只重建文本状态动画")
parser.add_argument("--working-only", action="store_true", help="只重建后台运行动画")
parser.add_argument("--unavailable-only", action="store_true", help="只重建不可用状态动画")
args = parser.parse_args()
if sum((args.text_only, args.working_only, args.unavailable_only)) > 1:
    parser.error("专项构建选项不能同时使用")


def build_variant(name):
    folder = ROOT / "variants" / name
    print(f"Building {name}", flush=True)
    for script in ("build.py", "validate.py"):
        command = [sys.executable, str(folder / "tools" / script)]
        if script == "build.py" and args.text_only:
            command.append("--text-only")
        if script == "build.py" and args.working_only:
            command.append("--working-only")
        if script == "build.py" and args.unavailable_only:
            command.append("--unavailable-only")
        subprocess.run(command, check=True)
    metadata = json.loads((folder / "theme.json").read_text(encoding="utf-8"))
    validation_path = folder / "docs/validation.json"
    validation = json.loads(validation_path.read_text(encoding="utf-8"))
    if sys.platform == "win32":
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(folder / "tools/Validate-Windows.ps1"),
            ],
            stdout=subprocess.PIPE,
            check=True,
        )
        loads = sum(line.startswith(b"OK ") for line in result.stdout.splitlines())
        expected_loads = len(list((folder / "cursors/multi").glob("icegem-*"))) * 3
        if not loads or loads != expected_loads:
            raise RuntimeError(f"{name}: expected {expected_loads} native loads, got {loads}")
        validation["windows_runtime"] = f"PASS: LoadImage, multi CUR/ANI at 32/48/64 px ({loads} loads)"
        validation_path.write_text(json.dumps(validation, indent=2), encoding="utf-8", newline="\n")
    color_report = {
        "theme": name,
        "gemstone": metadata["gemstone"],
        "version": metadata["version"],
        "binary_checks": validation["result"],
    }
    (folder / "docs/color-validation.json").write_text(
        json.dumps(color_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    # 从本次生成物计算校验值，避免新造型仍被安装器中的旧版固定哈希拒绝。
    hashes = {
        path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((folder / "cursors").rglob("*"))
        if path.is_file()
    }
    (folder / "docs/sha256.json").write_text(
        json.dumps(hashes, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    expected = (
        "$linkExpected=@{\n"
        + "\n".join(
            "            '" + size + "'='" + hashes[f"cursors/{size}/icegem-link.cur"].upper() + "'"
            for size in ("32", "48", "64", "multi")
        )
        + "\n        }"
    )
    known = (
        "$known=@("
        + ",".join(
            "'" + hashes[f"cursors/{size}/icegem-link.{ext}"].upper() + "'"
            for size in ("32", "48", "64", "multi")
            for ext in ("cur", "ani")
        )
        + ")"
    )
    # 限定只替换一个已知哈希区块，模板变化时停止构建，防止悄悄漏更新。
    for filename, pattern, replacement in (
        ("Install-IceGem.ps1", r"\$linkExpected=@\{.*?\}", expected),
        ("Check-Link.ps1", r"\$known=@\(.*?\)", known),
    ):
        path = folder / filename
        updated, count = re.subn(
            pattern, lambda match, block=replacement: block, path.read_text(encoding="utf-8"), flags=re.DOTALL
        )
        if count != 1:
            raise RuntimeError(f"{filename}: expected exactly one hash block")
        path.write_text(updated, encoding="utf-8")


colors = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))["variants"]
with ThreadPoolExecutor(max_workers=len(colors)) as pool:
    list(pool.map(build_variant, colors))
