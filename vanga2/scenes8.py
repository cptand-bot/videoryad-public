#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ванга 2 — блок 8 «КТО ЭТО СЛЫШАЛ» (сцены 113–124) и блок 9 «ФИНАЛ» (125–132). Сквозной приём D: две стопки."""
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
from scenes import (cue, src, F, foto, bw, okno, photo_move, cap, digits, sum_line, band, CF, CF_FACE, CAP_CF, CAP_FE, map_base, perevod)
from scenes2 import page, shkala
from scenes3 import katushki

SCENES = {}


def scene(sid):
    def deco(fn):
        SCENES[sid] = fn
        return fn
    return deco


# ── штамп (как в первом фильме, красный, под углом)
def shtamp(text, k, cx, cy, angle=-8.0, color=C.RED, px=72):
    if k <= 0:
        return None
    kk = C.out_back(C.clamp(k), 1.8)
    s = 2
    f = C.font("head", px * s)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = C.text_w(d0, text, f, 0.1) / s
    w, h = int(tw + 60), int(px * 1.5)
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([4 * s, 4 * s, (w - 4) * s, (h - 4) * s], outline=color + (255,), width=6 * s)
    C.tracked(d, (w / 2) * s, (h * 0.72) * s, text, f, color + (255,), 0.1, "ms")
    im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    sc = 1.6 - 0.6 * kk
    im = im.resize((int(im.size[0] * sc / s), int(im.size[1] * sc / s)), Image.LANCZOS)
    lay = C.layer()
    lay.alpha_composite(C.alpha(im, min(1.0, k * 2)).resize((im.size[0] * SS, im.size[1] * SS)) if SS != 1 else C.alpha(im, min(1.0, k * 2)),
                        (int(cx * SS - im.size[0] * SS / 2), int(cy * SS - im.size[1] * SS / 2)))
    return C.done(lay)


THUMBS = {"Шесть лет и Горбачёв": "gorbachev_1985*.jpg", "Сердце Ельцина": "Yeltsin_1996_portrait*.jpg", "Украина": "zelensky*.jpg",
          "Ганди · Ливан · Никарагуа": "indira_gandhi*.jpg", "Прага": "10_Soviet_Invasion*.jpg", "Чёрный президент": "obama_prisyaga*.jpg",
          "«Курск»": "kursk_podlodka*.jpg", "Курская область": "kremlin_night*.jpg", "Мировая война 2010": None, "Пустая Европа к 2016": "evropa_pustye_ulicy*.jpg",
          "Чечня кончится с Ельциным": "yeltsin_1996_april*.jpg", "Сирия": "damask_portret*.jpg", "Китай · Индия · Москва": "putin_si_modi*.jpg",
          "Слава Владимира": "putin_inaugur*.jpg", "2039": None}
_kart = {}


def kartochka(title, sub, w=700, h=190):
    """карточка стопки: миниатюра слева (реальное фото), заголовок и подпись"""
    key = (title, sub, w, h)
    if key in _kart:
        return _kart[key]
    im = Image.new("RGB", (w * 2, h * 2), (236, 232, 222))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w * 2 - 1, h * 2 - 1], outline=(120, 116, 110), width=3)
    x0 = 28 * 2
    pat = THUMBS.get(title)
    if pat:
        p = F(pat)
        if os.path.exists(p):
            th = C.kb(Image.open(p).convert("RGB"), 0.0, 0.0, 0.5, 0.3, size=(h * 2 - 28, h * 2 - 28))
            im.paste(th, (14, 14))
            x0 = h * 2 + 20
    d.text((x0, 30 * 2), title, font=C.font("sans_b", 42 * 2), fill=(24, 24, 28))
    d.text((x0, 100 * 2), sub, font=C.font("serif", 30 * 2), fill=(70, 70, 74))
    _kart[key] = im.resize((w, h), Image.LANCZOS)
    return _kart[key]


def stack_frame(tt, left, right, k_left_stamp=1.0, k_right_stamp=0.0, k_items_l=0, k_items_r=0, fourth=0.0, big_stamp=None):
    """две стопки с карточками: left/right — списки (title, sub); k_items — сколько карточек уже легло (дробное — летит)"""
    img = C.kb(dark_bg(401, (10, 10, 12)), tt / 12.0, 0.02, 0.5, 0.5)
    lays = []
    for side, items, k_items, k_stamp, txt in ((-1, left, k_items_l, k_left_stamp, "РАССКАЗАНО ПОСЛЕ"), (1, right, k_items_r, k_right_stamp, "НАПЕЧАТАНО ДО")):
        cx = W / 2 + side * 440
        base_y = H * 0.70
        lays.append(C.text_layer([txt], "head", 40, C.WHITE, cx, H * 0.16, "ms", 0.2, a=1.0))
        n_full = int(k_items)
        frac = k_items - n_full
        for i in range(min(len(items), n_full + (1 if frac > 0 else 0))):
            k = 1.0 if i < n_full else C.out_cubic(frac)
            title, sub = items[i]
            card = kartochka(title, sub)
            y = base_y - i * 26 - (1 - k) * 420
            lays.append(V.card_layer(card, cx + side * (1 - k) * 300, y, scale=1.0, rot=side * (1.5 - i * 0.4), a=min(1.0, k * 2)))
        if k_stamp > 0:
            lays.append(shtamp(txt, k_stamp, cx, H * 0.30, angle=-7 if side < 0 else 6))
    if fourth > 0:
        card = kartochka("2039", "четвёртая строка · не проверена")
        lays.append(V.card_layer(card, W / 2 + 440 + 260 * (1 - fourth), H * 0.70 - 3 * 22 - 20, scale=1.0, rot=4.0, a=min(1.0, fourth * 2)))
        glow = C.layer()
        ImageDraw.Draw(glow).rectangle([(W / 2 + 160) * SS, (H * 0.56) * SS, (W / 2 + 720) * SS, (H * 0.74) * SS], fill=(255, 255, 255, int(40 * fourth * (0.5 + 0.5 * math.sin(tt * 3)))))
        lays.append(C.done(glow).filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(40)))
    return C.over(img, *lays).convert("RGB")


LEFT = [("Шесть лет и Горбачёв", "событие 1985 · книга 1992"), ("Сердце Ельцина", "событие 1996 · рассказ 2008"), ("Украина", "рассказы с 2019 года"),
        ("Ганди · Ливан · Никарагуа", "кто и когда записал — не нашли"), ("Прага", "голос настоящий · записан спустя годы"),
        ("Чёрный президент", "форум 2004 · без имени Ванги"), ("«Курск»", "не предсказывала · Первый канал"), ("Курская область", "бои 2024 · печать 2025"),
        ("Мировая война 2010", "мимо"), ("Пустая Европа к 2016", "мимо"), ("Чечня кончится с Ельциным", "мимо · «Дума», 1996")]
RIGHT = [("Сирия", "в печати с 2013 · пала в 2024"), ("Китай · Индия · Москва", "книга 1992 · треугольник 1998 · трое рядом 2025"),
         ("Слава Владимира", "книга 1992 · Кремль с 2000 · фамилии нет")]


# ═════════════════════════ 113 · титр СЧЁТ · полка · ни строчки ═════════════════════════
def polka(tt, ks):
    img = C.kb(dark_bg(411, (14, 13, 12)), tt / 12.0, 0.02, 0.5, 0.5)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    y = H * 0.62
    d.rectangle([(SAFE_X + 40) * SS, y * SS, (W - SAFE_X - 40) * SS, (y + 14) * SS], fill=(90, 70, 50, 255))
    names = ["ПЛЁНКА", "КНИГА", "ГАЗЕТА", "ПЕРЕСКАЗ"]
    for i, (nm, k) in enumerate(zip(names, ks)):
        if k <= 0:
            continue
        cx = W * (0.2 + 0.2 * i)
        a = int(255 * C.clamp(k))
        col = (210, 205, 195, a)
        if i == 0:
            d.rounded_rectangle([(cx - 90) * SS, (y - 110) * SS, (cx + 90) * SS, (y - 10) * SS], radius=10 * SS, fill=(40, 40, 44, a), outline=col, width=3 * SS)
            for dx in (-40, 40):
                d.ellipse([(cx + dx - 22) * SS, (y - 82) * SS, (cx + dx + 22) * SS, (y - 38) * SS], outline=col, width=3 * SS)
        elif i == 1:
            d.rectangle([(cx - 50) * SS, (y - 170) * SS, (cx + 50) * SS, (y - 10) * SS], fill=(120, 40, 36, a), outline=col, width=3 * SS)
        elif i == 2:
            d.rectangle([(cx - 110) * SS, (y - 140) * SS, (cx + 110) * SS, (y - 10) * SS], fill=(230, 226, 214, a))
            for j in range(5):
                d.rectangle([(cx - 90) * SS, (y - 118 + j * 20) * SS, (cx + 90 - (30 if j == 4 else 0)) * SS, (y - 112 + j * 20) * SS], fill=(90, 90, 94, a))
        else:
            d.ellipse([(cx - 100) * SS, (y - 150) * SS, (cx + 100) * SS, (y - 30) * SS], outline=col, width=3 * SS)
            d.polygon([((cx - 20) * SS, (y - 40) * SS), ((cx + 20) * SS, (y - 40) * SS), ((cx - 10) * SS, (y - 10) * SS)], fill=col)
            d.text((cx * SS, (y - 90) * SS), "…", font=C.font("head", 60 * SS), fill=col, anchor="mm")
        lays_txt = C.text_layer([nm], "head_l", 28, C.GREY_L, cx, y + 60, "ms", 0.3, a=k)
        lay.alpha_composite(lays_txt)
    return C.over(img, C.done(lay)).convert("RGB")


@scene("113")
def s113(t, dur):
    c_ona = cue("113", "Она не написала ни строчки", 0)
    c_fond = cue("113", "Фонд её имени говорит прямо", 28)
    c_zap = cue("113", "записей её приёмов не существует", 58)
    c_vse = cue("113", "Всё что мы знаем", 92)

    def a_title(tt, d):
        return C.act_title("8", "Счёт", tt, 1.5)

    def b_polka(tt, d):
        ks = [C.seg(tt, 0.0 + i * 0.25, 0.4 + i * 0.25) for i in range(4)]
        return polka(tt, ks)

    def c_vanga(tt, d):
        img = V.vanga("cf1510", "c_cf_1505.mp4", tt, src("c_cf_1505.mp4", 912.0), push=0.03, hand=1.2, k_grade=0.9, **dict(CF, zoom=1.62, cy=0.20))   # вшитая подпись источника — срезаем
        kz = C.seg(tt, c_zap - c_fond, c_zap - c_fond + 0.6)
        if kz > 0:
            img = C.fade(img, 1 - 0.4 * kz)
        lays = [cap(*CAP_CF, k=C.seg(tt, 0.2, 0.7)), label("ФОНД «ВАНГА»", C.seg(tt, 0.2, 0.7), H - 150, 36, C.WHITE, track=0.4)]
        lays += V.quote_lines(["Записей её приёмов не существует."], [kz], y0=H * 0.42, px=72, lead=1.5)
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_title), (1.5, b_polka), (c_fond, c_vanga)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 114 · две стопки — контуры ═════════════════════════
@scene("114")
def s114(t, dur):
    c_p = cue("114", "Поэтому делим на две стопки", 0)
    img = stack_frame(t, LEFT, RIGHT, k_left_stamp=0.0, k_right_stamp=0.0)
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 115 · первая стопка ═════════════════════════
@scene("115")
def s115(t, dur):
    c_perv = cue("115", "Первая Рассказано после", 0)
    c_gorb = cue("115", "Шесть лет и Горбачёв", 38)
    c_serd = cue("115", "Сердце Ельцина", 120)
    c_ukr = cue("115", "Украина с девятнадцатого", 172)
    c_gandi = cue("115", "Индира Ганди Ливан Никарагуа", 205)
    c_praga = cue("115", "Прага её голос настоящий", 268)
    cues_ = [c_gorb, c_serd, c_ukr, c_gandi, c_praga]
    n = 0.0
    for cc in cues_:
        n += C.seg(t, cc, cc + 0.7)
    img = stack_frame(t, LEFT, RIGHT, k_left_stamp=C.seg(t, 0.2, 0.9), k_items_l=n)
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 116 · форум 2004 ═════════════════════════
@scene("116")
def s116(t, dur):
    c_chern = cue("116", "Чёрный президент", 0)
    c_forum = cue("116", "На одном русском форуме", 18)
    c_sporyat = cue("116", "уже спорят", 68)
    c_za4 = cue("116", "За четыре года до Обамы", 123)
    c_tolko = cue("116", "Только имени Ванги там нет", 148)
    c_prikl = cue("116", "Оно приклеилось потом", 177)

    def a_card(tt, d):
        img = C.kb(dark_bg(421, (14, 14, 17)), tt / max(d, 1), 0.03, 0.5, 0.5)
        k = C.seg(tt, 0.1, 0.9)
        kk = C.out_cubic(k)
        card = V.page_card("forum")
        lay = V.card_layer(card, W * 0.5, H * 0.46 - (1 - kk) * 80, scale=0.9 + 0.1 * kk, rot=-1.0, a=min(1.0, k * 2))
        lays = [lay, V.outlet_tag("forum", C.seg(tt, 0.8, 1.2)),
                label("11 НОЯБРЯ 2004 · ЗА ЧЕТЫРЕ ГОДА ДО ОБАМЫ", C.seg(tt, c_za4 - c_forum, c_za4 - c_forum + 0.5), H - 120, 32, C.WHITE)]
        return C.over(img, *lays).convert("RGB")

    def b_search(tt, d):
        img = C.kb(dark_bg(421, (14, 14, 17)), (tt + 5) / 12.0, 0.03, 0.5, 0.5)
        card = V.page_card("forum")
        lay = V.card_layer(card, W * 0.5, H * 0.40, scale=0.8, rot=0.0, a=0.6)
        img = C.over(img, lay).convert("RGB")
        kq = C.seg(tt, 0.0, 1.0)
        lays = []
        lay2 = C.layer()
        d = ImageDraw.Draw(lay2)
        bx, by = W * 0.5 - 360, H * 0.78
        d.rounded_rectangle([bx * SS, (by - 44) * SS, (bx + 720) * SS, (by + 44) * SS], radius=12 * SS, fill=(24, 24, 28, 255), outline=C.GREY_L + (255,), width=3 * SS)
        lays.append(C.done(lay2))
        lays.append(fx.typed("Ванга", kq, "head_r", 46, C.WHITE, bx + 30, by + 16, 0.02, True, t))
        kr = C.seg(tt, c_prikl - c_tolko - 0.6, c_prikl - c_tolko)
        lays.append(C.text_layer(["0 СОВПАДЕНИЙ"], "head", 40, C.RED, bx + 690, by + 14, "rs", 0.1, a=kr))
        lays.append(label("ИМЕНИ ВАНГИ ТАМ НЕТ", C.seg(tt, c_prikl - c_tolko, c_prikl - c_tolko + 0.5), H - 100, 40, C.WHITE, track=0.3))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_card), (c_tolko, b_search)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 117 · «Курск» · не предсказывала ═════════════════════════
@scene("117")
def s117(t, dur):
    c_kursk = cue("117", "Подводная лодка Курск", 0)
    c_film = cue("117", "Фильм Первого канала", 24)
    c_ne = cue("117", "этого она не предсказывала", 72)
    img = C.kb(dark_bg(431, (12, 12, 15)), t / max(dur, 1), 0.03, 0.5, 0.5)
    pt = V.portret(os.path.relpath(F("kursk_podlodka*.jpg"), C.ARCHIV), 420, 560, ["К-141 «Курск»", "1994 · ВМС США"], bw=True, cy_crop=0.3)
    lays = [V.portret_layer(pt, W * 0.32, H * 0.5, C.seg(t, 0.0, 0.7), ang=-2.0, rise=50),
            label("«ВАНГА. МИР ВИДИМЫЙ И НЕВИДИМЫЙ» · ПЕРВЫЙ КАНАЛ, 2011", C.seg(t, c_film, c_film + 0.5), H * 0.40, 30, C.GREY_L, x=W * 0.68),
            shtamp("НЕ ПРЕДСКАЗЫВАЛА", C.seg(t, c_ne, c_ne + 0.5), W * 0.68, H * 0.52, angle=-6)]
    lays.append(stack_frame(t, LEFT, RIGHT, 1.0, 0.0, 6, 0) if False else None)
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 118 · Курская область → стопка ═════════════════════════
@scene("118")
def s118(t, dur):
    c_k = cue("118", "Курская область", 0)
    c_god = cue("118", "через год после боёв", 38)
    img = stack_frame(t, LEFT, RIGHT, 1.0, 0.0, 6 + C.seg(t, 0.0, 0.7) + C.seg(t, c_god, c_god + 0.7), 0)
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 119 · и мимо ═════════════════════════
@scene("119")
def s119(t, dur):
    c_mimo = cue("119", "И мимо", 0)
    c_2010 = cue("119", "Мировая война в две тысячи десятом", 8)
    c_2016 = cue("119", "Пустая Европа к шестнадцатому", 46)
    c_ne = cue("119", "Не случилось", 78)
    c_chech = cue("119", "Война в Чечне кончится", 92)
    c_perv = cue("119", "Первую войну остановили", 170)
    c_vtor = cue("119", "Вторая началась при нём", 207)
    n = 8 + C.seg(t, c_2010, c_2010 + 0.7) + C.seg(t, c_2016, c_2016 + 0.7) + C.seg(t, c_chech, c_chech + 0.7)
    img = stack_frame(t, LEFT, RIGHT, 1.0, 0.0, n, 0)
    lays = [shtamp("МИМО", C.seg(t, c_ne, c_ne + 0.5), W / 2 - 440, H * 0.52, angle=-12, px=96),
            label("ПЕРВУЮ ОСТАНОВИЛИ ПРИ НЁМ · ВТОРАЯ ПЕРЕЖИЛА ЕГО УХОД", C.seg(t, c_perv, c_perv + 0.6), H - 100, 30, C.WHITE)]
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 120 · вторая стопка · тонкая ═════════════════════════
@scene("120")
def s120(t, dur):
    c_vt = cue("120", "Вторая стопка", 0)
    c_tonk = cue("120", "Она тонкая", 40)
    img = stack_frame(t, LEFT, RIGHT, 1.0, C.seg(t, 0.2, 0.9), 11, 0)
    return C.finish(C.over(img, label("ОНА ТОНКАЯ", C.seg(t, c_tonk, c_tonk + 0.5), H - 100, 40, C.WHITE, x=W / 2 + 440, track=0.4)).convert("RGB"),
                    t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 121–123 · три карточки справа ═════════════════════════
def right_card_scene(sid, idx, thumb_pat, dates):
    def fn(t, dur):
        c0 = cue(sid, dates[0][0], 0)
        n = 11
        img = stack_frame(t, LEFT, RIGHT, 1.0, 1.0, n, idx + C.seg(t, 0.0, 0.7))
        lays = []
        if thumb_pat:
            pt = V.portret(os.path.relpath(F(thumb_pat), C.ARCHIV), 300, 220, [dates[0][1]], bw=False, cy_crop=0.3) if not thumb_pat.startswith("shot_") else None
            if pt is not None:
                lays.append(V.portret_layer(pt, W * 0.5, H * 0.46, C.seg(t, 0.3, 0.9), ang=2.0, rise=40))
        for i, (phrase, txt) in enumerate(dates[1:]):
            k = cue(sid, phrase, 0)
            lays.append(label(txt, C.seg(t, k, k + 0.5), H * 0.86 + 0 * i, 36, C.WHITE, x=W / 2 + 440 if i % 2 else W / 2 - 440, track=0.3) if False else None)
        kk = [C.seg(t, cue(sid, p, 0), cue(sid, p, 0) + 0.5) for p, _ in dates[1:]]
        shk_items = [txt for _, txt in dates[1:]]
        if shk_items:
            lays.append(shkala(shk_items, max(kk) if kk else 1.0, y=H * 0.90, x0=SAFE_X + 200, x1=W - SAFE_X - 200, px=40))
        return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)
    return fn


SCENES["121"] = right_card_scene("121", 0, None, [("Сирия", "Сирия"), ("В печати с тринадцатого", "2013 · НАПЕЧАТАНО"), ("Пала в двадцать четвёртом", "2024 · ПАЛА")])
SCENES["122"] = right_card_scene("122", 1, "putin_si_modi*.jpg", [("Китай Индия и Москва", "Тяньцзинь · 2025"), ("В книге с девяносто второго", "1992 · КНИГА"), ("Треугольник предложен", "1998 · ТРЕУГОЛЬНИК"), ("Трое рядом", "2025 · ТРОЕ РЯДОМ")])
SCENES["123"] = right_card_scene("123", 2, None, [("Слава Владимира", "Слава Владимира"), ("В книге с девяносто второго", "1992 · КНИГА"), ("В Кремле с двухтысячного", "2000 · КРЕМЛЬ"), ("Имя есть Фамилии нет", "ВЛАДИМИР ______")])


# ═════════════════════════ 124 · три строки · четвёртая не проверена ═════════════════════════
@scene("124")
def s124(t, dur):
    c_tri = cue("124", "Три строки", 0)
    c_no = cue("124", "Но в той же книге", 20)
    c_chetv = cue("124", "стоит четвёртая", 60)
    c_ne = cue("124", "И она ещё не проверена", 80)
    img = stack_frame(t, LEFT, RIGHT, 1.0, 1.0, 11, 3, fourth=C.seg(t, c_chetv, c_chetv + 1.0))
    lays = [label("ТРИ СТРОКИ · НЕМНОГО", C.seg(t, c_tri, c_tri + 0.5), H - 100, 40, C.WHITE, track=0.4),
            label("ЧЕТВЁРТАЯ ЕЩЁ НЕ ПРОВЕРЕНА", C.seg(t, c_ne, c_ne + 0.5), H - 100, 40, C.WHITE, track=0.4)]
    if C.seg(t, c_ne, c_ne + 0.5) > 0:
        lays[0] = None
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.6, grain_k=0.03, vig=0.25)


# ═════════════════════════ 125 · финал: 1979 · два срока ═════════════════════════
@scene("125")
def s125(t, dur):
    c_leto = cue("125", "Лето семьдесят девятого", 0)
    c_dva = cue("125", "Два срока", 24)

    def a_1979(tt, d):
        return digits("1979", C.seg(tt, 0.1, 0.9), t, glow=0.5)

    def b_face(tt, d):
        img = V.vanga("cf_fin1", "c_cf_0145.mp4", tt, src("c_cf_0145.mp4", 116.0), push=0.03, hand=1.2, k_grade=0.9, **CF_FACE)
        kd = C.seg(tt, c_dva - c_leto, c_dva - c_leto + 0.4)
        if kd > 0:
            img = C.fade(img, 1 - 0.45 * kd)
        return C.over(img, cap(*CAP_CF, k=C.seg(tt, 0.3, 0.8)), word("6", kd, H * 0.62, 300, "head", C.WHITE, 0.0, x=W * 0.36, rise=50),
                      word("60", kd, H * 0.62, 300, "head", C.WHITE, 0.0, x=W * 0.64, rise=50)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_1979), (c_leto, b_face)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 126 · 1979 + 6 = 1985 гаснет ═════════════════════════
@scene("126")
def s126(t, dur):
    c_shest = cue("126", "Шесть лет прошли", 0)
    img = black()
    k = C.seg(t, 0.1, 1.0)
    a = 1 - C.seg(t, c_shest + 0.6, c_shest + 1.6)
    lay = sum_line("1979 + 6 = 1985", k, H * 0.5, 170)
    if lay is not None:
        img = C.over(img, C.alpha(lay, a)).convert("RGB")
    return C.finish(C.over(img, label("ШЕСТЬ ЛЕТ ПРОШЛИ", C.seg(t, c_shest, c_shest + 0.5) * a, H * 0.5 + 220, 32)).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.04, vig=0.0)


# ═════════════════════════ 127 · 1979 + 60 = 2039 горят ═════════════════════════
@scene("127")
def s127(t, dur):
    c_60 = cue("127", "Шестьдесят идут", 0)
    k = C.seg(t, 0.1, 1.0)
    img = C.over(black(), sum_line("1979 + 60 = 2039", k, H * 0.5, 170)).convert("RGB")
    kg = C.seg(t, c_60, c_60 + 0.8)
    if kg > 0:
        img = Image.blend(img, digits("2039", 1.0, t, a=1.0, glow=1.0), kg)
    return C.finish(C.over(img, label("ШЕСТЬДЕСЯТ ИДУТ", C.seg(t, c_60, c_60 + 0.5), H * 0.5 + 300, 32)).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.04, vig=0.0)


# ═════════════════════════ 128 · вернётся старая Россия · трижды ═════════════════════════
@scene("128")
def s128(t, dur):
    c_vern = cue("128", "Вернётся старая Россия", 0)
    c_sid = cue("128", "Сидоров пишет", 24)
    c_tri = cue("128", "И трижды слышал одно и то же число", 68)

    def a_tick(tt, d):
        return digits("2039", 1.0, t, a=1 - 0.6 * C.seg(tt, 0.0, 2.0), glow=0.4)

    def b_pole(tt, d):
        img = photo_move("zima_russia2*.jpg", tt, d, 0.10, 0.5, 0.5, pan=0.08)
        lays = [band(k=C.seg(tt, 0.0, 0.3)), word("ВЕРНЁТСЯ СТАРАЯ РОССИЯ", C.seg(tt, 0.0, 0.5), H * 0.56, 100, "head", C.WHITE, 0.08, rise=40, maxw=W - 2 * SAFE_X)]
        kt = C.seg(tt, c_tri - c_vern, c_tri - c_vern + 1.0)
        if kt > 0:
            lay = C.layer()
            dd = ImageDraw.Draw(lay)
            for i in range(3):
                ki = C.seg(kt, i / 3, i / 3 + 0.3)
                if ki > 0:
                    x = (W * 0.44 + i * 70) * SS
                    dd.rectangle([x, (H * 0.76) * SS, x + 12 * SS, (H * 0.76 + 120 * ki) * SS], fill=C.WHITE + (255,))
            lays.append(C.done(lay))
        lays.append(label("ПО КНИГЕ СИДОРОВА", C.seg(tt, c_sid - c_vern, c_sid - c_vern + 0.5), H - 120, 30, C.WHITE))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_tick), (c_vern, b_pole)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 129 · что это будет? имя на карте · вера · граница ═════════════════════════
@scene("129")
def s129(t, dur):
    c_chto = cue("129", "Что это будет", 0)
    c_imya = cue("129", "Имя на карте", 14)
    c_vera = cue("129", "Вера", 27)
    c_gran = cue("129", "Граница", 33)
    c_ne = cue("129", "Она не объяснила", 42)
    c_molch = cue("129", "Говорила и замолкала", 100)
    EUR = K.Okno(lon=(14.0, 92.0), lat=(34.0, 68.0))

    def a_q(tt, d):
        img = black()
        return C.over(img, word("ЧТО ЭТО БУДЕТ?", C.seg(tt, 0.0, 0.5), H * 0.52, 150, "head", C.WHITE, 0.08, rise=40)).convert("RGB")

    def b_map(tt, d):
        img = map_base(EUR, "Russia", tt, 0.05, 0.5, 0.45, bright=1.6)
        return C.over(img, band(k=1.0), word("ИМЯ НА КАРТЕ?", 1.0, H * 0.56, 110, "head", C.WHITE, 0.08, rise=0)).convert("RGB")

    def c_ver(tt, d):
        img = photo_move("Rupite_Church*.jpg", tt, d, 0.14, 0.5, 0.4)
        return C.over(img, band(k=1.0), word("ВЕРА?", 1.0, H * 0.56, 110, "head", C.WHITE, 0.08, rise=0)).convert("RGB")

    def d_gran(tt, d):
        img = map_base(EUR, "Russia", tt + 3, 0.05, 0.5, 0.45, bright=1.6)
        lay = K.line_layer([(28.0, 69.0), (30.0, 60.0), (27.0, 56.0), (31.0, 52.0), (40.0, 50.0), (47.0, 42.0)], C.seg(tt, 0.0, 1.5), okno=EUR, color=C.RED, width=6, dash=(18, 12), glow=True, head=False)
        return C.over(img, lay, band(k=1.0), word("ГРАНИЦА?", 1.0, H * 0.56, 110, "head", C.WHITE, 0.08, rise=0)).convert("RGB")

    def e_vanga(tt, d):
        fr = V.vanga("fe4955", "f_fe_4955.mp4", tt, src("f_fe_4955.mp4", 2998.0), push=0.0, hand=0.0, k_grade=0.8, zoom=1.0)
        img = okno(fr, tt, 0.78, push=0.03)
        return C.over(img, cap(*CAP_FE, k=C.seg(tt, 0.3, 0.8)), label("ГОВОРИЛА И ЗАМОЛКАЛА", C.seg(tt, c_molch - c_ne, c_molch - c_ne + 0.5), H - 150, 44, C.WHITE, track=0.4)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_q), (c_imya, b_map), (c_vera, c_ver), (c_gran, d_gran), (c_ne, e_vanga)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 130 · ВАНГА 58:30–58:40 · что ты хочешь сказать людям · чтобы были людьми ═════════════════════════
OLGA_3Q = "Ванга, что ты хочешь сказать людям?"
OLGA_3A = "Чтобы были людьми!"
FIN = "c_cf_5825.mp4"


@scene("130")
def s130(t, dur):
    # 2 с пауза на её лице, затем кадр с 58:30: вопрос за кадром (оригинал 2 с → тихо), перевод вопроса; её ответ 58:35–58:38 в оригинале; перевод ответа; 3 с тишины
    img = V.vanga("cf_fin", FIN, t, src(FIN, 3510.0), push=0.015, hand=0.8, k_grade=0.9, **CF_FACE)
    lays = [cap(*CAP_CF, k=C.seg(t, 0.5, 1.2)), V.golos_okno("130", t, C.seg(t, 0.3, 1.0))]
    kq = C.seg(t, 2.6, 5.0)
    ka = C.seg(t, 8.6, 10.4)
    if kq > 0 and t < 8.3:
        lays += perevod(OLGA_3Q, kq, t)
    if ka > 0:
        lays += perevod(OLGA_3A, ka, t, px=56)
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.4, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 131 · напишите в комментариях ═════════════════════════
@scene("131")
def s131(t, dur):
    c_nap = cue("131", "Напишите в комментариях", 0)
    c_chye = cue("131", "Чьё пророчество сбудется первым", 42)
    c_ros = cue("131", "Россия", 76)
    c_ame = cue("131", "Америка", 84)
    c_evr = cue("131", "Или Европа", 93)
    img = V.vanga("cf_fin2", FIN, t + 2.0, src(FIN, 3510.0), push=0.0, hand=0.5, k_grade=0.8, **CF_FACE)
    img = C.fade(img, 0.35)
    lays = [label("НАПИШИТЕ В КОММЕНТАРИЯХ ОДНО СЛОВО", C.seg(t, c_nap, c_nap + 0.6), H * 0.22, 40, C.WHITE, track=0.3)]
    for txt, cc, x in (("РОССИЯ", c_ros, 0.22), ("АМЕРИКА", c_ame, 0.5), ("ЕВРОПА", c_evr, 0.78)):
        lays.append(word(txt, C.seg(t, cc, cc + 0.4), H * 0.58, 110, "head", C.WHITE, 0.08, x=W * x, rise=40))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 132 · 2039 · титры источников ═════════════════════════
TITRY = [
    "ИСТОЧНИКИ",
    "",
    "Архивные кадры Ванги: «Феномен» (реж. Невена Тошева, 1976) · «Горещо» (Nova) ·",
    "«Ванга. Мир видимый и невидимый» (Первый канал, 2011) · «Ванга. Человек и феномен» (Первый канал, 2021)",
    "Свидетели: Огнян Стоянов · Сергей Медведев · Сергей Косторной",
    "",
    "Книги и печать: Валентин Сидоров, «Людмила и Вангелия» (1992) · газета «Дума» (12.08.1996, по «АиФ», 2010) ·",
    "«Фонтанка.ру» (29.08.2013) · «Комсомольская правда» (2008, 2011, 2022) · 360.ru (2025) · форум «Лирик» (2004) ·",
    "УНИАН · ТСН · OBOZ.UA · Факти (Украина) · Надежда Димова",
    "",
    "Фотографии и видео: Wikimedia Commons (авторы и лицензии — в описании под видео) · ЦРУ (Прага 1968) ·",
    "Bundesarchiv · Nationaal Archief · РИА Новости · ИТАР-ТАСС · kremlin.ru (CC BY 4.0) · president.gov.ua (CC BY 4.0) ·",
    "White House · US Army · NASA · Reagan Library · Nixon Library · Библиотека Конгресса",
    "",
    "Карты условные. Подписи «приписывают», «так пересказывают», «слух», «наш счёт» означают,",
    "что первоисточника нет или это оценка авторов фильма.",
    "",
    "Текст и видеоряд: авторы канала. Голос: ПЛАНЕТА. Перевод с болгарского: ОЛЬГА.",
]


@scene("132")
def s132(t, dur):
    a = 1 - C.seg(t, 2.5, 4.0)
    img = digits("2039", 1.0, t, a=a, glow=0.8 * a) if a > 0 else black()
    k = C.seg(t, 2.2, dur - 1.5)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    y0 = H + 40 - (H + 40 - (H * 0.92 - len(TITRY) * 52)) * k      # титры доезжают до верха и останавливаются — без чёрного хвоста (листы 22.12)
    for i, ln in enumerate(TITRY):
        y = y0 + i * 52
        if -80 < y < H + 40:
            f = C.font("head", 40 * SS) if ln == "ИСТОЧНИКИ" else C.font("head_l", 28 * SS)
            C.tracked(d, (W / 2) * SS, y * SS, ln, f, C.GREY_L + (255,) if ln != "ИСТОЧНИКИ" else C.WHITE + (255,), 0.08, "ms")
    img = C.over(img, C.done(lay)).convert("RGB")
    return C.finish(img, t, dur, fi=0.0, fo=1.5, grain_k=0.03, vig=0.0)
