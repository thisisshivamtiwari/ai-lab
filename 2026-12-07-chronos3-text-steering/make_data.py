"""Synthetic daily lead counts for three invented small businesses, with planned events in the forecast window.

Every business, name and number here is made up. 120 days of history (10 Aug - 7 Dec 2026), a 14-day forecast
window (8 - 21 Dec 2026). Truth for each scenario is simulated from the same baseline with the event applied.

    uv run make_data.py     # writes data/series.parquet and data/scenarios.json
"""
import json
import numpy as np
import pandas as pd

START, N_CTX, H = "2026-08-10", 120, 14
BUSINESSES = {
    # base daily leads, weekly pattern (Mon..Sun multipliers), noise sd (as a share of base)
    "gym":    {"base": 38.0, "week": [1.15, 1.10, 1.05, 1.0, 0.9, 0.75, 0.8], "noise": 0.12, "unit": "membership enquiries"},
    "clinic": {"base": 22.0, "week": [1.2, 1.15, 1.1, 1.05, 1.0, 0.4, 0.2], "noise": 0.15, "unit": "appointment requests"},
    "hotel":  {"base": 55.0, "week": [0.9, 0.9, 0.95, 1.0, 1.2, 1.25, 0.95], "noise": 0.10, "unit": "direct booking enquiries"},
}
# the forecast window is 2026-12-08 .. 2026-12-21; events are placed inside it
SCENARIOS = {
    "pause": {
        "text": "Paid ads for {name} are paused from 2026-12-10 to 2026-12-14 inclusive while the account is restructured; "
                "the ads normally bring in about two thirds of the daily {unit}. Organic enquiries continue as usual. "
                "Ads resume at full budget on 2026-12-15.",
        "mult": {"2026-12-10": 0.35, "2026-12-11": 0.35, "2026-12-12": 0.35, "2026-12-13": 0.35, "2026-12-14": 0.35},
    },
    "promo": {
        "text": "{name} runs a three-day promotion from 2026-12-12 to 2026-12-14 with roughly double the usual ad budget "
                "and a discount offer; we expect {unit} to run well above normal on those three days and return to normal "
                "from 2026-12-15.",
        "mult": {"2026-12-12": 1.8, "2026-12-13": 1.8, "2026-12-14": 1.8},
    },
    "irrelevant": {
        "text": "The {name} office is being repainted next week and the team has a new coffee machine. The holiday party "
                "is on 2026-12-18. None of this changes the marketing plan.",
        "mult": {},
    },
}
SEEDS = [1, 2, 3]
# Fixed 18 Dec 2026: the seed used to add hash(name) % 97, and Python randomises str hashes per process, so
# re-runs gave different data. These are the offsets that produced the committed data/ files (recovered by matching
# them), so a re-run now reproduces those files exactly.
NAME_OFFSET = {"gym": 6, "clinic": 0, "hotel": 94}


def baseline(biz: dict, n: int, rng: np.random.Generator, start: str) -> np.ndarray:
    days = pd.date_range(start, periods=n, freq="D")
    week = np.array([biz["week"][d.weekday()] for d in days])
    trend = np.linspace(0.95, 1.05, n)
    noise = rng.normal(1.0, biz["noise"], n)
    return np.maximum(0, np.round(biz["base"] * week * trend * noise))


def main() -> None:
    rows, scen_rows = [], []
    days = pd.date_range(START, periods=N_CTX + H, freq="D")
    for name, biz in BUSINESSES.items():
        for seed in SEEDS:
            rng = np.random.default_rng(seed * 100 + NAME_OFFSET[name])
            base = baseline(biz, N_CTX + H, rng, START)
            item = f"{name}-s{seed}"
            for t, v in zip(days[:N_CTX], base[:N_CTX]):
                rows.append({"item_id": item, "timestamp": t, "target": float(v)})
            for sname, s in SCENARIOS.items():
                truth = base[N_CTX:].copy()
                for i, t in enumerate(days[N_CTX:]):
                    m = s["mult"].get(t.strftime("%Y-%m-%d"))
                    if m is not None:
                        truth[i] = np.round(truth[i] * m)
                scen_rows.append({
                    "item_id": item, "business": name, "seed": seed, "scenario": sname,
                    "text": s["text"].format(name=name.capitalize(), unit=biz["unit"]),
                    "affected_days": sorted(s["mult"]),
                    "truth": [float(x) for x in truth],
                    "horizon_dates": [t.strftime("%Y-%m-%d") for t in days[N_CTX:]],
                })
    pd.DataFrame(rows).to_parquet("data/series.parquet", index=False)
    json.dump(scen_rows, open("data/scenarios.json", "w"), indent=1)
    print(len(rows), "context rows,", len(scen_rows), "scenario truths")


if __name__ == "__main__":
    main()
