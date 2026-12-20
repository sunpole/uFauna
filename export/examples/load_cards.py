#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Пример чтения базы animal-cards из SQLite (Python, только стандартная библиотека)."""
import json
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent  # корень комплекта (рядом лежат animals.db и assets/)
ASSET_BASE = BASE if (BASE / "assets" / "audio").exists() else BASE.parent  # в проекте assets лежит в корне проекта
AUDIO_BASE = ASSET_BASE
DB = BASE / "animals.db"


def load_cards():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    cards = {}
    rows = con.execute("""
        SELECT c.id, c.title, c.category_id, cat.title AS category_title, c.group_title, c.kind,
               c.title_audio, r.role, r.role_title, r.word, r.stress, r.caption, r.audio_text,
               r.audio_file, r.audio_duration_sec, r.image_file, r.image_source_url
        FROM cards c
        JOIN categories cat ON cat.id = c.category_id
        JOIN card_roles r ON r.card_id = c.id
        ORDER BY c.sort_order, CASE r.role WHEN 'male' THEN 1 WHEN 'female' THEN 2 ELSE 3 END
    """).fetchall()
    for r in rows:
        c = cards.setdefault(r["id"], {
            "id": r["id"], "title": r["title"], "category": r["category_id"],
            "categoryTitle": r["category_title"], "group": r["group_title"], "kind": r["kind"],
            "titleAudio": r["title_audio"], "roles": {},
        })
        c["roles"][r["role"]] = {
            "role": r["role"], "roleTitle": r["role_title"], "word": r["word"], "stress": r["stress"],
            "caption": r["caption"], "audioText": r["audio_text"], "audio": r["audio_file"],
            "audioDurationSec": r["audio_duration_sec"], "image": r["image_file"],
            "imageSourceUrl": r["image_source_url"],
        }
    con.close()
    return list(cards.values())


def main():
    cards = load_cards()
    assert len(cards) == 136, len(cards)
    for c in cards:
        assert set(c["roles"]) == {"male", "female", "young"}, c["id"]
        for role in ("male", "female", "young"):
            r = c["roles"][role]
            assert (AUDIO_BASE / r["audio"]).exists(), r["audio"]
            assert r["image"] and (ASSET_BASE / r["image"]).exists(), r["image"]
    n_images = sum(1 for c in cards for r in c["roles"].values() if r["image"])
    print(f"OK: {len(cards)} карточек, {len(cards) * 3} ролей, все аудиофайлы и картинки ({n_images}) на месте")
    for cid in ("lev", "sobaka", "sova", "akula"):
        c = next(x for x in cards if x["id"] == cid)
        print(c["title"], "|", " · ".join(f'{c["roles"][r]["caption"]}' for r in ("male", "female", "young")))
    if len(sys.argv) > 1 and sys.argv[1] == "--json":
        print(json.dumps(cards, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
