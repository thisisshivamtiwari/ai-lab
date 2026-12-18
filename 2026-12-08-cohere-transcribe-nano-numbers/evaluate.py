"""Score results/transcripts.jsonl with the 19 Nov written rule and draw the chart against the 19 Nov results.

written: every fact in items.py must appear in a form a person would type (digits and symbols), in the raw transcript,
lowercased, with spaces, thousands commas and full stops (not decimal points) removed. The rule, the overrides and
the two unspoken sentences are copied from ../2026-11-19-asr-number-writing/evaluate.py (with its 18 Dec 2026 fix:
each form must match whole tokens, so "15m" no longer passes inside "15 meters"), so the four
transcribers in the chart are scored by one scorer on one set of clips. The 19 Nov numbers are read from that
folder's results/summary.json, not re-run.

Writes results/summary.json and media/written.png.

    uv run evaluate.py
"""
import json
import re
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from items import ITEMS

HERE = Path(__file__).parent
PRIOR = HERE.parent / "2026-11-19-asr-number-writing" / "results" / "summary.json"
CONDITIONS = {"nano-verbatim": "Cohere Transcribe 2 Nano (0.45B), verbatim",
              "nano-clean": "Cohere Transcribe 2 Nano (0.45B), clean"}
PRIOR_CONDITIONS = {"rumble-digits-on": "Rumble-2-Flash (0.5B), digits on (19 Nov)",
                    "whisper-turbo": "Whisper large-v3-turbo (0.8B) (19 Nov)"}
AUDIOS = ["clean", "noisy"]
NUMBER_WORDS = re.compile(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|eighteen|twenty|"
                          r"thirty|forty|fifty|sixty|hundred|thousand|million|billion|point|quarter|half|o'clock)\b")
OVERRIDES = {
    4: [["14th of February", "February 14th", "14 February", "February 14", "14/02"], ["2027"]],
    10: [["18:00", "18.00", "1800", "6pm"], ["UK"]],
    16: [["QX7-42B", "QX742B"]],
    11: [["2h", "2 hours", "2 hrs"], ["15m", "15 minutes", "15 min"]],
    20: [["5 km", "5 kilometres", "5 kilometers"]],
    25: [["3-7", "3–7", "3 to 7"]],
    26: [["101-110", "101–110", "101 to 110"], ["1st floor", "first floor"]],
    29: [["API"], ["JSON"], ["HTTPS"]],
    30: [["ETA"], ["approx", "approximately"], ["10 min", "10 minutes"]],
    22: [["2.4 GB", "2.4 gigabytes", "2.4 gigabyte", "2.4 gig"]],  # "gig" used to pass "gigabyte" as a prefix
}
UNSPOKEN = {15, 25}


def flat(text):
    text = re.sub(r"(?<=\d),(?=\d)", "", text.lower()).replace("a.m.", "am").replace("p.m.", "pm")
    return re.sub(r"\.(?!\d)", "", text)


def found(form, text):
    """True when `form` appears in flat `text` as whole tokens. Spaces inside it are optional, but it can't start or
    end inside a longer word or number: "15m" doesn't match "15 meters", "5 km" doesn't match "35 km" and "1800"
    doesn't match "$1800" (fixed 18 Dec 2026; before, spaces were removed first and any substring counted)."""
    f = flat(form).replace(" ", "")
    before = r"(?<![a-z])" if f[0].isalpha() else r"(?<![\d$£€])" if f[0].isdigit() else ""
    after = r"(?![a-z])" if f[-1].isalpha() else r"(?!\d)" if f[-1].isdigit() else ""
    return re.search(before + r"\s*".join(map(re.escape, f)) + after, text) is not None


def written_forms(no):
    if no in OVERRIDES:
        return OVERRIDES[no]
    facts = []
    for forms in ITEMS[no][2]:
        keep = [f for f in forms if not NUMBER_WORDS.search(f.lower()) and not re.fullmatch(r"([A-Z] )+[A-Z]", f)]
        facts.append(keep or forms)
    return facts


def score(row):
    category, text, facts = ITEMS[row["no"]]
    raw = flat(row["heard"])
    written = [f[0] for f in written_forms(row["no"]) if not any(found(form, raw) for form in f)]
    return {**row, "category": category, "text": text, "written": not written, "missed_written": written}


def tally(rows):
    return {"passed": sum(r["written"] for r in rows), "n": len(rows)}


def main():
    rows = [score(json.loads(line)) for line in (HERE / "results" / "transcripts.jsonl").open()]
    by = defaultdict(list)
    for r in rows:
        by[(r["condition"], r["audio"])].append(r)
    prior = json.loads(PRIOR.read_text())
    written = {c: {a: tally(by[(c, a)]) for a in AUDIOS} for c in CONDITIONS}
    without = {c: {a: tally([r for r in by[(c, a)] if r["no"] not in UNSPOKEN]) for a in AUDIOS} for c in CONDITIONS}
    for c in PRIOR_CONDITIONS:
        written[c] = prior["written"][c]
        without[c] = prior["written_without_unspoken"][c]
    # where the two modes differ on the same clip
    pairs = defaultdict(dict)
    for r in rows:
        pairs[(r["audio"], r["voice"], r["no"])][r["condition"]] = r
    differ = [{"audio": a, "voice": v, "text": ITEMS[n][1], "verbatim": p["nano-verbatim"]["heard"],
               "clean": p["nano-clean"]["heard"]}
              for (a, v, n), p in sorted(pairs.items()) if len(p) == 2 and p["nano-verbatim"]["heard"] != p["nano-clean"]["heard"]]
    summary = {
        "setup": "the 19 Nov clips: 36 sentences x 3 macOS say voices (Daniel en_GB, Samantha en_US, Karen en_AU) = 108 "
                 "clips, each clean and with white noise at 5 dB SNR; Cohere Transcribe 2 Nano via transformers main "
                 "(4dd334ed329f) / torch 2.15.0, fp32, greedy, language=en, one run per mode; Rumble and Whisper rows "
                 "copied from the 19 Nov summary (same clips, same scorer); one MacBook (Apple silicon, 8 GB)",
        "written": written,
        "written_without_unspoken": without,
        "seconds_per_clip": {c: round(sum(r["seconds"] for r in rows if r["condition"] == c) /
                                      max(1, sum(r["condition"] == c for r in rows)), 2) for c in CONDITIONS},
        "device": rows[0].get("device") if rows else None,
        "mode_differences": {"n": len(differ), "of": sum(len(p) == 2 for p in pairs.values()), "clips": differ},
        "written_failures": [{k: r[k] for k in ("condition", "audio", "voice", "text", "heard", "missed_written")}
                             for r in rows if not r["written"]],
    }
    (HERE / "results" / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))

    order = ["nano-verbatim", "nano-clean", "rumble-digits-on", "whisper-turbo"]
    labels = {**CONDITIONS, **PRIOR_CONDITIONS}
    colours = {"nano-verbatim": "#1b4965", "nano-clean": "#5fa8d3", "rumble-digits-on": "#bbbbbb", "whisper-turbo": "#dddddd"}
    fig, ax = plt.subplots(figsize=(9, 5.4))
    width = 0.2
    for i, c in enumerate(order):
        values = [100 * without[c][a]["passed"] / without[c][a]["n"] for a in AUDIOS]
        xs = [x + (i - 1.5) * width for x in range(len(AUDIOS))]
        ax.bar(xs, values, width, color=colours[c], edgecolor="white", label=labels[c])
        for x, v in zip(xs, values):
            ax.text(x, v + 1, f"{v:.0f}", ha="center", fontsize=8)
    ax.set_xticks(range(len(AUDIOS)), ["clean speech", "white noise, 5 dB SNR"])
    ax.set_ylabel("sentences with every number written right (%)")
    ax.set_ylim(0, 110)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=8.5)
    ax.set_title("Prices, dates, times and codes: does Cohere Transcribe 2 Nano write them right?\n"
                 "our small test: 34 sentences x 3 synthetic macOS voices, n=102 per bar, same clips as 19 Nov\n"
                 "right = written the way a person would type it (£45, 07:45, QX7-42B)", fontsize=10)
    fig.tight_layout()
    fig.savefig(HERE / "media" / "written.png", dpi=160)
    print(json.dumps({"written": written, "without_unspoken": without, "seconds": summary["seconds_per_clip"],
                      "mode_differences": summary["mode_differences"]["n"]}))


if __name__ == "__main__":
    main()
