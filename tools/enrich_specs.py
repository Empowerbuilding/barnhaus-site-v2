#!/usr/bin/env python3
"""
enrich_specs.py — fix thin spec panels (Mitch 12/2: "some listings don't have that summary").
Tier A (rich data JSON): rebuild tiles/rows/structnote from barnhaus.catalog_shopify_data.v1.
Tier B (old store plans): pull the real description paragraph from the live Shopify listing
body -> 'About This Plan' note; stub "Steel Frame · Barnhaus design" dies.
"""
import json, os, re, sys, html as H, importlib.util

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("pub", os.path.join(REPO, "tools/publish_plans_to_shopify.py"))
pub = importlib.util.module_from_spec(spec); spec.loader.exec_module(pub)

TIER_A = ["titan", "bastion", "york_creek", "the_retreat"]
TIER_B = ["apex", "bungalow", "cloud_gate", "cove_branch", "farm_modern", "generation",
          "manhattan", "medina_shores", "mountain_breeze", "nueces", "orlando", "rhone_river",
          "serenity", "spring_mountain", "texas_peach", "timber_trails", "villa", "whiskey"]


def data_for(slug):
    for fn in (f"data/{slug}.json", f"data/the_{slug}.json"):
        p = os.path.join(REPO, fn)
        if os.path.exists(p):
            return json.load(open(p))
    return None


def fmt(n):
    return f"{int(n):,}"


def region(html):
    i = html.find("<h4>Plan Specifications</h4>")
    j = html.find('<div class="bx-label spec-label">Signature Features</div>')
    if i < 0 or j < 0:
        return None, None
    return i + len("<h4>Plan Specifications</h4>"), j


def existing_rows(seg):
    return re.findall(r'<li><span class="k">(.*?)</span><span class="v">(.*?)</span></li>', seg)


def build_a(slug, d, seg):
    sq = d.get("sqft_breakdown", {})
    pc = d.get("program_counts", {})
    env = d.get("envelope_dimensions", {})
    ss = (d.get("architectural_features") or {}).get("structural_system", "")
    old = dict(existing_rows(seg))
    tiles = []
    if sq.get("living_sqft_total"):
        tiles.append((fmt(sq["living_sqft_total"]), "SF Living"))
    if pc.get("bedrooms"):
        tiles.append((str(pc["bedrooms"]), "Beds"))
    baths = pc.get("bathrooms_display") or ""
    if len(baths) > 22:
        f, h = pc.get("full_bathrooms"), pc.get("half_bathrooms")
        baths = (f"{f} Full + {h} Half" if f and h else str(f or "")) or baths.split()[0]
    if baths:
        tiles.append((baths, "Baths"))
    roof = sq.get("total_under_roof_sqft")
    if roof:
        tiles.append((fmt(roof), "SF Under Roof"))
    rows = []
    if d.get("stories"):
        rows.append(("Stories", str(d["stories"])))
    # garage/shop: prefer existing hand-curated row
    gkeys = [k for k in old if re.search(r"garage|carport|shop", k, re.I)]
    if gkeys:
        rows.append((gkeys[0], old[gkeys[0]]))
    elif sq.get("garage_enclosed_sqft"):
        rows.append(("Garage", f"{fmt(sq['garage_enclosed_sqft'])} SF enclosed"))
    porch = sq.get("porch_and_deck_sqft") or sq.get("porch_and_portecochere_sqft")
    if porch:
        rows.append(("Porches & decks", f"{fmt(porch)} SF"))
    if env.get("overall_footprint_display"):
        rows.append(("Footprint", env["overall_footprint_display"]))
    if env.get("ridge_height_display"):
        rows.append(("Ridge height", env["ridge_height_display"]))
    if "Delivery" in old:
        rows.append(("Delivery", old["Delivery"]))
    return tiles, rows, ("Structure", ss)


def shopify_body(d):
    handle = d.get("shopify_handle") or d.get("handle")
    tok = shopify_body.tok
    if handle:
        r = pub.api(tok, f"products.json?handle={handle}&limit=1&fields=id,body_html")
        prods = r.get("products", [])
        if prods:
            return prods[0]["body_html"]
    # fallback: resolve via first variant id
    v = (d.get("variants") or [{}])[0].get("vid")
    if v:
        r = pub.api(tok, f"variants/{v}.json")
        pid = (r.get("variant") or {}).get("product_id")
        if pid:
            r = pub.api(tok, f"products/{pid}.json?fields=body_html")
            return (r.get("product") or {}).get("body_html")
    return None


def description_from(body):
    if not body:
        return None
    paras = re.findall(r"<p[^>]*>(.*?)</p>", body, re.S)
    for p in paras:
        txt = H.unescape(re.sub(r"<[^>]+>", " ", p))
        txt = re.sub(r"\s+", " ", txt).strip()
        low = txt.lower()
        if len(txt) < 110 or low.startswith(("instant download", "option", "best for", "what you get",
                                             "protection", "license", "builder", "engineering", "refunds",
                                             "customizations", "have questions", "select your")):
            continue
        if "sq ft" in low and "|" in txt and len(txt) < 160:
            continue  # the spec strapline
        return txt
    return None


def rebuild(slug, tiles, rows, note):
    out = []
    if len(tiles) >= 3:
        out.append('\n        <div class="statgrid">')
        for val, label in tiles:
            sm = ' class="sm"' if len(val) > 8 else ""
            out.append(f'          <div class="stat"><b{sm}>{val}</b><span>{label}</span></div>')
        out.append("        </div>")
    if rows:
        out.append('        <ul class="specrows">')
        for k, v in rows:
            out.append(f'          <li><span class="k">{k}</span><span class="v">{v}</span></li>')
        out.append("        </ul>")
    if note and note[1]:
        out.append(f'        <div class="bx-label spec-label">{note[0]}</div>')
        out.append(f'        <p class="structnote">{note[1]}</p>')
    out.append("        ")
    return "\n".join(out)


def main():
    only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
    shopify_body.tok = pub.get_token(type("A", (), {"creds": None})())
    for slug in TIER_A + TIER_B:
        if only and slug not in only:
            continue
        p = os.path.join(REPO, "plans", slug, "index.html")
        html = open(p).read()
        i, j = region(html)
        if i is None:
            print(f"SKIP {slug}: no region")
            continue
        seg = html[i:j]
        d = data_for(slug) or {}
        if slug in TIER_A:
            tiles, rows, note = build_a(slug, d, seg)
        else:
            # keep existing tiles+rows, swap note for the Shopify description
            tiles = [(m[1], m[2]) for m in re.findall(r'<div class="stat"><b( class="sm")?>(.*?)</b><span>(.*?)</span>', seg.replace('<b class="sm">', '<b class="sm">'))]
            tiles = re.findall(r'<div class="stat"><b[^>]*>(.*?)</b><span>(.*?)</span>', seg)
            rows = existing_rows(seg)
            desc = description_from(shopify_body(d))
            if not desc:
                print(f"SKIP {slug}: no description found")
                continue
            if "steel" not in desc.lower():
                desc += " Framed with structural steel."
            note = ("About This Plan", desc)
        zoom = html.count('class="zoomable')
        feats = html.count('<span class="feat"')
        new = html[:i] + rebuild(slug, tiles, rows, note) + html[j:]
        assert new.count('class="zoomable') == zoom, f"{slug} zoomables"
        assert new.count('<span class="feat"') == feats, f"{slug} feats"
        assert new.count('class="buybox2"') == 1, f"{slug} buybox"
        assert new.count("structnote") == 1, f"{slug} note count"
        open(p, "w").write(new)
        print(f"OK {slug}: tiles={len(tiles)} rows={len(rows)} note={note[0]} ({len(note[1])} ch)")


if __name__ == "__main__":
    main()
