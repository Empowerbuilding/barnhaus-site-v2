#!/usr/bin/env python3
"""
rebuild_specs.py — restructure PDP Plan Specifications (Mitch 12/2):
- hero stats -> 2x2 gold stat tiles (Living SF, Beds, Baths, Under Roof; graceful 3-tile)
- secondary specs -> compact hairline rows
- structure blob/row -> quiet left-aligned caption under STRUCTURE label
- feature pills get SIGNATURE FEATURES label
Replaces <ul class="speclist">..</ul> + keeps feats pills verbatim. Asserts per file.
"""
import re, glob, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TILE_DEFS = [  # (key-match, label, strip_sf)
    (lambda k: k.lower().startswith("living"), "SF Living", True),
    (lambda k: k.lower() in ("venue", "lodge / venue area"), "SF Venue", True),
    (lambda k: k == "Bedrooms", "Beds", False),
    (lambda k: k == "Bathrooms", "Baths", False),
    (lambda k: k.lower() in ("total under roof", "under roof"), "SF Under Roof", True),
]


def esc(v):
    return v.strip()


def build(slug, html):
    i = html.find('<ul class="speclist">')
    if i < 0:
        return None, "no-speclist"
    j = html.find("</ul>", i)
    lis = re.findall(r"<li>(.*?)</li>", html[i:j + 5], re.S)
    pairs, blob = [], None
    for li in lis:
        mk = re.search(r'class="k">(.*?)</span>', li, re.S)
        mv = re.search(r'class="v">(.*?)</span>', li, re.S)
        if mk and mv:
            pairs.append((mk.group(1).strip(), mv.group(1).strip()))
        elif mv:
            blob = mv.group(1).strip()
    # structure row (store plans) -> note
    rows, struct = [], blob
    for k, v in pairs:
        if k == "Structure" and struct is None:
            struct = v
            continue
        rows.append((k, v))
    # pick tiles
    tiles, used = [], set()
    for match, label, strip_sf in TILE_DEFS:
        if len(tiles) >= 4:
            break
        for idx, (k, v) in enumerate(rows):
            if idx in used or not match(k):
                continue
            val = re.sub(r"\s*SF\s*$", "", v) if strip_sf else v
            if len(val) > 22 or "(" in val:  # unusably long/odd for a tile — leave as row
                continue
            if label in ("Beds", "Baths") and (len(val) > 16 or not re.search(r"\d", val)):
                continue
            tiles.append((val, label))
            used.add(idx)
            break
    rest = [rv for idx, rv in enumerate(rows) if idx not in used]
    if len(tiles) < 3:
        tiles, rest, used = [], rows, set()  # fallback: all rows, no grid
    out = []
    if tiles:
        out.append('<div class="statgrid">')
        for val, label in tiles:
            sm = ' class="sm"' if len(val) > 8 else ""
            out.append(f'          <div class="stat"><b{sm}>{esc(val)}</b><span>{label}</span></div>')
        out.append("        </div>")
    if rest:
        out.append('        <ul class="specrows">')
        for k, v in rest:
            out.append(f'          <li><span class="k">{esc(k)}</span><span class="v">{esc(v)}</span></li>')
        out.append("        </ul>")
    if struct:
        out.append('        <div class="bx-label spec-label">Structure</div>')
        out.append(f'        <p class="structnote">{esc(struct)}</p>')
    new_ul = "\n".join(out)
    html2 = html[:i] + new_ul + html[j + 5:]
    # label the feature pills
    fdiv = '<div class="feats">'
    if fdiv in html2 and 'spec-label">Signature Features' not in html2:
        html2 = html2.replace(fdiv, '<div class="bx-label spec-label">Signature Features</div>\n        ' + fdiv, 1)
    html2 = re.sub(r"assets/style\.css\?v=\d+", "assets/style.css?v=27", html2)
    return html2, f"tiles={len(tiles)} rows={len(rest)} struct={'y' if struct else 'n'}"


def main():
    only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
    done, failed = [], []
    for p in sorted(glob.glob(os.path.join(REPO, "plans", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        if only and slug not in only:
            continue
        html = open(p).read()
        zoom = html.count('class="zoomable')
        feats = html.count('<span class="feat"')
        new, info = build(slug, html)
        if new is None:
            failed.append((slug, info))
            continue
        assert new.count('class="zoomable') == zoom, f"{slug} zoomables"
        assert new.count('<span class="feat"') == feats, f"{slug} feats"
        assert new.count('class="buybox2"') == 1, f"{slug} buybox2"
        assert new.count('class="statgrid"') <= 1, f"{slug} statgrid dup"
        assert "speclist" not in new, f"{slug} speclist survived"
        open(p, "w").write(new)
        done.append((slug, info))
    print(f"done={len(done)} failed={len(failed)}")
    for f in failed:
        print("FAIL:", f)
    for s, i in done:
        print(f"  {s}: {i}")


if __name__ == "__main__":
    main()
