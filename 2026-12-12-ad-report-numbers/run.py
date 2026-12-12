"""Ask a VisionPsy2 model for the report's figures as JSON, one image at a time. Writes out/<model>.jsonl."""
import json, sys, time
from pathlib import Path
import torch
from transformers import AutoModelForImageTextToText, AutoProcessor

MODEL = sys.argv[1]  # e.g. qvac/VisionPsy2-490M
PROMPT = ("Read this weekly ads report. Return only a JSON object with these keys: week_start (YYYY-MM-DD), "
          "total_spend, total_clicks, total_leads, cost_per_lead, revenue. Write numbers without currency signs "
          "or commas. If a figure is not shown in the report, use null. Do not calculate figures that are not shown.")
device = "mps" if torch.backends.mps.is_available() else "cpu"
processor = AutoProcessor.from_pretrained(MODEL)
model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=torch.bfloat16, device_map=device)
truth = json.loads(Path("truth.json").read_text())
out = Path("out"); out.mkdir(exist_ok=True)
dest = out / (MODEL.split("/")[-1] + ".jsonl")
done = {json.loads(l)["image"] for l in dest.open()} if dest.exists() else set()
with dest.open("a") as fh:
    for fn in sorted(truth):
        if fn in done:
            continue
        messages = [{"role": "user", "content": [{"type": "image", "url": f"reports/{fn}"},
                                                 {"type": "text", "text": PROMPT}]}]
        inputs = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=True, return_dict=True,
                                               return_tensors="pt", enable_thinking=False).to(model.device)
        t0 = time.time()
        with torch.inference_mode():
            gen = model.generate(**inputs, max_new_tokens=160, do_sample=False)
        text = processor.decode(gen[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        fh.write(json.dumps({"image": fn, "model": MODEL, "seconds": round(time.time() - t0, 2), "text": text}) + "\n")
        fh.flush()
        print(fn, round(time.time() - t0, 1), "s", text.replace("\n", " ")[:160], flush=True)
