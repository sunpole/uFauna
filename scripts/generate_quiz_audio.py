#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Generate audio for all 816 quiz question prompts — АУДИО-ПАК 2, голос xenia (Silero v5.6, tts-kit).

Текст вопросов: ручные ударения «+» из data/ru_stress.json + дополнительные гласные (scripts/tts_ru.py)
+ SSML-замедление <prosody rate="...">. Синтез через tts-kit speak.synth_silero.
WAV intermediates → TMP_WAV (kept, not deleted); MP3 → assets/audio/quiz/<question-id>.mp3.

Run with the Python interpreter of your tts-kit environment:
    <tts-kit>/venv/Scripts/python.exe scripts/generate_quiz_audio.py
Environment:
    TTS_KIT_DIR  path to tts-kit (default: ~/Tools/tts-kit)
    UFAUNA_TMP   folder for WAV intermediates (default: OS temp/ufauna_quiz_wav); kept, not deleted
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
    VOICE, PACK, PACK_ID, ENGINE, QUIZ_RATE,
    stress_text, make_tts_text, ssml,
)

KIT = Path(os.environ.get("TTS_KIT_DIR", str(Path.home() / "Tools" / "tts-kit")))
TMP_WAV = Path(os.environ.get("UFAUNA_TMP", str(Path(tempfile.gettempdir()) / "ufauna_quiz_wav")))
OUT_DIR = ROOT / "assets" / "audio" / "quiz"
QUESTIONS = ROOT / "export" / "questions.json"
MANIFEST = ROOT / "data" / "quiz_audio_manifest.json"
OUT_DIR_REL = "assets/audio/quiz"

PAD_BEFORE = 0.06
PAD_AFTER = 0.14
SR = 48000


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
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
        "-codec:a", "libmp3lame", "-b:a", "64k", "-ar", "44100", "-ac", "1", str(tmp),
    ], check=True)
    os.replace(tmp, mp3)


def main() -> int:
    data = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    qs = data["questions"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_WAV.mkdir(parents=True, exist_ok=True)

    # ---------- 1. Предпроверка текстов (до загрузки модели) ----------
    jobs = []
    errors = []
    for q in qs:
        qid = q["id"]
        plain = q["prompt"]
        try:
            st = stress_text(plain)
            if st.replace("+", "") != plain:
                raise ValueError(f"stress без + != prompt: {st!r} vs {plain!r}")
            vt = make_tts_text(st)
            jobs.append({
                "id": qid, "q": q, "plain": plain, "stress": st, "tts": vt,
                "ssml": ssml(vt, QUIZ_RATE), "rate": QUIZ_RATE,
                "rel": f"{OUT_DIR_REL}/{qid}.mp3", "wav": TMP_WAV / f"{qid}.wav",
            })
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{qid}: {plain!r}: {exc}")
    if errors:
        print("Ошибки предпроверки текстов вопросов:", file=sys.stderr)
        for e in errors[:60]:
            print("  -", e, file=sys.stderr)
        if len(errors) > 60:
            print(f"  ... и ещё {len(errors) - 60}", file=sys.stderr)
        return 1
    print(f"preflight OK: {len(jobs)} вопросов, голос {VOICE}, pack {PACK}, rate {QUIZ_RATE}", flush=True)

    # ---------- 2. Синтез ----------
    sys.path.insert(0, str(KIT))
    import speak  # noqa: E402

    ts = time.time()
    for i, job in enumerate(jobs, 1):
        speak.synth_silero(job["ssml"], VOICE, job["wav"], ssml=True)
        if not job["wav"].exists() or job["wav"].stat().st_size < 2000:
            raise RuntimeError(f"пустой WAV после синтеза: {job['wav']}")
        pad_wav(job["wav"], PAD_BEFORE, PAD_AFTER)
        if i % 100 == 0 or i == len(jobs):
            print(f"synth {i}/{len(jobs)} in {time.time()-ts:.1f}s", flush=True)

    # ---------- 3. MP3 ----------
    tc = time.time()
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(convert_one, job["wav"], ROOT / job["rel"]): job["id"] for job in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            fut.result()
            if i % 150 == 0 or i == len(futs):
                print(f"mp3 {i}/{len(futs)} in {time.time()-tc:.1f}s", flush=True)

    # ---------- 4. Манифест ----------
    manifest = {}
    for job in jobs:
        qid = job["id"]
        wav = job["wav"]
        mp3 = ROOT / job["rel"]
        if not mp3.exists() or mp3.stat().st_size < 800:
            raise RuntimeError(f"missing/empty mp3 {mp3}")
        wdur = round(wav_duration(wav), 3)
        manifest[qid] = {
            "id": qid,
            "prompt": job["plain"],
            "spokenText": job["stress"],
            "ttsText": job["tts"],
            "ssml": job["ssml"],
            "file": job["rel"],
            "voice": VOICE,
            "pack": PACK,
            "engine": ENGINE,
            "rate": job["rate"],
            "durationSec": wdur,
            "bytes": mp3.stat().st_size,
            "sha256": hashlib.sha256(mp3.read_bytes()).hexdigest(),
            "wavDurationSec": wdur,
            "format": "mp3 64kbps 44.1kHz mono",
        }
    if len(manifest) != len(qs):
        raise RuntimeError(f"quiz clips {len(manifest)} != questions {len(qs)}")

    MANIFEST.write_text(json.dumps({
        "meta": {
            "voice": VOICE,
            "voiceTitle": "Xenia — голос №1 в tts-kit (Silero v5.6)",
            "pack": PACK,
            "packId": PACK_ID,
            "engine": "silero v5.6 (v5_6_ru)",
            "synthesis": "tts-kit speak.synth_silero, SSML <prosody rate>, ручные ударения «+» (data/ru_stress.json) и дополнительные гласные (scripts/tts_ru.py)",
            "format": "mp3 64kbps 44.1kHz mono (source WAV 48kHz mono 16-bit)",
            "rate": QUIZ_RATE,
            "clips": len(manifest),
            "sourceQuestions": len(qs),
            "note": "Аудио-пак 2, голос xenia: тексты вопросов размечены ручными ударениями «+» и доп. гласными (окончания/ударные гласные), SSML-замедление; ответы и варианты используют ролевые аудио из assets/audio/ (без дублей «самка: самка»).",
            "wavIntermediates": "временная папка ОС (в комплект не входит, скриптом не удаляется)",
        },
        "clips": manifest,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    total_mb = sum(m["bytes"] for m in manifest.values()) / 1024 / 1024
    print(f"DONE: {len(manifest)} quiz clips, {total_mb:.2f} MB, elapsed {time.time()-ts:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
