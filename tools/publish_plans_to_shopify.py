#!/usr/bin/env python3
"""
publish_plans_to_shopify.py — create Shopify products for catalog tour plans.

Pricing (Mitch, 12/2/26): $99 study set / $2,200 construction set. Full pricing
review later. Matches existing 2-variant products (e.g. The Titan).

- Idempotent: checks handle existence first; existing products only get
  variant IDs written back, never re-created.
- Writes shopify_handle + variants[{title,price,vid}] back into data/<slug>.json
  (tour convention, cf. york_creek).
- Adds products to the "Floor Plans" collection (312386060345).
- Images: enhanced stills + floorplan sheets from the marketing package
  (Supabase public URLs — Shopify fetches them into its CDN).
- NEVER hardcodes the admin token: pass --creds <CREDENTIALS.md path> or
  env SHOPIFY_ADMIN_TOKEN. This repo is public — keep it that way.

Usage:
  python3 tools/publish_plans_to_shopify.py --dry-run              # all 21
  python3 tools/publish_plans_to_shopify.py --plans silverton,paradiso
  python3 tools/publish_plans_to_shopify.py --all
"""
import argparse, json, os, sys, urllib.request, urllib.error

COLLECTION_ID = 312386060345  # "Floor Plans"
VARIANT_STUDY = ("PDF Study Set (Not for Construction)", "99.00")
VARIANT_FULL = ("PDF Construction Set", "2200.00")

# slug -> data file (defaults to data/<slug>.json; overrides for odd names)
DATA_FILE = {"retreat": "the_retreat.json", "the_perch": "the_perch.json"}

# the 21 available plans with no Shopify product (audit 12/2)
ALL_PLANS = ["bedrock", "blanco_vista", "canyon_ridge", "clearwater", "copper_ridge",
             "crestview", "cypress_creek", "highland", "ironwood", "laiken", "mystique",
             "oakridge", "paradiso", "pure_pastures", "retreat", "shadow_creek",
             "silverton", "spur", "stonebridge", "the_perch", "vanaheim"]

STYLE_WORD = {"modern": "Modern", "hill_country": "Hill Country", "contemporary": "Contemporary",
              "rustic": "Rustic", "farmhouse": "Modern Farmhouse"}
VENUE_PLANS = {"blanco_vista"}  # entertainment/event venue, not a house

def get_token(args):
    if os.environ.get("SHOPIFY_ADMIN_TOKEN"):
        return os.environ["SHOPIFY_ADMIN_TOKEN"]
    for p in [args.creds, "/home/mitch/.openclaw/workspace/reference/CREDENTIALS.md"]:
        if p and os.path.exists(p):
            t = open(p).read()
            i = t.find("shpat_")
            if i > -1:
                return t[i:].split()[0].rstrip("`'\".,")
    sys.exit("No token: pass --creds or set SHOPIFY_ADMIN_TOKEN")

def api(tok, path, method="GET", data=None):
    req = urllib.request.Request(f"https://sf43pj-td.myshopify.com/admin/api/2026-04/{path}",
        method=method, data=json.dumps(data).encode() if data else None,
        headers={"X-Shopify-Access-Token": tok, "Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return {"_error": e.code, "_body": e.read().decode()[:400]}

def load_plan(slug, repo):
    fn = os.path.join(repo, "data", DATA_FILE.get(slug, f"{slug}.json"))
    d = json.load(open(fn))
    return fn, d

def hyphen(s):
    return s.replace("_", "-").replace("the-", "")

def build_handle(slug, d):
    if slug in VENUE_PLANS:
        return f"the-{hyphen(slug)}-entertainment-lodge-venue-plan"
    return f"the-{hyphen(slug)}-barndominium-plan"

def build_title(slug, d):
    name = d.get("plan_name") or d.get("name") or slug.replace("_", " ").title()
    if slug in VENUE_PLANS:
        return f"{name} | Hill Country Entertainment Lodge & Event Venue Plan"
    style = STYLE_WORD.get(d.get("filter_style", ""), "Barndominium")
    return f"{name} | {style} Barndominium Plan"

def specs_line(d):
    sq = d.get("sqft_breakdown", {})
    pc = d.get("program_counts", {})
    living = sq.get("living_sqft_total")
    garage = sq.get("garage_enclosed_sqft") or sq.get("shop_enclosed_sqft") or 0
    beds = pc.get("bedrooms")
    baths = pc.get("bathrooms_display") or f"{pc.get('full_bathrooms', '?')} Bath"
    parts = []
    if living: parts.append(f"{living:,} Sq Ft Living")
    storage = sq.get("storage_sqft")
    if storage: parts.append(f"{storage:,} Sq Ft Storage")
    if garage: parts.append(f"{garage:,} Sq Ft Garage/Shop")
    if beds: parts.append(f"{beds} Bed")
    bs = bath_short(pc)
    if bs: parts.append(bs)
    return " | ".join(parts)

def humanize_feature(k):
    return k.replace("_", " ").strip().capitalize()

def build_intro(d):
    arch = (d.get("archetype") or "").strip()
    feats = d.get("architectural_features", {})
    living = d.get("sqft_breakdown", {}).get("living_sqft_total")
    if arch and len(arch) > 60:
        # trim the runaway compound descriptions at a natural break
        for cut in [" w/", " with ", " & "]:
            if cut in arch[80:]:
                arch = arch[:arch.find(cut, 80)]
                break
        if len(arch) > 300:
            arch = arch[:300].rsplit(",", 1)[0]
        intro = arch.rstrip(" ,.") + "."
    else:
        struct = (feats.get("structural_system") or "Barnhaus steel-frame construction").strip().rstrip(".")
        fkeys = [k for k in feats.keys() if k != "structural_system"]
        fparts = ", ".join(humanize_feature(k) for k in fkeys[:4]).lower()
        sq = f"{living:,} sq ft of living space" if living else "an efficient layout"
        intro = f"{struct}. {sq} designed around {fparts}."
    return intro

def bath_short(pc):
    disp = pc.get("bathrooms_display")
    if disp:
        if isinstance(disp, (int, float)) or str(disp).strip().isdigit():
            return f"{disp} Bath"
        return " ".join(str(disp).split()[:4])
    fb, hb = pc.get("full_bathrooms"), pc.get("half_bathrooms")
    if fb is not None and hb:
        return f"{fb} Full + {hb} Half Bath"
    if fb is not None:
        return f"{fb} Bath"
    return ""

def build_body(slug, d, video_url):
    name = d.get("plan_name") or "This plan"
    specs = specs_line(d)
    intro = build_intro(d)
    vtag = ""
    if video_url:
        vtag = (f'<p><video controls playsinline preload="metadata" '
                f'style="width:100%;aspect-ratio:16/9;border-radius:8px;">'
                f'<source src="{video_url}" type="video/mp4"></video></p>')
    sq = d.get("sqft_breakdown", {})
    pc = d.get("program_counts", {})
    pc_baths = bath_short(pc) or "—"
    tags = d.get("shopify_tags", [])
    feat_line = ", ".join(tags[:6]) + "." if tags else ""
    storage_line = f"<li><b>Storage:</b> {sq['storage_sqft']:,} Sq. Ft.</li>\n" if sq.get("storage_sqft") else ""
    key_specs = f"""<p><b>Key Specifications:</b></p>
<ul>
<li><b>Living Area:</b> {sq.get('living_sqft_total', '?'):,} Sq. Ft.</li>
{storage_line}<li><b>Garage/Shop:</b> {sq.get('garage_enclosed_sqft', 0):,} Sq. Ft.</li>
<li><b>Porches &amp; Decks:</b> {sq.get('porch_and_deck_sqft', 0):,} Sq. Ft.</li>
<li><b>Total Under Roof:</b> {sq.get('total_under_roof_sqft', sq.get('total_enclosed_sqft', '?')):,} Sq. Ft.</li>
<li><b>Bedrooms:</b> {pc.get('bedrooms', '?')}</li>
<li><b>Bathrooms:</b> {pc_baths}</li>
{f"<li><b>Signature Features:</b> {feat_line}</li>" if feat_line else ""}
</ul>"""
    return f"""<p><strong>Instant Download — Start getting builder quotes today.</strong></p>
<p><b>{name}.</b> <i>{specs}</i></p>
<p>{intro}</p>
<h3><b>SELECT YOUR PLAN PACKAGE:</b></h3>
<p><b>OPTION 1: THE PLANNING STUDY SET ($99)</b> <i>Best for: Visualizing the home, checking land feasibility, and preliminary HOA approval.</i></p>
<ul>
<li><b>What You Get:</b> Dimensioned Floor Plans (Room Sizes), 4 Exterior Elevation Views (Heights), and 3D Dollhouse Visualization sheets.</li>
<li><b>Protection:</b> Stamped “Not For Construction.” Does not include technical data for permitting.</li>
<li><b>BUILDER'S BONUS:</b> Includes a <b>$100 Credit Voucher</b> valid toward the full Construction Set.</li>
</ul>
<p><b>OPTION 2: THE COMPLETE CONSTRUCTION SET ($2,200)</b> <i>Best for: Builders ready to break ground, pull permits, and hire trades.</i></p>
<ul>
<li><b>What You Get:</b> The full architectural license and comprehensive technical blueprint set.</li>
<li><b>License:</b> Includes a license to construct ONE structure.</li>
</ul>
<p><b>Build It Your Way (Dual-System Ready):</b></p>
<p>The {name} is designed as a <b>universal architectural system</b>. The included foundation plan provides a structural grid layout that can be adapted by your local engineer for red iron steel, light gauge steel (LGS), or post-frame/stick construction.</p>
{key_specs}
<p><b>Important Notes:</b></p>
<ul>
<li><b>Engineering:</b> This is an architectural plan set. It does <b>not</b> include an engineer’s stamp. You must have the foundation and frame engineered locally to meet your specific soil conditions and county building codes.</li>
<li><b>Refunds:</b> Due to the digital nature of this product, all sales are final.</li>
</ul>
{vtag}"""

def build_images(d):
    ma = d.get("media_assets", {})
    urls = []
    shots = ma.get("enhanced_standalone_money_shots") or []
    if isinstance(shots, list):
        urls.extend([u for u in shots[:8] if isinstance(u, str)])
    for fp in (ma.get("floorplans") or [])[:2]:
        if isinstance(fp, dict) and fp.get("url"):
            urls.append(fp["url"])
    return [{"src": u} for u in urls]

def build_tags(d):
    base = [t for t in (d.get("shopify_tags") or [])][:12]
    extra = [d.get("filter_style", ""), "barndominium", "house plan", "steel framed"]
    seen, out = set(), []
    for t in base + extra:
        t = (t or "").strip()
        if t and t.lower() not in seen:
            seen.add(t.lower()); out.append(t)
    return ", ".join(out[:18])

def vid_of(variant):
    return str(variant["id"])

def write_back(fn, d, handle, variants):
    d["shopify_handle"] = handle
    d["variants"] = [
        {"title": v["title"], "price": v["price"], "vid": vid_of(v)} for v in variants
    ]
    json.dump(d, open(fn, "w"), indent=2, ensure_ascii=False)
    open(fn, "a").write("\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plans", help="comma-separated slugs")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--creds", default=None)
    ap.add_argument("--repo", default=".")
    args = ap.parse_args()
    slugs = (args.plans.split(",") if args.plans else ALL_PLANS) if (args.plans or args.all or not args.plans) else ALL_PLANS
    tok = get_token(args)
    results = []
    for slug in slugs:
        slug = slug.strip()
        fn, d = load_plan(slug, args.repo)
        handle = build_handle(slug, d)
        title = build_title(slug, d)
        # idempotency check
        existing = api(tok, f"products.json?handle={handle}&limit=1").get("products", [])
        if existing:
            p = existing[0]
            vids = sorted(p["variants"], key=lambda v: float(v["price"]))
            if not args.dry_run:
                write_back(fn, d, handle, vids)
            results.append((slug, "EXISTS", handle, [vid_of(v) for v in vids]))
            print(f"[exists] {slug} -> {handle} ({len(vids)} variants) — write-back done")
            continue
        video = (d.get("media_assets", {}) or {}).get("walkthrough_video_v1_wide_mp4") or \
                (d.get("media_assets", {}) or {}).get("walkthrough_video_v2_wide_mp4")
        payload = {
            "product": {
                "title": title,
                "body_html": build_body(slug, d, video),
                "vendor": "Barnhaus Steel Designs",
                "product_type": "House Plan",
                "tags": build_tags(d),
                "handle": handle,
                "status": "active",
                "images": build_images(d),
                "variants": [
                    {"option1": VARIANT_STUDY[0], "price": VARIANT_STUDY[1], "requires_shipping": False},
                    {"option1": VARIANT_FULL[0], "price": VARIANT_FULL[1], "requires_shipping": False},
                ],
            }
        }
        if args.dry_run:
            n_img = len(payload["product"]["images"])
            print(f"[dry] {slug}: would create '{title}' handle={handle} imgs={n_img} tags={len(build_tags(d))}")
            results.append((slug, "DRY", handle, []))
            continue
        r = api(tok, "products.json", "POST", payload)
        if "_error" in r:
            print(f"[FAIL] {slug}: {r['_error']} {r['_body'][:200]}")
            results.append((slug, "FAIL", handle, []))
            continue
        p = r.get("product", {})
        vids = sorted(p.get("variants", []), key=lambda v: float(v["price"]))
        write_back(fn, d, handle, vids)
        r = api(tok, "collects.json", "POST", {"collect": {"product_id": p["id"], "collection_id": COLLECTION_ID}})
        col_ok = "_error" not in r
        print(f"[created] {slug} -> {handle} id={p.get('id')} imgs={len(p.get('images', []))} vids={[vid_of(v) for v in vids]} collect={'ok' if col_ok else r.get('_body', '')[:80]}")
        results.append((slug, "CREATED", handle, [vid_of(v) for v in vids]))
    print("\nSUMMARY:", {s: n for s, n in
        [(st, sum(1 for r in results if r[1] == st)) for st in ["CREATED", "EXISTS", "DRY", "FAIL"]]})

if __name__ == "__main__":
    main()
