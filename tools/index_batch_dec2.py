#!/usr/bin/env python3
"""Part 3: index.html surgery — card removals, titan promote, 9 inserts, counts, spring_creek price."""
import json, re

SITE = '/tmp/site-v2'
p = f'{SITE}/index.html'
idx = open(p).read()
orig_scripts = idx.count('<script')

def extract_card(html, slug):
    a = html.find(f'aria-label="View ')
    m = re.search(r'<article class="card"[^>]*>\s*<a href="plans/' + slug + '/"', html)
    assert m, f'card {slug} not found'
    start = m.start()
    end = html.find('</article>', start) + len('</article>')
    # include trailing newline
    while html[end] == '\n': end += 1
    return html[start:end], start, end

# 1. remove old store cards for upgraded plans + titan (will re-insert titan new position)
removed = {}
for slug in ['evergreen', 'pedernales', 'vatican', 'titan']:
    block, s, e = extract_card(idx, slug)
    removed[slug] = block
    idx = idx[:s] + idx[e:]
    print(f'removed card: {slug} ({len(block)}b)')

# sanity: old titan card had hero ?v=3 after bump
assert 'titan/hero.webp?v=3' in removed['titan']

# 2. re-insert titan card right after apex card
_, a_s, a_e = extract_card(idx, 'apex')
idx = idx[:a_e] + removed['titan'] + idx[a_e:]
print('titan promoted to slot #2 (after apex)')

# 3. insert 9 new cards right after titan (PLANS order = newest first)
cards = json.load(open('/tmp/batch_cards.json'))
_, t_s, t_e = extract_card(idx, 'titan')
ins = ''.join(c['card'] for c in cards)
idx = idx[:t_e] + ins + idx[t_e:]
print(f'inserted {len(cards)} new cards after titan')

# 4. spring_creek card -> honest single-variant price
block, s, e = extract_card(idx, 'spring_creek')
new_block = block.replace(
    '<div class="price-main"><b>$99</b><span>Study Set · instant download</span></div>\n            <div class="price-alt"><span><b>$2,200</b> · Full Set</span><span><b>from $500</b> · Modify</span></div>',
    '<div class="price-main"><b>$1,600</b><span>Construction Set · instant download</span></div><div class="price-alt"><span><b>from $500</b> · Modify</span></div>')
assert new_block != block, 'spring_creek price row not matched'
idx = idx[:s] + new_block + idx[e:]
print('spring_creek card price fixed -> $1,600 single')

# 5. counts
reps = [
    ('45 plans live — 23 flagship tours + 22 store classics',
     '51 plans live — 32 flagship tours + 19 store classics'),
    ('Showing 45 of 45 plans · 23 flagship tours + 22 store classics',
     'Showing 51 of 51 plans · 32 flagship tours + 19 store classics'),
    ("' · 23 flagship tours + 22 store classics'",
     "' · 32 flagship tours + 19 store classics'"),
]
for old, new in reps:
    assert old in idx, f'count string missing: {old[:40]}'
    idx = idx.replace(old, new)
print('counts -> 51 / 32 tours / 19 store')

# structural verify
assert idx.count('<script') == orig_scripts, 'script drift'
n_cards = idx.count('<article class="card"')
assert n_cards == 51, f'card count {n_cards} != 51'
assert idx.rstrip().endswith('</html>')
# unique hrefs
hrefs = re.findall(r'<a href="plans/([a-z_]+)/" class="card-img"', idx)
assert len(hrefs) == 51 and len(set(hrefs)) == 51, f'href dup: {len(hrefs)} vs {len(set(hrefs))}'
print('order head:', hrefs[:14])
open(p, 'w').write(idx)
print('INDEX DONE — 51 cards')
