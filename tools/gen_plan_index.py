#!/usr/bin/env python3
"""Generate data/plan-index.json — maps every handle form a visitor might pass
(slug, Shopify handle from the PDP, dp shopify_handle) -> catalog slug.
Consumed by the Mod Concierge (server/plans.js) to resolve plan knowledge.

Run from repo root: python3 tools/gen_plan_index.py
"""
import json, os, re

idx = {}
for s in sorted(os.listdir('plans')):
    f = f'plans/{s}/index.html'
    if not os.path.exists(f):
        continue
    html = open(f).read()
    idx[s] = s  # identity: slug form
    m = re.search(r"var PRODUCT_HANDLE = '([^']*)'", html)
    if m and m.group(1):
        idx[m.group(1)] = s  # whatever the PDP actually passes
    dp_path = f'data/{s}.json'
    if os.path.exists(dp_path):
        d = json.load(open(dp_path))
        if d.get('shopify_handle'):
            idx[d['shopify_handle']] = s  # dp-declared handle (may not be live in Shopify yet)

with open('data/plan-index.json', 'w') as f:
    json.dump(idx, f, indent=0, sort_keys=True)
print(f'plan-index.json: {len(idx)} handle keys -> {len(set(idx.values()))} plans')
