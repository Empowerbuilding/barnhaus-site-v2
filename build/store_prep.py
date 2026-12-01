#!/usr/bin/env python3
"""Store-listing prep: pull media for the 20 video-bearing Shopify products,
optimize images to webp, extract specs from tags, write data/<slug>.json
(source-of-truth for the store-plan PDP generator)."""
import json, os, re, time, urllib.request, io
from PIL import Image

REPO = "/tmp/site-v2"
MANIFEST = "/tmp/store_media_manifest.json"
products = json.load(open(MANIFEST))

# include only real plan products that have a video (Shopify-hosted or external)
INCLUDE = [p for p in products if (p["videos"] or p["external_videos"])
           and "style-credit" not in p["handle"] and "reservation" not in p["handle"]]
print(f"including {len(INCLUDE)} products with video")

def slugify(title):
    name = title.split("|")[0].strip()
    name = re.sub(r"^The\s+", "", name)
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return s[:30]

def humanize(tag):
    return tag.replace("_", " ").strip().title()

def vid_id(gid):
    return gid.rsplit("/", 1)[-1]

def fetch(url, retries=3):
    for a in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 TonyPrep"})
            return urllib.request.urlopen(req, timeout=40).read()
        except Exception as e:
            if a == retries - 1:
                raise
            time.sleep(2 + a * 2)

def save_webp(data, path, width):
    im = Image.open(io.BytesIO(data)).convert("RGB")
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    im.save(path, "WEBP", quality=82, method=4)

results = []
for p in INCLUDE:
    slug = slugify(p["title"])
    name = p["title"].split("|")[0].strip()
    style_raw = p["title"].split("|")[1].strip() if "|" in p["title"] else ""
    style_words = [w for w in style_raw.split() if w.lower() not in ("plan", "plans", "pla")][:3]
    style = " ".join(style_words)

    # specs from tags
    tags = p["tags"]
    bed = bath = sqft = None
    for t in tags:
        m = re.match(r"^(\d+)[ _]?bed", t) or re.match(r"^(\d+) ?bedroom", t)
        if m and not bed:
            bed = m.group(1)
        m = re.match(r"^(\d+)[ _]?bath", t)
        if m and not bath:
            bath = m.group(1)
        m = re.match(r"^([\d,]+) ?sq ?ft", t)
        if m and not sqft:
            sqft = m.group(1).replace(",", "")
    # "3_bed_2_bath" pattern
    m = re.match(r"^(\d+)_bed_(\d+)_bath", " ".join(tags))
    for t in tags:
        m = re.match(r"^(\d+)_bed_(\d+)_bath$", t)
        if m:
            bed, bath = m.group(1), m.group(2)

    # feats from tags (marketing-ish, skip generic)
    skip = ("plan", "blueprint", "barnhaus", "house", "home_plan", "sq", "bath", "bed")
    feats = []
    for t in tags:
        if any(s in t for s in skip) or len(t) < 5:
            continue
        h = humanize(t)
        if h not in feats:
            feats.append(h)
    feats = feats[:6]

    # video
    video = None
    if p["videos"] and p["videos"][0]["url"]:
        video = {"type": "mp4", "url": p["videos"][0]["url"]}
    elif p["external_videos"]:
        emb = p["external_videos"][0]["embed"]
        ytid = emb.rsplit("/", 1)[-1]
        video = {"type": "youtube", "yt_id": ytid}

    # download images
    d = f"{REPO}/assets/plans/{slug}"
    os.makedirs(d, exist_ok=True)
    n_img = 0
    for i, img in enumerate(p["images"]):
        try:
            data = fetch(img["url"])
            if i == 0:
                save_webp(data, f"{d}/hero.webp", 1600)
            else:
                n_img += 1
                save_webp(data, f"{d}/g{n_img:02d}.webp", 1000)
            time.sleep(0.12)
        except Exception as e:
            print(f"  !! {slug} img{i} failed: {e}")
    if n_img == 0 and p["images"]:  # only 1 image: hero uses it, reuse as g01
        try:
            save_webp(fetch(p["images"][0]["url"]), f"{d}/g01.webp", 1000)
            n_img = 1
        except Exception:
            pass

    rec = {
        "source": "shopify_store", "slug": slug, "name": name, "style": style,
        "archetype": style_raw, "beds": bed, "baths": bath, "sqft": sqft,
        "feats": feats, "video": video, "handle": p["handle"],
        "store_url": p["url"],
        "variants": [{"title": v["title"], "price": v["price"], "vid": vid_id(v["id"])} for v in p["variants"]],
        "gallery_count": n_img,
    }
    json.dump(rec, open(f"{REPO}/data/{slug}.json", "w"), indent=1)
    results.append(rec)
    print(f"  {slug:<16} {name[:26]:<26} imgs={n_img:2d} video={video['type']:<7} bed={bed} bath={bath} sqft={sqft} variants={len(rec['variants'])}")

print(f"\nwrote {len(results)} data files")
json.dump([r["slug"] for r in results], open("/tmp/store_order.json", "w"))
