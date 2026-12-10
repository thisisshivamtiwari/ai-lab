# Post kit: indic-token-tax (10 Dec 2026)

**The one finding:** Chariot open-sourced Indic Shift, a tokenizer that lets ten Indian scripts share one set of
letter symbols. I counted tokens for the same 9,600 sentences (960 each in Hindi, Marathi, Bengali, Punjabi,
Gujarati, Tamil, Telugu, Kannada, Malayalam and Urdu) with five tokenizers. Indic Shift 262K was the cheapest in
all ten languages: 464k tokens against 740k for OpenAI's o200k, 1.6x fewer, and it cost nothing extra on English.
That is less than the 2.5x Chariot reports, on a different set with only the ten biggest languages. Qwen3 needed
2.34M. The catch is in serving: decode its tokens one at a time and the spaces between words disappear
(48 of 9,600 sentences came out right); its own stream decoder got all 9,600 right.

**Everyday analogy:** a taxi meter that charges by the word piece. The same trip in Tamil used to cost almost
twice the English fare; with this tokenizer it costs about 1.15x.

**3 facts with sources**
1. Chariot, "Indic Shift: One Vocabulary for India's Languages" (2 Dec 2026): Apache 2.0 byte-level BPE tokenizer,
   262K and 131K, ten Brahmic scripts mapped to shared letter symbols with exact reversible decoding; claims 2.5x
   fewer tokens than o200k and 1.73 tokens a word on IN22-Gen (22 languages).
   Source: https://chariot.in/news/indic-shift/ ; code: https://github.com/Chariot-AI/indic-shift
2. Independent coverage, 10 Dec 2026: Analytics India Magazine on the open-source release and the vendor's
   comparisons (1.4x fewer than Sarvam-105B, 5x fewer than Llama 3.1 and Qwen3).
   Source: https://analyticsindiamag.com/ai-news/chariot-open-sources-indic-shift-to-reduce-token-use-across-22-indian-languages
3. Our test (WMT24++, 960 sentences x 10 languages, one run, tokenizers are deterministic): total tokens o200k
   740k, Qwen3 2,339k, Sarvam-1 861k (331k of it Urdu), Indic Shift 131K 514k, 262K 464k; English originals 404k
   in o200k. Per language 262K vs o200k: 1.29x (Urdu) to 2.02x (Punjabi) fewer. Byte-exact round trip: all five
   except Qwen3, which normalises 1,226 translations to Unicode NFC.
   Source: this folder's README and results/summary.json.

**Visual:** media/token_tax.png (one bar per tokenizer, dashed line at the English originals).

**Repo:** https://github.com/thisisshivamtiwari/ai-lab/tree/main/2026-12-10-indic-token-tax

**Honest limit:** one public set, ten of the 22 languages, formal text only (no Hinglish, romanised text, chat or
code). We counted tokens; whether a model trained with this tokenizer is better is Chariot's other claim and
needs a trained model.

**Why it matters:** tokens are both the bill and the context window. Anyone building for Indian-language users
pays the token tax on every call; a tokenizer is the cheapest place to cut it, but only if the serving stack
decodes it the way the package says.
