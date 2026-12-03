#!/usr/bin/env python3
"""The Perch 12/2 kit redo: new stills (hero Enh_01), v2_wide video, new fps, new dp. Assets ?v=2."""
import json, os, re, glob
from PIL import Image

SITE = '/tmp/site-v2'
Q = '/home/mitch/.openclaw/workspace/_qaimg/perch2'
slug = 'the_perch'
V = '?v=2'
dp = json.load(open(f'{Q}/The_Perch_Shopify_Data_Points.json'))
disp = dp['plan_name'] if dp['plan_name'].startswith('The ') else 'The ' + dp['plan_name']
code = dp['plan_code']
sq = dp['sqft_breakdown']; pc = dp['program_counts']; env = dp['envelope_dimensions']
af = dp['architectural_features']; tags = dp['shopify_tags']
video = dp['media_assets']['walkthrough_video_v2_wide_mp4']

def webp(src, out, width, q=88):
    im = Image.open(src).convert('RGB')
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    im.save(out, 'WEBP', quality=q, method=6)
def fmt(n): return f"{n:,}"

adir = f'{SITE}/assets/plans/{slug}'
stills = sorted(glob.glob(f'{Q}/The_Perch_Enhanced_*.png'))
assert len(stills) == 10
gidx = 0
for s in stills:
    num = os.path.basename(s).split('_Enhanced_')[1][:2]
    if num == '01':
        webp(s, f'{adir}/hero.webp', 1600)
    else:
        gidx += 1
        webp(s, f'{adir}/g{gidx:02d}.webp', 1000)
for i in (1, 2):
    im = Image.open(f'{Q}/The_Perch_Floor_Plan_Level_{i}.png').convert('RGB')
    if im.width > 1400: im = im.resize((1400, int(im.height*1400/im.width)), Image.LANCZOS)
    im.save(f'{adir}/fp{i}.webp', 'WEBP', quality=90, method=6)
removed = []
for old in sorted(glob.glob(f'{adir}/g[0-9][0-9].webp')):
    if int(os.path.basename(old)[1:3]) > gidx:
        os.remove(old); removed.append(os.path.basename(old))
print(f'assets: hero(Enh_01) + {gidx}g + 2fp, removed {removed}')

p = f'{SITE}/plans/{slug}/index.html'
html = open(p).read()
ns0 = html.count('<script')
# video -> v2_wide
html = re.sub(r'<source src="[^"]*\.mp4" type="video/mp4">', f'<source src="{video}" type="video/mp4">', html, count=1)
# poster bump
html = re.sub(rf'poster="/assets/plans/{slug}/hero\.webp(\?v=\d+)?"', f'poster="/assets/plans/{slug}/hero.webp{V}"', html)
# gallery rebuild
gal = '\n'.join(f'          <img src="/assets/plans/{slug}/g{i:02d}.webp{V}" alt="{disp} — view" class="zoomable" loading="lazy">' for i in range(1, gidx+1))
cur = re.search(r'<div class="gallery">.*?</div>', html, re.S).group(0)
html = html.replace(cur, '<div class="gallery">\n' + gal + '\n        </div>', 1)
# floorplans rebuild
fp_b = fmt(sq['living_sqft_total']) + ' SF living · ' + fmt(sq['total_under_roof_sqft']) + ' SF under roof'
fp_lines = []
for i in (1, 2):
    fp_lines += ['<div class="floorplan">',
                 f'          <div class="fp-label"><span>Level {i} Floor Plan</span><b>{fp_b}</b></div>',
                 f'          <img src="/assets/plans/{slug}/fp{i}.webp{V}" alt="{disp} floor plan — Level {i}" class="zoomable" loading="lazy">',
                 '        </div>']
cur = re.search(r'<div class="floorplan">.*?</div>\n      (?=<aside class="panel">)', html, re.S).group(0)
html = html.replace(cur, '\n'.join(fp_lines) + '\n      ', 1)
# specs + feats refresh from new dp
baths = f"{pc['full_bathrooms']} Full + {pc['half_bathrooms']} Half" if pc.get('half_bathrooms') else f"{pc['full_bathrooms']} Full"
garage = f"{pc['garage_bays']}-Car · {fmt(sq['garage_enclosed_sqft'])} SF" if sq.get('garage_enclosed_sqft') else '—'
rows = [f'          <li><span class="k">Living area</span><span class="v">{fmt(sq["living_sqft_total"])} SF</span></li>',
        f'          <li><span class="k">Stories</span><span class="v">{dp["stories"]}</span></li>',
        f'          <li><span class="k">Bedrooms</span><span class="v">{pc["bedrooms"]}</span></li>',
        f'          <li><span class="k">Bathrooms</span><span class="v">{baths}</span></li>',
        f'          <li><span class="k">Garage / carport</span><span class="v">{garage}</span></li>',
        f'          <li><span class="k">Porches & decks</span><span class="v">{fmt(sq.get("porch_and_deck_sqft", 0))} SF</span></li>',
        f'          <li><span class="k">Total under roof</span><span class="v">{fmt(sq["total_under_roof_sqft"])} SF</span></li>',
        f'          <li><span class="k">Footprint</span><span class="v">{env["overall_footprint_display"]}</span></li>',
        f'          <li><span class="k">Ridge height</span><span class="v">{env["ridge_height_display"]}</span></li>',
        f'          <li><span class="v">{af["structural_system"]}</span></li>']
cur = re.search(r'<ul class="speclist">.*?</ul>', html, re.S).group(0)
html = html.replace(cur, '<ul class="speclist">\n' + '\n'.join(rows) + '\n        </ul>', 1)
pills = '\n'.join(f'          <span class="feat">{t}</span>' for t in tags[:6])
cur = re.search(r'<div class="feats">.*?</div>', html, re.S).group(0)
html = html.replace(cur, '<div class="feats">\n' + pills + '\n        </div>', 1)
html = re.sub(r'<meta name="description" content="[^"]*">',
              f'<meta name="description" content="{disp} — {dp["archetype"][:150]}">', html, count=1)
# verify
assert html.count('<script') == ns0
assert html.rstrip().endswith('</html>')
zoom = html.count('class="zoomable"')
assert zoom == gidx + 2, f'zoomables {zoom} != {gidx+2}'
assert html.count('<source src=') == 1 and 'v2_wide.mp4' in html
open(p, 'w').write(html)
print(f'PDP ok: {gidx}g+2fp={zoom} zoomables, video v2_wide')

# data json
dp['filter_style'] = 'contemporary'
json.dump(dp, open(f'{SITE}/data/{slug}.json', 'w'), indent=2)

# index card: bump hero ref + refresh arch text/specs minimal (hero + arch line)
ip = f'{SITE}/index.html'
idx = open(ip).read()
m = re.search(r'<article class="card"[^>]*>\s*<a href="plans/the_perch/".*?</article>', idx, re.S)
assert m
card = m.group(0)
card2 = re.sub(r'src="/assets/plans/the_perch/hero\.webp(\?v=\d+)?"', f'src="/assets/plans/the_perch/hero.webp{V}"', card)
arch_short = dp['archetype'][:135].rstrip(' ,') + '…'
card2 = re.sub(r'<p class="card-arch">.*?</p>', f'<p class="card-arch">{arch_short}</p>', card2, flags=re.S)
idx = idx.replace(card, card2, 1)
open(ip, 'w').write(idx)
print('index card: hero ?v=2 + arch refreshed')
# rel-card refs to the_perch hero elsewhere
changed = []
for page in glob.glob(f'{SITE}/plans/*/index.html'):
    if '/the_perch/' in page: continue
    h = open(page).read()
    h2 = re.sub(r'src="/assets/plans/the_perch/hero\.webp(\?v=\d+)?"', f'src="/assets/plans/the_perch/hero.webp{V}"', h)
    if h2 != h:
        open(page, 'w').write(h2); changed.append(page.split('/')[-2])
print('rel-card bumps:', changed)
print('PERCH REDO DONE')
