#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ванга 2 — блок 5 «АМЕРИКА», сцены 76–90 (раскадровка 122–148). Сквозной приём B: два счётчика
«НОМЕР» и «ЧЕЛОВЕК», ряд портретов президентов; на Кливленде счётчики расходятся на единицу."""
import glob
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw

import core as C
import fx
import karta as K
import vfx as V
from core import W, H, SS
from vfx import SAFE_X, SAFE_Y, word, label, red_line, flash, shots, dark_bg, black
from scenes import cue, src, F, foto, bw, okno, photo_move, cap, digits, map_base, dot, band
from scenes2 import shkala, page
from scenes3 import dve_daty

SCENES = {}


def scene(sid):
    def deco(fn):
        SCENES[sid] = fn
        return fn
    return deco


USA = K.Okno(lon=(-128.0, -64.0), lat=(22.0, 52.0))
K.CITIES.update({"Вашингтон": (-77.04, 38.90), "Нью-Йорк": (-74.01, 40.71), "Даллас": (-96.80, 32.78), "Лос-Анджелес": (-118.24, 34.05),
                 "Чикаго": (-87.63, 41.88), "Сиэтл": (-122.33, 47.61), "Денвер": (-104.99, 39.74), "Атланта": (-84.39, 33.75), "Бостон": (-71.06, 42.36)})

_prez = None


def prez_files():
    """портреты по номеру ЧЕЛОВЕКА 1..45 (Кливленд один раз)"""
    global _prez
    if _prez is None:
        fs = glob.glob(os.path.join(C.ARCHIV, "**", "prezidenty", "*.jpg"), recursive=True)
        def num(p):
            m = re.match(r"(\d+)_", os.path.basename(p))
            return int(m.group(1)) if m else 999
        _prez = sorted(fs, key=num)
    return _prez


def prez_name(i):
    p = prez_files()[i] if i < len(prez_files()) else ""
    nm = re.sub(r"^\d+_", "", os.path.splitext(os.path.basename(p))[0])
    return {"washington": "Вашингтон", "adams": "Адамс", "jefferson": "Джефферсон", "madison": "Мэдисон", "monroe": "Монро", "jackson": "Джексон",
            "buren": "Ван Бюрен", "harrison": "Гаррисон", "tyler": "Тайлер", "polk": "Полк", "taylor": "Тейлор", "fillmore": "Филлмор",
            "pierce": "Пирс", "buchanan": "Бьюкенен", "lincoln": "Линкольн", "johnson": "Джонсон", "grant": "Грант", "hayes": "Хейс",
            "garfield": "Гарфилд", "arthur": "Артур", "cleveland": "Кливленд", "mckinley": "Мак-Кинли", "roosevelt": "Рузвельт", "taft": "Тафт",
            "wilson": "Вильсон", "harding": "Гардинг", "coolidge": "Кулидж", "hoover": "Гувер", "truman": "Трумэн", "eisenhower": "Эйзенхауэр",
            "kennedy": "Кеннеди", "nixon": "Никсон", "ford": "Форд", "carter": "Картер", "reagan": "Рейган", "bush": "Буш", "clinton": "Клинтон",
            "obama": "Обама", "trump": "Трамп", "biden": "Байден"}.get(nm, nm.title())


def nomer(person):
    """официальный номер по счёту человека (Кливленд считан дважды)"""
    return person + (1 if person > 22 else 0)


def prez_print(i, w=300, h=380, sub=None, bw_=True):
    p = prez_files()[i]
    return V.portret(os.path.relpath(p, C.ARCHIV), w, h, [prez_name(i)] + ([sub] if sub else []), bw=bw_, cy_crop=0.08)


def ryad(tt, k=1.0, start=0, n=45, focus=None, speed=0.0, a=1.0):
    """ряд портретов в перспективе уходит вправо-вглубь; speed — пролёт (портретов в секунду)"""
    img = C.kb(dark_bg(201, (12, 12, 15)), tt / 12.0, 0.02, 0.5, 0.5)
    lays = []
    off = start + speed * tt
    for j in range(14, -1, -1):
        i = int(off) + j
        if i < 0 or i >= n:
            continue
        u = j - (off - int(off))
        sc = 1.0 / (1.0 + 0.32 * u)
        x = W * 0.22 + 230 * u * sc * 1.6
        y = H * 0.50 - 40 * (1 - sc)
        al = a * C.clamp(1.3 - 0.08 * u)
        pt = prez_print(i, 300, 380)
        lays.append(V.portret_layer(pt, x, y, k, ang=0.0, rise=0, a=al))
        lays[-1] = lays[-1] if sc >= 0.999 else None
        if sc < 0.999:
            w0, h0 = pt.size
            pw = pt.resize((int(w0 * sc), int(h0 * sc)), Image.LANCZOS)
            lay = C.layer()
            lay.alpha_composite(C.alpha(pw.convert("RGBA"), al) if hasattr(C, "alpha") else pw.convert("RGBA"), (int(x * SS - pw.size[0] / 2), int(y * SS - pw.size[1] / 2)))
            lays[-1] = lay
    return C.over(img, *[l for l in lays if l is not None]).convert("RGB")


def schetchiki(k_nomer, k_chel, n_nomer, n_chel, a=1.0, y=H * 0.86, stall=False):
    """два счётчика: НОМЕР и ЧЕЛОВЕК (flip_number), слева и справа"""
    lays = []
    for side, kk, n, txt in ((-1, k_nomer, n_nomer, "НОМЕР"), (1, k_chel, n_chel, "ЧЕЛОВЕК")):
        vals = [str(v) for v in range(0, max(1, n) + 1)]
        x = W / 2 + side * 330
        lays.append(fx.flip_number(vals, kk, x, y, 150, C.WHITE if (side < 0 or not stall) else C.GREY_L))
        lays.append(C.text_layer([txt], "head_l", 30, C.GREY_L, x, y + 70, "ms", 0.35, a=a))
    return lays


# ═════════════════════════ 76 · титр АМЕРИКА · ряд портретов · чёрный человек · 44-й и последний ═════════════════════════
@scene("76")
def s76(t, dur):
    c_eti = cue("76", "Эти слова разошлись", 0)
    c_bely = cue("76", "В Белый дом придёт", 36)
    c_44 = cue("76", "Он будет сорок четвёртым", 72)
    c_posl = cue("76", "И последним", 97)
    c_zam = cue("76", "Потом Америка замёрзнет", 110)
    c_krizis = cue("76", "Или рухнет в кризис", 135)
    c_rask = cue("76", "Или расколется на Север и Юг", 156)

    def a_title(tt, d):
        return C.act_title("5", "Америка", tt, 1.5)

    def b_ryad(tt, d):
        img = ryad(tt, 1.0, start=0, speed=1.6)
        return C.over(img, label("СОРОК ПЯТЬ ЧЕЛОВЕК · СОРОК СЕМЬ ПРЕЗИДЕНТСТВ", C.seg(tt, 0.4, 0.9), H - 120, 30)).convert("RGB")

    def c_white(tt, d):
        img = photo_move("white_house*.jpg", tt, d, 0.10, 0.5, 0.22, k_bw=0.3, dark=0.3)
        ks = [C.seg(tt, 0.0, 0.5), C.seg(tt, c_44 - c_bely, c_44 - c_bely + 0.5), C.seg(tt, c_posl - c_bely, c_posl - c_bely + 0.5)]
        lays = V.quote_lines(["В Белый дом придёт чёрный человек.", "Он будет сорок четвёртым президентом.", "И последним."], ks, y0=H * 0.30, px=66, lead=1.5)
        lays.append(cap("Белый дом", "Вашингтон", None, C.seg(tt, 0.2, 0.7)))
        return C.over(img, *lays).convert("RGB")

    def d_map(tt, d):
        img = map_base(USA, "United States of America", tt / max(d, 1), 0.04, 0.5, 0.5, bright=1.5)
        kz = C.seg(tt, 0.0, 2.0)
        # иней ползёт от краёв
        a = np.asarray(img, np.float32)
        yy, xx = np.mgrid[0:H, 0:W]
        edge = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / (0.5 * H)
        frost = np.clip((kz * 0.9 - edge) / 0.4, 0, 1)[..., None] * 0.55
        a = a * (1 - frost) + np.array([200, 215, 230], np.float32) * frost
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
        kk = C.seg(tt, c_krizis - c_zam, c_krizis - c_zam + 0.6)
        kr = C.seg(tt, c_rask - c_zam, c_rask - c_zam + 1.2)
        lays = [label("ЗАМЁРЗНЕТ", C.seg(tt, 0.1, 0.5), H - 190, 44, C.WHITE, x=W * 0.25, track=0.4),
                label("РУХНЕТ В КРИЗИС", kk, H - 190, 44, C.WHITE, x=W * 0.5, track=0.4),
                label("СЕВЕР И ЮГ", kr, H - 190, 44, C.WHITE, x=W * 0.75, track=0.4)]
        if kr > 0:
            lays.append(K.line_layer([(-128.0, 38.5), (-64.0, 38.0)], kr, okno=USA, color=C.RED, width=6, dash=(20, 12), glow=True, head=False))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_title), (1.5, b_ryad), (c_bely - 0.3, c_white), (c_zam, d_map)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 77 · подпись · невестка ═════════════════════════
@scene("77")
def s77(t, dur):
    c_nev = cue("77", "Её невестка Здравка Янева", 0)
    c_kogda = cue("77", "Когда в Америке будет чернокожий", 46)
    c_vniz = cue("77", "Америка пойдёт вниз", 92)

    def a_pod(tt, d):
        img = map_base(USA, "United States of America", (tt + 6) / 12.0, 0.04, 0.5, 0.5, bright=1.3)
        img = C.fade(img, 0.6)
        return C.over(img, label("ПРИПИСЫВАЮТ · ПО ЗАПИСЯМ ПРОФЕССОРА ДОБРИЯНОВА · В ПЕЧАТИ С 2011 ГОДА", C.seg(tt, 0.0, 0.5), H * 0.5, 30, C.WHITE)).convert("RGB")

    def b_nev(tt, d):
        fr = V.vanga("fe1010", "f_fe_1010.mp4", tt, src("f_fe_1010.mp4", 615.0), push=0.0, hand=0.0, k_grade=0.8, zoom=1.0)
        img = okno(fr, tt, 0.78, push=0.03)
        kq = C.seg(tt, c_kogda - c_nev, c_kogda - c_nev + 0.6)
        if kq > 0:
            img = C.fade(img, 1 - 0.35 * kq)
        lays = [cap("Ванга дома", "Петрич · 1976", "фильм «Феномен»", C.seg(tt, 0.2, 0.7)),
                label("ЗДРАВКА ЯНЕВА · НЕВЕСТКА ВАНГИ", C.seg(tt, 0.6, 1.1), H - 120, 30, C.WHITE)]
        lays += V.quote_lines(["Когда в Америке будет чернокожий президент,", "Америка пойдёт вниз."], [kq, C.seg(tt, c_vniz - c_nev, c_vniz - c_nev + 0.5)], y0=H * 0.30, px=62, lead=1.5)
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_pod), (c_nev, b_nev)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 78 · январь 2009 · Обама ═════════════════════════
@scene("78")
def s78(t, dur):
    c_yan = cue("78", "Январь две тысячи девятого", 0)
    c_44 = cue("78", "Сорок четвёртый президент", 28)
    c_obama = cue("78", "Барак Обама", 70)
    c_pervyy = cue("78", "Первый чернокожий", 83)

    def a_oath(tt, d):
        img = photo_move("obama_prisyaga*.jpg", tt, d, 0.12, 0.5, 0.4)
        lays = [K.date_tag("20 ЯНВАРЯ 2009", C.seg(tt, 0.0, 0.5), px=56), cap("Барак Обама", "присяга · Вашингтон", None, C.seg(tt, c_obama - c_yan, c_obama - c_yan + 0.6))]
        k44 = C.seg(tt, c_44 - c_yan, c_44 - c_yan + 0.8)
        if k44 > 0:
            lays.append(fx.flip_number([str(v) for v in range(40, 45)], k44, W * 0.84, H * 0.80, 170, C.WHITE))
            lays.append(C.text_layer(["НОМЕР"], "head_l", 30, C.WHITE, W * 0.84, H * 0.80 + 70, "ms", 0.35, a=k44, halo=0.9))
        return C.over(img, *lays).convert("RGB")

    def b_crop(tt, d):
        img = photo_move("obama_prisyaga*.jpg", tt, d, 0.10, 0.35, 0.3, pan=0.05)
        return C.over(img, cap("Барак Обама", "44-й президент · первый чернокожий", None, 1.0)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_oath), (c_pervyy, b_crop)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 79 · половина сбылась · Америка на месте ═════════════════════════
@scene("79")
def s79(t, dur):
    c_pol = cue("79", "Половина сбылась", 0)
    c_dva = cue("79", "Обама отработал два срока", 40)
    c_ushel = cue("79", "И ушёл", 67)
    c_mesto = cue("79", "Америка на месте", 76)

    def a_obama(tt, d):
        img = C.kb(dark_bg(211, (12, 12, 15)), tt / max(d, 1), 0.03, 0.5, 0.5)
        pt = prez_print(42, 440, 560, "2009–2017")
        lays = [V.portret_layer(pt, W * 0.32, H * 0.5, C.seg(tt, 0.0, 0.7), ang=-2.0, rise=50)]
        lays.append(label("ПОЛОВИНА СБЫЛАСЬ", C.seg(tt, 0.3, 0.8), H * 0.42, 44, C.WHITE, x=W * 0.68, track=0.3))
        lays.append(label("МИР ЖДАЛ ВТОРУЮ", C.seg(tt, 1.2, 1.7), H * 0.52, 44, C.GREY_L, x=W * 0.68, track=0.3))
        kd = C.seg(tt, c_dva - c_pol, c_dva - c_pol + 0.5)
        lays.append(label("ДВА СРОКА", kd, H * 0.64, 44, C.WHITE, x=W * 0.68, track=0.3))
        return C.over(img, *lays).convert("RGB")

    def b_capitol(tt, d):
        img = photo_move("kapitoliy*.jpg", tt, d, 0.12, 0.5, 0.3)
        return C.over(img, band(k=C.seg(tt, c_mesto - c_ushel, c_mesto - c_ushel + 0.3)),
                      word("АМЕРИКА НА МЕСТЕ", C.seg(tt, c_mesto - c_ushel, c_mesto - c_ushel + 0.5), H * 0.56, 120, "head", C.WHITE, 0.08, rise=40),
                      cap("Капитолий", "Вашингтон", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_obama), (c_ushel, b_capitol)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 80 · промах? пересчитаем · счётчики на ноль ═════════════════════════
@scene("80")
def s80(t, dur):
    c_promah = cue("80", "Промах", 0)
    c_ne = cue("80", "Не торопитесь", 8)
    c_pere = cue("80", "Давайте пересчитаем", 23)
    img = C.kb(dark_bg(221, (10, 10, 12)), t / max(dur, 1), 0.02, 0.5, 0.5)
    lays = [word("ПРОМАХ?", C.seg(t, c_promah, c_promah + 0.4), H * 0.40, 170, "head", C.WHITE, 0.1, rise=40)]
    kp = C.seg(t, c_pere, c_pere + 0.8)
    if kp > 0:
        lays += schetchiki(1 - kp, 1 - kp, 44, 43)   # сбрасываются к нулю
        lays.append(label("ПЕРЕСЧИТАЕМ", C.seg(kp, 0.5, 1.0), H * 0.60, 44, C.WHITE, track=0.4))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.0)


# ═════════════════════════ 81 · пролёт до 22 · Кливленд ═════════════════════════
@scene("81")
def s81(t, dur):
    c_grover = cue("81", "Гровер Кливленд", 0)
    c_22 = cue("81", "Двадцать второй президент", 16)
    c_proigral = cue("81", "Он проиграл выборы", 42)
    c_vernulsya = cue("81", "вернулся", 90)
    c_vtoroy = cue("81", "И его посчитали второй раз", 100)
    c_24 = cue("81", "Двадцать четвёртым", 128)
    c_odin = cue("81", "Один человек", 148)
    c_dva = cue("81", "Два номера", 162)

    def a_run(tt, d):
        k = C.seg(tt, 0.0, d)
        img = ryad(tt, 1.0, start=0, speed=21.0 / max(d, 0.5), a=1.0)
        return C.over(img, *schetchiki(k, k, 22, 22)).convert("RGB")

    def b_clev(tt, d):
        img = C.kb(dark_bg(231, (12, 12, 15)), tt / max(d, 1), 0.02, 0.5, 0.5)
        pt = prez_print(21, 440, 560, "22-й президент")
        kd = C.seg(tt, c_vernulsya - c_grover, c_vernulsya - c_grover + 0.8)
        lays = [V.portret_layer(pt, W * 0.38 - 220 * kd, H * 0.46, 1.0, ang=-1.5, rise=0)]
        if kd > 0:
            pt2 = prez_print(21, 440, 560, "24-й президент")
            lays.append(V.portret_layer(pt2, W * 0.38 + 260 * kd, H * 0.46, kd, ang=2.0, rise=40))
            kh = C.seg(tt, c_proigral - c_grover, c_proigral - c_grover + 0.6)
        ph = C.seg(tt, c_proigral - c_grover, c_proigral - c_grover + 0.6)
        if ph > 0 and kd < 1:
            pth = prez_print(22, 300, 380, "между ними")
            lays.append(V.portret_layer(pth, W * 0.74, H * 0.42, ph * (1 - kd), ang=3.0, rise=40, a=0.8))
        k22 = C.seg(tt, c_22 - c_grover, c_22 - c_grover + 0.4)
        k24 = C.seg(tt, c_24 - c_grover, c_24 - c_grover + 0.4)
        lays += schetchiki(1.0, 1.0, 22 + (2 if k24 > 0 else 0), 22, stall=True)
        lays.append(C.text_layer(["22"], "head", 120, C.WHITE, W * 0.38 - 220 * kd, H * 0.12, "ms", 0.04, a=k22))
        lays.append(C.text_layer(["24"], "head", 120, C.WHITE, W * 0.38 + 260 * kd, H * 0.12, "ms", 0.04, a=k24))
        ko = C.seg(tt, c_odin - c_grover, c_odin - c_grover + 0.5)
        lays.append(label("ОДИН ЧЕЛОВЕК · ДВА НОМЕРА", ko, H - 100, 36, C.WHITE, track=0.4))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_run), (c_grover, b_clev)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 82 · раздвоение · Трумэн 32-й ═════════════════════════
@scene("82")
def s82(t, dur):
    c_tru = cue("82", "Президент Трумэн", 0)
    c_togda = cue("82", "Тогда уж нумеруйте", 44)
    c_32 = cue("82", "тридцать вторым", 115)
    c_33 = cue("82", "а не тридцать третьим", 136)

    def a_split(tt, d):
        img = C.kb(dark_bg(231, (12, 12, 15)), (tt + 4) / 10.0, 0.02, 0.5, 0.5)
        pt = prez_print(21, 440, 560, "22-й президент")
        pt2 = prez_print(21, 440, 560, "24-й президент")
        lays = [V.portret_layer(pt, W * 0.38 - 220, H * 0.46, 1.0, ang=-1.5, rise=0), V.portret_layer(pt2, W * 0.38 + 260, H * 0.46, 1.0, ang=2.0, rise=0)]
        lays += schetchiki(1.0, 1.0, 24, 23, stall=True)
        lays.append(label("НОМЕРОВ 24 · ЛЮДЕЙ 23", C.seg(tt, 0.2, 0.7), H - 100, 36, C.WHITE, track=0.4))
        return C.over(img, *lays).convert("RGB")

    def b_truman(tt, d):
        img = C.kb(dark_bg(241, (12, 12, 15)), tt / max(d, 1), 0.02, 0.5, 0.5)
        pt = prez_print(31, 460, 580, "1945–1953")
        lays = [V.portret_layer(pt, W * 0.30, H * 0.5, C.seg(tt, 0.0, 0.7), ang=-2.0, rise=50)]
        kt = C.seg(tt, c_togda - c_tru, c_togda - c_tru + 1.2)
        if kt > 0:
            lays.append(fx.typed("Тогда уж нумеруйте каждый второй срок.", kt, "serif", 54, C.WHITE, W * 0.50, H * 0.40, 0.0, True, t))
        k33 = C.seg(tt, c_33 - c_tru, c_33 - c_tru + 0.5)
        k32 = C.seg(tt, c_32 - c_tru, c_32 - c_tru + 0.5)
        lays.append(C.text_layer(["33"], "head", 150, C.GREY_L, W * 0.72, H * 0.72, "ms", 0.04, a=k33))
        if k33 > 0:
            lays.append(red_line(k33, W * 0.72 - 90, W * 0.72 + 90, H * 0.72 - 50, 8))
        lays.append(C.text_layer(["32"], "head", 170, C.WHITE, W * 0.54, H * 0.72, "ms", 0.04, a=k32))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_split), (c_tru, b_truman)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 83 · счёт сбит · Обама 44 / 43 ═════════════════════════
@scene("83")
def s83(t, dur):
    c_stex = cue("83", "С тех пор счёт сбит", 0)
    c_nomerov = cue("83", "Номеров на один больше", 20)
    c_obama = cue("83", "Обама сорок четвёртый по номеру", 60)
    c_no = cue("83", "Но человек он сорок третий", 93)

    def a_words(tt, d):
        img = C.kb(dark_bg(251, (10, 10, 12)), tt / max(d, 1), 0.02, 0.5, 0.5)
        lays = [word("СЧЁТ СБИТ", C.seg(tt, 0.0, 0.4), H * 0.40, 170, "head", C.WHITE, 0.1, rise=40),
                label("НОМЕРОВ НА ОДИН БОЛЬШЕ, ЧЕМ ЛЮДЕЙ", C.seg(tt, c_nomerov - c_stex, c_nomerov - c_stex + 0.6), H * 0.56, 40, C.WHITE, track=0.3)]
        return C.over(img, *lays).convert("RGB")

    def b_run(tt, d):
        k = C.seg(tt, 0.0, max(0.5, d - 0.8))
        img = ryad(tt, 1.0, start=22, speed=21.0 / max(d - 0.8, 0.5), a=1.0)
        lays = schetchiki(k, k, 44, 43, stall=True)
        kn = C.seg(tt, c_no - c_obama, c_no - c_obama + 0.5)
        lays.append(label("ЧЕЛОВЕК ОН СОРОК ТРЕТИЙ", kn, H - 100, 36, C.WHITE, track=0.4))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_words), (c_obama, b_run)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 84 · 44-й человек — Трамп ═════════════════════════
@scene("84")
def s84(t, dur):
    c_a = cue("84", "А сорок четвёртый человек", 0)
    c_bibl = cue("84", "положивший руку на Библию", 27)
    c_tramp = cue("84", "это Дональд Трамп", 56)

    def a_tick(tt, d):
        img = C.kb(dark_bg(251, (10, 10, 12)), (tt + 5) / 12.0, 0.02, 0.5, 0.5)
        k = C.seg(tt, 0.0, 0.8)
        pt = prez_print(43, 440, 560, "44-й человек · номера 45 и 47")
        lays = schetchiki(1.0, k, 45, 44, stall=True)
        lays.append(V.portret_layer(pt, W * 0.5, H * 0.42, k, ang=0.0, rise=60))
        return C.over(img, *lays).convert("RGB")

    def b_oath(tt, d):
        img = photo_move("trump_prisyaga*.jpg", tt, d, 0.12, 0.5, 0.35)
        return C.over(img, cap("Дональд Трамп", "присяга", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_tick), (c_tramp, b_oath)], dur)
    img = fn(tt, d)
    return C.finish(flash(img, tt, 0.1, 0.3) if (t >= c_tramp and tt < 0.12) else img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 85 · присяга 2025 · два срока · 22-я поправка · я не шучу ═════════════════════════
AMEND = ["«Никто не может быть избран на должность", "президента более двух раз».", "— XXII поправка к Конституции США, 1951"]


@scene("85")
def s85(t, dur):
    c_i = cue("85", "И посмотрите что происходит", 0)
    c_dva = cue("85", "Два срока не больше", 50)
    c_pravilo = cue("85", "Это правило вписали", 71)
    c_ruzv = cue("85", "после четырёх сроков Рузвельта", 130)
    c_tramp = cue("85", "Трамп говорит о третьем", 162)
    c_otv = cue("85", "Он отвечает", 220)
    c_shuchu = cue("85", "я не шучу", 233)

    def a_oath(tt, d):
        img = photo_move("trump_prisyaga*.jpg", tt, d, 0.10, 0.6, 0.3, pan=-0.05)
        return C.over(img, K.date_tag("20 ЯНВАРЯ 2025", C.seg(tt, 0.0, 0.5), px=56), cap("Дональд Трамп", "присяга · Капитолий", None, 1.0)).convert("RGB")

    def b_amend(tt, d):
        ks = [C.seg(tt, 0.0, 0.5), C.seg(tt, 0.4, 0.9), C.seg(tt, c_pravilo - c_dva, c_pravilo - c_dva + 0.6)]
        img = page(AMEND, ks, src_k=0.0, y0=H * 0.32, px=60)
        kr = C.seg(tt, c_ruzv - c_dva, c_ruzv - c_dva + 0.7)
        if kr > 0:
            pt = prez_print(30, 340, 440, "четыре срока")
            img = C.over(img, V.portret_layer(pt, W * 0.80, H * 0.64, kr, ang=3.0, rise=50)).convert("RGB")
        return img

    def c_joke(tt, d):
        img = photo_move("trump_prisyaga*.jpg", tt, d, 0.08, 0.6, 0.3, dark=0.78, k_bw=0.9)   # присяга в темноте, не чёрный
        kt = C.seg(tt, 0.0, 0.6)
        lays = [label("ТРАМП ГОВОРИТ О ТРЕТЬЕМ СРОКЕ", kt, H * 0.34, 40, C.WHITE, track=0.3),
                label("ЖУРНАЛИСТЫ ПЕРЕСПРАШИВАЮТ", C.seg(tt, c_otv - c_tramp - 1.5, c_otv - c_tramp - 1.0), H * 0.44, 34)]
        ks = C.seg(tt, c_shuchu - c_tramp, c_shuchu - c_tramp + 0.5)
        if ks > 0:
            lays.append(word("Я НЕ ШУЧУ", ks, H * 0.64, 170, "head", C.WHITE, 0.1, rise=40))
            lays.append(label("NBC · 30 МАРТА 2025", C.seg(ks, 0.6, 1.0), H * 0.74, 30))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_oath), (c_dva, b_amend), (c_tramp, c_joke)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 86 · да здравствует король ═════════════════════════
def korona(cx, cy, k, size=120):
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    a = int(255 * C.clamp(k))
    s = size * SS
    pts = [(cx * SS - s, cy * SS + s * 0.5), (cx * SS - s, cy * SS - s * 0.3), (cx * SS - s * 0.5, cy * SS + s * 0.1), (cx * SS, cy * SS - s * 0.6),
           (cx * SS + s * 0.5, cy * SS + s * 0.1), (cx * SS + s, cy * SS - s * 0.3), (cx * SS + s, cy * SS + s * 0.5)]
    d.polygon(pts, outline=C.WHITE + (a,), width=6 * SS)
    return C.done(lay)


@scene("86")
def s86(t, dur):
    c_fev = cue("86", "Февраль двадцать пятого", 0)
    c_tri = cue("86", "Он пишет о себе три слова", 24)
    c_korol = cue("86", "Да здравствует король", 52)
    img = C.kb(dark_bg(271, (10, 10, 12)), t / max(dur, 1), 0.02, 0.5, 0.5)
    kk = C.seg(t, c_korol, c_korol + 0.8)
    lays = [K.date_tag("19 ФЕВРАЛЯ 2025", C.seg(t, c_fev, c_fev + 0.5), px=56),
            fx.typed("LONG LIVE THE KING", C.seg(t, c_tri, c_tri + 1.2), "head", 110, C.GREY_L, SAFE_X + 40, H * 0.46, 0.06, True, t),
            word("ДА ЗДРАВСТВУЕТ КОРОЛЬ", kk, H * 0.66, 120, "head", C.WHITE, 0.08, rise=40, maxw=W - 2 * SAFE_X),
            korona(W / 2, H * 0.24, C.seg(kk, 0.5, 1.0))]
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.0)


# ═════════════════════════ 87 · No Kings ═════════════════════════
NK_CITIES = ["Вашингтон", "Нью-Йорк", "Даллас", "Лос-Анджелес", "Чикаго", "Сиэтл", "Денвер", "Атланта", "Бостон"]


def usa_dots(tt, k, n=2100, seed=7):
    """точки акций по карте США (условно, внутри прямоугольника суши)"""
    img = map_base(USA, "United States of America", tt / 12.0, 0.03, 0.5, 0.5, bright=1.4)
    rng = np.random.default_rng(seed)
    m = int(n * C.clamp(k))
    lon = rng.uniform(-124, -68, n)
    lat = rng.uniform(26, 49, n)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    for i in range(m):
        x, y = USA.xy(lon[i], lat[i])
        d.ellipse([x * SS - 3 * SS, y * SS - 3 * SS, x * SS + 3 * SS, y * SS + 3 * SS], fill=C.RED + (170,))
    return C.over(img, C.done(lay)).convert("RGB")


@scene("87")
def s87(t, dur):
    c_14 = cue("87", "Четырнадцатое июня", 0)
    c_parad = cue("87", "В Вашингтоне военный парад", 68)
    c_goroda = cue("87", "А в двух тысячах городов", 97)
    c_okt = cue("87", "В октябре снова", 150)
    c_mart = cue("87", "В марте двадцать шестого", 167)
    c_imya = cue("87", "У движения короткое имя", 222)
    c_bez = cue("87", "Без королей", 248)

    def a_nyc(tt, d):
        img = photo_move("nokings_nyc*.jpg", tt, d, 0.12, 0.5, 0.45, pan=0.05)
        return C.over(img, K.date_tag("14 ИЮНЯ 2025", C.seg(tt, 0.0, 0.5), px=56), cap("Нью-Йорк", "14 июня 2025", None, C.seg(tt, 0.3, 0.8))).convert("RGB")

    def b_dallas(tt, d):
        img = photo_move("nokings_dallas*.jpg", tt, d, 0.12, 0.5, 0.45, pan=-0.05)
        return C.over(img, cap("Даллас", "14 июня 2025", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def c_map(tt, d):
        k1 = C.seg(tt, 0.0, 2.0)
        n = 2100
        txt = "2 100 ГОРОДОВ · 14 ИЮНЯ 2025"
        if tt >= c_okt - c_goroda:
            n = 2700
            txt = "2 700 · 18 ОКТЯБРЯ 2025"
        if tt >= c_mart - c_goroda:
            n = 3300
            txt = "БОЛЬШЕ 3 000 АКЦИЙ · 28 МАРТА 2026"
        img = usa_dots(tt, k1 if n == 2100 else 1.0, n=n)
        lays = [label(txt, 1.0, H - 120, 36, C.WHITE, track=0.3)]
        kb_ = C.seg(tt, c_bez - c_goroda, c_bez - c_goroda + 0.5)
        if kb_ > 0:
            lays.append(band(k=kb_))
            lays.append(word("БЕЗ КОРОЛЕЙ", kb_, H * 0.56, 150, "head", C.WHITE, 0.1, rise=40))
            lays.append(label("NO KINGS", C.seg(kb_, 0.6, 1.0), H * 0.68, 40, C.GREY_L, track=0.5))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_nyc), (c_parad, b_dallas), (c_goroda, c_map)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 88 · последний президент — конец должности? ═════════════════════════
@scene("88")
def s88(t, dur):
    c_posl = cue("88", "Последний президент", 0)
    c_konec = cue("88", "как конец страны", 40)
    c_dolzh = cue("88", "А если это конец должности", 65)
    c_200 = cue("88", "двести лет", 100)
    img = ryad(t, 1.0, start=31, speed=0.6, a=0.8)
    kd = C.seg(t, c_dolzh, c_dolzh + 0.8)
    lays = [word("ПОСЛЕДНИЙ ПРЕЗИДЕНТ", C.seg(t, c_posl, c_posl + 0.5), H * 0.14, 84, "head", C.WHITE, 0.08, rise=30),
            label("КОНЕЦ СТРАНЫ?", C.seg(t, c_konec, c_konec + 0.5), H * 0.84, 44, C.GREY_L, x=W * 0.3, track=0.4),
            label("ИЛИ КОНЕЦ ДОЛЖНОСТИ?", kd, H * 0.84, 44, C.WHITE, x=W * 0.68, track=0.4)]
    k200 = C.seg(t, c_200, c_200 + 0.5)
    if k200 > 0:
        lays.append(C.text_layer(["200 ЛЕТ · КАЖДЫЕ ЧЕТЫРЕ ГОДА"], "head_l", 30, C.GREY_L, W / 2, H * 0.92, "ms", 0.3, a=k200))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 89 · ответа нет · январь 2029 ═════════════════════════
@scene("89")
def s89(t, dur):
    c_otv = cue("89", "Ответа у нас нет", 0)
    c_srok = cue("89", "Его срок кончается", 18)
    img = ryad(t + 14, 1.0, start=31, speed=0.6, a=0.35)      # ряд президентов продолжается притушенным — без чёрного
    lays = [label("НАШ СЧЁТ", C.seg(t, 0.3, 0.8), H - 120, 30),
            word("ОТВЕТА У НАС НЕТ", C.seg(t, c_otv, c_otv + 0.5), H * 0.40, 110, "head", C.WHITE, 0.08, rise=40)]
    ks = C.seg(t, c_srok, c_srok + 1.2)
    if ks > 0:
        lays.append(fx.flip_number(["20 ЯНВАРЯ 2025", "20 ЯНВАРЯ 2029"], ks, W / 2, H * 0.66, 110, C.WHITE))
    return C.finish(C.over(img, *lays).convert("RGB"), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.0)


# ═════════════════════════ 90 · по другую сторону океана ═════════════════════════
@scene("90")
def s90(t, dur):
    c_a = cue("90", "А по другую сторону океана", 0)
    ATL = K.Okno(lon=(-110.0, 50.0), lat=(5.0, 70.0))
    u = C.seg(t, c_a, c_a + 3.5)
    img = map_base(ATL, "France", t / max(dur, 1), 0.08, 0.25 + 0.5 * u, 0.45, bright=1.4 - 0.5 * u)
    return C.finish(C.over(img, label("ТИШИНА", C.seg(t, c_a + 2.0, c_a + 2.6), H - 150, 56, C.GREY_L, track=0.6)).convert("RGB"),
                    t, dur, fi=0.0, fo=1.0, grain_k=0.03, vig=0.35)
