#!/usr/bin/env python3
"""Inventory all catalog-tours folders: completeness + variants + approval markers."""
import json
import re
import urllib.request

text = open("/home/mitch/.openclaw/workspace/TOOLS.md").read()
key = re.search(r"sb_secret_[A-Za-z0-9_-]+", text).group(0)


def list_bucket(prefix, limit=100):
    data = json.dumps({"prefix": prefix, "limit": limit}).encode()
    req = urllib.request.Request(
        "https://ejsnbluvkqocuchifdvp.supabase.co/storage/v1/object/list/docs",
        data=data,
        headers={"apikey": key, "Authorization": "***" + "er " + key, "Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())


BASE = "https://ejsnbluvkqocuchifdvp.supabase.co/storage/v1/object/public/docs/blueprint/catalog-tours-20261129"
plans = [i["name"] for i in list_bucket("blueprint/catalog-tours-20261129/")]
print(f"plan folders: {len(plans)}\n")

report = {}
for slug in sorted(plans):
    files = [i["name"] for i in list_bucket(f"blueprint/catalog-tours-20261129/{slug}/")]
    enhanced = [f for f in files if "Enhanced" in f and f.endswith(".png")]
    floor = [f for f in files if "Floor" in f and f.endswith(".png")]
    videos = [f for f in files if f.endswith(".mp4")]
    dp = next((f for f in files if "Data_Points" in f), None)
    variants = []
    name = plan_code = ""
    issues = []
    if dp:
        try:
            d = json.loads(urllib.request.urlopen(f"{BASE}/{slug}/{dp}", timeout=30).read().decode())
            variants = [v.get("option1") for v in d.get("pricing_inputs", {}).get("variants", [])]
            name = d.get("plan_name", slug)
            plan_code = d.get("plan_code", "")
            # approval markers?
            ap = {k: v for k, v in d.items() if "approv" in k.lower() or "status" in k.lower() or "qa" in k.lower()}
            if ap:
                issues.append(f"markers: {ap}")
        except Exception as e:
            issues.append(f"datapoints failed: {e}")
    else:
        issues.append("NO Data_Points")
    ok = enhanced and floor and videos and dp and len(variants) >= 2
    print(f"{'OK ' if ok else '?? '} {slug:<16} {plan_code:<12} stills={len(enhanced):<3} floor={len(floor)} video={len(videos)} variants={len(variants)} {' | '.join(variants)[:70]}")
    for i in issues:
        print(f"     !! {i}")
    report[slug] = {"ok": ok, "files": files, "name": name, "code": plan_code, "enhanced": enhanced, "floor": floor, "videos": videos, "dp": dp, "variants": variants}

json.dump(report, open("/tmp/tours_report.json", "w"), indent=1)
print("\nsaved /tmp/tours_report.json")
