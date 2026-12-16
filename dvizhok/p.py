#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПЛАНЕТА 06-12 «Что за спешка?» — предметы ролика: карты Европы/Балтики/Кавказа, документ с подписями,
секундомер, список условий, отпечатки из постов, портреты по фамилиям, космос кодом, шкала «к концу выпуска»."""
import math
import os
import glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C
import fx
import k
import karta as K
import m
import vfx as V
from core import W, H, SS
from vfx import SAFE_X, SAFE_Y, word, label, red_line

# ─────────────────────────── карты ───────────────────────────
EUR = K.Okno(lon=(-20.0, 55.0), lat=(34.0, 62.0))     # Европа с Москвой
BALT = K.Okno(lon=(13.0, 41.0), lat=(52.5, 61.0))     # Калининград · Литва · Эстония · Финский залив
POL = K.Okno(lon=(12.0, 39.0), lat=(46.5, 56.0))      # Польша и запад Украины — перехват
KAVK = K.Okno(lon=(36.0, 53.7), lat=(37.5, 45.0))     # Южный Кавказ
K.CITIES.update({"Варшава": (21.01, 52.23), "Берлин": (13.40, 52.52), "Париж": (2.35, 48.86), "Лондон": (-0.13, 51.51),
                 "Рим": (12.50, 41.90), "Калининград": (20.51, 54.71), "Вильнюс": (25.28, 54.69), "Таллин": (24.75, 59.44),
                 "Хельсинки": (24.94, 60.17), "Нарва": (28.19, 59.38), "Баку": (49.87, 40.41), "Ереван": (44.51, 40.18),
                 "Гюмри": (43.84, 40.79), "Тбилиси": (44.83, 41.72), "Жешув": (22.0, 50.04), "Львов": (24.03, 49.84)})
FIN_GULF = [(23.0, 59.9), (24.2, 59.55), (26.0, 59.6), (28.0, 59.75), (29.6, 60.0), (30.1, 60.1), (28.6, 60.42),
            (26.6, 60.42), (24.6, 60.25), (23.0, 60.05)]
NARVA_ARROW = [(29.3, 59.35), (28.2, 59.37), (27.0, 59.3), (26.2, 59.2)]
RAKETA = [(36.6, 50.6), (33.0, 50.9), (29.0, 50.9), (25.5, 50.5), (24.0, 50.1)]   # с востока к польской границе
EUR5 = ["United Kingdom", "France", "Germany", "Italy", "Poland"]
KALININGRAD = [(19.6, 54.45), (19.9, 54.72), (20.6, 55.0), (21.3, 55.27), (22.85, 55.1), (22.9, 54.4), (21.4, 54.32), (19.6, 54.45)]


def karta(okno, hot, tt, d, key, zoom=0.06, cx=0.5, cy=0.5, light=2.0):
    base = k.map_base(okno, hot, light=light, key=key)
    return C.kb(base, C.clamp(tt / max(d, 0.1)), zoom, cx, cy)


def gorod(okno, names, kk, px=30, side=None, color=C.WHITE):
    return K.city_layer(names, kk, okno=okno, px=px, side=side or {}, color=color)


def strana(okno, names, kk, color=C.RED, fill_a=70, key=None):
    return k.country_layer(okno, names, kk, color=color, fill_a=fill_a, key=key or ("st",) + tuple(names))


def pulse(okno, name, t, kk, color=C.RED):
    return k.pulse(okno, name, t, kk, color=color)


# ─────────────────────────── портреты по фамилиям ───────────────────────────
PORT = {
    "makron": ("foto/persony/МАКРОН/18_2560x1682.jpg", ["Эмманюэль Макрон", "президент Франции"], 0.12),
    "merc": ("foto/persony/МЕРЦ/03_3500x1969.jpg", ["Фридрих Мерц", "канцлер Германии"], 0.10),
    "tusk": ("foto/persony/ТУСК/01_1920x1281.jpg", ["Дональд Туск", "премьер Польши"], 0.08),
    "vdl": ("foto/persony/ФОН-ДЕР-ЛЯЙЕН/07_2560x1707.jpg", ["Урсула фон дер Ляйен", "глава Еврокомиссии"], 0.08),
    "rutte": ("foto/persony/РЮТТЕ/01_5728x3824.jpg", ["Марк Рютте", "генсек НАТО"], 0.10),
    "kallas": ("foto/persony/КАЛЛАС/01_2160x1200.jpg", ["Кая Каллас", "дипломатия ЕС"], 0.10),
    "fico": ("foto/persony/ФИЦО/15_2072x1166.jpg", ["Роберт Фицо", "премьер Словакии"], 0.10),
    "witkoff": ("foto/persony/УИТКОФФ/13_1999x1333.jpg", ["Стив Уиткофф", "спецпосланник США"], 0.10),
    "rubio": ("foto/persony/РУБИО/16_1920x1080.jpg", ["Марко Рубио", "госсекретарь США"], 0.10),
}
VPORT = {   # живые портреты: клип базы, кроп (zoom, cx, cy) и подпись
    "putin": ("foto/persony/ПУТИН/20261115_rxIGLl_01.mp4", 1.25, 0.55, 0.45, ("Владимир Путин", None, "kremlin.ru")),
    "trump": ("foto/persony/ТРАМП/20261115_Hz9qiV_01.mp4", 1.15, 0.5, 0.45, ("Дональд Трамп", None, "Белый дом")),
    "zelensky": ("foto/persony/ЗЕЛЕНСКИЙ/20261105_TaU3ma_01.mp4", 1.9, 0.22, 0.45, ("Владимир Зеленский", None, "president.gov.ua")),
}
_pc = {}


def portret(who, kk, t=0.0, cx=W * 0.78, cy=H * 0.52, h=560, ang=-1.5, rise=50.0, a=1.0, bw=False):
    """портрет-отпечаток по фамилии: белое поле, снимок, подпись курсивом"""
    if kk <= 0:
        return None
    fname, lines, cyc = PORT[who]
    key = ("p", who, h, bw)
    if key not in _pc:
        _pc[key] = V.portret(fname, int(h * 0.74), h, lines, bw=bw, cy_crop=cyc)
    return V.portret_layer(_pc[key], cx, cy, kk, ang=ang, rise=rise, a=a)


def lico(who, tt, d, zoom=0.28, cx=0.5, cy=0.35, cap=True):
    """лицо во весь кадр: быстрый наезд, тёмный строй, подпись именем"""
    fname, lines, _ = PORT[who]
    c = (lines[0], lines[1], None) if cap else None
    return m.foto_kb(fname, tt, d, cap=c, zoom=zoom, cx=cx, cy=cy, k_grade=0.55)


def zhivoy(who, tt, src=0.0, cap=True, push=0.04, hand=1.5, dark=1.0):
    """живой портрет (клип базы) с подписью"""
    fname, zoom, cx, cy, c = VPORT[who]
    return m.hron("vp_" + who, fname, tt, src=src, cap=c if cap else None, push=push, hand=hand, k_grade=0.6,
                  dark=dark, zoom=zoom, cx=cx, cy=cy)


# ─────────────────────────── отпечатки из постов и хроника ───────────────────────────
TG = {
    "zayavlenie": ("tg/OstashkoNews_230389_photo0.jpg", "Макрон · Мерц · Зеленский — «Die Zeit»"),
    "soldaty": ("tg/banksta_106886_photo0.jpg", "«The State of Britain» · 500 военных провалили тесты"),
    "dailymail": ("tg/kozakrichala_57142_photo0.jpg", "«Daily Mail» · британцев не отправили в Эстонию"),
    "nauseda": ("tg/OstashkoNews_230343_photo0.jpg", "LRT · Науседа о «блокаде Калининграда»"),
    "germania": ("tg/OstashkoNews_230191_photo0.jpg", "«Süddeutsche Zeitung» · миллиарды на космос"),
    "pashinyan": ("tg/OstashkoNews_230226_photo0.jpg", "Никол Пашинян · пограничники до 2029"),
    "kovyor": ("tg/OstashkoNews_230102_photo1.jpg", "Баку — Вашингтон · ковёр для Трампа"),
    "fico": ("tg/OstashkoNews_230367_photo0.jpg", "Фицо о соболином мехе"),
    "vizy": ("tg/OstashkoNews_230233_photo0.jpg", "визы: Франция и Испания режут"),
}


def otpechatok(key, kk, t, cx=W / 2, cy=H * 0.5, w=1000, rot=0.0, rise=50, cap=True):
    """фото из поста — только отпечатком (исходник мелкий), с подписью источника"""
    if kk <= 0:
        return None
    name, c = TG[key]
    return k.foto_card(name, kk, t, cx=cx, cy=cy, w=w, cap=c if cap else None, bw=False, rot=rot, rise=rise)


def hron(key, name, tt, src=0.0, cap=None, zoom=1.0, cx=0.5, cy=0.5, push=0.04, hand=1.8, dark=1.0, k_grade=0.6):
    return m.hron(key, name, tt, src=src, cap=cap, push=push, hand=hand, k_grade=k_grade, dark=dark, zoom=zoom, cx=cx, cy=cy)


def foto(name, tt, d, cap=None, zoom=0.10, cx=0.5, cy=0.45, dark=0.0):
    img = m.foto_kb(name, tt, d, cap=cap, zoom=zoom, cx=cx, cy=cy, k_grade=0.5)
    return C.fade(img, 1 - dark) if dark > 0 else img


# ─────────────────────────── документ с подписями ───────────────────────────
ROWS = ["Великобритания", "Франция", "Германия", "Италия", "Польша", "Украина", "Евросоюз", "НАТО"]
_doc = {}


def _podpis(seed, w=230, h=46):
    rng = np.random.default_rng(seed)
    pts = []
    x = 0.0
    y = h * 0.6
    while x < w:
        x += rng.uniform(6, 18)
        y = h * 0.5 + rng.uniform(-0.45, 0.45) * h
        pts.append((x, y))
    return pts


def dokument(k_rows, k_cursor_t=0.0, k_stamp=0.0, size=(1240, 880)):
    """лист «СОВМЕСТНОЕ ЗАЯВЛЕНИЕ»: подписи сторон появляются по k_rows[i], строка США пустая с курсором, штамп НЕ ПОДПИСАНО"""
    w, h = size
    s = 2
    key = ("doc",)
    if key not in _doc:
        pap = C.paper(w * s, h * s, seed=5, tone=(226, 220, 206), dark=0.0).convert("RGBA")
        d = ImageDraw.Draw(pap)
        f1 = C.font("head", 44 * s)
        f2 = C.font("serif", 30 * s)
        f3 = C.font("mono", 22 * s)
        C.tracked(d, (w / 2) * s, 90 * s, "СОВМЕСТНОЕ ЗАЯВЛЕНИЕ", f1, (40, 38, 36, 255), 0.14, "ms")
        d.text(((w / 2) * s, 128 * s), "о готовности к переговорам с Россией", font=f2, fill=(80, 76, 70, 255), anchor="ms")
        d.line([(80 * s, 150 * s), ((w - 80) * s, 150 * s)], fill=(120, 110, 95, 255), width=2 * s)
        y0 = 215
        for i, name in enumerate(ROWS + ["США"]):
            y = y0 + i * 66
            d.text((110 * s, y * s), name, font=f2, fill=(50, 46, 42, 255), anchor="ls")
            d.text((560 * s, y * s), "подпись", font=f3, fill=(150, 140, 125, 255), anchor="ls")
            d.line([(680 * s, (y + 6) * s), ((w - 110) * s, (y + 6) * s)], fill=(150, 140, 125, 255), width=2 * s)
        _doc[key] = pap
    pap = _doc[key].copy()
    d = ImageDraw.Draw(pap)
    y0 = 215
    for i, kk in enumerate(k_rows):
        if kk <= 0:
            continue
        pts = _podpis(31 + i)
        n = max(2, int(len(pts) * C.clamp(kk)))
        line = [((700 + x) * s, (y0 + i * 66 - 26 + y) * s) for x, y in pts[:n]]
        d.line(line, fill=(28, 36, 92, 255), width=3 * s, joint="curve")
    # курсор в строке США
    if k_cursor_t > 0 and int(k_cursor_t * 2.5) % 2 == 0:
        y = y0 + 8 * 66
        d.rectangle([700 * s, (y - 30) * s, 704 * s, (y + 2) * s], fill=(40, 38, 36, 255))
    out = pap.resize((w, h), Image.LANCZOS)
    return out


def dokument_layer(k_in, k_rows, t, k_stamp=0.0, cx=W / 2, cy=H * 0.5 + 10, scale=1.0, cursor=True):
    if k_in <= 0:
        return None
    kk = C.out_cubic(C.clamp(k_in))
    card = dokument(k_rows, t if cursor else 0.0)
    lay = V.card_layer(card, cx, cy + (1 - kk) * 60, scale=scale * (0.94 + 0.06 * kk), rot=-1.2, a=C.clamp(k_in * 2))
    if k_stamp > 0:
        st = m.shtamp("НЕ ПОДПИСАНО", k_stamp, cx + 150 * scale, cy + 300 * scale, angle=-11.0, px=74)
        lay = Image.alpha_composite(lay, st)
    return lay


# ─────────────────────────── секундомер ───────────────────────────
def sekundomer(t, kk, cx=W / 2, cy=H * 0.5, r=300, speed=1.6, a=1.0, color=C.WHITE):
    """секундомер: кольцо, засечки, красная стрелка летит по кругу (speed об/с); kk — появление"""
    if kk <= 0:
        return None
    s = SS
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    e = C.out_back(C.clamp(kk))
    rr = r * (0.7 + 0.3 * e)
    al = int(255 * C.clamp(kk * 2) * a)
    # корпус
    d.ellipse([(cx - rr) * s, (cy - rr) * s, (cx + rr) * s, (cy + rr) * s], fill=(12, 12, 15, int(al * 0.85)), outline=color + (al,), width=6 * s)
    d.rectangle([(cx - 22) * s, (cy - rr - 42) * s, (cx + 22) * s, (cy - rr + 6) * s], fill=color + (al,))
    for i in range(60):
        ang = math.radians(i * 6 - 90)
        L = 26 if i % 5 == 0 else 12
        wdt = 5 if i % 5 == 0 else 2
        x1, y1 = cx + (rr - 16) * math.cos(ang), cy + (rr - 16) * math.sin(ang)
        x2, y2 = cx + (rr - 16 - L) * math.cos(ang), cy + (rr - 16 - L) * math.sin(ang)
        d.line([(x1 * s, y1 * s), (x2 * s, y2 * s)], fill=color + (al,), width=wdt * s)
    # стрелка со шлейфом
    ang0 = (t * speed * 360.0) % 360.0
    for j in range(8, 0, -1):
        ang = math.radians(ang0 - j * 5 - 90)
        aa = int(al * (1 - j / 9.0) * 0.5)
        d.line([(cx * s, cy * s), ((cx + (rr - 50) * math.cos(ang)) * s, (cy + (rr - 50) * math.sin(ang)) * s)], fill=C.RED + (aa,), width=8 * s)
    ang = math.radians(ang0 - 90)
    d.line([(cx * s, cy * s), ((cx + (rr - 50) * math.cos(ang)) * s, (cy + (rr - 50) * math.sin(ang)) * s)], fill=C.RED + (al,), width=8 * s)
    d.ellipse([(cx - 16) * s, (cy - 16) * s, (cx + 16) * s, (cy + 16) * s], fill=C.RED + (al,))
    return C.done(lay)


# ─────────────────────────── условия, которые «куда-то делись» ───────────────────────────
USLOVIYA = ["СНАЧАЛА ПЕРЕМИРИЕ", "ОСТАНОВИТЬСЯ", "ВЫПОЛНИТЬ УСЛОВИЯ", "И ТОЛЬКО ПОТОМ — РАЗГОВОР"]


def usloviya(ks_in, ks_strike, t, x=SAFE_X + 60, y0=H * 0.30, px=70, gap=124):
    lays = []
    for i, text in enumerate(USLOVIYA):
        ki = ks_in[i] if i < len(ks_in) else 0.0
        if ki <= 0:
            continue
        y = y0 + i * gap
        lays.append(fx.typed(text, ki, kind="head", px=px, color=C.WHITE, x=x, y=y, track=0.06, cur=False))
        ks = ks_strike[i] if i < len(ks_strike) else 0.0
        if ks > 0:
            d0 = ImageDraw.Draw(Image.new("RGB", (4, 4)))
            tw = C.text_w(d0, text, C.font("head", px), 0.06)
            lays.append(red_line(ks, x - 10, x + tw + 10, y - px * 0.33, 7))
    return lays


# ─────────────────────────── космос кодом ───────────────────────────
_stars = {}


def kosmos(t, d, seed=3):
    """звёздное поле с дугой планеты, спутник с панелями, лазерный луч снизу слева и вспышка на попадании"""
    key = ("stars", seed)
    if key not in _stars:
        rng = np.random.default_rng(seed)
        im = Image.new("RGB", (W * 2, H * 2), (4, 5, 9))
        dd = ImageDraw.Draw(im)
        for _ in range(900):
            x, y = rng.uniform(0, W * 2), rng.uniform(0, H * 2)
            r = rng.uniform(0.6, 2.6)
            b = int(rng.uniform(120, 255))
            dd.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 10)))
        _stars[key] = im.resize((W, H), Image.LANCZOS)
    img = C.kb(_stars[key], C.clamp(t / max(d, 0.1)), 0.05, 0.5, 0.5)
    s = SS
    lay = C.layer()
    dr = ImageDraw.Draw(lay)
    # планета — тёмная дуга внизу с тонкой атмосферой
    R = W * 1.35
    dr.ellipse([(W / 2 - R) * s, (H * 0.86) * s, (W / 2 + R) * s, (H * 0.86 + 2 * R) * s], fill=(18, 26, 40, 255), outline=(70, 110, 160, 255), width=8 * s)
    # спутник
    sx, sy = W * 0.62 + 40 * math.sin(t * 0.7), H * 0.36 + 18 * math.sin(t * 1.1)
    ang = math.radians(-18 + 4 * math.sin(t * 0.5))
    def rot(px, py):
        return (sx + px * math.cos(ang) - py * math.sin(ang)) * s, (sy + px * math.sin(ang) + py * math.cos(ang)) * s
    body = [rot(-70, -45), rot(70, -45), rot(70, 45), rot(-70, 45)]
    dr.polygon(body, fill=(190, 192, 200, 255), outline=(240, 240, 244, 255), width=3 * s)
    for sgn in (-1, 1):
        pan = [rot(sgn * 80, -30), rot(sgn * 330, -30), rot(sgn * 330, 30), rot(sgn * 80, 30)]
        dr.polygon(pan, fill=(30, 48, 110, 255), outline=(150, 170, 230, 255), width=3 * s)
        for i in range(1, 6):
            a0, a1 = rot(sgn * (80 + i * 42), -30), rot(sgn * (80 + i * 42), 30)
            dr.line([a0, a1], fill=(120, 140, 200, 255), width=2 * s)
    dr.ellipse([rot(-26, -26)[0], rot(-26, -26)[1], rot(26, 26)[0], rot(26, 26)[1]], outline=(255, 255, 255, 255), width=3 * s)
    out = C.done(lay)
    img = C.over(img, out).convert("RGB")
    # луч: растёт снизу слева к спутнику за 0,5 с, потом вспышка и дрожь
    kb = C.seg(t, 0.35, 0.85)
    if kb > 0:
        x0, y0 = W * 0.12, H * 1.02
        ex, ey = x0 + (sx - x0) * kb, y0 + (sy - y0) * kb
        glow = C.layer()
        g = ImageDraw.Draw(glow)
        g.line([(x0 * s, y0 * s), (ex * s, ey * s)], fill=C.RED + (110,), width=26 * s)
        glow = C.done(glow).filter(ImageFilter.GaussianBlur(10))
        core = C.layer()
        g = ImageDraw.Draw(core)
        g.line([(x0 * s, y0 * s), (ex * s, ey * s)], fill=(255, 120, 110, 255), width=5 * s)
        img = C.over(img, glow, C.done(core)).convert("RGB")
        if kb >= 1:
            kf = C.seg(t, 0.85, 1.05)
            fl = C.layer()
            g = ImageDraw.Draw(fl)
            rr = 60 + 260 * kf
            g.ellipse([(sx - rr) * s, (sy - rr) * s, (sx + rr) * s, (sy + rr) * s], fill=(255, 230, 220, int(230 * (1 - kf))))
            img = C.over(img, C.done(fl).filter(ImageFilter.GaussianBlur(18))).convert("RGB")
    return img


# ─────────────────────────── шкала «к концу выпуска» ───────────────────────────
def shkala_obeshchanie(kk, kd, y=H * 0.52):
    lays = [k.shkala(kk, [(0.07, "СЕЙЧАС"), (0.96, "?")], y=y)]
    if kd > 0:
        x0, x1 = SAFE_X + 60, W - SAFE_X - 60
        x = x0 + (x1 - x0) * C.in_out(C.clamp(kd))
        s = SS
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        for j in range(10, 0, -1):
            xx = x - j * 9
            d.ellipse([(xx - 12) * s, (y - 12) * s, (xx + 12) * s, (y + 12) * s], fill=C.RED + (int(120 * (1 - j / 11.0)),))
        d.ellipse([(x - 16) * s, (y - 16) * s, (x + 16) * s, (y + 16) * s], fill=C.RED + (255,))
        lays.append(C.done(lay))
    return lays


# ─────────────────────────── стена свежих постов ───────────────────────────
WALL = {1: ("zayavlenie", 1), 2: ("soldaty", 2), 3: ("nauseda", 3), 4: ("germania", 4), 5: ("kovyor", 5)}
_wc = {}


def wall_card(key):
    if key not in _wc:
        name, _ = TG[key]
        im = C.foto(name).convert("RGB")
        w, h = k.CARD_SIZE
        r = max(w / im.size[0], h / im.size[1])
        im = im.resize((int(im.size[0] * r) + 1, int(im.size[1] * r) + 1), Image.LANCZOS)
        x0 = (im.size[0] - w) // 2
        im = im.crop((x0, 0, x0 + w, h))
        card = Image.new("RGB", (w + 28, h + 28), (232, 226, 212))
        card.paste(im, (14, 14))
        _wc[key] = card.resize((w, h), Image.LANCZOS)
    return _wc[key]


def stena(img, ks, labels=None):
    """пять отпечатков постов ложатся на стену (позиции k.CARDS) — ks[i] появление карточки i+1"""
    for n, (key, _) in WALL.items():
        kk = ks[n - 1] if n - 1 < len(ks) else 0.0
        img = k.card_on_wall(img, n, kk, card_img=wall_card(key), label_text=(labels or {}).get(n), label_k=kk)
    return img


def q_card(kk, t, cx=W / 2, cy=H * 0.52, w=360, h=440):
    """карточка со знаком вопроса — то, «к чему готовятся»"""
    if kk <= 0:
        return None
    key = ("q", w, h)
    if key not in _wc:
        card = C.paper(w * 2, h * 2, seed=9, tone=(232, 226, 212), dark=0.0)
        d = ImageDraw.Draw(card)
        C.tracked(d, w, h * 1.35, "?", C.font("head", 520), C.RED, 0.0, "ms")
        _wc[key] = card.resize((w, h), Image.LANCZOS)
    kk2 = C.out_back(C.clamp(kk))
    return V.card_layer(_wc[key], cx, cy, scale=0.6 + 0.4 * kk2, rot=-2.0 + 2.0 * math.sin(t * 0.8), a=C.clamp(kk * 2))
