"""Side check: does clean mode do anything? The 216 number clips have no fillers, so both modes wrote the same text.

Three filler-laden sentences spoken by the same three macOS voices (9 clips), transcribed in both modes.
Writes results/fillers.json.

    uv run fillers.py
"""
import json
import subprocess
from pathlib import Path

import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

HERE = Path(__file__).parent
AUDIO = HERE / "results" / "filler-audio"
VOICES = ["Daniel", "Samantha", "Karen"]
MODEL = "CohereLabs/cohere-transcribe-2.0-nano"
SENTENCES = [
    "Um, the, the invoice total is, uh, £1,249.50 including VAT.",
    "So, er, your booking reference is, um, QX7-42B, I think, QX7-42B.",
    "The fee rose from, uh, from £45 to, let me see, £60.",
]


def speak(text, voice, out):
    aiff = out.with_suffix(".aiff")
    subprocess.run(["say", "-v", voice, "-o", str(aiff), text], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(aiff), "-ar", "16000", "-ac", "1", str(out)], check=True)
    aiff.unlink()


def main():
    AUDIO.mkdir(parents=True, exist_ok=True)
    processor = AutoProcessor.from_pretrained(MODEL)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = AutoModelForSpeechSeq2Seq.from_pretrained(MODEL, dtype=torch.float32).to(device).eval()
    rows = []
    for no, text in enumerate(SENTENCES):
        for voice in VOICES:
            wav = AUDIO / f"{no}-{voice}.wav"
            if not wav.exists():
                speak(text, voice, wav)
            row = {"no": no, "voice": voice, "text": text}
            for mode in ("verbatim", "clean"):
                inputs = processor.apply_transcription_request(str(wav), language="en", transcript_mode=mode)
                inputs = inputs.to(model.device, dtype=model.dtype)
                with torch.no_grad():
                    out = model.generate(**inputs, do_sample=False)
                row[mode] = processor.decode(out, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"])[0].strip()
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False))
    (HERE / "results" / "fillers.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
