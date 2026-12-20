#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parse data/lexicon.psv, validate every row (1 male + 1 female + 1 young), write lexicon.json."""
import json, re, sys
from pathlib import Path
from collections import Counter, OrderedDict

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "lexicon.psv"
OUT = ROOT / "data" / "lexicon.json"
REPORT = ROOT / "data" / "validation_report.json"

CATEGORIES = OrderedDict([
    ("domestic", "Домашние животные"),
    ("wild", "Дикие звери"),
    ("birds", "Птицы"),
    ("water", "Водный мир"),
])
GROUPS = {
    "domestic": ["Ферма и подворье", "Питомцы", "Насекомые"],
    "wild": ["Наши леса и поля", "Экзотические звери"],
    "birds": ["Домашние птицы", "Дикие птицы"],
    "water": ["Водные млекопитающие", "Рыбы", "Беспозвоночные", "У воды"],
}
ROLES = ("male", "female", "young")
ROLE_TITLES = {"male": "Самец", "female": "Самка", "young": "Детёныш"}
ROLE_TITLES_STRESS = {"male": "Сам+ец", "female": "С+амка", "young": "Дет+ёныш"}
VOWELS = set("аеёиоуыэюяАЕЁИОУЫЭЮЯ")
# Words that must never appear in a children's database (exact tokens / roots).
FORBIDDEN_EXACT = {"сука", "суки", "суку", "сукой", "суке", "сучка", "сучки", "сучку", "сучонок", "сучонка", "кобель", "кобеля", "кобели", "кобелю", "с*ка", "с*ки"}
FORBIDDEN_ROOTS = ("сук",)  # checked only against full token when token starts with root? see is_forbidden

def is_forbidden(token: str) -> bool:
    t = token.lower().strip(".,!?;:()[]«»\"'")
    if t in FORBIDDEN_EXACT:
        return True
    # "сука" and its forms are allowed only inside other words (барсука, бурундука) — exact token check above.
    if t.startswith("суч") or t.startswith("кобел"):
        return True
    if "*" in t:
        return True
    return False

def validate_stress(word: str, stress: str) -> list[str]:
    errs = []
    if not word or not stress:
        return ["empty word/stress"]
    if stress.replace("+", "") != word:
        errs.append(f"stress without '+' ({stress!r}) != word ({word!r})")
        return errs
    word_tokens = word.split()
    stress_tokens = stress.split()
    if len(word_tokens) != len(stress_tokens):
        return [f"token count mismatch: {word!r} vs {stress!r}"]
    for wt, st in zip(word_tokens, stress_tokens):
        if re.search(r"[A-Za-z0-9]", wt):
            errs.append(f"non-Cyrillic letters in {wt!r}")
        vowels = [i for i, ch in enumerate(st) if ch in VOWELS]
        pluses = [i for i, ch in enumerate(st) if ch == "+"]
        if not vowels:
            errs.append(f"no vowels in {wt!r}")
            continue
        if len(pluses) > 1:
            errs.append(f"more than one '+' in {st!r}")
        for p in pluses:
            if p + 1 >= len(st) or st[p + 1] not in VOWELS:
                errs.append(f"'+' is not directly before a vowel in {st!r}")
        if len(vowels) > 1 and len(pluses) != 1:
            errs.append(f"polysyllabic token needs exactly one '+': {st!r}")
        if len(vowels) == 1 and len(pluses) == 1:
            if pluses[0] + 1 >= len(st) or st[pluses[0] + 1] != st[vowels[0]]:
                errs.append(f"'+' not before the only vowel in {st!r}")
        if len(vowels) == 1 and len(pluses) == 0:
            pass  # Silero automatically stresses single-vowel words
    return errs

def main() -> int:
    lines = SRC.read_text(encoding="utf-8-sig").splitlines()
    header = lines[0].split("|")
    expected_header = ["id", "title", "category", "group", "kind", "male_word", "male_stress", "female_word", "female_stress", "young_word", "young_stress", "aliases"]
    if header != expected_header:
        print("BAD HEADER:", header)
        return 2
    errors = []
    warnings = []
    cards = []
    seen_ids = set()
    seen_titles = set()
    duplicate_prefix_fixed = 0
    for ln, raw in enumerate(lines[1:], start=2):
        if not raw.strip():
            continue
        parts = raw.split("|")
        if len(parts) != len(expected_header):
            errors.append(f"line {ln}: expected {len(expected_header)} fields, got {len(parts)}: {raw[:80]!r}")
            continue
        d = dict(zip(expected_header, parts))
        cid = d["id"].strip()
        if not re.fullmatch(r"[a-z0-9_]+", cid):
            errors.append(f"line {ln}: bad id {cid!r}")
        if cid in seen_ids:
            errors.append(f"line {ln}: duplicate id {cid!r}")
        seen_ids.add(cid)
        title = d["title"].strip()
        if title in seen_titles:
            errors.append(f"line {ln}: duplicate title {title!r}")
        seen_titles.add(title)
        cat = d["category"].strip()
        grp = d["group"].strip()
        if cat not in CATEGORIES:
            errors.append(f"line {ln}: bad category {cat!r}")
        elif grp not in GROUPS[cat]:
            errors.append(f"line {ln}: bad group {grp!r} for category {cat!r}")
        roles = OrderedDict()
        for role in ROLES:
            word = d[f"{role}_word"].strip()
            stress = d[f"{role}_stress"].strip()
            if not word:
                errors.append(f"line {ln} ({cid}): missing {role} word")
                continue
            if not stress:
                errors.append(f"line {ln} ({cid}): missing {role} stress")
                continue
            for tok in word.split():
                if is_forbidden(tok):
                    errors.append(f"line {ln} ({cid}): forbidden word {tok!r} in {role}")
            for e in validate_stress(word, stress):
                errors.append(f"line {ln} ({cid}) {role} {word!r}: {e}")
            # Если слово уже начинается с названия роли («самка носорога», «самец акулы»,
            # «детёныш ламы»), не повторяем роль дважды: «Самка носорога.», а не «Самка: самка носорога.».
            role_word_low = ROLE_TITLES[role].lower()
            duplicate_prefix = word.split()[0].lower() == role_word_low
            if duplicate_prefix:
                duplicate_prefix_fixed += 1
                caption = word[0].upper() + word[1:]
                audio_base = f"{caption}."
                audio_text = f"{stress[0].upper() + stress[1:]}."
            else:
                caption = f"{ROLE_TITLES[role]}: {word}"
                audio_base = f"{ROLE_TITLES[role]}: {word}."
                audio_text = f"{ROLE_TITLES_STRESS[role]}: {stress}."
            roles[role] = {
                "role": role,
                "roleTitle": ROLE_TITLES[role],
                "roleTitleStress": ROLE_TITLES_STRESS[role],
                "word": word,
                "stress": stress,
                "caption": caption,
                "audioText": audio_text,
                "audioBase": audio_base,
                "rolePrefixSuppressed": duplicate_prefix,
            }
        if len(roles) != 3 or tuple(roles.keys()) != ROLES:
            errors.append(f"line {ln} ({cid}): row must contain exactly male + female + young; got {list(roles.keys())}")
        aliases = []
        if d["aliases"].strip():
            for item in d["aliases"].split(";"):
                item = item.strip()
                if not item:
                    continue
                if ":" not in item:
                    errors.append(f"line {ln} ({cid}): bad alias {item!r}")
                    continue
                r, w = item.split(":", 1)
                r, w = r.strip(), w.strip()
                if r not in ROLES or not w:
                    errors.append(f"line {ln} ({cid}): bad alias {item!r}")
                    continue
                for tok in w.split():
                    if is_forbidden(tok):
                        errors.append(f"line {ln} ({cid}): forbidden alias word {tok!r}")
                aliases.append({"role": r, "word": w})
        cards.append({
            "id": cid,
            "title": title,
            "category": cat,
            "categoryTitle": CATEGORIES.get(cat, cat),
            "group": grp,
            "kind": d["kind"].strip(),
            "roles": roles,
            "aliases": aliases,
        })
    # additional global checks
    if len(cards) == 0:
        errors.append("no cards parsed")
    role_count = sum(len(c["roles"]) for c in cards)
    if role_count != len(cards) * 3:
        errors.append(f"role count {role_count} != cards*3 {len(cards)*3}")
    # check forbidden across all serialized words/captions/aliases/title
    for c in cards:
        for tok in c["title"].split():
            if is_forbidden(tok):
                errors.append(f"{c['id']}: forbidden word {tok!r} in title")
        for r in c["roles"].values():
            for tok in (r["word"] + " " + r["stress"]).split():
                if is_forbidden(tok.replace("+", "")):
                    errors.append(f"{c['id']}: forbidden word {tok!r} in {r['role']}")
        for a in c["aliases"]:
            for tok in a["word"].split():
                if is_forbidden(tok):
                    errors.append(f"{c['id']}: forbidden alias word {tok!r}")
    # ensure every row has all three roles with nonempty values explicitly
    for c in cards:
        for role in ROLES:
            if role not in c["roles"] or not c["roles"][role].get("word") or not c["roles"][role].get("stress"):
                errors.append(f"{c['id']}: missing role {role}")

    report = {
        "ok": len(errors) == 0,
        "cards": len(cards),
        "roles": role_count,
        "expected_roles": len(cards) * 3,
        "rows_with_exactly_3_roles": sum(1 for c in cards if tuple(c["roles"].keys()) == ROLES),
        "byCategory": dict(Counter(c["category"] for c in cards)),
        "byRole": dict(Counter(r["role"] for c in cards for r in c["roles"].values())),
        "duplicateRolePrefixesFixed": duplicate_prefix_fixed,
        "errors": errors,
        "warnings": warnings,
        "checkedAt": "2026-12-20",
    }
    OUT.write_text(json.dumps({
        "meta": {
            "name": "Животные: самец, самка, детёныш",
            "version": "1.0.0",
            "voice": "xenia",
            "engine": "silero v5.6",
            "audioPack": 2,
            "categories": [{"id": k, "title": v} for k, v in CATEGORIES.items()],
            "groups": GROUPS,
            "roles": [{"id": r, "title": ROLE_TITLES[r]} for r in ROLES],
        },
        "cards": cards,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1

if __name__ == "__main__":
    sys.exit(main())
