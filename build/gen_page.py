#!/usr/bin/env python3
"""Generate the full 18-plan catalog index.html from Data_Points + asset inventory."""
import json
import re
from pathlib import Path

BUILD = Path("/tmp/sell-build")
DATA = BUILD / "data"
ASSETS = BUILD / "assets/plans"
report = json.load(open("/tmp/tours_report.json"))

ORDER = ["copper_ridge", "paradiso", "laiken"] + sorted(
    s for s in report if s not in ("copper_ridge", "paradiso", "laiken"))

BLOCKLIST_TAGS = {"single story", "one story", "3 bedrooms", "4 bedrooms", "2 bedrooms",
                  "5 bedrooms", "all en-suite bedrooms", "3 bed", "4 bed"}

ICON_SQFT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>'
ICON_BED = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4v16"/><path d="M2 8h18a2 2 0 0 1 2 2v10"/><path d="M2 17h20"/><path d="M6 8v9"/></svg>'
ICON_BATH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6 6.5 3.5a1.7 1.7 0 0 0-2.4 0L3 4.6a1.7 1.7 0 0 0 0 2.4L5.5 9.5"/><path d="M15 6l2.5-2.5a1.7 1.7 0 0 1 2.4 0l1.1 1.1a1.7 1.7 0 0 1 0 2.4L18.5 9.5"/><path d="m9 15-2.5 2.5a1.7 1.7 0 0 1-2.4 0L3 16.4"/><path d="M15 15l2.5 2.5a1.7 1.7 0 0 0 2.4 0l1.1-1.1"/><path d="M2 12h20"/></svg>'
ICON_CAR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 17h14v-5l-2-5H7l-2 5z"/><path d="M4 12h16"/><circle cx="7.5" cy="17.5" r="1.5"/><circle cx="16.5" cy="17.5" r="1.5"/></svg>'


def slugify(s):
    return s.replace("_", "-")


def bath_str(pc):
    f, h = pc.get("full_bathrooms", 0) or 0, pc.get("half_bathrooms", 0) or 0
    return f"{f + h * 0.5:g}"


def style_tag(d):
    for t in d.get("shopify_tags", []):
        tl = t.lower()
        if tl not in BLOCKLIST_TAGS and not tl.startswith(("3 bed", "4 bed", "2 bed", "5 bed")):
            t = t.replace(" Barndominium", "").replace("Barndominium ", "").replace(" Barndo", "")
            if len(t) > 24:
                t = t[:24].rsplit(" ", 1)[0] + "…"
            return t
    return "Steel Frame"


def garage_info(d):
    sb = d.get("sqft_breakdown", {})
    pc = d.get("program_counts", {})
    g_sqft = sb.get("garage_enclosed_sqft", 0) or 0
    c_sqft = sb.get("covered_carport_sqft", 0) or 0
    bays = pc.get("garage_bays", 0) or 0
    if g_sqft >= 1000:
        return f"{g_sqft:,}", "SF Garage"
    if g_sqft > 0:
        return f"{bays}-Car", "Garage"
    if c_sqft > 0:
        return f"{bays}-Car", "Carport"
    return "—", "Garage"


def arch_short(d, n=110):
    a = d.get("archetype", "")
    a = re.sub(r"\s+", " ", a)
    return a[:n].rsplit(" ", 1)[0] + ("…" if len(a) > n else "")


def features(d, cap=6):
    out = []
    for k, v in d.get("architectural_features", {}).items():
        if v is True and k != "structural_system":
            label = k.replace("_", " ").title()
            label = re.sub(r"\b(\d+)Ft\b", r"\1'", label)
            label = re.sub(r"([0-9]+)Ft\b", r"\1'", label)
            label = label.replace("W ", "W/ ").replace("And", "&")
            if len(label) > 34:
                label = label[:32] + "…"
            out.append(label)
    return out[:cap]


cards_html = []
details_html = []

for slug in ORDER:
    d = json.load(open(DATA / f"{slug}.json"))
    s = slugify(slug)
    sb = d.get("sqft_breakdown", {})
    pc = d.get("program_counts", {})
    env = d.get("envelope_dimensions", {})
    living = sb.get("living_sqft_total", 0)
    under = sb.get("total_under_roof_sqft", 0)
    beds = pc.get("bedrooms", 0)
    baths = bath_str(pc)
    car_v, car_l = garage_info(d)
    name = d.get("plan_name", slug.replace("_", " ").title())
    code = d.get("plan_code", "")
    tag = style_tag(d)
    video = d.get("media_assets", {}).get("walkthrough_video_v1_wide_mp4", "")
    arch = arch_short(d)
    feats = features(d)
    gallery = sorted((ASSETS / slug).glob("g*.webp"))
    floors = sorted((ASSETS / slug).glob("fp*.webp"))
    structure = re.sub(r"\s+", " ", d.get("architectural_features", {}).get("structural_system", ""))[:70]

    cards_html.append(f'''      <article class="card">
        <a href="#{s}" class="card-img" aria-label="View The {name}">
          <img src="assets/plans/{slug}/hero.webp" alt="The {name} — exterior" loading="lazy">
          <span class="badge-code">{code}</span>
          <span class="badge-video"><span class="play"><svg viewBox="0 0 12 12"><path d="M3 1.5v9l7.5-4.5z"/></svg></span>Walkthrough</span>
        </a>
        <div class="card-body">
          <div class="card-title">
            <h3><a href="#{s}">The {name}</a></h3>
            <span class="style-tag">{tag}</span>
          </div>
          <p class="card-arch">{arch}</p>
          <div class="specs">
            <div class="spec">{ICON_SQFT}<b>{living:,}</b><span>SF Living</span></div>
            <div class="spec">{ICON_BED}<b>{beds}</b><span>Beds</span></div>
            <div class="spec">{ICON_BATH}<b>{baths}</b><span>Baths</span></div>
            <div class="spec">{ICON_CAR}<b>{car_v}</b><span>{car_l}</span></div>
          </div>
          <div class="price-row">
            <div class="price-main"><b>$99</b><span>Study Set · instant download</span></div>
            <div class="price-alt"><b>$2,200</b>Construction Set</div>
          </div>
          <div class="card-ctas">
            <a class="btn-gold card-btn" href="#{s}">View Plan</a>
            <a class="txtlink" href="https://barnhaussteelbuilders.com/archive">Customize free →</a>
          </div>
        </div>
      </article>''')

    gal_imgs = "\n".join(
        f'          <img src="assets/plans/{slug}/{g.name}" alt="{name} — view" class="zoomable" loading="lazy">'
        for g in gallery)
    floor_html = []
    for i, fp in enumerate(floors):
        lvl = f"Level {i+1}"
        floor_html.append(f'''        <div class="floorplan">
          <div class="fp-label"><span>{lvl} Floor Plan</span><b>{living:,} SF living · {under:,} SF under roof</b></div>
          <img src="assets/plans/{slug}/{fp.name}" alt="{name} floor plan — {lvl}" class="zoomable" loading="lazy">
        </div>''')
    floors_block = "\n".join(floor_html)
    feat_chips = "\n".join(f'          <span class="feat">{f}</span>' for f in feats)

    details_html.append(f'''<!-- ============ PLAN DETAIL: {name.upper()} ============ -->
<section class="detail" id="{s}">
  <div class="wrap">
    <div class="detail-head">
      <h3>The {name}</h3>
      <span class="code">{code} · {tag}</span>
    </div>
    <div class="dcols">
      <div>
        <div class="player">
          <video preload="none" controls poster="assets/plans/{slug}/hero.webp">
            <source src="{video}" type="video/mp4">
          </video>
        </div>
        <div class="gallery">
{gal_imgs}
        </div>
{floors_block}
      </div>
      <aside class="panel">
        <h4>Plan Specifications</h4>
        <ul class="speclist">
          <li><span class="k">Living area</span><span class="v">{living:,} SF</span></li>
          <li><span class="k">Stories</span><span class="v">{d.get('stories', 1)}</span></li>
          <li><span class="k">Bedrooms</span><span class="v">{beds} (en-suite)</span></li>
          <li><span class="k">Bathrooms</span><span class="v">{baths}</span></li>
          <li><span class="k">Garage / carport</span><span class="v">{car_v} · {(sb.get('garage_enclosed_sqft') or sb.get('covered_carport_sqft') or 0):,} SF</span></li>
          <li><span class="k">Porches &amp; decks</span><span class="v">{(sb.get('porch_and_deck_sqft') or 0):,} SF</span></li>
          <li><span class="k">Total under roof</span><span class="v">{under:,} SF</span></li>
          <li><span class="k">Footprint</span><span class="v">{env.get('overall_footprint_display', '—')}</span></li>
          <li><span class="k">Ridge height</span><span class="v">{env.get('ridge_height_display', '—')}</span></li>
          <li><span class="k">Structure</span><span class="v">{structure}</span></li>
        </ul>
        <div class="feats">
{feat_chips}
        </div>
        <div class="ladder buybox">
          <div class="rung">
            <div class="t">PDF Study Set<span>Instant download</span></div>
            <div class="p">$99</div>
          </div>
          <div class="rung">
            <div class="t">PDF Construction Set<span>Full builder-ready documents</span></div>
            <div class="p">$2,200</div>
          </div>
          <div class="rung custom">
            <div class="t">Modify This Plan<span>AI-guided, designer-reviewed</span></div>
            <div class="p">from $500</div>
          </div>
          <a class="btn-gold card-btn" href="https://store.barnhaussteelbuilders.com">Buy Study Set — $99</a>
          <a class="txtlink" href="https://barnhaussteelbuilders.com/archive">Customize free →</a>
          <div class="trust">
            <div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>Builder-ready documents</div>
            <div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>Works with any builder</div>
          </div>
        </div>
      </aside>
    </div>
  </div>
</section>''')

# ---- assemble page from template ----
html = open(BUILD / "index.html").read()
# replace cards
cards_block = "\n\n".join(cards_html) + "\n"
html = re.sub(r"<div class=\"grid\">.*?\n    </div>\n  </div>\n</section>", lambda m: None, html, count=0, flags=re.S) if False else html
start = html.index('<div class="grid">')
end = html.index("    </div>\n  </div>\n</section>", start)
html = html[:start] + '<div class="grid">\n\n' + cards_block + "    </div>\n  </div>\n</section>" + html[end + len("    </div>\n  </div>\n</section>"):]

# replace details: from first PLAN DETAIL comment to HOW IT WORKS comment
d_start = html.index("<!-- ============ PLAN DETAIL: COPPER RIDGE ============ -->")
d_end = html.index("<!-- ============ HOW IT WORKS ============ -->")
html = html[:d_start] + "\n".join(details_html) + "\n\n" + html[d_end:]

# update count text
html = html.replace("Showing 3 of 18 flagship plans", "Showing 18 of 18 flagship plans")

open(BUILD / "index.html", "w").write(html)
print(f"page generated: {len(html)/1024:.0f}KB, plans: {len(cards_html)} cards, {len(details_html)} details")
print("gallery images total:", sum(len(list((ASSETS / s).glob('g*.webp'))) for s in ORDER))
