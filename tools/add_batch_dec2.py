#!/usr/bin/env python3
"""add_batch_dec2.py — 9 tour PDP builds (6 new + 3 store upgrades) for barnhaus-site-v2.
Order in PLANS = newest-completion-first = index insertion order."""
import json, os, re, glob
from PIL import Image

SITE = '/tmp/site-v2'
Q = '/home/mitch/.openclaw/workspace/_qaimg/kits12'
DPD = '/tmp/dpjson'
STORE = 'https://store.barnhaussteelbuilders.com'

# slug, bucket folder, style key, hero NN, related trio, shopify handle, variants
PLANS = [
    dict(slug='shoal',      folder='the_shoal',      style='modern',       hero='01',
         related=['industry', 'evergreen', 'medina_shores'],
         handle='the-shoal-modern-industrial-barndominium-plan-with-shop',
         study=45854012964921, full=45854012932153, full_price=1600),
    dict(slug='ranch_view', folder='the_ranch_view', style='modern',       hero='05',
         related=['bedrock', 'copper_ridge', 'vanaheim'],
         handle='the-ranch-view',
         study=45856479903801, full=45856479936569, full_price=1600),
    dict(slug='pedernales', folder='the_pedernales', style='farmhouse',    hero='01',
         related=['spring_creek', 'briarwood', 'whiskey'],
         handle='the-pedernales-barndominium-4-bedrooms-3-baths-2-973-sf-living-riverfront-home-design-blueprints',
         study=45434011680825, full=45434011648057, full_price=1600, vbump='?v=5'),
    dict(slug='industry',   folder='the_industry',   style='rustic',       hero='04',
         related=['evergreen', 'shoal', 'saddleback'],
         handle='the-industry-modern-industrial-barndominium-plan-with-shop',
         study=45800197521465, full=45800197554233, full_price=1200),
    dict(slug='evergreen',  folder='the_evergreen',  style='modern',       hero='01',
         related=['industry', 'shoal', 'apex'],
         handle='the-evergreen-barndominium-shop-with-studio-loft-45-x-95-footprint-shop-design-build-plan',
         study=45438937989177, full=45438937956409, full_price=850, vbump='?v=5'),
    dict(slug='bloom',      folder='the_bloom',      style='modern',       hero='03',
         related=['pure_pastures', 'highland', 'clearwater'],
         handle='the-bloom-modern-barndominium-plan',
         study=45968576118841, full=45968576151609, full_price=1600),
    dict(slug='vanaheim',   folder='vanaheim',       style='contemporary', hero='01',
         related=['laiken', 'ironwood', 'silverton'],
         handle=None),
    dict(slug='vatican',    folder='the_vatican',    style='farmhouse',    hero='05',
         related=['briarwood', 'cloud_gate', 'pedernales'],
         handle='the-vatican-modern-italian-farmhouse-7-bedrooms-4-5-bathrooms-multigenerational-house-plan',
         single=45071136653369, single_price=2200, vbump='?v=5'),
    dict(slug='spur',       folder='the_spur',       style='hill_country', hero='01',
         related=['paradiso', 'canyon_ridge', 'cypress_creek'],
         handle=None),
]
STYLE_LABEL = {'farmhouse': 'Farmhouse', 'rustic': 'Rustic', 'contemporary': 'Contemporary',
               'modern': 'Modern', 'hill_country': 'Hill Country'}
# hero cache-bust for related-card refs (upgraded/known-versioned heroes)
HERO_V = {'whiskey': '?v=2', 'pedernales': '?v=5', 'timber_trails': '?v=2', 'evergreen': '?v=5',
          'vatican': '?v=5', 'highland': '?v=3', 'clearwater': '?v=2', 'canyon_ridge': '?v=22',
          'pure_pastures': '?v=2'}

def webp(src, out, width, q=88):
    im = Image.open(src).convert('RGB')
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    im.save(out, 'WEBP', quality=q, method=6)

def fmt(n): return f"{n:,}"

# related-card metadata (name/code) from data JSONs; new-batch slugs resolved from dp
rel_meta = {}
def relinfo(slug):
    if slug in rel_meta: return rel_meta[slug]
    p = f'{SITE}/data/{slug}.json'
    if os.path.exists(p):
        d = json.load(open(p))
        if 'plan_name' in d:
            nm = d['plan_name']; rel_meta[slug] = dict(name=(nm if nm.startswith('The ') or slug=='vanaheim' else 'The '+nm), code=d['plan_code'])
        else:
            rel_meta[slug] = dict(name=d['name'], code=d.get('style',''))
    else:  # same-batch new slug — pull from dp
        for pl in PLANS:
            if pl['slug'] == slug:
                dp = json.load(open(glob.glob(f"{DPD}/{pl['folder']}--*Data_Points.json")[0]))
                nm = dp['plan_name']
                rel_meta[slug] = dict(name=(nm if nm.startswith('The ') or slug=='vanaheim' else 'The '+nm), code=dp['plan_code'])
    rel_meta[slug]['v'] = HERO_V.get(slug, '')
    return rel_meta[slug]

TPL = open(f'{SITE}/plans/silverton/index.html').read()
FP_REGION = re.search(r'<div class="floorplan">.*?</div>\n      (?=<aside class="panel">)', TPL, re.S).group(0)
REL_REGION = re.search(r'<div class="rel-grid">.*?</a>\n    </div>\n  </div>\n</section>', TPL, re.S).group(0)
GALLERY_REGION = re.search(r'<div class="gallery">.*?</div>', TPL, re.S).group(0)
SPECLIST_REGION = re.search(r'<ul class="speclist">.*?</ul>', TPL, re.S).group(0)
FEATS_REGION = re.search(r'<div class="feats">.*?</div>', TPL, re.S).group(0)
RUNG12 = re.search(r'<div class="rung">\s*<div class="t">PDF Study Set.*?\$2,200</div>\s*</div>', TPL, re.S).group(0)
BTN_GOLD = '<a class="btn-gold card-btn" href="https://store.barnhaussteelbuilders.com">Buy Study Set — $99</a>'
assert BTN_GOLD in TPL

results = []
for plan in PLANS:
    slug, folder, style, hero_num = plan['slug'], plan['folder'], plan['style'], plan['hero']
    vb = plan.get('vbump', '')
    dp = json.load(open(glob.glob(f'{DPD}/{folder}--*Data_Points.json')[0]))
    name = dp['plan_name']
    disp = name if (name.startswith('The ') or slug == 'vanaheim') else 'The ' + name
    code = dp['plan_code']
    sq = dp['sqft_breakdown']; pc = dp['program_counts']; env = dp['envelope_dimensions']
    af = dp['architectural_features']; tags = dp['shopify_tags']
    video = dp['media_assets']['walkthrough_video_v1_wide_mp4']
    fp_urls = dp['media_assets'].get('floorplans', [])
    slabel = STYLE_LABEL[style]

    # ---------- assets from pre-downloaded pngs ----------
    adir = f'{SITE}/assets/plans/{slug}'
    os.makedirs(adir, exist_ok=True)
    stills = sorted(glob.glob(f'{Q}/{slug}-[0-9][0-9].png'))
    gidx = 0
    for s in stills:
        num = os.path.basename(s)[len(slug)+1:len(slug)+3]
        if num == hero_num:
            webp(s, f'{adir}/hero.webp', 1600)
        else:
            gidx += 1
            webp(s, f'{adir}/g{gidx:02d}.webp', 1000)
    nfp = len(sorted(glob.glob(f'{Q}/{slug}-fp[0-9].png')))
    for i in range(1, nfp + 1):
        im = Image.open(f'{Q}/{slug}-fp{i}.png').convert('RGB')
        if im.width > 1400: im = im.resize((1400, int(im.height*1400/im.width)), Image.LANCZOS)
        im.save(f'{adir}/fp{i}.webp', 'WEBP', quality=90, method=6)
    # delete leftover old gallery files beyond new count (upgraded slugs)
    removed = []
    for old in sorted(glob.glob(f'{adir}/g[0-9][0-9].webp')):
        n = int(os.path.basename(old)[1:3])
        if n > gidx:
            os.remove(old); removed.append(os.path.basename(old))
    for old in sorted(glob.glob(f'{adir}/fp[0-9].webp')):
        n = int(os.path.basename(old)[2])
        if n > nfp:
            os.remove(old); removed.append(os.path.basename(old))
    print(f"[{slug}] assets: hero(Enh_{hero_num}) + {gidx} gallery + {nfp} fp" + (f" (removed {removed})" if removed else ""))

    # ---------- PDP ----------
    html = TPL
    html = re.sub(r'<source src="[^"]*\.mp4" type="video/mp4">',
                  f'<source src="{video}" type="video/mp4">', html, count=1)
    html = html.replace('The Silverton', disp)
    html = html.replace('BH-SLV-4735 · Modern', f'{code} · {slabel}')
    html = html.replace('silverton', slug)
    # poster version bump for upgraded slugs
    if vb:
        html = html.replace(f'poster="/assets/plans/{slug}/hero.webp"', f'poster="/assets/plans/{slug}/hero.webp{vb}"')
    hero_line = f'          <img src="/assets/plans/{slug}/hero.webp{vb}" alt="{disp} — hero" class="zoomable" loading="lazy">'
    gal = hero_line + '\n' + '\n'.join(
        f'          <img src="/assets/plans/{slug}/g{i:02d}.webp{vb}" alt="{disp} — view" class="zoomable" loading="lazy">'
        for i in range(1, gidx + 1))
    html = html.replace(GALLERY_REGION.replace('silverton', slug).replace('The Silverton', disp),
                        '<div class="gallery">\n' + gal + '\n        </div>', 1) if False else html
    # (gallery region text changed by blanket replaces; re-extract from current html)
    cur_gal = re.search(r'<div class="gallery">.*?</div>', html, re.S).group(0)
    html = html.replace(cur_gal, '<div class="gallery">\n' + gal + '\n        </div>', 1)
    fp_b = fmt(sq['living_sqft_total']) + ' SF living · ' + fmt(sq['total_under_roof_sqft']) + ' SF under roof'
    fp_lines = []
    for i in range(1, nfp + 1):
        fp_lines.append('<div class="floorplan">')
        fp_lines.append(f'          <div class="fp-label"><span>Level {i} Floor Plan</span><b>{fp_b}</b></div>')
        fp_lines.append(f'          <img src="/assets/plans/{slug}/fp{i}.webp{vb}" alt="{disp} floor plan — Level {i}" class="zoomable" loading="lazy">')
        fp_lines.append('        </div>')
    cur_fp = re.search(r'<div class="floorplan">.*?</div>\n      (?=<aside class="panel">)', html, re.S).group(0)
    html = html.replace(cur_fp, '\n'.join(fp_lines) + '\n      ', 1)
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
    cur_spec = re.search(r'<ul class="speclist">.*?</ul>', html, re.S).group(0)
    html = html.replace(cur_spec, '<ul class="speclist">\n' + '\n'.join(spec_rows) + '\n        </ul>', 1)
    pills = '\n'.join(f'          <span class="feat">{t}</span>' for t in tags[:6])
    cur_feats = re.search(r'<div class="feats">.*?</div>', html, re.S).group(0)
    html = html.replace(cur_feats, '<div class="feats">\n' + pills + '\n        </div>', 1)
    # related
    rel_cards = []
    for r in plan['related']:
        ri = relinfo(r)
        rel_cards.append(f'      <a class="rel-card" href="/plans/{r}/">')
        rel_cards.append(f'          <img src="/assets/plans/{r}/hero.webp{ri["v"]}" alt="{ri["name"]}" loading="lazy">')
        rel_cards.append('          <div class="rc-body">')
        rel_cards.append(f'            <div class="rc-name">{ri["name"]}</div>')
        rel_cards.append(f'            <div class="rc-meta"><span>{ri["code"]}</span><b>from $99</b></div>')
        rel_cards.append('          </div>')
        rel_cards.append('        </a>')
    cur_rel = re.search(r'<div class="rel-grid">.*?</a>\n    </div>\n  </div>\n</section>', html, re.S).group(0)
    html = html.replace(cur_rel, '<div class="rel-grid">\n' + '\n'.join(rel_cards) + '\n    </div>\n  </div>\n</section>', 1)
    # product identity for swap/concierge
    html = html.replace('var PRODUCT_TITLE = "Copper Ridge";', f'var PRODUCT_TITLE = "{name}";')
    if plan.get('handle'):
        html = html.replace(f"var PRODUCT_HANDLE = '{slug}';", f"var PRODUCT_HANDLE = '{plan['handle']}';")
    html = re.sub(r'<meta name="description" content="[^"]*">',
                  f'<meta name="description" content="{disp} — {dp["archetype"][:150]}">', html, count=1)
    # ---------- buy wiring ----------
    cur_btn = BTN_GOLD
    assert cur_btn in html, f'{slug}: btn-gold anchor missing'
    if plan.get('study'):
        p = fmt(plan['full_price'])
        cur_rung = re.search(r'<div class="rung">\s*<div class="t">PDF Construction Set.*?</div>\s*</div>', html, re.S).group(0)
        html = html.replace(cur_rung, cur_rung.replace('$2,200', f'${p}'), 1)
        newbtns = (f'<a class="btn-gold card-btn" href="{STORE}/cart/{plan["study"]}:1">Buy Study Set — $99</a>\n'
                   f'          <a class="btn-outline-dark card-btn" href="{STORE}/cart/{plan["full"]}:1">Buy Construction Set — ${p}</a>')
        html = html.replace(cur_btn, newbtns, 1)
    elif plan.get('single'):
        p = fmt(plan['single_price'])
        cur_r12 = re.search(r'<div class="rung">\s*<div class="t">PDF Study Set.*?\$2,200</div>\s*</div>', html, re.S).group(0)
        single_rung = ('<div class="rung">\n'
                       '            <div class="t">PDF Plan Set<span>Full builder-ready documents · instant download</span></div>\n'
                       f'            <div class="p">${p}</div>\n'
                       '          </div>')
        html = html.replace(cur_r12, single_rung, 1)
        html = html.replace(cur_btn, f'<a class="btn-gold card-btn" href="{STORE}/cart/{plan["single"]}:1">Buy Plan Set — ${p}</a>', 1)
    # structural verify
    assert html.count('<script') == TPL.count('<script'), f'{slug}: script drift'
    assert html.count('</script>') == TPL.count('</script>'), f'{slug}: close drift'
    assert html.rstrip().endswith('</html>'), f'{slug}: truncated'
    zoom = html.count('class="zoomable"')
    assert zoom == gidx + 1 + nfp, f'{slug}: zoomables {zoom} != {gidx + 1 + nfp}'  # +1 hero-first
    # quote balance on edited lines
    assert html.count('<source src=') == 1, f'{slug}: video source broken'
    assert 'poster="/assets/plans/' + slug + '/hero.webp' in html, f'{slug}: poster broken'
    os.makedirs(f'{SITE}/plans/{slug}', exist_ok=True)
    open(f'{SITE}/plans/{slug}/index.html', 'w').write(html)
    print(f"[{slug}] PDP ok: {gidx}g+{nfp}fp={zoom} zoomables, scripts {html.count('<script')}")

    # ---------- data json ----------
    dp['filter_style'] = style
    if plan.get('handle'):
        dp['shopify_handle'] = plan['handle']
        if plan.get('study'):
            dp['variants'] = [
                {'title': 'PDF Study Set', 'price': '99.00', 'vid': plan['study']},
                {'title': 'PDF Construction Set', 'price': f"{plan['full_price']}.00", 'vid': plan['full']}]
        else:
            dp['variants'] = [{'title': 'PDF Plan Set', 'price': f"{plan['single_price']}.00", 'vid': plan['single']}]
    json.dump(dp, open(f'{SITE}/data/{slug}.json', 'w'), indent=2)

    # ---------- card ----------
    arch_short = dp['archetype'][:135].rstrip(' ,') + '…'
    baths_chip = f"{pc['full_bathrooms']}F+{pc['half_bathrooms']}H" if pc.get('half_bathrooms') else f"{pc['full_bathrooms']}F"
    if plan.get('single'):
        price_row = (f'            <div class="price-main"><b>${fmt(plan["single_price"])}</b><span>Plan Set · instant download</span></div>'
                     f'<div class="price-alt"><span><b>from $500</b> · Modify</span></div>')
    else:
        fp_price = fmt(plan['full_price']) if plan.get('study') else '2,200'
        price_row = (f'            <div class="price-main"><b>$99</b><span>Study Set · instant download</span></div>\n'
                     f'            <div class="price-alt"><span><b>${fp_price}</b> · Full Set</span><span><b>from $500</b> · Modify</span></div>')
    card = f'''      <article class="card" data-style="{style}">
        <a href="plans/{slug}/" class="card-img" aria-label="View {disp}">
          <img src="/assets/plans/{slug}/hero.webp{vb}" alt="{disp} — exterior" loading="lazy">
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
          <div class="price-row">
{price_row}
          </div>
          <div class="card-ctas">
            <a class="btn-gold card-btn" href="plans/{slug}/">View Plan</a>
            <a class="txtlink" href="plans/{slug}/">Need modifications? &rarr;</a>
          </div>
        </div>
      </article>
'''
    results.append(dict(slug=slug, card=card))

json.dump([dict(slug=r['slug'], card=r['card']) for r in results], open('/tmp/batch_cards.json', 'w'))
print('ALL 9 PDPs built. Cards staged in /tmp/batch_cards.json')
