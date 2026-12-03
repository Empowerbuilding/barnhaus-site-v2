#!/usr/bin/env python3
"""add_tour.py v2 — one-command tour-kit add for barnhaus-site-v2 (3 queued kits)."""
import json, os, re, urllib.request
from PIL import Image

SITE = '/tmp/barnhaus-site-v2'
QA = '/home/mitch/.openclaw/workspace/_qaimg/homepage'

PLANS = [
    dict(slug='spring_creek', style='farmhouse', hero_num='15', related=['whiskey', 'briarwood', 'pedernales']),
    dict(slug='stonebridge',  style='rustic',    hero_num='16', related=['saddleback', 'timber_trails', 'mystique']),
    dict(slug='the_perch',    style='contemporary', hero_num='04', related=['silverton', 'shadow_creek', 'laiken']),
]
STYLE_LABEL = {'farmhouse': 'Farmhouse', 'rustic': 'Rustic', 'contemporary': 'Contemporary', 'modern': 'Modern', 'hill country': 'Hill Country'}

def dl(url, path):
    if not os.path.exists(path):
        urllib.request.urlretrieve(url, path)

def webp(src_png, out_path, width):
    im = Image.open(src_png).convert('RGB')
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    im.save(out_path, 'WEBP', quality=88, method=6)

def fmt(n):
    return f"{n:,}"

rel_meta = {}
HERO_V = {'whiskey': '?v=2', 'pedernales': '?v=2', 'timber_trails': '?v=2'}
for slug in set(s for p in PLANS for s in p['related']):
    d = json.load(open(f'{SITE}/data/{slug}.json'))
    if 'plan_name' in d:
        nm = d['plan_name']
        rel_meta[slug] = dict(name=(nm if nm.startswith('The ') else 'The ' + nm), code=d['plan_code'], v=HERO_V.get(slug, ''))
    else:
        rel_meta[slug] = dict(name=d['name'], code=d['style'], v=HERO_V.get(slug, ''))

TPL = open(f'{SITE}/plans/silverton/index.html').read()
# exact regions extracted once, replaced literally (no nested-div regex risk)
FP_REGION = re.search(r'<div class="floorplan">.*?</div>(?=\n      </div>\n      <aside class="panel">)', TPL, re.S).group(0)
REL_REGION = re.search(r'<div class="rel-grid">.*?</a>\n    </div>\n  </div>\n</section>', TPL, re.S).group(0)
GALLERY_REGION = re.search(r'<div class="gallery">.*?</div>', TPL, re.S).group(0)
SPECLIST_REGION = re.search(r'<ul class="speclist">.*?</ul>', TPL, re.S).group(0)
FEATS_REGION = re.search(r'<div class="feats">.*?</div>', TPL, re.S).group(0)

results = []
for plan in PLANS:
    slug, style, hero_num = plan['slug'], plan['style'], plan['hero_num']
    dp = json.load(open(f'/tmp/dp-{slug}.json'))
    name = dp['plan_name']
    disp = name if name.startswith('The ') else 'The ' + name
    code = dp['plan_code']
    sq = dp['sqft_breakdown']; pc = dp['program_counts']; env = dp['envelope_dimensions']
    af = dp['architectural_features']; tags = dp['shopify_tags']
    shots = dp['media_assets']['enhanced_standalone_money_shots']
    fps = [f['url'] for f in dp['media_assets'].get('floorplans', [])]
    video = dp['media_assets']['walkthrough_video_v1_wide_mp4']
    slabel = STYLE_LABEL[style]

    # ---------- assets ----------
    adir = f'{SITE}/assets/plans/{slug}'
    os.makedirs(adir, exist_ok=True)
    gidx = 0
    for u in shots:
        num = u.split('_Enhanced_')[1][:2]
        local = f"{QA}/still-{slug}-{num}.png"
        dl(u, local)
        if num == hero_num:
            webp(local, f'{adir}/hero.webp', 1600)
        else:
            gidx += 1
            webp(local, f'{adir}/g{gidx:02d}.webp', 1000)
    for i, u in enumerate(fps, 1):
        local = f"{QA}/fp-{slug}-{i}.png"
        dl(u, local)
        Image.open(local).convert('RGB').save(f'{adir}/fp{i}.webp', 'WEBP', quality=90, method=6)
    print(f"[{slug}] assets: hero(Enh_{hero_num}) + {gidx} gallery + {len(fps)} fp")

    # ---------- PDP from template ----------
    html = TPL
    # video
    html = re.sub(r'<source src="[^"]*\.mp4" type="video/mp4">',
                  f'<source src="{video}" type="video/mp4">', html, count=1)

    # blanket template substitutions FIRST (before region insertions, so
    # inserted rel-cards referencing silverton can't be clobbered)
    html = html.replace('The Silverton', disp)
    html = html.replace('BH-SLV-4735 · Modern', f'{code} · {slabel}')
    html = html.replace('silverton', slug)
    # gallery
    hero_line = f'          <img src="/assets/plans/{slug}/hero.webp" alt="{disp} — hero" class="zoomable" loading="lazy">'
    gal = hero_line + '\n' + '\n'.join(
        f'          <img src="/assets/plans/{slug}/g{i:02d}.webp" alt="{disp} — view" class="zoomable" loading="lazy">'
        for i in range(1, gidx + 1))
    html = html.replace(GALLERY_REGION, '<div class="gallery">\n' + gal + '\n        </div>', 1)
    # floorplans (1 or 2)
    fp_b = fmt(sq['living_sqft_total']) + ' SF living · ' + fmt(sq['total_under_roof_sqft']) + ' SF under roof'
    fp_lines = []
    for i, u in enumerate(fps, 1):
        fp_lines.append('<div class="floorplan">')
        fp_lines.append(f'          <div class="fp-label"><span>Level {i} Floor Plan</span><b>{fp_b}</b></div>')
        fp_lines.append(f'          <img src="/assets/plans/{slug}/fp{i}.webp" alt="{disp} floor plan — Level {i}" class="zoomable" loading="lazy">')
        fp_lines.append('        </div>')
    fp_new = '\n'.join(fp_lines) + '\n      '
    html = html.replace(FP_REGION, fp_new, 1)
    # speclist
    baths = f"{pc['full_bathrooms']} Full + {pc['half_bathrooms']} Half" if pc.get('half_bathrooms') else f"{pc['full_bathrooms']} Full"
    garage = f"{pc['garage_bays']}-Car · {fmt(sq['garage_enclosed_sqft'])} SF" if sq.get('garage_enclosed_sqft') else '—'
    spec_rows = [
        f'          <li><span class="k">Living area</span><span class="v">{fmt(sq["living_sqft_total"])} SF</span></li>',
        f'          <li><span class="k">Stories</span><span class="v">{dp["stories"]}</span></li>',
        f'          <li><span class="k">Bedrooms</span><span class="v">{pc["bedrooms"]}</span></li>',
        f'          <li><span class="k">Bathrooms</span><span class="v">{baths}</span></li>',
        f'          <li><span class="k">Garage / carport</span><span class="v">{garage}</span></li>',
        f'          <li><span class="k">Porches & decks</span><span class="v">{fmt(sq.get("porch_and_deck_sqft", 0))} SF</span></li>',
        f'          <li><span class="k">Total under roof</span><span class="v">{fmt(sq["total_under_roof_sqft"])} SF</span></li>',
        f'          <li><span class="k">Footprint</span><span class="v">{env["overall_footprint_display"]}</span></li>',
        f'          <li><span class="k">Ridge height</span><span class="v">{env["ridge_height_display"]}</span></li>',
        f'          <li><span class="v">{af["structural_system"]}</span></li>',
    ]
    html = html.replace(SPECLIST_REGION, '<ul class="speclist">\n' + '\n'.join(spec_rows) + '\n        </ul>', 1)
    # feat pills
    pills = '\n'.join(f'          <span class="feat">{t}</span>' for t in tags[:6])
    html = html.replace(FEATS_REGION, '<div class="feats">\n' + pills + '\n        </div>', 1)
    # related grid
    rel_cards = []
    for r in plan['related']:
        rel_cards.append(f'      <a class="rel-card" href="/plans/{r}/">')
        rel_cards.append(f'          <img src="/assets/plans/{r}/hero.webp{rel_meta[r]["v"]}" alt="{rel_meta[r]["name"]}" loading="lazy">')
        rel_cards.append('          <div class="rc-body">')
        rel_cards.append(f'            <div class="rc-name">{rel_meta[r]["name"]}</div>')
        rel_cards.append(f'            <div class="rc-meta"><span>{rel_meta[r]["code"]}</span><b>from $99</b></div>')
        rel_cards.append('          </div>')
        rel_cards.append('        </a>')
    rel_new = '<div class="rel-grid">\n' + '\n'.join(rel_cards) + '\n    </div>\n  </div>\n</section>'
    html = html.replace(REL_REGION, rel_new, 1)
    # product identity (regex — donor title varies by generation; PLAN_NAME shares the PLAN_SLUG var line)
    assert re.search(r'var PRODUCT_TITLE = "[^"]*";', html), f'{slug}: PRODUCT_TITLE var missing'
    html = re.sub(r'var PRODUCT_TITLE = "[^"]*";', f'var PRODUCT_TITLE = "{name}";', html, count=1)
    pm = re.search(r"var PLAN_SLUG = '[^']*', PLAN_NAME = '[^']*';", html)
    assert pm, f'{slug}: PLAN_NAME var line missing'
    html = html.replace(pm.group(0), f"var PLAN_SLUG = '{slug}', PLAN_NAME = '{name}';")
    html = re.sub(r'<meta name="description" content="[^"]*">',
                  f'<meta name="description" content="{disp} — {dp["archetype"][:150]}">', html, count=1)

    # structural verify
    assert html.count('<script') == TPL.count('<script'), f'{slug}: script drift'
    assert html.count('</script>') == TPL.count('</script>'), f'{slug}: close drift'
    assert html.rstrip().endswith('</html>'), f'{slug}: truncated'
    zoom_count = html.count('class="zoomable"')
    expected_zoom = gidx + 1 + len(fps)  # +1 hero-first (Mitch standing rule)
    assert zoom_count == expected_zoom, f'{slug}: zoomables {zoom_count} != {expected_zoom}'
    os.makedirs(f'{SITE}/plans/{slug}', exist_ok=True)
    open(f'{SITE}/plans/{slug}/index.html', 'w').write(html)
    print(f"[{slug}] PDP: {gidx} gallery + {len(fps)} fp = {zoom_count} zoomable ✓ scripts {html.count('<script')} ✓")

    # ---------- data json ----------
    dp['filter_style'] = style
    json.dump(dp, open(f'{SITE}/data/{slug}.json', 'w'), indent=2)

    # ---------- card ----------
    arch_short = dp['archetype'][:135].rstrip(' ,') + '…'
    baths_chip = f"{pc['full_bathrooms']}F+{pc['half_bathrooms']}H" if pc.get('half_bathrooms') else f"{pc['full_bathrooms']}F"
    card = f'''      <article class="card" data-style="{style}" data-living="{sq['living_sqft_total']}">
        <a href="plans/{slug}/" class="card-img" aria-label="View {disp}">
          <img src="/assets/plans/{slug}/hero.webp" alt="{disp} — exterior" loading="lazy">
          <span class="badge-code">{code}</span>
          <span class="badge-video"><span class="play"><svg viewBox="0 0 12 12"><path d="M3 1.5v9l7.5-4.5z"/></svg></span>Walkthrough</span>
        </a>
        <div class="card-body">
          <div class="card-title">
            <h3><a href="plans/{slug}/">{disp}</a></h3>
            <span class="style-tag">{slabel}</span>
          </div>
          <p class="card-arch">{arch_short}</p>
          <div class="specs">            <div class="spec"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg><b>{fmt(sq['living_sqft_total'])}</b><span>SF Living</span></div>
            <div class="spec"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4v16"/><path d="M2 8h18a2 2 0 0 1 2 2v10"/><path d="M2 17h20"/><path d="M6 8v9"/></svg><b>{pc['bedrooms']}</b><span>Beds</span></div>
            <div class="spec"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6 6.5 3.5a1.7 1.7 0 0 0-2.4 0L3 4.6a1.7 1.7 0 0 0 0 2.4L5.5 9.5"/><path d="M15 6l2.5-2.5a1.7 1.7 0 0 1 2.4 0l1.1 1.1a1.7 1.7 0 0 1 0 2.4L18.5 9.5"/><path d="m9 15-2.5 2.5a1.7 1.7 0 0 1-2.4 0L3 16.4"/><path d="M15 15l2.5 2.5a1.7 1.7 0 0 0 2.4 0l1.1-1.1"/><path d="M2 12h20"/></svg><b>{baths_chip}</b><span>Baths</span></div>
            <div class="spec"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 17h14v-5l-2-5H7l-2 5z"/><path d="M4 12h16"/><circle cx="7.5" cy="17.5" r="1.5"/><circle cx="16.5" cy="17.5" r="1.5"/></svg><b>{pc['garage_bays']}-Car</b><span>Garage</span></div>
          </div>
          <div class="card-ctas">
            <a class="btn-gold card-btn" href="plans/{slug}/">View Plan</a>
          </div>
        </div>
      </article>
'''
    results.append(dict(slug=slug, card=card))

# ---------- index.html ----------
idx_path = f'{SITE}/index.html'
idx = open(idx_path).read()
anchor = idx.find('href="plans/silverton/"')
assert anchor != -1
art_start = idx.rfind('<article class="card"', 0, anchor)
for r in reversed(results):
    idx = idx[:art_start] + r['card'] + idx[art_start:]
idx = idx.replace('42 plans live — 20 flagship tours + 22 store classics',
                  '45 plans live — 23 flagship tours + 22 store classics')
idx = idx.replace('Showing 42 of 42 plans · 20 flagship tours + 22 store classics',
                  'Showing 45 of 45 plans · 23 flagship tours + 22 store classics')
n_cards = idx.count('<article class="card"')
open(idx_path, 'w').write(idx)
assert n_cards == 45, f'card count {n_cards} != 45'
assert idx.rstrip().endswith('</html>')
print('index.html: 45 cards, counts bumped ✓')

# ---------- fix silverton PRODUCT_TITLE bug ----------
sp = f'{SITE}/plans/silverton/index.html'
s = open(sp).read()
if 'PRODUCT_TITLE = "Copper Ridge"' in s:
    s = s.replace('var PRODUCT_TITLE = "Copper Ridge";', 'var PRODUCT_TITLE = "Silverton";')
    open(sp, 'w').write(s)
    print('silverton PRODUCT_TITLE bug fixed ✓')

print('ALL 3 KITS ADDED')
