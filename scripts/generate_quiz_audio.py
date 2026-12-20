#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Generate audio for all 816 quiz question prompts with Silero v5.6, voice kseniya.
Writes WAV intermediates to a temp folder (kept, not deleted) and final MP3 to
assets/audio/quiz/<question-id>.mp3 + data/quiz_audio_manifest.json.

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
KIT = Path(os.environ.get("TTS_KIT_DIR", str(Path.home() / "Tools" / "tts-kit")))
SILERO_DIR = KIT / "models" / "silero"
VENV_SITE = KIT / "venv" / "Lib" / "site-packages"
TMP_WAV = Path(os.environ.get("UFAUNA_TMP", str(Path(tempfile.gettempdir()) / "ufauna_quiz_wav")))
OUT_DIR = ROOT / "assets" / "audio" / "quiz"
QUESTIONS = ROOT / "export" / "questions.json"
MANIFEST = ROOT / "data" / "quiz_audio_manifest.json"
VOICE = "kseniya"
ENGINE = "silero v5.6 (v5_6_ru)"
RATE = "90%"
SR = 48000
PAD_BEFORE = 0.06
PAD_AFTER = 0.14


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def convert_one(wav: Path, mp3: Path) -> None:
    tmp = mp3.with_suffix(".tmp.mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-codec:a", "libmp3lame", "-b:a", "64k", "-ar", "44100", "-ac", "1", str(tmp)], check=True)
    os.replace(tmp, mp3)


def main() -> int:
    data = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    qs = data["questions"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_WAV.mkdir(parents=True, exist_ok=True)

    os.chdir(str(SILERO_DIR))
    sys.path.insert(0, str(VENV_SITE))
    import warnings
    warnings.filterwarnings("ignore")
    import numpy as np
    import torch
    from silero import silero_tts

    torch.set_num_threads(max(4, min(12, (os.cpu_count() or 8) - 2)))
    t0 = time.time()
    model, _ = silero_tts(language="ru", speaker="v5_6_ru")
    common = dict(speaker=VOICE, sample_rate=SR, put_accent=True, put_stress_homo=True, put_yo=True, put_yo_homo=True)
    print(f"model loaded in {time.time()-t0:.1f}s; jobs={len(qs)}", flush=True)
    pad0 = np.zeros(int(PAD_BEFORE * SR), dtype=np.float32)
    pad1 = np.zeros(int(PAD_AFTER * SR), dtype=np.float32)
    manifest = {}
    ts = time.time()
    for i, q in enumerate(qs, 1):
        qid = q["id"]
        text = q["prompt"]
        ssml = f'<speak><prosody rate="{RATE}">{text}</prosody></speak>'
        wav_path = TMP_WAV / f"{qid}.wav"
        audio = model.apply_tts(ssml_text=ssml, **common)
        if hasattr(audio, "numpy"):
            audio = audio.numpy()
        audio = np.concatenate([pad0, audio.astype(np.float32), pad1])
        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
        rel = f"assets/audio/quiz/{qid}.mp3"
        manifest[qid] = {
            "id": qid, "prompt": text, "file": rel, "voice": VOICE, "engine": ENGINE, "rate": RATE,
            "durationSec": round(len(audio) / SR, 3), "_wav": str(wav_path),
        }
        if i % 100 == 0 or i == len(qs):
            print(f"synth {i}/{len(qs)} in {time.time()-ts:.1f}s", flush=True)

    tc = time.time()
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(convert_one, Path(m["_wav"]), ROOT / m["file"]): qid for qid, m in manifest.items()}
        for i, fut in enumerate(as_completed(futs), 1):
            fut.result()
            if i % 150 == 0 or i == len(futs):
                print(f"mp3 {i}/{len(futs)} in {time.time()-tc:.1f}s", flush=True)

    for qid, m in manifest.items():
        wav = Path(m.pop("_wav"))
        mp3 = ROOT / m["file"]
        if not mp3.exists() or mp3.stat().st_size < 1500:
            raise RuntimeError(f"missing/empty mp3 {mp3}")
        m["bytes"] = mp3.stat().st_size
        m["sha256"] = hashlib.sha256(mp3.read_bytes()).hexdigest()
        m["wavDurationSec"] = round(wav_duration(wav), 3)
        m["format"] = "mp3 64kbps 44.1kHz mono"
    MANIFEST.write_text(json.dumps({
        "meta": {
            "voice": VOICE, "engine": ENGINE, "format": "mp3 64kbps 44.1kHz mono (source WAV 48kHz mono 16-bit)",
            "rate": RATE, "clips": len(manifest), "sourceQuestions": len(qs),
            "note": "Озвучены тексты вопросов из questions.json (полные фразы, знак вопроса в конце — вопросительная интонация). Ударения ставит встроенный акцентор Silero; ответы и варианты используют уже проверенные ролевые аудио с ручными ударениями.",
            "wavIntermediates": "временная папка ОС (в комплект не входит, скриптом не удаляется)",
        },
        "clips": manifest,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DONE: {len(manifest)} clips, {sum(m['bytes'] for m in manifest.values())/1024/1024:.2f} MB, elapsed {time.time()-t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
