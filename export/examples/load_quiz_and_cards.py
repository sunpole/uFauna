#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Пример интеграции: карточки + 816 вопросов квиза из SQLite (Python, только стандартная библиотека)."""
import json
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ASSET_BASE = BASE if (BASE / "assets" / "audio").exists() else BASE.parent
AUDIO_BASE = ASSET_BASE
DB = BASE / "animals.db"


def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def load_cards(con):
    cards = {}
    for r in con.execute("""
        SELECT c.id, c.title, c.category_id, cat.title AS category_title, c.group_title, c.kind, c.title_audio,
               r.role, r.role_title, r.word, r.stress, r.caption, r.audio_text, r.audio_file,
               r.image_file, r.image_source_url
        FROM cards c
        JOIN categories cat ON cat.id = c.category_id
        JOIN card_roles r ON r.card_id = c.id
        ORDER BY c.sort_order, CASE r.role WHEN 'male' THEN 1 WHEN 'female' THEN 2 ELSE 3 END
    """):
        c = cards.setdefault(r["id"], {
            "id": r["id"], "title": r["title"], "category": r["category_id"],
            "categoryTitle": r["category_title"], "group": r["group_title"], "kind": r["kind"],
            "titleAudio": r["title_audio"], "roles": {},
        })
        c["roles"][r["role"]] = {
            "role": r["role"], "roleTitle": r["role_title"], "word": r["word"], "stress": r["stress"],
            "caption": r["caption"], "audio": r["audio_file"],
            "image": r["image_file"], "imageSourceUrl": r["image_source_url"],
        }
    return list(cards.values())


def load_quiz(con):
    types = [dict(r) for r in con.execute("SELECT id, title, short_title, description, answer_role, age_hint FROM question_types ORDER BY sort_order")]
    type_by_id = {t["id"]: t for t in types}
    opts = {}
    for r in con.execute("SELECT question_id, option_index, word, role, audio_file, correct FROM question_options ORDER BY question_id, option_index"):
        opts.setdefault(r["question_id"], []).append({
            "word": r["word"], "role": r["role"], "audio": r["audio_file"], "correct": bool(r["correct"]),
        })
    questions = []
    for r in con.execute("SELECT id, type_id, prompt, prompt_audio, card_id, difficulty, age_hint, answer_role, answer_word, answer_audio, answer_index, explanation FROM questions ORDER BY type_id, card_id"):
        t = type_by_id.get(r["type_id"], {})
        questions.append({
            "id": r["id"], "type": r["type_id"], "typeTitle": t.get("title", ""), "typeShortTitle": t.get("short_title", ""),
            "prompt": r["prompt"], "promptAudio": r["prompt_audio"], "cardId": r["card_id"],
            "difficulty": r["difficulty"], "ageHint": r["age_hint"], "answerRole": r["answer_role"],
            "answer": {"word": r["answer_word"], "audio": r["answer_audio"]},
            "options": opts.get(r["id"], []), "answerIndex": r["answer_index"], "explanation": r["explanation"],
        })
    return {"types": types, "questions": questions}


def main():
    con = connect()
    cards = load_cards(con)
    quiz = load_quiz(con)
    con.close()

    assert len(cards) == 136, len(cards)
    assert all(set(c["roles"]) == {"male", "female", "young"} for c in cards)
    for c in cards:
        for role in ("male", "female", "young"):
            r = c["roles"][role]
            assert (AUDIO_BASE / r["audio"]).exists(), r["audio"]
            assert r["image"] and (ASSET_BASE / r["image"]).exists(), r["image"]
    assert len(quiz["types"]) == 6 and len(quiz["questions"]) == 816
    for q in quiz["questions"]:
        assert len(q["options"]) == 4 and sum(o["correct"] for o in q["options"]) == 1
        assert (AUDIO_BASE / q["promptAudio"]).exists(), q["promptAudio"]
        assert q["options"][q["answerIndex"]]["correct"] is True

    print(f"OK: {len(cards)} карточек, {len(quiz['questions'])} вопросов, 6 групп, все аудио на месте")
    lev = next(c for c in cards if c["id"] == "lev")
    print("Карточка:", lev["title"], "|", " · ".join(lev["roles"][r]["caption"] for r in ("male", "female", "young")))
    q = next(x for x in quiz["questions"] if x["id"] == "mom_of_young--korova")
    print("Вопрос:", q["prompt"], "| варианты:", ", ".join(o["word"] for o in q["options"]), "| ответ:", q["answer"]["word"])
    if "--json" in sys.argv:
        print(json.dumps({"cards": cards, "quiz": quiz}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
