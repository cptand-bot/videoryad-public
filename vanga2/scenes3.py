#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ванга 2 — блок 3 «ЧЕЛОВЕК В КРЕМЛЕ», сцены 43–62 (раскадровка 70–100)."""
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
from scenes import (cue, src, F, foto, bw, okno, photo_move, cap, digits, CF, CF_FACE, NOVA, MV,
                    CAP_CF, CAP_FE, CAP_MV, map_base, rings, dot, EURASIA, BALKAN, perevod)
from scenes2 import page, shkala, CAP_ST, ST

SCENES = {}


def scene(sid):
    def deco(fn):
        SCENES[sid] = fn
        return fn
    return deco


MVF = "m_mv_0415.mp4"   # Медведев, «Мир видимый и невидимый» 04:15–05:55 (640×480)
CAP_MED = ("Сергей Медведев", "пресс-секретарь президента России, 1995–1996", "«Ванга. Мир видимый и невидимый» · Первый канал")
CAP_KO = ("Сергей Косторной", "называет себя кумом Ванги", "интервью, 2022")
NIGHT = K.Okno(lon=(12.0, 48.0), lat=(38.0, 60.0))
K.CITIES.update({"София": (23.32, 42.70), "Москва": (37.62, 55.75), "Петрич": (23.21, 41.40)})


def rain(tt, n=260, seed=5, a=110):
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    rng = np.random.default_rng(seed)
    xs, ys, sp = rng.random(n), rng.random(n), 0.8 + rng.random(n)
    for i in range(n):
        y = ((ys[i] + tt * sp[i] * 0.9) % 1.0) * H
        x = xs[i] * W
        d.line([(x * SS, y * SS), ((x - 6) * SS, (y + 34) * SS)], fill=(220, 225, 235, a), width=SS)
    return C.done(lay)


def chasy(tt, cx=W * 0.72, cy=H * 0.50, r=170, k=1.0):
    """наручные часы кодом: циферблат, стрелки идут, секундная тикает"""
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    a = int(255 * C.clamp(k))
    R = r * SS
    d.ellipse([cx * SS - R - 14 * SS, cy * SS - R - 14 * SS, cx * SS + R + 14 * SS, cy * SS + R + 14 * SS], outline=(200, 200, 205, a), width=10 * SS)
    d.ellipse([cx * SS - R, cy * SS - R, cx * SS + R, cy * SS + R], fill=(18, 18, 20, a), outline=(230, 230, 235, a), width=3 * SS)
    for i in range(12):
        ang = i / 12 * 2 * math.pi
        x0, y0 = cx + math.sin(ang) * (r - 22), cy - math.cos(ang) * (r - 22)
        x1, y1 = cx + math.sin(ang) * (r - 6), cy - math.cos(ang) * (r - 6)
        d.line([(x0 * SS, y0 * SS), (x1 * SS, y1 * SS)], fill=(235, 235, 235, a), width=(5 if i % 3 == 0 else 2) * SS)
    sec = int(tt) % 60
    for ang, ln, wd in ((2 * math.pi * (10.0 / 12 + tt / 7200), r * 0.5, 9), (2 * math.pi * (0.17 + tt / 3600), r * 0.75, 6), (2 * math.pi * sec / 60, r * 0.85, 2)):
        d.line([(cx * SS, cy * SS), ((cx + math.sin(ang) * ln) * SS, (cy - math.cos(ang) * ln) * SS)],
               fill=(C.RED + (a,)) if wd == 2 else (240, 240, 240, a), width=wd * SS)
    d.ellipse([cx * SS - 8 * SS, cy * SS - 8 * SS, cx * SS + 8 * SS, cy * SS + 8 * SS], fill=(240, 240, 240, a))
    return C.done(lay)


def kardio(tt, k_flat=0.0, y=H * 0.72, a=1.0, x0=SAFE_X, x1=W - SAFE_X, bpm=72):
    """кардиограмма: бегущая линия; k_flat → прямая"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    pts = []
    n = 420
    for i in range(n):
        u = i / (n - 1)
        x = x0 + (x1 - x0) * u
        ph = ((u * 3.0) - tt * bpm / 60.0) % 1.0
        v = 0.0
        if 0.40 < ph < 0.44:
            v = -0.25
        elif 0.44 <= ph < 0.47:
            v = 1.0
        elif 0.47 <= ph < 0.50:
            v = -0.55
        elif 0.62 < ph < 0.72:
            v = 0.18 * math.sin((ph - 0.62) / 0.10 * math.pi)
        v *= (1 - k_flat)
        pts.append((x * SS, (y - v * 150) * SS))
    d.line(pts, fill=C.RED + (int(255 * a),), width=4 * SS)
    return C.done(lay)


def katushki(tt, vu=0.0, a=1.0):
    """катушки кассеты крутятся; стрелка VU"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    al = int(255 * a)
    cy = H * 0.46
    d.rounded_rectangle([(W * 0.30) * SS, (cy - 230) * SS, (W * 0.70) * SS, (cy + 230) * SS], radius=30 * SS, fill=(28, 28, 32, al), outline=(90, 90, 96, al), width=3 * SS)
    for cx in (W * 0.40, W * 0.60):
        R = 120 * SS
        d.ellipse([cx * SS - R, cy * SS - R, cx * SS + R, cy * SS + R], fill=(60, 50, 40, al), outline=(120, 120, 126, al), width=3 * SS)
        d.ellipse([cx * SS - 52 * SS, cy * SS - 52 * SS, cx * SS + 52 * SS, cy * SS + 52 * SS], fill=(235, 235, 235, al))
        for i in range(6):
            ang = i / 6 * 2 * math.pi + tt * 2.2
            d.line([(cx * SS, cy * SS), ((cx + math.cos(ang) * 44) * SS, (cy + math.sin(ang) * 44) * SS)], fill=(60, 60, 64, al), width=8 * SS)
    d.rectangle([(W * 0.46) * SS, (cy - 60) * SS, (W * 0.54) * SS, (cy + 60) * SS], fill=(18, 18, 20, al), outline=(90, 90, 96, al), width=2 * SS)
    # VU
    bx, by, bw_, bh = W * 0.30, cy + 260, W * 0.40, 70
    d.rectangle([bx * SS, by * SS, (bx + bw_) * SS, (by + bh) * SS], fill=(22, 22, 26, al), outline=(90, 90, 96, al), width=2 * SS)
    ang = -math.pi * 0.42 + math.pi * 0.84 * C.clamp(0.08 + vu)
    px, py = bx + bw_ / 2, by + bh + 20
    d.line([(px * SS, py * SS), ((px + math.sin(ang) * 120) * SS, (py - math.cos(ang) * 120) * SS)], fill=C.RED + (al,), width=4 * SS)
    return C.done(lay)


# ═════════════════════════ 43 · титр ИМЯ · всё растает, как лёд ═════════════════════════
LYOD = ["Всё растает, как лёд.", "Лишь одно останется нетронутым:", "слава Владимира,", "слава России."]


@scene("43")
def s43(t, dur):
    c_vse = cue("43", "Всё растает", 0)
    c_lish = cue("43", "Лишь одно останется", 22)
    c_slava = cue("43", "слава Владимира", 55)
    c_ros = cue("43", "слава России", 72)

    def a_title(tt, d):
        return C.act_title("3", "Имя", tt, 1.5)

    def b_words(tt, d):
        img = black()
        ks = [C.seg(tt, 0.0, 0.5), C.seg(tt, c_lish - c_vse, c_lish - c_vse + 0.5), C.seg(tt, c_slava - c_vse, c_slava - c_vse + 0.5), C.seg(tt, c_ros - c_vse, c_ros - c_vse + 0.5)]
        lays = V.quote_lines(LYOD, ks, y0=H * 0.34, px=76, lead=1.45, src="Валентин Сидоров, «Людмила и Вангелия» · 1992", src_k=C.seg(tt, c_ros - c_vse + 1.0, c_ros - c_vse + 1.6))
        return C.over(img, V.big_quote_mark(C.seg(tt, 0.0, 0.4)), *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_title), (c_vse - 0.3, b_words)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.0)


# ═════════════════════════ 44 · 1992 · Путину нет сорока ═════════════════════════
@scene("44")
def s44(t, dur):
    c_eto = cue("44", "Это напечатано", 0)
    c_putinu = cue("44", "Владимиру Путину нет сорока", 36)
    c_chin = cue("44", "Он чиновник петербургской мэрии", 64)
    c_vosem = cue("44", "До Кремля ему восемь лет", 97)

    def a_hold(tt, d):
        img = black()
        lays = V.quote_lines(LYOD, [1.0] * 4, y0=H * 0.34, px=76, lead=1.45)
        img = C.over(img, *lays).convert("RGB")
        return C.fade(img, 1 - 0.6 * C.seg(tt, 0.0, 2.0))

    def b_young(tt, d):
        img = C.kb(dark_bg(101, (12, 12, 15)), tt / max(d, 1), 0.03, 0.5, 0.5)
        pt = V.portret(os.path.relpath(F("putin_young*.jpg"), C.ARCHIV), 480, 620, ["Владимир Путин", "конец 1980-х"], bw=True, cy_crop=0.12)
        k = C.seg(tt, 0.0, 0.7)
        lays = [V.portret_layer(pt, W * 0.30, H * 0.5, k, ang=-2.5, rise=50),
                K.date_tag("1992", C.seg(tt, 0.1, 0.5))]
        kc = C.seg(tt, c_chin - c_putinu, c_chin - c_putinu + 0.6)
        if kc > 0:
            pt2 = V.portret(os.path.relpath(F("anatoly_sobchak*.jpg"), C.ARCHIV), 400, 520, ["Анатолий Собчак", "мэр Санкт-Петербурга"], bw=True, cy_crop=0.1)
            lays.append(V.portret_layer(pt2, W * 0.66, H * 0.52, kc, ang=2.0, rise=50))
            lays.append(label("САНКТ-ПЕТЕРБУРГ · 1992", kc, H - 120, 30, C.WHITE))
        return C.over(img, *lays).convert("RGB")

    def c_shkala(tt, d):
        img = C.kb(dark_bg(102, (12, 12, 15)), tt, 0.03, 0.5, 0.5)
        img = C.over(img, shkala(["1992 · КНИГА", "2000 · КРЕМЛЬ"], C.seg(tt, 0.0, 0.9), px=48)).convert("RGB")
        kf = C.seg(tt, 0.9, 1.4)
        if kf > 0:
            ph = C.kb(foto("putin_inaugur*.jpg"), 0.0, 0.0, 0.5, 0.3)
            img = Image.blend(img, ph, 0.85 * kf)
            img = C.over(img, cap("Кремль", "инаугурация · 7 мая 2000", None, kf)).convert("RGB")
        return img

    fn, tt, d = shots(t, [(0.0, a_hold), (c_putinu - 0.3, b_young), (c_vosem, c_shkala)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 45 · Сергей Медведев ═════════════════════════
@scene("45")
def s45(t, dur):
    c_a = cue("45", "А теперь история", 0)
    c_med = cue("45", "Сергей Медведев", 72)
    c_press = cue("45", "Пресс-секретарь", 89)

    def a_shkala(tt, d):
        img = photo_move("putin_inaugur*.jpg", tt, d, 0.08, 0.5, 0.3, dark=0.3)
        return C.over(img, shkala(["1992 · КНИГА", "2000 · КРЕМЛЬ"], 1.0, px=48), cap("Кремль", "7 мая 2000", None, 1.0)).convert("RGB")

    def b_med(tt, d):
        fr = V.vanga("med1", MVF, tt, src(MVF, 279.0), push=0.0, hand=1.0, k_grade=0.9, **MV)
        img = okno(fr, tt, 0.80, push=0.03)
        return C.over(img, cap(*CAP_MED, k=C.seg(tt, c_press - c_med, c_press - c_med + 0.6))).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_shkala), (c_a + 0.8, b_med)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 46 · посланники · не полечу · часы ═════════════════════════
@scene("46")
def s46(t, dur):
    c_pered = cue("46", "Перед выборами", 0)
    c_vanga = cue("46", "Ванга просит передать", 76)
    c_otv = cue("46", "Ельцин отвечает", 128)
    c_chasy = cue("46", "Она просит хотя бы его часы", 165)
    c_ne = cue("46", "Он не даёт и часов", 194)

    def a_yeltsin(tt, d):
        img = photo_move("yeltsin_1996_january*.jpg", tt, d, 0.12, 0.5, 0.4)
        return C.over(img, cap("Борис Ельцин", "Москва · январь 1996", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def b_flag(tt, d):
        img = photo_move("yeltsin_1996_april*.jpg", tt, d, 0.14, 0.5, 0.35, pan=0.06)
        return C.over(img, cap("Ельцин", "весна 1996", None, C.seg(tt, 0.2, 0.7)),
                      label("ПУСТЬ ПРЕЗИДЕНТ ПРИЕДЕТ. СРОЧНО.", C.seg(tt, 0.3, 0.8), H - 150, 40, C.WHITE, track=0.3)).convert("RGB")

    def c_net(tt, d):
        img = photo_move("Yeltsin_1996_portrait*.jpg", tt, d, 0.08, 0.5, 0.3, k_bw=1.0, dark=0.5)
        lays = [word("НЕ ПОЛЕЧУ", C.seg(tt, 0.0, 0.4), H * 0.52, 170, "head", C.WHITE, 0.1, x=W * 0.36, rise=40)]
        kc = C.seg(tt, c_chasy - c_otv, c_chasy - c_otv + 0.8)
        lays.append(chasy(tt, k=kc))
        kn = C.seg(tt, c_ne - c_otv, c_ne - c_otv + 0.5)
        if kn > 0:
            lays.append(label("И ЧАСОВ НЕ ДАЁТ", kn, H - 150, 44, C.WHITE, track=0.3))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_yeltsin), (c_vanga, b_flag), (c_otv, c_net)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 47 · МЕДВЕДЕВ своим голосом ═════════════════════════
MED_START = 262.0   # секунда исходника (04:22): «…свои часы я не дам… полетели в Болгарию… прилетели в Софию ночью» (по расшифровке: 268,8 + 0–10,4)


@scene("47")
def s47(t, dur):
    fr = V.vanga("med2", MVF, t, src(MVF, MED_START), push=0.0, hand=1.0, k_grade=0.9, **MV)
    img = okno(fr, t, 0.80, push=0.02)
    return C.finish(C.over(img, cap(*CAP_MED, k=C.seg(t, 0.3, 0.9)), V.golos_okno("47", t, C.seg(t, 0.2, 0.8), y=H - 178)).convert("RGB"), t, dur, fi=0.3, fo=0.3, grain_k=0.03, vig=0.25)


# ═════════════════════════ 48 · летит сам · тайно · ночью ═════════════════════════
@scene("48")
def s48(t, dur):
    c_letit = cue("48", "Медведев летит сам", 0)
    c_tayno = cue("48", "Тайно", 20)
    c_noch = cue("48", "Ночью", 27)
    c_inache = cue("48", "Иначе газеты напишут", 35)
    img = map_base(NIGHT, "Bulgaria", t / max(dur, 1), 0.05, 0.5, 0.5, bright=0.9)
    k = C.seg(t, c_letit, c_letit + 3.0)
    lays = [K.line_layer([K.CITIES["Москва"], K.CITIES["София"]], k, okno=NIGHT, color=C.WHITE, width=4, dash=(16, 12), glow=False, head=True),
            dot(NIGHT, "Москва", 1.0), dot(NIGHT, "София", C.seg(k, 0.9, 1.0)),
            K.city_layer(["Москва", "София"], C.seg(t, c_letit, c_letit + 0.5), okno=NIGHT, px=32),
            label("ТАЙНО", C.seg(t, c_tayno, c_tayno + 0.4), H - 190, 56, C.WHITE, track=0.4),
            label("НОЧЬЮ", C.seg(t, c_noch, c_noch + 0.4), H - 120, 56, C.WHITE, track=0.4)]
    ki = C.seg(t, c_inache, c_inache + 0.8)
    if ki > 0:
        lays.append(fx.typed("дела в Кремле так плохи, что гонца послали к гадалке", ki, "serif", 44, C.GREY_L, SAFE_X, 150, 0.0, True, t))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 49 · София · дождь · стол · смеётся · улица ═════════════════════════
@scene("49")
def s49(t, dur):
    c_sofia = cue("49", "София", 0)
    c_doroga = cue("49", "Четыре часа по ночной дороге", 14)
    c_prin = cue("49", "Она принимает его без свиты", 56)
    c_stol = cue("49", "Стол Стаканы", 86)
    c_slush = cue("49", "нас слушают", 135)
    c_smeet = cue("49", "Она смеётся", 150)
    c_ulicu = cue("49", "И уводит его разговаривать на улицу", 162)

    def a_sofia(tt, d):
        img = photo_move("Sofia_1970_view*.jpg", tt, d, 0.10, 0.5, 0.5, dark=0.55, k_bw=0.6)
        img = C.over(img, rain(tt)).convert("RGB")
        return C.over(img, cap("София", "ночь · дождь", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def b_road(tt, d):
        img = map_base(BALKAN, "Bulgaria", tt / max(d, 1), 0.08, 0.45, 0.55, bright=0.9)
        k = C.seg(tt, 0.0, 2.5)
        return C.over(img, K.line_layer([K.CITIES["София"], K.CITIES["Петрич"]], k, okno=BALKAN, color=C.WHITE, width=4, dash=(14, 10), glow=False, head=True),
                      dot(BALKAN, "София", 1.0), dot(BALKAN, "Петрич", C.seg(k, 0.9, 1.0)),
                      K.city_layer(["София", "Петрич"], 1.0, okno=BALKAN, px=34), rain(tt, n=120, a=70),
                      label("ЧЕТЫРЕ ЧАСА ПО НОЧНОЙ ДОРОГЕ", C.seg(tt, 0.5, 1.0), H - 120, 30, C.WHITE)).convert("RGB")

    def c_stol_(tt, d):
        img = V.vanga("cf4840", "c_cf_4825.mp4", tt, src("c_cf_4825.mp4", 2920.0), push=0.04, hand=1.5, k_grade=0.9, **CF)
        lays = [cap(*CAP_CF, k=C.seg(tt, 0.2, 0.7))]
        ks = C.seg(tt, c_slush - c_stol, c_slush - c_stol + 0.5)
        if ks > 0:
            img = C.fade(img, 1 - 0.4 * ks)
            lays.append(word("НАС СЛУШАЮТ?", ks, H * 0.56, 130, "head", C.WHITE, 0.08, rise=40))
        return C.over(img, *lays).convert("RGB")

    def d_smeet(tt, d):
        fr = V.vanga("mv1855b", "m_mv_1855.mp4", tt, src("m_mv_1855.mp4", 1142.0), push=0.0, hand=1.2, k_grade=0.9, **MV)
        img = okno(fr, tt, 0.80, push=0.03)
        return C.over(img, cap(*CAP_MV, k=C.seg(tt, 0.2, 0.7))).convert("RGB")

    def e_ulica(tt, d):
        img = V.vanga("cf1920", ST, tt, src(ST, 1160.0), push=0.04, hand=1.5, k_grade=0.9, **CF)
        return C.over(img, cap("Ванга", "у дома в Петриче", "«Ванга. Человек и феномен» · Первый канал", C.seg(tt, 0.2, 0.7))).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_sofia), (c_doroga, b_road), (c_prin, c_stol_), (c_smeet, d_smeet), (c_ulicu, e_ulica)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 50 · микрофоны ═════════════════════════
@scene("50")
def s50(t, dur):
    c_rezh = cue("50", "Болгарский режиссёр", 0)
    c_nashli = cue("50", "действительно нашли микрофоны", 70)
    base = photo_move("Vanga_church*.jpg", t, dur, 0.06, 0.5, 0.5, dark=0.7, k_bw=0.8)
    # «жучок»: маленький микрофон-вектор проявляется в стене
    k = C.seg(t, c_nashli - 0.5, c_nashli + 1.0)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    if k > 0:
        cx, cy = W * 0.62, H * 0.46
        a = int(255 * k)
        d.rounded_rectangle([(cx - 26) * SS, (cy - 60) * SS, (cx + 26) * SS, (cy + 20) * SS], radius=26 * SS, fill=(200, 200, 205, a))
        d.arc([(cx - 48) * SS, (cy - 40) * SS, (cx + 48) * SS, (cy + 50) * SS], 0, 180, fill=(200, 200, 205, a), width=4 * SS)
        d.line([(cx * SS, (cy + 50) * SS), (cx * SS, (cy + 80) * SS)], fill=(200, 200, 205, a), width=4 * SS)
        for j in range(3):
            ph = (t * 0.8 + j / 3) % 1.0
            r = (30 + 160 * ph) * SS
            d.ellipse([cx * SS - r, cy * SS - r, cx * SS + r, cy * SS + r], outline=(C.RED + (int(180 * (1 - ph) * k),)), width=2 * SS)
    img = C.over(base, C.done(lay), label("ПО РАССКАЗУ РЕЖИССЁРА ТОМЫ ТОМОВА", C.seg(t, c_rezh + 0.5, c_rezh + 1.0), H - 120, 30, C.WHITE),
                 word("МИКРОФОНЫ", C.seg(t, c_nashli, c_nashli + 0.5), H * 0.80, 96, "head", C.WHITE, 0.1, rise=30)).convert("RGB")
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.35)


# ═════════════════════════ 51 · Борис победит · сердце ═════════════════════════
@scene("51")
def s51(t, dur):
    c_o = cue("51", "О главном она говорит", 0)
    c_boris = cue("51", "Ваш Борис победит", 40)
    c_serdcem = cue("51", "Но заплатит за это сердцем", 59)

    def a_black(tt, d):      # не чёрный: рука Ванги (фонд, 1994) в темноте — листы 22.12
        return photo_move("fondacia_vanga_ruka*.jpg", t, dur, 0.06, 0.5, 0.4, dark=0.55, k_bw=0.9)

    def b_words(tt, d):
        img = photo_move("fondacia_vanga_ruka*.jpg", t, dur, 0.06, 0.5, 0.4, dark=0.72, k_bw=0.9)
        ks = C.seg(tt, 0.0, 0.5)
        kser = C.seg(tt, c_serdcem - c_boris, c_serdcem - c_boris + 0.6)
        lays = [word("ВАШ БОРИС ПОБЕДИТ", ks, H * 0.40, 110, "head", C.WHITE, 0.08, x=W * 0.40, rise=40)]
        if kser > 0:
            pt = V.portret(os.path.relpath(F("Yeltsin_1996_portrait*.jpg"), C.ARCHIV), 360, 460, ["Борис Ельцин", "1996"], bw=True, cy_crop=0.12)
            lays.append(V.portret_layer(pt, W * 0.86, H * 0.40, kser, ang=3.0, rise=40))
            lays.append(word("НО ЗАПЛАТИТ СЕРДЦЕМ", kser, H * 0.56, 100, "head", C.WHITE, 0.08, x=W * 0.40, rise=40))
            lays.append(kardio(tt, a=kser))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_black), (c_boris - 0.2, b_words)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.0)


# ═════════════════════════ 52 · 3 июля · 5 ноября · пять шунтов ═════════════════════════
@scene("52")
def s52(t, dur):
    c_tret = cue("52", "Третье июля", 0)
    c_vyig = cue("52", "Ельцин выигрывает выборы", 36)
    c_pyatogo = cue("52", "Пятого ноября", 63)
    c_ostan = cue("52", "останавливают его сердце", 86)
    c_shunt = cue("52", "вшивают пять шунтов", 112)

    def a_pulse(tt, d):
        img = C.kb(dark_bg(131), tt / 6.0, 0.02, 0.5, 0.5)
        return C.over(img, kardio(tt + 5, a=0.6)).convert("RGB")

    def b_vybory(tt, d):
        img = photo_move("yeltsin_1996_april*.jpg", tt, d, 0.12, 0.5, 0.35, pan=0.05)
        return C.over(img, K.date_tag("3 ИЮЛЯ 1996", C.seg(tt, 0.0, 0.5), px=56),
                      cap("Борис Ельцин", "второй тур · победа", None, C.seg(tt, 0.3, 0.8))).convert("RGB")

    def c_heart(tt, d):
        img = C.kb(dark_bg(132), tt / 10.0, 0.02, 0.5, 0.5)
        # сетка кардиомонитора — чтобы кадр не был чёрным (листы 22.12)
        grid = C.layer()
        gd = ImageDraw.Draw(grid)
        for gx in range(0, W, 80):
            gd.line([(gx * SS, 0), (gx * SS, H * SS)], fill=(60, 70, 64, 90), width=1 * SS)
        for gy in range(0, H, 80):
            gd.line([(0, gy * SS), (W * SS, gy * SS)], fill=(60, 70, 64, 90), width=1 * SS)
        img = C.over(img, C.done(grid)).convert("RGB")
        kf = C.seg(tt, c_ostan - c_pyatogo, c_ostan - c_pyatogo + 0.8)
        lays = [K.date_tag("5 НОЯБРЯ 1996", C.seg(tt, 0.0, 0.5), px=56), kardio(tt + 8, k_flat=kf)]
        ks = C.seg(tt, c_shunt - c_pyatogo, c_shunt - c_pyatogo + 1.0)
        if ks > 0:
            lay = C.layer()
            dd = ImageDraw.Draw(lay)
            for i in range(5):
                ki = C.seg(ks, i / 5, i / 5 + 0.25)
                if ki > 0:
                    x = (W * 0.36 + i * 120) * SS
                    dd.rectangle([x, (H * 0.36) * SS, x + 16 * SS, (H * 0.36 + 150 * ki) * SS], fill=C.WHITE + (255,))
            lays.append(C.done(lay))
            lays.append(label("ПЯТЬ ШУНТОВ", C.seg(ks, 0.7, 1.0), H * 0.58, 56, C.WHITE, track=0.4))
            lays.append(kardio(tt + 8, k_flat=1 - C.seg(ks, 0.8, 1.0), bpm=60))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_pulse), (c_tret, b_vybory), (c_pyatogo, c_heart)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 53 · Стоянов: Борису надо беречь сердце ═════════════════════════
@scene("53")
def s53(t, dur):
    c_pochti = cue("53", "Почти теми же словами", 0)
    c_borisu = cue("53", "Борису надо беречь сердце", 110)
    img = V.vanga("st5", ST, t, src(ST, 1300.0), push=0.03, hand=1.5, k_grade=0.9, **CF)
    lays = [cap("Огнян Стоянов, родственник Ванги", "рассказ", "«Ванга. Человек и феномен» · Первый канал", C.seg(t, c_pochti, c_pochti + 0.6))]
    kb_ = C.seg(t, c_borisu, c_borisu + 0.6)
    if kb_ > 0:
        img = C.fade(img, 1 - 0.4 * kb_)
        lays.append(word("БОРИСУ НАДО БЕРЕЧЬ СЕРДЦЕ", kb_, H * 0.56, 96, "head", C.WHITE, 0.06, rise=30, maxw=W - 2 * SAFE_X))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 54 · кто придёт после Ельцина ═════════════════════════
@scene("54")
def s54(t, dur):
    c_no = cue("54", "Но Медведев задал", 0)
    c_kto = cue("54", "Кто придёт после Ельцина", 42)

    def a_med(tt, d):
        fr = V.vanga("med3", MVF, tt, src(MVF, 338.0), push=0.0, hand=1.0, k_grade=0.9, **MV)
        return C.over(okno(fr, tt, 0.80, push=0.03), cap(*CAP_MED, k=C.seg(tt, 0.2, 0.7))).convert("RGB")

    def b_q(tt, d):
        img = black()
        return C.over(img, word("КТО ПРИДЁТ ПОСЛЕ ЕЛЬЦИНА?", C.seg(tt, 0.0, 0.5), H * 0.55, 110, "head", C.WHITE, 0.06, rise=40, maxw=W - 2 * SAFE_X)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_med), (c_kto, b_q)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 55 · Ванга думает · человек, которого вы не знаете ═════════════════════════
@scene("55")
def s55(t, dur):
    c_imeni = cue("55", "Имени она не назвала", 0)
    c_eto = cue("55", "Это человек которого вы сейчас не знаете", 42)
    c_no = cue("55", "Но потом его имя", 85)

    def a_vanga(tt, d):
        fr = V.vanga("mv1900", "m_mv_1855.mp4", tt, src("m_mv_1855.mp4", 1150.0), push=0.0, hand=1.2, k_grade=0.9, **MV)
        img = okno(fr, tt, 0.80, push=0.03)
        return C.over(img, cap(*CAP_MV, k=C.seg(tt, 1.5, 2.2))).convert("RGB")

    def b_words(tt, d):
        fr = V.vanga("mv1900", "m_mv_1855.mp4", tt + (c_eto - 0.3), src("m_mv_1855.mp4", 1150.0), push=0.0, hand=1.2, k_grade=0.9, **MV)
        img = C.fade(okno(fr, tt + 3, 0.80, push=0.0), 0.45)
        ks = [C.seg(tt, 0.0, 0.6), C.seg(tt, c_no - c_eto + 0.3, c_no - c_eto + 0.9)]
        lays = V.quote_lines(["Это человек, которого вы сейчас не знаете.", "Но потом его имя громко прозвучит на весь мир."], ks, y0=H * 0.40, px=64, lead=1.5,
                             src="по рассказу Сергея Медведева · «Комсомольская правда», 2008", src_k=C.seg(tt, c_no - c_eto + 1.5, c_no - c_eto + 2.0))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_vanga), (c_eto - 0.3, b_words)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 56 · диктофон · Здравствуйте · чистая лента ═════════════════════════
@scene("56")
def s56(t, dur):
    c_ves = cue("56", "Весь разговор", 0)
    c_vkl = cue("56", "В Москве включил запись", 48)
    c_odno = cue("56", "На плёнке было одно слово", 72)
    c_zdr = cue("56", "Здравствуйте", 100)
    c_dalshe = cue("56", "Дальше чистая лента", 114)
    img = C.kb(dark_bg(111, (10, 10, 12)), t / max(dur, 1), 0.02, 0.5, 0.5)
    vu = 0.0
    if c_zdr - 0.1 < t < c_zdr + 0.8:
        vu = 0.7 * math.sin((t - c_zdr + 0.1) / 0.9 * math.pi)
    elif t < c_zdr - 0.1 and t > c_vkl:
        vu = 0.03 * abs(math.sin(t * 9))
    lays = [katushki(t, vu=vu, a=C.seg(t, 0.0, 0.8))]
    kz = C.seg(t, c_zdr, c_zdr + 0.6)
    if kz > 0:
        lays.append(fx.typed("Здравствуйте.", kz, "serif", 72, C.WHITE, W * 0.30, H * 0.90, 0.0, True, t))
    kd = C.seg(t, c_dalshe, c_dalshe + 0.6)
    if kd > 0:
        lays.append(label("ДАЛЬШЕ ЧИСТАЯ ЛЕНТА", kd, H * 0.96, 30))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 57 · катушки · Ванга с Косторным ═════════════════════════
@scene("57")
def s57(t, dur):
    c_o = cue("57", "О том же человеке", 0)
    c_kum = cue("57", "кто называет себя её кумом", 32)
    c_kost = cue("57", "Сергей Косторной", 60)

    def a_reels(tt, d):
        img = C.kb(dark_bg(111, (10, 10, 12)), (tt + 12) / 20.0, 0.02, 0.5, 0.5)
        return C.over(img, katushki(tt + 12, vu=0.0, a=1.0 - 0.5 * C.seg(tt, 1.2, 2.0))).convert("RGB")

    def b_ko(tt, d):
        img = V.vanga("ko20", "k_ko_0020.mp4", tt, src("k_ko_0020.mp4", 30.0), push=0.03, hand=1.2, k_grade=0.9, zoom=1.1, cx=0.5, cy=0.45)
        return C.over(img, cap("Ванга и Сергей Косторной", None, "из его архива", C.seg(tt, c_kost - c_o, c_kost - c_o + 0.6))).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_reels), (c_o, b_ko)], dur)
    img = C.over(fn(tt, d), V.golos_okno("57", t, C.seg(t, 1.8, 2.6), y=H - 178)).convert("RGB")
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 58 · КОСТОРНОЙ 05:56–06:09 своим голосом ═════════════════════════
@scene("58")
def s58(t, dur):
    img = V.vanga("ko540", "k_ko_0540.mp4", t, src("k_ko_0540.mp4", 356.0), push=0.02, hand=1.0, k_grade=0.9, zoom=1.08, cx=0.5, cy=0.45)
    return C.finish(C.over(img, cap(*CAP_KO, k=C.seg(t, 0.3, 0.9)), V.golos_okno("58", t, C.seg(t, 0.2, 0.8), y=H - 178)).convert("RGB"), t, dur, fi=0.3, fo=0.3, grain_k=0.03, vig=0.25)


# ═════════════════════════ 59 · править долго · 31.12.1999 ═════════════════════════
@scene("59")
def s59(t, dur):
    c_tot = cue("59", "Тот кто придёт", 0)
    c_dolgo = cue("59", "будет править долго", 30)
    c_smerti = cue("59", "До самой смерти", 50)

    def a_words(tt, d):
        img = photo_move("parad_rakety*.jpg", tt, d, 0.08, 0.5, 0.45, dark=0.7, k_bw=0.9)   # парад на Красной площади в темноте, не чёрный
        return C.over(img, word("БУДЕТ ПРАВИТЬ ДОЛГО", C.seg(tt, c_dolgo - c_tot, c_dolgo - c_tot + 0.5), H * 0.46, 120, "head", C.WHITE, 0.08, rise=40),
                      word("ДО САМОЙ СМЕРТИ", C.seg(tt, c_smerti - c_tot, c_smerti - c_tot + 0.5), H * 0.64, 120, "head", C.GREY_L, 0.08, rise=40)).convert("RGB")

    def b_1999(tt, d):
        img = photo_move("yeltsin_putin_1999*.jpg", tt, d, 0.14, 0.5, 0.4, pan=0.05)
        return C.over(img, K.date_tag("31 ДЕКАБРЯ 1999", C.seg(tt, 0.0, 0.5), px=56),
                      cap("Кремль", "Ельцин передаёт полномочия Путину", None, C.seg(tt, 0.3, 0.8))).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_words), (c_smerti + 1.2, b_1999)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 60 · две даты · 2036 | 2039 ═════════════════════════
def dve_daty(k_l, k_r, left="2036", right="2039", sub_l="", sub_r="", k_sub=0.0, skobka=0.0):
    lays = []
    for side, k, txt, sub in ((-1, k_l, left, sub_l), (1, k_r, right, sub_r)):
        if k <= 0:
            continue
        x = W / 2 + side * 420
        lays.append(C.text_layer([txt], "head", 220, C.WHITE, x, H * 0.52, "ms", 0.04, a=k))
        if sub and k_sub > 0:
            lays.append(C.text_layer([sub], "head_l", 30, C.GREY_L, x, H * 0.52 + 70, "ms", 0.3, a=k_sub))
    if skobka > 0:
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        x0, x1, y = W / 2 - 240, W / 2 + 240, H * 0.30
        d.line([(x0 * SS, (y + 30) * SS), (x0 * SS, y * SS), ((x0 + (x1 - x0) * skobka) * SS, y * SS)], fill=C.RED + (255,), width=5 * SS)
        if skobka >= 1:
            d.line([(x1 * SS, y * SS), (x1 * SS, (y + 30) * SS)], fill=C.RED + (255,), width=5 * SS)
        lays.append(C.done(lay))
        lays.append(C.text_layer(["3 ГОДА"], "head", 72, C.WHITE, W / 2, y - 30, "ms", 0.1, a=C.seg(skobka, 0.7, 1.0)))
    return lays


@scene("60")
def s60(t, dur):
    c_a = cue("60", "А теперь положим рядом", 0)
    c_perv = cue("60", "Первая", 33)
    c_do36 = cue("60", "до две тысячи тридцать шестого", 115)
    c_83 = cue("60", "Ему будет восемьдесят три", 148)
    c_vtor = cue("60", "Вторая", 175)
    c_39 = cue("60", "тридцать девятый", 212)

    def a_plashki(tt, d):
        img = C.kb(dark_bg(121, (12, 12, 15)), tt / max(d, 1), 0.03, 0.5, 0.5)
        lay = C.layer()
        dd = ImageDraw.Draw(lay)
        for side in (-1, 1):
            x = W / 2 + side * 420
            a = int(255 * C.seg(tt, 0.2 + 0.3 * (side > 0), 0.8 + 0.3 * (side > 0)))
            dd.rectangle([(x - 260) * SS, (H * 0.52 - 150) * SS, (x + 260) * SS, (H * 0.52 + 110) * SS], outline=C.GREY_L + (a,), width=3 * SS)
        # плашки не пустые: «ПЕРВАЯ» / «ВТОРАЯ» серым внутри (листы 22.12)
        lays = [C.done(lay)]
        for side, txt in ((-1, "ПЕРВАЯ"), (1, "ВТОРАЯ")):
            lays.append(C.text_layer([txt], "head_l", 54, C.GREY, W / 2 + side * 420, H * 0.52 + 10, "ms", 0.4, a=C.seg(tt, 0.5 + 0.3 * (side > 0), 1.1 + 0.3 * (side > 0))))
        return C.over(img, *lays, label("НАШ СЧЁТ", C.seg(tt, 0.8, 1.3), H - 120, 30)).convert("RGB")

    def b_daty(tt, d):
        img = C.kb(dark_bg(121, (12, 12, 15)), (tt + 2) / 12.0, 0.03, 0.5, 0.5)
        k36 = C.seg(tt, c_do36 - c_perv, c_do36 - c_perv + 0.6)
        k39 = C.seg(tt, c_39 - c_perv, c_39 - c_perv + 0.6)
        kb_ = C.seg(tt, 0.0, 0.6)
        lays = []
        if kb_ > 0 and k36 < 1:
            ph = foto("konstituciya*.jpg")
            pt = V.portret(os.path.relpath(F("konstituciya*.jpg"), C.ARCHIV), 300, 400, ["бюллетень", "поправки 2020"], bw=False, cy_crop=0.1)
            lays.append(V.portret_layer(pt, W / 2 - 420, H * 0.52, kb_ * (1 - k36), ang=-3, rise=40))
        lays += dve_daty(k36, k39, sub_l="Конституция с поправками 2020", sub_r="её срок для старой России", k_sub=max(k36, k39))
        k83 = C.seg(tt, c_83 - c_perv, c_83 - c_perv + 0.5)
        if k83 > 0:
            lays.append(C.text_layer(["ему будет 83"], "head_l", 40, C.WHITE, W / 2 - 420, H * 0.52 + 120, "ms", 0.2, a=k83))
        lays.append(label("НАШ СЧЁТ", 1.0, H - 120, 30))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_plashki), (c_perv, b_daty)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 61 · три года ═════════════════════════
@scene("61")
def s61(t, dur):
    c_mezhdu = cue("61", "Между ними три года", 0)
    c_chto = cue("61", "Что должно уместиться", 22)
    img = C.kb(dark_bg(121, (12, 12, 15)), (t + 14) / 24.0, 0.03, 0.5, 0.5)
    lays = dve_daty(1.0, 1.0, sub_l="Конституция с поправками 2020", sub_r="её срок для старой России", k_sub=1.0, skobka=C.seg(t, c_mezhdu, c_mezhdu + 1.0))
    lays.append(label("ЧТО ДОЛЖНО УМЕСТИТЬСЯ В ЭТИ ТРИ ГОДА, ОНА НЕ СКАЗАЛА", C.seg(t, c_chto, c_chto + 0.6), H * 0.80, 30, C.WHITE))
    lays.append(label("НАШ СЧЁТ", 1.0, H - 120, 30))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 62 · зато о соседней стране ═════════════════════════
@scene("62")
def s62(t, dur):
    c_zato = cue("62", "Зато о соседней стране", 0)
    UA2 = K.Okno(lon=(18.0, 60.0), lat=(40.0, 62.0))
    u = C.seg(t, c_zato, c_zato + 3.0)
    img = map_base(UA2, "Ukraine", t / max(dur, 1), 0.10, 0.5 - 0.15 * u, 0.5 + 0.15 * u, bright=1.5 - 0.6 * u)
    return C.finish(C.over(img, label("СОСЕДНЯЯ СТРАНА", C.seg(t, c_zato + 1.0, c_zato + 1.6), H - 150, 44, C.WHITE, track=0.3)).convert("RGB"),
                    t, dur, fi=0.0, fo=0.8, grain_k=0.03, vig=0.3)
