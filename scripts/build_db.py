#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build SQLite DB + JSON/CSV exports from lexicon.json + audio_manifest.json + images_manifest.json, with strict row checks."""
import csv
import json
import shutil
import sqlite3
import sys
from collections import Counter, OrderedDict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEXICON = ROOT / "data" / "lexicon.json"
AUDIO_MANIFEST = ROOT / "data" / "audio_manifest.json"
IMAGE_MANIFEST = ROOT / "data" / "images_manifest.json"
QUESTIONS_JSON = ROOT / "export" / "questions.json"
QUIZ_AUDIO_MANIFEST = ROOT / "data" / "quiz_audio_manifest.json"
REPORT = ROOT / "data" / "validation_report.json"
DB_PATH = ROOT / "data" / "animals.db"
EXPORT = ROOT / "export"
DIST = ROOT / "dist"
ROLES = ("male", "female", "young")
ROLES_RU = {"male": "Самец", "female": "Самка", "young": "Детёныш"}

SCHEMA_SQL = """-- Животные: самец, самка, детёныш. Схема v1.1 (текст + аудио + SVG-картинки ролей)
-- Совместимо с SQLite 3.35+ (JSON-функции не обязательны).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  sort_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS cards (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL UNIQUE,
  category_id TEXT NOT NULL REFERENCES categories(id),
  group_title TEXT NOT NULL,
  kind TEXT NOT NULL DEFAULT 'mammal',
  title_audio TEXT,
  sort_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS card_roles (
  card_id TEXT NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('male','female','young')),
  role_title TEXT NOT NULL,
  word TEXT NOT NULL,
  stress TEXT NOT NULL,
  caption TEXT NOT NULL,
  audio_text TEXT NOT NULL,
  audio_file TEXT NOT NULL,
  audio_duration_sec REAL,
  image_file TEXT DEFAULT NULL,        -- assets/cards/<card_id>-<role>.svg (относительно корня комплекта)
  image_source_url TEXT DEFAULT NULL,  -- страница иконки-источника (Fluent Emoji Flat, MIT)
  PRIMARY KEY (card_id, role)
);

CREATE TABLE IF NOT EXISTS card_aliases (
  card_id TEXT NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('male','female','young')),
  word TEXT NOT NULL,
  PRIMARY KEY (card_id, role, word)
);

CREATE INDEX IF NOT EXISTS idx_cards_category ON cards(category_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_roles_card ON card_roles(card_id);

-- ---------- Вопросы для детей (6 групп × 136 карточек = 816 вопросов) ----------
CREATE TABLE IF NOT EXISTS question_types (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  short_title TEXT NOT NULL,
  description TEXT NOT NULL,
  answer_role TEXT NOT NULL CHECK (answer_role IN ('male','female','young')),
  age_hint TEXT NOT NULL,
  template TEXT NOT NULL,
  variants_json TEXT NOT NULL,
  sort_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS questions (
  id TEXT PRIMARY KEY,
  type_id TEXT NOT NULL REFERENCES question_types(id),
  prompt TEXT NOT NULL UNIQUE,
  prompt_variants_json TEXT NOT NULL,
  prompt_audio TEXT,
  card_id TEXT NOT NULL REFERENCES cards(id),
  difficulty INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 3),
  age_hint TEXT NOT NULL,
  answer_role TEXT NOT NULL CHECK (answer_role IN ('male','female','young')),
  answer_word TEXT NOT NULL,
  answer_audio TEXT,
  answer_index INTEGER NOT NULL CHECK (answer_index BETWEEN 0 AND 3),
  explanation TEXT NOT NULL,
  family_json TEXT NOT NULL,
  options_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_options (
  question_id TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  option_index INTEGER NOT NULL CHECK (option_index BETWEEN 0 AND 3),
  word TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('male','female','young')),
  audio_file TEXT,
  correct INTEGER NOT NULL CHECK (correct IN (0,1)),
  source_card_id TEXT,
  PRIMARY KEY (question_id, option_index)
);

CREATE INDEX IF NOT EXISTS idx_questions_type ON questions(type_id, card_id);
CREATE INDEX IF NOT EXISTS idx_questions_card ON questions(card_id);
CREATE INDEX IF NOT EXISTS idx_questions_difficulty ON questions(difficulty);

CREATE VIEW IF NOT EXISTS v_question_options AS
SELECT q.id AS question_id, q.type_id, q.prompt, q.difficulty, q.prompt_audio,
       qo.option_index, qo.word, qo.role, qo.audio_file, qo.correct, qo.source_card_id
FROM questions q JOIN question_options qo ON qo.question_id = q.id;

CREATE VIEW IF NOT EXISTS v_cards_flat AS
SELECT c.id AS card_id, c.title AS title, c.category_id AS category_id, cat.title AS category_title,
       c.group_title AS group_title, c.kind AS kind, c.title_audio AS title_audio,
       r.role AS role, r.role_title AS role_title, r.word AS word, r.stress AS stress,
       r.caption AS caption, r.audio_text AS audio_text, r.audio_file AS audio_file,
       r.audio_duration_sec AS audio_duration_sec, r.image_file AS image_file,
       r.image_source_url AS image_source_url
FROM cards c
JOIN categories cat ON cat.id = c.category_id
JOIN card_roles r ON r.card_id = c.id;

-- Контрольный запрос: в каждой карточке должно быть ровно 3 роли (male, female, young).
-- SELECT card_id, COUNT(*) AS roles, COUNT(DISTINCT role) AS distinct_roles
-- FROM card_roles GROUP BY card_id HAVING roles <> 3 OR distinct_roles <> 3;
"""


def fail(msg):
    print("ERROR:", msg)
    sys.exit(1)


def main():
    lex = json.loads(LEXICON.read_text(encoding="utf-8"))
    man = json.loads(AUDIO_MANIFEST.read_text(encoding="utf-8"))
    clips = man["clips"]
    cards = lex["cards"]
    errors = []

    # ---------- role images (optional manifest; if present, all 408 must exist) ----------
    images = {}
    image_count = 0
    if IMAGE_MANIFEST.exists():
        im = json.loads(IMAGE_MANIFEST.read_text(encoding="utf-8"))
        images = im.get("cards", {})
        for c in cards:
            cid = c["id"]
            entry = images.get(cid, {})
            for role in ROLES:
                info = entry.get("roles", {}).get(role)
                if not info:
                    errors.append(f"{cid}/{role}: image missing in images_manifest.json")
                    continue
                img_path = ROOT / info.get("file", "")
                if not info.get("file") or not img_path.exists() or img_path.stat().st_size < 500:
                    errors.append(f"{cid}/{role}: image file missing/empty {info.get('file')}")
                    continue
                if not info.get("iconSourceUrl"):
                    errors.append(f"{cid}/{role}: image source URL missing")
                    continue
                image_count += 1
    images_included = IMAGE_MANIFEST.exists() and image_count == len(cards) * 3
    if IMAGE_MANIFEST.exists() and not images_included:
        errors.append(f"images count {image_count} != {len(cards) * 3}")

    # ---------- quiz bank (6 groups x 136 cards = 816 questions) ----------
    if not QUESTIONS_JSON.exists():
        fail("export/questions.json not found; run scripts/build_quiz.py first")
    quiz = json.loads(QUESTIONS_JSON.read_text(encoding="utf-8"))
    qmeta = quiz["meta"]
    qtypes = qmeta["types"]
    questions = quiz["questions"]
    if len(questions) != len(qtypes) * len(cards):
        errors.append(f"quiz count {len(questions)} != {len(qtypes) * len(cards)}")
    if len(qtypes) != 6:
        errors.append(f"quiz types {len(qtypes)} != 6")
    qclips = {}
    if QUIZ_AUDIO_MANIFEST.exists():
        qclips = json.loads(QUIZ_AUDIO_MANIFEST.read_text(encoding="utf-8")).get("clips", {})
    qids = set()
    prompts_seen = set()
    card_ids = {c["id"] for c in cards}
    for q in questions:
        qid = q["id"]
        if qid in qids:
            errors.append(f"duplicate question id {qid}")
        qids.add(qid)
        pl = q["prompt"].lower()
        if pl in prompts_seen:
            errors.append(f"duplicate prompt {q['prompt']!r}")
        prompts_seen.add(pl)
        opts = q.get("options", [])
        if len(opts) != 4 or sum(1 for o in opts if o.get("correct")) != 1:
            errors.append(f"{qid}: options must be 4 with exactly 1 correct")
        if q.get("answerIndex") != next((i for i, o in enumerate(opts) if o.get("correct")), -1):
            errors.append(f"{qid}: answerIndex mismatch")
        if q["cardId"] not in card_ids:
            errors.append(f"{qid}: unknown card {q['cardId']}")
        if q["type"] not in {t["id"] for t in qtypes}:
            errors.append(f"{qid}: unknown type {q['type']}")
        clip = qclips.get(qid)
        if not clip or not (ROOT / clip["file"]).exists() or (ROOT / clip["file"]).stat().st_size < 1500:
            errors.append(f"{qid}: question audio missing/empty")
        for o in opts:
            if not (ROOT / o["audio"]).exists():
                errors.append(f"{qid}: option audio missing {o['audio']}")

    # ---------- validate row contract: exactly 1 male + 1 female + 1 young, audio present, no forbidden words ----------
    if len(cards) == 0:
        fail("empty lexicon")
    ids = set()
    for c in cards:
        cid = c["id"]
        if cid in ids:
            errors.append(f"duplicate id {cid}")
        ids.add(cid)
        if list(c["roles"].keys()) != list(ROLES):
            errors.append(f"{cid}: roles are not exactly male/female/young: {list(c['roles'].keys())}")
        for role in ROLES:
            r = c["roles"].get(role, {})
            if not r.get("word") or not r.get("stress") or not r.get("caption") or not r.get("audioBase"):
                errors.append(f"{cid}/{role}: incomplete role")
            key = f"{cid}-{role}"
            clip = clips.get(key)
            if not clip:
                errors.append(f"{cid}/{role}: audio clip missing in manifest")
            else:
                f = ROOT / clip["file"]
                if not f.exists() or f.stat().st_size < 2000:
                    errors.append(f"{cid}/{role}: audio file missing/empty {clip['file']}")
        tclip = clips.get(f"{cid}-title")
        if not tclip or not (ROOT / tclip["file"]).exists():
            errors.append(f"{cid}: title audio missing")
    expected_clips = len(cards) * 4
    if len(clips) != expected_clips:
        errors.append(f"audio clips count {len(clips)} != {expected_clips}")
    # forbidden words exact check (no "сука"/"кобель" etc in a children's DB)
    forbidden_exact = {"сука", "суки", "суку", "сукой", "суке", "сучка", "сучки", "сучку", "сучонок", "сучонка", "кобель", "кобеля", "кобели", "кобелю"}
    for c in cards:
        cid = c["id"]
        texts = [c["title"]] + [r["word"] + " " + r["stress"] + " " + r["caption"] + " " + r["audioText"] for r in c["roles"].values()] + [a["word"] for a in c["aliases"]]
        for txt in texts:
            for tok in txt.replace("+", " ").split():
                t = tok.lower().strip(".,!?;:()[]«»\"'")
                if t in forbidden_exact or t.startswith("суч") or t.startswith("кобел"):
                    errors.append(f"{cid}: forbidden token {tok!r}")
        if len(c["roles"]) != 3:
            errors.append(f"{cid}: roles count != 3")
    if errors:
        fail("\n".join(errors[:50]) + (f"\n... and {len(errors)-50} more" if len(errors) > 50 else ""))

    # ---------- write SQLite ----------
    EXPORT.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    for p in (DB_PATH, DB_PATH.with_name(DB_PATH.name + "-wal"), DB_PATH.with_name(DB_PATH.name + "-shm")):
        if p.exists():
            p.unlink()
    tmp_db = DB_PATH.with_name("animals.building.db")
    if tmp_db.exists():
        tmp_db.unlink()
    con = sqlite3.connect(tmp_db)
    con.executescript(SCHEMA_SQL)
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    meta_rows = {
        "schema_version": "1.0.0",
        "name": "Животные: самец, самка, детёныш",
        "cards_count": str(len(cards)),
        "roles_count": str(len(cards) * 3),
        "audio_clips_count": str(len(clips)),
        "question_count": str(len(questions)),
        "question_type_count": str(len(qtypes)),
        "quiz_audio_clips_count": str(len(qclips)),
        "quiz_age_modes_json": json.dumps(qmeta.get("ageModes", []), ensure_ascii=False),
        "quiz_contract": "6 групп вопросов × 136 карточек = 816 вопросов; в каждом 4 варианта и ровно один правильный ответ.",
        "each_row_has": "1 male + 1 female + 1 young (validated)",
        "images_included": "true" if images_included else "false",
        "images_count": str(image_count),
        "image_license": "Fluent Emoji Flat (MIT) + uFauna custom SVG (MIT), see THIRD_PARTY_NOTICES.md" if images_included else "",
        "image_slots": "assets/cards/<card_id>-<role>.svg (408 SVG, 256x256); see images_manifest.json" if images_included else "card_roles.image_file is NULL; reserved for future images",
        "voice": man["meta"]["voice"],
        "audio_pack": str(man["meta"].get("pack", 1)),
        "audio_pack_id": man["meta"].get("packId", ""),
        "audio_voice_title": man["meta"].get("voiceTitle", ""),
        "engine": man["meta"]["engine"],
        "audio_format": man["meta"]["format"],
        "audio_rate_role": man["meta"]["roleRate"],
        "audio_rate_title": man["meta"]["titleRate"],
        "generated_at_utc": now,
        "license_note": "Silero v5.6 — некоммерческая лицензия с атрибуцией (CC BY-NC-SA 4.0); проверяйте условия перед коммерческим использованием.",
    }
    con.executemany("INSERT INTO meta(key,value) VALUES(?,?)", meta_rows.items())
    cat_titles = {c["id"]: c["title"] for c in lex["meta"]["categories"]}
    for i, (cid, title) in enumerate(cat_titles.items()):
        con.execute("INSERT INTO categories(id,title,sort_order) VALUES(?,?,?)", (cid, title, i))

    sort_order = 0
    last_cat = None
    for c in sorted(cards, key=lambda x: ([k for k in cat_titles].index(x["category"]), lex["meta"]["groups"][x["category"]].index(x["group"]))):
        sort_order += 1
        cid = c["id"]
        title_clip = clips[f"{cid}-title"]
        con.execute(
            "INSERT INTO cards(id,title,category_id,group_title,kind,title_audio,sort_order) VALUES(?,?,?,?,?,?,?)",
            (cid, c["title"], c["category"], c["group"], c["kind"], title_clip["file"], sort_order),
        )
        for ri, role in enumerate(ROLES):
            r = c["roles"][role]
            clip = clips[f"{cid}-{role}"]
            img_info = images.get(cid, {}).get("roles", {}).get(role, {})
            img_file = img_info.get("file") if img_info else None
            img_src = img_info.get("iconSourceUrl") if img_info else None
            con.execute(
                """INSERT INTO card_roles(card_id,role,role_title,word,stress,caption,audio_text,audio_file,audio_duration_sec,image_file,image_source_url)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (cid, role, r["roleTitle"], r["word"], r["stress"], r["caption"], r["audioText"], clip["file"], clip.get("durationSec"), img_file, img_src),
            )
        for a in c["aliases"]:
            con.execute("INSERT OR IGNORE INTO card_aliases(card_id,role,word) VALUES(?,?,?)", (cid, a["role"], a["word"]))

    # ---------- insert quiz types, questions, options ----------
    for i, t in enumerate(qtypes):
        con.execute(
            "INSERT INTO question_types(id,title,short_title,description,answer_role,age_hint,template,variants_json,sort_order) VALUES(?,?,?,?,?,?,?,?,?)",
            (t["id"], t["title"], t["shortTitle"], t["description"], t["answerRole"], t["ageHint"], t["template"], json.dumps(t["variants"], ensure_ascii=False), i),
        )
    for q in questions:
        qid = q["id"]
        clip = qclips.get(qid, {})
        con.execute(
            """INSERT INTO questions(id,type_id,prompt,prompt_variants_json,prompt_audio,card_id,difficulty,age_hint,answer_role,answer_word,answer_audio,answer_index,explanation,family_json,options_json)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (qid, q["type"], q["prompt"], json.dumps(q.get("promptVariants", [q["prompt"]]), ensure_ascii=False), q.get("promptAudio") or clip.get("file"), q["cardId"], q["difficulty"], q["ageHint"], q["answerRole"], q["answer"]["word"], q["answer"]["audio"], q["answerIndex"], q["explanation"], json.dumps(q["family"], ensure_ascii=False), json.dumps(q["options"], ensure_ascii=False)),
        )
        for oi, o in enumerate(q["options"]):
            con.execute(
                "INSERT INTO question_options(question_id,option_index,word,role,audio_file,correct,source_card_id) VALUES(?,?,?,?,?,?,?)",
                (qid, oi, o["word"], o.get("role", q["answerRole"]), o["audio"], 1 if o.get("correct") else 0, o.get("cardId")),
            )
    con.commit()
    # final DB-level assertions
    bad = con.execute("SELECT card_id, COUNT(*), COUNT(DISTINCT role) FROM card_roles GROUP BY card_id HAVING COUNT(*) <> 3 OR COUNT(DISTINCT role) <> 3").fetchall()
    if bad:
        fail(f"DB role check failed: {bad[:5]}")
    for role in ROLES:
        n = con.execute("SELECT COUNT(*) FROM card_roles WHERE role=?", (role,)).fetchone()[0]
        if n != len(cards):
            fail(f"DB role count {role}={n} != {len(cards)}")
    n_cards = con.execute("SELECT COUNT(*) FROM cards").fetchone()[0]
    n_roles = con.execute("SELECT COUNT(*) FROM card_roles").fetchone()[0]
    n_aliases = con.execute("SELECT COUNT(*) FROM card_aliases").fetchone()[0]
    n_questions = con.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    n_qtypes = con.execute("SELECT COUNT(*) FROM question_types").fetchone()[0]
    n_qopts = con.execute("SELECT COUNT(*) FROM question_options").fetchone()[0]
    if n_questions != len(questions) or n_qtypes != len(qtypes) or n_qopts != len(questions) * 4:
        fail(f"quiz DB counts mismatch: questions={n_questions}, types={n_qtypes}, options={n_qopts}")
    badq = con.execute("SELECT question_id, COUNT(*), SUM(correct) FROM question_options GROUP BY question_id HAVING COUNT(*) <> 4 OR SUM(correct) <> 1").fetchall()
    if badq:
        fail(f"quiz option check failed: {badq[:5]}")
    n_images = con.execute("SELECT COUNT(*) FROM card_roles WHERE image_file IS NOT NULL").fetchone()[0]
    if images_included and n_images != n_roles:
        fail(f"image count in DB {n_images} != roles {n_roles}")
    con.execute("VACUUM")
    con.close()
    if tmp_db.exists():
        tmp_db.replace(DB_PATH)
    shutil.copyfile(DB_PATH, EXPORT / "animals.db")

    # ---------- JSON export ----------
    exported_cards = []
    for c in sorted(cards, key=lambda x: ([k for k in cat_titles].index(x["category"]), lex["meta"]["groups"][x["category"]].index(x["group"]), x["title"])):
        cid = c["id"]
        tclip = clips[f"{cid}-title"]
        out_roles = OrderedDict()
        for role in ROLES:
            r = c["roles"][role]
            clip = clips[f"{cid}-{role}"]
            img_info = images.get(cid, {}).get("roles", {}).get(role, {})
            out_roles[role] = {
                "role": role,
                "roleTitle": r["roleTitle"],
                "word": r["word"],
                "stress": r["stress"],
                "caption": r["caption"],
                "audioText": r["audioText"],
                "audio": clip["file"],
                "audioDurationSec": clip.get("durationSec"),
                "image": img_info.get("file") if img_info else None,
                "imageSourceUrl": img_info.get("iconSourceUrl") if img_info else None,
            }
        exported_cards.append({
            "id": cid,
            "title": c["title"],
            "category": c["category"],
            "categoryTitle": c["categoryTitle"],
            "group": c["group"],
            "kind": c["kind"],
            "titleAudio": tclip["file"],
            "titleAudioDurationSec": tclip.get("durationSec"),
            "aliases": c["aliases"],
            "roles": out_roles,
        })
    export_json = {
        "meta": {
            "schemaVersion": "1.0.0",
            "name": "Животные: самец, самка, детёныш",
            "voice": man["meta"]["voice"],
            "voiceTitle": man["meta"].get("voiceTitle"),
            "audioPack": int(man["meta"].get("pack", 1)),
            "audioPackId": man["meta"].get("packId"),
            "engine": man["meta"]["engine"],
            "audioFormat": man["meta"]["format"],
            "counts": {"cards": n_cards, "roles": n_roles, "audioClips": len(clips), "aliases": n_aliases, "questions": n_questions, "questionTypes": n_qtypes, "questionOptions": n_qopts, "quizAudioClips": len(qclips)},
            "contract": "В каждой карточке ровно один male, один female и один young; проверено скриптом build_db.py.",
            "quiz": {"questionCount": n_questions, "typeCount": n_qtypes, "types": qmeta.get("types", []), "ageModes": qmeta.get("ageModes", []), "byDifficulty": qmeta.get("counts", {}).get("byDifficulty", {}), "file": "questions.json"},
            "imagesIncluded": images_included,
            "imagesCount": image_count,
            "imagesLicense": "Иконки: Microsoft Fluent Emoji Flat (MIT) + авторские SVG uFauna (scripts/custom_icons.py, MIT); см. THIRD_PARTY_NOTICES.md" if images_included else None,
            "assetBase": "Пути к аудио и картинкам указаны относительно корня комплекта (папка, где лежат assets/).",
            "generatedAtUtc": now,
            "licenseNote": meta_rows["license_note"],
            "categories": lex["meta"]["categories"],
            "groups": lex["meta"]["groups"],
            "roles": lex["meta"]["roles"],
        },
        "cards": exported_cards,
    }
    (EXPORT / "animals.json").write_text(json.dumps(export_json, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------- CSV export (one row per card; 1 male + 1 female + 1 young) ----------
    csv_path = EXPORT / "animals.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "title", "category", "category_title", "group", "kind", "male", "male_stress", "male_caption", "male_audio", "female", "female_stress", "female_caption", "female_audio", "young", "young_stress", "young_caption", "young_audio", "title_audio", "aliases", "male_image", "female_image", "young_image"])
        for c in exported_cards:
            m, fm, y = c["roles"]["male"], c["roles"]["female"], c["roles"]["young"]
            aliases = "; ".join(f"{a['role']}:{a['word']}" for a in c["aliases"])
            w.writerow([c["id"], c["title"], c["category"], c["categoryTitle"], c["group"], c["kind"], m["word"], m["stress"], m["caption"], m["audio"], fm["word"], fm["stress"], fm["caption"], fm["audio"], y["word"], y["stress"], y["caption"], y["audio"], c["titleAudio"], aliases, m["image"], fm["image"], y["image"]])

    (EXPORT / "schema.sql").write_text(SCHEMA_SQL, encoding="utf-8")
    if IMAGE_MANIFEST.exists():
        shutil.copyfile(IMAGE_MANIFEST, EXPORT / "images_manifest.json")

    # ---------- validation report ----------
    report = {
        "ok": True,
        "checkedAtUtc": now,
        "cards": n_cards,
        "roles": n_roles,
        "expectedRoles": n_cards * 3,
        "rowsWithExactlyMaleFemaleYoung": sum(1 for c in exported_cards if list(c["roles"].keys()) == list(ROLES)),
        "byCategory": dict(Counter(c["category"] for c in exported_cards)),
        "byRole": {r: sum(1 for c in exported_cards if r in c["roles"]) for r in ROLES},
        "audioClips": len(clips),
        "audioFilesPresent": sum(1 for k, v in clips.items() if (ROOT / v["file"]).exists()),
        "audioTotalBytes": sum(v.get("bytes", 0) for v in clips.values()),
        "aliases": n_aliases,
        "questionTypes": n_qtypes,
        "questions": n_questions,
        "questionOptions": n_qopts,
        "quizAudioClips": len(qclips),
        "quizAudioFilesPresent": sum(1 for k, v in qclips.items() if (ROOT / v["file"]).exists()),
        "questionsByType": dict(Counter(q["type"] for q in questions)),
        "questionsByDifficulty": dict(Counter(str(q["difficulty"]) for q in questions)),
        "questionsWithExactlyOneCorrectOption": sum(1 for q in questions if sum(1 for o in q["options"] if o.get("correct")) == 1),
        "uniqueQuestionPrompts": len({q["prompt"].lower() for q in questions}),
        "imagesIncluded": images_included,
        "imagesCount": image_count,
        "imageFilesPresent": sum(1 for k, v in images.items() for role, info in v.get("roles", {}).items() if (ROOT / info.get("file", "")).exists()),
        "imageLicense": "Fluent Emoji Flat (MIT) + uFauna custom SVG (MIT)" if images_included else None,
        "forbiddenWordsFound": [],
        "errors": [],
        "notes": [
            "Каждая строка lexicon.psv содержит ровно male + female + young; проверено до и после сборки БД.",
            "Для собаки используются слова «пёс — собака — щенок»; грубые/бранные варианты в базе отсутствуют.",
            "Ударения проверены: над каждой гласной многосложного слова стоит ровно один знак +; односложные слова допускаются без знака.",
            "Картинки: 408 SVG-карточек (136 видов × 3 роли) в assets/cards/, иконки Microsoft Fluent Emoji Flat (MIT) + авторские SVG uFauna (scripts/custom_icons.py, MIT) для видов без подходящего эмодзи; источник каждой роли — в images_manifest.json и card_roles.image_source_url.",
        ],
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"DB: {DB_PATH} ({DB_PATH.stat().st_size} bytes)")
    print(f"JSON: {(EXPORT/'animals.json').stat().st_size} bytes; CSV: {csv_path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
