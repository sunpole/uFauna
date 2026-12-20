#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Generate all audio with Silero v5.6, voice kseniya (voice #2), 408 role captions + 136 title clips.
Uses explicit stress markers (+ before stressed vowel), slower SSML rate for clear articulation,
full caption phrases (so TTS never swallows word endings in isolation) and small silence padding.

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
KIT = Path(os.environ.get("TTS_KIT_DIR", str(Path.home() / "Tools" / "tts-kit")))
SILERO_DIR = KIT / "models" / "silero"
VENV_SITE = KIT / "venv" / "Lib" / "site-packages"
TMP_WAV = Path(os.environ.get("UFAUNA_TMP", str(Path(tempfile.gettempdir()) / "ufauna_card_wav")))
OUT_DIR = ROOT / "assets" / "audio"
MANIFEST = ROOT / "data" / "audio_manifest.json"
LEXICON = ROOT / "data" / "lexicon.json"

VOICE = "kseniya"
ENGINE = "silero v5.6 (v5_6_ru)"
SAMPLE_RATE = 48000
ROLE_RATE = "90%"
TITLE_RATE = "95%"
PAD_BEFORE = 0.06
PAD_AFTER = 0.14


def ssml(text: str, rate: str) -> str:
    return f'<speak><prosody rate="{rate}">{text}</prosody></speak>'


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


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
    # Промежуточные WAV сохраняются в Temp (не удаляем без протокола удаления OpenCode).
    TMP_WAV.mkdir(parents=True, exist_ok=True)

    os.chdir(str(SILERO_DIR))
    sys.path.insert(0, str(VENV_SITE))
    import warnings
    warnings.filterwarnings("ignore")
    import numpy as np
    import torch
    from silero import silero_tts

    torch.set_num_threads(max(4, min(12, (os.cpu_count() or 8) - 2)))
    t_load = time.time()
    model, _ = silero_tts(language="ru", speaker="v5_6_ru")
    common = dict(speaker=VOICE, sample_rate=SAMPLE_RATE, put_accent=True, put_stress_homo=True, put_yo=True, put_yo_homo=True)
    print(f"model loaded in {time.time()-t_load:.1f}s; speakers={model.speakers}", flush=True)

    jobs = []  # (key, text_ssml_plain, rate, relative_mp3, manifest dict)
    for card in cards:
        cid = card["id"]
        title = card["title"]
        jobs.append({
            "key": f"{cid}-title",
            "plain": f"{title}.",
            "ssml": ssml(f"{title}.", TITLE_RATE),
            "rel": f"assets/audio/{cid}-title.mp3",
        })
        for role_id in ("male", "female", "young"):
            r = card["roles"][role_id]
            jobs.append({
                "key": f"{cid}-{role_id}",
                "plain": r["audioBase"],
                "stressText": r["audioText"],
                "ssml": ssml(r["audioText"], ROLE_RATE),
                "rel": f"assets/audio/{cid}-{role_id}.mp3",
            })

    print(f"jobs: {len(jobs)}", flush=True)
    manifest = {}
    pad0 = np.zeros(int(PAD_BEFORE * SAMPLE_RATE), dtype=np.float32)
    pad1 = np.zeros(int(PAD_AFTER * SAMPLE_RATE), dtype=np.float32)
    t0 = time.time()
    for idx, job in enumerate(jobs, 1):
        wav_path = TMP_WAV / (job["key"] + ".wav")
        audio = model.apply_tts(ssml_text=job["ssml"], **common)
        if hasattr(audio, "numpy"):
            audio = audio.numpy()
        audio = np.concatenate([pad0, audio.astype(np.float32), pad1])
        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            w.writeframes(pcm.tobytes())
        manifest[job["key"]] = {
            "key": job["key"],
            "file": job["rel"],
            "text": job["plain"],
            "spokenText": job.get("stressText", job["plain"]),
            "voice": VOICE,
            "engine": ENGINE,
            "rate": TITLE_RATE if job["key"].endswith("-title") else ROLE_RATE,
            "sampleRate": SAMPLE_RATE,
            "padMs": {"before": int(PAD_BEFORE * 1000), "after": int(PAD_AFTER * 1000)},
            "durationSec": round(len(audio) / SAMPLE_RATE, 3),
            "_wav": str(wav_path),
        }
        if idx % 50 == 0 or idx == len(jobs):
            print(f"synth {idx}/{len(jobs)} in {time.time()-t0:.1f}s", flush=True)

    # Convert WAV -> MP3 in parallel (ffmpeg), then verify and finalize manifest.
    t_conv = time.time()
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {}
        for job in jobs:
            key = job["key"]
            mp3_path = ROOT / manifest[key]["file"]
            fut = ex.submit(convert_one, Path(manifest[key]["_wav"]), mp3_path)
            futs[fut] = key
        for i, fut in enumerate(as_completed(futs), 1):
            key = futs[fut]
            fut.result()
            if i % 100 == 0 or i == len(futs):
                print(f"mp3 {i}/{len(futs)} in {time.time()-t_conv:.1f}s", flush=True)

    # Finalize manifest with file sizes/hashes and verify durations via ffprobe-less (use wave durations for sanity).
    for key, m in manifest.items():
        wav = Path(m.pop("_wav"))
        mp3 = ROOT / m["file"]
        if not mp3.exists() or mp3.stat().st_size < 2000:
            raise RuntimeError(f"missing/empty mp3: {mp3}")
        m["bytes"] = mp3.stat().st_size
        m["sha256"] = hashlib.sha256(mp3.read_bytes()).hexdigest()
        m["wavDurationSec"] = round(wav_duration(wav), 3)
        m["format"] = "mp3 64kbps 44.1kHz mono"
    MANIFEST.write_text(json.dumps({
        "meta": {
            "voice": VOICE,
            "engine": ENGINE,
            "format": "mp3 64kbps 44.1kHz mono (source WAV 48kHz mono 16-bit)",
            "roleRate": ROLE_RATE,
            "titleRate": TITLE_RATE,
            "padding": {"beforeMs": int(PAD_BEFORE * 1000), "afterMs": int(PAD_AFTER * 1000)},
            "clips": len(manifest),
            "note": "Ударения расставлены вручную знаком + перед ударной гласной; озвучены полные подписи (роль + слово), чтобы модель не «проглатывала» окончания.",
            "wavIntermediates": "временная папка ОС (в комплект не входит, скриптом не удаляется)",
        },
        "clips": manifest,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DONE: {len(manifest)} clips, total {sum(m['bytes'] for m in manifest.values())/1024/1024:.2f} MB, elapsed {time.time()-t0:.1f}s; WAV intermediates kept at {TMP_WAV}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
