import json

with open("catalog.json", "r", encoding="utf-8") as f:
    data = json.load(f)

lada = next(b for b in data["brands"] if b["id"] == "lada")
models = {m["id"]: m for m in lada["models"]}

def col(cid, ru, en, hx):
    return {"id": cid, "name": {"ru": ru, "en": en}, "hex": hx}

def drv(ru, en):
    return {"ru": ru, "en": en}

def add_variant(gen, var):
    if not any(v["id"] == var["id"] for v in gen["variants"]):
        gen["variants"].append(var)

def add_gen(model, gen):
    if not any(g["id"] == gen["id"] for g in model["generations"]):
        model["generations"].append(gen)

# 1. Samara 2 -> добавляем 2113 (хэтчбек 3-дв.)
m_samara2 = models.get("lada_2114")
if m_samara2:
    g = m_samara2["generations"][0]
    add_variant(g, {
        "id": "lada_2113_hatch",
        "bodyType": {"ru": "Хэтчбек 3-дв. (2113)", "en": "3-door Hatchback (2113)"},
        "imageUrl": m_samara2["imageUrl"],
        "details": {
            "ru": "Трёхдверная версия Samara 2 — современная «восьмёрка» с обновлённым передком и салоном",
            "en": "Three-door Samara 2 hatchback — modernized successor to the 2108"
        },
        "engines": ["1.5L I4 (78 л.с.)", "1.6L I4 8V (81 л.с.)"],
        "drivetrains": [drv("Передний", "FWD")],
        "colors": [
            col("cosmos", "Космос (чёрный)", "Cosmos Black", "#141619"),
            col("quartz", "Кварц (серый)", "Quartz Grey", "#6F7478"),
            col("snow_queen", "Снежная королева", "Snow Queen Silver", "#D6DADF"),
            col("white_cloud", "Белое облако", "White Cloud", "#F2F4F7"),
        ]
    })

# 2. Niva -> добавляем ВАЗ-2131 (5-дв.) и Chevrolet Niva / 2123 (2002-2020)
m_niva = models.get("lada_niva")
if m_niva:
    g_leg = next((g for g in m_niva["generations"] if g["id"] == "lada_niva_legend"), None)
    if g_leg:
        add_variant(g_leg, {
            "id": "lada_niva_2131_5d",
            "bodyType": {"ru": "Внедорожник 5-дв. (2131)", "en": "5-door SUV (2131)"},
            "imageUrl": g_leg["imageUrl"],
            "details": {
                "ru": "Длиннобазная пятидверная «Нива» с увеличенным на 500 мм колёсным расстоянием и просторным салоном",
                "en": "Long-wheelbase 5-door classic Niva with extra cabin and cargo space"
            },
            "engines": ["1.7L I4 (83 л.с.)"],
            "drivetrains": [drv("Постоянный полный (4WD)", "Permanent 4WD")],
            "colors": [
                col("nessi", "Несси (тёмно-зелёный)", "Nessi Dark Green", "#1F3B2C"),
                col("white", "Белый", "White", "#F2F4F7"),
                col("panther", "Пантера (чёрный)", "Panther Black", "#15171A"),
            ]
        })
    add_gen(m_niva, {
        "id": "lada_niva_2123",
        "name": "ВАЗ-2123 / Chevrolet Niva (2002–2020)",
        "imageUrl": m_niva["imageUrl"],
        "summary": {
            "ru": "Внедорожник второго поколения с постоянным полным приводом и комфортной подвеской",
            "en": "Second-generation compact SUV with permanent 4WD and improved comfort"
        },
        "variants": [{
            "id": "lada_niva_2123_5d",
            "bodyType": {"ru": "Внедорожник 5-дв.", "en": "5-door SUV"},
            "imageUrl": m_niva["imageUrl"],
            "details": {
                "ru": "Дорестайлинговая и рестайлинговая Bertone-версии до возвращения под бренд LADA",
                "en": "Original and Bertone-facelifted 2123 before returning under the LADA badge"
            },
            "engines": ["1.7L I4 (80 л.с.)"],
            "drivetrains": [drv("Постоянный полный (4WD)", "Permanent 4WD")],
            "colors": [
                col("quartz", "Кварц (серый)", "Quartz Grey", "#6C7278"),
                col("sochi", "Сочи (сине-зелёный)", "Sochi Blue-Green", "#274D4A"),
                col("white", "Белый", "White", "#F2F4F7"),
                col("black", "Чёрный", "Black", "#15171A"),
            ]
        }]
    })

# 3. Kalina -> добавляем 1117 (универсал I) и 2194 (обычный универсал II)
m_kalina = models.get("lada_kalina")
if m_kalina:
    g1 = next((g for g in m_kalina["generations"] if g["id"] == "lada_kalina_1"), None)
    if g1:
        add_variant(g1, {
            "id": "lada_kalina_1117_wagon",
            "bodyType": {"ru": "Универсал (1117)", "en": "Wagon (1117)"},
            "imageUrl": g1["imageUrl"],
            "details": {
                "ru": "Компактный и практичный пятидверный универсал первого поколения",
                "en": "Compact and practical first-generation 5-door wagon"
            },
            "engines": ["1.6L I4 8V (81 л.с.)", "1.4L I4 16V (89 л.с.)", "1.6L I4 16V (98 л.с.)"],
            "drivetrains": [drv("Передний", "FWD")],
            "colors": [
                col("muscat", "Мускат (серо-бежевый)", "Muscat Grey-Beige", "#8C877E"),
                col("kalina_red", "Калина (красный)", "Kalina Red", "#A62626"),
                col("risling", "Рислинг (серебристый)", "Risling Silver", "#C5CBD1"),
            ]
        })
    g2 = next((g for g in m_kalina["generations"] if g["id"] == "lada_kalina_2"), None)
    if g2:
        add_variant(g2, {
            "id": "lada_kalina_2_wagon",
            "bodyType": {"ru": "Универсал (2194)", "en": "Wagon (2194)"},
            "imageUrl": g2["imageUrl"],
            "details": {
                "ru": "Обновлённый универсал второго поколения в стандартном дорожном исполнении",
                "en": "Second-generation wagon in standard road trim"
            },
            "engines": ["1.6L I4 8V (87 л.с.)", "1.6L I4 16V (106 л.с.)"],
            "drivetrains": [drv("Передний", "FWD")],
            "colors": [
                col("white_cloud", "Белое облако", "White Cloud", "#F2F4F7"),
                col("blue_planet", "Голубая планета", "Blue Planet", "#1D6FA5"),
                col("magma", "Магма (оранжево-красный)", "Magma Orange", "#D14924"),
            ]
        })

# 4. Granta FL -> разделяем на отдельные кузова
m_granta = models.get("lada_granta")
if m_granta:
    g_fl = next((g for g in m_granta["generations"] if g["id"] == "lada_granta_fl"), None)
    if g_fl:
        v0 = next((v for v in g_fl["variants"] if v["id"] == "lada_granta_fl_sedan"), None)
        if v0:
            v0["bodyType"] = {"ru": "Седан FL", "en": "Sedan FL"}
        fl_bodies = [
            ("lada_granta_fl_liftback", "Лифтбек FL", "Liftback FL", "Спортивный силуэт лифтбека в Х-стиле с удобным большим проёмом багажника", "Sporty X-style liftback with wide tailgate opening"),
            ("lada_granta_fl_hatch", "Хэтчбек FL", "Hatchback FL", "Компактный городской пятидверный хэтчбек (бывшая Kalina II в кузове Granta FL)", "Compact 5-door city hatchback"),
            ("lada_granta_fl_wagon", "Универсал FL", "Wagon FL", "Практичный семейный универсал Granta FL", "Practical family wagon"),
            ("lada_granta_fl_cross", "Универсал Cross FL", "Wagon Cross FL", "Кросс-версия с защитным обвесом и клиренсом 198 мм", "Cross version with body cladding and 198 mm ground clearance"),
        ]
        for vid, bru, ben, dru, den in fl_bodies:
            add_variant(g_fl, {
                "id": vid,
                "bodyType": {"ru": bru, "en": ben},
                "imageUrl": g_fl["imageUrl"],
                "details": {"ru": dru, "en": den},
                "engines": ["1.6L I4 8V (90 л.с.)", "1.6L I4 16V (106 л.с.)"],
                "drivetrains": [drv("Передний", "FWD")],
                "colors": [
                    col("ice_white", "Ледниковый (белый)", "Glacier White", "#F4F6F8"),
                    col("panther", "Пантера (чёрный)", "Panther Black", "#15171A"),
                    col("coriander", "Кориандр (золотисто-коричневый)", "Coriander", "#8A795D"),
                ]
            })

# 5. Largus -> I поколение и FL + Универсал / Cross / Фургон
m_largus = models.get("lada_largus")
if m_largus:
    g_fl = m_largus["generations"][0]
    g_fl["name"] = "Largus FL (с 2021)"
    v_w = next((v for v in g_fl["variants"] if v["id"] == "lada_largus_wagon"), None)
    if v_w:
        v_w["bodyType"] = {"ru": "Универсал FL", "en": "Wagon FL"}
    add_variant(g_fl, {
        "id": "lada_largus_fl_cross",
        "bodyType": {"ru": "Универсал Cross FL", "en": "Wagon Cross FL"},
        "imageUrl": g_fl["imageUrl"],
        "details": {"ru": "Вседорожная 5/7-местная версия с увеличенным клиренсом и пластиковым обвесом", "en": "All-road 5/7-seat Cross version with raised clearance"},
        "engines": ["1.6L I4 16V (106 л.с.)"],
        "drivetrains": [drv("Передний", "FWD")],
        "colors": [
            col("platinum", "Платина (серебристый)", "Platinum Silver", "#B8BEC4"),
            col("ice_white", "Ледниковый (белый)", "Glacier White", "#F4F6F8"),
            col("caramel", "Карамель / Коричневый", "Caramel Brown", "#6E4F3A"),
        ]
    })
    add_variant(g_fl, {
        "id": "lada_largus_fl_van",
        "bodyType": {"ru": "Фургон FL", "en": "Panel Van FL"},
        "imageUrl": g_fl["imageUrl"],
        "details": {"ru": "Коммерческий цельнометаллический фургон с грузовым отсеком объёмом 2540 л", "en": "Commercial panel van with 2540 L cargo volume"},
        "engines": ["1.6L I4 8V (90 л.с.)"],
        "drivetrains": [drv("Передний", "FWD")],
        "colors": [
            col("ice_white", "Ледниковый (белый)", "Glacier White", "#F4F6F8"),
            col("platinum", "Платина (серебристый)", "Platinum Silver", "#B8BEC4"),
        ]
    })
    add_gen(m_largus, {
        "id": "lada_largus_1",
        "name": "I поколение (2012–2021)",
        "imageUrl": m_largus["imageUrl"],
        "summary": {
            "ru": "Дорестайлинговый Largus на платформе B0 с оригинальным оформлением передка",
            "en": "First-generation Largus on the B0 platform"
        },
        "variants": [
            {
                "id": "lada_largus_1_wagon",
                "bodyType": {"ru": "Универсал (5/7 мест)", "en": "Wagon (5/7 seats)"},
                "imageUrl": m_largus["imageUrl"],
                "details": {"ru": "Классический 5- или 7-местный универсал с распашными задними дверями", "en": "Classic 5/7-seat wagon with barn-style rear doors"},
                "engines": ["1.6L I4 8V (84/87 л.с.)", "1.6L I4 16V (102/106 л.с.)"],
                "drivetrains": [drv("Передний", "FWD")],
                "colors": [
                    col("platinum", "Платина", "Platinum Silver", "#B8BEC4"),
                    col("kashemir", "Кашемир", "Cashmere Brown", "#6B5647"),
                    col("white", "Белый", "White", "#F4F6F8"),
                ]
            },
            {
                "id": "lada_largus_1_cross",
                "bodyType": {"ru": "Универсал Cross", "en": "Wagon Cross"},
                "imageUrl": m_largus["imageUrl"],
                "details": {"ru": "Версия повышенной проходимости с клиренсом 170 мм и защитным обвесом", "en": "Cross trim with 170 mm clearance and protective cladding"},
                "engines": ["1.6L I4 16V (102/106 л.с.)"],
                "drivetrains": [drv("Передний", "FWD")],
                "colors": [
                    col("kashemir", "Кашемир", "Cashmere Brown", "#6B5647"),
                    col("white", "Белый", "White", "#F4F6F8"),
                    col("platinum", "Платина", "Platinum Silver", "#B8BEC4"),
                ]
            }
        ]
    })

# 6. Vesta -> разделяем I поколение и Vesta NG, добавляем Седан Cross
m_vesta = models.get("lada_vesta")
if m_vesta:
    g1 = m_vesta["generations"][0]
    g1["name"] = "I поколение (2015–2022)"
    add_variant(g1, {
        "id": "lada_vesta_sedan_cross",
        "bodyType": {"ru": "Седан Cross", "en": "Sedan Cross"},
        "imageUrl": g1["imageUrl"],
        "details": {"ru": "Уникальный для класса кросс-седан с клиренсом 203 мм и защитным обвесом", "en": "Unique cross-sedan with 203 mm ground clearance"},
        "engines": ["1.6L I4 (106 л.с.)", "1.8L I4 (122 л.с.)"],
        "drivetrains": [drv("Передний", "FWD")],
        "colors": [
            col("mars", "Марс (оранжевый)", "Mars Orange", "#D9531E"),
            col("ice_white", "Ледниковый", "Glacier White", "#F4F6F8"),
            col("phantom", "Фантом (серый)", "Phantom Grey", "#6E7378"),
        ]
    })
    add_gen(m_vesta, {
        "id": "lada_vesta_ng",
        "name": "Vesta NG (с 2023)",
        "imageUrl": m_vesta["imageUrl"],
        "summary": {
            "ru": "Глубокий рестайлинг: полностью светодиодная оптика, новый интерьер с вертикальным планшетом и мотор 1.8 EVO",
            "en": "New Generation facelift with full LED optics, redesigned interior and 1.8 EVO engine"
        },
        "variants": [
            {
                "id": "lada_vesta_ng_sedan",
                "bodyType": {"ru": "Седан NG", "en": "Sedan NG"},
                "imageUrl": m_vesta["imageUrl"],
                "details": {"ru": "Обновлённый седан нового поколения со светодиодными фарами и бамперами", "en": "Facelifted NG sedan with LED headlights"},
                "engines": ["1.6L I4 (90/106 л.с.)", "1.8L EVO I4 (122 л.с.)"],
                "drivetrains": [drv("Передний", "FWD")],
                "colors": [
                    col("ice_white", "Ледниковый", "Glacier White", "#F4F6F8"),
                    col("platina", "Платина", "Platinum Silver", "#B8BEC4"),
                    col("black", "Пантера (чёрный)", "Panther Black", "#15171A"),
                ]
            },
            {
                "id": "lada_vesta_ng_sw_cross",
                "bodyType": {"ru": "Универсал SW Cross NG", "en": "Wagon SW Cross NG"},
                "imageUrl": m_vesta["imageUrl"],
                "details": {"ru": "Флагманский кросс-универсал Vesta NG с вариатором или 6-ступенчатой МКПП", "en": "Flagship Vesta NG cross-wagon"},
                "engines": ["1.6L I4 (106 л.с.)", "1.8L EVO I4 (122 л.с.)"],
                "drivetrains": [drv("Передний", "FWD")],
                "colors": [
                    col("ice_white", "Ледниковый", "Glacier White", "#F4F6F8"),
                    col("coriander", "Кориандр", "Coriander", "#8A795D"),
                    col("black", "Пантера (чёрный)", "Panther Black", "#15171A"),
                ]
            },
            {
                "id": "lada_vesta_ng_sportline",
                "bodyType": {"ru": "Седан / SW Sportline", "en": "Sedan / SW Sportline"},
                "imageUrl": m_vesta["imageUrl"],
                "details": {"ru": "Спортивная версия NG со 118-сильным мотором, заниженной подвеской и красными акцентами", "en": "Sportline NG with 118 hp engine, lowered suspension and aero kit"},
                "engines": ["1.6L I4 Sport (118 л.с.)"],
                "drivetrains": [drv("Передний", "FWD")],
                "colors": [
                    col("ice_white", "Ледниковый", "Glacier White", "#F4F6F8"),
                    col("black", "Пантера (чёрный)", "Panther Black", "#15171A"),
                ]
            }
        ]
    })

# 7. XRAY -> разделяем XRAY и XRAY Cross
m_xray = models.get("lada_xray")
if m_xray:
    g = m_xray["generations"][0]
    v0 = g["variants"][0]
    v0["bodyType"] = {"ru": "Хэтчбек", "en": "Hatchback"}
    add_variant(g, {
        "id": "lada_xray_cross",
        "bodyType": {"ru": "Кросс-хэтчбек (Cross)", "en": "Cross Hatchback"},
        "imageUrl": m_xray["imageUrl"],
        "details": {"ru": "Увеличенный до 215 мм клиренс, дисковые задние тормоза, шайба LADA Ride Select и защитный обвес", "en": "215 mm ground clearance, rear disc brakes, LADA Ride Select"},
        "engines": ["1.6L I4 H4M (113 л.с.)", "1.8L I4 (122 л.с.)"],
        "drivetrains": [drv("Передний", "FWD")],
        "colors": [
            col("amber", "Янтарный (оранжевый)", "Amber Orange", "#D16A28"),
            col("white", "Белый", "White", "#F4F6F8"),
            col("puma", "Пума (бежевый)", "Puma Beige", "#A69885"),
        ]
    })

# 8. Iskra -> разделяем на Седан, SW и SW Cross
m_iskra = models.get("lada_iskra")
if m_iskra:
    g = m_iskra["generations"][0]
    v0 = g["variants"][0]
    v0["bodyType"] = {"ru": "Седан", "en": "Sedan"}
    add_variant(g, {
        "id": "lada_iskra_sw",
        "bodyType": {"ru": "Универсал (SW)", "en": "Wagon (SW)"},
        "imageUrl": m_iskra["imageUrl"],
        "details": {"ru": "Практичный универсал семейства Iskra на современной платформе", "en": "Practical Iskra SW wagon"},
        "engines": ["1.6L I4 (90 л.с.)", "1.6L I4 (106 л.с.)"],
        "drivetrains": [drv("Передний", "FWD")],
        "colors": [
            col("ice_white", "Ледниковый", "Glacier White", "#F4F6F8"),
            col("captain", "Капитан (синий)", "Captain Blue", "#1D4F7A"),
            col("flamenco", "Фламенко (красный)", "Flamenco Red", "#B32428"),
        ]
    })
    add_variant(g, {
        "id": "lada_iskra_sw_cross",
        "bodyType": {"ru": "Универсал SW Cross", "en": "Wagon SW Cross"},
        "imageUrl": m_iskra["imageUrl"],
        "details": {"ru": "Вседорожная версия Iskra SW Cross с увеличенным клиренсом и пластиковым обвесом", "en": "All-road Iskra SW Cross with raised ride height"},
        "engines": ["1.6L I4 (106 л.с.)"],
        "drivetrains": [drv("Передний", "FWD")],
        "colors": [
            col("flamenco", "Фламенко (красный)", "Flamenco Red", "#B32428"),
            col("ice_white", "Ледниковый", "Glacier White", "#F4F6F8"),
            col("captain", "Капитан (синий)", "Captain Blue", "#1D4F7A"),
        ]
    })

with open("catalog.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("OK: структура LADA расширена!")
