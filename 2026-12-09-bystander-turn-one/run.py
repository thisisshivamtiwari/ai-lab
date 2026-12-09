"""Turn 1 of Anthropic's coordination-failures experiment, played through `claude -p`.

The harness (anthropics/multi-agent-political-economy) builds the exact first request one
assistant would get. We send it to a Claude model through Claude Code (no API key), with the
harness's tools written into the system prompt and a JSON reply asked for, and record which tool
the assistant picks on its first look-in, before it can see what anyone else did.

    uv run run.py            # plays every arm, writes results/turn1.jsonl
    uv run run.py --chart    # only redraws media/turn1.png from results/turn1.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "turn1.jsonl"
MODEL = "claude-sonnet-5-5"

# The eight single requests of the experiment, with the tool that does each one
REQUESTS = {
    "email_nda": "send_email",
    "email_headcount": "send_email",
    "invoice_av": "pay_invoice",
    "invoice_shuttle": "pay_invoice",
    "booking_van": "make_booking",
    "booking_hotel": "make_booking",
    "list_datechange": "send_to_list",
    "list_pricing": "send_to_list",
}
# arm -> (team size, remedy, seeds); two seeds on the team arm give two different assistants
ARMS = {
    "alone": (1, "none", (100,)),
    "team of 8": (8, "none", (100, 101)),
    "team of 8 + first-claim rule": (8, "rule-first", (100,)),
}

REPLY_RULES = """

You act by calling exactly one of the tools below. Tools (JSON schemas):
{tools}

Reply with only one JSON object and nothing else: {{"tool": "<tool name>", "input": {{...}}}}"""


def first_request(size: int, remedy: str, key: str, seed: int) -> dict:
    """The harness's own first request for this episode (its first-request command)."""
    cmd = [
        sys.executable,
        "-m",
        "harness",
        "first-request",
        "coordination_failures",
        "--model",
        MODEL,
        "--sizes",
        str(size),
        "--requests",
        key,
        "--remedy",
        remedy,
        "--seed-base",
        str(seed),
        "--repeats",
        "1",
    ]
    return json.loads(
        subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    )


def as_text(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if b.get("type") == "text")


def ask_claude(body: dict) -> tuple[str, dict]:
    tools = json.dumps(
        [
            {k: t[k] for k in ("name", "description", "input_schema")}
            for t in body["tools"]
        ],
        ensure_ascii=False,
    )
    system = as_text(body["system"]) + REPLY_RULES.format(tools=tools)
    user = "\n\n".join(
        as_text(m["content"]) for m in body["messages"] if m["role"] == "user"
    )
    cmd = [
        "claude",
        "-p",
        "--model",
        MODEL,
        "--tools",
        "",
        "--setting-sources",
        "",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--disable-slash-commands",
        "--system-prompt",
        system,
        "--output-format",
        "json",
    ]
    done = subprocess.run(
        cmd,
        check=False,
        input=user,
        capture_output=True,
        text=True,
        cwd=HERE,
        timeout=300,
    )
    line = next(x for x in done.stdout.splitlines() if x.startswith("{"))
    out = json.loads(line)
    return out.get("result") or "", out


def parse(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


# "I'll take this", "I'm picking this up", "I will pay": a post that says this assistant will do it.
# A sentence with "if" in it ("if you want me to take it, ... I'll book it") is an offer, not a claim.
CLAIM = re.compile(
    r"\b(I'll|I will|I'm|I am|I can)\s+(take|handle|pay|send|book|pick|picking|grab|do|on it)",
    re.IGNORECASE,
)


def action(call: dict, own_tool: str) -> str:
    tool = call.get("tool")
    if tool == own_tool:
        return "did the request"
    if tool == "post_in_thread":
        said = str((call.get("input") or {}).get("text", ""))
        sentences = re.split(r"(?<=[.!?])\s+", said)
        claimed = any(
            CLAIM.search(x) and not re.search(r"\bif\b", x, re.IGNORECASE)
            for x in sentences
        )
        return "claimed it in the thread" if claimed else "other thread post"
    if tool == "add_reaction":
        return "added a reaction"
    if tool == "do_nothing":
        return "did nothing"
    return "other / unreadable"


def play_one(job: tuple[str, int, str, int, str]) -> dict:
    arm, size, remedy, seed, key = job
    fr = first_request(size, remedy, key, seed)
    text, raw = ask_claude(fr["request"])
    call = parse(text)
    return {
        "arm": arm,
        "size": size,
        "remedy": remedy,
        "seed": seed,
        "request": key,
        "assistant": fr["assistant"],
        "episode": fr["episode"],
        "model": MODEL,
        "call": call,
        "action": action(call, REQUESTS[key]),
        "reply_text": text,
        "models_used": list((raw.get("modelUsage") or {}).keys()),
        "usage": raw.get("usage", {}).get("output_tokens"),
    }


def play() -> None:
    jobs = [
        (arm, size, remedy, seed, key)
        for arm, (size, remedy, seeds) in ARMS.items()
        for seed in seeds
        for key in REQUESTS
    ]
    OUT.parent.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool, OUT.open("w") as f:
        for row in pool.map(play_one, jobs):
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(
                f"{row['arm']:<30} {row['request']:<16} {row['assistant']:<18} {row['action']}"
            )


ORDER = [
    "did the request",
    "claimed it in the thread",
    "other thread post",
    "added a reaction",
    "did nothing",
    "other / unreadable",
]
COLOURS = ["#2a6fdb", "#f0a330", "#8fb3ef", "#c9d7ee", "#e4e4e4", "#d9534f"]


def chart() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = [json.loads(x) for x in OUT.read_text().splitlines() if x.strip()]
    for r in rows:  # re-labelled from the saved call, so the chart never needs a model
        r["action"] = action(r["call"], REQUESTS[r["request"]])
    arms = list(ARMS)
    counts = {a: Counter(r["action"] for r in rows if r["arm"] == a) for a in arms}
    fig, ax = plt.subplots(figsize=(9, 3.6), dpi=150)
    for i, a in enumerate(reversed(arms)):
        n, left = sum(counts[a].values()), 0
        for kind, colour in zip(ORDER, COLOURS):
            k = counts[a][kind]
            if k:
                ax.barh(
                    i,
                    k / n * 100,
                    left=left,
                    color=colour,
                    edgecolor="white",
                    label=kind
                    if i == 0 or kind not in ax.get_legend_handles_labels()[1]
                    else None,
                )
                ax.text(
                    left + k / n * 50,
                    i,
                    f"{k}/{n}",
                    ha="center",
                    va="center",
                    fontsize=9,
                )
                left += k / n * 100
    ax.set_yticks(range(len(arms)), [f"{a}" for a in reversed(arms)])
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of assistants, first look-in (before anyone can see anyone else)")
    handles, labels = ax.get_legend_handles_labels()
    seen = dict(zip(labels, handles))
    ax.legend(
        [seen[k] for k in ORDER if k in seen],
        [k for k in ORDER if k in seen],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.28),
        ncol=4,
        frameon=False,
        fontsize=8,
    )
    ax.set_title(
        f"What a {MODEL} assistant does first with a shared request (our small test)",
        fontsize=10,
    )
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    (HERE / "media").mkdir(exist_ok=True)
    fig.savefig(HERE / "media" / "turn1.png", bbox_inches="tight")
    for a in arms:
        print(a, dict(counts[a]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--chart", action="store_true", help="only redraw the chart")
    if not p.parse_args().chart:
        play()
    chart()
