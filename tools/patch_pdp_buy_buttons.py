#!/usr/bin/env python3
"""
patch_pdp_buy_buttons.py — replace store-home dead-end buy buttons on tour PDPs
with real Shopify cart permalinks (study + construction), reading variant IDs
from data/<slug>.json (written by publish_plans_to_shopify.py).

Run AFTER publish. Structural verification on every file before write.
"""
import json, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root

OLD_LINE = '<a class="btn-gold card-btn" href="https://store.barnhaussteelbuilders.com">Buy Study Set — $99</a>'

def new_lines(vid_study, vid_full, full_price="2200.00"):
    fp = f"{int(float(full_price)):,}"
    return (f'<a class="btn-gold card-btn" href="https://store.barnhaussteelbuilders.com/cart/{vid_study}:1">Buy Study Set — $99</a>\n'
            f'          <a class="btn-outline-dark card-btn" href="https://store.barnhaussteelbuilders.com/cart/{vid_full}:1">Buy Construction Set — ${fp}</a>')

def structural_ok(html, vid_study, vid_full, video_before, source_before):
    # real checks: both permalinks present exactly once; video/source structure unchanged
    return (html.count(f"cart/{vid_study}:1") == 1 and html.count(f"cart/{vid_full}:1") == 1
          and html.count('<video') == video_before
          and html.count('<source') == source_before)

def main():
    slugs = sys.argv[1].split(",") if len(sys.argv) > 1 else None
    report = []
    for slug in slugs or []:
        data_fn = os.path.join(REPO, "data", f"the_{slug}.json" if slug == "retreat" else f"{slug}.json")
        d = json.load(open(data_fn))
        variants = d.get("variants", [])
        if not variants or not all(v.get("vid") for v in variants):
            report.append((slug, "NO-VIDS")); continue
        study = [v for v in variants if float(v["price"]) < 200][0]
        full = [v for v in variants if float(v["price"]) >= 200][0]
        data_stem = os.path.splitext(os.path.basename(data_fn))[0]  # e.g. the_retreat
        pdp = os.path.join(REPO, "plans", data_stem, "index.html")
        html = open(pdp).read()
        zoom_before = html.count('class="zoomable')
        video_before = html.count('<video')
        source_before = html.count('<source')
        if OLD_LINE not in html:
            # fallback: any store-home button in the ladder region
            pat = re.compile(r'<a class="btn-gold card-btn" href="https://store\.barnhaussteelbuilders\.com/?">Buy Study Set[^<]*</a>')
            m = pat.search(html)
            if not m:
                report.append((slug, "PATTERN-NOT-FOUND")); continue
            html = pat.sub(new_lines(study["vid"], full["vid"], full["price"]), html, count=1)
        else:
            html = html.replace(OLD_LINE, new_lines(study["vid"], full["vid"], full["price"]), 1)
        zoom_after = html.count('class="zoomable')
        carts = len(re.findall(r'store\.barnhaussteelbuilders\.com/cart/\d+:1', html))
        if not structural_ok(html, study["vid"], full["vid"], video_before, source_before) or zoom_before != zoom_after or carts < 2:
            report.append((slug, f"VERIFY-FAIL carts={carts} zoom={zoom_before}->{zoom_after}"))
            continue
        open(pdp, "w").write(html)
        report.append((slug, f"OK carts={carts} study={study['vid']} full={full['vid']}"))
    for s, r in report:
        print(f"{s:15} {r}")

if __name__ == "__main__":
    main()
