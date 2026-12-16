"""Ask a small local vision model whether a robot succeeded, from the episode's start and end frame (full view or a crop)."""
import argparse
import csv
import json
import pathlib
import re
import time

from PIL import Image

# One box per task (x0, y0, x1, y1 on the 426x240 front camera) around the objects the instruction is about, drawn by
# hand before any model was run. The camera moves a little between recording sessions, so each box is wide enough to
# hold the target in all 14 sampled episodes of its task (checked by eye on media/crop-boxes.png).
CROPS = {
    "block_stack": (40, 80, 330, 240),
    "cable_unclip": (20, 70, 330, 240),
    "eye_drops_to_basket": (0, 40, 400, 240),
    "eye_drops_to_shelf": (0, 40, 400, 240),
    "ring_insert": (90, 40, 410, 235),
    "tool_insert": (90, 70, 426, 230),
    "tool_removal": (90, 70, 426, 230),
}

PROMPT = (
    'A robot arm was told: "{task}". The first image is the scene at the start of the attempt, '
    "the second is the scene at the end. Did the robot complete the task? "
    "Answer with exactly one word: {first} or {second}."
)
# "swapped" lists the two answer words the other way round: a model that reads the pictures should not care
ORDER = {"plain": ("success", "failure"), "swapped": ("failure", "success")}


def view(path, task_dir, mode):
    img = Image.open(path).convert("RGB")
    if mode == "crop":
        img = img.crop(CROPS[task_dir])
    # same long side for both views, so the crop shows the target at higher pixel density
    scale = 640 / max(img.size)
    return img.resize((round(img.width * scale), round(img.height * scale)), Image.BICUBIC)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="mlx-community/Qwen3.5-2B-8bit")
    ap.add_argument("--view", choices=["full", "crop"], default="full")
    ap.add_argument("--order", choices=list(ORDER), default="plain")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    from mlx_vlm import generate, load
    from mlx_vlm.prompt_utils import apply_chat_template

    model, processor = load(args.model)
    suffix = "" if args.order == "plain" else f"_{args.order}"
    out = pathlib.Path(f"results/{args.model.split('/')[-1]}_{args.view}{suffix}.jsonl")
    out.parent.mkdir(exist_ok=True)
    done = {json.loads(line)["id"] for line in out.open()} if out.exists() else set()
    tmp = pathlib.Path("data/tmp")
    tmp.mkdir(exist_ok=True)
    rows = list(csv.DictReader(open("episodes.csv")))
    if args.limit:
        rows = rows[: args.limit]
    for row in rows:
        if row["id"] in done:
            continue
        stem = pathlib.Path(row["clip"]).stem
        imgs = []
        for which in ("start", "end"):
            p = tmp / f"{stem}_{which}_{args.view}.png"
            view(f"data/frames/{stem}_{which}.png", row["task_dir"], args.view).save(p)
            imgs.append(str(p))
        first, second = ORDER[args.order]
        text_in = PROMPT.format(task=row["task"], first=first, second=second)
        prompt = apply_chat_template(processor, model.config, text_in, num_images=2, enable_thinking=False)
        t = time.time()
        res = generate(model, processor, prompt, image=imgs, max_tokens=8, temperature=0.0, verbose=False)
        text = res.text if hasattr(res, "text") else str(res)
        m = re.search(r"\b(success|failure)\b", text.lower())
        rec = {"id": row["id"], "task_dir": row["task_dir"], "policy": row["policy"], "label": row["label"],
               "answer": m.group(1) if m else "unclear", "raw": text.strip()[:80], "sec": round(time.time() - t, 2)}
        with out.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(rec["label"], rec["answer"], rec["sec"], flush=True)


if __name__ == "__main__":
    main()
