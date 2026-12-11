import os, json, time, hashlib, colorsys, urllib.request, urllib.parse, io, math
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageOps

CATALOG_PATH = "catalog.json"
RAW_BASE = "https://raw.githubusercontent.com/QUF08/dream-cars-catalog/main/"
UA = "DreamCarsCatalogBuilder/1.0 (https://github.com/QUF08/dream-cars-catalog)"

SKIP_BRANDS = {"byd", "moskvich", "lada"}

BAD_WORDS = (
    "interior", "cabin", "dashboard", "engine", "motor", "wheel", "rim",
    "logo", "badge", "emblem", "sketch", "diagram", "crash", "wreck",
    "accident", "police", "taxi", "ambulance", "rally", "race", "tuning",
    "placard", "salon", "interieur", "cockpit", "seat", "brochure", "page"
)

COLOR_HINTS = {
    "red": ("red", "rot", "rouge", "rosso", "красн", "вишн"),
    "blue": ("blue", "blau", "bleu", "blu", "син", "голуб"),
    "green": ("green", "grün", "gruen", "vert", "зелен", "зелён"),
    "yellow": ("yellow", "gelb", "jaune", "желт", "жёлт"),
    "orange": ("orange", "оранж"),
    "white": ("white", "weiss", "weiß", "blanc", "bianco", "бел"),
    "black": ("black", "schwarz", "noir", "nero", "черн", "чёрн"),
    "silver": ("silver", "silber", "argent", "grey", "gray", "grau", "серебр", "сер"),
    "beige": ("beige", "cream", "беж"),
}

search_cache = {}
thumb_cache = {}

def http_get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

def http_get_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()

def search_commons(query, limit=25):
    if query in search_cache:
        return search_cache[query]
    q = urllib.parse.quote(query)
    url = (
        f"https://commons.wikimedia.org/w/api.php?action=query&list=search"
        f"&srsearch={q}&srnamespace=6&srlimit={limit}&format=json"
    )
    results = []
    try:
        js = http_get_json(url)
        titles = [it["title"] for it in js.get("query", {}).get("search", [])]
        filtered = []
        for t in titles:
            tl = t.lower()
            if tl.endswith((".svg", ".pdf", ".tif", ".tiff", ".ogv", ".webm")):
                continue
            if any(bw in tl for bw in BAD_WORDS):
                continue
            filtered.append(t)
        if filtered:
            for i in range(0, len(filtered), 20):
                batch = "|".join(urllib.parse.quote(t) for t in filtered[i:i+20])
                info_url = (
                    f"https://commons.wikimedia.org/w/api.php?action=query&titles={batch}"
                    f"&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=400&format=json"
                )
                ijs = http_get_json(info_url)
                for page in ijs.get("query", {}).get("pages", {}).values():
                    ii = (page.get("imageinfo") or [None])[0]
                    if not ii:
                        continue
                    mime = ii.get("mime", "")
                    if mime not in ("image/jpeg", "image/png", "image/webp"):
                        continue
                    if ii.get("width", 0) < 400 or ii.get("height", 0) < 250:
                        continue
                    thumb = ii.get("thumburl") or ii.get("url")
                    orig = ii.get("url")
                    if thumb and orig:
                        results.append({"title": page["title"], "thumb": thumb, "orig": orig})
    except Exception as e:
        print(f"  [API ERR] {query}: {e}")
    search_cache[query] = results
    return results

def fetch_thumb(thumb_url):
    if thumb_url in thumb_cache:
        return thumb_url, thumb_cache[thumb_url]
    try:
        raw = http_get_bytes(thumb_url)
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img).convert("RGB")
        w, h = img.size
        crop = img.crop((int(w * 0.22), int(h * 0.30), int(w * 0.78), int(h * 0.75)))
        crop = crop.resize((48, 48), Image.Resampling.BILINEAR)
        px = list(crop.getdata())
        hsv_px = [colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0) for r, g, b in px]
        # Проверка контраста (отсекаем белые/чёрные листы)
        vs = [v for _, _, v in hsv_px]
        mean_v = sum(vs) / len(vs)
        std_v = math.sqrt(sum((v - mean_v) ** 2 for v in vs) / len(vs))
        if std_v < 0.11:
            thumb_cache[thumb_url] = None
            return thumb_url, None
        thumb_cache[thumb_url] = hsv_px
        return thumb_url, hsv_px
    except Exception:
        thumb_cache[thumb_url] = None
        return thumb_url, None

def hex_to_hsv(hx):
    hx = hx.lstrip("#")
    r, g, b = int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0
    return colorsys.rgb_to_hsv(r, g, b)

def classify_color_hint(color_ru, color_en, th, ts, tv):
    text = (color_ru + " " + color_en).lower()
    for key, words in COLOR_HINTS.items():
        if any(w in text for w in words):
            return key
    if ts < 0.18:
        if tv > 0.78: return "white"
        if tv < 0.25: return "black"
        return "silver"
    return None

def score_color_match(hsv_px, title, hex_code, color_ru, color_en):
    if not hsv_px:
        return -1.0
    th, ts, tv = hex_to_hsv(hex_code)
    total = len(hsv_px)
    tl = title.lower()
    hint = classify_color_hint(color_ru, color_en, th, ts, tv)
    title_bonus = 0.12 if (hint and any(w in tl for w in COLOR_HINTS.get(hint, ()))) else 0.0

    if ts > 0.25:
        hue_tol = 0.08 if (th < 0.14 or th > 0.88) else 0.11
        matched = sum(1 for h, s, v in hsv_px if s > 0.22 and v > 0.12 and min(abs(h - th), 1.0 - abs(h - th)) <= hue_tol)
        ratio = matched / total
        return (ratio + title_bonus) if ratio >= 0.14 else -1.0
    else:
        if tv > 0.78:
            matched = sum(1 for h, s, v in hsv_px if s < 0.16 and v > 0.72)
            colorful = sum(1 for h, s, v in hsv_px if s > 0.28 and v > 0.20)
            ratio = matched / total
            return (ratio + title_bonus) if (ratio >= 0.20 and colorful / total <= 0.22) else -1.0
        elif tv < 0.25:
            matched = sum(1 for h, s, v in hsv_px if s < 0.28 and v < 0.24)
            colorful = sum(1 for h, s, v in hsv_px if s > 0.30 and v > 0.25)
            ratio = matched / total
            return (ratio + title_bonus) if (ratio >= 0.22 and colorful / total <= 0.20) else -1.0
        else:
            matched = sum(1 for h, s, v in hsv_px if s < 0.18 and 0.30 <= v <= 0.78)
            colorful = sum(1 for h, s, v in hsv_px if s > 0.28 and v > 0.20)
            ratio = matched / total
            return (ratio + title_bonus) if (ratio >= 0.22 and colorful / total <= 0.20) else -1.0

def save_webp(orig_url, brand_id, slug):
    raw = http_get_bytes(orig_url)
    img = Image.open(io.BytesIO(raw))
    img = ImageOps.exif_transpose(img).convert("RGB")
    if img.width > 850:
        nh = int(img.height * (850 / img.width))
        img = img.resize((850, nh), Image.Resampling.LANCZOS)
    hsh = hashlib.md5(raw).hexdigest()[:8]
    out_dir = os.path.join("images", brand_id)
    os.makedirs(out_dir, exist_ok=True)
    rel = f"images/{brand_id}/{slug}_{hsh}.webp"
    img.save(rel, "WEBP", quality=82, method=6)
    return RAW_BASE + rel, rel

def main():
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    updated = 0
    global_used_orig = set()
    pool = ThreadPoolExecutor(max_workers=6)

    for b in data["brands"]:
        if b["id"] in SKIP_BRANDS:
            continue
        print(f"\n=== {b['name']} ===")
        for m in b["models"]:
            for g in m["generations"]:
                for v in g["variants"]:
                    need_cols = [c for c in v["colors"] if not c.get("imageUrl")]
                    if not need_cols:
                        continue

                    q = f"{b['name']} {m['name']}"
                    candidates = search_commons(q, limit=25)
                    # Параллельно грузим все миниатюры для модели
                    urls_to_fetch = [c["thumb"] for c in candidates if c["thumb"] not in thumb_cache]
                    if urls_to_fetch:
                        list(pool.map(fetch_thumb, urls_to_fetch))

                    for c in need_cols:
                        best = None
                        best_score = -1.0
                        for cand in candidates:
                            if cand["orig"] in global_used_orig:
                                continue
                            px = thumb_cache.get(cand["thumb"])
                            sc = score_color_match(px, cand["title"], c["hex"], c["name"]["ru"], c["name"]["en"])
                            if sc > best_score:
                                best_score = sc
                                best = cand
                        if best and best_score > 0:
                            try:
                                slug = f"{v['id']}_{c['id']}"
                                url, rel = save_webp(best["orig"], b["id"], slug)
                                c["imageUrl"] = url
                                global_used_orig.add(best["orig"])
                                updated += 1
                                print(f"  [OK {best_score:.2f}] {m['name']} | {c['name']['ru']} -> {rel}")
                            except Exception as e:
                                print(f"  [SAVE ERR] {m['name']} | {c['name']['ru']}: {e}")

    pool.shutdown()
    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\nГОТОВО! Добавлено фото цветов по остальным маркам: {updated}")

if __name__ == "__main__":
    main()
