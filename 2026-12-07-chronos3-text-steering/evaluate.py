"""Score the forecasts against the simulated truths and draw media/steering.png.

    uv run evaluate.py      # prints the tables, writes results/summary.json and media/steering.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from chronos.chronos3.text import ForecastTexts

RES = Path("results")


def main() -> None:
    fc = pd.read_parquet(RES / "forecasts.parquet")
    fc["date"] = fc.timestamp.dt.strftime("%Y-%m-%d")
    scen = {(r["item_id"], r["scenario"]): r for r in json.load(open("data/scenarios.json"))}
    rows = []
    for (item, name), r in scen.items():
        truth = pd.Series(r["truth"], index=r["horizon_dates"])
        aff = r["affected_days"] or r["horizon_dates"]  # irrelevant: whole window
        for cond in ["none", name]:
            f = fc[(fc.item_id == item) & (fc.scenario == cond)].set_index("date")
            med = f["0.5"].reindex(truth.index)
            lo, hi = f["0.1"].reindex(truth.index), f["0.9"].reindex(truth.index)
            err = (med - truth).abs()
            rows.append({
                "item": item, "business": r["business"], "scenario": name, "condition": "with text" if cond != "none" else "no text",
                "mae_window": err.mean(), "mae_affected": err[aff].mean(),
                "mape_affected": (err[aff] / truth[aff]).mean() * 100,
                "cover80_affected": ((truth[aff] >= lo[aff]) & (truth[aff] <= hi[aff])).mean() * 100,
            })
    tab = pd.DataFrame(rows)
    summary = tab.groupby(["scenario", "condition"])[["mae_window", "mae_affected", "mape_affected", "cover80_affected"]].mean().round(1)
    print(summary)
    # irrelevant text: how far did the forecast move from the no-text forecast?
    none = fc[fc.scenario == "none"].set_index(["item_id", "date"])["0.5"]
    irr = fc[fc.scenario == "irrelevant"].set_index(["item_id", "date"])["0.5"]
    moved = (irr - none.reindex(irr.index)).abs()
    print("\nirrelevant text: mean |median with text - median no text| =", round(moved.mean(), 2),
          "max =", round(moved.max(), 2))
    # what the translator produced
    stm = {}
    for name in ["pause", "promo", "irrelevant"]:
        ft = ForecastTexts.load(RES / f"texts_{name}.json")
        stm[name] = {"items": len(ft.items), "failures": ft.failures,
                     "statements_per_item": {k: len(v.statements) for k, v in ft.items.items()},
                     "types": sorted({s.type for v in ft.items.values() for s in v.statements}),
                     "episodes": sorted({s.episodes for v in ft.items.values() for s in v.statements})}
        print(f"\n{name}: {stm[name]['items']} translated, statements/item {stm[name]['statements_per_item']}, "
              f"types {stm[name]['types']}, episodes {stm[name]['episodes']}")
    calls = json.load(open(RES / "translator_calls.json"))
    print(f"\ntranslator calls: {len(calls)}, median {np.median([c['duration_ms'] for c in calls]) / 1000:.1f} s, "
          f"notional cost sum ${sum(c['cost_usd'] or 0 for c in calls):.2f}")
    json.dump({"summary": summary.reset_index().to_dict("records"), "per_item": tab.round(2).to_dict("records"),
               "irrelevant_move_mean": round(float(moved.mean()), 3), "irrelevant_move_max": round(float(moved.max()), 3),
               "translations": stm, "calls": len(calls)}, open(RES / "summary.json", "w"), indent=1)
    tab.round(2).to_csv(RES / "per_item.csv", index=False)
    draw(fc, scen)


def draw(fc: pd.DataFrame, scen: dict) -> None:
    item = "gym-s1"
    ctx = pd.read_parquet("data/series.parquet")
    ctx = ctx[ctx.item_id == item].tail(28)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), sharey=True)
    for ax, name in zip(axes, ["pause", "promo", "irrelevant"]):
        r = scen[(item, name)]
        dates = pd.to_datetime(r["horizon_dates"])
        ax.plot(ctx.timestamp, ctx.target, color="#555", lw=1.2, label="history (synthetic)")
        ax.plot(dates, r["truth"], "k--", lw=1.2, label="simulated truth")
        for cond, color, lab in [("none", "#1f77b4", "Chronos-3 no text"), (name, "#d62728", "Chronos-3 + text (Claude translator)")]:
            f = fc[(fc.item_id == item) & (fc.scenario == cond)]
            ax.plot(f.timestamp, f["0.5"], color=color, lw=2, label=lab)
            ax.fill_between(f.timestamp, f["0.1"], f["0.9"], color=color, alpha=0.12)
        for d in r["affected_days"]:
            ax.axvspan(pd.Timestamp(d) - pd.Timedelta(hours=12), pd.Timestamp(d) + pd.Timedelta(hours=12), color="#ffd166", alpha=0.25)
        ax.set_title({"pause": "Ads paused 10-14 Dec", "promo": "Promotion 12-14 Dec", "irrelevant": "Irrelevant note"}[name])
        ax.tick_params(axis="x", labelrotation=30, labelsize=8)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("daily enquiries (synthetic gym)")
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Chronos-3-small on CPU: one synthetic series, 14-day forecast with and without a sentence about next week", fontsize=11)
    fig.tight_layout()
    Path("media").mkdir(exist_ok=True)
    fig.savefig("media/steering.png", dpi=130)
    print("wrote media/steering.png")


if __name__ == "__main__":
    main()
