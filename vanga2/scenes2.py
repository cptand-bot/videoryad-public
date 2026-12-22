#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ванга 2 — блок 2 «РОССИЯ», сцены 21–42 (раскадровка 34–69)."""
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
from scenes import (scene, cue, src, F, foto, bw, okno, photo_move, cap, digits, CF, CF_FACE, NOVA, MV, band,
                    CAP_CF, CAP_FE, CAP_MV, map_base, rings, dot, world_dots, WORLD, EURASIA, BALKAN, VOZHDI, perevod)

SCENES = {}
_reg = scene


def scene(sid):
    def deco(fn):
        SCENES[sid] = fn
        return fn
    return deco


# ── источники
SIDOROV_17 = ["«Через шесть лет мир начнёт", "решительно меняться.", "Старые вожди уйдут.", "Придут новые».",
              "— Валентин Сидоров, «Людмила и Вангелия», 1992"]
SIDOROV_25a = ["«Сейчас вы называетесь Союз,", "а потом будете называться,", "как при святом Сергии, — Русь»."]
SIDOROV_25b = ["«Нет силы, которая остановит Россию.", "Она всё сметёт со своего пути", "и станет господарем всего мира»."]
V.SHOTS["duma"] = ("нет.png", "ДУМА · СОФИЯ", "12 август 1996", "Ванга: Русия е прамайка на всички славянски държави",
                   "Россия — праматерь всех славянских держав. Те, кто от неё отвернулся, вернутся в новом обличье.")
CAP_ST = ("Огнян Стоянов", "родственник Ванги", "«Ванга. Человек и феномен» · Первый канал")
TRI = K.Okno(lon=(20.0, 125.0), lat=(5.0, 66.0))
K.CITIES.update({"Пекин": (116.40, 39.90), "Дели": (77.21, 28.61), "Москва": (37.62, 55.75), "Рейкьявик": (-21.94, 64.15)})


def page(lines, ks, src_k=0.0, src_text="по книге Сидорова · 1992", y0=H * 0.34, px=66):
    """типографская страница-цитата: строки по одной на тёмной бумаге"""
    img = C.kb(C.paper(W, H, seed=5, tone=(44, 42, 40), dark=0.0), 0.0, 0.0)
    lays = []
    for i, (ln, k) in enumerate(zip(lines, ks)):
        if k <= 0:
            continue
        kind = "serif"
        lays.append(C.text_layer([ln], kind, px if not ln.startswith("—") else 34, C.WHITE if not ln.startswith("—") else C.GREY_L,
                                 SAFE_X + 40, y0 + i * (px * 1.5), "ls", 0.0, a=C.clamp(k)))
    if src_k > 0:
        lays.append(label(src_text.upper(), src_k, H - 120, 28, C.GREY_L, x=SAFE_X + 40, anchor="ls"))
    return C.over(img, *lays).convert("RGB")


def book_card(tt, k, k_name=0.0):
    """обложка тонкой книги объектом на тёмной столешнице (361×480 — не растягивать) + карточка имени"""
    img = C.kb(dark_bg(51, (16, 15, 14)), tt / 8.0, 0.03, 0.5, 0.5)
    cover = foto("sidorov_*oblozhka*.jpg")
    cw, ch = 361, 480
    sc = 1.35
    cover = cover.resize((int(cw * sc), int(ch * sc)), Image.LANCZOS)
    lay = V.card_layer(cover, W * 0.30, H * 0.52 + (1 - C.out_cubic(k)) * 60, scale=1.0, tilt=0.0, rot=-3.0, a=C.clamp(k * 2))
    lays = [lay]
    if k_name > 0:
        lays += [C.text_layer(["ВАЛЕНТИН СИДОРОВ"], "head", 64, C.WHITE, W * 0.52, H * 0.42, "ls", 0.06, a=k_name),
                 C.text_layer(["поэт · писатель · Москва"], "head_l", 34, C.GREY_L, W * 0.52, H * 0.42 + 70, "ls", 0.2, a=k_name),
                 C.text_layer(["«Людмила и Вангелия» · 1992"], "head_l", 34, C.GREY_L, W * 0.52, H * 0.42 + 125, "ls", 0.2, a=C.seg(k_name, 0.5, 1.0))]
    return C.over(img, *lays).convert("RGB")


# ═════════════════════════ 21 · титр РОССИЯ · Сидоров ═════════════════════════
@scene("21")
def s21(t, dur):
    c_gost = cue("21", "Гостя из Москвы звали", 0)
    c_poet = cue("21", "Поэт писатель", 40)
    c_zapisal = cue("21", "И потом записал", 100)

    def a_title(tt, d):
        return C.act_title("2", "Россия", tt, 1.5)

    def b_book(tt, d):
        img = book_card(tt, C.seg(tt, 0.0, 0.8), C.seg(tt, c_poet - c_gost + 1.0 - 0.3, c_poet - c_gost + 1.5))
        kz = C.seg(tt, c_zapisal - c_gost + 1.0, c_zapisal - c_gost + 2.6)
        if kz > 0:
            img = C.over(img, fx.typed("…и потом записал всё, что услышал.", kz, "serif", 44, C.WHITE, W * 0.52, H * 0.70, 0.0, True, t)).convert("RGB")
        return img

    fn, tt, d = shots(t, [(0.0, a_title), (1.5, b_book)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 22 · Брежнев · ракеты · войны не будет ═════════════════════════
@scene("22")
def s22(t, dur):
    c_vsp = cue("22", "Вспомните то лето", 0)
    c_rakety = cue("22", "Ракеты по обе стороны", 28)
    c_mir = cue("22", "Мир ждёт большой войны", 62)
    c_ne = cue("22", "Войны не будет", 118)

    def a_brezh(tt, d):
        img = V.vanga("brz", "hronika/Brezhnev_Signing_Agreements.webm", tt, 40.0, push=0.03, hand=1.0, k_grade=0.85, zoom=1.1, cx=0.5, cy=0.4)
        return C.over(img, cap("Леонид Брежнев", "1979", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def b_parad(tt, d):
        img = photo_move("parad_tribuna_1976*.jpg", tt, d, 0.16, 0.5, 0.45, pan=0.08, k_bw=0.6)
        return C.over(img, cap("Красная площадь", "парад · 1976", None, C.seg(tt, 0.2, 0.7)),
                      K.date_tag("1979", C.seg(tt, c_mir - c_rakety, c_mir - c_rakety + 0.5))).convert("RGB")

    def c_net(tt, d):
        img = black()
        return C.over(img, word("ВОЙНЫ НЕ БУДЕТ", C.seg(tt, 0.0, 0.5), H * 0.56, 150, "head", C.WHITE, 0.08, rise=40),
                      label("ПО КНИГЕ СИДОРОВА", C.seg(tt, 0.8, 1.3), H * 0.56 + 110, 30)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_brezh), (c_rakety, b_parad), (c_ne, c_net)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 23 · первый срок · цитата гл. 17 ═════════════════════════
@scene("23")
def s23(t, dur):
    c_i = cue("23", "И называет первый срок", 0)
    c_shest = cue("23", "Шесть лет", 24)
    c_starye = cue("23", "Старые вожди уйдут", 35)
    ks = [C.seg(t, 0.2, 0.8), C.seg(t, 0.6, 1.2), C.seg(t, c_starye, c_starye + 0.6), C.seg(t, c_starye + 0.5, c_starye + 1.1), C.seg(t, c_starye + 1.2, c_starye + 1.8)]
    img = page(SIDOROV_17, ks)
    k6 = C.seg(t, c_shest, c_shest + 0.4)
    if k6 > 0:
        img = C.over(img, word("6", k6, H * 0.86, 160, "head", C.WHITE, 0.0, x=W - SAFE_X - 120, rise=40)).convert("RGB")
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 24 · трибуна · три генсека · 28 месяцев ═════════════════════════
@scene("24")
def s24(t, dur):
    c_posm = cue("24", "Посмотрите на эту трибуну", 0)
    c_kazh = cue("24", "Каждому за семьдесят", 28)
    c_noyabr = cue("24", "Ноябрь восемьдесят второго", 100)
    c_fevral = cue("24", "Февраль восемьдесят четвёртого", 148)
    c_mart = cue("24", "Март восемьдесят пятого", 189)
    c_tri = cue("24", "Три генеральных секретаря", 223)

    def a_trib(tt, d):
        img = photo_move("tribuna*.jpg", tt, d, 0.22, 0.5, 0.35, k_bw=1.0, pan=0.1)
        return C.over(img, cap("Трибуна Мавзолея", "Москва", None, C.seg(tt, 0.3, 0.8)),
                      label("КАЖДОМУ ЗА СЕМЬДЕСЯТ", C.seg(tt, c_kazh - c_posm, c_kazh - c_posm + 0.5), H - 150, 44, C.WHITE, track=0.3)).convert("RGB")

    def b_three(tt, d):
        img = C.kb(dark_bg(61, (12, 12, 15)), tt / max(d, 1), 0.03, 0.5, 0.5)
        cues_ = [c_noyabr, c_fevral, c_mart]
        lays = []
        for i, ((pat, txt), cc) in enumerate(zip(VOZHDI, cues_)):
            k = C.seg(tt, cc - c_noyabr, cc - c_noyabr + 0.6)
            if k <= 0:
                continue
            kg = C.seg(tt, cc - c_noyabr + 1.6, cc - c_noyabr + 2.6)   # уходит в серый — «хоронят»
            nm, yr = txt.split(" · ")
            pt = V.portret(os.path.relpath(F(pat), C.ARCHIV), 440, 560, [nm.title(), yr], bw=True, cy_crop=0.18)
            lay = V.portret_layer(pt, W * (0.22 + 0.28 * i), H * 0.47, k, ang=(-3, 2, -1)[i], rise=60, a=1.0 - 0.55 * kg)
            lays.append(lay)
        k28 = C.seg(tt, c_tri - c_noyabr, c_tri - c_noyabr + 0.8)
        if k28 > 0:
            lays.append(C.over(C.text_layer([fx_num(28, k28)], "head", 150, C.WHITE, W / 2, H * 0.90, "ms", 0.04, a=k28),
                               C.text_layer(["МЕСЯЦЕВ · ТРИ ГЕНЕРАЛЬНЫХ СЕКРЕТАРЯ"], "head_l", 30, C.GREY_L, W / 2, H * 0.95, "ms", 0.3, a=k28)))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_trib), (c_noyabr - 0.2, b_three)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


def fx_num(n, k):
    return str(int(round(n * C.clamp(k))))


# ═════════════════════════ 25 · на шестой год — Горбачёв ═════════════════════════
@scene("25")
def s25(t, dur):
    c_i = cue("25", "И на шестой год", 0)
    c_chel = cue("25", "человек пятидесяти четырёх лет", 42)

    def a_photo(tt, d):
        img = photo_move("gorbachev_1985*.jpg", tt, d, 0.10, 0.5, 0.22)
        return C.over(img, cap("Михаил Горбачёв", "11 марта 1985", None, C.seg(tt, 0.3, 0.8)),
                      word("54", C.seg(tt, c_chel - c_i, c_chel - c_i + 0.4), H * 0.60, 220, "head", C.WHITE, 0.0, x=W * 0.78, rise=40)).convert("RGB")

    def b_video(tt, d):
        img = V.vanga("g88b", "hronika/gorbachev_moscow_1988.webm", tt, 12.0, push=0.03, hand=1.0, k_grade=0.85, zoom=1.15, cx=0.5, cy=0.4)
        return C.over(img, cap("Горбачёв", "Кремль · 1988", None, 1.0)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_photo), (max(1.0, c_chel - c_i + 1.2), b_video)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 26 · сад · снег · соки · весна ═════════════════════════
def sneg(tt, n=160, seed=3):
    """редкий снег кодом"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    rng = np.random.default_rng(seed)
    xs, ys, sp, r = rng.random(n), rng.random(n), 0.4 + rng.random(n), 1.5 + rng.random(n) * 2.5
    for i in range(n):
        y = ((ys[i] + tt * sp[i] * 0.05) % 1.0) * H
        x = ((xs[i] + 0.01 * math.sin(tt * 1.3 + i)) % 1.0) * W
        rr = r[i] * SS
        d.ellipse([x * SS - rr, y * SS - rr, x * SS + rr, y * SS + rr], fill=(240, 240, 245, 170))
    return C.done(lay)


@scene("26")
def s26(t, dur):
    c_tomu = cue("26", "Тому же времени", 0)
    c_sad = cue("26", "Сад Кругом снег", 38)
    c_soki = cue("26", "Из глубины земли", 56)
    c_vesna = cue("26", "В Россию идёт необычная весна", 100)

    def a_zima(tt, d):
        img = photo_move("zima_nikolskaya*.jpg", tt, d, 0.10, 0.5, 0.5, pan=0.05)
        img = C.over(img, sneg(tt)).convert("RGB")
        return C.over(img, label("ПРИПИСЫВАЮТ", C.seg(tt, 0.4, 0.9), H - 120, 30, C.WHITE)).convert("RGB")

    def b_zima2(tt, d):
        img = photo_move("zima_russia2*.jpg", tt, d, 0.12, 0.45, 0.55, pan=0.08)
        kv = C.seg(tt, c_vesna - c_soki, c_vesna - c_soki + 1.5)
        # «весна»: снег редеет, кадр теплеет
        img = C.over(img, sneg(tt + 4, n=int(160 * (1 - kv)) + 1)).convert("RGB")
        if kv > 0:
            a = np.asarray(img, np.float32)
            a[..., 0] = np.clip(a[..., 0] * (1 + 0.10 * kv), 0, 255)
            a[..., 2] = np.clip(a[..., 2] * (1 - 0.10 * kv), 0, 255)
            img = Image.fromarray(a.astype(np.uint8), "RGB")
        return C.over(img, label("ПРИПИСЫВАЮТ", 1.0, H - 120, 30, C.WHITE)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_zima), (c_soki, b_zima2)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 27 · Союз → Русь ═════════════════════════
@scene("27")
def s27(t, dur):
    c_no = cue("27", "Но шесть лет были только началом", 0)
    c_dalshe = cue("27", "Дальше она сказала Сидорову", 35)
    c_seychas = cue("27", "Сейчас вы называетесь Союз", 115)
    c_potom = cue("27", "А потом будете называться", 143)
    c_rus = cue("27", "Русь", 195)

    def a_vanga(tt, d):
        img = V.vanga("fe3640", "f_fe_3630.mp4", tt, src("f_fe_3630.mp4", 2200.0), push=0.0, hand=0.0, k_grade=0.8, zoom=1.0)
        return C.over(okno(img, tt, 0.78, push=0.04), cap(*CAP_FE, k=C.seg(tt, 0.3, 0.8))).convert("RGB")

    def b_words(tt, d):
        img = black()
        ks = C.seg(tt, 0.0, 0.5)
        kp = C.seg(tt, c_potom - c_seychas, c_potom - c_seychas + 0.6)
        kr = C.seg(tt, c_rus - c_seychas, c_rus - c_seychas + 0.4)
        lays = [word("СОЮЗ", ks * (1 - 0.8 * kr), H * 0.50 if kr <= 0 else H * 0.28, 200, "head", C.GREY_L if kr > 0 else C.WHITE, 0.1, rise=40)]
        if kp > 0:
            lays.append(label("КАК ПРИ СВЯТОМ СЕРГИИ", kp, H * 0.44 if kr > 0 else H * 0.62, 34))
        if kr > 0:
            lays.append(word("РУСЬ", kr, H * 0.78, 260, "head", C.WHITE, 0.12, rise=60))
        img = C.over(img, *lays).convert("RGB")
        return flash(img, tt - (c_rus - c_seychas), 0.1, 0.4) if 0 < tt - (c_rus - c_seychas) < 0.12 else img

    fn, tt, d = shots(t, [(0.0, a_vanga), (c_seychas - 0.3, b_words)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 28 · лавра · Союз кажется вечным ═════════════════════════
@scene("28")
def s28(t, dur):
    c_79 = cue("28", "Семьдесят девятый год", 0)
    c_nikto = cue("28", "Никто в целом свете", 55)

    def a_lavra(tt, d):
        img = photo_move("lavra_uspenskiy*.jpg", tt, d, 0.12, 0.5, 0.35, pan=0.06)
        return C.over(img, cap("Троице-Сергиева лавра", None, None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def b_flag(tt, d):
        img = photo_move("kremlin_night*.jpg", tt, d, 0.10, 0.5, 0.45, dark=0.2)
        img = C.over(img, flag_layer(tt, red=1.0, tri=0.0, pos=1.0), K.date_tag("1979", C.seg(tt, 0.1, 0.5))).convert("RGB")
        return img

    def c_brezh(tt, d):
        img = V.vanga("brz2", "hronika/Brezhnev_Signing_Agreements.webm", tt, 120.0, push=0.03, hand=1.0, k_grade=0.85, zoom=1.1, cx=0.5, cy=0.4)
        return C.over(img, label("КАЖЕТСЯ ВЕЧНЫМ", C.seg(tt, 0.2, 0.7), H - 150, 44, C.WHITE, track=0.3)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_lavra), (c_79, b_flag), (c_nikto, c_brezh)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


def flag_layer(tt, red=1.0, tri=0.0, pos=1.0, x=W * 0.5, y_top=H * 0.18, y_bot=H * 0.62):
    """флагшток и флаг кодом: красный на высоте pos (1 — верх), триколор поднимается на tri"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.rectangle([(x - 3) * SS, y_top * SS, (x + 3) * SS, (y_bot + 60) * SS], fill=(200, 200, 205, 255))
    fw, fh = 260, 130

    def flag(y, cols, a):
        for i, col in enumerate(cols):
            h = fh / len(cols)
            pts = []
            for j in range(0, fw + 1, 10):
                wave = 8 * math.sin(tt * 4 + j / 40.0)
                pts.append(((x + 6 + j) * SS, (y + i * h + wave) * SS))
            for j in range(fw, -1, -10):
                wave = 8 * math.sin(tt * 4 + j / 40.0)
                pts.append(((x + 6 + j) * SS, (y + (i + 1) * h + wave) * SS))
            d.polygon(pts, fill=col + (int(255 * a),))
    if red > 0:
        flag(y_top + (y_bot - y_top) * (1 - pos), [(190, 30, 30)], red)
    if tri > 0:
        flag(y_top + (y_bot - y_top) * (1 - tri), [(235, 235, 235), (30, 60, 160), (200, 30, 30)], 1.0)
    return C.done(lay)


# ═════════════════════════ 29 · шкала · 25 декабря 1991 ═════════════════════════
def shkala(items, k, y=H * 0.55, x0=SAFE_X + 120, x1=W - SAFE_X - 120, px=56):
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.rectangle([x0 * SS, y * SS, (x0 + (x1 - x0) * C.clamp(k)) * SS, (y + 3) * SS], fill=C.GREY_L + (255,))
    n = len(items)
    f = C.font("head", px * SS)
    for i, txt in enumerate(items):
        u = i / max(1, n - 1)
        ki = C.seg(k, u * 0.9, u * 0.9 + 0.1)
        if ki <= 0:
            continue
        x = x0 + (x1 - x0) * u
        d.ellipse([x * SS - 10 * SS, y * SS - 8 * SS, x * SS + 10 * SS, y * SS + 12 * SS], fill=C.WHITE + (int(255 * ki),))
        C.tracked(d, x * SS, (y - 40) * SS, txt, f, C.WHITE + (int(255 * ki),), 0.04, "ms")
    return C.done(lay)


@scene("29")
def s29(t, dur):
    c_25 = cue("29", "Двадцать пятое декабря", 0)
    c_flag = cue("29", "Красный флаг над Кремлём", 42)
    c_net = cue("29", "Союза больше нет", 78)

    def a_shkala(tt, d):
        img = C.kb(dark_bg(71, (12, 12, 15)), tt, 0.03, 0.5, 0.5)
        return C.over(img, shkala(["1979", "1985", "ДЕКАБРЬ 1991"], C.seg(tt, 0.1, 0.9))).convert("RGB")

    def b_flag(tt, d):
        img = photo_move("kremlin_night*.jpg", tt, d, 0.08, 0.5, 0.45, dark=0.25)
        kd = C.seg(tt, c_flag - c_25, c_flag - c_25 + 2.2)
        kt = C.seg(tt, c_flag - c_25 + 1.4, c_flag - c_25 + 3.2)
        lays = [flag_layer(tt, red=1.0 - kd, tri=kt, pos=1.0 - kd),
                K.date_tag("25 ДЕКАБРЯ 1991", C.seg(tt, 0.0, 0.5), px=56, sub="19:38")]
        kn = C.seg(tt, c_net - c_25, c_net - c_25 + 0.5)
        if kn > 0:
            lays.append(word("СОЮЗА БОЛЬШЕ НЕТ", kn, H - 150, 84, "head", C.WHITE, 0.06, rise=30))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_shkala), (c_25, b_flag)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 30 · три страны · карта ═════════════════════════
TRI_PTS = [K.CITIES["Москва"], K.CITIES["Дели"], K.CITIES["Пекин"], K.CITIES["Москва"]]


def tri_map(tt, k_dots=(0, 0, 0), k_line=0.0, dash=True, bright=1.5):
    img = map_base(TRI, "Russia", tt / 10.0, 0.03, 0.5, 0.5, bright=bright)
    lays = []
    if k_line > 0:
        lays.append(K.line_layer(TRI_PTS, k_line, okno=TRI, color=C.WHITE, width=4, dash=(18, 14) if dash else None, glow=False, head=False))
    for c, k in zip(["Пекин", "Дели", "Москва"], k_dots):
        lays.append(dot(TRI, c, k))
        if k > 0.5:
            lays.append(K.city_layer([c], C.seg(k, 0.5, 1.0), okno=TRI, px=34))
    return C.over(img, *lays).convert("RGB")


@scene("30")
def s30(t, dur):
    c_no = cue("30", "Но старая Россия", 0)
    c_kitay = cue("30", "Китай", 105)
    c_indiya = cue("30", "Индия", 112)
    c_moskva = cue("30", "И Москва", 120)
    ks = (C.seg(t, c_kitay, c_kitay + 0.5), C.seg(t, c_indiya, c_indiya + 0.5), C.seg(t, c_moskva, c_moskva + 0.5))
    img = tri_map(t, ks)
    if t < c_no + 1.2:
        img = C.fade(img, 0.6 + 0.4 * C.seg(t, c_no, c_no + 1.2))
    return C.finish(C.over(img, label("В ОДНОЙ ТОЧКЕ СОЙДУТСЯ ТРИ СТРАНЫ", C.seg(t, c_kitay - 1.0, c_kitay - 0.5), H - 120, 30, C.WHITE)).convert("RGB"),
                    t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 31 · 1992 · война 1962 · Москве не до них ═════════════════════════
@scene("31")
def s31(t, dur):
    c_kniga = cue("31", "Книга Сидорова вышла", 0)
    c_zap = cue("31", "Запомните эту дату", 44)
    c_92 = cue("31", "В девяносто втором Китай и Индия", 65)
    c_tridcat = cue("31", "Она была тридцать лет назад", 120)
    c_moskve = cue("31", "А Москве не до них", 150)

    def a_book(tt, d):
        img = book_card(tt + 3, 1.0, 1.0)
        k = C.seg(tt, 0.2, 0.7)
        return C.over(img, word("1992", k, H * 0.80, 170, "head", C.WHITE, 0.04, x=W * 0.70, rise=40)).convert("RGB")

    def b_map(tt, d):
        img = tri_map(tt + 5, (1, 1, 1))
        kz = C.seg(tt, 0.0, 0.8)
        # граница Индия–Китай штрихуется красным
        zone = [(78.0, 35.5), (80.0, 32.5), (88.0, 28.5), (96.0, 29.5), (97.0, 27.0), (92.0, 26.5), (86.0, 27.8), (79.0, 31.0), (76.5, 34.5)]
        lays = [K.zone_layer(zone, kz, okno=TRI, color=C.RED, fill_a=80, outline=True, hatch=True),
                K.date_tag("1962", C.seg(tt, c_tridcat - c_92, c_tridcat - c_92 + 0.5), sub="война Индии и Китая")]
        km = C.seg(tt, c_moskve - c_92, c_moskve - c_92 + 0.8)
        if km > 0:
            lays.append(label("МОСКВЕ НЕ ДО НИХ", km, H - 150, 44, C.WHITE, track=0.3))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_book), (c_92, b_map)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 32 · Примаков · треугольник ═════════════════════════
@scene("32")
def s32(t, dur):
    c_dek = cue("32", "Декабрь девяносто восьмого", 0)
    c_prim = cue("32", "Премьер России Евгений Примаков", 27)
    c_vsluh = cue("32", "И впервые произносит вслух", 74)
    c_treug = cue("32", "нужен треугольник", 101)
    c_fant = cue("32", "Тогда это звучит как фантазия", 150)

    def a_prim(tt, d):
        img = C.kb(dark_bg(81, (12, 12, 15)), tt / max(d, 1), 0.03, 0.5, 0.5)
        pt = V.portret(os.path.relpath(F("yevgeny_primakov*.jpg"), C.ARCHIV), 520, 660, ["Евгений Примаков", "премьер-министр России", "Дели · декабрь 1998"], bw=True, cy_crop=0.15)
        k = C.seg(tt, 0.0, 0.7)
        lays = [V.portret_layer(pt, W * 0.28, H * 0.5, k, ang=-2.0, rise=50),
                K.date_tag("ДЕКАБРЬ 1998", C.seg(tt, 0.1, 0.5), px=56)]
        kt = C.seg(tt, c_vsluh - c_prim, c_vsluh - c_prim + 1.2)
        if kt > 0:
            lays.append(fx.typed("Нужен треугольник. Москва, Дели, Пекин.", kt, "serif", 56, C.WHITE, W * 0.50, H * 0.50, 0.0, True, t))
        return C.over(img, *lays).convert("RGB")

    def b_map(tt, d):
        img = tri_map(tt + 7, (1, 1, 1), k_line=C.seg(tt, 0.0, 1.6), dash=True)
        return C.over(img, label("ТРЕУГОЛЬНИК · 1998", C.seg(tt, 0.3, 0.8), H - 150, 44, C.WHITE, track=0.3),
                      label("ТОГДА ЭТО ЗВУЧИТ КАК ФАНТАЗИЯ", C.seg(tt, c_fant - c_treug, c_fant - c_treug + 0.5), H - 100, 30, C.WHITE)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_prim), (c_treug, b_map)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 33 · 1 сентября 2025 · трое рядом ═════════════════════════
@scene("33")
def s33(t, dur):
    c_perv = cue("33", "Первое сентября", 0)
    c_lidery = cue("33", "Лидеры России Китая и Индии", 45)
    c_smeyutsya = cue("33", "и смеются", 110)
    c_foto = cue("33", "Эту фотографию печатает", 122)

    def a_lines(tt, d):
        img = tri_map(tt + 9, (1, 1, 1), k_line=1.0, dash=False)
        kf = C.seg(tt, 0.8, 1.5)
        if kf > 0:
            ph = foto("putin_si_modi*.jpg")
            img2 = C.kb(ph, 0.0, 0.0, 0.5, 0.4)
            img = Image.blend(img, img2, kf)
        return C.over(img, K.date_tag("1 СЕНТЯБРЯ 2025", C.seg(tt, 0.9, 1.4), px=56, sub="Тяньцзинь")).convert("RGB")

    def b_photo(tt, d):
        img = photo_move("putin_si_modi*.jpg", tt, d, 0.14, 0.5, 0.40)
        return C.over(img, cap("Си Цзиньпин · Нарендра Моди · Владимир Путин", "саммит ШОС · Тяньцзинь · 1 сентября 2025", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def c_crop(tt, d):
        img = photo_move("putin_si_modi*.jpg", tt, d, 0.10, 0.55, 0.30, pan=-0.05)
        img = C.kb(img, 0.0, 0.0)
        lays = [cap("Тяньцзинь", "1 сентября 2025", None, 1.0), band(y=H - 150, h=120, k=C.seg(tt, c_foto - c_smeyutsya, c_foto - c_smeyutsya + 0.5)),
                label("ЭТУ ФОТОГРАФИЮ ПЕЧАТАЕТ ВЕСЬ МИР", C.seg(tt, c_foto - c_smeyutsya, c_foto - c_smeyutsya + 0.5), H - 150, 36, C.WHITE, track=0.3)]
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_lines), (c_lidery, b_photo), (c_smeyutsya, c_crop)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 34 · Огнян Стоянов ═════════════════════════
ST = "c_cf_1845.mp4"


@scene("34")
def s34(t, dur):
    c_ob = cue("34", "Об этой стране", 0)
    c_film = cue("34", "В фильме Первого канала", 38)
    img = V.vanga("st1", ST, t, src(ST, 1128.0), push=0.03, hand=1.5, k_grade=0.9, **CF)
    img = C.over(img, cap(*CAP_ST, k=C.seg(t, c_film, c_film + 0.6))).convert("RGB")
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 35 · Рейкьявик · рано ещё ═════════════════════════
@scene("35")
def s35(t, dur):
    c_okt = cue("35", "Октябрь восемьдесят шестого", 0)
    c_reyk = cue("35", "Рейкьявик", 28)
    c_reagan = cue("35", "Рейган и Горбачёв", 39)
    c_mir = cue("35", "Мир ждёт договора", 78)
    c_vanga = cue("35", "В этот день Ванга спрашивает", 112)
    c_rano = cue("35", "рано ещё", 188)

    def a_hofdi(tt, d):
        img = photo_move("hofdi*.jpg", tt, d, 0.14, 0.5, 0.5, pan=0.06)
        return C.over(img, cap("Дом Хёвди", "Рейкьявик", None, C.seg(tt, 0.2, 0.7)),
                      K.date_tag("ОКТЯБРЬ 1986", C.seg(tt, 0.1, 0.5), px=56)).convert("RGB")

    def b_reagan(tt, d):
        img = photo_move("reykjavik_1986*.jpg", tt, d, 0.10, 0.5, 0.35, k_bw=0.2)
        return C.over(img, cap("Михаил Горбачёв", "Рейкьявик · 11–12 октября 1986", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def c_vanga_(tt, d):
        img = V.vanga("st2", ST, tt, src(ST, 1159.0), push=0.03, hand=1.5, k_grade=0.9, **CF)
        img = C.over(img, cap("Ванга", "у дома в Петриче", "«Ванга. Человек и феномен» · Первый канал", C.seg(tt, 0.2, 0.7))).convert("RGB")
        return img

    def d_rano(tt, d):
        img = black()
        return C.over(img, word("РАНО ЕЩЁ", C.seg(tt, 0.0, 0.4), H * 0.56, 190, "head", C.WHITE, 0.1, rise=40)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_hofdi), (c_reagan, b_reagan), (c_vanga, c_vanga_), (c_rano, d_rano)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 36 · кончилась ничем · договор через год ═════════════════════════
@scene("36")
def s36(t, dur):
    c_vstr = cue("36", "Встреча в Рейкьявике", 0)
    c_dog = cue("36", "Договор подписали", 38)

    def a_nothing(tt, d):
        img = photo_move("reykjavik_1986*.jpg", tt, d, 0.08, 0.5, 0.35, k_bw=1.0, dark=0.3)
        return C.over(img, label("КОНЧИЛАСЬ НИЧЕМ", C.seg(tt, 0.3, 0.8), H - 150, 44, C.WHITE, track=0.3)).convert("RGB")

    def b_inf(tt, d):
        img = photo_move("rsmd_1987*.jpg", tt, d, 0.12, 0.5, 0.4, pan=0.05)
        return C.over(img, K.date_tag("8 ДЕКАБРЯ 1987", C.seg(tt, 0.0, 0.5), px=56),
                      cap("Вашингтон", "подписание договора о ракетах средней и меньшей дальности", None, C.seg(tt, 0.3, 0.8))).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_nothing), (c_dog, b_inf)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 37 · вопрос, от которого он растерялся ═════════════════════════
@scene("37")
def s37(t, dur):
    c_potom = cue("37", "А потом она задала вопрос", 0)
    img = V.vanga("st3", ST, t, src(ST, 1215.0), push=0.03, hand=1.5, k_grade=0.9, **CF)
    if t < c_potom:
        img = C.fade(img, 0.75)
    return C.finish(C.over(img, cap(*CAP_ST, k=C.seg(t, 0.2, 0.7))).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 38 · СТОЯНОВ, 20:05–20:46 своим голосом ═════════════════════════
@scene("38")
def s38(t, dur):
    # 20:05 (1205 с) → 20:24 «Вы почему начали делить Россию?» ; затем 20:37–20:46 «Придёт время…»
    img = V.vanga("st4", ST, t, src(ST, 1205.0), push=0.02, hand=1.2, k_grade=0.9, **CF)
    lays = [cap(*CAP_ST, k=C.seg(t, 0.3, 0.9)), V.golos_okno("38", t, C.seg(t, 0.2, 0.8), y=H - 240)]
    k1 = C.seg(t, 13.0, 13.6)
    if k1 > 0:
        lays.append(label("РОССИЮ ДЕЛИТЬ УЖЕ НАЧАЛИ?", k1, H - 160, 44, C.WHITE, track=0.3))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.3, grain_k=0.03, vig=0.25)


# ═════════════════════════ 39 · Россия поднимется ═════════════════════════
@scene("39")
def s39(t, dur):
    c_ros = cue("39", "Россию делить уже начали", 0)
    c_tak = cue("39", "Так она спросила", 27)
    c_pridet = cue("39", "Придёт время", 61)
    c_siln = cue("39", "И станет сильнее", 101)

    def a_q(tt, d):
        img = black()
        return C.over(img, word("РОССИЮ ДЕЛИТЬ УЖЕ НАЧАЛИ?", C.seg(tt, 0.0, 0.6), H * 0.50, 110, "head", C.WHITE, 0.06, rise=40, maxw=W - 2 * SAFE_X),
                      label("ТАК ОНА СПРОСИЛА", C.seg(tt, c_tak - c_ros, c_tak - c_ros + 0.5), H * 0.62, 34)).convert("RGB")

    def b_rus(tt, d):
        img = map_base(EURASIA, "Russia", tt / max(d, 1), 0.05, 0.5, 0.45, bright=1.4)
        kg = C.seg(tt, 0.0, 1.5)
        hot = map_base(EURASIA, "Russia", tt / max(d, 1), 0.05, 0.5, 0.45, bright=2.8)
        img = Image.blend(img, hot, 0.7 * kg)
        return C.over(img, word("РОССИЯ ПОДНИМЕТСЯ", C.seg(tt, 0.2, 0.7), H * 0.56, 130, "head", C.WHITE, 0.08, rise=40),
                      label("СИЛЬНЕЕ, ЧЕМ БЫЛ СОВЕТСКИЙ СОЮЗ", C.seg(tt, c_siln - c_pridet, c_siln - c_pridet + 0.5), H * 0.56 + 100, 34, C.WHITE)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_q), (c_pridet, b_rus)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 40 · газета «Дума» ═════════════════════════
@scene("40")
def s40(t, dur):
    c_gaz = cue("40", "Болгарская газета", 0)
    c_ros = cue("40", "Россия праматерь", 50)
    c_te = cue("40", "Те кто от неё отвернулся", 90)
    c_nov = cue("40", "В новом обличье", 130)

    def a_card(tt, d):
        img = C.kb(dark_bg(91, (14, 14, 17)), tt / max(d, 1), 0.03, 0.5, 0.5)
        k = C.seg(tt, 0.1, 0.9)
        kk = C.out_cubic(k)
        card = V.page_card("duma")
        lay = V.card_layer(card, W * 0.5 - (1 - kk) * W * 0.5, H * 0.5, scale=0.9 + 0.08 * kk, tilt=0.4 * (1 - kk), rot=1.5, a=min(1.0, k * 2))
        return C.over(img, lay, V.outlet_tag("duma", C.seg(tt, 0.8, 1.2))).convert("RGB")

    def b_lines(tt, d):
        img = C.kb(dark_bg(91, (14, 14, 17)), (tt + 3) / 10.0, 0.03, 0.5, 0.5)
        card = V.page_card("duma")
        lay = V.card_layer(card, W * 0.5, H * 0.33, scale=0.78, rot=0.0, a=1.0)
        img = C.over(img, lay).convert("RGB")
        ks = [C.seg(tt, 0.0, 0.5), C.seg(tt, c_te - c_ros, c_te - c_ros + 0.5), C.seg(tt, c_nov - c_ros, c_nov - c_ros + 0.5)]
        lays = V.quote_lines(["Россия — праматерь всех славянских держав.", "Те, кто от неё отвернулся, вернутся.", "В новом обличье."],
                             ks, y0=H * 0.66, px=58, lead=1.4, src="газета «Дума» · 12 августа 1996 · цитата по «АиФ», 2010", src_k=C.seg(tt, c_nov - c_ros + 0.8, c_nov - c_ros + 1.3))
        return C.over(img, V.outlet_tag("duma", 1.0), *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_card), (c_ros - 0.3, b_lines)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 41 · господарь мира ═════════════════════════
@scene("41")
def s41(t, dur):
    c_a = cue("41", "А Сидорову она сказала", 0)
    c_net = cue("41", "Нет силы которая остановит", 36)
    c_smetet = cue("41", "Она всё сметёт", 74)
    c_gosp = cue("41", "И станет господарем мира", 106)
    c_ponyal = cue("41", "Сидоров понял это слово так", 135)
    ks = [C.seg(t, c_net, c_net + 0.6), C.seg(t, c_smetet, c_smetet + 0.6), C.seg(t, c_gosp, c_gosp + 0.6)]
    img = page(SIDOROV_25b, ks, src_k=C.seg(t, c_gosp + 0.8, c_gosp + 1.3))
    kp = C.seg(t, c_ponyal, c_ponyal + 1.2)
    if kp > 0:
        img = C.over(img, fx.typed("господарь — власть духа, а не оружия", kp, "serif", 44, C.GREY_L, SAFE_X + 40, H * 0.74, 0.0, True, t)).convert("RGB")
    if t < c_a + 1.5:
        img = Image.blend(img, V.vanga("fe3650", "f_fe_3630.mp4", t, src("f_fe_3630.mp4", 2212.0), push=0.0, hand=0.0, k_grade=0.8, zoom=1.0),
                          1 - C.seg(t, c_a + 0.6, c_a + 1.5)) if t < c_a + 1.5 else img
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 42 · в той же главе — имя ═════════════════════════
@scene("42")
def s42(t, dur):
    c_i = cue("42", "И в той же главе", 0)
    c_imya = cue("42", "В ней есть имя", 140)
    ks = [1.0, 1.0, 1.0]
    img = page(SIDOROV_25b + ["", "Всё растает, как лёд…"], ks + [0.0, C.seg(t, c_i + 0.5, c_i + 1.0)], src_k=1.0)
    # курсор-черта ползёт к следующей строке, строка размыта
    k = C.seg(t, c_i + 0.8, c_imya)
    y = H * 0.34 + 4 * 66 * 1.5 + 70
    lay = red_line(k, SAFE_X + 40, SAFE_X + 40 + 700 * k, y, 5)
    img = C.over(img, lay).convert("RGB")
    kd = C.seg(t, c_imya, c_imya + 1.2)
    if kd > 0:
        img = C.fade(img, 1 - 0.85 * kd)
        img = C.over(img, label("В НЕЙ ЕСТЬ ИМЯ", kd, H * 0.90, 44, C.WHITE, track=0.4)).convert("RGB")
    return C.finish(img, t, dur, fi=0.0, fo=0.6, grain_k=0.03, vig=0.3)
