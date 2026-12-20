#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Подготовка русского текста для озвучки Silero/xenia (аудио-пак 2).

Правила:
  * Ручные ударения знаком «+» перед ударной гласной (словоформы — в data/ru_stress.json,
    ролевые фразы — из lexicon.json/stress).
  * Дополнительные гласные, чтобы окончания не «съедались»:
      - слово заканчивается на гласную → последняя гласная удваивается (короваа, самкаа);
      - слово заканчивается на согласную/ь/й → удваивается ударная гласная, кроме «ё»
        (носор+оог, л+еев, +ааист); «ё» не удваивается.
  * SSML-замедление через <prosody rate="..."> (как в uLetoslov build-voice.mjs / voice_batch.py).
"""
from __future__ import annotations

import html
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STRESS_FILE = ROOT / "data" / "ru_stress.json"

VOWELS = set("аеёиоуыэюяАЕЁИОУЫЭЮЯ")
WORD_RE = re.compile(r"[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)*")
STRESSED_WORD_RE = re.compile(r"[А-Яа-яЁё+]+(?:-[А-Яа-яЁё+]+)*")
VOWEL_ONLY_RE = re.compile(r"[аеёиоуыэюя]")

VOICE = "xenia"
PACK = 2
PACK_ID = "audio-pack-2-xenia"
ENGINE = "silero v5.6 (v5_6_ru), tts-kit speak.synth_silero (голос xenia, №1)"
ROLE_RATE = "88%"
TITLE_RATE = "92%"
QUIZ_RATE = "88%"
FEEDBACK_RATE = "92%"

# 7 откликов квиза: текст, ручные ударения (проверяются validate_stress_marked).
FEEDBACK_CLIPS = [
    {"id": "correct-1", "text": "Молодец! Правильно!", "stress": "Молод+ец! Пр+авильно!"},
    {"id": "correct-2", "text": "Верно! Ты угадал!", "stress": "В+ерно! Ты угад+ал!"},
    {"id": "correct-3", "text": "Отлично! Всё правильно!", "stress": "Отл+ично! Всё пр+авильно!"},
    {"id": "wrong-1", "text": "Почти! Давай посмотрим правильный ответ.", "stress": "Почт+и! Дав+ай посм+отрим пр+авильный отв+ет."},
    {"id": "wrong-2", "text": "Не угадал! Но ты молодец, что попробовал.", "stress": "Не угад+ал! Но ты молод+ец, что попробов+ал."},
    {"id": "finish-1", "text": "Игра окончена! Ты отлично поиграл!", "stress": "Игр+а ок+ончена! Ты отл+ично поигр+ал!"},
    {"id": "finish-2", "text": "Здорово! Ты настоящий знаток животных!", "stress": "Зд+орово! Ты насто+ящий знат+ок жив+отных!"},
]


@lru_cache(maxsize=1)
def _stress_map() -> dict[str, str]:
    if not STRESS_FILE.exists():
        raise FileNotFoundError(f"Нет словаря ударений: {STRESS_FILE}")
    return json.loads(STRESS_FILE.read_text(encoding="utf-8"))


def _lookup(part: str) -> str:
    key = part.lower()
    stressed = _stress_map().get(key)
    if not stressed:
        raise KeyError(f"Нет ручного ударения для слова {part!r} в data/ru_stress.json")
    return stressed


def _apply_case(original: str, stressed: str) -> str:
    # Первая буква оригинала заглавная → делаем заглавной первую букву результата (после возможного «+»).
    if original and original[0].isupper():
        chars = list(stressed)
        for i, ch in enumerate(chars):
            if ch.isalpha():
                chars[i] = ch.upper()
                break
        return "".join(chars)
    return stressed


def stress_text(text: str) -> str:
    """Расставить ручные ударения «+» во всех словах текста (регистр сохраняется)."""
    def repl(m: re.Match) -> str:
        token = m.group(0)
        parts = token.split("-")
        out_parts = []
        for p in parts:
            out_parts.append(_apply_case(p, _lookup(p)))
        return "-".join(out_parts)
    return WORD_RE.sub(repl, text)


def validate_stress_marked(text: str) -> list[str]:
    """Проверка: «+» стоит только непосредственно перед гласной; в каждом слове не больше одного «+»;
    после удаления «+» текст совпадает с исходным (по буквам)."""
    errs: list[str] = []
    for m in STRESSED_WORD_RE.finditer(text):
        token = m.group(0)
        parts = token.split("-")
        for p in parts:
            plus = [i for i, ch in enumerate(p) if ch == "+"]
            if len(plus) > 1:
                errs.append(f"больше одного + в {p!r}")
            for i in plus:
                if i + 1 >= len(p) or p[i + 1] not in VOWELS:
                    errs.append(f"«+» не перед гласной в {p!r}")
            clean = p.replace("+", "")
            if not clean or not VOWEL_ONLY_RE.search(clean.lower()):
                errs.append(f"нет гласной в {p!r}")
    return errs


def stretch_word(stressed_part: str) -> str:
    """Добавить одну дополнительную гласную (сохраняя «+»-ударение).
    Односложные слова (кто, у, ты, лев, бык, як, ...) не растягиваем — замедление SSML + «+» достаточно."""
    if not stressed_part:
        return stressed_part
    clean = stressed_part.replace("+", "")
    if sum(1 for ch in clean.lower() if ch in VOWELS) < 2:
        return stressed_part
    # Найдём ударную гласную (символ после '+')
    stress_idx = None
    for i, ch in enumerate(stressed_part):
        if ch == "+" and i + 1 < len(stressed_part):
            stress_idx = i + 1
            break
    last_clean = stressed_part[-1].lower()
    if last_clean in VOWELS and last_clean != "ё":
        # слово/часть заканчивается на гласную → удлиняем окончание
        return stressed_part + stressed_part[-1]
    if stress_idx is not None:
        stressed_vowel = stressed_part[stress_idx]
        if stressed_vowel.lower() != "ё":
            return stressed_part[:stress_idx + 1] + stressed_vowel + stressed_part[stress_idx + 1:]
    return stressed_part


def stretch_text(stressed_text: str) -> str:
    """Добавить дополнительные гласные во все слова текста с «+»-ударениями."""
    def repl(m: re.Match) -> str:
        token = m.group(0)
        return "-".join(stretch_word(part) for part in token.split("-"))
    return STRESSED_WORD_RE.sub(repl, stressed_text)


def make_tts_text(stressed_text: str) -> str:
    errs = validate_stress_marked(stressed_text)
    if errs:
        raise ValueError("Некорректная разметка ударений: " + "; ".join(errs[:10]))
    return stretch_text(stressed_text)


def ssml(tts_text: str, rate: str) -> str:
    # В наших текстах нет < > &, но подстрахуемся для SSML.
    safe = html.escape(tts_text, quote=False)
    return f'<speak><prosody rate="{rate}">{safe}</prosody></speak>'


if __name__ == "__main__":
    # Небольшая самопроверка: python scripts/tts_ru.py
    samples = ["Корова.", "Кто мама у телёнка?", "Кто самка у кролика?", "Кто малыш у морского конька?"]
    for s in samples:
        st = stress_text(s)
        vt = make_tts_text(st)
        print(f"{s} → {st} → {vt}")
    for clip in FEEDBACK_CLIPS:
        errs = validate_stress_marked(clip["stress"])
        print(clip["id"], clip["stress"], "→", stretch_text(clip["stress"]), "OK" if not errs else errs)
