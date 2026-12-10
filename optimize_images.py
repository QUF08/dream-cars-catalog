#!/usr/bin/env python3
import hashlib
import json
import os
import re
import time
import urllib.request
from io import BytesIO
from PIL import Image, ImageOps

RAW_BASE = "https://raw.githubusercontent.com/QUF08/dream-cars-catalog/main"
CATALOG_PATH = "catalog.json"
IMAGES_DIR = "images"
MAX_WIDTH = 850
WEBP_QUALITY = 82

HEADERS = {
    "User-Agent": "DreamCarsCatalogBuilder/1.0 (https://github.com/QUF08/dream-cars-catalog)"
}

RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS


def slugify(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
    return text[:40] or "car"


def download_and_convert(url: str, brand_id: str, label: str) -> str:
    if not url or url.startswith(RAW_BASE):
        return url

    short_hash = hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]
    filename = f"{slugify(label)}_{short_hash}.webp"
    rel_path = f"{IMAGES_DIR}/{brand_id}/{filename}"
    os.makedirs(os.path.dirname(rel_path), exist_ok=True)

    if os.path.exists(rel_path):
        return f"{RAW_BASE}/{rel_path}"

    req = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw_bytes = resp.read()
            img = Image.open(BytesIO(raw_bytes))
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            if img.width > MAX_WIDTH:
                new_h = int(img.height * (MAX_WIDTH / img.width))
                img = img.resize((MAX_WIDTH, new_h), RESAMPLE)
            img.save(rel_path, "WEBP", quality=WEBP_QUALITY, method=6)
            print(f"[OK] {rel_path}")
            time.sleep(0.35)
            return f"{RAW_BASE}/{rel_path}"
        except Exception as e:
            print(f"[RETRY {attempt+1}] {url} -> {e}")
            time.sleep(1.5)

    print(f"[KEEP OLD] Failed: {url}")
    return url


def main():
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    seen = {}

    def process(url: str, brand_id: str, label: str) -> str:
        if url in seen:
            return seen[url]
        new_url = download_and_convert(url, brand_id, label)
        seen[url] = new_url
        return new_url

    for brand in data.get("brands", []):
        b_id = brand["id"]
        for model in brand.get("models", []):
            m_slug = f"{model['id']}"
            model["imageUrl"] = process(model["imageUrl"], b_id, m_slug)
            for gen in model.get("generations", []):
                g_slug = f"{gen['id']}"
                gen["imageUrl"] = process(gen["imageUrl"], b_id, g_slug)
                for var in gen.get("variants", []):
                    v_slug = f"{var['id']}"
                    var["imageUrl"] = process(var["imageUrl"], b_id, v_slug)
                    for col in var.get("colors", []):
                        if col.get("imageUrl"):
                            c_slug = f"{var['id']}_{col['id']}"
                            col["imageUrl"] = process(col["imageUrl"], b_id, c_slug)

    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("\nDone! Optimized images:", len(seen))


if __name__ == "__main__":
    main()
