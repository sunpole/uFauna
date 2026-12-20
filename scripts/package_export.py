#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Упаковка комплекта поставки dist/uFauna-v2.1.0.zip из export/ + assets/audio/ + assets/cards/.

Старые архивы (animal-cards-audio-text-v1.zip, uFauna-v2.0.0.zip) не перезаписываются.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORT = ROOT / "export"
DIST = ROOT / "dist"
ZIP_PATH = DIST / "uFauna-v2.1.0.zip"
TOP = "uFauna-2.1.0"


def main() -> int:
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        src = ROOT / name
        if src.exists():
            (EXPORT / name).write_bytes(src.read_bytes())
    DIST.mkdir(exist_ok=True)
    files: list[tuple[Path, str]] = []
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

    cards_root = ROOT / "assets" / "cards"
    for p in sorted(cards_root.glob("*.svg")):
        files.append((p, f"{TOP}/assets/cards/{p.name}"))
    preview = cards_root / "preview.html"
    if preview.exists():
        files.append((preview, f"{TOP}/assets/cards/{preview.name}"))

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for src, arc in files:
            z.write(src, arc)
    with zipfile.ZipFile(ZIP_PATH) as z:
        bad = z.testzip()
        names = z.namelist()
    svg_count = sum(1 for n in names if n.startswith(f"{TOP}/assets/cards/") and n.endswith(".svg"))
    mp3_count = sum(1 for n in names if n.endswith(".mp3"))
    if bad is not None or svg_count != 408 or mp3_count != 544 + 816 + 7:
        print(f"ZIP CHECK FAILED: bad={bad}, svg={svg_count}, mp3={mp3_count}")
        return 1
    print(
        f"ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1024 / 1024:.2f} MB), "
        f"entries={len(names)}, svg={svg_count}, mp3={mp3_count}, bad={bad}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
