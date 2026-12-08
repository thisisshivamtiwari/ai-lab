"""Transcribe the 19 Nov clips with Cohere Transcribe 2 Nano in verbatim and clean mode.

The 216 clips (36 sentences x 3 macOS `say` voices, clean and with white noise at 5 dB SNR) are the ones made on
19 Nov 2026 by ../2026-11-19-asr-number-writing/run.py, read from that folder so every transcriber in the
comparison heard exactly the same audio. Greedy decoding, language fixed to English, one run per mode.
Finished clips are skipped, so a cut-off run resumes.

    uv run run.py
"""
import json
import time
from pathlib import Path

import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

from items import ITEMS

HERE = Path(__file__).parent
AUDIO = HERE.parent / "2026-11-19-asr-number-writing" / "results" / "audio"
OUT = HERE / "results" / "transcripts.jsonl"
VOICES = ["Daniel", "Samantha", "Karen"]
MODEL = "CohereLabs/cohere-transcribe-2.0-nano"
MODES = ["verbatim", "clean"]


def done():
    if not OUT.exists():
        return set()
    return {(r["condition"], r["audio"], r["voice"], r["no"]) for r in map(json.loads, OUT.open())}


def write(row):
    with OUT.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def clips():
    for audio in ("clean", "noisy"):
        for voice in VOICES:
            for no in range(len(ITEMS)):
                yield audio, voice, no, AUDIO / f"{no:02d}-{voice}-{audio}.wav"


def main():
    missing = [w for *_, w in clips() if not w.exists()]
    if missing:
        raise SystemExit(f"{len(missing)} clips missing; run ../2026-11-19-asr-number-writing/run.py first")
    seen = done()
    processor = AutoProcessor.from_pretrained(MODEL)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = AutoModelForSpeechSeq2Seq.from_pretrained(MODEL, dtype=torch.float32).to(device).eval()
    print("device", device, "params", sum(p.numel() for p in model.parameters()))
    for mode in MODES:
        condition = f"nano-{mode}"
        for audio, voice, no, wav in clips():
            if (condition, audio, voice, no) in seen:
                continue
            start = time.time()
            inputs = processor.apply_transcription_request(str(wav), language="en", transcript_mode=mode)
            inputs = inputs.to(model.device, dtype=model.dtype)
            with torch.no_grad():
                out = model.generate(**inputs, do_sample=False)
            heard = processor.decode(out, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"])[0]
            row = {"condition": condition, "audio": audio, "voice": voice, "no": no, "heard": heard.strip(),
                   "seconds": round(time.time() - start, 3), "device": device}
            write(row)
            print(condition, audio, voice, no, repr(row["heard"]), row["seconds"])


if __name__ == "__main__":
    main()
