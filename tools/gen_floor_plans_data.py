#!/usr/bin/env python3
"""Regenerate assets/floor-plans-data.js from dp JSONs (Revit truth).

- Adds a slug-keyed entry for EVERY catalog plan (PDPs set BH_CALC_PLAN.key = slug
  for tour/batch pages; older store pages use the Shopify handle key — those keys
  are preserved verbatim so the prod store pages keep working unchanged).
- Numbers for plans with dp sqft_breakdown come from the dp JSON; store plans
  without dp sqft data keep their existing (verified) entries.
- Kills the silent 2000/200/800/3/2 default autofill fallback for new plans.
Run from repo root: python3 tools/gen_floor_plans_data.py
"""
import json, os, re, sys

FP_PATH = 'assets/floor-plans-data.js'
# Old file version to compare against (for the change report)
old = open(FP_PATH).read()

def parse_baths(s):
    if s is None: return None
    t = str(s)
    m = re.search(r'(\d+)\s*Full\s*\+\s*(\d+)\s*Half', t)
    if m: return int(m.group(1)) + int(m.group(2)) * 0.5
    m = re.search(r'(\d+(?:\.\d+)?)', t)
    return float(m.group(1)) if m else None

def dp_entry(d):
    sb = d.get('sqft_breakdown') or {}
    pc = d.get('program_counts') or {}
    living = sb.get('living_sqft_total')
    if living is None: return None
    patio = sb.get('porch_and_deck_sqft')
    if patio is None: patio = sb.get('porch_and_portecochere_sqft') or 0
    garage = sb.get('garage_enclosed_sqft') or 0
    beds = pc.get('bedrooms')
    baths = parse_baths(pc.get('bathrooms_display') if pc.get('bathrooms_display') else pc.get('full_bathrooms'))
    return {'beds': beds, 'baths': baths, 'area': living, 'patio': patio, 'garage': garage, 'garageType': None}

# ---- collect existing entries (preserve store/handle keys verbatim) ----
entries = {}
order = []
for m in re.finditer(r'"([^"]+)":\{([^}]*)\}', old):
    key, body = m.group(1), m.group(2)
    fields = {}
    for fm in re.finditer(r'(beds|baths|area|patio|garage|garageType):([^,]+)', body):
        k, v = fm.group(1), fm.group(2).strip()
        if v.startswith('"'): fields[k] = v.strip('"')
        elif v == 'null': fields[k] = None
        else: fields[k] = float(v) if '.' in v else int(v)
    entries[key] = fields
    order.append(key)

# ---- PDP handle map (slug -> PRODUCT_HANDLE) + BH_CALC_PLAN keys ----
handle_map, calc_keys = {}, {}
for s in sorted(os.listdir('plans')):
    f = f'plans/{s}/index.html'
    if not os.path.exists(f): continue
    html = open(f).read()
    m = re.search(r"var PRODUCT_HANDLE = '([^']*)'", html)
    if m: handle_map[s] = m.group(1)
    m = re.search(r'BH_CALC_PLAN = \{key: "([^"]*)"', html)
    if m: calc_keys[s] = m.group(1)

# ---- build slug entries from dp ----
added, updated_note = [], []
for s in sorted(os.listdir('plans')):
    dp_path = f'data/{s}.json'
    if not os.path.exists(dp_path): continue
    d = json.load(open(dp_path))
    e = dp_entry(d)
    if e is None: continue  # store schema without sqft_breakdown — keep existing
    if s in entries:
        # keep old garageType label when the new entry has none
        if e['garageType'] is None and entries[s].get('garageType'):
            e['garageType'] = entries[s]['garageType']
        entries[s] = e
        updated_note.append(s)
    else:
        entries[s] = e
        order.append(s)
        added.append(s)
    # also make sure the key the PDP actually uses resolves (alias)
    ck = calc_keys.get(s)
    if ck and ck not in entries:
        entries[ck] = e
        order.append(ck)

# ---- serialize ----
def jsval(v):
    if v is None: return 'null'
    if isinstance(v, str): return json.dumps(v)
    if isinstance(v, float) and v.is_integer(): v = int(v)
    return json.dumps(v)

parts = []
for k in order:
    e = entries[k]
    parts.append('"%s":{%s}' % (k, ','.join(
        '%s:%s' % (f, jsval(e.get(f))) for f in ['beds','baths','area','patio','garage','garageType'] if e.get(f) is not None or f == 'garageType' and e.get(f) is not None)))
out = 'const FLOOR_PLANS_DATA={%s};\n' % ','.join(parts)

# sanity: the file must parse (unquoted keys are NOT valid JSON — validate via node)
open(FP_PATH, 'w').write(out)
print(f"entries total: {len(order)} | new slug entries: {len(added)} ({', '.join(added)})")
print(f"regenerated from dp: {len(updated_note)}")
