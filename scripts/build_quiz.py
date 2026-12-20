#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the quiz bank (6 question groups x 136 cards = 816 questions) from lexicon.json.
Outputs: export/questions.json, export/questions.csv, export/quiz_templates.json, data/quiz_manifest.json.
Plain Russian forms only (no stress markers in prompts); answer options reuse the baked role audio.
"""
import csv
import json
import random
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEXICON = ROOT / "data" / "lexicon.json"
AUDIO_MANIFEST = ROOT / "data" / "audio_manifest.json"
EXPORT = ROOT / "export"
OUT_JSON = EXPORT / "questions.json"
OUT_CSV = EXPORT / "questions.csv"
OUT_TEMPLATES = EXPORT / "quiz_templates.json"
OUT_MANIFEST = ROOT / "data" / "quiz_manifest.json"

ROLE_TITLES = {"male": "Самец", "female": "Самка", "young": "Детёныш"}

# ---------- Russian genitive forms (plain text; used in question prompts) ----------
# Auto rules cover regular nouns; these are the checked exceptions / phrases.
GEN_OVERRIDES = {
    "альпака": "альпака",
    "белая медведица": "белой медведицы",
    "белый медведь": "белого медведя",
    "буйвол": "буйвола",
    "воробей": "воробья",
    "дятел": "дятла",
    "заяц": "зайца",
    "кенгуру": "кенгуру",
    "козёл": "козла",
    "лев": "льва",
    "орёл": "орла",
    "осёл": "осла",
    "пёс": "пса",
    "селезень": "селезня",
    "сокол": "сокола",
    "соловей": "соловья",
    "трутень": "трутня",
    "ёж": "ежа",
}

# For cards where a role word is too generic and would duplicate another card's question
# (e.g. «бык» is both cattle male and reindeer male — «Кто самка у быка?» must not have two answers).
ANCHOR_OVERRIDES = {
    "severnyy_olen:male": "северного оленя",
}

# Genitive of the young word in "Кто мама/папа у ...?" plus disambiguation for shared/generic young words.
# nom/gen are quiz forms (the card's primary young word stays unchanged in the database).
YOUNG_OVERRIDES = {
    "belyy_medved": {"nom": "белый медвежонок", "gen": "белого медвежонка"},
    "kaban": {"nom": "поросёнок кабана", "gen": "поросёнка кабана"},
    "kosulya": {"nom": "козлёнок косули", "gen": "козлёнка косули"},
    "zebra": {"nom": "жеребёнок зебры", "gen": "жеребёнка зебры"},
    "voron": {"nom": "птенец ворона", "gen": "птенца ворона"},
    "vorona": {"nom": "птенец вороны", "gen": "птенца вороны"},
    "som": {"nom": "малёк сома", "gen": "малька сома"},
    "morskoy_konyok": {"nom": "малёк морского конька", "gen": "малька морского конька"},
    "pchela": {"nom": "личинка пчелы", "gen": "личинки пчелы"},
    "krab": {"nom": "личинка краба", "gen": "личинки краба"},
    "rak": {"nom": "личинка рака", "gen": "личинки рака"},
    "krevetka": {"nom": "личинка креветки", "gen": "личинки креветки"},
    "omar": {"nom": "личинка омара", "gen": "личинки омара"},
    "meduza": {"nom": "личинка медузы", "gen": "личинки медузы"},
    "morskaya_zvezda": {"nom": "личинка морской звезды", "gen": "личинки морской звезды"},
    "triton": {"nom": "личинка тритона", "gen": "личинки тритона"},
    "lyagushka": {"nom": "головастик лягушки", "gen": "головастика лягушки"},
    "zhaba": {"nom": "головастик жабы", "gen": "головастика жабы"},
}

# Age/difficulty: 1 = «Малыш» (4–5 лет), 2 = «Знайка» (6–7 лет), 3 = «Эксперт» (8–10 лет).
EASY_IDS = [
    "korova", "loshad", "svinya", "ovtsa", "koza", "krolik", "osyol", "verblyud", "sobaka", "koshka",
    "volk", "lisa", "medved", "zayats", "yozh", "belka", "los", "olen", "lev", "tigr", "slon",
    "kurica", "utka", "gus", "indeyka", "golub", "oryol", "lebed", "morzh",
]
# Rare/less common animals that stay in the "Эксперт" set even if their three words are simple.
HARD_IDS = {"severnyy_olen", "pchela", "horyok", "sobol", "kunica", "vydra", "pesets", "enot", "krot", "surok", "suslik", "burunduk", "dikobraz", "teterev", "gluhar", "flamingo", "pelikan", "kalan"}
GENERIC_PREFIXES = ("самец ", "самка ", "детёныш ", "птенец ")
GENERIC_YOUNG = {"личинка", "малёк", "головастик"}

TYPES = [
    {
        "id": "mom_of_young", "shortTitle": "Кто мама?", "title": "Кто мама у детёныша?",
        "description": "Дан детёныш — нужно выбрать его маму (самку).",
        "answerRole": "female", "ageHint": "4–10 лет",
        "template": "Кто мама у {youngGen}?",
        "variants": ["Кто мама у {youngGen}?", "Как зовут маму {youngGen}?"],
        "example": {"prompt": "Кто мама у телёнка?", "answer": "корова"},
    },
    {
        "id": "dad_of_young", "shortTitle": "Кто папа?", "title": "Кто папа у детёныша?",
        "description": "Дан детёныш — нужно выбрать его папу (самца).",
        "answerRole": "male", "ageHint": "4–10 лет",
        "template": "Кто папа у {youngGen}?",
        "variants": ["Кто папа у {youngGen}?", "Как зовут папу {youngGen}?"],
        "example": {"prompt": "Кто папа у телёнка?", "answer": "бык"},
    },
    {
        "id": "young_of_female", "shortTitle": "Малыш у мамы", "title": "Как зовут детёныша самки?",
        "description": "Дана самка — нужно выбрать её детёныша.",
        "answerRole": "young", "ageHint": "4–10 лет",
        "template": "Как зовут детёныша {femaleAnchorGen}?",
        "variants": ["Как зовут детёныша {femaleAnchorGen}?", "Кто малыш у {femaleAnchorGen}?"],
        "example": {"prompt": "Как зовут детёныша коровы?", "answer": "телёнок"},
    },
    {
        "id": "young_of_male", "shortTitle": "Малыш у папы", "title": "Как зовут детёныша самца?",
        "description": "Дан самец — нужно выбрать его детёныша.",
        "answerRole": "young", "ageHint": "4–10 лет",
        "template": "Как зовут детёныша {maleAnchorGen}?",
        "variants": ["Как зовут детёныша {maleAnchorGen}?", "Кто малыш у {maleAnchorGen}?"],
        "example": {"prompt": "Как зовут детёныша быка?", "answer": "телёнок"},
    },
    {
        "id": "male_of_female", "shortTitle": "Самец для самки", "title": "Кто самец у самки?",
        "description": "Дана самка — нужно выбрать самца (папу).",
        "answerRole": "male", "ageHint": "5–10 лет",
        "template": "Кто самец у {femaleAnchorGen}?",
        "variants": ["Кто самец у {femaleAnchorGen}?", "Как называют самца {femaleAnchorGen}?"],
        "example": {"prompt": "Кто самец у коровы?", "answer": "бык"},
    },
    {
        "id": "female_of_male", "shortTitle": "Самка для самца", "title": "Кто самка у самца?",
        "description": "Дан самец — нужно выбрать самку (маму).",
        "answerRole": "female", "ageHint": "5–10 лет",
        "template": "Кто самка у {maleAnchorGen}?",
        "variants": ["Кто самка у {maleAnchorGen}?", "Как называют самку {maleAnchorGen}?"],
        "example": {"prompt": "Кто самка у быка?", "answer": "корова"},
    },
]


def auto_gen_single(word: str) -> str:
    if word.endswith(("а", "я")):
        if word.endswith("а"):
            return word[:-1] + ("и" if word[-2] in "гкхжчшщ" else "ы")
        return word[:-1] + "и"
    if word.endswith("ь"):
        return word[:-1] + "я"
    if word.endswith("й"):
        return word[:-1] + "я"
    if word.endswith("ец"):
        return word[:-2] + "ца"
    if word.endswith("ок"):
        return word[:-2] + "ка"
    if word.endswith("ёк"):
        return word[:-2] + "ька"
    if word.endswith("ол") and word not in {"сокол"}:
        return word[:-2] + "ла"
    if word.endswith("ел"):
        return word + "а"
    if word.endswith("ень"):
        return word[:-1] + "я"
    return word + "а"


def genitive_role(word: str) -> str:
    """Genitive of a standalone role word or the anchor part of a generic phrase."""
    if word.startswith(("самец ", "самка ")):
        return word.split(" ", 1)[1]   # already genitive (e.g. «самка жирафа» -> «жирафа»)
    if word in GEN_OVERRIDES:
        return GEN_OVERRIDES[word]
    return auto_gen_single(word)


def young_forms(card: dict) -> tuple[str, str]:
    cid = card["id"]
    if cid in YOUNG_OVERRIDES:
        o = YOUNG_OVERRIDES[cid]
        return o["nom"], o["gen"]
    word = card["roles"]["young"]["word"]
    if word.startswith("детёныш "):
        return word, "детёныша " + word.split(" ", 1)[1]
    if word.startswith("птенец "):
        return word, "птенца " + word.split(" ", 1)[1]
    if word in GENERIC_YOUNG:
        raise SystemExit(f"{cid}: generic young word {word!r} needs an override in YOUNG_OVERRIDES")
    if word.endswith("ок"):
        gen = word[:-2] + "ка"
    elif word.endswith("ик"):
        gen = word + "а"
    elif word.endswith("ыш"):
        gen = word + "а"
    elif word.endswith("чик"):
        gen = word + "а"
    elif word == "малёк":
        gen = "малька"
    else:
        gen = word + "а"
    return word, gen


def difficulty_of(card: dict) -> int:
    cid = card["id"]
    if cid in EASY_IDS:
        return 1
    if cid in HARD_IDS:
        return 3
    words = [card["roles"][r]["word"] for r in ("male", "female", "young")]
    markers = 0
    if words[0].startswith(("самец ", "самка ")):
        markers += 1
    if words[1].startswith(("самец ", "самка ")):
        markers += 1
    if words[2].startswith(("детёныш ", "птенец ")) or words[2] in GENERIC_YOUNG:
        markers += 1
    if " " in card["title"]:
        markers += 1
    if markers >= 2:
        return 3
    return 2


def main() -> int:
    lex = json.loads(LEXICON.read_text(encoding="utf-8"))
    clips = json.loads(AUDIO_MANIFEST.read_text(encoding="utf-8"))["clips"]
    cards = lex["cards"]
    cards_by_id = {c["id"]: c for c in cards}
    if len(cards) != 136:
        raise SystemExit(f"expected 136 cards, got {len(cards)}")

    # Validate forms / prepare per-card data
    meta_cards = {}
    for c in cards:
        cid = c["id"]
        m, f, y = c["roles"]["male"], c["roles"]["female"], c["roles"]["young"]
        y_nom, y_gen = young_forms(c)
        female_anchor_gen = ANCHOR_OVERRIDES.get(f"{cid}:female", genitive_role(f["word"]))
        male_anchor_gen = ANCHOR_OVERRIDES.get(f"{cid}:male", genitive_role(m["word"]))
        yclip = clips[f"{cid}-young"]
        mclip = clips[f"{cid}-male"]
        fclip = clips[f"{cid}-female"]
        diff = difficulty_of(c)
        meta_cards[cid] = {
            "card": c, "youngNom": y_nom, "youngGen": y_gen,
            "femaleAnchorGen": female_anchor_gen, "maleAnchorGen": male_anchor_gen,
            "difficulty": diff, "roleClips": {"male": mclip, "female": fclip, "young": yclip},
        }

    # Role pools for answer options
    pools = {}
    for role in ("male", "female", "young"):
        items = []
        for c in cards:
            cid = c["id"]
            r = c["roles"][role]
            clip = clips[f"{cid}-{role}"]
            items.append({
                "cardId": cid, "word": r["word"], "audio": clip["file"],
                "difficulty": meta_cards[cid]["difficulty"], "category": c["category"],
                "group": c["group"], "generic": r["word"].startswith(GENERIC_PREFIXES),
            })
        pools[role] = items

    aliases_by_card = {c["id"]: c["aliases"] for c in cards}

    def correct_variants(card: dict, role: str) -> set[str]:
        vals = {card["roles"][role]["word"].lower()}
        for a in aliases_by_card[card["id"]]:
            if a["role"] == role:
                vals.add(a["word"].lower())
        vals.add(meta_cards[card["id"]]["youngNom"].lower())
        return vals

    def pick_distractors(card: dict, role: str, qid: str, need: int = 3) -> list[dict]:
        cid = card["id"]
        correct = card["roles"][role]["word"]
        correct_low = correct.lower()
        avoid = correct_variants(card, role)
        if role == "young":
            avoid.add(meta_cards[cid]["youngNom"].lower())
        rng = random.Random("quiz-v1|" + qid)
        cands = []
        for it in pools[role]:
            if it["cardId"] == cid:
                continue
            low = it["word"].lower()
            if low == correct_low or low in avoid:
                continue
            # не показываем почти-синоним вроде «медведица» рядом с «белая медведица»
            if len(low) >= 4 and len(correct_low) >= 4 and (low in correct_low or correct_low in low):
                continue
            score = 0.0
            if it["category"] == card["category"]:
                score += 4
            if it["group"] == card["group"]:
                score += 2
            if it["difficulty"] == meta_cards[cid]["difficulty"]:
                score += 2
            if it["difficulty"] == 1:
                score += 1
            if len(it["word"]) <= 12:
                score += 2
            elif len(it["word"]) > 22:
                score -= 1
            if it["generic"]:
                score -= 1.5
            score += rng.random() * 2.0
            cands.append((score, it))
        cands.sort(key=lambda x: (-x[0], x[1]["cardId"]))
        seen = set()
        out = []
        for _, it in cands:
            low = it["word"].lower()
            if low in seen:
                continue
            seen.add(low)
            out.append(it)
            if len(out) >= need:
                break
        if len(out) < need:
            raise SystemExit(f"{qid}: not enough distractors ({len(out)})")
        return out

    questions = []
    for t in TYPES:
        for c in cards:
            cid = c["id"]
            cm = meta_cards[cid]
            qid = f"{t['id']}--{cid}"
            role = t["answerRole"]
            correct_role = c["roles"][role]
            correct_clip = clips[f"{cid}-{role}"]
            fields = {
                "youngGen": cm["youngGen"], "youngNom": cm["youngNom"],
                "femaleAnchorGen": cm["femaleAnchorGen"], "maleAnchorGen": cm["maleAnchorGen"],
                "female": c["roles"]["female"]["word"], "male": c["roles"]["male"]["word"],
                "young": c["roles"]["young"]["word"],
            }
            prompt = t["template"].format(**fields)
            variants = [v.format(**fields) for v in t["variants"]]
            # если у самца и самки общее название (жираф, косуля и т. п.), два вопроса «Как зовут детёныша ...?»
            # совпали бы; для «малыша у папы» берём вторую формулировку «Кто малыш у ...?»
            if t["id"] == "young_of_male" and cm["femaleAnchorGen"] == cm["maleAnchorGen"]:
                prompt = variants[1]
                variants = [variants[1], variants[0]]
            distractors = pick_distractors(c, role, qid, 3)
            opts = [
                {"word": correct_role["word"], "role": role, "audio": correct_clip["file"], "correct": True, "cardId": cid},
            ] + [
                {"word": d["word"], "role": role, "audio": d["audio"], "correct": False, "cardId": d["cardId"]}
                for d in distractors
            ]
            rng = random.Random("opts-v1|" + qid)
            rng.shuffle(opts)
            answer_index = next(i for i, o in enumerate(opts) if o["correct"])
            yclip = cm["roleClips"]["young"]
            explanation = f"Семья: {c['roles']['male']['word']} — {c['roles']['female']['word']} — {cm['youngNom']}."
            questions.append({
                "id": qid,
                "type": t["id"],
                "typeTitle": t["title"],
                "typeShortTitle": t["shortTitle"],
                "prompt": prompt,
                "promptVariants": variants,
                "promptAudio": f"assets/audio/quiz/{qid}.mp3",
                "cardId": cid,
                "cardTitle": c["title"],
                "category": c["category"],
                "categoryTitle": c["categoryTitle"],
                "group": c["group"],
                "difficulty": cm["difficulty"],
                "ageHint": t["ageHint"],
                "answerRole": role,
                "answer": {
                    "word": correct_role["word"],
                    "role": role,
                    "roleTitle": ROLE_TITLES[role],
                    "audio": correct_clip["file"],
                    "cardId": cid,
                },
                "options": opts,
                "answerIndex": answer_index,
                "explanation": explanation,
                "family": {
                    "cardId": cid, "title": c["title"],
                    "male": c["roles"]["male"]["word"], "maleAudio": clips[f"{cid}-male"]["file"],
                    "female": c["roles"]["female"]["word"], "femaleAudio": clips[f"{cid}-female"]["file"],
                    "young": cm["youngNom"], "youngAudio": yclip["file"],
                },
            })

    # ---------- checks ----------
    errors = []
    ids = set()
    for q in questions:
        if q["id"] in ids:
            errors.append(f"duplicate question id {q['id']}")
        ids.add(q["id"])
        if len(q["options"]) != 4:
            errors.append(f"{q['id']}: options != 4")
        if sum(1 for o in q["options"] if o["correct"]) != 1:
            errors.append(f"{q['id']}: correct count != 1")
        if q["options"][q["answerIndex"]]["word"] != q["answer"]["word"]:
            errors.append(f"{q['id']}: answerIndex mismatch")
        words = [o["word"].lower() for o in q["options"]]
        if len(set(words)) != 4:
            errors.append(f"{q['id']}: duplicate option words {words}")
        if "{" in q["prompt"] or "}" in q["prompt"]:
            errors.append(f"{q['id']}: unresolved template {q['prompt']}")
    if len(questions) != len(TYPES) * len(cards):
        errors.append(f"questions count {len(questions)} != {len(TYPES) * len(cards)}")
    # текст вопроса должен быть уникальным (иначе в квизе встречаются одинаковые вопросы)
    seen_prompts = {}
    for q in questions:
        key = q["prompt"].lower()
        prev = seen_prompts.get(key)
        if prev:
            errors.append(f"duplicate prompt {q['prompt']!r}: {prev['id']} vs {q['id']}")
        seen_prompts[key] = q
    if errors:
        print("\n".join(errors[:40]))
        raise SystemExit(1)

    # ---------- outputs ----------
    by_type = Counter(q["type"] for q in questions)
    by_diff = Counter(q["difficulty"] for q in questions)
    types_public = []
    for t in TYPES:
        tt = dict(t)
        tt["count"] = by_type[t["id"]]
        types_public.append(tt)
    meta = {
        "schemaVersion": "1.0.0",
        "name": "Животные: вопросы для детей 4–10 лет",
        "questionCount": len(questions),
        "typeCount": len(TYPES),
        "types": types_public,
        "counts": {
            "byType": dict(by_type),
            "byDifficulty": {str(k): by_diff.get(k, 0) for k in (1, 2, 3)},
            "byAgeMode": {
                "malysh_4_5": sum(1 for q in questions if q["difficulty"] == 1),
                "znayka_6_7": sum(1 for q in questions if q["difficulty"] <= 2),
                "expert_8_10": len(questions),
            },
        },
        "ageModes": [
            {"id": "malysh", "title": "Малыш", "age": "4–5 лет", "maxDifficulty": 1, "optionCount": 3, "hint": "3 варианта ответа, простые вопросы, звук обязателен"},
            {"id": "znayka", "title": "Знайка", "age": "6–7 лет", "maxDifficulty": 2, "optionCount": 4, "hint": "4 варианта ответа, вопросы посложнее"},
            {"id": "expert", "title": "Эксперт", "age": "8–10 лет", "maxDifficulty": 3, "optionCount": 4, "hint": "Все вопросы, включая редких животных и длинные названия"},
        ],
        "contract": "6 групп вопросов × 136 карточек = 816 вопросов; в каждом 4 варианта и ровно один правильный ответ.",
        "defaultOptionCount": 4,
        "easyOptionCount": 3,
        "note": "Для режима «Малыш» UI берёт правильный ответ и 2 любых неправильных варианта из options; для остальных режимов — все 4 варианта.",
        "generatedAt": "2026-12-20",
    }
    EXPORT.mkdir(exist_ok=True)
    (OUT_JSON).write_text(json.dumps({"meta": meta, "questions": questions}, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_TEMPLATES).write_text(json.dumps({
        "meta": {"schemaVersion": "1.0.0", "description": "Заготовки групп вопросов и словесные шаблоны для собственной генерации", "placeholders": {
            "youngGen": "родительный падеж названия детёныша (кто? у телёнка)",
            "youngNom": "именительный падеж названия детёныша (теленок; для общих слов уточняется: белый медвежонок)",
            "femaleAnchorGen": "родительный падеж самки или основы «самка + ...» (у коровы, у жирафа)",
            "maleAnchorGen": "родительный падеж самца или основы «самец + ...» (у быка, у пса)",
            "female": "именительный падеж самки", "male": "именительный падеж самца", "young": "именительный падеж детёныша (как в базе)",
        }, "note": "В questions.json шаблоны уже подставлены для всех 136 карточек; здесь — исходные заготовки."}, "types": types_public}, ensure_ascii=False, indent=2), encoding="utf-8")
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "type", "type_title", "prompt", "card_id", "card_title", "category", "difficulty", "age_hint", "answer_role", "answer_word", "answer_audio", "option1", "option2", "option3", "option4", "answer_index", "prompt_audio", "explanation"])
        for q in questions:
            opts = [o["word"] for o in q["options"]]
            w.writerow([q["id"], q["type"], q["typeTitle"], q["prompt"], q["cardId"], q["cardTitle"], q["category"], q["difficulty"], q["ageHint"], q["answerRole"], q["answer"]["word"], q["answer"]["audio"]] + opts + [q["answerIndex"], q["promptAudio"], q["explanation"]])
    OUT_MANIFEST.write_text(json.dumps({
        "meta": meta, "questions": {q["id"]: {"prompt": q["prompt"], "promptAudio": q["promptAudio"], "type": q["type"], "cardId": q["cardId"], "difficulty": q["difficulty"]} for q in questions}
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "questions": len(questions), "byType": dict(by_type), "byDifficulty": meta["counts"]["byDifficulty"], "ageModes": meta["counts"]["byAgeMode"], "json": str(OUT_JSON), "csv": str(OUT_CSV)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
