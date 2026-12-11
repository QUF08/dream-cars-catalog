import os, json, time, hashlib, colorsys, urllib.request, urllib.parse, io
from PIL import Image, ImageOps

CATALOG_PATH = "catalog.json"
RAW_BASE = "https://raw.githubusercontent.com/QUF08/dream-cars-catalog/main/"
UA = "DreamCarsCatalogBuilder/1.0 (https://github.com/QUF08/dream-cars-catalog)"

TARGET_BRANDS = {"byd", "moskvich", "lada"}
FORCE_RECHECK_MODELS = {"lada_2108"}
FORCE_RECHECK_VARIANTS = {"lada_priora_2171_wagon"}

BAD_WORDS = (
    "interior", "cabin", "dashboard", "engine", "motor", "wheel", "rim",
    "logo", "badge", "emblem", "sketch", "diagram", "crash", "wreck",
    "accident", "police", "taxi", "ambulance", "rally", "race", "tuning",
    "placard", "salon", "салон", "двигатель", "interieur", "cockpit", "seat"
)

SEARCH_OVERRIDES = {
    "byd_yangwang_u8l": ["Yangwang U8"],
    "moskvich_3": ["Moskvich 3", "JAC JS4"],
    "lada_2101": ["VAZ-2101", "Lada 1200"],
    "lada_2102": ["VAZ-2102", "Lada 1200 Combi"],
    "lada_2103": ["VAZ-2103", "Lada 1500"],
    "lada_2104": ["VAZ-2104", "Lada Nova Combi"],
    "lada_2105": ["VAZ-2105", "Lada Riva"],
    "lada_2106": ["VAZ-2106", "Lada 1600"],
    "lada_2107": ["VAZ-2107", "Lada Riva"],
    "lada_oka": ["VAZ-1111", "Lada Oka"],
    "lada_2108": ["VAZ-2108", "Lada Samara 3-door"],
    "lada_2109": ["VAZ-2109", "Lada Samara 5-door"],
    "lada_21099": ["VAZ-21099", "Lada Forma"],
    "lada_110_family": ["VAZ-2110", "VAZ-2111", "VAZ-2112"],
    "lada_2114": ["VAZ-2114", "VAZ-2115", "VAZ-2113"],
    "lada_niva": ["Lada Niva", "VAZ-2121", "Chevrolet Niva", "Lada Niva Travel"],
    "lada_kalina": ["Lada Kalina"],
    "lada_priora": ["Lada Priora"],
    "lada_granta": ["Lada Granta"],
    "lada_largus": ["Lada Largus"],
    "lada_vesta": ["Lada Vesta"],
    "lada_xray": ["Lada XRAY"],
    "lada_iskra": ["Lada Iskra"],
}

COLOR_HINTS = {
    "red": ("red", "rot", "rouge", "rosso", "красн", "вишн", "рубин", "коррида", "портвейн"),
    "blue": ("blue", "blau", "bleu", "blu", "син", "голуб", "адриатик", "балтика"),
    "green": ("green", "grün", "gruen", "vert", "зелен", "зелён", "изумруд", "несси", "агава"),
    "yellow": ("yellow", "gelb", "jaune", "желт", "жёлт", "охра"),
    "orange": ("orange", "оранж", "марс", "апельсин", "магма", "янтар"),
    "white": ("white", "weiss", "weiß", "blanc", "бел", "ледников", "облако", "айсберг"),
    "black": ("black", "schwarz", "noir", "черн", "чёрн", "космос", "пантера", "маэстро"),
    "silver": ("silver", "silber", "argent", "grey", "gray", "grau", "серебр", "сер", "кварц", "платина"),
    "beige": ("beige", "cream", "беж", "крем"),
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
            # batch imageinfo by 20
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
    time.sleep(0.15)
    return results

def get_thumb_pixels(thumb_url):
    if thumb_url in thumb_cache:
        return thumb_cache[thumb_url]
    try:
        raw = http_get_bytes(thumb_url)
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img).convert("RGB")
        w, h = img.size
        crop = img.crop((int(w * 0.22), int(h * 0.30), int(w * 0.78), int(h * 0.75)))
        crop = crop.resize((48, 48), Image.Resampling.BILINEAR)
        px = list(crop.getdata())
        hsv_px = [colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0) for r, g, b in px]
        thumb_cache[thumb_url] = hsv_px
        return hsv_px
    except Exception:
        thumb_cache[thumb_url] = None
        return None

def hex_to_hsv(hx):
    hx = hx.lstrip("#")
    r, g, b = int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0
    return colorsys.rgb_to_hsv(r, g, b)

def classify_color_hint(color_name_ru, color_name_en, th, ts, tv):
    text = (color_name_ru + " " + color_name_en).lower()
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
    title_bonus = 0.0
    if hint and any(w in tl for w in COLOR_HINTS.get(hint, ())):
        title_bonus = 0.12

    if ts > 0.25:  # Хроматический цвет (красный, синий, зелёный, жёлтый, оранжевый)
        hue_tol = 0.08 if (th < 0.14 or th > 0.88) else 0.11
        matched = 0
        for h, s, v in hsv_px:
            if s > 0.22 and v > 0.12:
                dh = min(abs(h - th), 1.0 - abs(h - th))
                if dh <= hue_tol:
                    matched += 1
        ratio = matched / total
        if ratio < 0.12:
            return -1.0
        return ratio + title_bonus
    else:  # Ахроматический (белый, чёрный, серебристый/серый)
        if tv > 0.78:  # Белый
            matched = sum(1 for h, s, v in hsv_px if s < 0.16 and v > 0.72)
            colorful = sum(1 for h, s, v in hsv_px if s > 0.28 and v > 0.20)
            ratio = matched / total
            if ratio < 0.20 or (colorful / total) > 0.22:
                return -1.0
            return ratio + title_bonus
        elif tv < 0.25:  # Чёрный
            matched = sum(1 for h, s, v in hsv_px if s < 0.28 and v < 0.24)
            colorful = sum(1 for h, s, v in hsv_px if s > 0.30 and v > 0.25)
            ratio = matched / total
            if ratio < 0.22 or (colorful / total) > 0.20:
                return -1.0
            return ratio + title_bonus
        else:  # Серебристый / Серый
            matched = sum(1 for h, s, v in hsv_px if s < 0.18 and 0.30 <= v <= 0.78)
            colorful = sum(1 for h, s, v in hsv_px if s > 0.28 and v > 0.20)
            ratio = matched / total
            if ratio < 0.22 or (colorful / total) > 0.20:
                return -1.0
            return ratio + title_bonus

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

def variant_queries(b_name, m, g, v):
    mid = m["id"]
    vid = v["id"]
    base = SEARCH_OVERRIDES.get(mid, [f"{b_name} {m['name']}"])
    qs = []
    # Уточнения для конкретных кузовов LADA
    if "2171" in vid or "wagon" in vid or "universal" in vid or "sw" in vid:
        qs.append(f"{base[0]} wagon OR universal OR SW OR Combi")
    if "21728" in vid or "coupe" in vid:
        qs.append(f"{base[0]} coupe")
    if "2131" in vid:
        qs.append("VAZ-2131 OR Lada Niva 5-door")
    if "2123" in vid:
        qs.append("Chevrolet Niva OR VAZ-2123")
    if "travel" in vid:
        qs.append("Lada Niva Travel")
    if "cross" in vid:
        qs.append(f"{base[0]} Cross")
    if "sport" in vid:
        qs.append(f"{base[0]} Sport")
    if "2113" in vid:
        qs.append("VAZ-2113")
    if "2114" in vid:
        qs.append("VAZ-2114")
    if "2115" in vid:
        qs.append("VAZ-2115")
    if "2110" in vid:
        qs.append("VAZ-2110")
    if "2111" in vid:
        qs.append("VAZ-2111")
    if "2112" in vid:
        qs.append("VAZ-2112")
    qs.extend(base)
    return qs

def filter_by_generation(candidates, g_id):
    if g_id == "lada_2108_short_wing":
        bad_yrs = tuple(str(y) for y in range(1992, 2005))
        return [c for c in candidates if not any(y in c["title"] for y in bad_yrs)]
    if g_id == "lada_2108_long_wing":
        bad_yrs = tuple(str(y) for y in range(1984, 1991))
        return [c for c in candidates if not any(y in c["title"] for y in bad_yrs)]
    return candidates

def main():
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    updated = 0
    cleared = 0

    for b in data["brands"]:
        if TARGET_BRANDS and b["id"] not in TARGET_BRANDS:
            continue
        print(f"\n=== {b['name']} ===")
        for m in b["models"]:
            for g in m["generations"]:
                for v in g["variants"]:
                    force = (m["id"] in FORCE_RECHECK_MODELS) or (v["id"] in FORCE_RECHECK_VARIANTS)
                    need_cols = [c for c in v["colors"] if force or not c.get("imageUrl")]
                    if not need_cols:
                        continue

                    qs = variant_queries(b["name"], m, g, v)
                    candidates = []
                    seen_orig = set()
                    for q in qs:
                        for cand in search_commons(q, limit=25):
                            if cand["orig"] not in seen_orig:
                                seen_orig.add(cand["orig"])
                                candidates.append(cand)
                        if len(candidates) >= 30:
                            break
                    candidates = filter_by_generation(candidates, g["id"])

                    used_orig = set()
                    if not force:
                        for c in v["colors"]:
                            if c.get("imageUrl"):
                                used_orig.add(c["imageUrl"])

                    for c in need_cols:
                        best = None
                        best_score = -1.0
                        for cand in candidates:
                            if cand["orig"] in used_orig:
                                continue
                            px = get_thumb_pixels(cand["thumb"])
                            sc = score_color_match(px, cand["title"], c["hex"], c["name"]["ru"], c["name"]["en"])
                            if sc > best_score:
                                best_score = sc
                                best = cand
                        if best and best_score > 0:
                            try:
                                slug = f"{v['id']}_{c['id']}"
                                url, rel = save_webp(best["orig"], b["id"], slug)
                                c["imageUrl"] = url
                                used_orig.add(best["orig"])
                                updated += 1
                                print(f"  [OK {best_score:.2f}] {m['name']} | {v['bodyType']['ru']} | {c['name']['ru']} -> {rel}")
                            except Exception as e:
                                print(f"  [SAVE ERR] {m['name']} | {c['name']['ru']}: {e}")
                        else:
                            if force and c.get("imageUrl"):
                                c["imageUrl"] = None
                                cleared += 1
                                print(f"  [CLEARED BAD] {m['name']} | {v['bodyType']['ru']} | {c['name']['ru']}")

    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\nГОТОВО! Обновлено/добавлено фото цветов: {updated}, очищено кривых: {cleared}")

if __name__ == "__main__":
    main()
