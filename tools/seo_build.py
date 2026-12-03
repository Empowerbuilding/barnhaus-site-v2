#!/usr/bin/env python3
"""
tools/seo_build.py — SEO + AI-search optimization layer for the Barnhaus dev plan catalog.

Generates (insertion-only, never rewrites existing markup):
  1. Per-PDP head enrichment (54 pages): canonical, OpenGraph, Twitter card,
     Product JSON-LD (+ AggregateOffer when the page has buy buttons),
     BreadcrumbList JSON-LD.
  2. index.html: canonical + OG + CollectionPage/ItemList JSON-LD (54 plans).
  3. project-planner/index.html: canonical + OG + WebApplication JSON-LD.
  4. robots.txt, sitemap.xml, llms.txt
  5. .well-known/ai-catalog.json + .well-known/ard.json (main-site schema).

Everything is done with plain string find/slice operations (NO regex) to avoid
the historical quote-eating regex bug. After every write, structural checks run:
quote balance, single title/canonical/</head>, JSON-LD parse, insertion-only
byte-diff, video/source/poster tag counts unchanged, noindex meta untouched.

Run:  python3 tools/seo_build.py          (from repo root)
"""
import json
import html as htmlmod
import os
import sys

BASE = "https://dev.barnhaussteelbuilders.com"
TODAY = "2026-12-02"
UPDATED_AT = "2026-12-02T05:00:00Z"
BRAND = "Barnhaus Steel Builders"

# Plans without store buy buttons -> Product schema carries no offers.
NO_OFFER_SLUGS = {"boulder_creek", "briarwood", "live_oak", "saddleback"}

START_MARK = "<!-- BH-SEO-START (auto-inserted by tools/seo_build.py; do not hand-edit) -->"
END_MARK = "<!-- BH-SEO-END -->"

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

failures = []


def fail(msg):
    failures.append(msg)
    print("  !! FAIL: " + msg)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def between(t, start, end, from_pos=0):
    """Plain-string extraction: text between first `start` after from_pos and the
    next `end`. Raises if missing — no silent defaults."""
    i = t.find(start, from_pos)
    if i < 0:
        raise ValueError("start marker not found: %r" % start[:60])
    i += len(start)
    j = t.find(end, i)
    if j < 0:
        raise ValueError("end marker not found after %r" % start[:60])
    return t[i:j], i, j


def esc_attr(s):
    """Escape plain text for a double-quoted HTML attribute."""
    return (s.replace("&", "&amp;").replace('"', "&quot;")
             .replace("<", "&lt;").replace(">", "&gt;"))


def plain(s):
    """HTML-unescape extracted markup text for JSON output."""
    return htmlmod.unescape(s)


def tag_inner(seg, tag, from_pos=0):
    """Text inside the next <tag ...>...</tag> in seg (attributes allowed)."""
    start = "<" + tag
    i = seg.find(start, from_pos)
    while i >= 0:
        nxt = seg[i + len(start):i + len(start) + 1]
        if nxt in ("", ">", " ", "\n", "\t"):
            break
        i = seg.find(start, i + 1)
    if i < 0:
        raise ValueError("tag not found: " + tag)
    j = seg.find(">", i)
    k = seg.find("</" + tag + ">", j)
    if j < 0 or k < 0:
        raise ValueError("tag not closed: " + tag)
    return seg[j + 1:k]


def parse_price(s):
    """'$1,600 <b...' -> 1600  (skip $, keep digits + commas)."""
    s = s.lstrip("$ ")
    out = []
    for ch in s:
        if ch.isdigit():
            out.append(ch)
        elif ch == ",":
            continue
        else:
            break
    if not out:
        raise ValueError("no digits in price text %r" % s[:30])
    return int("".join(out))


def money(n):
    return "${:,}".format(n)


# ----------------------------------------------------------------------------
# 1. Parse the catalog grid in index.html (card order = canonical order)
# ----------------------------------------------------------------------------
def parse_catalog():
    t = read(os.path.join(REPO, "index.html"))
    plans = []
    pos = 0
    while True:
        i = t.find('<article class="card', pos)
        if i < 0 or t[i + len('<article class="card')] not in ('"', ' '):
            if i < 0:
                break
        j = t.find("</article>", i)
        if j < 0:
            raise ValueError("unterminated card")
        card = t[i:j]
        # slug from the card-img anchor href
        href, _, _ = between(card, 'href="plans/', '"')
        slug = href[:-1] if href.endswith("/") else href
        # display name from the h3 anchor
        name, _, _ = between(card, "<h3><a href=\"plans/%s/\">" % slug, "</a></h3>")
        # filter style group
        ds, _, _ = between(card, 'data-style="', '"')
        # style tag + one-line arch text
        style_tag, _, _ = between(card, '<span class="style-tag">', "</span>")
        arch, _, _ = between(card, '<p class="card-arch">', "</p>")
        plans.append({
            "slug": slug, "name": plain(name), "group": ds,
            "style_tag": plain(style_tag), "arch": plain(arch),
        })
        pos = j
    if len(plans) != 54:
        raise ValueError("expected 54 catalog cards, found %d" % len(plans))
    slugs = [p["slug"] for p in plans]
    if len(set(slugs)) != 54:
        raise ValueError("duplicate slugs in catalog grid")
    return plans


# ----------------------------------------------------------------------------
# 2. Parse each PDP
# ----------------------------------------------------------------------------
def parse_pdp(slug):
    path = os.path.join(REPO, "plans", slug, "index.html")
    t = read(path)
    if t.count("<title>") != 1 or t.count("</title>") != 1:
        raise ValueError("%s: title count != 1" % slug)
    title, _, _ = between(t, "<title>", "</title>")
    desc_raw, _, _ = between(t, '<meta name="description" content="', '">')
    # hero image (poster of the walkthrough video)
    poster_raw, _, _ = between(t, 'poster="', '"')
    # own plan code from the detail head; BH- code only if present
    code, _, _ = between(t, '<span class="code">', "</span>")
    code = code.strip()
    sku = None
    if code.startswith("BH-"):
        sku = code.split(" \u00b7")[0].strip()
    # buy ladder: every buyrow anchor is followed by a <div class="p">$N ...</div>
    tiers = []
    pos = 0
    while True:
        i = t.find('class="buyrow"', pos)
        if i < 0:
            break
        seg = t[i:i + 2000]
        label, _, _ = between(seg, '<div class="t">', "<")
        pdiv_start = seg.find('<div class="p">')
        if pdiv_start < 0:
            raise ValueError("%s: buyrow without price div" % slug)
        price_txt, _, _ = between(seg, '<div class="p">', "</div>")
        tiers.append((plain(label), parse_price(price_txt)))
        pos = i + len('class="buyrow"')
    if len(tiers) != t.count('class="buyrow"'):
        raise ValueError("%s: tier parse mismatch" % slug)
    if (slug in NO_OFFER_SLUGS) != (len(tiers) == 0):
        raise ValueError("%s: NO_OFFER_SLUGS mismatch with buy buttons" % slug)
    # statgrid: SF Living / Beds / Baths (nested stat divs -> slice runs to specrows)
    stats = []
    g_start = t.find('<div class="statgrid">')
    if g_start >= 0:
        g_end = t.find('<ul class="specrows">', g_start)
        if g_end < 0:
            g_end = g_start + 1200
        grid = t[g_start:g_end]
        pos = 0
        while True:
            i = grid.find('<div class="stat">', pos)
            if i < 0:
                break
            val = tag_inner(grid[i:], "b")
            label = tag_inner(grid[i:], "span")
            stats.append((plain(val), plain(label)))
            pos = i + len('<div class="stat">')
    # first non-Delivery spec row (shop / garage / stories ...)
    spec = None
    pos = t.find('<ul class="specrows">')
    if pos >= 0:
        seg = t[pos:]
        pos = 0
        while True:
            i = seg.find('<li><span class="k">', pos)
            if i < 0:
                break
            k, _, _ = between(seg[i:], '<span class="k">', "</span>")
            v, _, _ = between(seg[i:], '<span class="v">', "</span>")
            if plain(k).lower() != "delivery":
                spec = (plain(k), plain(v))
                break
            pos = i + 10
    return {
        "path": path, "text": t, "title": plain(title), "title_raw": title,
        "name": plain(title).replace(" | " + BRAND, "").strip(),
        "desc_raw": desc_raw, "desc": plain(desc_raw),
        "poster_raw": poster_raw, "image": BASE + poster_raw,
        "sku": sku or slug, "tiers": tiers, "stats": stats, "spec": spec,
        "url": "%s/plans/%s/" % (BASE, slug), "slug": slug,
    }


# ----------------------------------------------------------------------------
# 3. PDP head block
# ----------------------------------------------------------------------------
def pdp_head_block(p):
    title_attr = p["title_raw"]      # already attribute-safe source text
    desc_attr = p["desc_raw"]        # already attribute-safe source text
    has_offers = bool(p["tiers"])
    lines = [START_MARK]
    lines.append('<link rel="canonical" href="%s">' % p["url"])
    lines.append('<meta property="og:title" content="%s">' % esc_attr(title_attr))
    lines.append('<meta property="og:description" content="%s">' % esc_attr(desc_attr))
    lines.append('<meta property="og:image" content="%s">' % esc_attr(p["image"]))
    lines.append('<meta property="og:url" content="%s">' % p["url"])
    lines.append('<meta property="og:type" content="product">')
    lines.append('<meta property="og:site_name" content="%s">' % BRAND)
    lines.append('<meta name="twitter:card" content="summary_large_image">')
    lines.append('<meta name="twitter:title" content="%s">' % esc_attr(title_attr))
    lines.append('<meta name="twitter:description" content="%s">' % esc_attr(desc_attr))
    lines.append('<meta name="twitter:image" content="%s">' % esc_attr(p["image"]))

    product = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": p["name"],
        "description": p["desc"],
        "image": [p["image"]],
        "sku": p["sku"],
        "brand": {"@type": "Brand", "name": BRAND},
        "url": p["url"],
    }
    if has_offers:
        prices = [pr for _, pr in p["tiers"]]
        product["offers"] = {
            "@type": "AggregateOffer",
            "url": p["url"],
            "priceCurrency": "USD",
            "lowPrice": min(prices),
            "highPrice": max(prices),
            "offerCount": len(prices),
            "availability": "https://schema.org/InStock",
        }
    breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Plan Catalog", "item": BASE + "/"},
            {"@type": "ListItem", "position": 3, "name": p["name"], "item": p["url"]},
        ],
    }
    lines.append('<script type="application/ld+json">')
    lines.append(json.dumps(product, indent=2, ensure_ascii=False))
    lines.append("</script>")
    lines.append('<script type="application/ld+json">')
    lines.append(json.dumps(breadcrumb, indent=2, ensure_ascii=False))
    lines.append("</script>")
    lines.append(END_MARK)
    return "\n".join(lines) + "\n"


def insert_block(path, orig, block):
    """Insertion-only edit before </head>; returns new text."""
    if orig.count("</head>") != 1:
        raise ValueError("%s: </head> count != 1" % path)
    if START_MARK in orig:
        raise ValueError("%s: already enriched" % path)
    i = orig.find("</head>")
    new = orig[:i] + block + orig[i:]
    # byte-diff sanity: removing the block must reproduce the original exactly
    if new.replace(block, "", 1) != orig:
        raise ValueError("%s: insertion-only check failed" % path)
    return new


# ----------------------------------------------------------------------------
# 4. index.html + project-planner enrichment
# ----------------------------------------------------------------------------
def site_head_block(path, title, desc_raw, url, og_type, ld_obj, card):
    lines = [START_MARK]
    lines.append('<link rel="canonical" href="%s">' % url)
    lines.append('<meta property="og:title" content="%s">' % esc_attr(title))
    lines.append('<meta property="og:description" content="%s">' % esc_attr(desc_raw))
    lines.append('<meta property="og:image" content="%s/assets/logo.png">' % BASE)
    lines.append('<meta property="og:url" content="%s">' % url)
    lines.append('<meta property="og:type" content="%s">' % og_type)
    lines.append('<meta property="og:site_name" content="%s">' % BRAND)
    lines.append('<meta name="twitter:card" content="%s">' % card)
    lines.append('<meta name="twitter:title" content="%s">' % esc_attr(title))
    lines.append('<meta name="twitter:description" content="%s">' % esc_attr(desc_raw))
    lines.append('<meta name="twitter:image" content="%s/assets/logo.png">' % BASE)
    lines.append('<script type="application/ld+json">')
    lines.append(json.dumps(ld_obj, indent=2, ensure_ascii=False))
    lines.append("</script>")
    lines.append(END_MARK)
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------
# 5. Structural checks (run on the NEW file text after every write)
# ----------------------------------------------------------------------------
def check_file(path, new, orig, expect_ld):
    ok = True
    # insertion-only reconstruction
    i = new.find(START_MARK)
    j = new.find(END_MARK)
    if i < 0 or j < 0 or j < i:
        fail("%s: markers missing/misordered" % path); ok = False
    else:
        block = new[i:j + len(END_MARK)]
        if new.replace(block + "\n", "", 1) != orig:
            fail("%s: body changed outside head block" % path); ok = False
    # quote balance
    q_added = new.count('"') - orig.count('"')
    b = new[new.find(START_MARK):new.find(END_MARK) + len(END_MARK)]
    if q_added != b.count('"'):
        fail("%s: quote-count drift (%d added vs %d in block)" % (path, q_added, b.count('"'))); ok = False
    # structural singles
    for needle, want in [("<title>", 1), ('rel="canonical"', 1), ("</head>", 1),
                         ('property="og:url"', 1), ('name="twitter:card"', 1)]:
        if new.count(needle) != want:
            fail("%s: %r count %d != %d" % (path, needle, new.count(needle), want)); ok = False
    # JSON-LD parses
    pos, found = 0, 0
    while True:
        i = new.find('<script type="application/ld+json">', pos)
        if i < 0:
            break
        body, _, _ = between(new, '<script type="application/ld+json">', "</script>", i)
        try:
            json.loads(body)
            found += 1
        except Exception as e:
            fail("%s: JSON-LD parse error: %s" % (path, e)); ok = False
        pos = i + 40
    if found != expect_ld:
        fail("%s: JSON-LD blocks %d != %d" % (path, found, expect_ld)); ok = False
    # media tags intact
    for needle in ["<video", "<source", 'poster="', "data-yt="]:
        if new.count(needle) != orig.count(needle):
            fail("%s: %r count changed" % (path, needle)); ok = False
    # noindex meta untouched
    ni = orig.find('<meta name="robots"')
    ni_line = orig[ni:orig.find(">", ni) + 1]
    if ni_line not in new:
        fail("%s: robots meta changed" % path); ok = False
    return ok


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def main():
    print("== parsing catalog grid ==")
    catalog = parse_catalog()
    print("  54 cards OK; groups:", {g: sum(1 for p in catalog if p["group"] == g)
                                     for g in ["modern", "hill_country", "farmhouse", "rustic", "contemporary"]})

    print("== building PDP head enrichment (54 pages) ==")
    pdps = {}
    for entry in catalog:
        slug = entry["slug"]
        p = parse_pdp(slug)
        p["catalog"] = entry
        pdps[slug] = p
        block = pdp_head_block(p)
        new = insert_block(p["path"], p["text"], block)
        write(p["path"], new)
        reread = read(p["path"])
        if reread != new:
            fail("%s: re-read mismatch" % p["path"])
        check_file(p["path"], reread, p["text"], expect_ld=2)
    print("  wrote 54 PDPs (offers on %d, no-offers on %d)" %
          (54 - len(NO_OFFER_SLUGS), len(NO_OFFER_SLUGS)))

    print("== index.html ==")
    idx_path = os.path.join(REPO, "index.html")
    idx = read(idx_path)
    idx_title_raw, _, _ = between(idx, "<title>", "</title>")
    idx_desc_raw, _, _ = between(idx, '<meta name="description" content="', '">')
    collection = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": plain(idx_title_raw),
        "description": plain(idx_desc_raw),
        "url": BASE + "/",
        "isPartOf": {"@type": "WebSite", "name": BRAND, "url": BASE + "/"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": 54,
            "itemListElement": [
                {"@type": "ListItem", "position": n + 1, "name": e["name"],
                 "url": "%s/plans/%s/" % (BASE, e["slug"])}
                for n, e in enumerate(catalog)
            ],
        },
    }
    idx_block = site_head_block(idx_path, idx_title_raw, idx_desc_raw, BASE + "/",
                                "website", collection, "summary")
    new = insert_block(idx_path, idx, idx_block)
    write(idx_path, new)
    check_file(idx_path, read(idx_path), idx, expect_ld=1)
    print("  CollectionPage + ItemList(54) OK")

    print("== project-planner/index.html ==")
    pp_path = os.path.join(REPO, "project-planner", "index.html")
    pp = read(pp_path)
    pp_title_raw, _, _ = between(pp, "<title>", "</title>")
    pp_desc_raw, _, _ = between(pp, '<meta name="description" content="', '">')
    webapp = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": plain(pp_title_raw),
        "description": plain(pp_desc_raw),
        "url": BASE + "/project-planner/",
        "applicationCategory": "DesignApplication",
        "operatingSystem": "Web",
        "browserRequirements": "Requires JavaScript",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "publisher": {"@type": "Organization", "name": BRAND},
    }
    pp_block = site_head_block(pp_path, pp_title_raw, pp_desc_raw,
                               BASE + "/project-planner/", "website", webapp, "summary")
    new = insert_block(pp_path, pp, pp_block)
    write(pp_path, new)
    check_file(pp_path, read(pp_path), pp, expect_ld=1)
    print("  WebApplication OK")

    print("== robots.txt ==")
    write(os.path.join(REPO, "robots.txt"),
          "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE)

    print("== sitemap.xml ==")
    urls = [(BASE + "/", "1.0")] + \
           [("%s/plans/%s/" % (BASE, e["slug"]), "0.8") for e in catalog] + \
           [(BASE + "/project-planner/", "0.7")]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, pri in urls:
        sm.append("  <url>")
        sm.append("    <loc>%s</loc>" % u)
        sm.append("    <lastmod>%s</lastmod>" % TODAY)
        sm.append("    <priority>%s</priority>" % pri)
        sm.append("  </url>")
    sm.append("</urlset>")
    write(os.path.join(REPO, "sitemap.xml"), "\n".join(sm) + "\n")
    xml = read(os.path.join(REPO, "sitemap.xml"))
    if xml.count("<url>") != 56 or xml.count("<loc>") != 56:
        fail("sitemap: expected 56 urls, got %d" % xml.count("<url>"))
    print("  56 urls OK")

    print("== llms.txt ==")
    build_llms(catalog, pdps)

    print("== .well-known/ai-catalog.json + ard.json ==")
    build_wellknown()

    print()
    if failures:
        print("RESULT: %d FAILURES" % len(failures))
        for f in failures:
            print(" - " + f)
        sys.exit(1)
    print("RESULT: ALL CHECKS PASSED")


# ----------------------------------------------------------------------------
# llms.txt
# ----------------------------------------------------------------------------
GROUP_TITLES = {
    "modern": "Modern",
    "hill_country": "Hill Country",
    "farmhouse": "Farmhouse",
    "rustic": "Rustic",
    "contemporary": "Contemporary",
}


def price_line(p):
    if not p["tiers"]:
        return ""
    parts = ["%s %s" % (label.replace("PDF ", ""), money(pr))
             for label, pr in p["tiers"]]
    return ". " + " \u00b7 ".join(parts) + "."


def spec_phrase(p):
    sf = beds = baths = None
    for val, label in p["stats"]:
        if label == "SF Living":
            sf = val
        elif label == "Beds":
            beds = val
        elif label == "Baths":
            baths = val
    stat_bits = []
    if sf:
        stat_bits.append("%s SF living" % sf)
    if beds and baths:
        stat_bits.append("%s bed / %s bath" % (beds, baths))
    elif beds:
        stat_bits.append("%s bed" % beds)
    elif baths:
        stat_bits.append("%s bath" % baths)
    spec_bits = []
    if p["spec"]:
        k, v = p["spec"]
        if k.lower() == "stories":
            spec_bits.append(("1 story" if v == "1" else "%s stories" % v))
        else:
            spec_bits.append("%s: %s" % (k.lower(), v))
    return " \u00b7 ".join(b for b in stat_bits + spec_bits if b)


def build_llms(catalog, pdps):
    out = []
    out.append("# Barnhaus Steel Builders \u2014 Steel-Frame Plan Catalog")
    out.append("")
    out.append("> Barnhaus Steel Builders plan catalog: 54 builder-ready steel-frame home "
               "plans \u2014 barndominiums, modern farmhouses, Hill Country and contemporary "
               "designs \u2014 designed in Texas and buildable nationwide. Instant PDF "
               "delivery, study sets from $99, full construction sets, free AI style "
               "customization on every plan, a free build-cost estimator, and a free "
               "30-minute design session with the design team.")
    out.append("")
    out.append("Key facts:")
    out.append("")
    out.append("- 54 catalog plans, each with floor plans included in every PDF set")
    out.append("- Steel-frame home designs \u2014 barndominiums, modern farmhouses, Hill "
               "Country, rustic and contemporary styles")
    out.append("- Designed in Texas (Canyon Lake / Texas Hill Country); buildable "
               "anywhere in the US")
    out.append("- PDF study sets $99 (instant download) \u00b7 full PDF construction sets "
               "from $850 \u00b7 material takeoffs available on select plans")
    out.append("- Free AI customization: Style Swap restyles any plan exterior in 10+ "
               "architectural styles (free credits to start)")
    out.append("- Free instant build-cost estimator on every plan page: owner-builder and "
               "turnkey contractor totals by city and finish level")
    out.append("- Project Planner: map your site, place your home, and find the plan that "
               "fits your land")
    out.append("- Free 30-minute design session with the Barnhaus design team")
    out.append("- Plans are builder-ready; work with any qualified builder, including "
               "steel building kit erectors")
    out.append("- Contact: larry@barnhaussteelbuilders.com \u00b7 (830) 407-6296 \u00b7 "
               "Mon-Fri 8:00 AM - 6:00 PM, Sat 9:00 AM - 4:00 PM (Central)")
    out.append("- Voice line for questions and consultation booking: (830) 971-8825")
    out.append("- Plan store (checkout): https://store.barnhaussteelbuilders.com")
    out.append("")
    out.append("## Plans")
    out.append("")
    for g in ["modern", "hill_country", "farmhouse", "rustic", "contemporary"]:
        entries = [e for e in catalog if e["group"] == g]
        if not entries:
            continue
        out.append("### %s" % GROUP_TITLES[g])
        out.append("")
        for e in entries:
            p = pdps[e["slug"]]
            line = "- [%s](%s): %s" % (e["name"], p["url"], e["style_tag"])
            sp = spec_phrase(p)
            if sp:
                line += " \u2014 " + sp
            line += price_line(p)
            out.append(line)
        out.append("")
    out.append("## Tools")
    out.append("")
    out.append("- [Style Swap \u2014 AI plan customization](%s/plans/apex/): restyle any "
               "plan exterior in 10+ architectural styles (Modern, Rustic, Hill Country, "
               "Farmhouse, Coastal, Industrial and more); available on every plan page; "
               "free credits to start" % BASE)
    out.append("- [Build Cost Estimator](%s/plans/apex/): free instant per-plan build cost "
               "estimate \u2014 owner-builder vs turnkey contractor totals, finish tiers, "
               "foundation, and 35+ US cities; available on every plan page" % BASE)
    out.append("- [Project Planner](%s/project-planner/): site-map tool \u2014 map your "
               "property, place your home, and find plans that fit your land" % BASE)
    out.append("- [Free Design Session Booking]"
               "(https://crm.empowerbuilding.ai/book/30-minute-consultation): book a free "
               "30-minute session with the design team \u2014 plan fit, your land, budget "
               "and modifications")
    out.append("- [Plan Store](https://store.barnhaussteelbuilders.com): purchase study "
               "sets and construction sets; instant PDF delivery")
    out.append("")
    out.append("## Contact")
    out.append("")
    out.append("- Email: larry@barnhaussteelbuilders.com")
    out.append("- Phone: (830) 407-6296 \u00b7 Mon-Fri 8:00 AM - 6:00 PM, Sat 9:00 AM - "
               "4:00 PM (Central)")
    out.append("- Voice line: (830) 971-8825")
    out.append("- Main site: https://www.barnhaussteelbuilders.com")
    out.append("- Plan store: https://store.barnhaussteelbuilders.com")
    write(os.path.join(REPO, "llms.txt"), "\n".join(out) + "\n")
    txt = read(os.path.join(REPO, "llms.txt"))
    plans_section = txt[txt.find("## Plans"):txt.find("## Tools")]
    n = sum(1 for l in plans_section.splitlines()
            if l.startswith("- [") and "](https://dev.barnhaussteelbuilders.com/plans/" in l)
    if n != 54:
        fail("llms.txt: expected 54 plan links, found %d" % n)
    print("  54 plan lines + tools + contact OK")


# ----------------------------------------------------------------------------
# .well-known/ai-catalog.json + ard.json
# ----------------------------------------------------------------------------
def catalog_entries():
    plan_page_note = "Available on every plan page in the catalog."
    return [
        {
            "identifier": "urn:air:dev.barnhaussteelbuilders.com:tool:plan-catalog",
            "displayName": "Barnhaus Plan Catalog Browser",
            "type": "application/x-web-tool",
            "url": BASE + "/",
            "description": "Browse 54 builder-ready steel-frame home plans \u2014 "
                "barndominiums, modern farmhouses, Hill Country, rustic and contemporary "
                "designs \u2014 with living square footage, beds, baths, shops and real "
                "pricing on every card, filterable by style and size.",
            "capabilities": ["browse-plans", "filter-plans", "view-plan-details"],
            "representativeQueries": [
                "browse barndominium floor plans with a shop",
                "modern farmhouse steel frame plan under 2000 sq ft",
                "show 4 bedroom barndominium plans",
                "view steel frame home plan details and pricing",
                "find Hill Country style home plans for sale",
            ],
            "tags": ["floor-plans", "barndominium", "steel-frame", "home-design",
                     "plan-catalog"],
            "updatedAt": UPDATED_AT,
        },
        {
            "identifier": "urn:air:dev.barnhaussteelbuilders.com:tool:style-swap",
            "displayName": "Style Swap \u2014 AI Plan Restyling",
            "type": "application/x-web-tool",
            "url": BASE + "/plans/apex/",
            "description": "AI plan restyling: visualize any catalog plan exterior in 10+ "
                "architectural styles (Modern, Rustic, Hill Country, Traditional, "
                "Farmhouse, Contemporary, Modern Farmhouse, Coastal, Industrial, "
                "Mediterranean) or describe a custom style. " + plan_page_note,
            "capabilities": ["restyle-plan-exterior", "ai-customization",
                             "visualize-architectural-styles"],
            "representativeQueries": [
                "restyle a home plan exterior",
                "see this barndominium in a farmhouse style",
                "visualize a floor plan in different architectural styles",
                "AI restyle my home plan exterior",
            ],
            "tags": ["ai-customization", "style-transfer", "home-design", "visualization"],
            "updatedAt": UPDATED_AT,
        },
        {
            "identifier": "urn:air:dev.barnhaussteelbuilders.com:tool:build-cost-estimator",
            "displayName": "Barnhaus Build Cost Estimator",
            "type": "application/x-web-tool",
            "url": BASE + "/plans/apex/",
            "description": "Free instant build-cost estimator for any catalog plan: "
                "living, patio and shop square footage, bedrooms, bathrooms, finish "
                "level (economy/standard/luxury), foundation type, sustainability "
                "options, and 35+ US cities; produces owner-builder and turnkey "
                "contractor totals. " + plan_page_note,
            "capabilities": ["estimate-build-cost", "cost-calculator"],
            "representativeQueries": [
                "estimate barndominium build cost",
                "how much does it cost to build this floor plan",
                "owner-builder vs contractor cost for a steel frame home",
                "estimate build cost by city and finish level",
            ],
            "tags": ["cost-estimation", "construction", "barndominium",
                     "steel-frame"],
            "updatedAt": UPDATED_AT,
        },
        {
            "identifier": "urn:air:dev.barnhaussteelbuilders.com:tool:project-planner",
            "displayName": "Barnhaus Project Planner",
            "type": "application/x-web-tool",
            "url": BASE + "/project-planner/",
            "description": "Interactive site-planning tool: map your property, place and "
                "label your home, shops and outbuildings, and explore catalog plans that "
                "fit your land.",
            "capabilities": ["site-planning", "place-home-on-site", "explore-plans"],
            "representativeQueries": [
                "map my property and place my home",
                "site planning tool for a custom home build",
                "find a home plan that fits my land",
            ],
            "tags": ["site-planning", "project-planning", "home-design"],
            "updatedAt": UPDATED_AT,
        },
        {
            "identifier": "urn:air:dev.barnhaussteelbuilders.com:service:design-session-booking",
            "displayName": "Free Design Session Booking",
            "type": "application/x-web-tool",
            "url": "https://crm.empowerbuilding.ai/book/30-minute-consultation",
            "description": "Book a free 30-minute design session with the Barnhaus Steel "
                "Builders design team \u2014 plan fit, your land, budget and "
                "modifications. Reachable from every plan page.",
            "capabilities": ["book-consultation", "contact"],
            "representativeQueries": [
                "book a free design session",
                "talk to a designer about a barndominium plan",
                "schedule a 30 minute consultation about a home plan",
            ],
            "tags": ["consultation", "scheduling", "booking"],
            "updatedAt": UPDATED_AT,
        },
    ]


def build_wellknown():
    wk = os.path.join(REPO, ".well-known")
    if not os.path.isdir(wk):
        os.mkdir(wk)
    entries = catalog_entries()
    ai_catalog = {
        "specVersion": "1.0",
        "host": {
            "displayName": BRAND,
            "documentationUrl": BASE + "/llms.txt",
        },
        "entries": entries,
    }
    write(os.path.join(wk, "ai-catalog.json"),
          json.dumps(ai_catalog, indent=2, ensure_ascii=False) + "\n")
    ard = {
        "entries": [
            dict(e, **{"@context": "https://agenticresourcediscovery.org/context/v1"})
            for e in entries
        ],
    }
    write(os.path.join(wk, "ard.json"), json.dumps(ard, indent=2, ensure_ascii=False) + "\n")
    for f in ["ai-catalog.json", "ard.json"]:
        d = json.load(open(os.path.join(wk, f), encoding="utf-8"))
        if len(d["entries"]) != 5:
            fail("%s: expected 5 entries" % f)
    print("  5 entries each OK")


if __name__ == "__main__":
    main()
