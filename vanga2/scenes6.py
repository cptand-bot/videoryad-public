#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ванга 2 — блок 6 «ЕВРОПА И ВОСТОК» (сцены 91–100) и блок 7 «ЧЕЛОВЕЧЕСТВО» (101–112)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw

import core as C
import fx
import karta as K
import vfx as V
from core import W, H, SS
from vfx import SAFE_X, SAFE_Y, word, label, red_line, flash, shots, dark_bg, black
from scenes import (cue, src, F, foto, bw, okno, photo_move, cap, digits, map_base, dot, rings, band, CF, CF_FACE, CAP_CF,
                    shot_para, FONT_PARA, FONT_LINE, perevod)
from scenes2 import page, shkala
from scenes3 import katushki, dve_daty, CAP_KO

SCENES = {}


def scene(sid):
    def deco(fn):
        SCENES[sid] = fn
        return fn
    return deco


EUR = K.Okno(lon=(-12.0, 42.0), lat=(34.0, 62.0))
SYR = K.Okno(lon=(30.0, 48.0), lat=(28.0, 40.0))
WLD = K.Okno(lon=(-130.0, 150.0), lat=(-30.0, 75.0))
K.CITIES.update({"Дамаск": (36.29, 33.51), "Париж": (2.35, 48.86)})


def frost(img, k, seed=3):
    """иней по краям кадра"""
    if k <= 0:
        return img
    a = np.asarray(img, np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    edge = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / (0.5 * H)
    rng = np.random.default_rng(seed)
    noise = rng.random((H // 8 + 1, W // 8 + 1))
    noise = np.kron(noise, np.ones((8, 8)))[:H, :W]
    m = np.clip((k * 0.7 - edge + 0.15 * noise) / 0.35, 0, 1)[..., None] * 0.6
    a = a * (1 - m) + np.array([215, 225, 235], np.float32) * m
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def shadow_sweep(img, k):
    """чёрная тень наползает с востока (справа)"""
    if k <= 0:
        return img
    a = np.asarray(img, np.float32)
    xx = np.linspace(0, 1, W)[None, :, None]
    m = np.clip((xx - (1.0 - k * 1.2)) / 0.35, 0, 1) * 0.8
    return Image.fromarray((a * (1 - m)).astype(np.uint8), "RGB")


# ═════════════════════════ 91 · титр ЕВРОПА · пустые Елисейские поля · три слова ═════════════════════════
@scene("91")
def s91(t, dur):
    c_hol = cue("91", "Холодная пустая Европа", 0)
    c_tri = cue("91", "Три слова", 24)
    c_pech = cue("91", "Их печатали под её именем", 35)

    def a_title(tt, d):
        return C.act_title("6", "Европа", tt, 1.5)

    def b_paris(tt, d):
        img = photo_move("evropa_pustye_ulicy*.jpg", tt, d, 0.08, 0.5, 0.5, pan=0.04)
        return C.over(img, cap("Париж", "Елисейские поля · 2020", None, C.seg(tt, 1.0, 1.6))).convert("RGB")

    def c_mars(tt, d):
        img = photo_move("evropa_pustye_champ*.jpg", tt, d, 0.08, 0.5, 0.45, pan=-0.04)
        img = frost(img, C.seg(tt, 0.0, 3.0))
        ks = [C.seg(tt, 0.0, 0.5), C.seg(tt, 0.5, 1.0), C.seg(tt, 1.0, 1.5)]
        lays = [band(k=ks[0])]
        for i, (w_, k) in enumerate(zip(["ХОЛОДНАЯ", "ПУСТАЯ", "ЕВРОПА"], ks)):
            lays.append(word(w_, k, H * 0.56, 92, "head", C.WHITE, 0.08, x=W * (0.20 + 0.30 * i), rise=30))
        lays.append(label("ПЕЧАТАЛИ ПОД ЕЁ ИМЕНЕМ ЕЩЁ В ДЕВЯНОСТЫХ", C.seg(tt, c_pech - c_hol, c_pech - c_hol + 0.6), H - 120, 30, C.WHITE))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_title), (1.5, b_paris), (c_hol - 0.2, c_mars)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 92 · чёрная тень · чужестранцы · Запад — Восток ═════════════════════════
@scene("92")
def s92(t, dur):
    c_i = cue("92", "И рядом другие", 0)
    c_ten = cue("92", "На Европу ляжет чёрная тень", 16)
    c_chuzh = cue("92", "Править ею придут чужестранцы", 46)
    c_zapad = cue("92", "Запад опустится", 78)
    c_vostok = cue("92", "Восток поднимется", 95)
    img = map_base(EUR, "France", t / max(dur, 1), 0.04, 0.5, 0.5, bright=1.5)
    img = shadow_sweep(img, C.seg(t, c_ten, c_ten + 3.0))
    ks = [C.seg(t, c_ten, c_ten + 0.5), C.seg(t, c_chuzh, c_chuzh + 0.5), C.seg(t, c_zapad, c_zapad + 0.5), C.seg(t, c_vostok, c_vostok + 0.5)]
    lays = V.quote_lines(["На Европу ляжет чёрная тень.", "Править ею придут чужестранцы.", "Запад опустится.", "Восток поднимется."], ks, y0=H * 0.26, px=62, lead=1.5)
    lays.append(label("ПРИПИСЫВАЮТ", C.seg(t, c_i + 0.5, c_i + 1.0), H - 120, 30, C.WHITE))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.35)


# ═════════════════════════ 93 · рожать будет некому ═════════════════════════
@scene("93")
def s93(t, dur):
    c_i = cue("93", "И совсем горькое", 0)
    c_rozh = cue("93", "Рожать в Европе будет некому", 18)
    img = photo_move("evropa_pustye_champ*.jpg", t, dur, 0.10, 0.4, 0.6, pan=0.06, dark=0.35, k_bw=0.8)
    kr = C.seg(t, c_rozh, c_rozh + 0.6)
    lays = [cap("Париж", "2020", None, C.seg(t, 0.3, 0.8)), band(k=kr), word("РОЖАТЬ БУДЕТ НЕКОМУ", kr, H * 0.56, 110, "head", C.WHITE, 0.08, rise=40, maxw=W - 2 * SAFE_X)]
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.35)


# ═════════════════════════ 94 · когда? · ещё Сирия не пала ═════════════════════════
@scene("94")
def s94(t, dur):
    c_kogda = cue("94", "Когда", 0)
    c_primetu = cue("94", "Но одну примету", 14)
    c_sprosili = cue("94", "Её спросили о большой войне", 55)
    c_neskoro = cue("94", "не скоро", 112)
    c_siriya = cue("94", "Ещё Сирия не пала", 122)

    def a_q(tt, d):
        img = black()
        return C.over(img, word("КОГДА?", C.seg(tt, 0.0, 0.4), H * 0.52, 190, "head", C.WHITE, 0.1, rise=40),
                      label("СРОКА НЕТ", C.seg(tt, 0.7, 1.1), H * 0.66, 40)).convert("RGB")

    def b_fontanka(tt, d):
        kq = C.seg(tt, c_siriya - c_sprosili, c_siriya - c_sprosili + 0.7)
        img = shot_para("fontanka", FONT_PARA, FONT_LINE, C.seg(tt, 0.0, d), kq, t)
        lays = [label("ФОНТАНКА.РУ · 29 АВГУСТА 2013", C.seg(tt, 0.1, 0.5), 130, 30, C.WHITE),
                word("НЕ СКОРО", C.seg(tt, c_neskoro - c_sprosili, c_neskoro - c_sprosili + 0.4), H - 150, 84, "head", C.WHITE, 0.06, x=W * 0.26, rise=30),
                word("«ЕЩЁ СИРИЯ НЕ ПАЛА»", C.seg(kq, 0.5, 1.0), H - 150, 84, "head", C.WHITE, 0.04, x=W * 0.66, rise=30)]
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_q), (c_sprosili - 0.3, b_fontanka)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 95 · 2013 → стоит год, пять, десять ═════════════════════════
@scene("95")
def s95(t, dur):
    c_2013 = cue("95", "Две тысячи тринадцатый", 0)
    c_gorit = cue("95", "Сирия горит но стоит", 62)
    c_god = cue("95", "Стоит год", 85)
    c_pyat = cue("95", "Пять", 96)
    c_desyat = cue("95", "Десять", 102)
    img = map_base(SYR, "Syria", t / max(dur, 1), 0.06, 0.5, 0.5, bright=1.5)
    # Сирия горит: красная пульсация зоны
    k = C.seg(t, c_gorit, c_gorit + 1.0)
    syr = [(35.8, 32.4), (36.4, 32.4), (38.8, 33.4), (41.0, 34.4), (42.4, 37.1), (40.0, 37.0), (37.0, 36.8), (36.6, 36.2), (35.9, 35.9), (35.8, 34.6)]
    puls = 0.5 + 0.5 * math.sin(t * 5)
    lays = [K.zone_layer(syr, k, okno=SYR, color=C.RED, fill_a=int(60 + 60 * puls), outline=True, hatch=False), dot(SYR, "Дамаск", 1.0),
            K.city_layer(["Дамаск"], 1.0, okno=SYR, px=34)]
    vals = ["2013", "2014", "2018", "2023", "2024"]
    kk = C.seg(t, c_god, c_desyat + 0.6)
    lays.append(fx.flip_number(vals, kk, W * 0.78, H * 0.30, 170, C.WHITE))
    lays.append(label("СТОИТ", C.seg(t, c_god, c_god + 0.4), H * 0.30 + 80, 36, C.WHITE, x=W * 0.78, track=0.4))
    lays.append(K.date_tag("2013", C.seg(t, c_2013, c_2013 + 0.5), px=56, sub="напечатано"))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 96 · Дамаск падает за одну ночь ═════════════════════════
@scene("96")
def s96(t, dur):
    c_11 = cue("96", "Одиннадцать лет спустя", 0)
    c_padaet = cue("96", "Дамаск падает", 23)
    c_noch = cue("96", "за одну ночь", 37)

    def a_crowd(tt, d):
        img = photo_move("damask_sirijcy*.jpg", tt, d, 0.12, 0.5, 0.45, pan=0.05)
        return C.over(img, cap("Дамаск", "декабрь 2024", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def b_portret(tt, d):
        img = photo_move("damask_portret*.jpg", tt, d, 0.14, 0.5, 0.45)
        kn = C.seg(tt, c_noch - c_padaet, c_noch - c_padaet + 0.5)
        return C.over(img, K.date_tag("8 ДЕКАБРЯ 2024", C.seg(tt, 0.0, 0.5), px=56), band(k=kn),
                      word("ЗА ОДНУ НОЧЬ", kn, H * 0.56, 130, "head", C.WHITE, 0.08, rise=40), cap("Дамаск", "8 декабря 2024", None, 1.0)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_crowd), (c_padaet, b_portret)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 97 · книга Димовой · победитель не тот ═════════════════════════
DIMOVA = ["«Сирия рухнет к ногам победителя.", "Но победитель окажется не тот»."]


@scene("97")
def s97(t, dur):
    c_v = cue("97", "В книге о ней есть продолжение", 0)
    c_ruhnet = cue("97", "Сирия рухнет", 32)
    c_ne_tot = cue("97", "Но победитель окажется не тот", 64)
    ks = [C.seg(t, c_ruhnet, c_ruhnet + 0.6), C.seg(t, c_ne_tot, c_ne_tot + 0.6)]
    img = page(DIMOVA, ks, src_k=C.seg(t, c_ne_tot + 0.8, c_ne_tot + 1.3), src_text="по книге Надежды Димовой", y0=H * 0.38, px=72)
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 98 · кто победитель · 10 миллионов · Белый дом ═════════════════════════
@scene("98")
def s98(t, dur):
    c_kto = cue("98", "Кто же победитель", 0)
    c_amer = cue("98", "Америка которая годами", 20)
    c_ros = cue("98", "Россия которая его держала", 82)
    c_stol = cue("98", "В столицу въехали люди", 138)
    c_golovu = cue("98", "За голову их командира", 215)
    c_mln = cue("98", "десять миллионов долларов", 260)
    c_god = cue("98", "Меньше чем через год", 290)
    c_bd = cue("98", "его принимали в Белом доме", 311)

    def a_flags(tt, d):
        img = map_base(WLD, "Syria", tt / max(d, 1), 0.03, 0.55, 0.45, bright=1.4)
        ka = C.seg(tt, c_amer - c_kto, c_amer - c_kto + 0.6)
        kr = C.seg(tt, c_ros - c_kto, c_ros - c_kto + 0.6)
        lays = [word("КТО ПОБЕДИТЕЛЬ?", C.seg(tt, 0.0, 0.5), H * 0.16, 84, "head", C.WHITE, 0.08, rise=30),
                label("АМЕРИКА · В ДАМАСК НЕ ВОШЛА", ka, H - 240, 40, C.GREY_L, track=0.3),
                label("РОССИЯ · ПОТЕРЯЛА СОЮЗНИКА", kr, H - 180, 40, C.GREY_L, track=0.3),
                dot(WLD, "Дамаск", 1.0)]
        return C.over(img, *lays).convert("RGB")

    def b_sharaa(tt, d):
        img = C.kb(dark_bg(301, (12, 12, 15)), tt / max(d, 1), 0.03, 0.5, 0.5)
        pt = V.portret(os.path.relpath(F("ahmed_al-sharaa*.jpg"), C.ARCHIV), 440, 560, ["Ахмед аш-Шараа", "командир · президент Сирии"], bw=True, cy_crop=0.1)
        lays = [V.portret_layer(pt, W * 0.30, H * 0.5, C.seg(tt, 0.0, 0.7), ang=-2.0, rise=50),
                label("ВЧЕРА — ТЕРРОРИСТЫ", C.seg(tt, 0.4, 0.9), H * 0.34, 40, C.WHITE, x=W * 0.68, track=0.3)]
        km = C.seg(tt, c_golovu - c_stol, c_golovu - c_stol + 0.8)
        if km > 0:
            lays.append(fx.flip_number(["$0", "$1 000 000", "$5 000 000", "$10 000 000"], km, W * 0.68, H * 0.56, 110, C.WHITE))
            lays.append(label("НАГРАДА ЗА ГОЛОВУ", C.seg(km, 0.6, 1.0), H * 0.56 + 60, 30, C.GREY_L, x=W * 0.68))
        return C.over(img, *lays).convert("RGB")

    def c_wh(tt, d):
        img = photo_move("white_house*.jpg", tt, d, 0.10, 0.5, 0.22)
        kb_ = C.seg(tt, c_bd - c_god, c_bd - c_god + 0.6)
        return C.over(img, K.date_tag("10 НОЯБРЯ 2025", kb_, px=56), band(k=kb_),
                      word("БЕЛЫЙ ДОМ", kb_, H * 0.56, 150, "head", C.WHITE, 0.1, rise=40),
                      cap("Вашингтон", "визит аш-Шараа · 10 ноября 2025", None, 1.0)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_flags), (c_stol, b_sharaa), (c_god, c_wh)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 99 · большая война Запада и Востока · срок не назван ═════════════════════════
@scene("99")
def s99(t, dur):
    c_a = cue("99", "А после падения Сирии", 0)
    c_voyny = cue("99", "большой войны Запада и Востока", 60)
    c_srok = cue("99", "Срок не назван", 92)
    img = map_base(WLD, "Syria", t / max(dur, 1), 0.03, 0.5, 0.45, bright=1.3)
    k = C.seg(t, c_voyny, c_voyny + 1.5)
    if k > 0:
        a = np.asarray(img, np.float32)
        xx = np.linspace(0, 1, W)[None, :, None]
        west = np.clip((0.42 - xx) / 0.1, 0, 1) * 0.35 * k
        east = np.clip((xx - 0.58) / 0.1, 0, 1) * 0.35 * k
        a[..., 2] = np.clip(a[..., 2] + 120 * west[..., 0], 0, 255)
        a[..., 0] = np.clip(a[..., 0] + 120 * east[..., 0], 0, 255)
        img = Image.fromarray(a.astype(np.uint8), "RGB")
    lays = [label("ЗАПАД", k, H * 0.5, 64, C.WHITE, x=W * 0.2, track=0.5), label("ВОСТОК", k, H * 0.5, 64, C.WHITE, x=W * 0.8, track=0.5),
            word("СРОК НЕ НАЗВАН", C.seg(t, c_srok, c_srok + 0.5), H * 0.84, 84, "head", C.WHITE, 0.08, rise=30),
            label("ПО ПЕРЕСКАЗАМ", C.seg(t, c_a + 0.5, c_a + 1.0), H - 100, 30, C.WHITE)]
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.35)


# ═════════════════════════ 100 · самое далёкое — глобус ═════════════════════════
@scene("100")
def s100(t, dur):
    c_ost = cue("100", "Осталось самое далёкое", 0)
    u = C.seg(t, c_ost, c_ost + 3.5)
    img = map_base(WLD, "Syria", 0.0, 0.0, 0.5, 0.45, bright=1.3 - 0.4 * u)
    img = C.kb(img, 1 - u, 0.5, 0.55, 0.45)
    return C.finish(C.over(img, label("ДЛЯ ВСЕХ СРАЗУ", C.seg(t, c_ost + 1.8, c_ost + 2.4), H - 150, 56, C.GREY_L, track=0.6)).convert("RGB"),
                    t, dur, fi=0.0, fo=1.0, grain_k=0.03, vig=0.35)


# ═════════════════════════ 101 · титр ВСЕ МЫ · льды · пять стран ═════════════════════════
def polar(tt, k_sectors=0.0, bright=1.0):
    """условная полярная карта кодом: круг льда, пять секторов"""
    img = C.kb(dark_bg(311, (10, 12, 16)), tt / 12.0, 0.02, 0.5, 0.5)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    cx, cy, R = W / 2 * SS, H * 0.5 * SS, 380 * SS
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(200, 212, 224, int(200 * bright)), outline=(240, 240, 245, 255), width=3 * SS)
    names = ["РОССИЯ", "КАНАДА", "ДАНИЯ", "НОРВЕГИЯ", "США"]
    for i in range(5):
        ki = C.seg(k_sectors, i / 5, i / 5 + 0.2)
        if ki <= 0:
            continue
        a0 = -90 + i * 72
        d.pieslice([cx - R, cy - R, cx + R, cy + R], a0, a0 + 72 * ki, fill=(C.RED[0], C.RED[1], C.RED[2], 70), outline=C.RED + (200,), width=2 * SS)
        ang = math.radians(a0 + 36)
        f = C.font("head_l", 30 * SS)
        C.tracked(d, cx + math.cos(ang) * R * 1.18, cy + math.sin(ang) * R * 1.18, names[i], f, C.WHITE + (int(255 * ki),), 0.3, "ms")
    return C.over(img, C.done(lay)).convert("RGB")


@scene("101")
def s101(t, dur):
    c_led = cue("101", "Ледяную землю будут делить", 0)
    c_per = cue("101", "Так передаёт её слова переводчик", 29)
    c_ark = cue("101", "Арктика и Антарктида", 66)
    c_pyat = cue("101", "претендуют пять стран", 110)

    def a_title(tt, d):
        return C.act_title("7", "Все мы", tt, 1.5)

    def b_ice(tt, d):
        img = photo_move("arktika_ldy*.jpg", tt, d, 0.16, 0.5, 0.5, pan=0.06)
        kl = C.seg(tt, c_led - 1.5, c_led - 1.0)
        return C.over(img, band(k=kl), word("ЛЕДЯНУЮ ЗЕМЛЮ БУДУТ ДЕЛИТЬ", kl, H * 0.56, 96, "head", C.WHITE, 0.06, rise=30, maxw=W - 2 * SAFE_X),
                      cap("Арктика", "льды · NASA", None, C.seg(tt, 0.3, 0.8)),
                      label("ПО СЛОВАМ ПЕРЕВОДЧИКА", C.seg(tt, c_per - 1.5, c_per - 1.0), H - 120, 30, C.WHITE)).convert("RGB")

    def c_ant(tt, d):
        img = photo_move("antarktika*.jpg", tt, d, 0.12, 0.5, 0.5, pan=0.05)
        return C.over(img, cap("Антарктида", "море Амундсена · NASA", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def d_polar(tt, d):
        img = polar(tt, C.seg(tt, 0.2, 2.2))
        return C.over(img, label("ПЯТЬ СТРАН · АРКТИЧЕСКОЕ ДНО", C.seg(tt, 0.3, 0.8), H - 120, 36, C.WHITE, track=0.3)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_title), (1.5, b_ice), (c_ark, c_ant), (c_pyat, d_polar)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 102 · дракон · кассета · след на снегу ═════════════════════════
def sled(tt, k, seed=4):
    """следы на снегу заметает позёмка"""
    img = C.kb(dark_bg(321, (190, 196, 204)), tt / 10.0, 0.02, 0.5, 0.5)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    for i in range(9):
        x = W * 0.18 + i * 170
        y = H * 0.58 + (30 if i % 2 else -30)
        a = int(170 * (1 - C.clamp(k * 1.3 - i * 0.08)))
        if a > 0:
            d.ellipse([(x - 30) * SS, (y - 55) * SS, (x + 30) * SS, (y + 55) * SS], fill=(110, 118, 130, a))
    rng = np.random.default_rng(seed)
    for i in range(140):
        px = ((rng.random() + tt * (0.3 + rng.random() * 0.4)) % 1.0) * W
        py = H * (0.3 + 0.6 * rng.random())
        d.ellipse([px * SS - 2 * SS, py * SS - 2 * SS, px * SS + 2 * SS, py * SS + 2 * SS], fill=(245, 245, 250, 200))
    return C.over(img, C.done(lay)).convert("RGB")


@scene("102")
def s102(t, dur):
    c_drakon = cue("102", "Китайский дракон", 0)
    c_kass = cue("102", "Эту фразу нашли на старой кассете", 48)
    c_sporyat = cue("102", "О ней спорят до сих пор", 85)

    def a_sled(tt, d):
        img = sled(tt, C.seg(tt, 0.5, d))
        return C.over(img, band(k=C.seg(tt, 0.0, 0.3), a=0.4),
                      word("КИТАЙСКИЙ ДРАКОН ЗАМЕТЁТ СЛЕД НА СНЕГУ", C.seg(tt, 0.0, 0.6), H * 0.56, 76, "head", C.WHITE, 0.06, rise=30, maxw=W - 2 * SAFE_X)).convert("RGB")

    def b_kass(tt, d):
        img = C.kb(dark_bg(111, (10, 10, 12)), tt / 10.0, 0.02, 0.5, 0.5)
        return C.over(img, katushki(tt, vu=0.2 * abs(math.sin(tt * 7)), a=C.seg(tt, 0.0, 0.6)),
                      label("СТАРАЯ КАССЕТА · СО СЛОВ ПЕРЕВОДЧИКА", C.seg(tt, 0.5, 1.0), H - 120, 30),
                      label("О НЕЙ СПОРЯТ ДО СИХ ПОР", C.seg(tt, c_sporyat - c_kass, c_sporyat - c_kass + 0.5), H * 0.92, 36, C.WHITE, track=0.3)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_sled), (c_kass, b_kass)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 103 · вода исчезнет · золото обесценится ═════════════════════════
def treshiny(tt, k, seed=9):
    """растрескавшаяся земля кодом: тёмная охра, сеть трещин"""
    img = C.kb(dark_bg(331, (78, 60, 44)), tt / 10.0, 0.02, 0.5, 0.5)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    rng = np.random.default_rng(seed)
    for i in range(60):
        x, y = rng.random() * W, rng.random() * H
        pts = [(x * SS, y * SS)]
        for j in range(6):
            x += rng.uniform(-90, 90); y += rng.uniform(-90, 90)
            pts.append((x * SS, y * SS))
        n = max(2, int(len(pts) * C.clamp(k)))
        d.line(pts[:n], fill=(22, 16, 12, 230), width=int(3 * SS))
    return C.over(img, C.done(lay)).convert("RGB")


@scene("103")
def s103(t, dur):
    c_voda = cue("103", "Вода исчезнет", 0)
    c_zoloto = cue("103", "А золото обесценится", 15)
    img = treshiny(t, C.seg(t, c_voda, c_voda + 2.0))
    kz = C.seg(t, c_zoloto, c_zoloto + 0.6)
    lays = [band(k=C.seg(t, c_voda, c_voda + 0.3)), word("ВОДА ИСЧЕЗНЕТ", C.seg(t, c_voda, c_voda + 0.5), H * 0.46, 120, "head", C.WHITE, 0.08, rise=40)]
    if kz > 0:
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        a = int(255 * kz)
        gx, gy = W * 0.5, H * 0.70
        d.polygon([((gx - 150) * SS, (gy + 50) * SS), ((gx + 150) * SS, (gy + 50) * SS), ((gx + 110) * SS, (gy - 40) * SS), ((gx - 110) * SS, (gy - 40) * SS)],
                  fill=(int(200 * (1 - 0.6 * kz)), int(170 * (1 - 0.6 * kz)), int(60 * (1 - 0.6 * kz)), a), outline=(60, 50, 30, a), width=3 * SS)
        lays.append(C.done(lay))
        lays.append(label("ЗОЛОТО ОБЕСЦЕНИТСЯ", kz, H * 0.86, 56, C.WHITE, track=0.4))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.35)


# ═════════════════════════ 104 · 2035 · 2036 · 2037 · вода и огонь ═════════════════════════
def voda_ogon(tt, k_voda, k_ogon):
    img = C.kb(dark_bg(341, (10, 10, 12)), tt / 10.0, 0.02, 0.5, 0.5)
    a = np.asarray(img, np.float32)
    yy = np.linspace(0, 1, H)[:, None]
    if k_voda > 0:
        lvl = 1 - 0.6 * k_voda
        wave = 0.02 * np.sin(np.linspace(0, 20, W)[None, :] + tt * 3)
        m = np.clip((yy - lvl + wave) / 0.03, 0, 1)[..., None]
        a = a * (1 - m) + np.array([30, 70, 120], np.float32) * m
    if k_ogon > 0:
        rng = np.random.default_rng(int(tt * 10) % 50)
        fl = np.clip((1 - yy) * 1.4 - (1 - k_ogon) * 1.2 + 0.15 * rng.random((H, 1)), 0, 1)
        m = fl[..., None] * np.array([[[1.0, 0.5, 0.1]]]) * 0.9
        a = np.clip(a + 220 * m, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGB")


@scene("104")
def s104(t, dur):
    c_gl = cue("104", "И главное с миром", 0)
    c_35 = cue("104", "в тридцать пятом", 56)
    c_36 = cue("104", "тридцать шестом", 73)
    c_37 = cue("104", "тридцать седьмом", 90)
    c_voda = cue("104", "Много воды", 108)
    c_ogon = cue("104", "и много огня", 121)
    img = voda_ogon(t, C.seg(t, c_voda, c_voda + 2.0), C.seg(t, c_ogon, c_ogon + 2.0))
    ks = [C.seg(t, c_35, c_35 + 0.4), C.seg(t, c_36, c_36 + 0.4), C.seg(t, c_37, c_37 + 0.4)]
    lays = [label("ПО СЛОВАМ ПЕРЕВОДЧИКА", C.seg(t, c_gl + 0.5, c_gl + 1.0), H - 120, 30, C.WHITE)]
    kg = C.seg(t, 0.3, 1.0)
    for i, (yr, k) in enumerate(zip(["2035", "2036", "2037"], ks)):
        lays.append(word(yr, kg, H * 0.50, 200, "head", C.GREY3, 0.04, x=W * (0.22 + 0.28 * i), rise=0))   # призраки лет сразу — без чёрного
        lays.append(word(yr, k, H * 0.50, 200, "head", C.WHITE, 0.04, x=W * (0.22 + 0.28 * i), rise=40))
    lays.append(label("МНОГО ВОДЫ", C.seg(t, c_voda, c_voda + 0.5), H * 0.78, 48, C.WHITE, x=W * 0.3, track=0.4))
    lays.append(label("МНОГО ОГНЯ", C.seg(t, c_ogon, c_ogon + 0.5), H * 0.78, 48, C.WHITE, x=W * 0.7, track=0.4))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 105 · 2036 — этот год сегодня уже звучал ═════════════════════════
@scene("105")
def s105(t, dur):
    c_36 = cue("105", "Тридцать шестой", 0)
    c_eto = cue("105", "Этот год сегодня уже звучал", 18)
    img = C.kb(dark_bg(351, (10, 10, 12)), t / max(dur, 1), 0.02, 0.5, 0.5)
    k_in = C.seg(t, 0.0, 1.2)
    lays = [word("2035", 1.0, H * 0.50, 200, "head", C.GREY3, 0.04, x=W * 0.22, rise=0), word("2037", 1.0, H * 0.50, 200, "head", C.GREY3, 0.04, x=W * 0.78, rise=0),
            C.text_layer(["2036"], "head", int(200 + 60 * C.seg(t, c_36, c_36 + 0.5) * (0.5 + 0.5 * math.sin(t * 3))), C.WHITE, W * 0.5, H * 0.50 + 72, "ms", 0.04, a=1.0)]
    ke = C.seg(t, c_eto, c_eto + 0.6)
    if ke > 0:
        lays.append(C.text_layer(["Конституция с поправками 2020"], "head_l", 30, C.GREY_L, W * 0.5, H * 0.50 + 120, "ms", 0.3, a=ke))   # без второго «2036» поверх (листы 22.12)
        lays.append(label("ЭТОТ ГОД СЕГОДНЯ УЖЕ ЗВУЧАЛ", ke, H * 0.84, 40, C.WHITE, track=0.3))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.0)


# ═════════════════════════ 106 · нефть · качалка останавливается ═════════════════════════
def kachalka(tt, cx=W * 0.5, cy=H * 0.62, k_stop=0.0, a=1.0):
    """станок-качалка силуэтом кодом"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    col = (26, 26, 30, int(255 * a))
    ph = math.sin(tt * 2.2 * (1 - k_stop))
    d.polygon([((cx - 60) * SS, cy * SS), ((cx + 60) * SS, cy * SS), ((cx + 10) * SS, (cy - 220) * SS), ((cx - 10) * SS, (cy - 220) * SS)], fill=col)
    bx0, by0 = cx - 260, cy - 220 - ph * 60
    bx1, by1 = cx + 260, cy - 220 + ph * 60
    d.line([(bx0 * SS, by0 * SS), (bx1 * SS, by1 * SS)], fill=col, width=22 * SS)
    d.pieslice([(bx0 - 70) * SS, (by0 - 90) * SS, (bx0 + 70) * SS, (by0 + 90) * SS], 90, 270, fill=col)
    d.line([(bx1 * SS, by1 * SS), ((cx + 200) * SS, (cy + 60) * SS)], fill=col, width=10 * SS)
    d.ellipse([(cx + 150) * SS, (cy + 10) * SS, (cx + 250) * SS, (cy + 110) * SS], fill=col)
    d.rectangle([0, cy * SS, W * SS, H * SS], fill=(14, 14, 16, int(255 * a)))
    return C.done(lay)


@scene("106")
def s106(t, dur):
    c_neft = cue("106", "Нефть потеряет цену", 0)
    c_kachat = cue("106", "Её перестанут качать", 22)
    bgc = (176, 120, 70)
    img = C.kb(dark_bg(361, bgc), t / max(dur, 1), 0.02, 0.5, 0.5)
    ks = C.seg(t, c_kachat, c_kachat + 1.8)
    img = C.fade(img, 1 - 0.5 * ks)
    lays = [kachalka(t, k_stop=ks), label("НЕФТЬ ПОТЕРЯЕТ ЦЕНУ", C.seg(t, c_neft, c_neft + 0.5), H * 0.16, 56, C.WHITE, track=0.3),
            label("ПЕРЕСТАНУТ КАЧАТЬ", C.seg(ks, 0.4, 1.0), H * 0.88, 44, C.GREY_L, track=0.3)]
    img = C.over(img, *lays).convert("RGB")
    return C.finish(bw(img, ks), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 107 · рак в железных цепях ═════════════════════════
def cepi(cx, cy, k, r=260):
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    n = int(26 * C.clamp(k))
    for i in range(n):
        ang = i / 26 * 2 * math.pi
        x, y = cx + math.cos(ang) * r, cy + math.sin(ang) * r * 0.45
        d.ellipse([(x - 22) * SS, (y - 14) * SS, (x + 22) * SS, (y + 14) * SS], outline=(200, 200, 205, 255), width=5 * SS)
    return C.done(lay)


@scene("107")
def s107(t, dur):
    c_rak = cue("107", "Рак закуют", 0)
    c_obraz = cue("107", "Это её образ", 32)
    c_ne = cue("107", "Болезнь не исчезнет", 47)
    c_cep = cue("107", "Её посадят на цепь", 69)
    img = C.kb(dark_bg(371, (10, 10, 12)), t / max(dur, 1), 0.02, 0.5, 0.5)
    k = C.seg(t, c_rak, c_rak + 1.6)
    k2 = C.seg(t, c_cep, c_cep + 1.0)
    lays = [word("РАК", C.seg(t, c_rak, c_rak + 0.4), H * 0.52, int(230 - 40 * k2), "head", C.WHITE, 0.1, rise=40), cepi(W / 2, H * 0.47, k),
            label("ЭТО ЕЁ ОБРАЗ", C.seg(t, c_obraz, c_obraz + 0.5), H * 0.80, 34), label("БОЛЕЗНЬ НЕ ИСЧЕЗНЕТ · ЕЁ ПОСАДЯТ НА ЦЕПЬ", C.seg(t, c_ne, c_ne + 0.6), H * 0.86, 34)]
    if k2 > 0:
        lays.append(cepi(W / 2, H * 0.47, 1.0, r=int(260 - 60 * k2)))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.0)


# ═════════════════════════ 108 · звёздное небо · не на Земле ═════════════════════════
def zvezdy(tt, n=900, seed=11):
    img = Image.new("RGB", (W, H), (6, 7, 12))
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    rng = np.random.default_rng(seed)
    xs, ys, br, sz = rng.random(n), rng.random(n), rng.random(n), rng.random(n)
    ang = tt * 0.004
    for i in range(n):
        x = (xs[i] - 0.5) * W; y = (ys[i] - 0.5) * H
        xr = x * math.cos(ang) - y * math.sin(ang) + W / 2
        yr = x * math.sin(ang) + y * math.cos(ang) + H / 2
        b = int(120 + 135 * br[i] * (0.7 + 0.3 * math.sin(tt * 2 + i)))
        r = (0.8 + 1.8 * sz[i]) * SS
        d.ellipse([xr * SS - r, yr * SS - r, xr * SS + r, yr * SS + r], fill=(b, b, min(255, b + 10), 255))
    return C.over(img, C.done(lay)).convert("RGB")


@scene("108")
def s108(t, dur):
    c_i = cue("108", "И люди встретят тех", 0)
    c_ko = cue("108", "Косторной уверяет", 52)
    img = zvezdy(t)
    lays = [label("НЕ НА ЗЕМЛЕ", C.seg(t, c_i + 1.2, c_i + 1.8), H * 0.5, 56, C.WHITE, track=0.6)]
    kk = C.seg(t, c_ko, c_ko + 0.7)
    if kk > 0:
        fr = V.vanga("ko0", "k_ko_0000.mp4", 0.0, src("k_ko_0000.mp4", 15.0), push=0.0, hand=0.0, k_grade=0.85, zoom=1.08, cx=0.5, cy=0.45)
        small = fr.resize((480, 270), Image.LANCZOS)
        lay = C.layer()
        sh, pad = C.shadow_box((480, 270), 30, 160)
        lay.alpha_composite(sh, (int((W * 0.78 - 240) * SS / SS - pad), int(H * 0.72 - 135) - pad)) if False else None
        img = img.convert("RGBA")
        img.paste(small, (int(W * 0.78 - 240), int(H * 0.72 - 135)))
        img = img.convert("RGB")
        lays.append(label("ПО СЛОВАМ КОСТОРНОГО · НЕСКОЛЬКО ДЕСЯТИЛЕТИЙ", kk, H - 100, 30, C.WHITE))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.02, vig=0.0)


# ═════════════════════════ 109 · конец света? 5079 рассыпается ═════════════════════════
@scene("109")
def s109(t, dur):
    c_a = cue("109", "А конец света", 0)
    c_set = cue("109", "В сети гуляет точный год", 15)
    c_5079 = cue("109", "Пять тысяч семьдесят девятый", 41)
    c_bliz = cue("109", "Её близкие отвечают", 71)
    c_nikogda = cue("109", "этого она не говорила никогда", 92)
    img = zvezdy(t + 20)
    img = C.fade(img, 0.9)
    k = C.seg(t, c_5079, c_5079 + 0.8)
    kr = C.seg(t, c_bliz, c_bliz + 1.5)
    lays = [word("КОНЕЦ СВЕТА?", C.seg(t, c_a, c_a + 0.5), H * 0.20, 84, "head", C.GREY_L, 0.08, rise=30)]
    if k > 0 and kr < 1:
        dig = digits("5079", k, t, a=1.0 - kr, glow=0.8)
        frozen = C.over(img, label("В СЕТИ", C.seg(t, c_set, c_set + 0.4), H * 0.30, 34)).convert("RGB")
        if kr > 0:
            dig = fx.raspad(dig, kr, seed=9, amp=260.0)
        img = Image.blend(frozen, dig, 0.85 if kr < 1 else 0.0)
    lays.append(label("СЕМЬЯ ВАНГИ: ЭТОГО ОНА НЕ ГОВОРИЛА НИКОГДА", C.seg(t, c_nikogda, c_nikogda + 0.6), H * 0.86, 36, C.WHITE, track=0.3))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.0)


# ═════════════════════════ 110 · она говорила другое · войны прекратятся ═════════════════════════
@scene("110")
def s110(t, dur):
    c_ona = cue("110", "Она говорила другое", 0)
    c_voyny = cue("110", "когда войны прекратятся", 48)
    c_sovsem = cue("110", "Совсем", 72)
    img = V.vanga("cf3706", "c_cf_3700.mp4", t, src("c_cf_3700.mp4", 2232.0), push=0.03, hand=1.2, k_grade=0.9, **CF)
    kv = C.seg(t, c_voyny, c_voyny + 0.6)
    if kv > 0:
        img = C.fade(img, 1 - 0.35 * kv)
    lays = [cap(*CAP_CF, k=C.seg(t, 0.3, 0.8)), word("ВОЙНЫ ПРЕКРАТЯТСЯ", kv, H * 0.50, 110, "head", C.WHITE, 0.08, rise=40),
            word("СОВСЕМ", C.seg(t, c_sovsem, c_sovsem + 0.4), H * 0.66, 110, "head", C.WHITE, 0.1, rise=40)]
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 111 · ВАНГА 37:10–37:30 · Ольга ═════════════════════════
OLGA_2 = "Чтобы быть счастливым, нужно быть живым и здоровым. Не обманывать. Не убивать."


@scene("111")
def s111(t, dur):
    img = V.vanga("cf3710", "c_cf_3700.mp4", t, src("c_cf_3700.mp4", 2230.0), push=0.02, hand=1.0, k_grade=0.9, **CF)
    k_tr = C.seg(t, 2.2, 9.0)
    lays = [cap(*CAP_CF, k=C.seg(t, 0.3, 0.9)), V.golos_okno("111", t, C.seg(t, 0.2, 0.8))] + perevod(OLGA_2, k_tr, t)
    img = C.over(img, *lays).convert("RGB")
    return C.finish(img, t, dur, fi=0.3, fo=1.2, grain_k=0.035, vig=0.3)


# ═════════════════════════ 112 · вы услышали всё · контуры стопок ═════════════════════════
@scene("112")
def s112(t, dur):
    from scenes import stopki_rich
    c_vy = cue("112", "Вы услышали всё", 0)
    c_teper = cue("112", "Теперь то что мы обещали", 18)
    c_kto = cue("112", "Кто это слышал", 55)
    c_chto = cue("112", "И что напечатано раньше", 72)
    img = photo_move("vanga_dom_petrich*.jpg", t, dur, 0.06, 0.5, 0.45, dark=0.7, k_bw=0.9)   # дом Ванги в темноте, не чёрный
    kl = C.seg(t, c_kto, c_kto + 0.8)
    kr = C.seg(t, c_chto, c_chto + 0.8)
    lays = [label("ВЫ УСЛЫШАЛИ ВСЁ", C.seg(t, c_vy, c_vy + 0.5), H * 0.18, 56, C.WHITE, track=0.4)]
    lays += stopki_rich(t, kl, kr, k_cards=max(C.seg(t, c_kto, c_kto + 2.5), C.seg(t, c_chto, c_chto + 2.5)))   # стопки с фото, не пустые контуры
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.6, grain_k=0.03, vig=0.0)
