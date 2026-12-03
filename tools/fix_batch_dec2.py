#!/usr/bin/env python3
"""Part 2: titan/bastion stills redo, shadow_creek video v2, spring_creek buy fix,
related-strip titan revert + hero cache bumps across all PDPs."""
import json, os, re, glob
from PIL import Image

SITE = '/tmp/site-v2'
Q = '/home/mitch/.openclaw/workspace/_qaimg/kits12'
DPD = '/tmp/dpjson'
STORE = 'https://store.barnhaussteelbuilders.com'

def webp(src, out, width, q=88):
    im = Image.open(src).convert('RGB')
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    im.save(out, 'WEBP', quality=q, method=6)

# ---------- 1. TITAN + BASTION stills redo ----------
for slug, folder, hero_num, newv in [('titan', 'the_titan', '02', '?v=3'), ('bastion', 'the_bastion', '01', '?v=2')]:
    dp = json.load(open(glob.glob(f'{DPD}/{folder}--*Data_Points.json')[0]))
    disp = dp['plan_name'] if dp['plan_name'].startswith('The ') else 'The ' + dp['plan_name']
    adir = f'{SITE}/assets/plans/{slug}'
    stills = sorted(glob.glob(f'{Q}/{slug}-[0-9][0-9].png'))
    gidx = 0
    for s in stills:
        num = os.path.basename(s)[len(slug)+1:len(slug)+3]
        if num == hero_num:
            webp(s, f'{adir}/hero.webp', 1600)
        else:
            gidx += 1
            webp(s, f'{adir}/g{gidx:02d}.webp', 1000)
    for i in (1, 2):
        im = Image.open(f'{Q}/{slug}-fp{i}.png').convert('RGB')
        if im.width > 1400: im = im.resize((1400, int(im.height*1400/im.width)), Image.LANCZOS)
        im.save(f'{adir}/fp{i}.webp', 'WEBP', quality=90, method=6)
    removed = []
    for old in sorted(glob.glob(f'{adir}/g[0-9][0-9].webp')):
        if int(os.path.basename(old)[1:3]) > gidx:
            os.remove(old); removed.append(os.path.basename(old))
    # also remove any legacy gen-hero style extras left alone — skip
    p = f'{SITE}/plans/{slug}/index.html'
    html = open(p).read()
    before_scripts = html.count('<script')
    # poster bump
    html = re.sub(rf'poster="/assets/plans/{slug}/hero\.webp(\?v=\d+)?"',
                  f'poster="/assets/plans/{slug}/hero.webp{newv}"', html)
    # gallery region rebuild
    gal = '\n'.join(
        f'          <img src="/assets/plans/{slug}/g{i:02d}.webp{newv}" alt="{disp} — view" class="zoomable" loading="lazy">'
        for i in range(1, gidx + 1))
    cur_gal = re.search(r'<div class="gallery">.*?</div>', html, re.S).group(0)
    html = html.replace(cur_gal, '<div class="gallery">\n' + gal + '\n        </div>', 1)
    # fp refs bump (keep existing fp-label text/structure, just bump img src version)
    html = re.sub(rf'src="/assets/plans/{slug}/fp(\d)\.webp(\?v=\d+)?"',
                  rf'src="/assets/plans/{slug}/fp\1.webp{newv}"', html)
    ns = html.count('<script')
    assert ns == before_scripts, f'{slug}: script drift'
    assert html.rstrip().endswith('</html>'), f'{slug}: truncated'
    fp_ct = len(re.findall(rf'src="/assets/plans/{slug}/fp\d\.webp', html))
    zoom = html.count('class="zoomable"')
    assert zoom == gidx + fp_ct, f'{slug}: zoomables {zoom} != {gidx}+{fp_ct}'
    assert html.count('<source src=') <= 1
    open(p, 'w').write(html)
    # data json refresh
    dp['filter_style'] = 'modern'
    if slug == 'titan':
        dp['shopify_handle'] = 'the-titan-luxury-modern-steel-barndominium-plan-with-shop'
        dp['variants'] = [{'title': 'PDF Study Set', 'price': '99.00', 'vid': 45795391799353},
                          {'title': 'PDF Construction Set', 'price': '2200.00', 'vid': 45795391832121}]
    else:
        dp['shopify_handle'] = 'the-bastion'
        dp['variants'] = [{'title': 'PDF Study Set', 'price': '99.00', 'vid': 46265658310713},
                          {'title': 'PDF Construction Set', 'price': '2200.00', 'vid': 46265671581753}]
    json.dump(dp, open(f'{SITE}/data/{slug}.json', 'w'), indent=2)
    print(f'[{slug}] redo: hero(Enh_{hero_num}) + {gidx}g + 2fp, zoomables {zoom}, removed {removed}')

# ---------- 2. SHADOW CREEK video v2 ----------
p = f'{SITE}/plans/shadow_creek/index.html'
html = open(p).read()
assert 'Shadow_Creek_FullHouse_Marketing_Enscape_v1.mp4' in html, 'shadow_creek v1 url missing'
html = html.replace('Shadow_Creek_FullHouse_Marketing_Enscape_v1.mp4', 'Shadow_Creek_FullHouse_Marketing_Enscape_v2.mp4')
assert html.count('<source src=') == 1
open(p, 'w').write(html)
print('[shadow_creek] video -> v2')

# ---------- 3. SPRING CREEK honest buy ladder ----------
p = f'{SITE}/plans/spring_creek/index.html'
html = open(p).read()
r12 = re.search(r'<div class="rung">\s*<div class="t">PDF Study Set.*?\$2,200</div>\s*</div>', html, re.S)
assert r12, 'spring_creek rungs missing'
single = ('<div class="rung">\n'
          '            <div class="t">PDF Construction Set<span>Full builder-ready documents · instant download</span></div>\n'
          '            <div class="p">$1,600</div>\n'
          '          </div>')
html = html.replace(r12.group(0), single, 1)
old_btn = '<a class="btn-gold card-btn" href="https://store.barnhaussteelbuilders.com">Buy Study Set — $99</a>'
assert old_btn in html, 'spring_creek btn missing'
html = html.replace(old_btn, f'<a class="btn-gold card-btn" href="{STORE}/cart/45071137177657:1">Buy Construction Set — $1,600</a>', 1)
assert html.rstrip().endswith('</html>')
open(p, 'w').write(html)
print('[spring_creek] ladder -> single $1,600 construction + real cart link')

# ---------- 4. Related-strip titan revert + hero cache bumps everywhere ----------
BUMPS = {'evergreen': '?v=5', 'pedernales': '?v=5', 'vatican': '?v=5', 'titan': '?v=3', 'bastion': '?v=2'}
changed = []
for page in glob.glob(f'{SITE}/plans/*/index.html') + [f'{SITE}/index.html']:
    pslug = page.split('/')[-2] if page.endswith('plans/' + page.split('/')[-2] + '/index.html') else 'index'
    html = open(page).read()
    orig = html
    for hs, v in BUMPS.items():
        if f'/plans/{hs}/' in page:
            continue  # own page already handled
        html = re.sub(rf'src="/assets/plans/{hs}/hero\.webp(\?v=\d+)?"', f'src="/assets/plans/{hs}/hero.webp{v}"', html)
    if html != orig:
        open(page, 'w').write(html)
        changed.append(os.path.basename(os.path.dirname(page)))
print('hero bumps in:', changed)

# titan revert in bastion + generation related strips
def swap_rel(page_slug, out_slug, out_name):
    p = f'{SITE}/plans/{page_slug}/index.html'
    html = open(p).read()
    pat = re.compile(r'<a class="rel-card" href="/plans/' + out_slug + r'/">.*?</a>', re.S)
    m = pat.search(html)
    assert m, f'{page_slug}: rel-card {out_slug} not found'
    new = ('<a class="rel-card" href="/plans/titan/">\n'
           '          <img src="/assets/plans/titan/hero.webp?v=3" alt="The Titan" loading="lazy">\n'
           '          <div class="rc-body">\n'
           '            <div class="rc-name">The Titan</div>\n'
           '            <div class="rc-meta"><span>BH-TTN-8809</span><b>from $99</b></div>\n'
           '          </div>\n'
           '        </a>')
    html = html.replace(m.group(0), new, 1)
    assert html.rstrip().endswith('</html>')
    open(p, 'w').write(html)
    print(f'[{page_slug}] rel-card {out_slug} -> titan')
swap_rel('bastion', 'silverton', 'The Silverton')
swap_rel('generation', 'shadow_creek', 'Shadow Creek')
print('PART 2 DONE')
