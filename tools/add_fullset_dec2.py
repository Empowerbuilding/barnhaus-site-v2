#!/usr/bin/env python3
"""add_fullset_dec2.py — add the 3 approved-full-set plans to the dev catalog:
  the_retreat (tour kit from retreat-shopify-20261129 bucket),
  farm_modern + orlando (store plans from live Shopify listings).
Follows add_batch_dec2.py patterns: literal-region replacement + structural asserts."""
import json, os, re, shutil
from PIL import Image

SITE = '/tmp/site-v2'
RAW = '/tmp/add3/raw'
BUCKET = 'https://ejsnbluvkqocuchifdvp.supabase.co/storage/v1/object/public/docs/blueprint/retreat-shopify-20261129'

def webp(src, dest, width, quality=88):
    im = Image.open(src).convert('RGB')
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    im.save(dest, 'WEBP', quality=quality, method=6)

# ---------------- 1. ASSETS ----------------
A = {
 'the_retreat': [
   ('retreat-Retreat_Render_01_Exterior_Front_v6.png', 'hero.webp', 1600),
   ('retreat-Retreat_Render_02_Vaulted_GreatRoom_v6.png', 'g01.webp', 1000),
   ('retreat-Retreat_Render_03_Chefs_Kitchen_v6.png', 'g02.webp', 1000),
   ('retreat-Retreat_Render_04_Rear_Porch_Pavilion_v6.png', 'g03.webp', 1000),
   ('retreat-Retreat_Marketing_02_RearPavilion_v8_wide.png', 'g04.webp', 1000),
   ('retreat-Retreat_Marketing_03_Kitchen_FullPan_v8_wide.png', 'g05.webp', 1000),
   ('retreat-Retreat_Marketing_04_ButlersPantry_v8_wide.png', 'g06.webp', 1000),
   ('retreat-Retreat_Marketing_05_Bath_WalkInShower_v8_wide.png', 'g07.webp', 1000),
   ('retreat-Retreat_Marketing_06_Upstairs_Suites_v8_wide.png', 'g08.webp', 1000),
   ('retreat-Retreat_FloorPlan_Level1_v6.png', 'fp1.webp', 1400),
   ('retreat-Retreat_FloorPlan_Level2_v6.png', 'fp2.webp', 1400),
 ],
 'farm_modern': [
   ('farm_modern-01.jpg', 'hero.webp', 1600),
   ('farm_modern-00.png', 'g01.webp', 1000),
   ('farm_modern-02.jpg', 'g02.webp', 1000),
   ('farm_modern-03.jpg', 'g03.webp', 1000),
   ('farm_modern-04.jpg', 'g04.webp', 1000),
   ('farm_modern-05.jpg', 'g05.webp', 1000),
   ('farm_modern-06.jpg', 'g06.webp', 1000),
   ('farm_modern-07.jpg', 'g07.webp', 1000),
   ('farm_modern-08.jpg', 'g08.webp', 1000),
   ('farm_modern-09.jpg', 'g09.webp', 1000),
   ('farm_modern-10.webp', 'fp1.webp', 1400),
 ],
 'orlando': [
   ('orlando-01.jpg', 'hero.webp', 1600),
   ('orlando-00.jpg', 'g01.webp', 1000),
   ('orlando-02.jpg', 'g02.webp', 1000),
   ('orlando-04.jpg', 'g03.webp', 1000),
   ('orlando-03.jpg', 'g04.webp', 1000),
   ('orlando-05.jpg', 'g05.webp', 1000),
 ],
}
for slug, files in A.items():
    adir = f'{SITE}/assets/plans/{slug}'
    os.makedirs(adir, exist_ok=True)
    for src, dest, w in files:
        webp(f'{RAW}/{src}', f'{adir}/{dest}', w)
    print(f'[{slug}] assets: {len(files)} files')

# ---------------- 2. REGION EXTRACTORS ----------------
def region(html, pat):
    m = re.search(pat, html, re.S)
    assert m, f'region not found: {pat[:60]}'
    return m.group(0)

GALLERY_PAT = r'<div class="gallery">.*?</div>'
SPECLIST_PAT = r'<ul class="speclist">.*?</ul>'
FEATS_PAT = r'<div class="feats">.*?</div>'
LADDER_PAT = r'<div class="ladder buybox">.*?</div>\s*(?=<div class="trust">|</aside>)'
REL_PAT = r'<div class="rel-grid">.*?</a>\n    </div>\n  </div>\n</section>'
FP_PAT = r'<div class="floorplan">.*?</div>\n(?=\s*<div class="floorplan">|.*?</section>)'

def gal_imgs(slug, n, name):
    imgs = [f'          <img src="/assets/plans/{slug}/hero.webp" alt="{name} — hero" class="zoomable" loading="lazy">']
    for i in range(1, n + 1):
        imgs.append(f'          <img src="/assets/plans/{slug}/g{i:02d}.webp" alt="{name} — view" class="zoomable" loading="lazy">')
    return '<div class="gallery">\n' + '\n'.join(imgs) + '\n        </div>'

def speclist(rows):
    lis = '\n'.join(f'          <li><span class="k">{k}</span><span class="v">{v}</span></li>' for k, v in rows)
    return f'        <ul class="speclist">\n{lis}\n        </ul>'

def feats(items):
    spans = '\n'.join(f'          <span class="feat">{f}</span>' for f in items)
    return f'        <div class="feats">\n{spans}\n        </div>'

def rel_card(href, img, name, meta_l, meta_b):
    return (f'        <a class="rel-card" href="/plans/{href}/">\n'
            f'          <img src="/assets/plans/{href}/hero.webp{img}" alt="{name}" loading="lazy">\n'
            f'          <div class="rc-body">\n'
            f'            <div class="rc-name">{name}</div>\n'
            f'            <div class="rc-meta"><span>{meta_l}</span><b>{meta_b}</b></div>\n'
            f'          </div>\n'
            f'        </a>')

def rel_region(cards):
    return ('    <div class="rel-grid">\n' + '\n'.join(cards) +
            '\n    </div>\n  </div>\n</section>')

MODRUNG = ('<div class="rung custom modrung" onclick="openModModal()" role="button" tabindex="0" onkeydown="if(event.key===\'Enter\')openModModal()" title="Talk through your modifications with the Design Concierge">\n'
           '            <div class="t">Modify This Plan<span>AI-guided, designer-reviewed — talk it through with our concierge &rarr;</span></div>\n'
           '            <div class="p">from $500 &rarr;</div>\n'
           '          </div>')
BOOKRUNG = ('<div class="rung bookrung" onclick="openBookModal()" role="button" tabindex="0" onkeydown="if(event.key===\'Enter\')openBookModal()" title="Talk it through with our design team — free 30-minute session">\n'
            '            <div class="t">Book a Free Design Session<span>Not sure yet? Talk it through with our design team &rarr;</span></div>\n'
            '            <div class="p">Free &rarr;</div>\n'
            '          </div>')
CALC = ('          <a class="calc-cta" href="#" onclick="return openCalcModal()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8M8 10h8M8 14h8M8 18h4"/></svg><span>Estimate your build cost — free tool</span><b class="arr">&rarr;</b></a>')

def ladder(rungs, buys, extra=''):
    return ('        <div class="ladder buybox">\n' + rungs + '\n          ' +
            '\n          '.join(buys) + f'\n{extra}' + CALC +
            '\n          <div class="trust">\n'
            '            <div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>Builder-ready documents</div>\n'
            '            <div><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>Works with any builder</div>\n'
            '          </div>\n'
            '        </div>')

def rung(t, sub, p):
    return (f'<div class="rung">\n            <div class="t">{t}<span>{sub}</span></div>\n'
            f'            <div class="p">{p}</div>\n          </div>')

def fp_block(slug, label, sub, i, name):
    return (f'<div class="floorplan">\n          <div class="fp-label"><span>{label}</span><b>{sub}</b></div>\n'
            f'          <img src="/assets/plans/{slug}/fp{i}.webp" alt="{name} floor plan — {label}" class="zoomable" loading="lazy">\n'
            f'        </div>')

def swap_regions(html, repls):
    for old, new in repls:
        assert old in html, f'literal not found: {old[:80]}'
        html = html.replace(old, new)
    return html

def finish(pdp, slug, disp, code_line, title, meta, plan_slug, plan_name, prod_handle, prod_title):
    repls = []
    m = re.search(r'<title>.*?</title>', pdp)
    repls.append((m.group(0), f'<title>{title}</title>'))
    m = re.search(r'<meta name="description" content="[^"]*">', pdp)
    repls.append((m.group(0), f'<meta name="description" content="{meta}">'))
    repls.append((region(pdp, r'<div class="crumb">.*?</div>'),
                  f'<div class="crumb"><a href="/">&larr; All Plans</a><span class="sep">/</span><b>{disp}</b></div>'))
    repls.append((region(pdp, r'<section class="detail" id="[^"]*">'),
                  f'<section class="detail" id="{slug}">'))
    repls.append((region(pdp, r'<div class="detail-head">.*?</div>'),
                  f'    <div class="detail-head">\n      <h3>{disp}</h3>\n      <span class="code">{code_line}</span>\n    </div>'))
    mline = re.search(r"var PLAN_SLUG = '[^']+', PLAN_NAME = '[^']+';", pdp)
    assert mline, 'config line not found'
    repls.append((mline.group(0), f"var PLAN_SLUG = '{plan_slug}', PLAN_NAME = '{plan_name}';"))
    m3 = re.search(r"var PRODUCT_HANDLE = '([^']+)'", pdp)
    repls.append((m3.group(0), "var PRODUCT_HANDLE = '" + prod_handle + "'"))
    repls.append((re.search(r'var PRODUCT_TITLE = "([^"]+)"', pdp).group(0), f'var PRODUCT_TITLE = "{prod_title}"'))
    # silverton/titan/bungalow donor slugs in asset refs get region-swapped separately
    pdp = swap_regions(pdp, repls)
    return pdp

# ---------------- 3. THE RETREAT (silverton clone) ----------------
R = open(f'{SITE}/plans/silverton/index.html').read()
ret_ladder = ladder(
    rung('PDF Study Set', 'Instant download', '$99') + rung('PDF Construction Set', 'Full builder-ready documents', '$2,200') + MODRUNG + BOOKRUNG,
    ['<a class="btn-gold card-btn" href="https://store.barnhaussteelbuilders.com">Buy Study Set — $99</a>'])
ret_fps = (fp_block('the_retreat', 'Level 1 Floor Plan', '2,669 SF living · great room, kitchen, primary suite', 1, 'The Retreat') + '\n        ' +
           fp_block('the_retreat', 'Level 2 Floor Plan', '1,811 SF · bedrooms 2–5, baths, flex', 2, 'The Retreat'))
ret_rel = rel_region([
    rel_card('canyon_ridge', '?v=22', 'The Canyon Ridge', 'BH-CNR-4186', 'from $99'),
    rel_card('paradiso', '', 'The Paradiso', 'BH-PAR-3371', 'from $99'),
    rel_card('cypress_creek', '', 'The Cypress Creek', 'BH-CYC-2702', 'from $99'),
])
R = swap_regions(R, [
    (region(R, GALLERY_PAT), gal_imgs('the_retreat', 8, 'The Retreat')),
    (region(R, r'(?s)<div class="floorplan">.*?</div>\s*<div class="floorplan">.*?</div>'), ret_fps),
    (region(R, SPECLIST_PAT), speclist([
        ('Living area', '4,480 SF · two story'), ('Bedrooms', '5'), ('Bathrooms', '2.5'),
        ('Porches', '4,914 SF wrap-around + porte cochère'), ('Under roof', '9,394 SF total'),
        ('Structure', 'Steel Frame · Barnhaus design'), ('Delivery', 'Digital PDF · instant')])),
    (region(R, FEATS_PAT), feats(['Hill Country Lodge', 'Wrap-Around Porch', 'Porte Cochère', 'Gun Room',
        'Butler&rsquo;s Pantry', 'Outdoor Kitchen', 'Two Story', '5 Bedroom'])),
    (region(R, LADDER_PAT), ret_ladder),
    (region(R, REL_PAT), ret_rel),
    (region(R, r'<source src="[^"]*"\s*type="video/mp4">'),
     f'<source src="{BUCKET}/Retreat_FullHouse_Marketing_Enscape_v8_wide.mp4" type="video/mp4">'),
])
R = R.replace('poster="/assets/plans/silverton/hero.webp?v=2"', 'poster="/assets/plans/the_retreat/hero.webp"')
R = finish(R, 'the_retreat', 'The Retreat', 'BH-RET-4480 · Hill Country',
           'The Retreat | Barnhaus Steel Builders',
           'The Retreat — Hill Country luxury steel lodge plan. 4,480 SF living, 5 bed, 2.5 bath, wrap-around porch, porte cochère, gun room, butler&rsquo;s pantry, outdoor kitchen.',
           'the_retreat', 'Retreat', 'the_retreat', 'The Retreat')
open(f'{SITE}/plans/the_retreat/index.html', 'w').write(R)
print('[the_retreat] PDP written', len(R))

# ---------------- 4. FARM MODERN (titan clone) ----------------
T = open(f'{SITE}/plans/titan/index.html').read()
fm_ladder = ladder(
    rung('PDF Study Set', 'Instant download · $100 credit toward full set', '$99') +
    rung('PDF Construction Set', 'Full builder-ready documents · 1-build license', '$1,600') + MODRUNG + BOOKRUNG,
    ['<a class="btn-gold card-btn" href="https://store.barnhaussteelbuilders.com/cart/45935281864761:1">Buy Study Set — $99</a>',
     '<a class="btn-outline-dark card-btn" href="https://store.barnhaussteelbuilders.com/cart/45935281897529:1">Buy Construction Set — $1,600</a>',
     '<a class="txtlink" href="https://store.barnhaussteelbuilders.com/cart/45935355199545:1">Add architectural material takeoff — $199 &rarr;</a>'])
fm_fp = fp_block('farm_modern', 'Floor Plans — Level 1 + Level 2', '3,379 SF living · area schedule', 1, 'The Farm Modern')
fm_rel = rel_region([
    rel_card('pure_pastures', '?v=2', 'The Pure Pastures', 'BH-PPA-2626', 'from $99'),
    rel_card('whiskey', '?v=2', 'The Whiskey', 'Modern Steel Farmhouse', 'from $99'),
    rel_card('briarwood', '', 'The Briarwood', 'BH-BRW-2404', 'from $99'),
])
T = swap_regions(T, [
    (region(T, GALLERY_PAT), gal_imgs('farm_modern', 9, 'The Farm Modern')),
    (region(T, r'(?s)<div class="floorplan">.*?</div>\s*<div class="floorplan">.*?</div>'), fm_fp),
    (region(T, SPECLIST_PAT), speclist([
        ('Living area', '3,379 SF · 2,748 main + 631 upper'), ('Bedrooms', '4'), ('Bathrooms', '3.5'),
        ('Garage', '961 SF · four 10&times;10 doors'), ('Patios', '1,005 SF + 201 SF signature silo'),
        ('Under roof', '5,898 SF total'), ('Structure', 'Steel Frame · dual-system ready'), ('Delivery', 'Digital PDF · instant')])),
    (region(T, FEATS_PAT), feats(['Modern Farmhouse', 'Signature Silo', '4-Car Garage', 'Outdoor Kitchen',
        'Open Concept', 'Dual-System Frame', 'Two Story'])),
    (region(T, LADDER_PAT), fm_ladder),
    (region(T, REL_PAT), fm_rel),
    ('data-yt="tWpIpwMsdiI"', 'data-yt="94KuP-BP7tA"'),
])
T = T.replace('poster="/assets/plans/titan/hero.webp?v=3"', 'poster="/assets/plans/farm_modern/hero.webp"')
T = finish(T, 'farm_modern', 'The Farm Modern', 'Barnhaus Store Plan · Modern Farmhouse',
           'The Farm Modern | Barnhaus Steel Builders',
           'The Farm Modern — modern farmhouse barndominium plan with signature silo, 1,005 SF patio and 4-car garage. 3,379 SF living, 4 bed, 3.5 bath.',
           'farm_modern', 'Farm Modern', 'farm-modern-barndominium-plan', 'The Farm Modern')
open(f'{SITE}/plans/farm_modern/index.html', 'w').write(T)
print('[farm_modern] PDP written', len(T))

# ---------------- 5. ORLANDO (bungalow clone, image-only) ----------------
B = open(f'{SITE}/plans/bungalow/index.html').read()
orl_ladder = ladder(
    rung('PDF Plan Set', 'Instant download · complete blueprint package', '$1,200') + MODRUNG + BOOKRUNG,
    ['<a class="btn-gold card-btn" href="https://store.barnhaussteelbuilders.com/cart/45071137243193:1">Buy Plan Set — $1,200</a>'])
orl_rel = rel_region([
    rel_card('timber_trails', '?v=2', 'The Timber Trails', 'Modern Farmhouse', 'from $99'),
    rel_card('cloud_gate', '?v=2', 'The Cloud Gate', 'Modern Farmhouse', 'from $1,200'),
    rel_card('whiskey', '?v=2', 'The Whiskey', 'Modern Steel Farmhouse', 'from $99'),
])
B = swap_regions(B, [
    (region(B, GALLERY_PAT), gal_imgs('orlando', 5, 'The Orlando')),
    (region(B, SPECLIST_PAT), speclist([
        ('Living area', '1,939 SF'), ('Bedrooms', '3'), ('Bathrooms', '2.5'),
        ('Garage', '2-car attached'), ('Patios', 'Two covered patios'),
        ('Structure', 'Steel Frame · Barnhaus design'), ('Delivery', 'Digital PDF · instant')])),
    (region(B, FEATS_PAT), feats(['Industrial Modern', 'Farmhouse', 'Open Concept', '2-Car Garage',
        'Two Patios', 'Family Home', 'Mid-Cury Modern Charm'.replace('Cury', 'Century')])),
    (region(B, LADDER_PAT), orl_ladder),
    (region(B, REL_PAT), orl_rel),
])
# image-only: strip video source + play overlay
B = re.sub(r'\s*<source src="[^"]*" type="video/mp4">', '', B, count=1)
B = re.sub(r'\s*<div class="vplay">.*?</div>\s*</div>', '\n        </div>', B, count=1, flags=re.S)
B = B.replace('poster="/assets/plans/bungalow/hero.webp?v=2"', 'poster="/assets/plans/orlando/hero.webp"')
B = finish(B, 'orlando', 'The Orlando', 'Barnhaus Store Plan · Industrial Modern Farmhouse',
           'The Orlando | Barnhaus Steel Builders',
           'The Orlando — industrial modern farmhouse barndominium plan. 1,939 SF living, 3 bed, 2.5 bath, 2-car garage, open concept.',
           'orlando', 'Orlando', 'the-orlando-barndominium-3-bedrooms-2-5-baths-1-939-sf-living-industrial-modern-farmhouse-design-blueprints', 'The Orlando')
open(f'{SITE}/plans/orlando/index.html', 'w').write(B)
print('[orlando] PDP written', len(B))

# ---------------- 6. DATA JSONS ----------------
dp = json.load(open('/tmp/add3/Retreat_Shopify_Data_Points.json'))
dp['filter_style'] = 'hill_country'
json.dump(dp, open(f'{SITE}/data/the_retreat.json', 'w'), indent=2)

json.dump({
  'source': 'shopify_store', 'slug': 'farm_modern', 'name': 'The Farm Modern',
  'style': 'Modern Farmhouse Barndominium', 'archetype': 'Modern Farmhouse Barndominium Plan w/ 3,379 SF Living, 4 Bed / 3.5 Bath, Signature Silo, 4-Car Garage',
  'beds': '4', 'baths': '3.5', 'sqft': '3379',
  'feats': ['Modern Farmhouse', 'Signature Silo', '4-Car Garage', 'Outdoor Kitchen', 'Open Concept', 'Dual-System Frame'],
  'video': {'type': 'youtube', 'id': '94KuP-BP7tA'},
  'handle': 'farm-modern-barndominium-plan',
  'store_url': 'https://store.barnhaussteelbuilders.com/products/farm-modern-barndominium-plan',
  'variants': [
    {'title': 'PDF Study Set (Not for Construction)', 'price': '99.00', 'vid': '45935281864761'},
    {'title': 'PDF Construction Set', 'price': '1600.00', 'vid': '45935281897529'},
    {'title': 'Material Takeoffs', 'price': '199.00', 'vid': '45935355199545'}],
  'gallery_count': 9, 'filter_style': 'farmhouse'
}, open(f'{SITE}/data/farm_modern.json', 'w'), indent=2)

json.dump({
  'source': 'shopify_store', 'slug': 'orlando', 'name': 'The Orlando',
  'style': 'Industrial Modern Farmhouse', 'archetype': 'Industrial Modern Farmhouse Plan w/ 1,939 SF Living, 3 Bed / 2.5 Bath, 2-Car Garage',
  'beds': '3', 'baths': '2.5', 'sqft': '1939',
  'feats': ['Industrial Modern', 'Farmhouse', 'Open Concept', '2-Car Garage', 'Two Patios'],
  'video': None,
  'handle': 'the-orlando-barndominium-3-bedrooms-2-5-baths-1-939-sf-living-industrial-modern-farmhouse-design-blueprints',
  'store_url': 'https://store.barnhaussteelbuilders.com/products/the-orlando-barndominium-3-bedrooms-2-5-baths-1-939-sf-living-industrial-modern-farmhouse-design-blueprints',
  'variants': [{'title': 'Default Title', 'price': '1200.00', 'vid': '45071137243193'}],
  'gallery_count': 5, 'filter_style': 'farmhouse'
}, open(f'{SITE}/data/orlando.json', 'w'), indent=2)
print('[data] 3 JSONs written')

# ---------------- 7. CARDS + INDEX ----------------
def card(slug, disp, style_tag, style_key, arch, specs, badges, hero_v=''):
    bv = ''
    if 'code' in badges:
        bv += f'\n          <span class="badge-code">{badges["code"]}</span>'
    if badges.get('video'):
        bv += '\n          <span class="badge-video"><span class="play"><svg viewBox="0 0 12 12"><path d="M3 1.5v9l7.5-4.5z"/></svg></span>Walkthrough</span>'
    spec_html = ''
    icons = {
      'sf': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>',
      'bed': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4v16"/><path d="M2 8h18a2 2 0 0 1 2 2v10"/><path d="M2 17h20"/><path d="M6 8v9"/></svg>',
      'bath': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6 6.5 3.5a1.7 1.7 0 0 0-2.4 0L3 4.6a1.7 1.7 0 0 0 0 2.4L5.5 9.5"/><path d="M15 6l2.5-2.5a1.7 1.7 0 0 1 2.4 0l1.1 1.1a1.7 1.7 0 0 1 0 2.4L18.5 9.5"/><path d="m9 15-2.5 2.5a1.7 1.7 0 0 1-2.4 0L3 16.4"/><path d="M15 15l2.5 2.5a1.7 1.7 0 0 0 2.4 0l1.1-1.1"/><path d="M2 12h20"/></svg>',
      'car': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 17h14v-5l-2-5H7l-2 5z"/><path d="M4 12h16"/><circle cx="7.5" cy="17.5" r="1.5"/><circle cx="16.5" cy="17.5" r="1.5"/></svg>'}
    for (val, lab, ic) in specs:
        spec_html += f'            <div class="spec">{icons[ic]}<b>{val}</b><span>{lab}</span></div>\n'
    living = next((re.search(r'([0-9][0-9,]*)', v).group(1).replace(',', '') for (lab, v) in specs if lab == 'Living area'), '')
    return (f'''      <article class="card" data-style="{style_key}" data-living="{living}">
        <a href="plans/{slug}/" class="card-img" aria-label="View {disp}">
          <img src="/assets/plans/{slug}/hero.webp{hero_v}" alt="{disp} — exterior" loading="lazy">{bv}
        </a>
        <div class="card-body">
          <div class="card-title">
            <h3><a href="plans/{slug}/">{disp}</a></h3>
            <span class="style-tag">{style_tag}</span>
          </div>
          <p class="card-arch">{arch}</p>
          <div class="specs">
{spec_html}          </div>
          <div class="card-ctas">
            <a class="btn-gold card-btn" href="plans/{slug}/">View Plan</a>
          </div>
        </div>
      </article>
''')

retreat_card = card('the_retreat', 'The Retreat', 'Hill Country Luxury Lodge', 'hill_country',
  'Hill Country luxury lodge plan w/ wrap-around porch, porte cochère, gun room, butler&rsquo;s pantry and outdoor kitchen — 4,480 SF.',
  [('4,480', 'SF Living', 'sf'), ('5', 'Beds', 'bed'), ('2.5', 'Baths', 'bath'), ('4,914', 'SF Porches', 'car')],
  {'code': 'BH-RET-4480', 'video': True})
fm_card = card('farm_modern', 'The Farm Modern', 'Modern Farmhouse Barndominium', 'farmhouse',
  'Modern farmhouse barndominium plan w/ signature 201 SF silo, 1,005 SF patio and 961 SF 4-car garage — 3,379 SF living.',
  [('3,379', 'SF Living', 'sf'), ('4', 'Beds', 'bed'), ('3.5', 'Baths', 'bath'), ('961', 'SF Garage', 'car')],
  {'video': True})
orl_card = card('orlando', 'The Orlando', 'Industrial Modern Farmhouse', 'farmhouse',
  'Industrial modern farmhouse plan w/ open concept living, 2-car garage and two covered patios — 1,939 SF family home.',
  [('1,939', 'SF Living', 'sf'), ('3', 'Beds', 'bed'), ('2.5', 'Baths', 'bath'), ('2-Car', 'Garage', 'car')],
  {})

idx = open(f'{SITE}/index.html').read()
def insert_after_card(html, after_slug, new_card):
    # find the end of the article containing plans/<slug>/
    m = re.search(r'<article class="card"(?:(?!</article>).)*?plans/' + after_slug + r'/(?:(?!</article>).)*?</article>', html, re.S)
    assert m, f'card not found: {after_slug}'
    return html[:m.end()] + '\n' + new_card.rstrip('\n') + html[m.end():]

idx = insert_after_card(idx, 'spur', retreat_card)
idx = insert_after_card(idx, 'york_creek', fm_card)
idx = insert_after_card(idx, 'timber_trails', orl_card)

reps = [('47 plans available', '50 plans available'), ('Showing 47 of 47', 'Showing 50 of 50')]
for old, new in reps:
    assert old in idx, f'count text missing: {old}'
    idx = idx.replace(old, new)
open(f'{SITE}/index.html', 'w').write(idx)
print('[index] 3 cards inserted, counts 47->50')
print('DONE')
