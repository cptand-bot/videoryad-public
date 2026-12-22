#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ванга 2 — блок 4 «УКРАИНА», сцены 63–75 (раскадровка 101–121)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C
import fx
import karta as K
import vfx as V
from core import W, H, SS
from vfx import SAFE_X, SAFE_Y, word, label, red_line, flash, shots, dark_bg, black
from scenes import (cue, src, F, foto, bw, okno, photo_move, cap, digits, CF, CF_FACE, NOVA, MV, CAP_CF, CAP_FE,
                    map_base, rings, dot, stopki, band)
from scenes2 import shkala
from scenes3 import CAP_KO

SCENES = {}


def scene(sid):
    def deco(fn):
        SCENES[sid] = fn
        return fn
    return deco


UA = K.Okno(lon=(21.0, 42.6), lat=(43.6, 53.2))
UA_RU = K.Okno(lon=(18.0, 48.0), lat=(42.0, 56.0))
K.CITIES.update({"Донецк": (37.80, 48.00), "Петрич": (23.21, 41.40), "Курск": (36.19, 51.73), "Суджа": (35.27, 51.19), "Киев": (30.52, 50.45)})
KRYM = [(32.5, 46.1), (33.6, 46.2), (34.4, 45.9), (35.4, 45.4), (36.6, 45.4), (36.0, 44.9), (35.0, 44.6), (34.4, 44.4),
        (33.6, 44.5), (33.4, 45.1), (32.5, 45.4), (32.9, 45.7)]
CAP_DOLGOV = ("Константин Долгов", "журналист из Донецка", "рассказ о встрече 1993 года · «Комсомольская правда», 2022")
# снимки изданий (пиксели снимка 2160×7500): заголовок+дата
SHOT_CROP = {"ru2": (180, 640, 1760, 960), "ru1": (430, 520, 1110, 700), "ua3": (170, 490, 1300, 790), "ua1": (400, 110, 1560, 330)}
SHOT_NAME = {"ru2": "«КОМСОМОЛЬСКАЯ ПРАВДА» · 2022", "ru1": "360.RU · 2025", "ua3": "OBOZ.UA · 2019", "ua1": "УНІАН · 2022"}
V.SHOTS.update({k: ("shot_%s.png" % k, SHOT_NAME[k], "", "", "") for k in SHOT_CROP})


def shot_crop(name, width):
    im = V.shot_img(name)
    if im is None:
        return Image.new("RGB", (width, int(width * 0.3)), (40, 40, 44))
    x0, y0, x1, y1 = SHOT_CROP[name]
    c = im.crop((x0, y0, x1, y1))
    return c.resize((width, int((y1 - y0) * width / (x1 - x0))), Image.LANCZOS)


def split_screen(tt, k_seam, k_left, k_right, k_hl=0.0, k_hr=0.0, vanga_k=0.0):
    """экран пополам: слева российские заголовки, справа украинские; шов белый; в шве — узкая полоса лица Ванги"""
    img = C.kb(dark_bg(131, (14, 14, 17)), tt / 10.0, 0.02, 0.5, 0.5)
    lays = []
    colw = W // 2 - 140
    for side, k, names, khl in ((-1, k_left, ["ru2", "ru1"], k_hl), (1, k_right, ["ua3", "ua1"], k_hr)):
        if k <= 0:
            continue
        x0 = 70 if side < 0 else W // 2 + 70
        y = 150
        for i, nm in enumerate(names):
            ki = C.seg(k, i * 0.5, i * 0.5 + 0.5)
            if ki <= 0:
                continue
            c = shot_crop(nm, colw)
            lay = V.card_layer(c, x0 + colw / 2 + side * (1 - C.out_cubic(ki)) * 500, y + c.size[1] / 2, scale=1.0, rot=0.0, a=min(1.0, ki * 2))
            lays.append(lay)
            lays.append(C.text_layer([SHOT_NAME[nm]], "head_l", 24, C.GREY_L, x0, y + c.size[1] + 36, "ls", 0.25, a=ki))
            y += c.size[1] + 90
        if khl > 0:
            lays.append(red_line(khl, x0 + 10, x0 + colw - 10, y + 10, 5))
    tag_l = C.text_layer(["РОССИЙСКИЕ ИЗДАНИЯ"], "head", 36, C.WHITE, 70 + colw / 2, 110, "ms", 0.2, a=k_left)
    tag_r = C.text_layer(["УКРАИНСКИЕ ИЗДАНИЯ"], "head", 36, C.WHITE, W // 2 + 70 + colw / 2, 110, "ms", 0.2, a=k_right)
    lays += [tag_l, tag_r]
    seam = C.layer()
    ImageDraw.Draw(seam).rectangle([(W / 2 - 4) * SS, 0, (W / 2 + 4) * SS, H * SS * C.clamp(k_seam)], fill=C.WHITE + (230,))
    lays.append(C.done(seam))
    img = C.over(img, *lays).convert("RGB")
    if vanga_k > 0:
        fr = V.vanga("cf_seam", "c_cf_0145.mp4", tt, src("c_cf_0145.mp4", 116.0), push=0.0, hand=0.0, k_grade=0.9, **CF_FACE)
        wv = int(60 + 200 * vanga_k)
        strip = fr.crop((W // 2 - wv // 2, 0, W // 2 + wv // 2, H))
        img.paste(strip, (W // 2 - wv // 2, 0))
    return img


# ═════════════════════════ 63 · титр УКРАИНА · Долгов · чёрная земля ═════════════════════════
@scene("63")
def s63(t, dur):
    c_93 = cue("63", "Девяносто третий год", 0)
    c_dolgov = cue("63", "Константин Долгов", 50)
    c_slyshit = cue("63", "А слышит по его словам", 90)
    c_zemlya = cue("63", "Чёрная земля", 125)
    c_sosed = cue("63", "Сосед пойдёт на соседа", 175)

    def a_title(tt, d):
        return C.act_title("4", "Украина", tt, 1.5)

    def b_step(tt, d):
        img = photo_move("donetsk_2015*.jpg", tt, d, 0.08, 0.5, 0.4, k_bw=0.7, dark=0.3, pan=0.05)
        return C.over(img, cap("Донбасс", None, None, C.seg(tt, 0.3, 0.8))).convert("RGB")

    def c_map(tt, d):
        img = map_base(UA_RU, "Ukraine", tt / max(d, 1), 0.06, 0.6, 0.5, bright=1.4)
        k = C.seg(tt, 0.3, 2.0)
        lays = [K.line_layer([K.CITIES["Донецк"], K.CITIES["Петрич"]], k, okno=UA_RU, color=C.WHITE, width=4, dash=(14, 10), glow=False, head=True),
                dot(UA_RU, "Донецк", 1.0), dot(UA_RU, "Петрич", C.seg(k, 0.9, 1.0)),
                K.city_layer(["Донецк", "Петрич"], C.seg(tt, 0.2, 0.7), okno=UA_RU, px=34), K.date_tag("1993", C.seg(tt, 0.1, 0.5))]
        kd = C.seg(tt, c_dolgov - c_93, c_dolgov - c_93 + 0.7)
        if kd > 0:
            pt = V.portret(os.path.relpath(F("dolgov*.jpg"), C.ARCHIV), 380, 480, ["Константин Долгов", "журналист · Донецк"], bw=True, cy_crop=0.12)
            lays.append(V.portret_layer(pt, W * 0.80, H * 0.56, kd, ang=2.5, rise=50))
        return C.over(img, *lays).convert("RGB")

    def d_zemlya(tt, d):
        img = photo_move("donetsk_2015*.jpg", tt, d, 0.10, 0.5, 0.75, k_bw=1.0, dark=0.55)
        kr = C.seg(tt, 0.3, 2.5)
        if kr > 0:   # красный наплыв снизу
            a = np.asarray(img, np.float32)
            yy = np.linspace(0, 1, H)[:, None, None]
            m = np.clip((yy - (1 - kr)) / 0.6, 0, 1) * 0.5
            a[..., 0] = np.clip(a[..., 0] + 120 * m[..., 0], 0, 255)
            img = Image.fromarray(a.astype(np.uint8), "RGB")
        ks = [C.seg(tt, 0.0, 0.6), C.seg(tt, c_sosed - c_zemlya, c_sosed - c_zemlya + 0.6)]
        lays = V.quote_lines(["Чёрная земля на твоей родине смешается с кровью.", "Сосед пойдёт на соседа."], ks, y0=H * 0.40, px=62, lead=1.5)
        lays.append(label("РАССКАЗЫВАЕТ КОНСТАНТИН ДОЛГОВ", C.seg(tt, 0.8, 1.3), H - 120, 30, C.WHITE))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_title), (1.5, b_step), (c_93, c_map), (c_zemlya - 0.3, d_zemlya)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 64 · Донецк 93 · какая кровь ═════════════════════════
@scene("64")
def s64(t, dur):
    c_93 = cue("64", "Девяносто третий Донецк", 0)
    c_shahty = cue("64", "Шахты футбол очереди", 25)
    c_krov = cue("64", "Какая кровь", 48)
    c_reshil = cue("64", "Он решил что старая женщина", 61)

    def a_dolgov(tt, d):
        img = C.kb(dark_bg(141, (12, 12, 15)), tt, 0.03, 0.5, 0.5)
        pt = V.portret(os.path.relpath(F("dolgov*.jpg"), C.ARCHIV), 440, 560, ["Константин Долгов", "журналист из Донецка", "рассказ 2022 года"], bw=True, cy_crop=0.12)
        return C.over(img, V.portret_layer(pt, W * 0.5, H * 0.5, 1.0, ang=-1.5, rise=0), label("РАССКАЗЫВАЕТ КОНСТАНТИН ДОЛГОВ", 1.0, H - 120, 30)).convert("RGB")

    def b_donetsk(tt, d):
        img = photo_move("donetsk_2015*.jpg", tt, d, 0.12, 0.45, 0.45, pan=0.08)
        return C.over(img, cap("Донецк", None, None, C.seg(tt, 0.2, 0.7)), K.date_tag("1993", C.seg(tt, 0.1, 0.5)),
                      label("ШАХТЫ · ФУТБОЛ · ОЧЕРЕДИ", C.seg(tt, c_shahty - c_93, c_shahty - c_93 + 0.5), H - 150, 40, C.WHITE, track=0.3)).convert("RGB")

    def c_q(tt, d):
        img = black()
        return C.over(img, word("КАКАЯ КРОВЬ?", C.seg(tt, 0.0, 0.4), H * 0.52, 150, "head", C.WHITE, 0.08, rise=40),
                      label("ЗАГОВАРИВАЕТСЯ, РЕШИЛ ОН", C.seg(tt, c_reshil - c_krov, c_reshil - c_krov + 0.5), H * 0.66, 34)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_dolgov), (c_93, b_donetsk), (c_krov, c_q)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 65 · а у вас будет Владимир ═════════════════════════
@scene("65")
def s65(t, dur):
    c_i = cue("65", "И будто бы она добавила", 0)
    c_vlad = cue("65", "А у вас будет Владимир", 25)
    img = black()
    kv = C.seg(t, c_vlad, c_vlad + 0.5)
    img = C.over(img, word("ВЛАДИМИР", kv, H * 0.56, 230, "head", C.WHITE, 0.12, rise=50), label("ПО СЛОВАМ ДОЛГОВА", C.seg(t, c_vlad + 0.8, c_vlad + 1.3), H * 0.70, 30)).convert("RGB")
    return C.finish(flash(img, t - c_vlad, 0.1, 0.4) if 0 < t - c_vlad < 0.12 else img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.0)


# ═════════════════════════ 66 · какой из двух Владимиров ═════════════════════════
@scene("66")
def s66(t, dur):
    c_kakoy = cue("66", "Какой из двух Владимиров", 0)
    img = C.kb(dark_bg(151, (12, 12, 15)), t / max(dur, 1), 0.03, 0.5, 0.5)
    k = C.seg(t, 0.0, 1.0)
    lays = []
    for i, (pat, side) in enumerate((("putin_portrait*.jpg", -1), ("zelensky*.jpg", 1))):
        pt = V.portret(os.path.relpath(F(pat), C.ARCHIV), 440, 560, ["Владимир"], bw=True, cy_crop=0.08)
        lays.append(V.portret_layer(pt, W / 2 + side * 380, H * 0.5, C.seg(k, 0.2 * (side > 0), 0.6 + 0.2 * (side > 0)), ang=side * 2.5, rise=50, a=0.75))
    lays.append(word("ВЛАДИМИР", 1.0, H * 0.14, 70, "head", C.GREY_L, 0.14, rise=0))
    lays.append(label("КАЖДЫЙ С ТЕХ ПОР РЕШАЕТ САМ", C.seg(t, c_kakoy + 0.6, c_kakoy + 1.1), H - 120, 30))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 67 · переводчик Петров · брат на брата ═════════════════════════
@scene("67")
def s67(t, dur):
    c_per = cue("67", "Её переводчик Стоян Петров", 0)
    c_narod = cue("67", "Народ будет разделён", 70)
    c_brat = cue("67", "Брат пойдёт на брата", 92)
    fr = V.vanga("fe3955", "f_fe_3955.mp4", t, src("f_fe_3955.mp4", 2398.0), push=0.0, hand=0.0, k_grade=0.8, zoom=1.0)
    img = okno(fr, t, 0.78, push=0.03)
    ks = [C.seg(t, c_narod, c_narod + 0.5), C.seg(t, c_brat, c_brat + 0.5)]
    if ks[0] > 0:
        img = C.fade(img, 1 - 0.35 * ks[0])
    lays = [cap(*CAP_FE, k=C.seg(t, 0.2, 0.7)),
            label("ПО СЛОВАМ ПЕРЕВОДЧИКА СТОЯНА ПЕТРОВА", C.seg(t, c_per + 0.6, c_per + 1.1), H - 120, 30, C.WHITE)]
    lays += V.quote_lines(["Народ будет разделён.", "Брат пойдёт на брата."], ks, y0=H * 0.30, px=72, lead=1.5)
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 68 · Косторной: порох · зелёный господарь ═════════════════════════
KO_LINES = ["Придёт порох и развяжет войну.", "Потом придёт зелёный господарь.", "Весёлый. Всем понравится.", "А народ свой разделит."]


@scene("68")
def s68(t, dur):
    c_a = cue("68", "А Косторной приводит слова", 0)
    c_poroh = cue("68", "Придёт порох", 80)
    c_zel = cue("68", "Потом придёт зелёный господарь", 110)
    c_ves = cue("68", "Весёлый", 143)
    c_narod = cue("68", "А народ свой разделит", 172)
    fr = V.vanga("ko650", "k_ko_0650.mp4", 0.0, src("k_ko_0650.mp4", 418.0), push=0.0, hand=0.0, k_grade=0.85, zoom=1.08, cx=0.5, cy=0.45)
    img = C.fade(okno(fr, t, 0.62, push=0.0), 0.6)
    ks = [C.seg(t, c_poroh, c_poroh + 0.5), C.seg(t, c_zel, c_zel + 0.5), C.seg(t, c_ves, c_ves + 0.5), C.seg(t, c_narod, c_narod + 0.5)]
    lays = V.quote_lines(KO_LINES, ks, y0=H * 0.26, px=62, lead=1.45, src="по словам Сергея Косторного · «Комсомольская правда», 2022", src_k=C.seg(t, c_a + 0.6, c_a + 1.1))
    lays.append(cap(*CAP_KO, k=C.seg(t, 0.2, 0.7)))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 69 · ПОРОХ · ЗЕЛЁНЫЙ → Порошенко · Зеленский ═════════════════════════
@scene("69")
def s69(t, dur):
    c_por = cue("69", "Порошенко", 0)
    c_zel = cue("69", "Зеленский", 11)
    c_tak = cue("69", "Так это читают", 22)

    def a_words(tt, d):
        img = black()
        return C.over(img, word("ПОРОХ.", C.seg(tt, 0.0, 0.4), H * 0.44, 170, "head", C.WHITE, 0.1, rise=40),
                      word("ЗЕЛЁНЫЙ.", C.seg(tt, 0.8, 1.2), H * 0.66, 170, "head", C.WHITE, 0.1, rise=40)).convert("RGB")

    def b_names(tt, d):
        img = C.kb(dark_bg(161, (12, 12, 15)), tt / max(d, 1), 0.03, 0.5, 0.5)
        kp = C.seg(tt, 0.0, 0.8)
        kz = C.seg(tt, c_zel - c_por, c_zel - c_por + 0.8)
        lays = []
        for k, txt, side, pat in ((kp, "ПОРОШЕНКО", -1, "petro_poroshenko*.jpg"), (kz, "ЗЕЛЕНСКИЙ", 1, "zelensky*.jpg")):
            if k <= 0:
                continue
            base = "ПОРОХ" if side < 0 else "ЗЕЛЁНЫЙ"
            shown = base + txt[len(base):int(len(base) + (len(txt) - len(base)) * k)] if txt.startswith(base) else txt[:int(len(txt) * k)]
            if side > 0:
                shown = ("ЗЕЛЕН" + "СКИЙ"[:int(4 * k)]) if k < 1 else "ЗЕЛЕНСКИЙ"
            lays.append(C.text_layer([shown], "head", 120, C.WHITE, W / 2 + side * 440, H * 0.30, "ms", 0.08, a=1.0))
            pt = V.portret(os.path.relpath(F(pat), C.ARCHIV), 380, 480, [txt.title()], bw=True, cy_crop=0.08)
            lays.append(V.portret_layer(pt, W / 2 + side * 440, H * 0.64, C.seg(k, 0.4, 1.0), ang=side * 2.0, rise=50))
        lays.append(label("ТАК ЭТО ЧИТАЮТ С ТЕХ ПОР", C.seg(tt, c_tak - c_por, c_tak - c_por + 0.5), H - 100, 30))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_words), (c_por - 0.2, b_names)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 70 · прозвучали только в 2019 · через четверть века ═════════════════════════
@scene("70")
def s70(t, dur):
    c_odno = cue("70", "Одно надо знать", 0)
    c_vse = cue("70", "Все три рассказа", 17)
    c_2019 = cue("70", "две тысячи девятнадцатом", 62)
    c_zapisey = cue("70", "Записей девяностых нет", 100)
    c_chetvert = cue("70", "Через четверть века", 150)
    img = photo_move("chernozem*.jpg", t, dur, 0.06, 0.5, 0.5, dark=0.72, k_bw=0.7)   # чёрная земля в темноте вместо чёрного (листы 22.12)
    lays = [shkala(["1993", "1995", "1996", "2019"], C.seg(t, c_vse, c_2019 + 0.5), y=H * 0.40, px=52)]
    ks = C.seg(t, c_zapisey, c_zapisey + 1.4)
    if ks > 0:
        lays.append(stopki(ks, 0.0, C.seg(ks, 0.3, 1.0), y=H * 0.72))
    kc = C.seg(t, c_chetvert, c_chetvert + 0.6)
    lays.append(label("ЧЕРЕЗ ЧЕТВЕРТЬ ВЕКА", kc, H - 100, 44, C.WHITE, track=0.4))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 71 · Курская область ═════════════════════════
@scene("71")
def s71(t, dur):
    c_tak = cue("71", "Так же после появился", 0)
    c_95 = cue("71", "Девяносто пятый год", 42)
    c_gost = cue("71", "Гость из Курской области", 62)
    c_avg = cue("71", "Август две тысячи двадцать четвёртого", 130)
    c_boi = cue("71", "Бои идут в Курской области", 170)
    c_pech = cue("71", "В печати этот рассказ", 198)

    def a_map(tt, d):
        img = map_base(UA_RU, "Russia", tt / max(d, 1), 0.08, 0.62, 0.3, bright=1.4)
        kk = C.seg(tt, c_gost - c_95, c_gost - c_95 + 0.8)
        lays = [rings(UA_RU, "Курск", tt) if kk > 0 else None, K.city_layer(["Курск"], kk, okno=UA_RU, px=34), K.date_tag("1995", C.seg(tt, 0.1, 0.5))]
        return C.over(img, *lays).convert("RGB")

    def b_2024(tt, d):
        img = map_base(UA_RU, "Russia", (tt + 3) / 12.0, 0.08, 0.62, 0.3, bright=1.4)
        zone = [(34.3, 51.6), (35.6, 51.9), (36.4, 51.5), (35.9, 50.9), (34.9, 50.8), (34.2, 51.1)]
        lays = [K.zone_layer(zone, C.seg(tt, 0.0, 1.2), okno=UA_RU, color=C.RED, fill_a=90, outline=True, hatch=True),
                K.date_tag("АВГУСТ 2024", C.seg(tt, 0.0, 0.5), px=56), K.city_layer(["Курск", "Суджа"], 1.0, okno=UA_RU, px=30)]
        kp = C.seg(tt, c_pech - c_avg, c_pech - c_avg + 0.6)
        if kp > 0:
            lays.append(label("ПО ПУБЛИКАЦИИ 2025 ГОДА", kp, H - 120, 30, C.WHITE))
            lays.append(stopki(kp, 0.0, 1.0, y=H * 0.78))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_map), (c_avg, b_2024)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 72 · Крым ═════════════════════════
@scene("72")
def s72(t, dur):
    c_est = cue("72", "Есть и фраза о Крыме", 0)
    c_otorv = cue("72", "Он оторвётся от одного берега", 24)
    c_prir = cue("72", "и прирастёт к другому", 55)
    c_kto = cue("72", "Кто её слышал", 80)
    KR = K.Okno(lon=(28.0, 42.0), lat=(42.5, 49.0))
    img = map_base(KR, "Ukraine", t / max(dur, 1), 0.06, 0.5, 0.5, bright=1.5)
    ko = C.seg(t, c_otorv, c_otorv + 1.5)
    kp = C.seg(t, c_prir, c_prir + 1.5)
    # контур Крыма сдвигается на восток (условно) и подсвечивается
    dx = 0.9 * kp
    kr = [(x + dx, y) for x, y in KRYM]
    lays = [K.zone_layer(kr, C.seg(t, c_est, c_est + 0.8), okno=KR, color=C.RED, fill_a=90 + int(60 * kp), outline=True, hatch=False)]
    if ko > 0:
        lays.append(K.line_layer([(32.4, 46.15), (33.8, 46.15)], ko, okno=KR, color=C.WHITE, width=5, dash=(10, 10), glow=False, head=False))
    lays.append(label("СЛУХ", C.seg(t, c_kto, c_kto + 0.5), H - 120, 36, C.WHITE, track=0.5))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 73 · экран пополам ═════════════════════════
@scene("73")
def s73(t, dur):
    c_i = cue("73", "И теперь главное", 0)
    c_ros = cue("73", "Откройте российские издания", 46)
    c_tam = cue("73", "Там она говорит", 75)
    c_ukr = cue("73", "Откройте украинские", 139)
    c_slava = cue("73", "слава Украины возродится", 183)
    k_seam = C.seg(t, 0.0, 1.2)
    k_l = C.seg(t, 0.5, 2.0)      # левая половина сразу, не 4 с пустого экрана (листы 22.12)
    k_r = C.seg(t, c_ukr - 0.3, c_ukr + 1.2)
    img = split_screen(t, k_seam, k_l, k_r, k_hl=C.seg(t, c_tam, c_tam + 0.8), k_hr=C.seg(t, c_slava, c_slava + 0.8))
    lays = [label("УКРАИНА ВОЙДЁТ В СОСТАВ РОССИИ", C.seg(t, c_tam + 0.3, c_tam + 0.8), H - 110, 30, C.WHITE, x=W * 0.26),
            label("СЛАВА УКРАИНЫ ВОЗРОДИТСЯ", C.seg(t, c_slava + 0.3, c_slava + 0.8), H - 110, 30, C.WHITE, x=W * 0.74)]
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 74 · одна женщина · два конца ═════════════════════════
@scene("74")
def s74(t, dur):
    c_odna = cue("74", "Одна женщина", 0)
    c_dva = cue("74", "Два противоположных конца", 42)
    c_kazhdyy = cue("74", "Каждый слышит", 72)

    def a_seam(tt, d):
        return split_screen(tt + 8, 1.0, 1.0, 1.0, 1.0, 1.0, vanga_k=C.seg(tt, 0.0, 2.0))

    def b_face(tt, d):
        img = V.vanga("cf_face2", "c_cf_0145.mp4", tt + 2.0, src("c_cf_0145.mp4", 116.0), push=0.03, hand=1.2, k_grade=0.9, **CF_FACE)
        lays = [cap(*CAP_CF, k=C.seg(tt, 0.5, 1.0)),
                label("ОДНА ЖЕНЩИНА · ОДНИ И ТЕ ЖЕ ГОДЫ", C.seg(tt, 0.1, 0.6), H - 150, 36, C.WHITE, track=0.3),
                label("ДВА ПРОТИВОПОЛОЖНЫХ КОНЦА", C.seg(tt, c_dva - c_odna, c_dva - c_odna + 0.5), H - 105, 36, C.WHITE, track=0.3)]
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_seam), (c_odna, b_face)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 75 · с Америкой — через Атлантику ═════════════════════════
@scene("75")
def s75(t, dur):
    c_s = cue("75", "С Америкой вышло", 0)
    ATL = K.Okno(lon=(-110.0, 50.0), lat=(5.0, 70.0))
    u = C.seg(t, c_s, c_s + 3.5)
    img = map_base(ATL, "United States of America", t / max(dur, 1), 0.08, 0.75 - 0.5 * u, 0.45, bright=1.4)
    return C.finish(C.over(img, label("АМЕРИКА", C.seg(t, c_s + 1.5, c_s + 2.0), H - 150, 56, C.WHITE, track=0.4)).convert("RGB"),
                    t, dur, fi=0.0, fo=0.8, grain_k=0.03, vig=0.3)
