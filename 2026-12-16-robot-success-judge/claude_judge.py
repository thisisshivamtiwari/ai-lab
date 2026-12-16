"""Same question and images as judge.py, asked of Claude Haiku 5.5 through Claude Code (`claude -p`), as a reference
for the small local model. No API key needed: it runs on the Claude Code login."""
import argparse
import base64
import concurrent.futures
import csv
import io
import json
import pathlib
import re
import subprocess
import threading
import time

from judge import ORDER, PROMPT, view

CLAUDE = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
          "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
          "--disable-slash-commands", "--system-prompt", "You judge robot attempts from images. Reply with one word."]


def png_block(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.b64encode(buf.getvalue()).decode()}}


def ask(row, args):
    stem = pathlib.Path(row["clip"]).stem
    first, second = ORDER[args.order]
    content = [png_block(view(f"data/frames/{stem}_{w}.png", row["task_dir"], args.view)) for w in ("start", "end")]
    content.append({"type": "text", "text": PROMPT.format(task=row["task"], first=first, second=second)})
    msg = json.dumps({"type": "user", "message": {"role": "user", "content": content}})
    t = time.time()
    proc = subprocess.run(CLAUDE + ["--model", args.model], input=msg, capture_output=True, text=True, timeout=180)
    text, model_used = "", []
    for line in proc.stdout.splitlines():
        if line.startswith("{"):
            d = json.loads(line)
            if d.get("type") == "result":
                text, model_used = d.get("result") or "", list(d.get("modelUsage", {}))
    m = re.search(r"\b(success|failure)\b", text.lower())
    return {"id": row["id"], "task_dir": row["task_dir"], "policy": row["policy"], "label": row["label"],
            "answer": m.group(1) if m else "unclear", "raw": text.strip()[:80], "model_used": model_used,
            "sec": round(time.time() - t, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--view", choices=["full", "crop"], default="full")
    ap.add_argument("--order", choices=list(ORDER), default="plain")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    suffix = "" if args.order == "plain" else f"_{args.order}"
    out = pathlib.Path(f"results/{args.model}_{args.view}{suffix}.jsonl")
    done = {json.loads(line)["id"] for line in out.open()} if out.exists() else set()
    rows = [r for r in csv.DictReader(open("episodes.csv")) if r["id"] not in done]
    lock = threading.Lock()
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        for rec in pool.map(lambda r: ask(r, args), rows):
            with lock, out.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            print(rec["label"], rec["answer"], rec["sec"], flush=True)


if __name__ == "__main__":
    main()
