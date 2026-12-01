#!/usr/bin/env python3
"""Generate 20 store-plan PDPs + inject cards into index.html (dev site).
Real buy buttons: Shopify cart permalinks with live variant IDs."""
import json, os, re

REPO = "/tmp/site-v2"
order = json.load(open("/tmp/store_order.json"))
recs = {s: json.load(open(f"{REPO}/data/{s}.json")) for s in order}

STORE = "https://store.barnhaussteelbuilders.com"

BED_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4v16"/><path d="M2 8h18a2 2 0 0 1 2 2v10"/><path d="M2 17h20"/><path d="M6 8v9"/></svg>'
BATH_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6 6.5 3.5a1.7 1.7 0 0 0-2.4 0L3 4.6a1.7 1.7 0 0 0 0 2.4L5.5 9.5"/><path d="M15 6l2.5-2.5a1.7 1.7 0 0 1 2.4 0l1.1 1.1a1.7 1.7 0 0 1 0 2.4L18.5 9.5"/><path d="m9 15-2.5 2.5a1.7 1.7 0 0 1-2.4 0L3 16.4"/><path d="M15 15l2.5 2.5a1.7 1.7 0 0 0 2.4 0l1.1-1.1"/><path d="M2 12h20"/></svg>'
FRAME_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
PLAY_SVG = '<svg viewBox="0 0 12 12"><path d="M3 1.5v9l7.5-4.5z"/></svg>'

def money(p):
    p = float(p)
    return f"${p:,.0f}" if p == int(p) else f"${p:,.2f}"

def study_v(r):
    return next((v for v in r["variants"] if "study" in v["title"].lower()), None)

def constr_v(r):
    if len(r["variants"]) < 2:
        return None
    return next((v for v in r["variants"] if "study" not in v["title"].lower()), None)

# ---------- PDP ----------
def gen_pdp(r, rels):
    name, slug, style = r["name"], r["slug"], r["style"]
    sv, cv = study_v(r), constr_v(r)
    specs = []
    if r["beds"]:
        specs.append(f'<li><span class="k">Bedrooms</span><span class="v">{r["beds"]}</span></li>')
    if r["baths"]:
        specs.append(f'<li><span class="k">Bathrooms</span><span class="v">{r["baths"]}</span></li>')
    if r["sqft"]:
        specs.append(f'<li><span class="k">Living area</span><span class="v">{int(r["sqft"]):,} SF</span></li>')
    specs.append('<li><span class="k">Structure</span><span class="v">Steel Frame · Barnhaus design</span></li>')
    specs.append('<li><span class="k">Delivery</span><span class="v">Digital PDF · instant</span></li>')

    if r["video"]["type"] == "youtube":
        player = f'''<div class="player">
          <iframe style="position:absolute;inset:0;width:100%;height:100%;border:0" src="https://www.youtube.com/embed/{r["video"]["yt_id"]}" title="{name} walkthrough" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen loading="lazy"></iframe>
        </div>'''
    else:
        player = f'''<div class="player">
          <video preload="none" poster="/assets/plans/{slug}/hero.webp">
            <source src="{r["video"]["url"]}" type="video/mp4">
          </video>
          <div class="vplay"><div class="vbtn">{PLAY_SVG}</div></div>
        </div>'''

    gal = "\n".join(
        f'          <img src="/assets/plans/{slug}/g{i:02d}.webp" alt="{name} — view" class="zoomable" loading="lazy">'
        for i in range(1, r["gallery_count"] + 1)
    )
    feats = "\n".join(f'          <span class="feat">{f}</span>' for f in r["feats"])

    rungs = ""
    if sv:
        rungs += f'''<div class="rung">
            <div class="t">PDF Study Set<span>Instant download</span></div>
            <div class="p">{money(sv["price"])}</div>
          </div>'''
    if cv:
        sub = "Full builder-ready documents" if "construction" in cv["title"].lower() else "Full builder-ready documents"
        rungs += f'''<div class="rung">
            <div class="t">{cv["title"]}<span>{sub}</span></div>
            <div class="p">{money(cv["price"])}</div>
          </div>'''
    if not sv and not cv and r["variants"]:
        v = r["variants"][0]
        rungs += f'''<div class="rung">
            <div class="t">PDF Plan Set<span>Instant download</span></div>
            <div class="p">{money(v["price"])}</div>
          </div>'''
    rungs += '''<div class="rung custom">
            <div class="t">Modify This Plan<span>AI-guided, designer-reviewed</span></div>
            <div class="p">from $500</div>
          </div>'''

    primary = sv or (r["variants"][0] if r["variants"] else None)
    buy_primary = (f'<a class="btn-gold card-btn" href="{STORE}/cart/{primary["vid"]}:1">Buy Study Set — {money(primary["price"])}</a>'
                   if sv else
                   f'<a class="btn-gold card-btn" href="{STORE}/cart/{primary["vid"]}:1">Buy Plan Set — {money(primary["price"])}</a>') if primary else ""
    buy_constr = (f'<a class="btn-outline-dark card-btn" href="{STORE}/cart/{cv["vid"]}:1">Buy Construction Set — {money(cv["price"])}</a>'
                  if cv else "")

    rel_cards = "\n".join(
        f'''        <a class="rel-card" href="/plans/{x["slug"]}/">
          <img src="/assets/plans/{x["slug"]}/hero.webp" alt="{x["name"]}" loading="lazy">
          <div class="rc-body">
            <div class="rc-name">{x["name"]}</div>
            <div class="rc-meta"><span>{x["style"]}</span><b>from {money((study_v(x) or x["variants"][0])["price"])}</b></div>
          </div>
        </a>''' for x in rels)

    desc = f"{name} — {r['archetype']}. Steel-frame home design with instant PDF delivery, study sets and full construction sets."
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta name="robots" content="noindex, nofollow">
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{name} | Barnhaus Steel Builders</title>
<meta name="description" content="{desc}">
<link rel="icon" href="/assets/logo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css?v=12">
</head>
<body class="pdp">

<nav>
  <div class="wrap">
    <div class="nav-inner">
      <div class="nav-row">
        <a class="nav-logo" href="https://barnhaussteelbuilders.com/"><img src="/assets/logo.png" alt="Barnhaus Steel Builders Logo"></a>
        <button class="burger" aria-label="Open menu" onclick="document.getElementById('mmenu').classList.toggle('open')">
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="18" y2="18"/></svg>
        </button>
        <div class="nav-links">
          <a href="https://barnhaussteelbuilders.com/services">Services</a>
          <a href="https://barnhaussteelbuilders.com/our-process">Our Process</a>
          <a href="/" class="active">Plan Catalog</a>
          <a href="https://barnhaussteelbuilders.com/gallery">Project Gallery</a>
        </div>
        <div class="nav-cta">
          <a class="btn-outline-dark" href="https://barnhaussteelbuilders.com/cost-calculator">Cost Calculator</a>
          <a class="btn-gold" href="https://barnhaussteelbuilders.com/contact">Get Started</a>
        </div>
      </div>
      <div class="mobile-menu" id="mmenu">
        <a href="https://barnhaussteelbuilders.com/services">Services</a>
        <a href="https://barnhaussteelbuilders.com/our-process">Our Process</a>
        <a href="/" class="active">Plan Catalog</a>
        <a href="https://barnhaussteelbuilders.com/gallery">Project Gallery</a>
        <a href="https://barnhaussteelbuilders.com/cost-calculator">Cost Calculator</a>
        <a href="https://barnhaussteelbuilders.com/contact">Get Started</a>
      </div>
    </div>
  </div>
</nav>

<div class="wrap">
  <div class="crumb"><a href="/">&larr; All Plans</a><span class="sep">/</span><b>{name}</b></div>
</div>

<section class="detail" id="{slug.replace('_', '-')}">
  <div class="wrap">
    <div class="detail-head">
      <h3>{name}</h3>
      <span class="code">Barnhaus Store Plan · {style}</span>
    </div>
    <div class="dcols">
      <div>
{player}
        <div class="gallery">
{gal}
        </div>
      </div>
      <aside class="panel">
        <h4>Plan Specifications</h4>
        <ul class="speclist">
          {chr(10).join("          " + s for s in specs)}
        </ul>
        <div class="feats">
{feats}
        </div>
        <div class="ladder buybox">
{rungs}
          {buy_primary}
          {buy_constr}
          <a class="txtlink" href="https://barnhaussteelbuilders.com/archive">Customize free &rarr;</a>
          <div class="trust">
            <div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>Builder-ready documents</div>
            <div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>Works with any builder</div>
          </div>
        </div>
      </aside>
    </div>
  </div>
</section>


<section class="related">
  <div class="wrap">
    <h2>More <span class="accent">Plans</span></h2>
    <div class="rel-grid">
{rel_cards}
    </div>
  </div>
</section>

<footer>
  <div class="wrap">
    <div class="foot-card">
      <div class="foot-grid">
        <div class="foot-brand">
          <h3>Barnhaus Steel</h3>
          <div class="desc">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;margin-top:2px"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/></svg>
            <span>Premium Steel Frame Home Design &amp; Engineering</span>
          </div>
          <h4>CONNECT WITH US</h4>
          <div class="socials">
            <a href="https://www.facebook.com/barnhaussteelbuilders" target="_blank" rel="noopener noreferrer" aria-label="Facebook" style="background-color:rgb(24,119,242)"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg></a>
            <a href="https://www.instagram.com/barnhaussteelbuilders/" target="_blank" rel="noopener noreferrer" aria-label="Instagram" style="background-color:rgb(228,64,95)"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect width="20" height="20" x="2" y="2" rx="5" ry="5"/><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"/><line x1="17.5" x2="17.51" y1="6.5" y2="6.5"/></svg></a>
            <a href="https://www.youtube.com/@barnhaussteelbuilders" target="_blank" rel="noopener noreferrer" aria-label="YouTube" style="background-color:rgb(255,0,0)"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M2.5 17a24.12 24.12 0 0 1 0-10 2 2 0 0 1 1.4-1.4 49.56 49.56 0 0 1 16.2 0A2 2 0 0 1 21.5 7a24.12 24.12 0 0 1 0 10 2 2 0 0 1-1.4 1.4 49.55 49.55 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/><path d="m10 15 5-3-5-3z"/></svg></a>
          </div>
        </div>
        <div class="foot-col">
          <h3>Quick Links</h3>
          <div class="foot-links">
            <a href="https://barnhaussteelbuilders.com/services">Services</a>
            <a href="https://barnhaussteelbuilders.com/our-process">Our Process</a>
            <a href="/">Plan Catalog</a>
            <a href="https://barnhaussteelbuilders.com/gallery">Project Gallery</a>
            <a href="https://barnhaussteelbuilders.com/contact">Contact Us</a>
          </div>
        </div>
        <div class="foot-col">
          <h3>Contact</h3>
          <div class="foot-contact">
            <div><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;margin-top:2px"><rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg><span>larry@barnhaussteelbuilders.com</span></div>
            <div><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;margin-top:2px"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg><span>(830) 407-6296</span></div>
            <div><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;margin-top:2px"><circle cx="12" cy="12" r="10"/><path d="m17 12-5-5-5 5"/><path d="M12 17V7"/></svg><span>Spring Branch, TX</span></div>
          </div>
        </div>
        <div class="foot-col">
          <a class="foot-cta" href="https://barnhaussteelbuilders.com/contact">Schedule Consultation</a>
        </div>
      </div>
      <div class="foot-bottom">
        <p>&copy; 2026 Barnhaus Steel. All rights reserved.</p>
        <div class="foot-legal">
          <a href="https://barnhaussteelbuilders.com/terms">Terms of Service</a>
          <a href="https://barnhaussteelbuilders.com/privacy">Privacy Policy</a>
        </div>
      </div>
    </div>
  </div>
</footer>

<div class="lightbox" id="lightbox"><img id="lightbox-img" src="" alt="Enlarged image"></div>
<script>

var lb = document.getElementById('lightbox'), lbi = document.getElementById('lightbox-img');
document.querySelectorAll('.zoomable').forEach(function(img){{
  img.addEventListener('click', function(){{ lbi.src = img.src; lb.classList.add('open'); }});
}});
lb.addEventListener('click', function(){{ lb.classList.remove('open'); }});


document.querySelectorAll('.player').forEach(function(p){{
  var v = p.querySelector('video'), ov = p.querySelector('.vplay');
  if(!v || !ov) return;
  ov.addEventListener('click', function(){{ v.controls = true; v.play(); ov.style.display = 'none'; }});
  v.addEventListener('play', function(){{ ov.style.display = 'none'; }});
}});
</script>
</body>
</html>
'''

# ---------- CARD ----------
def gen_card(r):
    name, slug = r["name"], r["slug"]
    sv, cv = study_v(r), constr_v(r)
    specs = ""
    if r["beds"]:
        specs += f'\n            <div class="spec">{BED_SVG}<b>{r["beds"]}</b><span>Beds</span></div>'
    if r["baths"]:
        specs += f'\n            <div class="spec">{BATH_SVG}<b>{r["baths"]}</b><span>Baths</span></div>'
    specs += f'\n            <div class="spec">{FRAME_SVG}<b>Steel</b><span>Frame</span></div>'
    if sv and cv:
        price_row = f'''<div class="price-row">
            <div class="price-main"><b>{money(sv["price"])}</b><span>Study Set · instant download</span></div>
            <div class="price-alt"><b>{money(cv["price"])}</b>Construction Set</div>
          </div>'''
    else:
        v = r["variants"][0]
        price_row = f'''<div class="price-row">
            <div class="price-main"><b>{money(v["price"])}</b><span>Plan Set · instant download</span></div>
          </div>'''
    return f'''      <article class="card" data-source="store">
        <a href="plans/{slug}/" class="card-img" aria-label="View {name}">
          <img src="/assets/plans/{slug}/hero.webp" alt="{name} — exterior" loading="lazy">
          <span class="badge-video"><span class="play"><svg viewBox="0 0 12 12"><path d="M3 1.5v9l7.5-4.5z"/></svg></span>Walkthrough</span>
        </a>
        <div class="card-body">
          <div class="card-title">
            <h3><a href="plans/{slug}/">{name}</a></h3>
            <span class="style-tag">{r["style"]}</span>
          </div>
          <p class="card-arch">{r["archetype"]}</p>
          <div class="specs">{specs}
          </div>
          {price_row}
          <div class="card-ctas">
            <a class="btn-gold card-btn" href="plans/{slug}/">View Plan</a>
            <a class="txtlink" href="https://barnhaussteelbuilders.com/archive">Customize free &rarr;</a>
          </div>
        </div>
      </article>'''

# ---------- emit PDPs ----------
for i, s in enumerate(order):
    r = recs[s]
    rels = [recs[order[(i + k) % len(order)]] for k in (1, 2, 3)]
    d = f"{REPO}/plans/{s}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/index.html", "w").write(gen_pdp(r, rels))
print(f"PDPs written: {len(order)}")

# ---------- inject cards into index ----------
idx = open(f"{REPO}/index.html").read()
cards = "\n".join(gen_card(recs[s]) for s in order)
i = idx.rfind("</article>")
assert i > 0
idx = idx[:i + len("</article>")] + "\n" + cards + idx[i + len("</article>"):]
idx = idx.replace("18 flagship plans live", "38 plans live — 18 flagship tours + 20 store classics")
idx = idx.replace("Showing 18 of 18 flagship plans", "Showing 38 of 38 plans · 18 flagship tours + 20 store classics")
idx = idx.replace("Browse 18 builder-ready steel-frame home plans.", "Browse 38 builder-ready steel-frame home plans.")
open(f"{REPO}/index.html", "w").write(idx)
print("index.html: 20 store cards injected, counts updated")
print("cards in index now:", idx.count('<article class="card"'))
