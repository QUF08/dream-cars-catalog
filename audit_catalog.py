import json

with open("catalog.json", "r", encoding="utf-8") as f:
    data = json.load(f)

print("=== ОБЩАЯ СТАТИСТИКА ПО МАРКАМ ===")
for b in data["brands"]:
    models_cnt = len(b["models"])
    total_colors = 0
    colors_with_img = 0
    for m in b["models"]:
        for g in m["generations"]:
            for v in g["variants"]:
                for c in v["colors"]:
                    total_colors += 1
                    if c.get("imageUrl"):
                        colors_with_img += 1
    print(f"{b['name']:18} | моделей: {models_cnt:2} | фото цветов: {colors_with_img:3}/{total_colors:3}")

print("\n=== ДЕТАЛЬНЫЙ РАЗБОР LADA ===")
lada = next((b for b in data["brands"] if b["id"] == "lada"), None)
if lada:
    for m in lada["models"]:
        print(f"\n[{m['id']}] {m['name']}")
        for g in m["generations"]:
            print(f"  Поколение [{g['id']}]: {g['name']}")
            for v in g["variants"]:
                cols = v["colors"]
                with_img = sum(1 for c in cols if c.get("imageUrl"))
                col_list = ", ".join(
                    f"{c['name']['ru']}({'OK' if c.get('imageUrl') else 'НЕТ'})"
                    for c in cols
                )
                print(f"    Кузов [{v['id']}]: {v['bodyType']['ru']} | цвета ({with_img}/{len(cols)}): {col_list}")
