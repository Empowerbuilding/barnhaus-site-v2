#!/usr/bin/env python3
"""Full-scale asset prep: all 18 plans — download enhanced stills, floor plans; convert to webp."""
import io
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

BASE = "https://ejsnbluvkqocuchifdvp.supabase.co/storage/v1/object/public/docs/blueprint/catalog-tours-20261129"
OUT = Path("/tmp/sell-build/assets/plans")
DATA = Path("/tmp/sell-build/data")
DATA.mkdir(parents=True, exist_ok=True)

report = json.load(open("/tmp/tours_report.json"))
PLANS = {slug: r for slug, r in report.items() if r["ok"]}
print(f"plans: {len(PLANS)}")

UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=120).read()


def to_webp(raw, out_path, width):
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(out_path, "WEBP", quality=78, method=4)
    return out_path.stat().st_size


jobs = []  # (url, out_path, width)
dp_jobs = []  # (slug, url, out json path)

for slug, r in sorted(PLANS.items()):
    d = OUT / slug
    d.mkdir(parents=True, exist_ok=True)
    enhanced = sorted(r["enhanced"])
    for i, f in enumerate(enhanced):
        out = d / ("hero.webp" if i == 0 else f"g{i:02d}.webp")
        if out.exists():
            continue
        jobs.append((f"{BASE}/{slug}/{f}", out, 1600 if i == 0 else 1000))
    floors = sorted(r["floor"])
    for i, f in enumerate(floors):
        out = d / f"fp{i+1}.webp"
        if out.exists():
            continue
        jobs.append((f"{BASE}/{slug}/{f}", out, 1400))
    if r["dp"]:
        dp_out = DATA / f"{slug}.json"
        if not dp_out.exists():
            dp_jobs.append((slug, f"{BASE}/{slug}/{r['dp']}", dp_out))

print(f"image jobs: {len(jobs)}, datapoint jobs: {len(dp_jobs)}")


def run_img(job):
    url, out, width = job
    try:
        raw = fetch(url)
        sz = to_webp(raw, out, width)
        return f"{out.name:<12} {sz/1024:.0f}KB"
    except Exception as e:
        return f"FAIL {out}: {e}"


def run_dp(job):
    slug, url, out = job
    d = json.loads(fetch(url).decode())
    json.dump(d, open(out, "w"), indent=1)
    return f"dp {slug} ok"


with ThreadPoolExecutor(max_workers=10) as ex:
    results = list(ex.map(run_img, jobs))
    fails = [r for r in results if r.startswith("FAIL")]
    print(f"images done: {len(results) - len(fails)}/{len(jobs)}, failures: {len(fails)}")
    for f in fails[:10]:
        print(" ", f)

with ThreadPoolExecutor(max_workers=6) as ex:
    list(ex.map(run_dp, dp_jobs))
print("datapoints saved:", len(dp_jobs))

total = sum(f.stat().st_size for f in OUT.rglob("*.webp"))
print(f"total assets: {total/1024/1024:.1f}MB, files: {len(list(OUT.rglob('*.webp')))}")
