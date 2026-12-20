#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Generate card audio (136 titles + 408 roles = 544 clips) and 7 feedback clips — АУДИО-ПАК 2, голос xenia.

Голос: Silero Models v5.6 (v5_6_ru), голос **xenia** (№1 в локальном tts-kit), синтез через
tts-kit `speak.synth_silero` (как в uLetoslov scripts/voice_batch.py + build-voice.mjs).
Текст: ручные ударения «+» + дополнительные гласные (tts_ru.py: растяжение окончания/ударной гласной)
+ SSML-замедление `<prosody rate="...">`. Дубли ролей «Самка: самка носорога» исправлены в build_lexicon.py.

Run with the Python interpreter of your tts-kit environment:
    <tts-kit>/venv/Scripts/python.exe scripts/generate_audio.py
Environment:
    TTS_KIT_DIR  path to tts-kit (default: ~/Tools/tts-kit)
    UFAUNA_TMP   folder for WAV intermediates (default: OS temp/ufauna_card_wav); kept, not deleted
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from tts_ru import (  # noqa: E402
    VOICE, PACK, PACK_ID, ENGINE, ROLE_RATE, TITLE_RATE, FEEDBACK_RATE, FEEDBACK_CLIPS,
    stress_text, make_tts_text, ssml, validate_stress_marked,
)

KIT = Path(os.environ.get("TTS_KIT_DIR", str(Path.home() / "Tools" / "tts-kit")))
TMP_WAV = Path(os.environ.get("UFAUNA_TMP", str(Path(tempfile.gettempdir()) / "ufauna_card_wav")))
OUT_DIR = ROOT / "assets" / "audio"
MANIFEST = ROOT / "data" / "audio_manifest.json"
FEEDBACK_MANIFEST = ROOT / "data" / "feedback_audio_manifest.json"
LEXICON = ROOT / "data" / "lexicon.json"

PAD_BEFORE = 0.06
PAD_AFTER = 0.14
SAMPLE_RATE = 48000


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def pad_wav(path: Path, before_s: float, after_s: float) -> None:
    with wave.open(str(path), "rb") as w:
        params = w.getparams()
        frames = w.readframes(w.getnframes())
    if params.nchannels != 1 or params.sampwidth != 2:
        raise RuntimeError(f"Неожиданный формат WAV {path}: {params}")
    z0 = b"\x00\x00" * int(params.framerate * before_s)
    z1 = b"\x00\x00" * int(params.framerate * after_s)
    with wave.open(str(path), "wb") as w:
        w.setparams(params)
        w.writeframes(z0 + frames + z1)


def convert_one(wav: Path, mp3: Path) -> None:
    tmp = mp3.with_suffix(".tmp.mp3")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
        "-codec:a", "libmp3lame", "-b:a", "64k", "-ar", "44100", "-ac", "1", str(tmp),
    ]
    subprocess.run(cmd, check=True)
    os.replace(tmp, mp3)


def main() -> int:
    if not LEXICON.exists():
        print("lexicon.json not found; run build_lexicon.py first")
        return 2
    lex = json.loads(LEXICON.read_text(encoding="utf-8"))
    cards = lex["cards"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "feedback").mkdir(parents=True, exist_ok=True)
    TMP_WAV.mkdir(parents=True, exist_ok=True)

    # ---------- 1. Собираем и валидируем тексты (до загрузки модели) ----------
    jobs = []  # dict: key, group ('card'|'feedback'), plain, stress, tts, ssml, rate, rel, wav, meta_extra
    preflight_errors = []
    for card in cards:
        cid = card["id"]
        title = card["title"]
        try:
            t_stress = stress_text(f"{title}.")
            t_tts = make_tts_text(t_stress)
            jobs.append({
                "key": f"{cid}-title", "group": "card",
                "plain": f"{title}.", "stress": t_stress, "tts": t_tts,
                "ssml": ssml(t_tts, TITLE_RATE), "rate": TITLE_RATE,
                "rel": f"assets/audio/{cid}-title.mp3", "wav": TMP_WAV / f"{cid}-title.wav",
            })
        except Exception as exc:  # noqa: BLE001
            preflight_errors.append(f"{cid}-title: {exc}")
        for role_id in ("male", "female", "young"):
            r = card["roles"][role_id]
            plain, stress = r["audioBase"], r["audioText"]
            try:
                errs = validate_stress_marked(stress)
                if errs:
                    raise ValueError("; ".join(errs[:5]))
                if stress.replace("+", "") != plain:
                    raise ValueError(f"stress без + != plain: {stress!r} vs {plain!r}")
                low = plain.lower()
                if low.startswith(("самка: самка", "самец: самец", "детёныш: детёныш")):
                    raise ValueError(f"дубль роли в фразе: {plain!r}")
                t_tts = make_tts_text(stress)
                jobs.append({
                    "key": f"{cid}-{role_id}", "group": "card",
                    "plain": plain, "stress": stress, "tts": t_tts,
                    "ssml": ssml(t_tts, ROLE_RATE), "rate": ROLE_RATE,
                    "rel": f"assets/audio/{cid}-{role_id}.mp3", "wav": TMP_WAV / f"{cid}-{role_id}.wav",
                })
            except Exception as exc:  # noqa: BLE001
                preflight_errors.append(f"{cid}-{role_id}: {exc}")

    for fb in FEEDBACK_CLIPS:
        try:
            plain, stress = fb["text"], fb["stress"]
            errs = validate_stress_marked(stress)
            if errs:
                raise ValueError("; ".join(errs[:5]))
            if stress.replace("+", "") != plain:
                raise ValueError(f"stress без + != plain: {stress!r} vs {plain!r}")
            t_tts = make_tts_text(stress)
            jobs.append({
                "key": fb["id"], "group": "feedback",
                "plain": plain, "stress": stress, "tts": t_tts,
                "ssml": ssml(t_tts, FEEDBACK_RATE), "rate": FEEDBACK_RATE,
                "rel": f"assets/audio/feedback/{fb['id']}.mp3", "wav": TMP_WAV / f"feedback-{fb['id']}.wav",
            })
        except Exception as exc:  # noqa: BLE001
            preflight_errors.append(f"feedback/{fb['id']}: {exc}")

    if preflight_errors:
        print("Ошибки предпроверки текстов (исправьте до синтеза):", file=sys.stderr)
        for e in preflight_errors:
            print("  -", e, file=sys.stderr)
        return 1
    print(f"preflight OK: {len(jobs)} клипов (карточки+отклики), голос {VOICE}, pack {PACK}", flush=True)

    # ---------- 2. Синтез через tts-kit speak.synth_silero (Silero v5.6, xenia) ----------
    sys.path.insert(0, str(KIT))
    import speak  # noqa: E402

    t0 = time.time()
    for idx, job in enumerate(jobs, 1):
        speak.synth_silero(job["ssml"], VOICE, job["wav"], ssml=True)
        if not job["wav"].exists() or job["wav"].stat().st_size < 2000:
            raise RuntimeError(f"пустой WAV после синтеза: {job['wav']}")
        pad_wav(job["wav"], PAD_BEFORE, PAD_AFTER)
        if idx % 50 == 0 or idx == len(jobs):
            print(f"synth {idx}/{len(jobs)} in {time.time()-t0:.1f}s", flush=True)

    # ---------- 3. WAV → MP3 (ffmpeg) ----------
    tc = time.time()
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(convert_one, job["wav"], ROOT / job["rel"]): job["key"] for job in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            fut.result()
            if i % 100 == 0 or i == len(futs):
                print(f"mp3 {i}/{len(futs)} in {time.time()-tc:.1f}s", flush=True)

    # ---------- 4. Манифесты ----------
    card_manifest = {}
    feedback_manifest = {}
    for job in jobs:
        wav = job["wav"]
        mp3 = ROOT / job["rel"]
        if not mp3.exists() or mp3.stat().st_size < 800:
            raise RuntimeError(f"missing/empty mp3: {mp3}")
        wdur = round(wav_duration(wav), 3)
        base = {
            "text": job["plain"],
            "spokenText": job["stress"],
            "ttsText": job["tts"],
            "ssml": job["ssml"],
            "voice": VOICE,
            "pack": PACK,
            "engine": ENGINE,
            "rate": job["rate"],
            "sampleRate": SAMPLE_RATE,
            "padMs": {"before": int(PAD_BEFORE * 1000), "after": int(PAD_AFTER * 1000)},
            "durationSec": wdur,
            "bytes": mp3.stat().st_size,
            "sha256": hashlib.sha256(mp3.read_bytes()).hexdigest(),
            "wavDurationSec": wdur,
            "format": "mp3 64kbps 44.1kHz mono",
            "file": job["rel"],
        }
        if job["group"] == "card":
            card_manifest[job["key"]] = {"key": job["key"], **base}
        else:
            feedback_manifest[job["key"]] = {"id": job["key"], **base}

    if len(card_manifest) != len(cards) * 4:
        raise RuntimeError(f"card clips {len(card_manifest)} != {len(cards) * 4}")
    if len(feedback_manifest) != len(FEEDBACK_CLIPS):
        raise RuntimeError(f"feedback clips {len(feedback_manifest)} != {len(FEEDBACK_CLIPS)}")

    MANIFEST.write_text(json.dumps({
        "meta": {
            "voice": VOICE,
            "voiceTitle": "Xenia — голос №1 в tts-kit (Silero v5.6)",
            "pack": PACK,
            "packId": PACK_ID,
            "engine": "silero v5.6 (v5_6_ru)",
            "synthesis": "tts-kit speak.synth_silero, SSML <prosody rate>, ручные ударения «+» и дополнительные гласные (scripts/tts_ru.py)",
            "format": "mp3 64kbps 44.1kHz mono (source WAV 48kHz mono 16-bit)",
            "roleRate": ROLE_RATE,
            "titleRate": TITLE_RATE,
            "validation": {
                "schemaVersion": "2.0.0",
                "padding": {"beforeMs": int(PAD_BEFORE * 1000), "afterMs": int(PAD_AFTER * 1000)},
                "clips": len(card_manifest),
                "feedbackClips": len(feedback_manifest),
                "rolesWithoutPrefixDuplication": sum(1 for c in cards for r in c["roles"].values() if r.get("rolePrefixSuppressed")),
            },
            "padding": {"beforeMs": int(PAD_BEFORE * 1000), "afterMs": int(PAD_AFTER * 1000)},
            "clips": len(card_manifest),
            "note": "Аудио-пак 2, голос xenia: ударения вручную знаком + перед ударной гласной, окончания/ударные гласные дополнительно растянуты (доп. гласные), SSML-замедление; роли, начинающиеся со слова «самка/самец/детёныш», озвучены без повтора роли («Самка носорога.»).",
            "wavIntermediates": "временная папка ОС (в комплект не входит, скриптом не удаляется)",
        },
        "clips": card_manifest,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    FEEDBACK_MANIFEST.write_text(json.dumps({
        "meta": {
            "voice": VOICE, "pack": PACK, "packId": PACK_ID, "engine": "silero v5.6 (v5_6_ru)",
            "rate": FEEDBACK_RATE, "clips": len(feedback_manifest),
            "synthesis": "tts-kit speak.synth_silero, SSML, ручные ударения и доп. гласные",
        },
        "clips": feedback_manifest,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    total_mb = sum(m["bytes"] for m in card_manifest.values()) / 1024 / 1024
    print(f"DONE: cards {len(card_manifest)} + feedback {len(feedback_manifest)} clips, {total_mb:.2f} MB, elapsed {time.time()-t0:.1f}s; WAV kept at {TMP_WAV}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
