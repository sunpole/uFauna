#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собрать переносимый архив dist/uFauna-v2.0.0.zip из export/ + assets/audio/.
Скрипт не удаляет файлы; перезаписывает только собственный архив.
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORT = ROOT / "export"
DIST = ROOT / "dist"
ZIP_PATH = DIST / "uFauna-v2.0.0.zip"
TOP = "uFauna-2.0.0"


def main() -> int:
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        src = ROOT / name
        if src.exists():
            (EXPORT / name).write_bytes(src.read_bytes())
    DIST.mkdir(exist_ok=True)
    files = []
    for p in sorted(EXPORT.rglob("*")):
        if p.is_file():
            files.append((p, f"{TOP}/{p.relative_to(EXPORT).as_posix()}"))
    audio_root = ROOT / "assets" / "audio"
    for p in sorted(audio_root.glob("*.mp3")):
        files.append((p, f"{TOP}/assets/audio/{p.name}"))
    for sub in ("quiz", "feedback"):
        d = audio_root / sub
        if d.exists():
            for p in sorted(d.glob("*.mp3")):
                files.append((p, f"{TOP}/assets/audio/{sub}/{p.name}"))
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for src, arc in files:
            z.write(src, arc)
    with zipfile.ZipFile(ZIP_PATH) as z:
        bad = z.testzip()
        names = z.namelist()
    print(f"ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1024 / 1024:.2f} MB), entries={len(names)}, bad={bad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
