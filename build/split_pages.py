#!/usr/bin/python3
"""Split the single-page catalog into: index (cards only) + 18 PDP pages at /plans/<slug>/."""
import json
import re
from pathlib import Path

BUILD = Path("/tmp/sell-build")
html = open(BUILD / "index.html").read()

report = json.load(open("/tmp/tours_report.json"))
ORDER = ["copper_ridge", "paradiso", "laiken"] + sorted(
    s for s in report if s not in ("copper_ridge", "paradiso", "laiken"))

# ---------- extract parts ----------
css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)

def block(start_marker, end_marker, inclusive=True):
    i = html.index(start_marker)
    j = html.index(end_marker, i)
    if inclusive:
        j += len(end_marker)
    return html[i:j]

nav = block("<nav>", "</nav>")
hero = block('<header class="hero">', "</header>")
filterbar = block('<div class="filterbar">', '</div>\n  </div>\n</div>')
cards_section = block('<section class="section">', "</section>")
how = block('<!-- ============ HOW IT WORKS ============ -->', '<!-- ============ CONCEPTS + CALCULATOR', inclusive=False)
dual = block('<!-- ============ CONCEPTS + CALCULATOR', '<footer>', inclusive=False)
footer = block("<footer>", "</footer>")
script = re.search(r"<script>\n(.*?)</script>", html, re.S)
script_js = script.group(1) if script else ""
lightbox = '<div class="lightbox" id="lightbox"><img id="lightbox-img" src="" alt="Enlarged image"></div>'

# ---------- PDP-specific CSS additions ----------
pdp_css = """
/* ============ PDP PAGE ============ */
body.pdp .detail{padding-top:0}
.crumb{display:flex;align-items:center;flex-wrap:wrap;gap:8px;padding:100px 0 10px;font-size:13.5px;color:var(--txt3)}
.crumb a{color:var(--gold-bright);font-weight:600;display:inline-flex;align-items:center;gap:6px}
.crumb a:hover{color:var(--gold)}
.crumb .sep{color:var(--txt4)}
.crumb b{color:var(--txt2);font-weight:700}
body.pdp .detail-head h3{font-size:clamp(26px,4vw,40px)}
.related{padding:44px 0 56px;border-top:1px solid rgba(74,74,74,.25)}
.rel-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:18px}
@media(max-width:899px){.rel-grid{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;gap:12px;margin:18px -16px 0;padding:0 16px 8px}
.rel-grid::-webkit-scrollbar{display:none}
.rel-card{min-width:60%;scroll-snap-align:start}}
.rel-card{background:var(--card);border:1px solid var(--bdark2);border-radius:14px;overflow:hidden;transition:transform .2s,border-color .2s;display:block}
.rel-card:hover{transform:translateY(-3px);border-color:rgba(184,134,11,.5)}
.rel-card img{aspect-ratio:16/10;object-fit:cover;width:100%}
.rel-card .rc-body{padding:12px 14px}
.rel-card .rc-name{font-size:15px;font-weight:700}
.rel-card .rc-meta{display:flex;justify-content:space-between;margin-top:6px;font-size:12px;color:var(--txt3)}
.rel-card .rc-meta b{color:var(--gold-bright);font-weight:700;font-size:13px}
"""

# make asset paths root-absolute in css
css_abs = css.replace("url('assets/", "url('/assets/")
open(BUILD / "assets" / "style.css", "w").write(css_abs + pdp_css)

# ---------- helper to absolutize src refs ----------
def abs_src(s):
    return s.replace('src="assets/', 'src="/assets/').replace('href="assets/', 'href="/assets/')

# ---------- 1. build index.html (cards only) ----------
cards = cards_section
# card links: #dashed-slug -> plans/<underscore_slug>/
for slug in ORDER:
    dashed = slug.replace("_", "-")
    cards = cards.replace(f'href="#{dashed}"', f'href="plans/{slug}/"')

index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Plan Catalog | Barnhaus Steel Builders</title>
<meta name="description" content="Browse 18 builder-ready steel-frame home plans. Study sets from $99, full construction sets, instant download, free AI customization.">
<link rel="icon" href="/assets/logo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>

{nav}

{abs_src(hero)}

{filterbar}

{abs_src(cards)}

{how}
{dual}
{footer}

{lightbox}
<script>
{script_js}
</script>
</body>
</html>
"""
open(BUILD / "index.html", "w").write(index_html)
print("index.html written:", len(index_html) // 1024, "KB (no detail sections)")

# ---------- 2. extract detail sections from the ORIGINAL generated page ----------
# re-extract from the source we saved (the html var was already modified? no — we only wrote index; html var still original)
det_start = html.index("<!-- ============ PLAN DETAIL: COPPER RIDGE ============ -->")
det_end = html.index("<!-- ============ HOW IT WORKS ============ -->")
det_block = html[det_start:det_end]

# split into per-plan sections
parts = re.split(r"<!-- ============ PLAN DETAIL: ", det_block)
sections = {}
for p in parts[1:]:
    name = p.split(" ============ -->")[0]
    body = "============ -->" + p.split(" ============ -->", 1)[1]
    sections[name] = body.strip() + "\n"

# map: ORDER slug -> section name (uppercase plan name)
names = {}
for slug in ORDER:
    d = json.load(open(BUILD / "data" / f"{slug}.json"))
    names[slug] = d.get("plan_name", "").upper()

# ---------- 3. build PDPs ----------
FILTER_JS = """
document.querySelectorAll('.fchip').forEach(function(c){
  c.addEventListener('click', function(){
    document.querySelectorAll('.fchip').forEach(function(x){x.classList.remove('active')});
    c.classList.add('active');
  });
});
"""
LB_JS = """
var lb = document.getElementById('lightbox'), lbi = document.getElementById('lightbox-img');
document.querySelectorAll('.zoomable').forEach(function(img){
  img.addEventListener('click', function(){ lbi.src = img.src; lb.classList.add('open'); });
});
lb.addEventListener('click', function(){ lb.classList.remove('open'); });
"""

for slug in ORDER:
    name = names[slug]
    sec = sections.get(name)
    if sec is None:
        print(f"!! no section for {slug} (name={name}); keys={list(sections)[:5]}")
        continue
    d = json.load(open(BUILD / "data" / f"{slug}.json"))
    plan_name = d.get("plan_name", slug)
    code = d.get("plan_code", "")
    arch = re.sub(r"\s+", " ", d.get("archetype", ""))[:150]
    title = f"The {plan_name} | Barnhaus Steel Builders"

    # related: next 3 plans in ORDER (circular)
    idx = ORDER.index(slug)
    rels = [ORDER[(idx + k) % len(ORDER)] for k in range(1, 4)]
    rel_cards = []
    for r in rels:
        rd = json.load(open(BUILD / "data" / f"{r}.json"))
        rname = rd.get("plan_name", r)
        rel_cards.append(f'''        <a class="rel-card" href="/plans/{r}/">
          <img src="/assets/plans/{r}/hero.webp" alt="The {rname}" loading="lazy">
          <div class="rc-body">
            <div class="rc-name">The {rname}</div>
            <div class="rc-meta"><span>{rd.get("plan_code", "")}</span><b>from $99</b></div>
          </div>
        </a>''')
    rel_html = "\n".join(rel_cards)

    pdp = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="The {plan_name} — {arch}">
<link rel="icon" href="/assets/logo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body class="pdp">

{nav}

<div class="wrap">
  <div class="crumb"><a href="/">← All Plans</a><span class="sep">/</span><b>The {plan_name}</b><span class="sep">·</span><span>{code}</span></div>
</div>

{abs_src(sec)}

<section class="related">
  <div class="wrap">
    <h2>More <span class="accent">Plans</span></h2>
    <div class="rel-grid">
{rel_html}
    </div>
  </div>
</section>

{footer}

{lightbox}
<script>
{LB_JS}
</script>
</body>
</html>
"""
    out = BUILD / "plans" / slug
    out.mkdir(parents=True, exist_ok=True)
    open(out / "index.html", "w").write(pdp)

print("PDPs written:", len(list((BUILD / "plans").glob("*/index.html"))))
