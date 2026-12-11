import sys, os, json, hashlib, urllib.request, io
from PIL import Image, ImageOps

CATALOG_PATH = "catalog.json"
RAW_BASE = "https://raw.githubusercontent.com/QUF08/dream-cars-catalog/main/"

def load_image_bytes(src):
    if src.startswith("http://") or src.startswith("https://"):
        req = urllib.request.Request(src, headers={"User-Agent": "DreamCarsCatalogBuilder/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read()
    with open(os.path.expanduser(src), "rb") as f:
        return f.read()

def save_webp(img_bytes, brand_id, slug):
    img = Image.open(io.BytesIO(img_bytes))
    img = ImageOps.exif_transpose(img).convert("RGB")
    if img.width > 850:
        h = int(img.height * (850 / img.width))
        img = img.resize((850, h), Image.Resampling.LANCZOS)
    hsh = hashlib.md5(img_bytes).hexdigest()[:8]
    out_dir = os.path.join("images", brand_id)
    os.makedirs(out_dir, exist_ok=True)
    rel_path = f"images/{brand_id}/{slug}_{hsh}.webp"
    img.save(rel_path, "WEBP", quality=82, method=6)
    return RAW_BASE + rel_path, rel_path

def main():
    if len(sys.argv) < 2:
        print("Использование:")
        print("  python3 set_photo.py <variant_id>                      # показать цвета кузова")
        print("  python3 set_photo.py <variant_id> <color_id> <файл/URL> [--main]")
        sys.exit(1)

    variant_id = sys.argv[1]
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    found = None
    for b in data["brands"]:
        for m in b["models"]:
            for g in m["generations"]:
                for v in g["variants"]:
                    if v["id"] == variant_id:
                        found = (b, m, g, v)
                        break

    if not found:
        print(f"Кузов '{variant_id}' не найден!")
        sys.exit(1)

    b, m, g, v = found
    if len(sys.argv) == 2:
        print(f"{b['name']} {m['name']} | {g['name']} | {v['bodyType']['ru']}:")
        for c in v["colors"]:
            print(f"  {c['id']:25} | {c['name']['ru']:30} | {'OK' if c.get('imageUrl') else 'НЕТ'}")
        sys.exit(0)

    color_id = sys.argv[2]
    src = sys.argv[3]
    set_main = "--main" in sys.argv

    target_col = next((c for c in v["colors"] if c["id"] == color_id), None)
    if not target_col:
        print(f"Цвет '{color_id}' не найден в '{variant_id}'!")
        sys.exit(1)

    img_bytes = load_image_bytes(src)
    slug = f"{variant_id}_{color_id}"
    url, rel = save_webp(img_bytes, b["id"], slug)
    target_col["imageUrl"] = url
    if set_main:
        v["imageUrl"] = url

    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"[OK] {rel} -> {variant_id} / {target_col['name']['ru']}")

if __name__ == "__main__":
    main()
