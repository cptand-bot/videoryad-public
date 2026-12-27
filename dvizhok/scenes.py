#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДВИЖОК ВИДЕОРЯДА ПО ОБРАЗЦУ «06-12 Планета — первая минута» (15.12.2026).

Общий сценарный модуль: сцены не пишутся руками под каждый ролик — они СТРОЯТСЯ из двух файлов:
  proekt.json  — реплики диктора с таймингом и материалом, который уже нашёл конвейер news-video
                 (кадр/видео/клип карточки на каждую реплику), канал, граница вступления;
  anketa.json  — что дешёвая модель дописала по закрытому меню: существительные реплики с типом
                 (person/place/doc/media/number/time/question/verdict/object) и одно слово-удар.
Законы сборки — из разбора образца (news-video/ПЕРВАЯ-МИНУТА-РАЗБОР-ОБРАЗЦА.md):
  план стоит на существительном и начинается за 0,1 с до слова; внутри плана 2–5 событий;
  удар (вспышка+толчок) на каждом стыке; слово-удар на ключевом слове; числа — плашками на живом кадре;
  одна палитра (графит/красный/белый), зерно, виньетка; подпись у каждого живого кадра; звук на каждом
  событии (zvuk_events.py строится отсюда же, см. PLANY).
Сцена рендера = группа реплик (timing.json), внутри — планы по репликам (vfx.shots).
"""
import json
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw

import core as C
import fx
import k
import karta as K
import m
import n
import p
import vfx as V
from core import W, H, SS
from m import SCENES, scene
from vfx import SAFE_X, SAFE_Y, word, label, red_line, shots

HERE = os.path.dirname(os.path.abspath(__file__))
PROEKT = json.load(open(os.path.join(HERE, "proekt.json"), encoding="utf-8"))
ANKETA = {}
if os.path.exists(os.path.join(HERE, "anketa.json")):
    for a in json.load(open(os.path.join(HERE, "anketa.json"), encoding="utf-8")).get("repliki", []):
        ANKETA[int(a["replika"])] = a
REPL = {int(r["id"]): r for r in PROEKT["repliki"]}
CHANNEL = PROEKT.get("channel", "5 МИНУТ")
GRANICA = float(PROEKT.get("granica", 60.0))
WALL = lambda: k.wall(3)

# ─────────────────────────── города и страны (дополнение к karta.CITIES) ───────────────────────────
K.CITIES.update({
    "Варшава": (21.01, 52.23), "Берлин": (13.40, 52.52), "Париж": (2.35, 48.86), "Лондон": (-0.13, 51.51),
    "Рим": (12.50, 41.90), "Мадрид": (-3.70, 40.42), "Брюссель": (4.35, 50.85), "Вена": (16.37, 48.21),
    "Будапешт": (19.04, 47.50), "Братислава": (17.11, 48.15), "Прага": (14.42, 50.09), "Киев": (30.52, 50.45),
    "Львов": (24.03, 49.84), "Одесса": (30.73, 46.48), "Харьков": (36.23, 49.99), "Минск": (27.56, 53.90),
    "Москва": (37.62, 55.75), "Петербург": (30.32, 59.94), "Калининград": (20.51, 54.71), "Вильнюс": (25.28, 54.69),
    "Рига": (24.11, 56.95), "Таллин": (24.75, 59.44), "Хельсинки": (24.94, 60.17), "Стокгольм": (18.07, 59.33),
    "Осло": (10.75, 59.91), "Копенгаген": (12.57, 55.68), "Анкара": (32.85, 39.93), "Стамбул": (28.98, 41.01),
    "Тегеран": (51.39, 35.69), "Тель-Авив": (34.78, 32.07), "Иерусалим": (35.21, 31.77), "Каир": (31.24, 30.04),
    "Эр-Рияд": (46.72, 24.69), "Доха": (51.53, 25.29), "Абу-Даби": (54.37, 24.45), "Багдад": (44.37, 33.31),
    "Дамаск": (36.29, 33.51), "Бейрут": (35.50, 33.89), "Баку": (49.87, 40.41), "Ереван": (44.51, 40.18),
    "Тбилиси": (44.83, 41.72), "Астана": (71.45, 51.17), "Ташкент": (69.24, 41.30), "Пекин": (116.40, 39.90),
    "Шанхай": (121.47, 31.23), "Токио": (139.69, 35.69), "Сеул": (126.98, 37.57), "Пхеньян": (125.75, 39.03),
    "Дели": (77.21, 28.61), "Исламабад": (73.04, 33.69), "Кабул": (69.17, 34.53), "Вашингтон": (-77.04, 38.91),
    "Нью-Йорк": (-74.01, 40.71), "Майами": (-80.19, 25.76), "Оттава": (-75.70, 45.42), "Мехико": (-99.13, 19.43),
    "Каракас": (-66.90, 10.48), "Бразилиа": (-47.88, -15.79), "Буэнос-Айрес": (-58.38, -34.60), "Гавана": (-82.37, 23.11),
    "Женева": (6.14, 46.20), "Анкоридж": (-149.90, 61.22), "Нарва": (28.19, 59.38), "Донецк": (37.80, 48.00),
    "Запорожье": (35.14, 47.84), "Херсон": (32.62, 46.64), "Днепр": (35.05, 48.46), "Севастополь": (33.52, 44.60),
})
STRANA_EN = {   # русское → ADMIN в Natural Earth
    "Россия": "Russia", "Украина": "Ukraine", "США": "United States of America", "Китай": "China", "Германия": "Germany",
    "Франция": "France", "Британия": "United Kingdom", "Великобритания": "United Kingdom", "Польша": "Poland",
    "Италия": "Italy", "Испания": "Spain", "Турция": "Turkey", "Иран": "Iran", "Израиль": "Israel", "Венгрия": "Hungary",
    "Словакия": "Slovakia", "Чехия": "Czechia", "Австрия": "Austria", "Бельгия": "Belgium", "Нидерланды": "Netherlands",
    "Финляндия": "Finland", "Швеция": "Sweden", "Норвегия": "Norway", "Эстония": "Estonia", "Латвия": "Latvia",
    "Литва": "Lithuania", "Беларусь": "Belarus", "Белоруссия": "Belarus", "Молдова": "Moldova", "Румыния": "Romania",
    "Болгария": "Bulgaria", "Греция": "Greece", "Сербия": "Republic of Serbia", "Грузия": "Georgia", "Армения": "Armenia",
    "Азербайджан": "Azerbaijan", "Казахстан": "Kazakhstan", "Индия": "India", "Пакистан": "Pakistan", "Япония": "Japan",
    "Южная Корея": "South Korea", "КНДР": "North Korea", "Канада": "Canada", "Мексика": "Mexico", "Венесуэла": "Venezuela",
    "Бразилия": "Brazil", "Куба": "Cuba", "Сирия": "Syria", "Ирак": "Iraq", "Саудовская Аравия": "Saudi Arabia",
    "Катар": "Qatar", "ОАЭ": "United Arab Emirates", "Египет": "Egypt", "Ливан": "Lebanon", "Йемен": "Yemen",
    "Швейцария": "Switzerland", "Дания": "Denmark", "Афганистан": "Afghanistan", "Тайвань": "Taiwan",
}
_BBOX = {}


def strana_bbox(en):
    """(lon0, lat0, lon1, lat1) страны по Natural Earth; Россия/США обрезаются до европейской/континентальной части"""
    if en in _BBOX:
        return _BBOX[en]
    fixed = {"Russia": (27.0, 50.0, 60.0, 68.0), "United States of America": (-125.0, 24.0, -66.0, 49.5),
             "France": (-5.0, 42.0, 9.0, 51.5), "Netherlands": (3.2, 50.7, 7.3, 53.6), "Denmark": (8.0, 54.5, 13.0, 57.8)}
    if en in fixed:
        _BBOX[en] = fixed[en]
        return fixed[en]
    xs, ys = [], []
    for ft in K.feats():
        if K.name_of(ft) == en:
            for ring in K.rings(ft):
                for lon, lat in ring:
                    xs.append(lon)
                    ys.append(lat)
    if not xs:
        _BBOX[en] = (10.0, 35.0, 50.0, 62.0)
    else:
        _BBOX[en] = (min(xs), min(ys), max(xs), max(ys))
    return _BBOX[en]


def okno_dlya(stran_en, goroda=()):
    """окно карты 16:9 вокруг стран и городов с полями"""
    xs, ys = [], []
    for en in stran_en:
        a, b, c, d = strana_bbox(en)
        xs += [a, c]
        ys += [b, d]
    for g in goroda:
        if g in K.CITIES:
            xs.append(K.CITIES[g][0])
            ys.append(K.CITIES[g][1])
    if not xs:
        xs, ys = [10.0, 50.0], [35.0, 62.0]
    lon0, lon1, lat0, lat1 = min(xs), max(xs), min(ys), max(ys)
    clat = (lat0 + lat1) / 2
    dl = max(lon1 - lon0, 6.0) * 1.5
    dlat = max(lat1 - lat0, 4.0) * 1.5
    # 16:9 с поправкой на широту
    need = dl * math.cos(math.radians(clat)) * 9 / 16
    if dlat < need:
        dlat = need
    else:
        dl = dlat * 16 / 9 / max(0.2, math.cos(math.radians(clat)))
    clon = (lon0 + lon1) / 2
    return K.Okno(lon=(clon - dl / 2, clon + dl / 2), lat=(clat - dlat / 2, clat + dlat / 2))


# ─────────────────────────── вспомогательное ───────────────────────────
def fin(img, t, dur, fo=0.0, fi=0.0):
    return C.finish(C.grain(img.convert("RGB"), t, 0.025), t, dur, fi=fi, fo=fo, grain_k=0.0, vig=0.22)


def lo(img, lays):
    return C.over(img, *[l for l in lays if l is not None]).convert("RGB")


def hits(img, t, lst):
    for c, a in lst:
        img = n.hit(img, t - c, a=a, jolt=0.04)
    return img


def apath(name):
    return C.apath(name)


def est(name):
    return bool(name) and os.path.exists(apath(name))


def podpis_iz(r):
    """подпись кадра из реплики: явная подпись → (кто, что, источник); иначе из запроса конвейера"""
    cap = r.get("podpis")
    if cap:
        if isinstance(cap, (list, tuple)):
            return tuple(list(cap) + [None] * (3 - len(cap)))[:3]
        return (str(cap), None, None)
    q = (r.get("source_query") or "").replace(", реальное фото", "").replace("реальное фото", "").strip(" ,")
    if "/" in q or not q or q.startswith("карточка"):
        return None
    q = q[0].upper() + q[1:]
    return (q[:48], None, None)


def chisla_v_tekste(text):
    """числа с единицей из реплики → список плашек (до 3): «23 трлн $», «6,7 млрд €», «130 км», «45 %»"""
    out = []
    for mm in re.finditer(r"(\d[\d\s,.]*\d|\d)\s*(трлн|млрд|млн|тыс\.?|тысяч[аи]?|процент[аов]*|%|км|лет|год[а]?|суток|дн[яей]+|часов|долларов|евро|рублей)", text, re.I):
        num = re.sub(r"\s+", " ", mm.group(1)).strip()
        unit = mm.group(2).lower()
        unit = {"процент": "%", "процента": "%", "процентов": "%", "тысяч": "тыс.", "тысячи": "тыс.", "тысяча": "тыс.",
                "долларов": "$", "евро": "€", "рублей": "₽"}.get(unit, unit)
        out.append((num + " " + unit).upper().replace(" %", " %"))
        if len(out) >= 3:
            break
    return out


_PERS = None


def persony():
    """фамилия (как папка в archiv/foto/persony) → файл (фото или клип)"""
    global _PERS
    if _PERS is None:
        _PERS = {}
        base = os.path.join(C.ARCHIV, "foto", "persony")
        if os.path.isdir(base):
            for d in sorted(os.listdir(base)):
                fs = sorted(os.listdir(os.path.join(base, d)))
                vid = [f for f in fs if f.lower().endswith((".mp4", ".mov"))]
                pic = [f for f in fs if f.lower().endswith((".jpg", ".jpeg", ".png"))]
                _PERS[d] = {"video": os.path.join("foto", "persony", d, vid[0]) if vid else None,
                            "foto": os.path.join("foto", "persony", d, pic[0]) if pic else None}
    return _PERS


def persona_file(kto):
    """по имени из анкеты («Зеленский», «Владимир Зеленский») — папка персоны"""
    if not kto or not str(kto).strip():
        return None, None
    _ch = str(kto).upper().replace("Ё", "Е").split()
    if not _ch:            # 27.12: анкета с kto из одних пробелов/знаков роняла material.py verdikt (IndexError)
        return None, None
    key = _ch[-1]
    for d, v in persony().items():
        dd = d.upper().replace("Ё", "Е").replace("-БЫВШИЙ", "")
        if key in dd or dd in key:
            return d, v
    return None, None


# ─────────────────────────── планы (каждый возвращает fn(tt, d) → RGB) ───────────────────────────
def plan_video(fname, cap, src=0.0, dark=1.0, grade=0.6, hand=1.5, push=0.04, zoom=1.0, cx=0.5, cy=0.5):
    def _f(tt, d):
        return m.hron("v_" + os.path.basename(fname), fname, tt, src=src, cap=cap, push=push, hand=hand, k_grade=grade,
                      dark=dark, zoom=zoom, cx=cx, cy=cy)
    # НАСТОЯЩЕЕ ВИДЕО — У КАДРА ЕСТЬ ПОЛЕ ПОД ЗУМ, АВТО-СКАЧОК БЕЗОПАСЕН
    # (18.12.2026, см. ban_zoom_na_tekste в razbit_dlinnye).
    _f.zoom_punch_ok = True
    return _f


def plan_clip(fname):
    """готовый клип (наша карточка из конвейера): как есть, без строя и руки"""
    def _f(tt, d):
        return m.hron("c_" + os.path.basename(fname), fname, tt, src=0.0, cap=None, push=0.0, hand=0.0, k_grade=0.0, dark=1.0)
    # КАРТОЧКА КОНВЕЙЕРА — ЭТО ГРАФИКА/ТЕКСТ БЕЗ ПОЛЯ, ЗУМ-СКАЧОК ЗАПРЕЩЁН
    # (18.12.2026, его прямое слово: слова не должны улетать за экран).
    _f.zoom_punch_ok = False
    return _f


def plan_foto(fname, cap, zoom=0.14, cx=0.5, cy=0.45, dark=0.0, step_at=None):
    """фото базы/прессы: кен-бёрнс; step_at — секунда, где кадр перескакивает крупнее (ступень зума на длинном плане)"""
    def _f(tt, d):
        if step_at is not None and tt >= step_at:
            img = m.foto_kb(fname, tt - step_at, max(0.2, d - step_at), cap=None, zoom=zoom, cx=cx, cy=cy * 0.92, k_grade=0.5)
            img = V.zoom_at(img, 1.18, W * cx, H * cy)
            img = C.over(img, C.caption(*cap, k=1.0)).convert("RGB") if cap else img
        else:
            img = m.foto_kb(fname, tt, d if step_at is None else step_at, cap=cap, zoom=zoom, cx=cx, cy=cy, k_grade=0.5)
        return C.fade(img, 1 - dark) if dark > 0 else img
    _f.zoom_punch_ok = True
    return _f


def plan_portrety(lyudi, title=None, siluet=None):
    """портреты-отпечатки залпом: lyudi — [(файл, [имя, роль])]; siluet — подпись пустого силуэта"""
    n_ = len(lyudi) + (1 if siluet else 0)
    xs = [W * (0.5 + (i - (n_ - 1) / 2) * 0.19) for i in range(n_)]
    texs = {}

    def _f(tt, d):
        img = C.kb(WALL(), C.clamp(tt / max(d, 0.1)), 0.05, 0.5, 0.5)
        lays = []
        for i, (fname, lines) in enumerate(lyudi):
            key = (fname, i)
            if key not in texs:
                texs[key] = V.portret(fname, 320, 430, lines, bw=False, cy_crop=0.12)
            lays.append(V.portret_layer(texs[key], xs[i], H * 0.48, C.seg(tt, i * 0.16, 0.3 + i * 0.16),
                                        ang=(-3, 2, -2, 3, -1)[i % 5], rise=140))
        if siluet:
            j = n_ - 1
            lays.append(m.siluet(C.seg(tt, j * 0.16 + 0.1, j * 0.16 + 0.45), xs[j], H * 0.46, h=340, faceless=True))
            lays.append(label(siluet.upper(), C.seg(tt, j * 0.16 + 0.35, j * 0.16 + 0.65), H * 0.72, 44, C.RED, x=xs[j], track=0.5))
        if title:
            lays.append(word(title.upper(), C.seg(tt, 0.1 + n_ * 0.16, 0.4 + n_ * 0.16), H * 0.12, 64, "head", C.WHITE, 0.1, rise=20))
        return hits(lo(img, lays), tt, [(i * 0.16, 0.25) for i in range(n_)])
    return _f


def plan_karta(strany, goroda, yarlyk=None, liniya=False, zona=None):
    """карта: страны заливаются по одной, города подписываются, точка пульсирует; liniya — пунктир от первого города ко второму"""
    en = [STRANA_EN.get(s, s) for s in strany]
    ok = okno_dlya(en, goroda)
    hot = en[0] if en else ""
    key = "k_" + "_".join(en + list(goroda))[:60]
    side = {}
    for i, g in enumerate(goroda):
        side[g] = "r" if i % 2 == 0 else "l"

    def _f(tt, d):
        img = p.karta(ok, hot, tt, d, key, zoom=0.08, cx=0.5, cy=0.5)
        lays = []
        for i, e in enumerate(en):
            lays.append(k.country_layer(ok, [e], C.seg(tt, 0.05 + i * 0.17, 0.3 + i * 0.17), key=("st", key, e),
                                        color=C.RED if i == 0 else C.SIDE2))   # вторая сторона НЕ красная (его слово 26.12 15:42)
        if goroda:
            lays.append(K.city_layer([g for g in goroda if g in K.CITIES], C.seg(tt, 0.5, 1.0), okno=ok, px=28, side=side))
            g0 = goroda[0]
            if g0 in K.CITIES:
                lays.append(k.pulse(ok, g0, tt, C.seg(tt, 0.9, 1.3)))
            if liniya and len(goroda) > 1 and goroda[1] in K.CITIES:
                lays.append(K.line_layer([K.CITIES[goroda[0]], K.CITIES[goroda[1]]], C.seg(tt, 0.6, 1.4), okno=ok,
                                         color=C.RED, width=7, dash=(26, 14)))
        for i, s in enumerate(strany):
            x, y = ok.xy(*(lambda b: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2))(strana_bbox(en[i])))
            if 0 < x < W and 0 < y < H:
                lays.append(n.country_label(s, C.seg(tt, 0.2 + i * 0.17, 0.5 + i * 0.17), x, y + 40, px=34))
        if yarlyk:
            lays.append(label(yarlyk.upper(), C.seg(tt, 0.4, 0.9), H * 0.74, 32, C.GREY_L, track=0.4))
        lays.append(n.karta_uslovna(1.0))
        return hits(lo(img, lays), tt, [(0.05 + i * 0.17, 0.22) for i in range(len(en))])
    return _f


_doc = {}


def dokument_img(title, sub, rows, pustaya, k_rows, cursor_t, size=(1240, 880)):
    w, h = size
    s = 2
    key = ("doc", title, sub, tuple(rows), pustaya)
    if key not in _doc:
        pap = C.paper(w * s, h * s, seed=5, tone=(226, 220, 206), dark=0.0).convert("RGBA")
        d = ImageDraw.Draw(pap)
        f1 = C.font("head", 44 * s)
        f2 = C.font("serif", 30 * s)
        f3 = C.font("mono", 22 * s)
        C.tracked(d, (w / 2) * s, 90 * s, title.upper(), f1, (40, 38, 36, 255), 0.14, "ms")
        if sub:
            d.text(((w / 2) * s, 128 * s), sub, font=f2, fill=(80, 76, 70, 255), anchor="ms")
        d.line([(80 * s, 150 * s), ((w - 80) * s, 150 * s)], fill=(120, 110, 95, 255), width=2 * s)
        y0 = 215
        gap = min(66, int((h - 260) / max(1, len(rows))))
        for i, name in enumerate(rows):
            y = y0 + i * gap
            d.text((110 * s, y * s), name, font=f2, fill=(50, 46, 42, 255), anchor="ls")
            d.text((560 * s, y * s), "подпись", font=f3, fill=(150, 140, 125, 255), anchor="ls")
            d.line([(680 * s, (y + 6) * s), ((w - 110) * s, (y + 6) * s)], fill=(150, 140, 125, 255), width=2 * s)
        _doc[key] = (pap, gap)
    pap, gap = _doc[key]
    pap = pap.copy()
    d = ImageDraw.Draw(pap)
    y0 = 215
    for i, name in enumerate(rows):
        if name == pustaya:
            continue
        kk = k_rows[i] if i < len(k_rows) else 0.0
        if kk <= 0:
            continue
        pts = p._podpis(31 + i)
        nn = max(2, int(len(pts) * C.clamp(kk)))
        line = [((700 + x) * s, (y0 + i * gap - 26 + y) * s) for x, y in pts[:nn]]
        d.line(line, fill=(28, 36, 92, 255), width=3 * s, joint="curve")
    if pustaya in rows and cursor_t > 0 and int(cursor_t * 2.5) % 2 == 0:
        y = y0 + rows.index(pustaya) * gap
        d.rectangle([700 * s, (y - 30) * s, 704 * s, (y + 2) * s], fill=(40, 38, 36, 255))
    return pap.resize((w, h), Image.LANCZOS)


def plan_doc(title, sub, rows, pustaya, stamp=None, stamp_at=0.7):
    """лист подписей: въезд → подписи по одной → пустая строка с курсором → штамп на доле stamp_at длительности"""
    def _f(tt, d):
        img = C.kb(WALL(), C.clamp(tt / max(d, 0.1)), 0.06, 0.5, 0.5)
        k_in = C.seg(tt, 0.0, 0.4)
        krows = [C.seg(tt, 0.35 + i * 0.12, 0.65 + i * 0.12) for i in range(len(rows))]
        card = dokument_img(title, sub, rows, pustaya, krows, tt)
        kk = C.out_cubic(C.clamp(k_in))
        lay = V.card_layer(card, W / 2, H * 0.5 + 10 + (1 - kk) * 60, scale=0.94 + 0.06 * kk, rot=-1.2, a=C.clamp(k_in * 2))
        lays = [lay]
        if stamp:
            ks = C.seg(tt, stamp_at * d, stamp_at * d + 0.35)
            if ks > 0:
                lays.append(m.shtamp(stamp.upper(), ks, W / 2 + 150, H * 0.5 + 300, angle=-11.0, px=74))
        img = lo(img, lays)
        hl = [(0.35 + i * 0.12, 0.2) for i in range(len(rows))]
        if stamp:
            hl.append((stamp_at * d, 0.5))
        return hits(img, tt, hl)
    return _f


def plan_pub(fname, cap, stamp=None, stamp_at=0.6, w=720, rot=-1.5):
    """публикация-отпечаток влетает, на неё падает печать-вердикт"""
    def _f(tt, d):
        img = C.fade(C.kb(WALL(), C.clamp(tt / max(d, 0.1)), 0.05, 0.5, 0.45), 0.25)
        lays = [k.foto_card(fname, C.seg(tt, 0.0, 0.45), tt, cx=W / 2, cy=H * 0.5, w=w, cap=cap, bw=False, rot=rot, rise=50)]
        if stamp:
            ks = C.seg(tt, stamp_at * d, stamp_at * d + 0.35)
            if ks > 0:
                lays.append(m.shtamp(stamp.upper(), ks, W / 2 + 300, H * 0.28, angle=-12.0, px=80))
        img = lo(img, lays)
        return hits(img, tt, [(stamp_at * d, 0.45)] if stamp else [])
    return _f


def plan_spisok(punkty, strike_at=None, raspad_at=None, title=None):
    """список печатается по пунктам; strike_at — секунда, с которой пункты вычёркиваются; raspad_at — рассыпается"""
    def _f(tt, d):
        img = C.kb(WALL(), 0.5, 0.05, 0.5, 0.5)
        ins = [C.seg(tt, 0.1 + i * 0.3, 0.45 + i * 0.3) for i in range(len(punkty))]
        strk = [C.seg(tt, strike_at + i * 0.28, strike_at + 0.25 + i * 0.28) if strike_at is not None else 0.0 for i in range(len(punkty))]
        lays = []
        if title:
            lays.append(label(title.upper(), C.seg(tt, 0.0, 0.3), H * 0.2, 36, C.GREY_L, track=0.5))
        px = 70 if len(punkty) <= 4 else 54
        gap = 124 if len(punkty) <= 4 else 96
        for i, text in enumerate(punkty):
            if ins[i] <= 0:
                continue
            y = H * 0.30 + i * gap
            lays.append(fx.typed(text.upper(), ins[i], kind="head", px=px, color=C.WHITE, x=SAFE_X + 60, y=y, track=0.06, cur=False))
            if strk[i] > 0:
                d0 = ImageDraw.Draw(Image.new("RGB", (4, 4)))
                tw = C.text_w(d0, text.upper(), C.font("head", px), 0.06)
                lays.append(red_line(strk[i], SAFE_X + 50, SAFE_X + 70 + tw, y - px * 0.33, 7))
        lst = lo(V.black(), lays)
        if raspad_at is not None:
            kr = C.seg(tt, raspad_at, raspad_at + 0.9)
            if kr > 0:
                lst = fx.raspad(lst, kr)
        from PIL import ImageChops
        img = ImageChops.add(img, lst)
        hl = [(0.1 + i * 0.3, 0.2) for i in range(len(punkty))]
        if strike_at is not None:
            hl += [(strike_at + i * 0.28, 0.28) for i in range(len(punkty))]
        return hits(img, tt, hl)
    return _f


def plan_shkala(marks, plate=None):
    """шкала «СЕЙЧАС → … → ?» с бегунком; plate — (текст, подпись) плашка обещания на 55 %"""
    mk = [(0.07 + 0.89 * i / max(1, len(marks) - 1), t) for i, t in enumerate(marks)]

    def _f(tt, d):
        img = C.kb(k.wall(4), C.clamp(tt / max(d, 0.1)), 0.04, 0.5, 0.5)
        lays = [k.shkala(C.seg(tt, 0.0, 0.5), mk, y=H * 0.52)]
        kd = C.seg(tt, 0.4, max(1.2, d - 0.3))
        if kd > 0:
            x0, x1 = SAFE_X + 60, W - SAFE_X - 60
            x = x0 + (x1 - x0) * C.in_out(C.clamp(kd))
            s = SS
            lay = C.layer()
            dd = ImageDraw.Draw(lay)
            for j in range(10, 0, -1):
                xx = x - j * 9
                dd.ellipse([(xx - 12) * s, (H * 0.52 - 12) * s, (xx + 12) * s, (H * 0.52 + 12) * s], fill=C.RED + (int(120 * (1 - j / 11.0)),))
            dd.ellipse([(x - 16) * s, (H * 0.52 - 16) * s, (x + 16) * s, (H * 0.52 + 16) * s], fill=C.RED + (255,))
            lays.append(C.done(lay))
        if plate:
            lays.append(n.plate(plate[0].upper(), C.seg(tt, 0.55 * d, 0.55 * d + 0.35), W / 2, H * 0.76, px=64, sub=plate[1], rise=20))
        return hits(lo(img, lays), tt, [(0.55 * d, 0.4)] if plate else [])
    return _f


def plan_stena(fnames, title=None, q_at=0.7):
    """стена публикаций: карточки падают по одной, красная нить, карточка «?» на доле q_at"""
    cards = {}

    def card(fn):
        if fn not in cards:
            im = C.foto(fn)
            w, h = k.CARD_SIZE
            r = max(w / im.size[0], h / im.size[1])
            im = im.resize((int(im.size[0] * r), int(im.size[1] * r)), Image.LANCZOS)
            x0 = (im.size[0] - w) // 2
            cards[fn] = im.crop((x0, 0, x0 + w, h))
        return cards[fn]

    def _f(tt, d):
        img = C.kb(WALL(), C.clamp(tt / max(d, 0.1)), 0.06, 0.5, 0.45)
        for i, fn in enumerate(fnames[:5]):
            img = k.card_on_wall(img, i + 1, C.seg(tt, i * 0.18, 0.3 + i * 0.18), card_img=card(fn))
        lays = []
        if len(fnames) >= 3:
            lays.append(k.thread_layer(C.seg(tt, 0.9, 2.2)))
        if q_at is not None:
            lays.append(p.q_card(C.seg(tt, q_at * d - 0.15, q_at * d + 0.25), tt))
        if title:
            lays.append(n.slam(title.upper(), C.seg(tt, 0.05, 0.35), H * 0.1, 72, C.WHITE))
        img = lo(img, lays)
        hl = [(i * 0.18, 0.25) for i in range(min(5, len(fnames)))]
        if q_at is not None:
            hl.append((q_at * d - 0.15, 0.5))
        return hits(img, tt, hl)
    return _f


def plan_sekundomer(slovo=None):
    def _f(tt, d):
        img = C.kb(WALL(), C.clamp(tt / max(d, 0.1)), 0.05, 0.5, 0.5)
        sp = 1.2 + 1.5 * C.clamp(tt / max(d, 0.1))
        lays = [p.sekundomer(tt * sp / 1.2, C.seg(tt, 0.0, 0.4), speed=1.2)]
        if slovo:
            lays.append(n.slam(slovo.upper(), C.seg(tt, 0.5, 0.8), H * 0.14, 110, C.WHITE))
        return lo(img, lays)
    return _f


def plan_flip(values, yarlyk=None, slovo=None):
    def _f(tt, d):
        img = C.kb(WALL(), C.clamp(tt / max(d, 0.1)), 0.04, 0.5, 0.5)
        lays = []
        if yarlyk:
            lays.append(label(yarlyk.upper(), C.seg(tt, 0.0, 0.3), H * 0.26, 40, C.GREY_L, track=0.5))
        lays.append(fx.flip_number([str(v) for v in values], C.seg(tt, 0.1, 1.5), W / 2, H * 0.50, px=220 if max(len(str(v)) for v in values) <= 3 else 130))
        if slovo:
            lays.append(n.slam(slovo.upper(), C.seg(tt, 0.55, 0.85), H * 0.70, 100, C.RED))
        return lo(img, lays)
    return _f


def plan_slovo(text, color=C.RED, sub=None):
    """крупное слово-вердикт на стене (когда под реплику нет ничего предметного)"""
    def _f(tt, d):
        img = C.kb(WALL(), 0.3 + 0.25 * C.clamp(tt / max(d, 0.1)), 0.08, 0.5, 0.5)
        lays = [k.dust_layer(tt), n.slam(text.upper(), C.seg(tt, 0.0, 0.3), H * 0.5, 100 if len(text) < 16 else 72, color)]
        if sub:
            lays.append(label(sub.upper(), C.seg(tt, 0.3, 0.7), H * 0.62, 34, C.GREY_L, track=0.4))
        return lo(img, lays)
    return _f


def plan_stena_dosye(title, rows):
    """пустое досье: строки с прочерками — «кто имеет право?»"""
    def _f(tt, d):
        img = C.kb(WALL(), C.clamp(tt / max(d, 0.1)), 0.05, 0.5, 0.5)
        w, h = 1000, 640
        s = 2
        pap = C.paper(w * s, h * s, seed=7, tone=(228, 222, 208), dark=0.0).convert("RGBA")
        dd = ImageDraw.Draw(pap)
        C.tracked(dd, (w / 2) * s, 84 * s, title.upper(), C.font("head", 40 * s), (40, 38, 36, 255), 0.14, "ms")
        for i, r in enumerate(rows):
            y = 170 + i * 92
            dd.text((90 * s, y * s), r, font=C.font("serif", 32 * s), fill=(50, 46, 42, 255), anchor="ls")
            kk = C.seg(tt, 0.4 + i * 0.25, 0.8 + i * 0.25)
            if kk > 0:
                dd.line([(520 * s, (y + 4) * s), ((520 + (w - 610) * kk) * s, (y + 4) * s)], fill=(60, 56, 52, 255), width=3 * s)
        card = pap.resize((w, h), Image.LANCZOS)
        kin = C.out_cubic(C.seg(tt, 0.0, 0.4))
        lays = [V.card_layer(card, W / 2, H * 0.5 + (1 - kin) * 60, scale=0.94 + 0.06 * kin, rot=1.0, a=C.clamp(kin * 2)),
                p.q_card(C.seg(tt, 0.75 * d - 0.15, 0.75 * d + 0.25), tt, cx=W * 0.82, cy=H * 0.5, w=240, h=300)]
        return hits(lo(img, lays), tt, [(0.4 + i * 0.25, 0.2) for i in range(len(rows))] + [(0.75 * d - 0.15, 0.45)])
    return _f


# ─────────────────────────── из реплики и анкеты — список планов ───────────────────────────
def tipy(a):
    return a.get("sushchestvitelnye", []) if a else []


def plan_po_tipu(s, r, a, idx, nplans):
    """один тип существительного → (план, список звуковых серий)"""
    tip = s.get("tip")
    dur_hint = max(1.0, float(r["duration_sec"]) / max(1, nplans))
    if tip == "person":
        d_, v = persona_file(s.get("kto"))
        lines = [s.get("kto") or d_ or "", s.get("rol") or ""]
        if est(s.get("file")):                      # явный файл досье/кадра: видео или фото этого человека
            fn = s["file"]
            cap = (lines[0], s.get("gde") or (lines[1] or None), s.get("istochnik"))
            if fn.lower().endswith((".mp4", ".mov", ".webm")):
                return plan_video(fn, cap, src=float(s.get("src", 0.0)), zoom=float(s.get("zoom", 1.0)), cy=float(s.get("cy", 0.45))), [("impact", 0.0)]
            return plan_foto(fn, cap, zoom=0.16, cy=0.4), [("impact", 0.0)]
        if v and v.get("video"):
            return plan_video(v["video"], (lines[0], lines[1] or None, s.get("istochnik")), src=float(s.get("src", 0.0)), zoom=1.15, cy=0.45), [("impact", 0.0)]
        if v and v.get("foto"):
            return plan_portrety([(v["foto"], lines)], title=s.get("title")), [("pop", 0.1)]
        return plan_slovo(s.get("kto") or "?", C.WHITE, s.get("rol")), [("impact", 0.0)]
    if tip == "persony":
        lyudi = []
        for kto in s.get("kto", []):
            d_, v = persona_file(kto)
            if v and v.get("foto"):
                lyudi.append((v["foto"], [kto, ""]))
        if not lyudi:
            return plan_slovo(s.get("title") or "?", C.WHITE), [("impact", 0.0)]
        return plan_portrety(lyudi, title=s.get("title"), siluet=s.get("siluet")), [("pop", i * 0.16) for i in range(len(lyudi) + (1 if s.get("siluet") else 0))] + ([("boing", len(lyudi) * 0.16 + 0.2)] if s.get("siluet") else [])
    if tip == "place":
        strany = s.get("strany") or ([s["strana"]] if s.get("strana") else [])
        goroda = s.get("goroda") or ([s["gorod"]] if s.get("gorod") else [])
        return plan_karta(strany, goroda, yarlyk=s.get("yarlyk"), liniya=bool(s.get("liniya"))), [("click", 0.05 + i * 0.17) for i in range(len(strany))] + ([("swoosh", 0.6)] if s.get("liniya") else []) + [("impact", 0.0)]
    if tip == "doc":
        st = (a.get("udar") or {}).get("tekst") if a and (a.get("udar") or {}).get("vid") == "shtamp" else s.get("shtamp")
        rows = s.get("stroki") or ["США", "Россия", "Украина", "Евросоюз"]
        return plan_doc(s.get("nazvanie") or "ДОКУМЕНТ", s.get("pod") or "", rows, s.get("pustaya"), stamp=st), [("scribble", 0.35 + i * 0.12) for i in range(len(rows))] + ([("thud", 0.7 * dur_hint)] if st else [])
    if tip == "media":
        st = (a.get("udar") or {}).get("tekst") if a and (a.get("udar") or {}).get("vid") == "shtamp" else s.get("shtamp")
        fn = s.get("file") or r.get("file")
        if est(fn):
            return plan_pub(fn, s.get("izdanie"), stamp=st), [("swoosh", 0.05)] + ([("thud", 0.6 * dur_hint)] if st else [])
        return plan_slovo(s.get("izdanie") or "ПУБЛИКАЦИЯ", C.WHITE), [("impact", 0.0)]
    if tip == "time":
        vid_ = s.get("vid", "sekundomer")
        if vid_ == "flip":
            return plan_flip(s.get("values") or ["1", "2", "3", "?"], yarlyk=s.get("yarlyk"), slovo=s.get("slovo")), [("tick", 0.1 + i * 0.22) for i in range(6)]
        if vid_ == "shkala":
            return plan_shkala(s.get("marks") or ["СЕЙЧАС", "?"], plate=(s.get("plate"), s.get("pod")) if s.get("plate") else None), [("click", 0.0), ("rise", 0.3), ("ding", 0.55 * dur_hint)]
        return plan_sekundomer(s.get("slovo")), [("clock", 0.0)] + [("tick", 0.3 + i * 0.22) for i in range(5)]
    if tip == "question":
        vid_ = s.get("vid", "dosye")
        if vid_ == "stena":
            fns = [f for f in (s.get("files") or r.get("stena") or []) if est(f)]
            if fns:
                return plan_stena(fns, title=s.get("title"), q_at=0.7), [("shutter", i * 0.18) for i in range(min(5, len(fns)))] + [("rise", 0.7 * dur_hint - 0.4), ("thud", 0.7 * dur_hint)]
        return plan_stena_dosye(s.get("title") or "ДОСЬЕ", s.get("stroki") or ["Полномочия", "Легитимность", "Подпись"]), [("scribble", 0.4 + i * 0.25) for i in range(3)] + [("rise", 0.75 * dur_hint - 0.4), ("thud", 0.75 * dur_hint)]
    if tip == "spisok":
        return plan_spisok(s.get("punkty") or [], strike_at=s.get("strike_at"), raspad_at=s.get("raspad_at"), title=s.get("title")), [("typewriter", 0.1 + i * 0.3) for i in range(len(s.get("punkty") or []))] + ([("scribble", s["strike_at"] + i * 0.28) for i in range(len(s.get("punkty") or []))] if s.get("strike_at") is not None else []) + ([("glitch", s["raspad_at"])] if s.get("raspad_at") is not None else [])
    if tip == "verdict":
        return plan_slovo(s.get("tekst") or "?", C.RED, s.get("pod")), [("impact", 0.0), ("thud", 0.1)]
    if tip == "object":
        fn = s.get("file") or r.get("file")
        if est(fn):
            if fn.lower().endswith((".mp4", ".mov")):
                return plan_video(fn, (s.get("chto") or "", s.get("gde"), s.get("istochnik"))), [("impact", 0.0)]
            return plan_foto(fn, (s.get("chto") or "", s.get("gde"), None), zoom=0.16), [("impact", 0.0), ("rise", 0.2)]
        return plan_slovo(s.get("chto") or "?", C.WHITE, s.get("gde")), [("impact", 0.0)]
    return None, []


def plan_po_materialu(r):
    """план из того, что нашёл конвейер news-video: клип карточки / видео / фото; None — материала нет"""
    fn = r.get("file")
    if not est(fn):
        return None, []
    if (r.get("source") or "").startswith("card:"):
        return plan_clip(fn), [("impact", 0.0)]
    cap = podpis_iz(r)
    if fn.lower().endswith((".mp4", ".mov", ".webm")):
        return plan_video(fn, cap, zoom=1.0, hand=1.2, grade=0.5), [("impact", 0.0)]
    dur = float(r["duration_sec"])
    step = dur * 0.55 if dur > 6.5 else None
    return plan_foto(fn, cap, zoom=0.14 if dur < 8 else 0.1, step_at=step), [("impact", 0.0)] + ([("impact", step)] if step else [])


def plany_repliki(r):
    """реплика → [(t0 внутри реплики, fn, звуки[(имя, t от начала плана)])], слова-удары, плашки"""
    rid = int(r["id"])
    a = ANKETA.get(rid)
    text = r.get("text", "")
    dur = float(r["duration_sec"])
    out = []
    ss = tipy(a)
    # план на существительное: смена за 0,1 с до слова
    if ss:
        n_ok = []
        for s in ss:
            if s.get("tip") in ("number",):
                continue
            n_ok.append(s)
        if n_ok:
            nplans = min(len(n_ok), max(1, int(dur / 1.0)))
            n_ok = n_ok[:nplans]
            for i, s in enumerate(n_ok):
                fn, snd = plan_po_tipu(s, r, a, i, nplans)
                if fn is None:
                    continue
                t0 = 0.0
                if i > 0:
                    t0 = slovo_t(r, s.get("slovo"))
                    if t0 is None:
                        t0 = dur * i / nplans
                    t0 = max(0.0, t0 - 0.1)
                out.append([t0, fn, snd])
            # СНАЧАЛА ПО ВРЕМЕНИ СЛОВА, НЕ ПО ПОРЯДКУ В АНКЕТЕ (17.12.2026,
            # живой случай usuario-47: если автор перечислил sushchestvitelnye
            # не в хронологическом порядке их слов в реплике, план держался
            # до t0 СЛЕДУЮЩЕГО ПО СПИСКУ элемента, а не следующего по факту —
            # статичный кадр 9.5с вместо ~3.5с, «зум вместо динамики»).
            out.sort(key=lambda pl: pl[0])
            # ПЛАНЫ БЛИЖЕ 1 С — НЕ ВЫБРАСЫВАЕМ, А РАСПИХИВАЕМ (17.12.2026, та же
            # находка: раньше `continue` молча УДАЛЯЛ план целиком — соседние
            # существительные одной фразы (разрыв слов 0.3-0.6с — обычное
            # дело) теряли карточку насовсем, анкетный гейт считает только
            # количество записей, не итоговое время, и пропажу не ловит.
            # Сдвигаем t0 вперёд ровно настолько, чтобы выдержать зазор —
            # контент остаётся, просто плотнее по времени; дропаем только
            # если сдвиг вылезает за конец самой реплики (редкий остаток).
            clean = []
            for pl in out:
                if clean and pl[0] - clean[-1][0] < 1.0:
                    pl = [clean[-1][0] + 1.0, pl[1], pl[2]]
                if pl[0] >= dur:
                    continue
                clean.append(pl)
            out = clean
    if not out:
        fn, snd = plan_po_materialu(r)
        if fn is None:
            fn, snd = plan_slovo(udar_tekst(a) or (text.split(",")[0][:24] if text else "…"), C.WHITE), [("impact", 0.0)]
        out = [[0.0, fn, snd]]
    _intro = float(r["start_sec"]) < GRANICA
    # ЗВУК ДВИЖКА — ТОЛЬКО ДО GRANICA, В ТЕЛЕ НОЛЬ (16.12.2026, его прямое,
    # жёсткое слово: «не поменьше, а ноль» — тело уже несёт звук обычного
    # конвейера сборки, движковые клики/импакты/свуши там лишние, «голова
    # трещит»). Выше по функции звук вешался на каждый план ОДИНАКОВО для
    # intro и тела — здесь просто срезаем его для тела, не трогая сами планы.
    if not _intro:
        out = [[t0, fn, []] for t0, fn, _snd in out]
    return razbit_dlinnye(out, dur, intro=_intro)


def _beat(fn, off, z):
    """второй план того же материала: продолжение по времени + скачок ближе (приём образца narva2 / push)"""
    def _f(tt, d):
        img = fn(tt + off, d + off)
        return V.zoom_at(img, z, W * 0.5, H * 0.62)
    return _f


def razbit_dlinnye(out, dur, intro):
    """БЕШЕНАЯ ДИНАМИКА держится кодом, не анкетой (его слово 15.12.2026): во вступлении план длиннее 2,6 с
    режется на два — на 58 % длины монтажный скачок ближе (×1,22) с ударом и звуком; в теле — план длиннее 7 с, скачок ×1,12.

    ЗАПРЕТ ЗУМ-СКАЧКА НА ГРАФИКЕ/ТЕКСТЕ (18.12.2026, его прямое злое слово: «слова не
    должны улетать за экран, никогда»). `_beat` зумит кадр В ФИКСИРОВАННУЮ ТОЧКУ
    (W*0.5, H*0.62) — у настоящего видео/фото там есть поле (Ken Burns их для этого и
    снимал), а у карточки/списка/вердикта/карты текст стоит ПРИЖАТЫМ к своим полям
    (SAFE_X, заголовок сверху) без запаса: тот же зум утаскивает буквы за кадр.
    Авто-скачок разрешён ТОЛЬКО когда план сам пометил себя `fn.zoom_punch_ok = True`
    (см. `plan_video`/`plan_foto`) — все рисованные типы (spisok/verdict/doc/karta/
    stena/shkala/portrety/наши карточки конвейера и т.д.) этот флаг не ставят и
    остаются одним кадром на всю длину, без скачка: их собственная анимация
    (печать по буквам, вылет, типографика) уже даёт движение без риска обрезать текст."""
    # скачок был ×1,22 (вступление) / ×1,12 (тело): срезал до 18% кадра, и буквы надписей/карточек уходили за экран —
    # его слово 22.12.2026 («буквы надписи выходят за экран, не читаются, я бы не хотел, чтобы так было»). Теперь мягкий
    # толчок ×1,06 / ×1,05: монтажный шов читается по звуку и смене масштаба, текст остаётся в кадре.
    lim, z = (2.6, 1.06) if intro else (7.0, 1.05)
    res = []
    # звук скачка — ТОЛЬКО во вступлении; в теле авторазрез идёт молча
    # (16.12.2026, его слово, см. plany_repliki)
    beat_snd = (lambda: [("impact", 0.0), ("swoosh", 0.04)]) if intro else (lambda: [])
    for i, (t0, fn, snd) in enumerate(out):
        t1 = out[i + 1][0] if i + 1 < len(out) else dur
        res.append([t0, fn, snd])
        L = t1 - t0
        if L > lim and getattr(fn, "zoom_punch_ok", False):
            ts = t0 + L * 0.58
            res.append([ts, _beat(fn, L * 0.58, z), beat_snd()])
            if intro and L > 5.2:
                ts2 = t0 + L * 0.82
                res.append([ts2, _beat(fn, L * 0.82, z * 1.04), [("impact", 0.0), ("whoosh", 0.04)]])
    return res


def slovo_t(r, slovo):
    """секунда внутри реплики, когда диктор доходит до слова (по voice.srt через core.cue сцены).
    Граница поиска — ОКНО ЭТОЙ РЕПЛИКИ (18.12.2026, живой случай pyat/5min-3: без границы слово,
    которого нет в её тексте дословно/по форме, цеплялось за совпадение в другом конце ролика —
    план уезжал за десятки-сотни секунд, отбрасывался, и реплика держала один статичный кадр)."""
    if not slovo:
        return None
    sid = r["sid"]
    start_abs = float(r["start_sec"])
    end_abs = start_abs + float(r["duration_sec"])
    t = C.cue(sid, slovo, default=None, after_abs=start_abs - 0.3, before_abs=end_abs + 0.6)
    if t is None:
        return None
    return t - (start_abs - C.scene_info(sid)["voice_start"])


def udar_tekst(a):
    u = (a or {}).get("udar") or {}
    return u.get("tekst")


def sloi_repliki(r):
    """наложения поверх планов реплики: слово-удар (slam) и плашки чисел — (t0, fn_layer(t_rel), звук)"""
    a = ANKETA.get(int(r["id"]))
    text = r.get("text", "")
    dur = float(r["duration_sec"])
    lays = []
    u = (a or {}).get("udar") or {}
    if u.get("tekst") and u.get("vid", "slam_white") in ("slam_white", "slam_red"):
        t0 = slovo_t(r, u.get("slovo"))
        if t0 is None:
            t0 = dur * 0.45
        col = C.RED if u.get("vid") == "slam_red" else C.WHITE
        txt = u["tekst"].upper()
        px = 150 if len(txt) <= 10 else (110 if len(txt) <= 18 else 80)
        # «bottom» поднят с 0.86 на 0.76 (16.12.2026, его слово про «кашу»):
        # кегль слова-удара до 150px, центр на 0.86*H=929 уходил нижним
        # краем текста прямо в полосу субтитров канала (~935-1005). На
        # 0.76*H=821 нижний край остаётся на ~896 — выше субтитра с запасом.
        y = H * 0.5 if u.get("mesto", "center") == "center" else (H * 0.14 if u["mesto"] == "top" else H * 0.76)
        lays.append((t0, (lambda tt, _txt=txt, _px=px, _y=y, _c=col: n.slam_zhivoy(_txt, C.seg(tt, 0.0, 0.3), _y, _px, _c)), "impact" if col == C.WHITE else "thud"))   # 26.12: удар с виньеткой (udar_zhivoy)
    chisla = [s for s in tipy(a) if s.get("tip") == "number"]
    if not chisla and a is None:
        chisla = [{"tekst": c} for c in chisla_v_tekste(text)]
    for i, s in enumerate(chisla[:3]):
        t0 = slovo_t(r, s.get("slovo"))
        if t0 is None:
            t0 = dur * 0.3 + i * 0.8
        txt = (s.get("tekst") or "").upper()
        if not txt:
            continue
        cy = H * (0.30 + 0.20 * i)
        lays.append((t0, (lambda tt, _txt=txt, _cy=cy, _sub=s.get("pod"): n.plate(_txt, C.seg(tt, 0.0, 0.35), W * 0.22, _cy, px=96, sub=_sub)), "cash" if any(x in txt for x in ("$", "€", "₽", "МЛРД", "ТРЛН", "МЛН")) else "impact"))
    return lays


# ─────────────────────────── сцена рендера = группа реплик ───────────────────────────
PLANY = {}   # sid → список (t_сцены, звук) — для zvuk_events.py


def build(sid):
    info = C.scene_info(sid)
    repl = [REPL[i] for i in info["repliki"]]
    v0 = info["voice_start"]
    cuts = []     # (t_сцены, fn(tt, d))
    hit_list = []
    overl = []    # (t_сцены, fn_layer(t_rel))
    sounds = []
    for r in repl:
        base = float(r["start_sec"]) - v0
        _intro_r = float(r["start_sec"]) < GRANICA
        for t0, fn, snd in plany_repliki(r):
            cuts.append((base + t0, fn))
            hit_list.append((base + t0, 0.45))
            for name, trel in snd:
                sounds.append((base + t0 + trel, name))
        for t0, fl, snd in sloi_repliki(r):
            overl.append((base + t0, base + float(r["duration_sec"]), fl))
            hit_list.append((base + t0, 0.35))
            # слой (слово-удар/плашка) рисуется в теле как и раньше —
            # звук к нему только во вступлении (16.12.2026, его слово)
            if not _intro_r:
                continue
            sounds.append((base + t0, snd))
    cuts.sort(key=lambda x: x[0])
    if not cuts or cuts[0][0] > 0.01:
        cuts.insert(0, (0.0, plan_slovo("…", C.WHITE)))
    PLANY[sid] = sorted(sounds)
    last = (sid == C._load_timing()[0]["scenes"][-1]["id"])

    def fn(t, dur):
        f, tt, d = shots(t, cuts, dur)
        img = f(tt, d)
        lays = [fl(t - t0) for t0, t1, fl in overl if t0 <= t < min(t1, t0 + 2.6)]
        img = lo(img, lays)
        img = hits(img, t, hit_list)
        return fin(img, t, dur, fo=0.4 if last else 0.0)
    return fn


for _s in C._load_timing()[0]["scenes"]:
    SCENES[_s["id"]] = build(_s["id"])
