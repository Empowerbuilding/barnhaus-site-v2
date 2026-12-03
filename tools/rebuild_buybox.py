#!/usr/bin/env python3
"""
rebuild_buybox.py — restructure the PDP right-panel CTA section (Mitch, 12/2/26):
- Booking = headline hero block (main CTA treatment)
- Study/Construction = clickable buy rows -> real Shopify cart permalinks
- ONE modify entry (concierge) — kills redundant txtlink + duplicate buy button
- Cost calculator elevated to a tool tile
Replaces the whole `ladder buybox` region from data/<slug>.json variants.
Patches the mobile buybar JS to read the new .buyrow markup. Structural asserts per file.
"""
import json, os, re, sys, glob

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = "https://store.barnhaussteelbuilders.com"

CALC_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8M8 10h8M8 14h8M8 18h4"/></svg>'
MOD_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/></svg>'
TRUST = '''<div class="trust">
            <div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>Builder-ready documents</div>
            <div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>Works with any builder</div>
          </div>'''


def data_for(slug):
    for fn in (f"data/{slug}.json", f"data/the_{slug}.json"):
        p = os.path.join(REPO, fn)
        if os.path.exists(p):
            return json.load(open(p))
    return None


def fmt_price(p):
    n = float(p)
    return f"${int(n):,}" if n == int(n) else f"${n:,.2f}"


def classify(title, price):
    t = (title or "").lower()
    if "study" in t:
        return "study"
    if "takeoff" in t or "take-off" in t or "material" in t:
        return "takeoff"
    if "mirror" in t:
        return "mirrored"
    return "full"


def display_title(kind, title):
    if kind == "study":
        return "PDF Study Set"
    if kind == "takeoff":
        return "Material Takeoff"
    if kind == "mirrored":
        return "PDF Construction Set — Mirrored"
    t = re.sub(r"\s*\(.*?\)\s*", " ", title or "").strip()
    if not t or t.lower() == "default title":
        return "PDF Construction Set"
    return t


SUBS = {
    "study": "Instant download",
    "full": "Full builder-ready documents",
    "mirrored": "Mirrored layout — full documents",
    "takeoff": "Framing &amp; materials list",
}


def buy_rows(variants, single_sub=False):
    rows = []
    vs = sorted(variants, key=lambda v: float(v["price"]))
    has_study = any(classify(v.get("title"), v["price"]) == "study" for v in vs)
    # order: study, full, mirrored, takeoff
    order = {"study": 0, "full": 1, "mirrored": 2, "takeoff": 3}
    vs.sort(key=lambda v: (order[classify(v.get("title"), v["price"])], float(v["price"])))
    for v in vs:
        kind = classify(v.get("title"), v["price"])
        title = display_title(kind, v.get("title"))
        sub = SUBS[kind]
        if len(vs) == 1:
            sub = "Full builder-ready documents · instant download"
        pop = '<em class="pop">Most Popular</em>' if (kind == "study" and len(vs) > 1) else ""
        rows.append(
            f'''<a class="buyrow" href="{STORE}/cart/{v["vid"]}:1">
            <div class="t">{title}{pop}<span>{sub}</span></div>
            <div class="p">{fmt_price(v["price"])} <b class="arr">&rarr;</b></div>
          </a>''')
    return "\n          ".join(rows)


def build_region(slug, variants):
    if variants:
        buy = f'''<div class="bx-label">Buy the plans</div>
          {buy_rows(variants)}'''
    else:
        buy = '''<div class="bx-label">Buy the plans</div>
          <div class="comingsoon-note">Full plan documents coming soon — book a free session for early access.</div>'''
    return f'''<div class="buybox2">
          <div class="bk-hero" onclick="openBookModal()" role="button" tabindex="0" onkeydown="if(event.key==='Enter')openBookModal()" title="Free 30-minute session with our design team">
            <span class="bk-eyebrow">Start Here &middot; Free</span>
            <h3 class="bk-head">Book a Free Design Session</h3>
            <p class="bk-sub">30 minutes with our design team &mdash; plan fit, your land, budget &amp; modifications.</p>
            <span class="bk-btn">Book My Free Session &rarr;</span>
          </div>
          {buy}
          <div class="bx-label">Make it yours</div>
          <div class="toolrow" onclick="openModModal()" role="button" tabindex="0" onkeydown="if(event.key==='Enter')openModModal()" title="Talk through your modifications with the Design Concierge">
            {MOD_SVG}
            <div class="t">Modify This Plan<span>AI-guided, designer-reviewed &middot; from $500</span></div>
            <b class="arr">&rarr;</b>
          </div>
          <div class="toolrow" onclick="openCalcModal()" role="button" tabindex="0" onkeydown="if(event.key==='Enter')openCalcModal()" title="Free instant build-cost estimate for this plan">
            {CALC_SVG}
            <div class="t">Estimate Your Build Cost<span>Free instant calculator for this plan</span></div>
            <b class="arr">&rarr;</b>
          </div>
          {TRUST}
        </div>
      '''


BUYBAR_OLD = """  var ladder = document.querySelector('.ladder');
  var btn = document.querySelector('.ladder a.btn-gold');
  if(!ladder || !btn) return;
  var rung = ladder.querySelector('.rung');
  var price = rung ? rung.querySelector('.p') : null;
  var t = rung ? rung.querySelector('.t') : null;"""
BUYBAR_NEW = """  var ladder = document.querySelector('.buybox2');
  var btn = document.querySelector('.buybox2 a.buyrow');
  if(!ladder || !btn) return;
  var rung = btn;
  var price = rung.querySelector('.p');
  var t = rung.querySelector('.t');"""
PRICE_OLD = "var p = price ? price.textContent.trim() : '';"
PRICE_NEW = "var p = (price && price.childNodes[0]) ? price.childNodes[0].textContent.trim() : '';"


def main():
    only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
    pdps = sorted(glob.glob(os.path.join(REPO, "plans", "*", "index.html")))
    done, skipped, failed = [], [], []
    for pdp in pdps:
        slug = os.path.basename(os.path.dirname(pdp))
        if only and slug not in only:
            continue
        d = data_for(slug)
        variants = (d or {}).get("variants", [])
        html = open(pdp).read()
        start = html.find('<div class="ladder buybox">')
        if start < 0:
            if '<div class="buybox2">' in html:
                skipped.append((slug, "already-v2"))
            else:
                failed.append((slug, "no-buybox-region"))
            continue
        end = html.find("</aside>", start)
        if end < 0:
            failed.append((slug, "no-aside-close"))
            continue
        zoom_before = html.count('class="zoomable')
        region = build_region(slug, variants)
        new = html[:start] + region + html[end:]
        # buybar JS patch
        if BUYBAR_OLD in new:
            new = new.replace(BUYBAR_OLD, BUYBAR_NEW).replace(PRICE_OLD, PRICE_NEW)
        # css bump
        new = re.sub(r"assets/style\.css\?v=\d+", "assets/style.css?v=26", new)
        # structural asserts
        assert new.count('class="zoomable') == zoom_before, f"{slug}: zoomable count changed"
        assert new.count('<div class="buybox2">') == 1, f"{slug}: buybox2 count"
        assert new.count("</aside>") == html.count("</aside>"), f"{slug}: aside balance"
        assert 'class="txtlink"' not in new.split('<div class="buybox2">')[1].split("</aside>")[0], f"{slug}: txtlink survived"
        exp_rows = len(variants)
        assert new.count('class="buyrow"') == exp_rows, f"{slug}: buyrow count {new.count(chr(34)+'buyrow'+chr(34))} != {exp_rows}"
        assert new.count('class="toolrow"') == 2, f"{slug}: toolrow count"
        assert new.count('bk-hero') >= 1, f"{slug}: no bk-hero"
        open(pdp, "w").write(new)
        done.append((slug, exp_rows))
    print(f"done={len(done)} skipped={len(skipped)} failed={len(failed)}")
    for s in failed:
        print("FAIL:", s)
    for s in skipped:
        print("SKIP:", s)
    for s, n in done:
        print(f"  {s}: {n} buy rows")


if __name__ == "__main__":
    main()
