# Post kit: cohere-transcribe-nano-numbers (8 Dec 2026)

> **Correction, 18 December 2026.** A scorer bug ("15m" matched "15 meters") was fixed and the saved transcripts re-scored: Nano 96 clean / 92 noisy (was 97 / 94), Rumble 96 / 92 (was 96 / 93), Whisper 99 / 87 (was 100 / 88). Nano is level with Rumble, not better in noise; see the README.

**The one finding:** Cohere's new 450M open speech-to-text (Transcribe 2 Nano, out 7 Dec, 912 MB, Apache 2.0) wrote
prices, dates, times and codes the way a person would type them on 97 of 102 clean clips and 94 of 102 noisy ones,
the same clips and scorer as my 19 Nov test. That is level with Whisper large-v3-turbo on clean speech (100) and
better in white noise (88), with a model a third the size. Its new "clean" mode (drops "um" and stutters) changed
nothing on the number clips: not one character differed across 216 clips. On 9 extra filler-stuffed clips it did
strip "um", "uh" and "the, the", but fillers around a price turned "£45" into "45 pounds" for two voices, in both modes.

**Everyday analogy:** word error rate counts wrong words. "£45" and "45 pounds" are one word apart, and that one word
is the difference between a booking a person can read and one they have to check.

**3 facts with sources**
1. Cohere Transcribe 2 (2B) and Transcribe 2 Nano (450M): Apache 2.0, 14 languages, word timestamps, verbatim and
   clean transcript modes; Cohere reports 4.39% and 5.22% English WER on the Open ASR Leaderboard's 7 public sets.
   Source: https://cohere.com/blog/transcribe-2 (7 Dec 2026); model card
   https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano
2. TechCrunch, 7 Dec 2026: Nano "can run on consumer devices"; Cohere says Transcribe 2 is the highest-ranked open
   model on the OpenASR leaderboard.
   Source: https://techcrunch.com/2026/12/07/cohere-updates-its-open-source-transcription-model-launches-a-nano-version/
3. Our test: 34 made-up sentences x 3 macOS voices, clean and with 5 dB white noise (n=102 per bar). Nano verbatim =
   Nano clean = 97 clean / 94 noise; Rumble-2-Flash 96 / 93; Whisper large-v3-turbo 100 / 88 (19 Nov rows, same clips).
   Misses: "the third of March" written in words, "45 British pounds" for a US voice, "QX7 negative 42B", "two H 15
   meters". Source: this folder's README and results/summary.json.

**Visual:** media/written.png (four bars per condition: Nano verbatim, Nano clean, Rumble, Whisper; clean speech vs
white noise).

**Repo:** https://github.com/thisisshivamtiwari/ai-lab/tree/main/2026-12-08-cohere-transcribe-nano-numbers

**Honest limit:** synthetic voices, one run, 102 clips per bar; gaps of a few sentences mean nothing. The filler
result is 2 voices on 1 sentence. The 2B model was not run (4.3 GB, over the lab's limit).

**Why it matters:** a voice front desk, a dictation app or a call summary lives or dies on the numbers it writes
down. Test the numbers, not the word error rate, and test them with the fillers real people say.
