#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Упаковка комплекта поставки dist/uFauna-v2.1.0.zip и аудио-пака 2 dist/uFauna-audio-pack2-xenia.zip.

Состав:
  * uFauna-v2.1.0.zip — export/ + assets/audio/ (аудио-пак 2, голос xenia) + assets/cards/ + превью;
  * uFauna-audio-pack2-xenia.zip — только звук (1367 MP3: 544 карточки + 816 вопросов + 7 откликов),
    манифесты, README_AUDIO_PACK2.md, лицензии;
Старые архивы (animal-cards-audio-text-v1.zip, uFauna-v2.0.0.zip) не перезаписываются.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORT = ROOT / "export"
DATA = ROOT / "data"
DIST = ROOT / "dist"
ZIP_PATH = DIST / "uFauna-v2.1.0.zip"
TOP = "uFauna-2.1.0"
AUDIO_PACK_ZIP = DIST / "uFauna-audio-pack2-xenia.zip"
AUDIO_TOP = "uFauna-audio-pack2-xenia"

REQUIRED_MP3 = 544 + 816 + 7


def read_meta(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def make_audio_pack_readme(am: dict, qm: dict, fm: dict) -> str:
    meta = am["meta"]
    return f"""# uFauna — аудио-пак 2 (голос xenia)

Отдельный архив озвучки проекта **uFauna** (https://github.com/sunpole/uFauna), версия проекта 2.1.0.

## Что внутри

- `assets/audio/*.mp3` — **544** клипа карточек: 408 ролевых подписей (136 животных × самец/самка/детёныш) + 136 названий.
- `assets/audio/quiz/*.mp3` — **816** озвученных вопросов квиза (6 групп × 136 карточек).
- `assets/audio/feedback/*.mp3` — **7** откликов (похвала, подсказка, финал).
- `manifests/audio_manifest.json`, `manifests/quiz_audio_manifest.json`, `manifests/feedback_audio_manifest.json` — тексты, ударения, `ttsText`, SSML, длительности, sha256.
- `THIRD_PARTY_NOTICES.md`, `LICENSE` — лицензии и атрибуция.

Итого: **{len(am['clips']) + len(qm['clips']) + len(fm['clips'])} MP3** (544 + 816 + 7).

## Голос и технология

- Голос: **xenia** — Silero Models v5.6 (`v5_6_ru`), голос №1 в локальном `tts-kit` (тот же, что в основных заданиях «Лётослова»); синтез через `tts-kit speak.synth_silero` и SSML `<prosody rate="...">`.
- Формат: MP3 64 кбит/с, 44,1 кГц, моно (исходные WAV 48 кГц, 16 бит; в архив не входят).
- Темпы SSML: роли — {meta['roleRate']}, названия — {meta['titleRate']}, вопросы — {qm['meta']['rate']}, отклики — {fm['meta']['rate']}.
- Текст: ручные ударения знаком `+` перед ударной гласной + дополнительные гласные (удвоение последней гласной в конце слова / ударной гласной, кроме «ё»), чтобы окончания не «съедались». В манифестах: `text`/`prompt` — обычный текст, `spokenText` — с ударениями, `ttsText` — с доп. гласными (то, что подано в синтез).
- Исправлены дубли ролей: для слов, начинающихся с «самка/самец/детёныш» (например, «самка носорога»), фраза теперь звучит «Самка носорога.», а не «Самка: самка носорога.» (171 роль).
- В квизе uFauna после ответа порядок озвучки: выбранный ответ → отклик → если ответ неверный, правильный ответ.

## Как передать новые голоса (аудио-пак 2) в другие проекты

Имена всех MP3 не изменились (`<id>-<role>.mp3`, `quiz/<question-id>.mp3`, `feedback/<id>.mp3`), поэтому код проектов, который ссылается на те же пути, менять не нужно — достаточно заменить сами файлы и манифесты.

1. **Проект уже использует uFauna-комплект (`export/` + `assets/audio/`, например «Семьи животных» в «Лётослове»):**
   - распакуйте `uFauna-audio-pack2-xenia.zip`;
   - полностью замените старую папку `assets/audio/` (или её копию `public/fauna/audio/`) на `assets/audio/` из архива — не смешивайте файлы старого пака 1 (`kseniya`) и нового пака 2 (`xenia`);
   - если проект хранит манифесты — замените их на `manifests/audio_manifest.json`, `manifests/quiz_audio_manifest.json`, `manifests/feedback_audio_manifest.json`; если использует БД/JSON-экспорт — обновите их из свежего `uFauna-v2.1.0.zip` (`export/animals.db`, `export/animals.json`, `export/animals.csv`): в 171 роли исправлены подписи/`audioText` без дубля «Самка: самка …»;
   - в проекте-импортёре, который копирует файлы из uFauna (в «Лётослове» — `node scripts/import-fauna.mjs`), просто обновите uFauna (`git pull`) и запустите импортёр заново;
   - проверьте, что в манифестах `"voice": "xenia"`, `"pack": 2`, а в `assets/audio/` — 544 + 816 + 7 = 1367 MP3.
2. **Проект ходит в uFauna по HTTP API:** обновите uFauna (`git pull`), перезапустите `node server.mjs`. Пути `/assets/audio/...` остались прежними, но сервер теперь отдаёт новые файлы; `/api/health` должен показывать `"voice": "xenia"`, `"audioPack": 2`. В браузере клиента сделайте жёсткое обновление (`Ctrl+F5`) или добавьте к URL аудио параметр `?pack=2`, чтобы обойти старый кэш (в веб-интерфейсе uFauna это уже сделано).
3. **Проект берёт только звук:** скопируйте `assets/audio/` и `manifests/` из архива в корень своего комплекта; пути в манифестах относительные — `assets/audio/...`.
4. **Атрибуция:** в проекте-получателе обновите уведомление об озвучке — `Silero Models (snakers4/silero-models), голос xenia, CC BY-NC-SA 4.0` (некоммерческое использование с атрибуцией); текст — в `THIRD_PARTY_NOTICES.md` из архива.

## Как использовать

- В проекте uFauna звук уже обновлён (этот архив — тот же самый аудио-пак 2; `assets/audio/` в корне репозитория).
- Для другого проекта распакуйте архив и скопируйте `assets/audio/` в корень комплекта (пути в манифестах и БД относительные: `assets/audio/...`).
- Старый аудио-пак 1 (голос `kseniya`) остался в истории git и в архиве `uFauna-v2.0.0.zip`; этот архив — **аудио-пак 2 (xenia)**.

## Лицензия

Озвучка: Silero Models v5.6 (`v5_6_ru`), голос xenia, © Silero Team, https://github.com/snakers4/silero-models — **CC BY-NC-SA 4.0**, только некоммерческое использование с атрибуцией; для коммерческого использования требуется отдельная лицензия Silero или переозвучка другим движком. Подробности — в `THIRD_PARTY_NOTICES.md` и `LICENSE`.
"""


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
    if bad is not None or svg_count != 408 or mp3_count != REQUIRED_MP3:
        print(f"ZIP CHECK FAILED: bad={bad}, svg={svg_count}, mp3={mp3_count}")
        return 1
    print(
        f"ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1024 / 1024:.2f} MB), "
        f"entries={len(names)}, svg={svg_count}, mp3={mp3_count}, bad={bad}"
    )

    # ---------- Аудио-пак 2 (отдельный архив только со звуком) ----------
    am = read_meta(DATA / "audio_manifest.json")
    qm = read_meta(DATA / "quiz_audio_manifest.json")
    fm = read_meta(DATA / "feedback_audio_manifest.json")
    if len(am["clips"]) != 544 or len(qm["clips"]) != 816 or len(fm["clips"]) != 7:
        print(f"AUDIO PACK COUNTS FAILED: cards={len(am['clips'])}, quiz={len(qm['clips'])}, feedback={len(fm['clips'])}")
        return 1
    if am["meta"].get("voice") != "xenia" or am["meta"].get("pack") != 2:
        print(f"AUDIO PACK META FAILED: {am['meta'].get('voice')} / {am['meta'].get('pack')}")
        return 1
    readme_text = make_audio_pack_readme(am, qm, fm)
    with zipfile.ZipFile(AUDIO_PACK_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr(f"{AUDIO_TOP}/README_AUDIO_PACK2.md", readme_text.encode("utf-8"))
        for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
            src = ROOT / name
            if src.exists():
                z.write(src, f"{AUDIO_TOP}/{name}")
        for p in sorted(audio_root.glob("*.mp3")):
            z.write(p, f"{AUDIO_TOP}/assets/audio/{p.name}")
        for sub in ("quiz", "feedback"):
            d = audio_root / sub
            if d.exists():
                for p in sorted(d.glob("*.mp3")):
                    z.write(p, f"{AUDIO_TOP}/assets/audio/{sub}/{p.name}")
        for name in ("audio_manifest.json", "quiz_audio_manifest.json", "feedback_audio_manifest.json"):
            z.write(DATA / name, f"{AUDIO_TOP}/manifests/{name}")
    with zipfile.ZipFile(AUDIO_PACK_ZIP) as z:
        bad2 = z.testzip()
        names2 = z.namelist()
    mp3_2 = sum(1 for n in names2 if n.endswith(".mp3"))
    has_readme = any(n.endswith("README_AUDIO_PACK2.md") for n in names2)
    if bad2 is not None or mp3_2 != REQUIRED_MP3 or not has_readme:
        print(f"AUDIO PACK ZIP CHECK FAILED: bad={bad2}, mp3={mp3_2}, readme={has_readme}")
        return 1
    print(
        f"AUDIO PACK 2: {AUDIO_PACK_ZIP} ({AUDIO_PACK_ZIP.stat().st_size / 1024 / 1024:.2f} MB), "
        f"entries={len(names2)}, mp3={mp3_2}, voice={am['meta'].get('voice')}, pack={am['meta'].get('pack')}, bad={bad2}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
