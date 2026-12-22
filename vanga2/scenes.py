#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Фильм «Будущее России, Украины, Америки и Европы! Все предсказания Ванги» (Ванга 2).
Блок 0 «ХУК» — сцены 01–12, блок 1 «ЧТО УЖЕ СЛУЧИЛОСЬ» — сцены 13–20.

Правила: первая минута — смена картинки каждые 1–2 с и движение в каждом кадре; фото ≤ 5 с
(дальше смена кадра или кропа); подписи поверх фото/видео белым с тенью, серый — только на
чёрном; техметок нет; мутная хроника (≤480p) не тянется на весь кадр — окно на тёмном поле;
Ванга — максимально чётко (ЧФ 720p кропом ≥1,2× со сдвигом влево: в файле логотип справа
вверху и знак сайта справа внизу). Паузы и врезки — вставки в начало сцены (timing.py).
Время фраз — через cue(): по golos.srt, а до озвучки — оценка по знакам.
"""
import glob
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

SCENES = {}


def _no_label_placeholder(label, size=(W, H)):
    """заглушка отсутствующего файла БЕЗ надписи (техметок на экране не бывает)"""
    return dark_bg(17, (18, 18, 21)).resize(size) if size != (W, H) else dark_bg(17, (18, 18, 21))


C.placeholder = _no_label_placeholder


def perevod(text, k, t, y=H - 214, px=46):
    """перевод Ольги поверх видео — белым с тенью, ярлык тоже белый (серый только на чёрном)"""
    if k <= 0:
        return []
    return [C.text_layer(["ПЕРЕВОД"], "head_l", 24, C.WHITE, SAFE_X, y - 56, "ls", 0.3, a=C.clamp(k * 3), halo=0.9),
            fx.typed(text, k, "head_r", px, C.WHITE, SAFE_X, y, 0.02, True, t)]


def scene(sid):
    def deco(fn):
        SCENES[sid] = fn
        return fn
    return deco


def cue(sid, words, chars_before=0):
    """секунда сцены, когда диктор начинает слова; без .srt — оценка: вставка + знаки до фразы × 0,064"""
    info = C.scene_info(sid)
    return C.cue(sid, words, default=info["insert"] + chars_before * 0.064)


# ── архив: нарезки без перекодирования (реальное начало — archiv/CUTS.tsv)
_cuts = None


def src(name, wanted):
    """секунда внутри куска name для секунды wanted исходника"""
    global _cuts
    if _cuts is None:
        _cuts = {}
        p = os.path.join(C.ARCHIV, "CUTS.tsv")
        if os.path.exists(p):
            for ln in open(p, encoding="utf-8").read().splitlines()[1:]:
                f = ln.split("\t")
                if len(f) >= 4:
                    try:
                        _cuts[f[0]] = float(f[3])
                    except ValueError:
                        pass
    return max(0.0, wanted - _cuts.get(name, 0.0))


_files = {}


def F(pattern):
    """файл архива по шаблону имени (ищется во всех подпапках archiv); нет — имя-заглушка"""
    if pattern in _files:
        return _files[pattern]
    hits = sorted(glob.glob(os.path.join(C.ARCHIV, "**", pattern), recursive=True))
    hits = [h for h in hits if os.path.isfile(h)]
    _files[pattern] = hits[0] if hits else os.path.join(C.ARCHIV, pattern.replace("*", ""))
    return _files[pattern]


_foto = {}


def foto(pattern):
    p = F(pattern)
    if p not in _foto:
        _foto[p] = Image.open(p).convert("RGB") if os.path.exists(p) else C.placeholder(os.path.basename(p))
    return _foto[p]


def bw(img, k=1.0):
    if k <= 0:
        return img
    a = np.asarray(img, np.float32)
    lum = a.mean(axis=2, keepdims=True)
    return Image.fromarray(np.clip(a * (1 - k) + lum * k, 0, 255).astype(np.uint8), "RGB")


def okno(frame, tt, scale=0.74, dark=0.0, push=0.03):
    """мутная хроника в окне на тёмном поле (не растягивать на весь кадр), лёгкий наезд"""
    bg = C.kb(dark_bg(13, (10, 10, 12)), tt, 0.02, 0.5, 0.5)
    s = scale * (1.0 + push * tt)
    w, h = int(W * s), int(H * s)
    fr = frame.resize((w, h), Image.LANCZOS)
    sh, pad = C.shadow_box((w, h), 40, 170)
    x, y = (W - w) // 2, (H - h) // 2
    bg = bg.convert("RGBA")
    bg.alpha_composite(sh, (x - pad, y - pad))
    bg.paste(fr, (x, y))
    img = bg.convert("RGB")
    return C.fade(img, 1 - dark) if dark > 0 else img


def photo_move(pattern, tt, d, zoom=0.10, cx=0.5, cy=0.45, k_bw=0.0, dark=0.0, pan=0.0):
    """фото с наездом/панорамой на весь кадр; pan — смещение центра за время кадра (доля)"""
    im = foto(pattern)
    u = C.clamp(tt / max(0.3, d))
    img = C.kb(im, u, zoom, C.clamp(cx + pan * u), cy)
    if k_bw > 0:
        img = bw(img, k_bw)
    if dark > 0:
        img = C.fade(img, 1 - dark)
    return img


def cap(place, date=None, source=None, k=1.0):
    return C.caption(place, date, source, k=k)


def band(y=H * 0.56, h=230, a=0.72, k=1.0):
    """тёмная полоса под крупным словом поверх светлого фото"""
    if k <= 0:
        return None
    lay = C.layer()
    ImageDraw.Draw(lay).rectangle([0, (y - h * 0.72) * SS, W * SS, (y + h * 0.28) * SS], fill=(0, 0, 0, int(255 * a * C.clamp(k))))
    return C.done(lay).filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(18))


def sum_line(text, k, y=H * 0.5, px=170, color=C.WHITE, t=0.0, click=True):
    """белая строка-сумма «1979 + 6 = 1985» набирается по знаку, по центру"""
    n = int(round(len(text) * C.clamp(k)))
    s = text[:n]
    if not s:
        return None
    return C.text_layer([s], "head", px, color, W / 2, y + px * 0.36, "ms", 0.04, a=1.0)


def digits(text, k, t, px=440, a=1.0, glow=0.6):
    return V.cifry_frame(k, t, px=px, text=text, color=C.WHITE, a=a, glow=glow, breathe=0.012)


# ── кропы архивного видео
CF = dict(zoom=1.42, cx=0.45, cy=0.24)       # «Человек и феномен» 720p: логотипы справа — срез вправо
CF_FACE = dict(zoom=1.45, cx=0.50, cy=0.42)
NOVA = dict(zoom=1.25, cx=0.5, cy=0.30)      # «Горещо» (Nova): логотип сверху слева, субтитры снизу
MV = dict(zoom=1.12, cx=0.5, cy=0.45)        # «Мир видимый и невидимый» 640×480

K.CITIES.update({"Петрич": (23.21, 41.40), "София": (23.32, 42.70), "Москва": (37.62, 55.75), "Прага": (14.42, 50.09),
                 "Манагуа": (-86.25, 12.13), "Бейрут": (35.50, 33.89), "Дели": (77.21, 28.61), "Нью-Йорк": (-74.01, 40.71),
                 "Пекин": (116.40, 39.90), "Киев": (30.52, 50.45), "Дамаск": (36.29, 33.51)})
BALKAN = K.Okno(lon=(17.5, 30.5), lat=(38.8, 46.0))
EURASIA = K.Okno(lon=(14.0, 92.0), lat=(34.0, 68.0))
WORLD = K.Okno(lon=(-110.0, 100.0), lat=(-8.0, 72.0))
UA = K.Okno(lon=(21.0, 42.6), lat=(43.6, 53.2))

CAP_CF = ("Ванга", "Петрич", "«Ванга. Человек и феномен» · Первый канал")
CAP_FE = ("Ванга", "Петрич · 1976", "фильм «Феномен» · реж. Невена Тошева")
CAP_MV = ("Ванга", None, "«Ванга. Мир видимый и невидимый» · Первый канал")
CAP_G2 = ("Ванга", None, "«Горещо» · Nova")


def map_base(okno_, hot, tt, zoom=0.05, cx=0.5, cy=0.5, bright=1.6):
    base = K.base(okno_, hot=hot)
    base = Image.fromarray(np.clip(np.asarray(base, np.float32) * bright, 0, 255).astype(np.uint8), "RGB")
    return C.kb(base, tt, zoom, cx, cy)


def rings(okno_, city, tt, n=3, color=None):
    x, y = okno_.xy(*K.CITIES[city])
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    col = color or C.RED
    for j in range(n):
        ph = (tt * 0.9 + j / n) % 1.0
        r = (10 + 150 * ph) * SS
        a = int(210 * (1 - ph))
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], outline=col + (a,), width=3 * SS)
    d.ellipse([x * SS - 9 * SS, y * SS - 9 * SS, x * SS + 9 * SS, y * SS + 9 * SS], fill=C.WHITE + (255,))
    return C.done(lay)


def dot(okno_, city, k, color=None, r=9):
    if k <= 0:
        return None
    x, y = okno_.xy(*K.CITIES[city])
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    col = (color or C.WHITE) + (int(255 * C.clamp(k)),)
    rr = r * SS * (0.6 + 0.4 * C.out_back(C.clamp(k)))
    d.ellipse([x * SS - rr, y * SS - rr, x * SS + rr, y * SS + rr], fill=col)
    glow = C.layer()
    ImageDraw.Draw(glow).ellipse([x * SS - rr * 3, y * SS - rr * 3, x * SS + rr * 3, y * SS + rr * 3], fill=(col[0], col[1], col[2], 60))
    return C.over(C.done(glow), C.done(lay))


# ═════════════════════════ 01 · 1979 · Петрич · два срока ═════════════════════════
@scene("01")
def s01(t, dur):
    c_leto = cue("01", "Лето семьдесят девятого", 0)
    c_bolg = cue("01", "Болгария", 28)
    c_gorod = cue("01", "Город Петрич", 38)
    c_slep = cue("01", "Слепая женщина", 53)
    c_shest = cue("01", "Шесть лет", 113)
    c_60 = cue("01", "И шестьдесят", 124)

    def a_1979(tt, d):
        k = C.seg(tt, 0.1, 0.9)
        return digits("1979", k, t, glow=0.5 * k)

    def b_map(tt, d):
        # остаток цифр уходит, карта Балкан наезжает на Петрич
        x, y = BALKAN.xy(*K.CITIES["Петрич"])
        img = map_base(BALKAN, "Bulgaria", tt / max(d, 0.5), 0.22, x / W, y / H)
        lays = [rings(BALKAN, "Петрич", tt),
                K.city_layer(["Петрич"], C.seg(tt, c_gorod - c_leto, c_gorod - c_leto + 0.4), okno=BALKAN, px=40),
                K.date_tag("1979", C.seg(tt, 0.1, 0.5), sub="Болгария")]
        img = C.over(img, *lays).convert("RGB")
        k0 = 1 - C.seg(tt, 0.0, 0.5)
        if k0 > 0:
            img = Image.blend(img, digits("1979", 1.0, t, a=1.0, glow=0.3), k0)
        return img

    def c_crowd(tt, d):
        u = tt
        fr = V.vanga("fe3630a", "f_fe_3630.mp4", u, src("f_fe_3630.mp4", 2201.0), push=0.0, hand=0.0, k_grade=0.8, zoom=1.0)
        img = okno(fr, u, 0.78, push=0.04)
        return C.over(img, cap(*CAP_FE, k=C.seg(u, 0.1, 0.5))).convert("RGB")

    def d_face(tt, d):
        img = V.vanga("cf145", "c_cf_0145.mp4", tt, src("c_cf_0145.mp4", 115.0), push=0.04, hand=1.5, k_grade=0.9, **CF_FACE)
        lays = [cap(*CAP_CF, k=C.seg(tt, 0.3, 0.9))]
        k6 = C.seg(tt, c_shest - c_slep, c_shest - c_slep + 0.35)
        k60 = C.seg(tt, c_60 - c_slep, c_60 - c_slep + 0.35)
        if k6 > 0:
            img = C.fade(img, 1 - 0.45 * max(k6, k60))
            lays.append(word("6", k6, H * 0.62, 360, "head", C.WHITE, 0.0, x=W * 0.36 if k60 > 0 else W / 2, rise=60))
        if k60 > 0:
            lays.append(word("60", k60, H * 0.62, 360, "head", C.WHITE, 0.0, x=W * 0.64, rise=60))
        img = C.over(img, *lays).convert("RGB")
        for k, c in ((k6, c_shest), (k60, c_60)):
            if 0 < tt - (c - c_slep) < 0.12:
                img = flash(img, tt - (c - c_slep), 0.1, 0.35)
        return img

    fn, tt, d = shots(t, [(0.0, a_1979), (c_leto, b_map), (c_gorod + 0.3, c_crowd), (c_slep + 0.9, d_face)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 02 · старые вожди уйдут ═════════════════════════
VOZHDI = [("*rezhnev*.jpg", "БРЕЖНЕВ · 1982"), ("*andropov*.jpg", "АНДРОПОВ · 1984"), ("*chernenko*.jpg", "ЧЕРНЕНКО · 1985")]


@scene("02")
def s02(t, dur):
    c_cherez = cue("02", "Через шесть лет", 0)
    c_starye = cue("02", "Старые вожди", 50)
    c_pridut = cue("02", "Придут новые", 70)

    def a_face(tt, d):
        img = V.vanga("cf145b", "c_cf_0145.mp4", tt, src("c_cf_0145.mp4", 119.0), push=0.03, hand=1.5, k_grade=0.9, **CF_FACE)
        kw = C.seg(tt, c_cherez + 0.05, c_cherez + 0.5)
        if kw > 0:
            img = C.fade(img, 1 - 0.3 * kw)
        return C.over(img, label("ЧЕРЕЗ ШЕСТЬ ЛЕТ", kw, H * 0.5, 56, C.WHITE, track=0.3)).convert("RGB")

    def b_tribuna(tt, d):
        pat = "*tribuna*.jpg" if os.path.exists(F("*tribuna*.jpg")) else "*rezhnev*.jpg"
        img = photo_move(pat, tt, d, 0.18, 0.5, 0.35, k_bw=1.0)
        return C.over(img, cap("Трибуна Мавзолея", "Москва · ноябрь 1982", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def c_vozhdi(tt, d):
        step = max(0.7, (d - 0.2) / 3)
        i = min(2, int(tt / step))
        u = (tt - i * step) / step
        pat, txt = VOZHDI[i]
        img = photo_move(pat, u * step, step, 0.12, 0.5, 0.30, k_bw=C.seg(u, 0.35, 0.95))
        img = C.fade(img, 1 - 0.5 * C.seg(u, 0.55, 1.0))
        lays = [label(txt, C.seg(u, 0.1, 0.4), H - 150, 44, C.WHITE, track=0.3)]
        img = C.over(img, *lays).convert("RGB")
        return flash(img, u * step, 0.08, 0.3)

    fn, tt, d = shots(t, [(0.0, a_face), (c_starye, b_tribuna), (c_starye + 1.3, c_vozhdi)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.25)


# ═════════════════════════ 03 · 1979 + 6 = 1985 · Горбачёв ═════════════════════════
@scene("03")
def s03(t, dur):
    c_prohodit = cue("03", "Проходит шесть лет", 0)
    c_mart = cue("03", "Март восемьдесят пятого", 20)
    c_kreml = cue("03", "В Кремль входит", 45)

    def a_sum(tt, d):
        img = black()
        k = C.seg(tt, 0.0, 0.6)
        img = C.over(img, sum_line("1979 + 6 = 1985", k, H * 0.5, 170, t=t)).convert("RGB")
        return img

    def b_gorb(tt, d):
        if tt < 1.6:
            fr = V.vanga("g88", "hronika/gorbachev_moscow_1988.webm", tt, 2.0, push=0.04, hand=1.0, k_grade=0.85, zoom=1.15, cx=0.5, cy=0.4)
            img = C.over(fr, cap("Горбачёв", "Кремль · 1988", None, C.seg(tt, 0.2, 0.6))).convert("RGB")
            return img
        u = tt - 1.6
        img = photo_move("gorbachev_1985*.jpg", u, max(0.5, d - 1.6), 0.10, 0.5, 0.22)
        return C.over(img, cap("Михаил Горбачёв", "11 марта 1985", "избран генеральным секретарём", C.seg(u, 0.1, 0.6)),
                      K.date_tag("1985", C.seg(u, 0.0, 0.4))).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_sum), (c_mart, b_gorb)], dur)
    img = fn(tt, d)
    if tt < 0.25 and t > c_mart:
        img = flash(img, tt, 0.1, 0.3)
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 04 · второй срок · трижды · старая Россия ═════════════════════════
@scene("04")
def s04(t, dur):
    c_vtoroy = cue("04", "Второй срок", 0)
    c_trizhdy = cue("04", "повторила трижды", 38)
    c_cherez = cue("04", "Через шестьдесят лет", 57)
    c_star = cue("04", "вернётся старая Россия", 78)

    def a_pause(tt, d):
        a = 1 - C.seg(tt, 0.2, 1.3)
        return digits("1985", 1.0, t, a=a, glow=0.3 * a) if a > 0 else black()

    def b_vanga(tt, d):
        img = V.vanga("cf4935", "c_cf_4825.mp4", tt, src("c_cf_4825.mp4", 2935.0), push=0.04, hand=1.5, k_grade=0.9, **CF)
        lays = [cap(*CAP_CF, k=C.seg(tt, 0.2, 0.7))]
        kt = C.seg(tt, c_trizhdy - c_vtoroy, c_trizhdy - c_vtoroy + 0.9)
        if kt > 0:
            img = C.fade(img, 1 - 0.4 * kt)
            lay = C.layer()
            dd = ImageDraw.Draw(lay)
            for i in range(3):
                ki = C.seg(kt, i / 3, i / 3 + 0.3)
                if ki > 0:
                    x = (W * 0.42 + i * 100) * SS
                    y0, y1 = (H * 0.38) * SS, (H * 0.38 + 220 * ki) * SS
                    dd.rectangle([x, y0, x + 14 * SS, y1], fill=C.WHITE + (255,))
            lays.append(C.done(lay))
            lays.append(label("ТРИЖДЫ", C.seg(kt, 0.8, 1.0), H * 0.68, 60, C.WHITE, track=0.4))
        return C.over(img, *lays).convert("RGB")

    def c_lavra(tt, d):
        img = photo_move("lavra_troickiy*.jpg", tt, d, 0.14, 0.5, 0.35, pan=0.08)
        return C.over(img, cap("Троице-Сергиева лавра", None, None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def d_pole(tt, d):
        img = photo_move("zima_russia2*.jpg", tt, d, 0.12, 0.45, 0.5, pan=0.1)
        return C.over(img, label("ПО КНИГЕ СИДОРОВА", C.seg(tt, 0.3, 0.8), H - 120, 30, C.WHITE)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_pause), (c_vtoroy, b_vanga), (c_cherez, c_lavra), (c_star, d_pole)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 05 · 1979 + 60 = 2039 ═════════════════════════
@scene("05")
def s05(t, dur):
    c_etot = cue("05", "Этот срок", 0)

    def a_sum(tt, d):
        k = C.seg(tt, 0.1, 1.4)
        return C.over(black(), sum_line("1979 + 60 = 2039", k, H * 0.5, 170, t=t)).convert("RGB")

    def b_2039(tt, d):
        # сумма тает, остаётся «2039» крупно и дышит
        a_sum_ = 1 - C.seg(tt, 0.0, 0.6)
        img = digits("2039", 1.0, t, a=C.seg(tt, 0.1, 0.7), glow=0.9)
        if a_sum_ > 0:
            lay = sum_line("1979 + 60 = 2039", 1.0, H * 0.5, 170)
            img = C.over(img, C.alpha(lay, a_sum_)).convert("RGB")
        return C.over(img, label("ЭТОТ СРОК ЕЩЁ НЕ ВЫШЕЛ", C.seg(tt, 0.8, 1.3), H * 0.5 + 300, 32)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_sum), (c_etot - 0.2, b_2039)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.04, vig=0.0)


# ═════════════════════════ 06 · почему считают · Прага ═════════════════════════
@scene("06")
def s06(t, dur):
    c_pochemu = cue("06", "Почему её сроки", 0)
    c_vnachale = cue("06", "В начале шестьдесят восьмого", 39)
    c_praga = cue("06", "Прага", 103)

    def a_dim(tt, d):
        a = 1 - 0.75 * C.seg(tt, 0.0, 1.8)
        return digits("2039", 1.0, t, a=a, glow=0.3 * a)

    def b_laugh(tt, d):
        fr = V.vanga("mv1855", "m_mv_1855.mp4", tt, src("m_mv_1855.mp4", 1140.0), push=0.0, hand=1.2, k_grade=0.9, **MV)
        img = okno(fr, tt, 0.80, push=0.03)
        lays = [cap(*CAP_MV, k=C.seg(tt, 0.3, 0.8))]
        k68 = C.seg(tt, c_vnachale - c_pochemu, c_vnachale - c_pochemu + 0.5)
        lays.append(K.date_tag("1968", k68))
        return C.over(img, *lays).convert("RGB")

    def c_praga_(tt, d):
        img = black()
        k = C.seg(tt, 0.0, 0.3)
        img = C.over(img, word("ПРАГА", k, H * 0.56, 230, "head", C.WHITE, 0.08, rise=50)).convert("RGB")
        return flash(img, tt, 0.1, 0.4)

    fn, tt, d = shots(t, [(0.0, a_dim), (c_pochemu, b_laugh), (c_praga, c_praga_)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 07 · Ванга: помните Прагу (Горещо 2, Ольга) ═════════════════════════
OLGA_1 = "Голос сказал мне: запомните Прагу. Запомните, что там будет."


@scene("07")
def s07(t, dur):
    img = V.vanga("g2_3050", "v2_g2_3050.mp4", t, src("v2_g2_3050.mp4", 1862.0), push=0.03, hand=1.5, k_grade=0.85, **NOVA)
    k_tr = C.seg(t, 5.8, 10.2)
    lays = [cap(*CAP_G2, k=C.seg(t, 0.4, 1.0)), V.golos_okno("07", t, C.seg(t, 0.2, 0.8))] + perevod(OLGA_1, k_tr, t)
    img = C.over(img, *lays).convert("RGB")
    return C.finish(img, t, dur, fi=0.3, fo=0.3, grain_k=0.035, vig=0.25)


# ═════════════════════════ 08 · в Прагу вошли танки ═════════════════════════
@scene("08")
def s08(t, dur):
    c_praga = cue("08", "В августе в Прагу", 0)
    c_tanki = cue("08", "вошли танки", 18)

    def a_t1(tt, d):
        img = photo_move("10_Soviet_Invasion*.jpg", tt, d, 0.28, 0.45, 0.55, k_bw=0.0)
        return C.over(img, K.date_tag("21 АВГУСТА 1968", C.seg(tt, 0.1, 0.5), px=56),
                      cap("Прага", "август 1968", None, C.seg(tt, 0.2, 0.6))).convert("RGB")

    def b_t2(tt, d):
        pat = "praga_1968_b*.jpg" if os.path.exists(F("praga_1968_b*.jpg")) else "10_Soviet_Invasion*.jpg"
        img = photo_move(pat, tt, d, 0.22, 0.62, 0.35, pan=-0.08) if pat.startswith("praga") else \
            photo_move(pat, tt, d, 0.30, 0.70, 0.30, pan=-0.12, k_bw=0.0)
        img = C.over(img, K.date_tag("21 АВГУСТА 1968", 1.0, px=56), cap("Прага", "август 1968", None, 1.0)).convert("RGB")
        return flash(img, tt, 0.08, 0.3)

    fn, tt, d = shots(t, [(0.0, a_t1), (max(c_tanki + 0.6, 1.6), b_t2)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.04, vig=0.3)


# ═════════════════════════ 09 · «Ещё Сирия не пала» · 29 августа 2013 ═════════════════════════
V.SHOTS["fontanka"] = ("shot_fontanka2013.png", "ФОНТАНКА.РУ", "29 августа 2013",
                       "Ванга: «Ещё Сирия не пала»",
                       "Если завтра, как говорила Ванга, Сирия падёт, то и всему миру недолго осталось.")
V.SHOT_VIEW["fontanka"] = (760, 700)
V.SHOTS["forum"] = ("shot_forum2004.png", "ФОРУМ «ЛИРИК»", "11 ноября 2004", "44 президент",
                    "По поводу предсказаний о том что последним президентом США будет 44 президент и он будет черным.")
V.SHOT_VIEW["forum"] = (420, 520)
# абзац «Ещё Сирия не пала» на снимке Фонтанки (пиксели снимка 2160×7500)
FONT_PARA = (500, 1500, 1580, 1830)
FONT_LINE = (1130, 1715, 1420, 1755)


def shot_para(name, box, line, k_zoom, k_line, tt):
    """фрагмент снимка страницы: абзац крупно на тёмном поле, красная черта под нужной строкой"""
    im = V.shot_img(name)
    bg = C.kb(dark_bg(23, (14, 14, 17)), tt / 8.0, 0.03, 0.5, 0.5)
    if im is None:
        return bg
    x0, y0, x1, y1 = box
    crop = im.crop(box)
    sc = (W - 2 * SAFE_X - 120) / (x1 - x0) * (0.92 + 0.08 * C.clamp(k_zoom))
    cw, ch = int((x1 - x0) * sc), int((y1 - y0) * sc)
    crop = crop.resize((cw, ch), Image.LANCZOS)
    px, py = (W - cw) // 2, int(H * 0.46) - ch // 2
    sh, pad = C.shadow_box((cw, ch), 36, 170)
    bg = bg.convert("RGBA")
    bg.alpha_composite(sh, (px - pad, py - pad))
    bg.paste(crop, (px, py))
    img = bg.convert("RGB")
    lx0, ly0, lx1, ly1 = line
    ux0, ux1, uy = px + (lx0 - x0) * sc, px + (lx1 - x0) * sc, py + (ly1 - y0) * sc + 4
    return C.over(img, red_line(k_line, ux0 - 6, ux1 + 6, uy, 6)).convert("RGB")


@scene("09")
def s09(t, dur):
    c_etu = cue("09", "А эту фразу", 0)
    c_god = cue("09", "в две тысячи тринадцатом", 42)
    c_quote = cue("09", "Ещё Сирия не пала", 72)

    def a_card(tt, d):
        img = C.kb(dark_bg(21, (14, 14, 17)), tt / max(d, 0.5), 0.03, 0.5, 0.5)
        k = C.seg(tt, 0.1, 0.9)
        kk = C.out_cubic(k)
        card = V.page_card("fontanka")
        lay = V.card_layer(card, W * 0.5 + (1 - kk) * W * 0.5, H * 0.5, scale=0.86 + 0.1 * kk, tilt=-0.5 * (1 - kk), rot=-1.5, a=min(1.0, k * 2))
        img = C.over(img, lay).convert("RGB")
        kd = C.seg(tt, 0.9, 1.4)
        if kd > 0:
            img = C.fade(img, 1 - 0.35 * kd)
            img = C.over(img, word("29 АВГУСТА 2013", kd, H * 0.56, 130, "head", C.WHITE, 0.06, rise=40)).convert("RGB")
        return img

    def b_zoom(tt, d):
        kq = C.seg(tt, c_quote - c_etu, c_quote - c_etu + 0.7)
        img = shot_para("fontanka", FONT_PARA, FONT_LINE, C.seg(tt, 0.0, d), kq, t)
        lays = [label("ФОНТАНКА.РУ · 29 АВГУСТА 2013", C.seg(tt, 0.1, 0.5), 130, 30, C.WHITE),
                label("НАПЕЧАТАНО В 2013 ГОДУ", C.seg(tt, c_god - c_etu, c_god - c_etu + 0.4), 175, 30),
                word("«ЕЩЁ СИРИЯ НЕ ПАЛА»", C.seg(kq, 0.5, 1.0), H - 140, 84, "head", C.WHITE, 0.04, rise=30)]
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_card), (c_etu, b_zoom)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.3)


# ═════════════════════════ 10 · Дамаск пал ═════════════════════════
@scene("10")
def s10(t, dur):
    c_vosm = cue("10", "Восьмого декабря", 0)
    c_pal = cue("10", "Дамаск пал", 50)

    def a_portret(tt, d):
        img = photo_move("damask_portret*.jpg", tt, d, 0.16, 0.5, 0.45)
        return C.over(img, cap("Дамаск", "декабрь 2024", None, C.seg(tt, 0.2, 0.7))).convert("RGB")

    def b_crowd(tt, d):
        img = photo_move("damask_sirijcy*.jpg", tt, d, 0.14, 0.5, 0.45, pan=0.06)
        kd = C.seg(tt, 0.0, 0.5)
        lays = [K.date_tag("8 ДЕКАБРЯ 2024", kd, px=56), cap("Дамаск", "8 декабря 2024", None, 1.0)]
        kp = C.seg(tt, c_pal - c_vosm - 0.3, c_pal - c_vosm + 0.3)
        if kp > 0:
            img = C.fade(img, 1 - 0.35 * kp)
            lays.append(word("ДАМАСК ПАЛ", kp, H * 0.55, 150, "head", C.WHITE, 0.08, rise=40))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_portret), (c_vosm + 0.3, b_crowd)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 11 · сегодня соберём всё (монтаж по слову) ═════════════════════════
def stopki(k_left, k_right, k_cards=0.0, y=H * 0.5):
    """две стопки: слева «РАССКАЗАНО ПОСЛЕ», справа «НАПЕЧАТАНО ДО»"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    cw, ch = 520, 300
    for side, k, txt, n in ((-1, k_left, "РАССКАЗАНО ПОСЛЕ", 7), (1, k_right, "НАПЕЧАТАНО ДО", 3)):
        if k <= 0:
            continue
        cx = W / 2 + side * 420
        a = int(255 * C.clamp(k))
        for i in range(int(n * C.clamp(k_cards)) if k_cards > 0 else 0):
            yy = y + 60 - i * 20
            d.rectangle([(cx - cw / 2 + 12) * SS, (yy - ch / 2 + 12) * SS, (cx + cw / 2 - 12) * SS, (yy + ch / 2 - 12) * SS],
                        fill=(214, 208, 196, a), outline=(120, 116, 110, a), width=2 * SS)
        d.rectangle([(cx - cw / 2) * SS, (y - ch / 2 + 60) * SS, (cx + cw / 2) * SS, (y + ch / 2 + 60) * SS],
                    outline=C.GREY_L + (a,), width=3 * SS)
    lays = [C.done(lay)]
    for side, k, txt in ((-1, k_left, "РАССКАЗАНО ПОСЛЕ"), (1, k_right, "НАПЕЧАТАНО ДО")):
        if k > 0:
            lays.append(C.text_layer([txt], "head", 40, C.WHITE, W / 2 + side * 420, y - 130, "ms", 0.2, a=k))
    return C.over(*lays) if len(lays) > 1 else lays[0]


STOPKA_L = [("gorbachev_1985*.jpg", "Горбачёв · книга 1992"), ("Yeltsin_1996_portrait*.jpg", "сердце Ельцина · 2008"), ("zelensky*.jpg", "Украина · 2019"),
            ("indira_gandhi*.jpg", "Индира Ганди · ?"), ("10_Soviet_Invasion*.jpg", "Прага · записано позже")]
STOPKA_R = [("shot_fontanka2013.png", "Сирия · 2013"), ("putin_si_modi*.jpg", "три страны · 1992"), ("sidorov_*oblozhka*.jpg", "слава Владимира · 1992")]


def stopki_rich(tt, kl, kr, k_cards=1.0, y=H * 0.52):
    """две стопки с реальными миниатюрами: слева «РАССКАЗАНО ПОСЛЕ», справа «НАПЕЧАТАНО ДО»"""
    lays = []
    for side, k, items in ((-1, kl, STOPKA_L), (1, kr, STOPKA_R)):
        if k <= 0:
            continue
        cx = W / 2 + side * 440
        n = len(items)
        for i, (pat, sub) in enumerate(items):
            ki = C.seg(k_cards, i / n, i / n + 1.0 / n)
            if ki <= 0:
                continue
            kk = C.out_cubic(ki)
            try:
                pt = V.portret(os.path.relpath(F(pat), C.ARCHIV), 300, 230, [sub], bw=False, cy_crop=0.3)
            except Exception:
                continue
            lays.append(V.portret_layer(pt, cx + side * (1 - kk) * 400 + (i - n / 2) * 14, y + 40 - i * 26 - (1 - kk) * 200, 1.0, ang=side * (2.5 - i * 1.2), rise=0, a=min(1.0, ki * 2)))
        lays.append(C.text_layer(["РАССКАЗАНО ПОСЛЕ" if side < 0 else "НАПЕЧАТАНО ДО"], "head", 40, C.WHITE, cx, y - 200, "ms", 0.2, a=k))
    return lays


@scene("11")
def s11(t, dur):
    c_seg = cue("11", "Сегодня соберём", 0)
    c_ros = cue("11", "Россия и человек в Кремле", 70)
    c_ukr = cue("11", "Украина", 98)
    c_ame = cue("11", "Америка", 107)
    c_evr = cue("11", "Европа", 116)
    c_otd = cue("11", "А в конце отделим", 124)
    c_perv = cue("11", "Первых мало", 195)
    c_odno = cue("11", "И одно из них", 230)

    def a_black(tt, d):
        return black()

    def b_vanga(tt, d):
        img = V.vanga("cf4912", "c_cf_4825.mp4", tt, src("c_cf_4825.mp4", 2945.0), push=0.04, hand=1.5, k_grade=0.9, **CF)
        return C.over(img, cap(*CAP_CF, k=C.seg(tt, 0.3, 0.8))).convert("RGB")

    def c_kreml(tt, d):
        img = photo_move("kremlin_night*.jpg", tt, d, 0.14, 0.5, 0.5, dark=0.2)
        return C.over(img, band(k=C.seg(tt, 0.0, 0.3)), word("РОССИЯ", C.seg(tt, 0.0, 0.3), H * 0.56, 150, "head", C.WHITE, 0.1, rise=40)).convert("RGB")

    def d_ukr(tt, d):
        img = map_base(UA, "Ukraine", tt / max(d, 0.5), 0.06)
        k = C.seg(tt, 0.0, 0.5)
        lay = C.layer()
        dd = ImageDraw.Draw(lay)
        dd.rectangle([(W / 2 - 4) * SS, 0, (W / 2 + 4) * SS, H * SS * k], fill=C.WHITE + (230,))
        return C.over(img, C.done(lay), band(k=C.seg(tt, 0.1, 0.4)), word("УКРАИНА", C.seg(tt, 0.1, 0.4), H * 0.56, 150, "head", C.WHITE, 0.1, rise=40)).convert("RGB")

    def e_ame(tt, d):
        img = photo_move("kapitoliy*.jpg", tt, d, 0.14, 0.5, 0.3, dark=0.2)
        return C.over(img, band(k=C.seg(tt, 0.0, 0.3)), word("АМЕРИКА", C.seg(tt, 0.0, 0.3), H * 0.56, 150, "head", C.WHITE, 0.1, rise=40)).convert("RGB")

    def f_evr(tt, d):
        img = photo_move("evropa_pustye_ulicy*.jpg", tt, d, 0.10, 0.5, 0.5, pan=0.1, dark=0.25)
        return C.over(img, band(k=C.seg(tt, 0.0, 0.3)), word("ЕВРОПА", C.seg(tt, 0.0, 0.3), H * 0.56, 150, "head", C.WHITE, 0.1, rise=40)).convert("RGB")

    def g_stopki(tt, d):
        img = C.kb(dark_bg(31, (12, 12, 15)), tt / max(d, 0.5), 0.03, 0.5, 0.5)
        kl = C.seg(tt, 0.0, 0.4)
        kr = C.seg(tt, 0.3, 0.7)
        kc = C.seg(tt, 0.2, min(d, 4.5))
        lays = stopki_rich(tt, kl, kr, kc)
        kp = C.seg(tt, c_perv - c_otd, c_perv - c_otd + 0.5)
        lays.append(label("ПЕРВЫХ МАЛО · НО ОНИ ЕСТЬ", kp, H - 110, 36, C.WHITE, track=0.3))
        return C.over(img, *lays).convert("RGB")

    def h_2039(tt, d):
        k = C.seg(tt, 0.0, 0.8)
        img = digits("2039", k, t, a=1.0, glow=0.9)
        return C.over(img, label("ОДНО ИЗ НИХ ЕЩЁ ВПЕРЕДИ", C.seg(tt, 0.9, 1.4), H * 0.5 + 300, 32)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_black), (c_seg, b_vanga), (c_ros, c_kreml), (c_ukr, d_ukr), (c_ame, e_ame),
                          (c_evr, f_evr), (c_otd, g_stopki), (c_odno, h_2039)], dur)
    img = fn(tt, d)
    if tt < 0.12 and t > c_ros:
        img = flash(img, tt, 0.1, 0.3)
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 12 · титр названия ═════════════════════════
TITLE = ["БУДУЩЕЕ РОССИИ, УКРАИНЫ,", "АМЕРИКИ И ЕВРОПЫ!", "ВСЕ ПРЕДСКАЗАНИЯ ВАНГИ"]


@scene("12")
def s12(t, dur):
    a = 1 - C.seg(t, 0.0, 1.5)
    img = digits("2039", 1.0, t, a=a, glow=0.5 * a) if a > 0 else black()
    lays = []
    for i, ln in enumerate(TITLE):
        k = C.seg(t, 2.0 + i * 0.7, 2.6 + i * 0.7)
        px = 96 if i < 2 else 76
        col = C.WHITE if i < 2 else C.GREY_L
        lays.append(word(ln, k, H * 0.40 + i * 120, px, "head", col, 0.08, rise=30, maxw=W - 2 * SAFE_X))
    lays.append(red_line(C.seg(t, 4.2, 4.9), W / 2 - 120, W / 2 + 120, H * 0.40 + 2 * 120 + 50, 4))
    img = C.over(img, *lays).convert("RGB")
    return C.finish(img, t, dur, fi=0.0, fo=0.3, grain_k=0.03, vig=0.0)


# ═════════════════════════ 13 · титр УЖЕ СЛУЧИЛОСЬ · карта точек ═════════════════════════
TOCHKI = ["Прага", "Манагуа", "Бейрут", "Дели", "Нью-Йорк"]


def world_dots(tt, ks, hot="Russia", glow_ru=0.0, dim=1.0):
    img = map_base(WORLD, hot, tt / 12.0, 0.03, 0.5, 0.5, bright=1.4)
    lays = [dot(WORLD, c, k) for c, k in zip(TOCHKI, ks)]
    lays += [K.city_layer([c], C.seg(k, 0.5, 1.0), okno=WORLD, px=28) for c, k in zip(TOCHKI, ks) if k > 0.5]
    img = C.over(img, *lays).convert("RGB")
    if glow_ru > 0:
        hot_img = map_base(WORLD, "Russia", tt / 12.0, 0.03, 0.5, 0.5, bright=2.6)
        img = Image.blend(img, hot_img, 0.6 * glow_ru)
    return C.fade(img, dim) if dim < 1 else img


@scene("13")
def s13(t, dur):
    c_nach = cue("13", "Начнём с того", 0)

    def a_title(tt, d):
        return C.act_title("1", "Уже случилось", tt, 1.5)

    def b_dots(tt, d):
        ks = [C.seg(tt, 0.1 + i * 0.25, 0.4 + i * 0.25) for i in range(5)]
        return world_dots(tt, ks)

    def c_vanga(tt, d):
        fr = V.vanga("fe400", "f_fe_0400.mp4", tt, src("f_fe_0400.mp4", 245.0), push=0.0, hand=0.0, k_grade=0.8, zoom=1.0)
        img = okno(fr, tt, 0.78, push=0.04)
        return C.over(img, cap(*CAP_FE, k=C.seg(tt, 0.3, 0.8)),
                      label("ЧУЖИЕ ВОЙНЫ", C.seg(tt, 1.2, 1.7), H - 150, 44, C.WHITE, track=0.3)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_title), (1.5, b_dots), (c_nach + 0.4, c_vanga)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.2)


# ═════════════════════════ 14 · Прага ═════════════════════════
@scene("14")
def s14(t, dur):
    c_praga = cue("14", "Прага", 0)
    c_pomnite = cue("14", "Помните Прагу", 118)
    c_vnoch = cue("14", "В ночь на", 133)

    def a_vanga(tt, d):
        img = V.vanga("g2b", "v2_g2_3050.mp4", tt, src("v2_g2_3050.mp4", 1856.0), push=0.03, hand=1.5, k_grade=0.85, **NOVA)
        return C.over(img, cap(*CAP_G2, k=C.seg(tt, 0.3, 0.8)),
                      label("ПО РАССКАЗУ ПЛЕМЯННИЦЫ ВАНГИ", C.seg(tt, 1.0, 1.5), H - 150, 30, C.WHITE)).convert("RGB")

    def b_word(tt, d):
        img = black()
        return C.over(img, word("ПОМНИТЕ ПРАГУ", C.seg(tt, 0.0, 0.4), H * 0.56, 150, "head", C.WHITE, 0.08, rise=40)).convert("RGB")

    def c_tanks(tt, d):
        step = max(1.6, d / 2)
        i = min(1, int(tt / step))
        u = tt - i * step
        pat = "10_Soviet_Invasion*.jpg" if (i == 0 or not os.path.exists(F("praga_1968_b*.jpg"))) else "praga_1968_b*.jpg"
        img = photo_move(pat, u, step, 0.2 if i == 0 else 0.3, 0.45 if i == 0 else 0.7, 0.5 if i == 0 else 0.3, pan=-0.05 if i == 0 else -0.1)
        kd = C.seg(tt, c_vnoch - c_pomnite - 0.6, c_vnoch - c_pomnite)
        return C.over(img, K.date_tag("21 АВГУСТА 1968", kd, px=56), cap("Прага", "август 1968", None, 1.0),
                      label("ПО РАССКАЗУ ПЛЕМЯННИЦЫ ВАНГИ", 1.0, H - 150, 30, C.WHITE)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_vanga), (c_pomnite, b_word), (c_pomnite + 0.6, c_tanks)], dur)
    img = fn(tt, d)
    if t < c_pomnite:
        img = C.over(img, V.golos_okno("14", t, C.seg(t, 0.2, 0.7) * (1 - C.seg(t, c_pomnite - 0.4, c_pomnite)), y=H - 230)).convert("RGB")
    return C.finish(img, t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 15 · Никарагуа ═════════════════════════
def years_bar(y0, y1, k, y=H - 220, a0=1960, a1=2000):
    """красная полоса лет y0–y1 на тонкой шкале a0–a1"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    x0, x1 = SAFE_X + 80, W - SAFE_X - 80
    d.rectangle([x0 * SS, y * SS, x1 * SS, (y + 2) * SS], fill=C.GREY2 + (255,))
    u0 = (y0 - a0) / (a1 - a0)
    u1 = (y1 - a0) / (a1 - a0)
    xa = x0 + (x1 - x0) * u0
    xb = xa + (x1 - x0) * (u1 - u0) * C.clamp(k)
    d.rectangle([xa * SS, (y - 5) * SS, xb * SS, (y + 7) * SS], fill=C.RED + (255,))
    f = C.font("head_l", 26 * SS)
    C.tracked(d, xa * SS, (y - 16) * SS, str(y0), f, C.WHITE + (255,), 0.1, "ls")
    if k >= 1:
        C.tracked(d, xb * SS, (y - 16) * SS, str(y1), f, C.WHITE + (255,), 0.1, "rs")
    return C.done(lay)


@scene("15")
def s15(t, dur):
    c_nik = cue("15", "Никарагуа", 0)
    c_gost = cue("15", "Высокому гостю", 30)
    c_voyna = cue("15", "Гражданская война", 90)

    def a_map(tt, d):
        ks = [1.0, C.seg(tt, 0.0, 0.4), 0, 0, 0]
        img = world_dots(tt, ks)
        return C.over(img, rings(WORLD, "Манагуа", tt), K.date_tag("1978", C.seg(tt, 0.2, 0.6))).convert("RGB")

    def b_foto(tt, d):
        if os.path.exists(F("*icarag*.jpg")):
            img = photo_move("*icarag*.jpg", tt, d, 0.14, 0.5, 0.4, pan=0.05)
        else:
            img = C.over(world_dots(tt + 2.0, [1.0, 1.0, 0, 0, 0]), rings(WORLD, "Манагуа", tt)).convert("RGB")
        lays = [cap("Никарагуа", "1979", None, C.seg(tt, 0.2, 0.7)),
                label("ТАК ПЕРЕСКАЗЫВАЮТ", C.seg(tt, 0.6, 1.0), H - 150, 30, C.WHITE)]
        kb_ = C.seg(tt, c_voyna - c_gost, c_voyna - c_gost + 1.2)
        if kb_ > 0:
            img = C.fade(img, 1 - 0.4 * C.clamp(kb_ * 2))
            lays.append(years_bar(1978, 1990, kb_))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_map), (c_gost, b_foto)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 16 · Ливан ═════════════════════════
@scene("16")
def s16(t, dur):
    c_livan = cue("16", "Ливан", 0)
    c_nebo = cue("16", "почернеет небо", 60)
    c_shestogo = cue("16", "Шестого июня", 97)
    c_dym = cue("16", "Бейрут в дыму", 155)

    def a_map(tt, d):
        ks = [1.0, 1.0, C.seg(tt, 0.0, 0.4), 0, 0]
        img = world_dots(tt, ks)
        return C.over(img, rings(WORLD, "Бейрут", tt), K.date_tag("1981", C.seg(tt, 0.2, 0.6))).convert("RGB")

    def b_green(tt, d):
        img = photo_move("livan_beirut_green*.jpg", tt, d, 0.14, 0.5, 0.45)
        kd = C.seg(tt, 0.0, 0.8)
        img = C.fade(img, 1 - 0.35 * kd)   # «почернеет небо» — кадр темнеет
        return C.over(img, cap("Бейрут", "1982", None, C.seg(tt, 0.2, 0.7)),
                      label("ТАК ПЕРЕСКАЗЫВАЮТ", C.seg(tt, 0.4, 0.9), H - 150, 30, C.WHITE)).convert("RGB")

    def c_army(tt, d):
        img = photo_move("livan_beirut_army*.jpg", tt, d, 0.16, 0.5, 0.45, pan=0.06)
        return C.over(img, K.date_tag("6 ИЮНЯ 1982", C.seg(tt, 0.0, 0.5), px=56),
                      cap("Бейрут", "июнь 1982", None, 1.0)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_map), (min(c_nebo - 0.8, c_livan + 1.6), b_green), (c_shestogo, c_army)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 17 · Индира Ганди · платье ═════════════════════════
SAFFRON = (232, 132, 24)


def saffron(k, y_from=1.0):
    """шафрановая заливка поднимается снизу"""
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    y = H * (1 - C.clamp(k) * y_from)
    d.rectangle([0, y * SS, W * SS, H * SS], fill=SAFFRON + (150,))
    return C.done(lay)


@scene("17")
def s17(t, dur):
    c_ind = cue("17", "Индия", 0)
    c_vizhu = cue("17", "Вижу платье", 50)
    c_oranzh = cue("17", "Оранжево-жёлтое", 63)
    c_pogubit = cue("17", "Оно её погубит", 80)

    def a_map(tt, d):
        ks = [1.0, 1.0, 1.0, C.seg(tt, 0.0, 0.4), 0]
        img = world_dots(tt, ks)
        return C.over(img, rings(WORLD, "Дели", tt)).convert("RGB")

    def b_indira(tt, d):
        img = C.kb(dark_bg(41, (12, 12, 15)), tt / max(d, 0.5), 0.03, 0.5, 0.5)
        pt = V.portret(os.path.relpath(F("indira_gandhi*.jpg"), C.ARCHIV), 520, 680, ["Индира Ганди", "премьер-министр Индии"], bw=True, cy_crop=0.18)
        k = C.seg(tt, 0.0, 0.6)
        img = C.over(img, V.portret_layer(pt, W * 0.30, H * 0.5, k, ang=-2.0, rise=50)).convert("RGB")
        ks = [C.seg(tt, c_vizhu - c_ind + 0.1 - 0.8, c_vizhu - c_ind + 0.6 - 0.8),
              C.seg(tt, c_oranzh - c_ind - 0.8, c_oranzh - c_ind + 0.5 - 0.8),
              C.seg(tt, c_pogubit - c_ind - 0.8, c_pogubit - c_ind + 0.5 - 0.8)]
        lays = [fx.typed(ln, k_, "serif", 70, C.WHITE, W * 0.52, H * 0.40 + i * 110, 0.0, False, t)
                for i, (ln, k_) in enumerate(zip(["Вижу платье.", "Оранжево-жёлтое.", "Оно её погубит."], ks)) if k_ > 0]
        lays.append(saffron(ks[1] * 0.35))
        lays.append(label("ПРИПИСЫВАЮТ", C.seg(tt, 0.8, 1.3), H - 120, 30))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_map), (c_ind + 0.8, b_indira)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.03, vig=0.25)


# ═════════════════════════ 18 · 31 октября 1984 ═════════════════════════
def _first_existing(*pats):
    for p in pats:
        if os.path.exists(F(p)):
            return p
    return pats[-1]


@scene("18")
def s18(t, dur):
    c_data = cue("18", "Тридцать первое октября", 0)
    c_idet = cue("18", "Индира Ганди идёт", 48)
    c_sari = cue("18", "На ней шафрановое сари", 110)
    c_bron = cue("18", "Бронежилет", 135)
    c_rasstrel = cue("18", "Её расстреливают", 175)
    MESTO = _first_existing("indira_mesto_1*.jpg", "indira_memorial*.jpg", "indira_gandhi*.jpg")
    MESTO2 = _first_existing("indira_mesto_2*.jpg", "indira_shakti*.jpg", "indira_pohorony*.jpg", MESTO)

    def a_garden(tt, d):
        img = photo_move("indira_gandhi*.jpg", tt, d, 0.08, 0.5, 0.30, k_bw=1.0, pan=0.03)
        return C.over(img, K.date_tag("31 ОКТЯБРЯ 1984", C.seg(tt, 0.1, 0.5), px=56),
                      cap("Индира Ганди", "Нью-Дели · 31 октября 1984", None, C.seg(tt, 0.3, 0.8))).convert("RGB")

    def b_portret(tt, d):
        img = photo_move("indira_gandhi*.jpg", tt, d, 0.10, 0.5, 0.22, k_bw=0.3)
        ks = C.seg(tt, c_sari - c_idet, c_sari - c_idet + 1.0)
        lays = [saffron(ks, 1.0), K.date_tag("31 ОКТЯБРЯ 1984", 1.0, px=56)]
        return C.over(img, *lays).convert("RGB")

    def c_mesto(tt, d):
        # вместо чёрного экрана — место покушения: сад резиденции, дорожка (его слово 22.12), без крови
        half = max(1.5, d / 2)
        if tt < half:
            img = photo_move(MESTO, tt, half, 0.12, 0.5, 0.5, k_bw=0.8, dark=0.25, pan=0.05)
            img = C.over(img, saffron(1 - C.seg(tt, 0.0, 0.8), 1.0)).convert("RGB") if tt < 0.8 else img
            return C.over(img, cap("Нью-Дели", "сад резиденции · место покушения", None, C.seg(tt, 0.4, 0.9))).convert("RGB")
        u = tt - half
        img = photo_move(MESTO2, u, max(1.0, d - half), 0.10, 0.5, 0.45, k_bw=0.8, dark=0.3, pan=-0.05)
        return C.over(img, cap("Нью-Дели", "1984", None, 1.0)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_garden), (c_idet, b_portret), (c_rasstrel, c_mesto)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 19 · 11 сентября ═════════════════════════
@scene("19")
def s19(t, dur):
    c_samoe = cue("19", "И самое известное", 0)
    c_bratya = cue("19", "Американские братья", 20)
    c_ptitsy = cue("19", "железными птицами", 60)
    c_data = cue("19", "Одиннадцатое сентября", 80)
    c_bashni = cue("19", "Башни-близнецы", 130)

    def b_iss(tt, d):
        # без чёрного перед Манхэттеном: снимок проявляется из темноты за полсекунды (листы куска 1 v2)
        img = C.kb(foto("11sentyabrya*.jpg"), C.clamp(tt / max(d, 1.0)), 0.35, 0.55, 0.45)
        img = C.fade(img, 0.25 + 0.75 * C.seg(tt, 0.0, 0.6))
        lays = [cap("Манхэттен", "11 сентября 2001", "снимок с МКС · NASA", C.seg(tt, c_samoe + 0.1, c_samoe + 0.7))]
        kp = C.seg(tt, c_ptitsy, c_ptitsy + 0.6)
        if kp > 0:
            img = C.fade(img, 1 - 0.3 * kp)
            lays.append(word("ЖЕЛЕЗНЫЕ ПТИЦЫ", kp, H * 0.52, 120, "head", C.WHITE, 0.08, rise=40))
        kd = C.seg(tt, c_data, c_data + 0.5)
        lays.append(K.date_tag("11 СЕНТЯБРЯ 2001", kd, px=56))
        lays.append(label("ПРИПИСЫВАЮТ", C.seg(tt, c_bashni, c_bashni + 0.5), H - 150, 30, C.WHITE))
        return C.over(img, *lays).convert("RGB")

    fn, tt, d = shots(t, [(0.0, b_iss)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=0.0, grain_k=0.035, vig=0.3)


# ═════════════════════════ 20 · но об одной стране… ═════════════════════════
@scene("20")
def s20(t, dur):
    c_no = cue("20", "Но всё это", 0)
    c_odnoy = cue("20", "А об одной стране", 32)

    def a_dots(tt, d):
        img = world_dots(tt, [1.0] * 5)
        return C.over(img, dot(WORLD, "Нью-Йорк", 1.0)).convert("RGB")

    def b_russia(tt, d):
        kf = C.seg(tt, 0.0, 1.2)
        kg = C.seg(tt, c_odnoy - c_no, c_odnoy - c_no + 1.5)
        ks = [1 - kf] * 5
        img = world_dots(tt, ks, glow_ru=kg)
        return C.over(img, label("РОССИЯ", C.seg(kg, 0.6, 1.0), H - 150, 56, C.WHITE, track=0.4)).convert("RGB")

    fn, tt, d = shots(t, [(0.0, a_dots), (c_no, b_russia)], dur)
    return C.finish(fn(tt, d), t, dur, fi=0.0, fo=1.0, grain_k=0.03, vig=0.2)


# ── остальные блоки
import scenes2  # noqa: E402
import scenes3  # noqa: E402
import scenes4  # noqa: E402
import scenes5  # noqa: E402
import scenes6  # noqa: E402
import scenes8  # noqa: E402
for _m in (scenes2, scenes3, scenes4, scenes5, scenes6, scenes8):
    SCENES.update(_m.SCENES)
