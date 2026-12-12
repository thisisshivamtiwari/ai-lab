"""Synthetic weekly ad-report screenshots with known figures. Made-up businesses and numbers only.
Half the reports show revenue, half do not (the right answer is then null).
Makes N seeds x 2 conditions (clean PNG, chat-forwarded JPEG) plus truth.json."""
import io, json, random, sys
from datetime import date, timedelta
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

N_SEEDS = int(sys.argv[1]) if len(sys.argv) > 1 else 12
OUT = Path("reports"); OUT.mkdir(exist_ok=True)
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
BUSINESSES = [("Brightsmile Dental", "clinic"), ("Ironworks Gym", "gym"), ("Harbour Light Hotel", "hotel"),
              ("Fern & Thread", "shop"), ("Northgate Physio", "clinic"), ("Old Mill Bakery", "shop")]
CAMPAIGNS = ["Search - brand", "Search - generic", "Social - video", "Social - carousel", "Retargeting", "Local - maps"]

def f(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)

def report(r, seed):
    name, kind = BUSINESSES[seed % len(BUSINESSES)]
    start = date(2026, 9, 7) + timedelta(weeks=r.randint(0, 12))
    rows = []
    for c in r.sample(CAMPAIGNS, r.randint(3, 5)):
        spend = round(r.uniform(40, 900), 2)
        impr = r.randint(2000, 90000)
        clicks = r.randint(40, max(41, impr // 25))
        leads = r.randint(1, max(2, clicks // 12))
        rows.append((c, spend, impr, clicks, leads))
    spend = round(sum(x[1] for x in rows), 2)
    clicks = sum(x[3] for x in rows)
    leads = sum(x[4] for x in rows)
    cpl = round(spend / leads, 2)
    show_revenue = seed % 2 == 0
    revenue = round(spend * r.uniform(1.4, 6.0), 2) if show_revenue else None
    truth = {"week_start": start.isoformat(), "total_spend": spend, "total_clicks": clicks,
             "total_leads": leads, "cost_per_lead": cpl, "revenue": revenue}
    return name, kind, start, rows, truth

def draw(name, kind, start, rows, truth):
    W, H = 1280, 720
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 64], fill="#1f2937")
    d.text((32, 18), f"{name}  |  Weekly ads report", font=f(26, True), fill="white")
    end = start + timedelta(days=6)
    d.text((32, 84), f"Week {start.strftime('%d %b %Y')} to {end.strftime('%d %b %Y')}  (all platforms)", font=f(20), fill="#374151")
    tiles = [("Spend", f"£{truth['total_spend']:,.2f}"), ("Clicks", f"{truth['total_clicks']:,}"),
             ("Leads", f"{truth['total_leads']:,}"), ("Cost per lead", f"£{truth['cost_per_lead']:,.2f}")]
    if truth["revenue"] is not None:
        tiles.append(("Booked revenue", f"£{truth['revenue']:,.2f}"))
    tw = (W - 64 - 16 * (len(tiles) - 1)) // len(tiles)
    for i, (k, v) in enumerate(tiles):
        x = 32 + i * (tw + 16)
        d.rounded_rectangle([x, 130, x + tw, 230], radius=10, fill="#f3f4f6", outline="#d1d5db")
        d.text((x + 16, 144), k, font=f(18), fill="#6b7280")
        d.text((x + 16, 176), v, font=f(30, True), fill="#111827")
    cols = [32, 380, 560, 760, 920, 1080]
    y = 270
    for x, h in zip(cols, ["Campaign", "Spend", "Impressions", "Clicks", "Leads", "CPL"]):
        d.text((x, y), h, font=f(18, True), fill="#374151")
    d.line([32, y + 30, W - 32, y + 30], fill="#9ca3af", width=1)
    for c, sp, im_, cl, le in rows:
        y += 48
        vals = [c, f"£{sp:,.2f}", f"{im_:,}", f"{cl:,}", f"{le}", f"£{sp / le:,.2f}"]
        for x, v in zip(cols, vals):
            d.text((x, y), v, font=f(18), fill="#111827")
    d.text((32, H - 40), "Synthetic data for a test. Not a real business.", font=f(14), fill="#9ca3af")
    return im

def chat_forward(im):
    small = im.resize((im.width * 3 // 5, im.height * 3 // 5), Image.BILINEAR)
    buf = io.BytesIO(); small.save(buf, "JPEG", quality=35)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")

truth = {}
for seed in range(N_SEEDS):
    r = random.Random(1212 + seed)
    name, kind, start, rows, t = report(r, seed)
    im = draw(name, kind, start, rows, t)
    for cond, img in [("clean", im), ("chat", chat_forward(im))]:
        fn = f"report-{seed:02d}-{cond}.png"
        img.save(OUT / fn)
        truth[fn] = {"business": kind, "condition": cond, **t}
Path("truth.json").write_text(json.dumps(truth, indent=1))
print(len(truth), "images")
