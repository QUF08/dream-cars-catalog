
#!/usr/bin/env python3
import glob
import hashlib
import json
import os
import re
import time
import urllib.parse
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


def http_get_json(url: str):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_live_wiki_image(wiki_title: str, fallback_query: str) -> str | None:
    # 1. Пробуем Wikipedia Page Summary REST API
    if wiki_title:
        try:
            api_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(wiki_title)}"
            data = http_get_json(api_url)
            for key in ("originalimage", "thumbnail"):
                src = (data.get(key) or {}).get("source", "")
                if src and ".svg" not in src.lower():
                    return src
        except Exception:
            pass

    # 2. Запасной путь — живой поиск по Wikimedia Commons API (850-900px)
    try:
        q = urllib.parse.quote(f"{fallback_query} car")
        api_url = (
            "https://commons.wikimedia.org/w/api.php?"
            f"action=query&generator=search&gsrnamespace=6&gsrsearch={q}&gsrlimit=6"
            "&prop=imageinfo&iiprop=url|mime&iiurlwidth=900&format=json"
        )
        data = http_get_json(api_url)
        pages = (data.get("query") or {}).get("pages") or {}
        for page in pages.values():
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            mime = infos[0].get("mime", "")
            src = infos[0].get("thumburl") or infos[0].get("url") or ""
            if mime in ("image/jpeg", "image/png", "image/webp") and src:
                return src
    except Exception:
        pass
    return None


def save_webp_from_url(url: str, brand_id: str, label: str) -> str | None:
    if not url:
        return None
    if url.startswith(RAW_BASE):
        return url

    short_hash = hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]
    existing = glob.glob(f"{IMAGES_DIR}/{brand_id}/*_{short_hash}.webp")
    if existing:
        return f"{RAW_BASE}/{existing[0]}"

    filename = f"{slugify(label)}_{short_hash}.webp"
    rel_path = f"{IMAGES_DIR}/{brand_id}/{filename}"
    os.makedirs(os.path.dirname(rel_path), exist_ok=True)

    req = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(2):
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
            time.sleep(0.3)
            return f"{RAW_BASE}/{rel_path}"
        except Exception as e:
            print(f"[ERR {attempt+1}] {url} -> {e}")
            time.sleep(1.0)
    return None


def ensure_fast_image(url: str, brand_id: str, label: str, wiki_title: str, fallback_query: str) -> str:
    if url and url.startswith(RAW_BASE):
        local_rel = url.replace(RAW_BASE + "/", "")
        if os.path.exists(local_rel):
            return url

    if url and url.startswith("https://upload.wikimedia.org/"):
        saved = save_webp_from_url(url, brand_id, label)
        if saved:
            return saved

    live_url = find_live_wiki_image(wiki_title, fallback_query)
    if live_url:
        saved = save_webp_from_url(live_url, brand_id, label)
        if saved:
            return saved
    return url


def fix_lada_2108(data: dict):
    # Точно проверенные URL по твоим скриншотам:
    url_dark_blue_short = "https://upload.wikimedia.org/wikipedia/commons/0/05/VAZ-2108_at_OMMMA_2011.jpg"
    url_sky_blue_short = "https://upload.wikimedia.org/wikipedia/commons/c/c4/1985_Lada_Samara_%284812376252%29.jpg"
    url_white_short = "https://upload.wikimedia.org/wikipedia/commons/5/55/VAZ-2108_Riga_2017_%2835129274611%29.jpg"
    url_black = "https://upload.wikimedia.org/wikipedia/commons/d/dc/%C5%81ada_Samara_2108.jpg"
    url_blue_long = "https://upload.wikimedia.org/wikipedia/commons/c/c0/1990_Lada_Samara_1500S_%289534586433%29.jpg"
    url_cream_long = "https://upload.wikimedia.org/wikipedia/commons/9/99/Lada_Samara_21083_1500_S_1993_%2843745299782%29.jpg"
    url_grey_blue = "https://upload.wikimedia.org/wikipedia/commons/8/84/Lada_Samara_-_3_door_version.jpg"

    lada = next((b for b in data["brands"] if b["id"] == "lada"), None)
    if not lada:
        return
    m2108 = next((m for m in lada["models"] if m["id"] == "lada_2108"), None)
    if not m2108:
        return

    m2108["imageUrl"] = ensure_fast_image(url_blue_long, "lada", "2108_main", "", "Lada Samara 2108")
    m2108["generations"] = [
        {
            "id": "lada_2108_short_wing",
            "name": "Короткое крыло (1984–1991)",
            "imageUrl": ensure_fast_image(url_dark_blue_short, "lada", "2108_short_main", "", "Lada Samara"),
            "summary": {
                "ru": "Ранний выпуск с пластиковой решёткой-«клювом» и участием инженеров Porsche",
                "en": "Early 'short-fender' production co-developed with Porsche"
              },
            "variants": [
                {
                    "id": "lada_2108_early_hatch",
                    "bodyType": {"ru": "Хэтчбек 3-дв. (ранний)", "en": "Early 3-door Hatchback"},
                    "imageUrl": ensure_fast_image(url_dark_blue_short, "lada", "2108_short_var", "", "Lada Samara"),
                    "details": {
                        "ru": "Первые серии 2108 с характерной пластиковой «клювообразной» решёткой радиатора и карбюраторными моторами 1.1–1.5.",
                        "en": "Early 2108 featuring the signature beak grille and 1.1L–1.5L carbureted engines."
                    },
                    "engines": ["1.1L I4 21081 (54 л.с.)", "1.3L I4 2108 (64 л.с.)", "1.5L I4 21083 (72 л.с.)"],
                    "drivetrains": [{"ru": "Передний", "en": "FWD"}],
                    "colors": [
                        {"id": "dark_blue", "name": {"ru": "Тёмно-синий", "en": "Dark Blue"}, "hex": "#1B2E4E", "imageUrl": ensure_fast_image(url_dark_blue_short, "lada", "2108_s_dblue", "", "")},
                        {"id": "sky_blue", "name": {"ru": "Голубой", "en": "Sky Blue"}, "hex": "#5E8EBA", "imageUrl": ensure_fast_image(url_sky_blue_short, "lada", "2108_s_sblue", "", "")},
                        {"id": "white", "name": {"ru": "Белый", "en": "White"}, "hex": "#ECEEEB", "imageUrl": ensure_fast_image(url_white_short, "lada", "2108_s_white", "", "")},
                        {"id": "black", "name": {"ru": "Чёрный", "en": "Black"}, "hex": "#16181A", "imageUrl": ensure_fast_image(url_black, "lada", "2108_black", "", "")}
                    ]
                }
            ]
        },
        {
            "id": "lada_2108_long_wing",
            "name": "Длинное крыло (1991–2003)",
            "imageUrl": ensure_fast_image(url_blue_long, "lada", "2108_long_main", "", "Lada Samara"),
            "summary": {
                "ru": "Полноразмерные передние крылья, металлический капот и инжектор 21083i",
                "en": "Updated long-fender front end and optional 1.5L fuel injection"
            },
            "variants": [
                {
                    "id": "lada_2108_late_hatch",
                    "bodyType": {"ru": "Хэтчбек 3-дв. (поздний)", "en": "Late 3-door Hatchback"},
                    "imageUrl": ensure_fast_image(url_blue_long, "lada", "2108_long_var", "", "Lada Samara"),
                    "details": {
                        "ru": "Полноценные длинные крылья, металлический капот до решётки и более мощный инжекторный 1.5.",
                        "en": "Full-length front fenders, revised grille, and 78 hp fuel-injected 1.5L engine."
                    },
                    "engines": ["1.3L I4 (64 л.с.)", "1.5L Карбюратор (72 л.с.)", "1.5L Инжектор 21083i (78 л.с.)"],
                    "drivetrains": [{"ru": "Передний", "en": "FWD"}],
                    "colors": [
                        {"id": "blue", "name": {"ru": "Ярко-синий", "en": "Bright Blue"}, "hex": "#1B6BB0", "imageUrl": ensure_fast_image(url_blue_long, "lada", "2108_l_blue", "", "")},
                        {"id": "cream_white", "name": {"ru": "Светло-бежевый", "en": "Cream White"}, "hex": "#DFD7C4", "imageUrl": ensure_fast_image(url_cream_long, "lada", "2108_l_cream", "", "")},
                        {"id": "grey_blue", "name": {"ru": "Серо-голубой", "en": "Steel Blue"}, "hex": "#7D90A4", "imageUrl": ensure_fast_image(url_grey_blue, "lada", "2108_l_greyblue", "", "")},
                        {"id": "black", "name": {"ru": "Чёрный", "en": "Black"}, "hex": "#16181A", "imageUrl": ensure_fast_image(url_black, "lada", "2108_black", "", "")}
                    ]
                }
            ]
        }
    ]


# Формат: (brand_id, model_id, model_name, wiki_title, summary_ru, summary_en, gen_name, body_ru, body_en, details_ru, details_en, engines, drives_ru_en, colors_list)
NEW_MODELS = [
    # --- AUDI ---
    ("audi", "audi_quattro", "Quattro (B2)", "Audi_Quattro", "Легенда ралли группы B и прародитель системы quattro (1980–1991)", "Group B rally icon that pioneered AWD in road cars (1980–1991)", "B2 (1980–1991)", "Купе", "Coupe", "Рядный 5-цилиндровый турбомотор с неповторимым звуком и постоянный полный привод.", "Iconic 5-cylinder turbo soundtrack paired with permanent mechanical quattro.", ["2.1L Turbo I5 (200 л.с.)", "2.2L 20V Turbo (220 л.с.)"], [("Полный quattro", "AWD quattro")], [("tornado_red", "Tornado Red", "#B51E24"), ("alpine_white", "Alpine White", "#EFEFEF"), ("black", "Black", "#16181A")]),
    ("audi", "audi_rs6", "RS6 Avant", "Audi_RS_6", "Культовый сверхбыстрый полноприводный универсал (с 2002 года)", "Cult high-performance AWD super-estate (since 2002)", "C8 (с 2019)", "Универсал (Avant)", "Avant Wagon", "4.0 V8 би-турбо на 600–630 л.с., расширенные на 8 см арки и динамика суперкара.", "600–630 hp twin-turbo V8 wrapped in widebody practical estate styling.", ["4.0L Twin-Turbo V8 (600 л.с.)", "4.0L V8 Performance (630 л.с.)"], [("Полный quattro", "AWD quattro")], [("nardo_grey", "Nardo Grey", "#7D8286"), ("mythos_black", "Mythos Black", "#16181A"), ("tango_red", "Tango Red", "#B51E24")]),
    ("audi", "audi_a4", "A4 / S4 / RS4", "Audi_A4", "Ключевой седан и универсал среднего класса Audi (с 1994)", "Core compact executive sedan and Avant (since 1994)", "B8 / B9 (2007–2024)", "Седан / Avant", "Sedan / Avant", "Продольная компоновка, легендарный полный привод quattro и заряженный RS4 Avant.", "Longitudinal chassis, signature quattro traction, and ferocious RS4 Avant.", ["2.0L TFSI (249 л.с.)", "3.0L V6 S4 (354 л.с.)", "2.9L Biturbo RS4 (450 л.с.)"], [("Полный quattro", "AWD quattro"), ("Передний", "FWD")], [("navarra_blue", "Navarra Blue", "#1B3F7A"), ("glacier_white", "Glacier White", "#EFEFEF")]),
    ("audi", "audi_a6", "A6", "Audi_A6", "Популярный бизнес-седан и универсал с технологичной кабиной (с 1994)", "Executive business sedan and Avant (since 1994)", "C7 / C8 (2011–2024)", "Седан", "Sedan", "Эталонный комфорт на автобанах с широкой гаммой V6 TDI и TFSI.", "Autobahn cruiser combining quiet luxury with V6 TDI and TFSI power.", ["2.0L TFSI (245 л.с.)", "3.0L V6 TDI (249–286 л.с.)", "3.0L V6 TFSI (340 л.с.)"], [("Полный quattro", "AWD quattro")], [("firmament_blue", "Firmament Blue", "#1B2E4E"), ("floret_silver", "Floret Silver", "#BDC2C6")]),
    ("audi", "audi_tt_rs", "TT / TT RS", "Audi_TT", "Стильное компактное купе с 5-цилиндровым турбомотором (1998–2023)", "Design-icon compact coupe topped by the 5-cylinder TT RS (1998–2023)", "8S (2014–2023)", "Купе", "Coupe", "Виртуальная приборка перед глазами и 400-сильный 2.5 TFSI, звучащий как мини-R8.", "Virtual Cockpit focus and a 400 hp 2.5L 5-cylinder sounding like a baby R8.", ["2.0L TFSI (230 л.с.)", "2.5L Turbo I5 TT RS (400 л.с.)"], [("Полный quattro", "AWD quattro")], [("turbo_blue", "Turbo Blue", "#1E78B8"), ("kyalami_green", "Kyalami Green", "#5DA82E"), ("nardo_grey", "Nardo Grey", "#7D8286")]),
    ("audi", "audi_q7", "Q7", "Audi_Q7", "Крупный семейный полноприводный кроссовер с V6 и легендарным V12 TDI (с 2005)", "Full-size 3-row luxury SUV, once offered with a 6.0L V12 TDI (since 2005)", "4M (с 2015)", "Кроссовер", "SUV", "Пневмоподвеска, подруливающая задняя ось и тишина в дальних поездках.", "Air suspension, rear-wheel steering, and effortless long-distance comfort.", ["3.0L V6 TDI (249 л.с.)", "3.0L V6 TFSI (340 л.с.)", "4.0L V8 TDI SQ7 (435 л.с.)"], [("Полный quattro", "AWD quattro")], [("orca_black", "Orca Black", "#16181A"), ("carrara_white", "Carrara White", "#EFEFEF")]),

    # --- BMW ---
    ("bmw", "bmw_3_series", "3 Series (E30 / E90)", "BMW_3_Series", "Главная драйверская модель BMW всех времён (с 1975 года)", "BMW's definitive sport sedan benchmark (since 1975)", "E30 / E90 / G20", "Седан", "Sedan", "Идеальная развесовка 50:50, задний привод и острое шасси в каждом поколении.", "Benchmark 50:50 chassis balance and driver engagement across generations.", ["2.0L Turbo 320i (184 л.с.)", "3.0L I6 330i (258 л.с.)", "3.0L Turbo M340i (374 л.с.)"], [("Задний", "RWD"), ("Полный xDrive", "AWD xDrive")], [("estoril_blue", "Estoril Blue", "#1B56A8"), ("alpine_white", "Alpine White", "#EFEFEF"), ("black_sapphire", "Black Sapphire", "#16181A")]),
    ("bmw", "bmw_5_series", "5 Series (E34 / E60 / G30)", "BMW_5_Series", "Легендарный бизнес-седан с характером спорткара (с 1972)", "Iconic executive sports sedan (since 1972)", "E34 / E60 / G30", "Седан", "Sedan", "От классической «тридцатьчетвёрки» до атмосферного V10 в E60 и новейших версий.", "From classic E34 poise to modern executive tech.", ["2.5L I6 M50 (192 л.с.)", "3.0L Diesel 530d (249 л.с.)", "3.0L Turbo 540i (340 л.с.)"], [("Задний", "RWD"), ("Полный xDrive", "AWD xDrive")], [("oxford_green", "Oxford Green", "#1D3B2C"), ("carbon_black", "Carbon Black", "#1A2029")]),
    ("bmw", "bmw_m4", "M4", "BMW_M4", "Двухдверное спорткупе от подразделения BMW M (с 2014)", "Two-door performance coupe by BMW M (since 2014)", "F82 / G82 (с 2014)", "Купе", "Coupe", "Рядная би-турбо «шестёрка» S55/S58 мощностью до 510–550 л.с. и карбоновая крыша.", "Twin-turbo S55/S58 inline-six up to 550 hp with carbon-fiber roof.", ["3.0L Twin-Turbo S55 (431 л.с.)", "3.0L Twin-Turbo S58 Competition (510 л.с.)"], [("Задний", "RWD"), ("Полный M xDrive", "AWD M xDrive")], [("isle_of_man_green", "Isle of Man Green", "#1E4B3B"), ("austin_yellow", "Austin Yellow", "#C8A428"), ("sao_paulo_yellow", "Sao Paulo Yellow", "#D4D238")]),
    ("bmw", "bmw_x5", "X5", "BMW_X5", "Основатель класса спортивных кроссоверов SAV (с 1999 года)", "Pioneer of the sporty luxury SUV segment (since 1999)", "E53 / E70 / G05", "Кроссовер", "SUV", "От культового E53 4.8is до ураганного X5 M Competition на 625 л.с.", "From the classic E53 4.8is to the 625 hp X5 M Competition.", ["3.0L Diesel 30d (249 л.с.)", "4.4L Twin-Turbo V8 M50i (530 л.с.)", "4.4L V8 X5 M (625 л.с.)"], [("Полный xDrive", "AWD xDrive")], [("black_sapphire", "Black Sapphire", "#16181A"), ("manhattan_green", "Manhattan Green", "#4E5B52"), ("mineral_white", "Mineral White", "#EFEFEF")]),
    ("bmw", "bmw_7_series", "7 Series (E38)", "BMW_7_Series_(E38)", "Один из самых красивых представительских седанов 90-х (1994–2001)", "Widely admired as one of the sharpest 90s flagship sedans (1994–2001)", "E38 (1994–2001)", "Седан", "Sedan", "Легенда фильма «Бумер» и «Перевозчик» с атмосферным 4.4 V8 и 5.4 V12.", "Timeless proportions paired with silky 4.4L V8 and 5.4L V12 engines.", ["2.8L I6 728i (193 л.с.)", "4.4L V8 740i (286 л.с.)", "5.4L V12 750i (326 л.с.)"], [("Задний", "RWD")], [("cosmos_black", "Cosmos Black", "#16181A"), ("oxford_green", "Oxford Green", "#1D3B2C")]),

    # --- MERCEDES-BENZ ---
    ("mercedes", "mb_g_class", "G-Class (Гелендваген)", "Mercedes-Benz_G-Class", "Культовый угловатый внедорожник с тремя блокировками (с 1979)", "Iconic boxy off-roader with triple locking differentials (since 1979)", "W463 / W463A (с 1990)", "Внедорожник", "SUV", "От утилитарного армейского вездехода до статуса люкс-иконы G63 AMG (585 л.с.).", "Military-bred chassis evolved into the twin-turbo V8 G63 AMG icon.", ["3.0L Diesel G400d (330 л.с.)", "4.0L Biturbo G500 (422 л.с.)", "4.0L Biturbo G63 AMG (585 л.с.)"], [("Постоянный полный 4x4", "Permanent 4WD")], [("obsidian_black", "Obsidian Black", "#16181A"), ("emerald_green", "Emerald Green", "#1B3F31"), ("polar_white", "Polar White", "#EFEFEF")]),
    ("mercedes", "mb_s_class_w140", "S-Class (W140 / W222)", "Mercedes-Benz_W140", "Эталонный представительский седан — легендарный «Кабан» и его наследники", "Flagship luxury benchmark from the legendary W140 'Kaban' onward", "W140 (1991–1998)", "Седан", "Sedan", "Двойные стёкла, доводчики дверей, пневмо-антенны и монументальный 6.0 V12.", "Double-pane glass, soft-close doors, and monumental 6.0L V12.", ["3.2L I6 S320 (231 л.с.)", "5.0L V8 S500 (320 л.с.)", "6.0L V12 S600 (394 л.с.)"], [("Задний", "RWD")], [("obsidian_black", "Obsidian Black", "#16181A"), ("brilliant_silver", "Brilliant Silver", "#C0C5C8")]),
    ("mercedes", "mb_c63_amg", "C-Class / C63 AMG", "Mercedes-AMG_C_63", "Компактный седан и знаменитый 6.2-литровый «мускул-кар в костюме» W204", "Compact executive icon famous for the 6.2L NA V8 W204 C63 AMG", "W204 C63 (2008–2015)", "Седан / Купе", "Sedan / Coupe", "Огромный атмосферный 6.2 V8 M156 ручной сборки с громовым выхлопом.", "Hand-built 6.2L naturally aspirated V8 delivering ferocious soundtrack.", ["6.2L NA V8 M156 (457 л.с.)", "6.2L V8 Edition 507 (507 л.с.)"], [("Задний", "RWD")], [("iridium_silver", "Iridium Silver", "#BDC2C6"), ("polar_white", "Polar White", "#EFEFEF"), ("obsidian_black", "Obsidian Black", "#16181A")]),
    ("mercedes", "mb_cls", "CLS-Class", "Mercedes-Benz_CLS", "Основатель жанра четырёхдверных купе (с 2004 года)", "Originator of the sleek four-door coupe segment (since 2004)", "C218 / C257", "Четырёхдверное купе", "4-door Coupe", "Безрамочные двери, ниспадающая линия крыши и ураганные версии CLS 63 AMG.", "Frameless doors, sweeping roofline, and 557+ hp AMG trims.", ["3.0L Diesel CLS 350d (258 л.с.)", "5.5L Biturbo CLS 63 AMG (557 л.с.)"], [("Задний", "RWD"), ("Полный 4MATIC", "AWD 4MATIC")], [("obsidian_black", "Obsidian Black", "#16181A"), ("selenite_grey", "Selenite Grey", "#5E6266")]),
    ("mercedes", "mb_sls_amg", "SLS AMG", "Mercedes-Benz_SLS_AMG", "Современный наследник легендарного 300SL «Крыло чайки» (2010–2014)", "Modern gullwing heir to the classic 300SL (2010–2014)", "C197 (2010–2014)", "Купе (Gullwing)", "Gullwing Coupe", "Двери-крылья чайки, длинный капот и 6.2 V8 с сухим картером (571–631 л.с.).", "Gullwing doors, long hood, and dry-sump 6.2L NA V8.", ["6.2L NA V8 M159 (571 л.с.)", "6.2L V8 Black Series (631 л.с.)"], [("Задний", "RWD")], [("alamite_silver", "AMG Alubeam Silver", "#B7BCC0"), ("solarbeam_yellow", "AMG Solarbeam Yellow", "#DEC022")]),

    # --- PORSCHE ---
    ("porsche", "porsche_cayenne", "Cayenne", "Porsche_Cayenne", "Спортивный кроссовер, спасший Porsche и ставший мировым хитом (с 2002)", "The performance SUV that saved Porsche (since 2002)", "E3 (с 2017)", "Кроссовер", "SUV", "Отточенная рулёжка уровня спорткара в большом 5-местном кроссовере.", "Sports-car steering precision wrapped in a capable luxury SUV.", ["3.0L V6 Turbo (340 л.с.)", "4.0L Twin-Turbo V8 Turbo (550 л.с.)", "4.0L V8 Turbo GT (659 л.с.)"], [("Полный", "AWD")], [("carrara_white", "Carrara White", "#EFEFEF"), ("jet_black", "Jet Black", "#16181A"), ("carmine_red", "Carmine Red", "#9E1622")]),
    ("porsche", "porsche_panamera", "Panamera", "Porsche_Panamera", "Спортивный гран-туризмо фастбэк для всей семьи (с 2009)", "Four-door sports grand tourer fastback (since 2009)", "971 (2016–2023)", "Лифтбек", "Liftback", "Пневмоподвеска, выдвижное составное антикрыло у Turbo и рекордная скорость на трассе.", "Air suspension, unfolding Turbo wing, and supercar highway pace.", ["2.9L Biturbo V6 4S (440 л.с.)", "4.0L Biturbo V8 Turbo S (630 л.с.)"], [("Полный", "AWD")], [("volcano_grey", "Volcano Grey", "#54585C"), ("carrara_white", "Carrara White", "#EFEFEF")]),
    ("porsche", "porsche_cayman", "718 Cayman / Boxster", "Porsche_718_Cayman", "Среднемоторный компактный спорткар с эталонным балансом (с 1996)", "Mid-engine handling benchmark (since 1996)", "982 / 718 (с 2016)", "Купе", "Coupe", "Мотор ровно за спиной даёт идеальную развесовку, особенно на 4.0-литровом GT4 RS.", "Mid-mounted engine delivers sublime balance, topped by the 500 hp GT4 RS.", ["2.0L Turbo Flat-4 (300 л.с.)", "4.0L NA Flat-6 GTS / GT4 (400–500 л.с.)"], [("Задний", "RWD")], [("racing_yellow", "Racing Yellow", "#E0B91E"), ("miami_blue", "Miami Blue", "#1B8EB8")]),
    ("porsche", "porsche_taycan", "Taycan", "Porsche_Taycan", "Первый серийный электроспорткар Porsche на 800-вольтовой архитектуре (с 2019)", "Porsche's 800-volt electric sports sedan (since 2019)", "J1 (с 2019)", "Седан / Cross Turismo", "Sedan", "Двухступенчатый редуктор сзади и до 761–1034 л.с. в версиях Turbo S / GT.", "Two-speed rear transmission and repeatable launch performance.", ["4S (530 л.с.)", "Turbo S (761 л.с.)", "Turbo GT (1034 л.с.)"], [("Полный", "AWD")], [("frozen_blue", "Frozen Blue", "#9BB5C8"), ("white", "White", "#EFEFEF")]),
    ("porsche", "porsche_carrera_gt", "Carrera GT", "Porsche_Carrera_GT", "Культовый аналоговый гиперкар с формульным V10 и механикой (2003–2007)", "Iconic analog V10 supercar with a wooden-knob 6-speed manual (2003–2007)", "980 (2003–2007)", "Родстер-тарга", "Roadster / Targa", "5.7-литровый атмосферный V10 из Ле-Мана и ручка КПП из бука/бальзы.", "Le Mans-derived 5.7L NA V10 paired with a birch-wood shift knob.", ["5.7L NA V10 (612 л.с.)"], [("Задний", "RWD")], [("gt_silver", "GT Silver", "#A9AEB2"), ("fayence_yellow", "Fayence Yellow", "#DEC022")]),

    # --- CHEVROLET ---
    ("chevrolet", "chevrolet_camaro", "Camaro", "Chevrolet_Camaro", "Знаменитый американский маслкар — вечный соперник Ford Mustang (с 1966)", "Iconic American muscle car rival to the Mustang (since 1966)", "V / VI (2009–2024)", "Купе", "Coupe", "Прославлен как Бамблби, а в 6-м поколении получил шасси Alpha и 650-сильный ZL1.", "Famed globally and evolved into the sharp Alpha-platform 650 hp ZL1.", ["3.6L V6 (335 л.с.)", "6.2L V8 SS (455 л.с.)", "6.2L Supercharged ZL1 (650 л.с.)"], [("Задний", "RWD")], [("bright_yellow", "Bright Yellow", "#E0B91E"), ("black", "Black", "#16181A"), ("red_hot", "Red Hot", "#B51E24")]),
    ("chevrolet", "chevrolet_tahoe", "Tahoe", "Chevrolet_Tahoe", "Монументальный полноразмерный рамный внедорожник с V8 (с 1995)", "Full-size body-on-frame American V8 SUV (since 1995)", "IV / V (с 2014)", "Внедорожник", "SUV", "Три полноценных ряда сидений, тяговитые атмосферные V8 и несокрушимая рама.", "Three full rows, rugged frame, and classic 5.3L/6.2L V8 torque.", ["5.3L EcoTec3 V8 (355 л.с.)", "6.2L EcoTec3 V8 (420 л.с.)"], [("Полный 4WD", "4WD")], [("black", "Black", "#16181A"), ("summit_white", "Summit White", "#EFEFEF")]),
    ("chevrolet", "chevrolet_impala", "Impala (1967)", "Chevrolet_Impala", "Легенда американской классики, особенно кузов 1967 года", "Classic American full-size icon, famed for the 1967 Hardtop", "IV (1965–1970)", "Хардтоп-седан / Купе", "Hardtop Sedan", "Культовый силуэт 60-х, хромированные бамперы и урчание классического Big Block V8.", "Timeless 60s proportions, chrome trim, and classic American V8 rumble.", ["5.4L V8 327 (275 л.с.)", "7.0L V8 427 (385 л.с.)"], [("Задний", "RWD")], [("black", "Tuxedo Black", "#16181A"), ("marina_blue", "Marina Blue", "#2A588C")]),

    # --- DODGE ---
    ("dodge", "dodge_challenger", "Challenger", "Dodge_Challenger", "Классический ретро-маслкар до 1025 л.с. в версии Demon 170 (2008–2023)", "Retro-styled modern muscle icon culminating in the 1,025 hp Demon 170", "III / LC (2008–2023)", "Купе", "Coupe", "Агрессивная 4-глазая классика 70-х в паре с могучими HEMI V8 и компрессорным Hellcat.", "1970-inspired stance housing thunderous 6.4L Scat Pack and 717+ hp Hellcat V8s.", ["3.6L V6 (305 л.с.)", "5.7L / 6.4L HEMI V8 (375–485 л.с.)", "6.2L Hellcat / Redeye (717–797 л.с.)"], [("Задний", "RWD"), ("Полный (GT AWD)", "AWD")], [("plum_crazy", "Plum Crazy Purple", "#542878"), ("torred", "TorRed", "#C21E24"), ("pitch_black", "Pitch Black", "#16181A")]),
    ("dodge", "dodge_charger", "Charger", "Dodge_Charger", "Самый мощный и громкий четырёхдверный масл-седан мира (2006–2023)", "Four-door American muscle sedan topping out at 797 hp Redeye", "LD (2011–2023)", "Седан", "Sedan", "Практичность 5-местного седана с характером и скоростью драг-кара Hellcat.", "Family-sized 4-door convenience armed with supercharged Hellcat V8 fury.", ["5.7L / 6.4L HEMI V8 (370–485 л.с.)", "6.2L Hellcat (717–797 л.с.)"], [("Задний", "RWD")], [("f8_green", "F8 Green", "#2A3F31"), ("pitch_black", "Pitch Black", "#16181A"), ("white_knuckle", "White Knuckle", "#EFEFEF")]),
    ("dodge", "dodge_viper", "Viper", "Dodge_Viper", "Бескомпромиссный суперкар с огромным 8.4-литровым V10 и строго МКПП (1992–2017)", "Raw V10 manual-only American supercar legend (1992–2017)", "VX / Gen V (2013–2017)", "Купе", "Coupe", "Гигантский 8.4 V10, длинный капот и выхлоп по бокам кузова.", "Massive 8.4L naturally aspirated V10, side exhaust pipes, and 6-speed manual.", ["8.4L NA V10 (645 л.с.)"], [("Задний", "RWD")], [("viper_red", "Adrenaline Red", "#C21E24"), ("gts_blue", "GTS Blue", "#1B4E96")]),

    # --- DAEWOO ---
    ("daewoo", "daewoo_lanos", "Lanos", "Daewoo_Lanos", "Популярный народный седан и хэтчбек, спроектированный Джорджетто Джуджаро (1997–2017)", "Popular Giugiaro-styled budget sedan and hatchback (1997–2017)", "T100 / T150 (1997–2017)", "Седан / Хэтчбек", "Sedan / Hatchback", "Простая конструкция, дешёвое обслуживание и миллионы километров по дорогам СНГ.", "Simple mechanics and durable everyday reliability across Eastern Europe.", ["1.3L I4 (75 л.с.)", "1.5L I4 (86 л.с.)", "1.6L 16V (106 л.с.)"], [("Передний", "FWD")], [("silver", "Серебристый", "Silver", "#BDC2C6"), ("dark_blue", "Тёмно-синий", "Dark Blue", "#1B335E")]),
    ("daewoo", "daewoo_gentra", "Gentra (Lacetti)", "Daewoo_Lacetti", "Комфортный С-класс с независимой задней подвеской (2013–2024)", "Comfortable C-segment sedan featuring multi-link rear suspension (2013–2024)", "J200 (2013–2024)", "Седан", "Sedan", "Удачное сочетание кузова Lacetti, просторного салона и цепного мотора 1.5.", "Lacetti proportions paired with a roomy cabin and chain-driven 1.5L engine.", ["1.5L 16V DOHC (107 л.с.)"], [("Передний", "FWD")], [("white", "Молочно-белый", "Milky White", "#EFEFEF"), ("black", "Чёрный", "Black", "#16181A")]),
    ("daewoo", "daewoo_espero", "Espero", "Daewoo_Espero", "Бизнес-седан 90-х с дизайном от студии Bertone (1990–1999)", "1990s executive sedan styled by Bertone (1990–1999)", "Espero (1990–1999)", "Седан", "Sedan", "Стремительный клиновидный профиль Bertone, скрытые стойки и богатая для 90-х комплектация.", "Sleek Bertone wedge profile, hidden pillars, and rich 90s equipment.", ["1.5L 16V (90 л.с.)", "2.0L I4 C20LE (105 л.с.)"], [("Передний", "FWD")], [("dark_green", "Тёмно-зелёный", "Dark Green", "#1E3F31"), ("burgundy", "Бордовый", "Burgundy", "#6E1D28")]),

    # --- SKODA ---
    ("skoda", "skoda_superb", "Superb", "Škoda_Superb", "Флагманский лифтбек и универсал с рекордным простором сзади (с 2001)", "Flagship executive liftback and estate with limousine-like rear legroom (since 2001)", "III / B8 (2015–2023)", "Лифтбек / Универсал", "Liftback / Combi", "Зонтики в дверях, огромный запас места для ног и версия 280 л.с. 4x4.", "Umbrellas in the doors, cavernous rear space, and 280 hp 4x4 option.", ["1.4L / 1.5L TSI (150 л.с.)", "2.0L TSI 4x4 (280 л.с.)"], [("Передний", "FWD"), ("Полный 4x4", "AWD 4x4")], [("moon_white", "Moon White", "#EFEFEF"), ("magic_black", "Magic Black", "#16181A")]),
    ("skoda", "skoda_kodiaq", "Kodiaq", "Škoda_Kodiaq", "Большой 5/7-местный семейный кроссовер Skoda (с 2016 года)", "Spacious 5- or 7-seat family SUV (since 2016)", "I / NS7 (2016–2024)", "Кроссовер", "SUV", "Фирменная эргономика Simply Clever, защита кромок дверей и тяговитые моторы TSI/TDI.", "Simply Clever family practicality with pop-out door protectors and AWD.", ["1.4L TSI (150 л.с.)", "2.0L TSI (180 л.с.)", "2.0L TDI (150–200 л.с.)"], [("Передний", "FWD"), ("Полный 4x4", "AWD 4x4")], [("quartz_grey", "Quartz Grey", "#5E6266"), ("lava_blue", "Lava Blue", "#2A586E")]),
    ("skoda", "skoda_rapid", "Rapid", "Škoda_Rapid_(2012)", "Надёжный и практичный городской лифтбек (2012–2023)", "Practical compact liftback with huge boot (2012–2023)", "I / NH3 (2012–2023)", "Лифтбек", "Liftback", "Пятая дверь открывается целиком со стеклом, багажник 530 л и ресурсный 1.6 MPI.", "Wide tailgate opening, 530L boot, and proven 1.6L MPI / 1.4L TSI engines.", ["1.6L MPI (90–110 л.с.)", "1.4L TSI (125 л.с.)"], [("Передний", "FWD")], [("candy_white", "Candy White", "#EFEFEF"), ("steel_grey", "Steel Grey", "#7D8286")]),

    # --- TOYOTA ---
    ("toyota", "toyota_camry", "Camry", "Toyota_Camry", "Культовый бизнес-седан, символ комфорта и ликвидности (с 1982)", "World-famous mid-size sedan synonymous with comfort and reliability (since 1982)", "XV40 / XV70", "Седан", "Sedan", "От неубиваемой «сороковки» с 3.5 V6 до современной XV70 на платформе TNGA.", "From bulletproof V6 XV40s to sleek TNGA-based XV70 sedans.", ["2.4L / 2.5L I4 (167–200 л.с.)", "3.5L V6 2GR-FE (249–277 л.с.)"], [("Передний", "FWD")], [("pearl_white", "White Pearl", "#F1F3F1"), ("attitude_black", "Attitude Black", "#16181A")]),
    ("toyota", "toyota_mark_ii", "Mark II", "Toyota_Mark_II", "Легенда японского правого руля и культуры JZX (1968–2004)", "Iconic JDM rear-drive sedan famed for the JZ inline-six (1968–2004)", "X90 / X100 (1992–2000)", "Седан", "Sedan", "Знаменитые 1JZ-GE и турбированный 280-сильный 1JZ-GTE Tourer V!", "Legendary 1JZ-GE and 280 hp turbo 1JZ-GTE Tourer V.", ["2.5L I6 1JZ-GE (180–200 л.с.)", "2.5L Turbo 1JZ-GTE Tourer V (280 л.с.)"], [("Задний", "RWD")], [("super_white", "Super White", "#EFEFEF"), ("dark_green", "Dark Green", "#1C3B2E")]),
    ("toyota", "toyota_chaser", "Chaser", "Toyota_Chaser", "Спортивный брат Mark II — любимец уличного дрифта (1977–2001)", "Sporty JZX sibling to the Mark II beloved by drifters (1977–2001)", "X100 (1996–2001)", "Седан", "Sedan", "Суровый хищный передок «сотого» Чайзера и легендарный 1JZ-GTE VVT-i.", "Aggressive JZX100 Tourer V styling powered by the 1JZ-GTE VVT-i.", ["2.5L I6 1JZ-GE (200 л.с.)", "2.5L Turbo 1JZ-GTE (280 л.с.)"], [("Задний", "RWD")], [("white_pearl", "White Pearl", "#EFEFEF"), ("silver", "Silver", "#BDC2C6")]),
    ("toyota", "toyota_rav4", "RAV4", "Toyota_RAV4", "Основатель класса городских кроссоверов (с 1994 года)", "Creator of the compact crossover SUV class (since 1994)", "XA50 (с 2018)", "Кроссовер", "SUV", "Смелый рубленый дизайн, высокая надёжность и сверхэкономичный гибрид.", "Bold angular design, proven durability, and thrifty hybrid trims.", ["2.0L I4 (149 л.с.)", "2.5L I4 (199 л.с.)", "2.5L Hybrid (222 л.с.)"], [("Передний", "FWD"), ("Полный", "AWD")], [("urban_khaki", "Urban Khaki", "#7A8268"), ("white_pearl", "White Pearl", "#EFEFEF")]),

    # --- VOLKSWAGEN ---
    ("volkswagen", "vw_tiguan", "Tiguan", "Volkswagen_Tiguan", "Самый популярный компактный кроссовер Volkswagen (с 2007)", "Volkswagen's best-selling compact crossover (since 2007)", "II / AD1 (2016–2023)", "Кроссовер", "SUV", "Отличная эргономика, полный привод 4Motion и резвые моторы 2.0 TSI (до 220–320 л.с. в R).", "Sharp ergonomics, 4Motion AWD, and lively 2.0L TSI / Tiguan R trims.", ["1.4L TSI (150 л.с.)", "2.0L TSI (180–220 л.с.)", "2.0L TDI (150 л.с.)"], [("Передний", "FWD"), ("Полный 4Motion", "AWD 4Motion")], [("tungsten_silver", "Tungsten Silver", "#9BA0A4"), ("deep_black", "Deep Black", "#16181A")]),
    ("volkswagen", "vw_polo", "Polo", "Volkswagen_Polo", "Легендарный городской бестселлер и раллийный чемпион (с 1975)", "Enduring urban bestseller and WRC champion nameplate (since 1975)", "VI / AW (с 2017)", "Хэтчбек / Лифтбек", "Hatchback", "Ощущение «маленького Golf» с отличной сборкой и горячей версией Polo GTI (207 л.с.).", "Big-car feel in a nimble package, topped by the 207 hp Polo GTI.", ["1.6L MPI (110 л.с.)", "1.4L TSI (125 л.с.)", "2.0L TSI GTI (207 л.с.)"], [("Передний", "FWD")], [("reef_blue", "Reef Blue", "#1B5EA8"), ("pure_white", "Pure White", "#EFEFEF")]),
    ("volkswagen", "vw_transporter", "Transporter / Multivan", "Volkswagen_Transporter", "Культовый «Булли» — икона коммерческих и семейных минивэнов (с 1950)", "Iconic 'Bulli' van and Multivan lineage (since 1950)", "T5 / T6.1 (2003–2024)", "Минивэн / Фургон", "Minivan / Van", "Модульный салон-трансформер, высокий обзор и выносливые дизели TDI.", "Modular family/travel cabin, commanding view, and tough TDI diesels.", ["2.0L TDI (150 л.с.)", "2.0L BiTDI (204 л.с.)"], [("Передний", "FWD"), ("Полный 4Motion", "AWD 4Motion")], [("cherry_red", "Cherry Red / White", "#9E1E24"), ("indi_grey", "Indium Grey", "#5E6266")]),

    # --- ДРУГИЕ МАРКИ ДЛЯ ЗАПОЛНЕНИЯ ТОП-3 ---
    ("mitsubishi", "mitsubishi_eclipse", "Eclipse", "Mitsubishi_Eclipse", "Спортивное купе 90-х из первого «Форсажа» (1989–2011)", "90s sport coupe made famous by Fast & Furious (1989–2011)", "2G (1995–1999)", "Купе", "Coupe", "Обтекаемый силуэт, турбомотор 4G63T на версиях GS-T / GSX и полный привод на GSX.", "Sleek 90s coupe housing the 4G63T turbo and AWD in GSX trim.", ["2.0L 420A (140 л.с.)", "2.0L Turbo 4G63T GSX (210 л.с.)"], [("Передний", "FWD"), ("Полный (GSX)", "AWD (GSX)")], [("lime_green", "Lime Green", "#5DA82E"), ("barcelona_red", "Barcelona Red", "#B51E24")]),
    ("mitsubishi", "mitsubishi_galant", "Galant (VR-4)", "Mitsubishi_Galant", "Злой «акулий» седан и редкий полноприводный VR-4 (1996–2003)", "Shark-nosed 8th-gen sedan famed for the twin-turbo VR-4 (1996–2003)", "VIII / EA (1996–2003)", "Седан", "Sedan", "Хищный обратный наклон решётки радиатора и 2.5 V6 би-турбо на 280 л.с. в версии VR-4.", "Predatory shark-nose grille and 280 hp 2.5L twin-turbo V6 VR-4.", ["2.0L / 2.4L I4 (136–150 л.с.)", "2.5L V6 (163 л.с.)", "2.5L Twin-Turbo VR-4 (280 л.с.)"], [("Передний", "FWD"), ("Полный (VR-4)", "AWD (VR-4)")], [("trigger_mauve", "Trigger Mauve", "#4A3E52"), ("pearl_white", "Pearl White", "#EFEFEF")]),
    ("chrysler", "chrysler_crossfire", "Crossfire", "Chrysler_Crossfire", "Стильное заднеприводное спорткупе на базе Mercedes SLK R170 (2003–2007)", "Stylish RWD sport coupe sharing Mercedes SLK R170 hardware (2003–2007)", "ZH (2003–2007)", "Купе", "Coupe", "Ребристый капот, выдвижное крыло и компрессорный 3.2 V6 AMG на версии SRT-6.", "Art-deco ribbed hood and 330 hp AMG-sourced 3.2L supercharged V6 in SRT-6.", ["3.2L V6 (218 л.с.)", "3.2L Supercharged SRT-6 (335 л.с.)"], [("Задний", "RWD")], [("sapphire_silver", "Sapphire Silver", "#9CA6B2"), ("black", "Black", "#16181A")]),
    ("aston_martin", "aston_db5", "DB5", "Aston_Martin_DB5", "Самый знаменитый классический автомобиль агента 007 (1963–1965)", "The iconic James Bond 007 grand tourer (1963–1965)", "DB5 (1963–1965)", "Купе", "Coupe", "Алюминиевый кузов работы Carrozzeria Touring и рядная «шестёрка» 4.0 л.", "Touring Superleggera aluminum bodywork and 4.0L inline-six.", ["4.0L I6 (282 л.с.)"], [("Задний", "RWD")], [("silver_birch", "Silver Birch", "#B7BCC0")]),
    ("bentley", "bentley_flying_spur", "Flying Spur", "Bentley_Flying_Spur", "Роскошный четырёхдверный седан со скоростью 333 км/ч (с 2005)", "Ultra-luxury 207 mph four-door grand tourer (since 2005)", "III (с 2019)", "Седан", "Sedan", "Выдвижная статуэтка Flying B с подсветкой, полный привод и моторы V8 / W12.", "Illuminated Flying B mascot and effortless W12 or V8 power.", ["4.0L Twin-Turbo V8 (550 л.с.)", "6.0L Twin-Turbo W12 (635 л.с.)"], [("Полный", "AWD")], [("onyx", "Onyx Black", "#16181A"), ("glacier_white", "Glacier White", "#EFEFEF")]),
    ("bugatti", "bugatti_eb110", "EB 110", "Bugatti_EB_110", "Суперкар 90-х с четырьмя турбинами и карбоновым шасси (1991–1995)", "90s quad-turbo V12 supercar with carbon-fiber chassis (1991–1995)", "EB110 GT / SS (1991–1995)", "Купе", "Coupe", "3.5-литровый V12 с четырьмя турбинами, 60 клапанов, полный привод и двери-гильотины.", "Quad-turbo 3.5L V12, 60 valves, AWD, and scissor doors.", ["3.5L Quad-Turbo V12 (560–610 л.с.)"], [("Полный", "AWD")], [("bugatti_blue", "Bugatti Blue", "#1B5EA8")]),
    ("ferrari", "ferrari_enzo", "Enzo", "Enzo_Ferrari_(automobile)", "Гиперкар начала 2000-х с технологиями Формулы-1 (2002–2004)", "Early-2000s F1-derived flagship V12 hypercar (2002–2004)", "Enzo (2002–2004)", "Купе", "Coupe", "6.0 атмосферный V12, карбон-керамические тормоза и вклад Михаэля Шумахера в доводку.", "6.0L NA V12, carbon-ceramic brakes, and Michael Schumacher tuning input.", ["6.0L NA V12 (660 л.с.)"], [("Задний", "RWD")], [("rosso_corsa", "Rosso Corsa", "#C81E24"), ("giallo_modena", "Giallo Modena", "#E2BF22")]),
    ("jaguar", "jaguar_xj", "XJ (X351)", "Jaguar_XJ_(X351)", "Флагманский британский представительский седан с алюминиевым кузовом (2009–2019)", "Aluminum-bodied British flagship luxury sedan (2009–2019)", "X351 (2009–2019)", "Седан", "Sedan", "Стремительный силуэт, парящие задние стойки и компрессорный V8 XJR на 550–575 л.с.", "Floating roofline and 550–575 hp supercharged V8 XJR performance.", ["3.0L V6 (340 л.с.)", "5.0L Supercharged V8 XJR (550–575 л.с.)"], [("Задний", "RWD"), ("Полный", "AWD")], [("british_racing_green", "British Racing Green", "#1B3F2E"), ("ultimate_black", "Ultimate Black", "#16181A")]),
    ("jeep", "jeep_cherokee_xj", "Cherokee (XJ)", "Jeep_Cherokee_(XJ)", "Культовый квадратный внедорожник 80–90-х с неубиваемым 4.0 I6 (1984–2001)", "Cult boxy 4x4 famed for the indestructible 4.0L inline-six (1984–2001)", "XJ (1984–2001)", "Внедорожник", "SUV", "Один из первых компактных внедорожников с несущим кузовом и мостами Dana.", "Classic unibody 4x4 icon with Dana solid axles and legendary 4.0L engine.", ["2.5L I4 (125 л.с.)", "4.0L I6 AMC 242 (190 л.с.)"], [("Полный 4x4", "4WD")], [("forest_green", "Forest Green", "#1F3B2E"), ("flame_red", "Flame Red", "#B51E24")]),
    ("land_rover", "lr_discovery", "Discovery", "Land_Rover_Discovery", "Универсальный семейный внедорожник с фирменной ступенчатой крышей (с 1989)", "Versatile family 4x4 famed for its stepped roofline (since 1989)", "IV / L319 (2009–2016)", "Внедорожник", "SUV", "Асимметричная дверь багажника, 7 мест и феноменальная проходимость на пневмоподвеске.", "Asymmetric tailgate, 7-seat versatility, and Terrain Response off-road tech.", ["3.0L V6 Diesel (245 л.с.)", "5.0L V8 (375 л.с.)"], [("Постоянный полный 4WD", "Permanent 4WD")], [("corris_grey", "Corris Grey", "#5E6266"), ("fuji_white", "Fuji White", "#EFEFEF")]),
    ("lexus", "lexus_rx", "RX", "Lexus_RX", "Бестселлер класса премиальных кроссоверов и пионер гибридов (с 1998)", "Bestselling luxury crossover and hybrid pioneer (since 1998)", "IV / AL20 (2015–2022)", "Кроссовер", "SUV", "Острый гранёный дизайн, «парящая» задняя стойка и мягкий комфортный ход.", "Sharp angular styling, floating roof pillar, and trademark Lexus refinement.", ["2.0L Turbo RX300 (238 л.с.)", "3.5L V6 RX350 (300 л.с.)", "3.5L V6 Hybrid RX450h (313 л.с.)"], [("Передний", "FWD"), ("Полный", "AWD")], [("sonic_white", "Sonic White", "#EFEFEF"), ("black", "Caviar Black", "#16181A")]),
    ("mclaren", "mclaren_p1", "P1", "McLaren_P1", "Один из «Святой троицы» гибридных гиперкаров на 916 л.с. (2013–2015)", "Member of the 903 hp hybrid hypercar Holy Trinity (2013–2015)", "P1 (2013–2015)", "Купе", "Coupe", "3.8 V8 би-турбо + электромотор, активное антикрыло и рекордный прижим на треке.", "Twin-turbo 3.8L V8 + electric motor with active aero generating massive downforce.", ["3.8L Twin-Turbo V8 + Hybrid (916 л.с.)"], [("Задний", "RWD")], [("volcano_yellow", "Volcano Yellow", "#DEC022"), ("volcano_orange", "Volcano Orange", "#C84B1D")]),
    ("mini", "mini_clubman", "Clubman", "Mini_Clubman", "Необычный стильный универсал с распашными задними створками (с 2007)", "Quirky shooting-brake estate featuring split rear barn doors (since 2007)", "F54 (2015–2024)", "Универсал", "Estate", "Фирменные двойные двери багажника и версия JCW ALL4 на 306 л.с.", "Signature split barn doors and optional 306 hp ALL4 JCW performance.", ["1.5L Turbo (136 л.с.)", "2.0L Turbo S / JCW (192–306 л.с.)"], [("Передний", "FWD"), ("Полный ALL4", "AWD ALL4")], [("british_racing_green", "British Racing Green", "#1B3F2E"), ("burgundy", "Pure Burgundy", "#5E1D28")]),
    ("rolls_royce", "rolls_ghost", "Ghost", "Rolls-Royce_Ghost", "«Младший» представительский седан марки для тех, кто иногда сам за рулём (с 2009)", "Driver-friendly luxury Rolls-Royce saloon (since 2009)", "II (с 2020)", "Седан", "Sedan", "Минимализм Post Opulence, полный привод и подвеска Planar с демпфером верхнего рычага.", "Post-Opulence minimalism, AWD, and Planar suspension.", ["6.75L Twin-Turbo V12 (571 л.с.)"], [("Полный", "AWD")], [("english_white", "English White", "#EFEFEF"), ("black_diamond", "Black Diamond", "#16181A")]),
    ("seat", "seat_formentor", "Cupra Formentor", "Cupra_Formentor", "Азартный испанский кросс-купе, включая редкую версию VZ5 с мотором от Audi RS3 (с 2020)", "Sporty Spanish coupe-SUV topped by the 5-cylinder Audi-powered VZ5 (since 2020)", "Formentor (с 2020)", "Кроссовер", "SUV", "Хищная внешность и легендарный 2.5 TFSI на 390 л.с. в топ-версии VZ5.", "Sharp design topped by the 390 hp 2.5L 5-cylinder VZ5 flagship.", ["1.5L TSI (150 л.с.)", "2.0L TSI VZ (310 л.с.)", "2.5L Turbo I5 VZ5 (390 л.с.)"], [("Передний", "FWD"), ("Полный 4Drive", "AWD 4Drive")], [("petrol_blue", "Petrol Blue Matte", "#1E3A4A"), ("magnetic_grey", "Magnetic Tech", "#54595E")]),
    ("suzuki", "suzuki_vitara", "Grand Vitara / Vitara", "Suzuki_Vitara", "Выносливый японский компактный внедорожник и кроссовер (с 1988)", "Tough Japanese compact 4x4 and crossover (since 1988)", "Grand Vitara JT (2005–2015)", "Внедорожник 5-дв.", "5-door SUV", "Постоянный полный привод с блокировкой центра и понижающей передачей.", "Full-time 4WD featuring a center diff lock and low-range transfer case.", ["2.0L I4 (140 л.с.)", "2.4L I4 (169 л.с.)", "3.2L V6 (233 л.с.)"], [("Постоянный полный 4x4", "Full-time 4WD")], [("silver", "Silky Silver", "#BDC2C6"), ("bluish_black", "Bluish Black", "#16181A")]),
    ("volvo", "volvo_s60", "S60 / Polestar", "Volvo_S60", "Элегантный скандинавский спортседан с моторами T5/T6 и версией Polestar (с 2000)", "Sleek Scandinavian sport sedan with T5/T6 and Polestar editions (since 2000)", "III / SPA (с 2018)", "Седан", "Sedan", "Скандинавский дизайн, высокий уровень безопасности и до 455 л.с. в Recharge Polestar.", "Clean Scandinavian lines, top safety, and up to 455 hp Polestar hybrid.", ["2.0L T5 (249 л.с.)", "2.0L T8 Polestar (405–455 л.с.)"], [("Передний", "FWD"), ("Полный", "AWD")], [("bursting_blue", "Bursting Blue", "#1B5EA8"), ("crystal_white", "Crystal White", "#EFEFEF")])
]


def main():
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 1. Фиксим 2108 по скринам
    print("=== Fixing LADA 2108 ===")
    fix_lada_2108(data)

    # 2. Добавляем новые модели во все марки
    print("\n=== Adding new models ===")
    brands_map = {b["id"]: b for b in data["brands"]}
    for item in NEW_MODELS:
        (b_id, m_id, m_name, wiki, s_ru, s_en, g_name, b_ru, b_en, d_ru, d_en, engines, drives, cols) = item
        brand = brands_map.get(b_id)
        if not brand:
            continue
        if any(m["id"] == m_id for m in brand["models"]):
            continue

        img_url = ensure_fast_image("", b_id, m_id, wiki, f"{brand['name']} {m_name}")
        if not img_url:
            print(f"[SKIP NO IMG] {brand['name']} {m_name}")
            continue

        brand["models"].append({
            "id": m_id,
            "name": m_name,
            "imageUrl": img_url,
            "summary": {"ru": s_ru, "en": s_en},
            "generations": [{
                "id": f"{m_id}_gen",
                "name": g_name,
                "imageUrl": img_url,
                "summary": {"ru": s_ru, "en": s_en},
                "variants": [{
                    "id": f"{m_id}_var",
                    "bodyType": {"ru": b_ru, "en": b_en},
                    "imageUrl": img_url,
                    "details": {"ru": d_ru, "en": d_en},
                    "engines": engines,
                    "drivetrains": [{"ru": dr, "en": de} for dr, de in drives],
                    "colors": [{"id": c[0], "name": {"ru": c[1], "en": c[2] if len(c) == 4 else c[1]}, "hex": c[-1]} for c in cols]
                }]
            }]
        })
        print(f"[ADDED] {brand['name']} {m_name}")

    # 3. Чиним все оставшиеся 404 / upload.wikimedia.org по всей базе
    print("\n=== Checking & fixing all remaining image URLs ===")
    cache = {}
    for brand in data["brands"]:
        b_id = brand["id"]
        for model in brand["models"]:
            query = f"{brand['name']} {model['name']}"
            def fix_u(u, lbl, q=query):
                if u in cache:
                    return cache[u]
                res = ensure_fast_image(u, b_id, lbl, "", q)
                cache[u] = res
                return res

            model["imageUrl"] = fix_u(model["imageUrl"], model["id"])
            for gen in model["generations"]:
                gen["imageUrl"] = fix_u(gen["imageUrl"], gen["id"])
                for var in gen["variants"]:
                    var["imageUrl"] = fix_u(var["imageUrl"], var["id"])
                    for col in var.get("colors", []):
                        if col.get("imageUrl"):
                            col["imageUrl"] = fix_u(col["imageUrl"], f"{var['id']}_{col['id']}")

    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    total_models = sum(len(b["models"]) for b in data["brands"])
    print(f"\nDONE! Total brands: {len(data['brands'])}, Total models: {total_models}")


if __name__ == "__main__":
    main()
