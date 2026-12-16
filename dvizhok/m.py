#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Общее для сцен фильма «Мессинг 2027»: реплики по абзацу, подписи-источники, сквозные предметы
(стальной конверт, три красные папки, счётчик дней до 1 января 2027), крупные даты, штамп, доска.

Всё нарисованное — явная плоская графика (его правило: конверт, папки, зал — не «найденные документы»).
Палитра движка: графит · бумага · белый; красный — линия, числа, папки, сургуч.
"""
import datetime as _dt
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C
import fx
import karta as K
import vfx as V
from core import W, H, SS
from vfx import SAFE_X, SAFE_Y, word, label, red_line, flash, shots, dark_bg, black, fit_px

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = {}


def scene(sid):
    def deco(fn):
        SCENES[sid] = fn
        return fn
    return deco


# ─────────────────────────── реплики: по доле знаков в абзаце ───────────────────────────
import glob as _glob
PARA = {os.path.splitext(os.path.basename(f))[0]: open(f, encoding="utf-8").read().strip().split("\n\n")
        for f in sorted(_glob.glob(os.path.join(HERE, "golos", "*.txt"))) if os.path.basename(f) != "concat.txt"}


def para(sid):
    s = C.scene_info(sid)
    return PARA[s["part"]][s["para"]]


def cue(sid, words, end=False):
    """секунда сцены, когда диктор доходит до слов words (по доле знаков абзаца; точнее — по .srt через core.cue)"""
    s = C.scene_info(sid)
    t = C.cue(sid, words, default=None) if not end else None
    if t is not None and t > 0:
        return t
    p = para(sid)
    i = p.find(words)
    assert i >= 0, (sid, words)
    if end:
        i += len(words)
    return s["insert"] + (i / len(p)) * (s["voice_end"] - s["voice_start"])


def film_t(sid, t):
    return C.scene_info(sid)["film_start"] + t


# ─────────────────────────── подписи ───────────────────────────
def pod(text, k, y=120, color=C.GREY):
    """подпись-источник в правом верхнем углу: «рассказывают», «по ролику канала „Мой СССР“» и т. п."""
    return label(text.upper(), k, y, 30, color, x=W - SAFE_X, anchor="rs", track=0.3)


def head(text, k, y=150, px=36, color=C.GREY):
    """заголовок блока слева сверху с короткой красной чертой"""
    return [label(text.upper(), k, y, px, color, x=SAFE_X, anchor="ls", track=0.3), red_line(k, SAFE_X, SAFE_X + 70, y + 14, 3)]


def bottom_shade(img, h=320, a=0.6):
    return V.top_shade(img.transpose(Image.FLIP_TOP_BOTTOM), h, a).transpose(Image.FLIP_TOP_BOTTOM)


def foto_bg(name, tt, d, cap=None, dark=0.35, cx=0.5, cy=0.45, zoom=0.05, k_grade=0.5, bw=False, cap_k=None):
    """фото фоном под текст: медленный наезд, притемнено, подпись источника"""
    im = C.foto(name)
    if bw:
        im = im.convert("L").convert("RGB")
    img = C.kb(im, tt / max(d, 0.1), zoom, cx, cy)
    img = C.fade(V.grade(img, k_grade), dark)
    img = bottom_shade(V.top_shade(img, 260, 0.5), 300, 0.5)
    if cap:
        img = C.over(img, C.caption(*cap, k=C.seg(tt, 0.3, 0.9) if cap_k is None else cap_k)).convert("RGB")
    return img


def foto_kb(name, tt, d, cap=None, zoom=0.06, cx=0.5, cy=0.4, k_grade=0.6, bw=False, cap_k=None):
    """архивное фото во весь кадр с наездом и подписью"""
    im = C.foto(name)
    if bw:
        im = im.convert("L").convert("RGB")
    img = V.grade(C.kb(im, tt / max(d, 0.1), zoom, cx, cy), k_grade)
    if cap:
        img = C.over(img, C.caption(*cap, k=C.seg(tt, 0.3, 0.9) if cap_k is None else cap_k)).convert("RGB")
    return img


def hron(key, name, tt, src=0.0, cap=None, push=0.03, hand=2.0, k_grade=0.8, bw=0.0, dark=1.0, cap_k=None, **kw):
    """кадр хроники с подписью место · дата · источник"""
    fr = V.vanga(key, name, tt, src, push=push, hand=hand, k_grade=k_grade, bw=bw, **kw)
    if dark < 1.0:
        fr = C.fade(fr, dark)
    if cap:
        fr = C.over(fr, C.caption(*cap, k=C.seg(tt, 0.3, 0.9) if cap_k is None else cap_k)).convert("RGB")
    return fr


# ─────────────────────────── счётчик дней до 1 января 2027 ───────────────────────────
# ДАТА ПУБЛИКАЦИИ — ОТ НЕЁ СЧИТАЕТСЯ СЧЁТЧИК. Андрей её не назвал: взято 4 декабря 2026, 12:00 (ДОПУЩЕНИЕ, сменить одной строкой)
PUB = _dt.datetime(2026, 12, 4, 12, 0, 0)
NY = _dt.datetime(2027, 1, 1, 0, 0, 0)


def schetchik(t_abs, k, cx=W / 2, cy=H / 2, px=150, a=1.0, label_k=None, color=C.WHITE, days_only=False):
    """ДД : ЧЧ : ММ : СС до 1 января 2027 — идёт в реальном времени фильма от момента публикации"""
    if k <= 0 or a <= 0:
        return None
    left = (NY - PUB).total_seconds() - t_abs
    left = max(0.0, left)
    d = int(left // 86400)
    hh = int(left % 86400 // 3600)
    mm = int(left % 3600 // 60)
    ss = int(left % 60)
    lay = C.layer()
    dr = ImageDraw.Draw(lay)
    s = SS
    kk = C.out_cubic(k)
    al = int(255 * C.clamp(k * 2) * a)
    f = C.font("head", px * s)
    f2 = C.font("head_l", int(px * 0.2) * s)
    if days_only:
        txt = "%d" % d
        C.tracked(dr, cx * s, (cy + px * 0.36) * s, txt, f, color + (al,), 0.04, "ms")
        C.tracked(dr, cx * s, (cy + px * 0.36 + px * 0.42) * s, "ДНЕЙ ДО 1 ЯНВАРЯ 2027", f2, C.GREY_L + (al,), 0.36, "ms")
        return C.done(lay)
    parts = [("%02d" % d, "ДНЕЙ"), ("%02d" % hh, "ЧАСОВ"), ("%02d" % mm, "МИНУТ"), ("%02d" % ss, "СЕКУНД")]
    gap = px * 0.55
    widths = [C.text_w(dr, p[0], f, 0.02) / s for p in parts]
    total = sum(widths) + gap * 3
    x = cx - total / 2
    y = cy + px * 0.36
    for i, ((num, lab), wdt) in enumerate(zip(parts, widths)):
        C.tracked(dr, (x + wdt / 2) * s, y * s, num, f, color + (al,), 0.02, "ms")
        C.tracked(dr, (x + wdt / 2) * s, (y + px * 0.34) * s, lab, f2, C.GREY_L + (al,), 0.36, "ms")
        if i < 3:
            blink = 255 if (ss % 2 == 0) else 120
            dr.text(((x + wdt + gap / 2) * s, (cy + px * 0.05) * s), ":", font=f, fill=C.RED + (int(blink * al / 255),), anchor="mm")
        x += wdt + gap
    lk = C.clamp(k * 2) if label_k is None else label_k
    if lk > 0:
        C.tracked(dr, cx * s, (cy - px * 0.62) * s, "ДО 1 ЯНВАРЯ 2027", C.font("head_l", int(px * 0.22) * s), C.GREY_L + (int(255 * lk * a),), 0.4, "ms")
    out = C.done(lay)
    if kk < 1:
        out = C.alpha(out, kk)
    return out


# ─────────────────────────── стальной конверт ───────────────────────────
_kv = {}


def _metal(w, h, seed=3):
    """плоская «сталь»: холодный серый с мягким градиентом и лёгким зерном"""
    yy, xx = np.mgrid[0:h, 0:w]
    g = 0.5 + 0.5 * np.sin((xx * 0.7 + yy * 1.3) / (w * 0.35))
    base = np.zeros((h, w, 3), np.float32)
    base[:, :, 0] = 118 + 42 * g
    base[:, :, 1] = 122 + 42 * g
    base[:, :, 2] = 132 + 40 * g
    n = np.asarray(C.noise(w, h, seed, 1.0), np.float32) / 255.0 - 0.5
    base += (n * 10)[:, :, None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def konvert(w=900, h=560, k_open=0.0, empty=False, text="ВСКРЫТЬ НЕ РАНЕЕ 2025", seal=True, text_k=1.0):
    """стальной конверт плоской графикой: клапан, сургуч, надпись. k_open 0…1 — клапан поднимается; empty — внутри пусто (чёрное)"""
    key = (w, h, round(k_open, 2), empty, text, seal, round(text_k, 2))
    if key in _kv:
        return _kv[key]
    s = 2
    Wd, Hd = w * s, h * s
    im = Image.new("RGBA", (Wd, int(Hd * 1.75)), (0, 0, 0, 0))
    oy = int(Hd * 0.75)  # место над конвертом для поднятого клапана
    body = _metal(Wd, Hd, 3).convert("RGBA")
    mask = Image.new("L", (Wd, Hd), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, Wd - 1, Hd - 1], radius=18 * s, fill=255)
    body.putalpha(mask)
    im.alpha_composite(body, (0, oy))
    d = ImageDraw.Draw(im)
    edge = (70, 72, 80, 255)
    d.rounded_rectangle([0, oy, Wd - 1, oy + Hd - 1], radius=18 * s, outline=edge, width=3 * s)
    # внутренность (видна при открытии): тёмный карман
    if k_open > 0:
        inner = Image.new("RGBA", (Wd - 8 * s, int(Hd * 0.5)), (14, 14, 16, 255) if empty else (190, 184, 170, 255))
        im.alpha_composite(inner, (4 * s, oy + 4 * s))
    # клапан — треугольник сверху, поворачивается вверх при k_open
    flap_h = int(Hd * 0.46)
    kk = C.smoother(k_open)
    fl = Image.new("RGBA", (Wd, flap_h), (0, 0, 0, 0))
    fm = _metal(Wd, flap_h, 5).convert("RGBA")
    fmask = Image.new("L", (Wd, flap_h), 0)
    ImageDraw.Draw(fmask).polygon([(0, 0), (Wd, 0), (Wd // 2, flap_h - 1)], fill=255)
    fm.putalpha(fmask)
    fl.alpha_composite(fm)
    ImageDraw.Draw(fl).line([(0, 1), (Wd // 2, flap_h - 2), (Wd - 1, 1)], fill=edge, width=3 * s)
    if kk > 0:
        # «поворот»: клапан сжимается по высоте и уходит вверх (плоская имитация)
        nh = max(2, int(flap_h * abs(1 - 2 * kk)))
        fl2 = fl.resize((Wd, nh), Image.LANCZOS)
        if kk > 0.5:
            fl2 = fl2.transpose(Image.FLIP_TOP_BOTTOM)
            fl2 = Image.fromarray((np.asarray(fl2, np.float32) * np.array([0.8, 0.8, 0.82, 1.0], np.float32)).astype(np.uint8), "RGBA")
            im.alpha_composite(fl2, (0, oy - nh))
        else:
            im.alpha_composite(fl2, (0, oy))
    else:
        im.alpha_composite(fl, (0, oy))
    # линии карманов снизу
    d.line([(0, oy + Hd - 2), (Wd // 2, oy + int(Hd * 0.52)), (Wd - 1, oy + Hd - 2)], fill=(90, 92, 100, 200), width=2 * s)
    # сургуч
    if seal and k_open < 0.5:
        cx, cy = Wd // 2, oy + flap_h - 6 * s
        r = int(Hd * 0.11)
        for rr, col in ((r + 4 * s, (120, 20, 18, 255)), (r, (168, 30, 26, 255)), (int(r * 0.78), (150, 26, 24, 255))):
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)
        # печать: кольцо и звезда — условный знак, не копия
        d.ellipse([cx - int(r * 0.6), cy - int(r * 0.6), cx + int(r * 0.6), cy + int(r * 0.6)], outline=(200, 60, 54, 255), width=2 * s)
        pts = [(cx + int(r * 0.42 * math.cos(math.radians(-90 + 144 * i))), cy + int(r * 0.42 * math.sin(math.radians(-90 + 144 * i)))) for i in range(5)]
        d.line(pts + [pts[0]], fill=(200, 60, 54, 255), width=2 * s)
    # надпись трафаретом
    if text and text_k > 0:
        f = C.font("head", int(Hd * 0.11) * s // 1)
        f = C.font("head", int(Hd * 0.105))
        a = int(255 * C.clamp(text_k))
        n = int(round(len(text) * C.clamp(text_k)))
        C.tracked(d, Wd // 2, oy + int(Hd * 0.80), text[:n], f, (40, 40, 46, a), 0.16, "ms")
    out = im.resize((w, int(h * 1.75)), Image.LANCZOS)
    _kv[key] = out
    return out


def konvert_layer(tex, cx, cy, k, a=1.0, rise=40.0, scale=1.0, shadow=True):
    """положить конверт (или другую текстуру с «запасом» сверху) на кадр: поднимается снизу"""
    if k <= 0 or a <= 0:
        return None
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    kk = C.out_cubic(k)
    t2 = tex if abs(scale - 1) < 1e-3 else tex.resize((max(2, int(tex.size[0] * scale)), max(2, int(tex.size[1] * scale))), Image.LANCZOS)
    yy = cy + rise * (1 - kk)
    if shadow:
        sh, sx, sy = fx.shadow_of(t2.size, W / 2, -300.0, cx, yy, blur=22, a=int(170 * kk))
        lay.alpha_composite(sh, (sx, sy))
    lay.alpha_composite(t2, (int(cx - t2.size[0] / 2), int(yy - t2.size[1] / 2)))
    return C.alpha(lay, C.clamp(k * 2) * C.clamp(a))


# ─────────────────────────── три красные папки ───────────────────────────
def papka(w=360, h=460, k_open=0.0, light=0.0, erase=0.0, seed=1, label_text=None):
    """красная папка плоской графикой: ярлычок, завязки; k_open — обложка откинута; light — свет изнутри; erase — стирается как рисунок"""
    s = 2
    Wd, Hd = w * s, h * s
    im = Image.new("RGBA", (int(Wd * 1.9), Hd), (0, 0, 0, 0))
    ox = int(Wd * 0.9)
    d = ImageDraw.Draw(im)
    red = (176, 32, 28, 255)
    red2 = (140, 24, 22, 255)
    # задняя сторона
    d.rounded_rectangle([ox, 0, ox + Wd - 1, Hd - 1], radius=10 * s, fill=red2)
    # внутренний лист
    kk = C.smoother(k_open)
    if kk > 0:
        inner = (226, 220, 206, 255)
        d.rectangle([ox + 12 * s, 14 * s, ox + Wd - 12 * s, Hd - 14 * s], fill=inner)
        if light > 0:
            gl = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(gl).rectangle([ox + 12 * s, 14 * s, ox + Wd - 12 * s, Hd - 14 * s], fill=(255, 240, 200, int(200 * light)))
            gl = gl.filter(ImageFilter.GaussianBlur(30 * s))
            im.alpha_composite(gl)
            d = ImageDraw.Draw(im)
    # обложка: при открытии уезжает влево (плоская имитация поворота)
    cover = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    dc = ImageDraw.Draw(cover)
    dc.rounded_rectangle([0, 0, Wd - 1, Hd - 1], radius=10 * s, fill=red)
    dc.rectangle([Wd - 60 * s, 30 * s, Wd - 1, 120 * s], fill=(196, 44, 40, 255))   # ярлычок
    dc.line([(24 * s, 60 * s), (Wd - 90 * s, 60 * s)], fill=(210, 70, 64, 255), width=3 * s)
    dc.line([(24 * s, 90 * s), (Wd - 140 * s, 90 * s)], fill=(210, 70, 64, 255), width=3 * s)
    if label_text:
        f = C.font("head", int(Hd * 0.09))
        C.tracked(dc, Wd // 2, int(Hd * 0.56), label_text, f, (250, 230, 226, 255), 0.12, "ms")
    cw = max(2, int(Wd * abs(1 - 2 * kk)))
    cov2 = cover.resize((cw, Hd), Image.LANCZOS)
    if kk > 0.5:
        cov2 = cov2.transpose(Image.FLIP_LEFT_RIGHT)
        cov2 = Image.fromarray((np.asarray(cov2, np.float32) * np.array([0.75, 0.75, 0.75, 1.0], np.float32)).astype(np.uint8), "RGBA")
        im.alpha_composite(cov2, (ox - cw, 0))
    else:
        im.alpha_composite(cov2, (ox, 0))
    if erase > 0:
        # стирается как карандашный рисунок: шумная маска сверху вниз
        n = np.asarray(C.noise(im.size[0], im.size[1], 40 + seed, 9.0), np.float32) / 255.0
        yy = np.mgrid[0:im.size[1], 0:im.size[0]][0] / im.size[1]
        keep = np.clip((yy + 0.6 * n - erase * 1.6) / 0.25 + 0.5, 0, 1)
        al = np.asarray(im.getchannel("A"), np.float32) * keep
        im.putalpha(Image.fromarray(al.astype(np.uint8), "L"))
    return im.resize((int(w * 1.9), h), Image.LANCZOS)


def papki_layer(ks, cy=H * 0.62, opens=(0, 0, 0), lights=(0, 0, 0), erases=(0, 0, 0), labels=None, scale=1.0, xs=None, a=1.0):
    """три папки в ряд; ks — появление каждой (подъезжают снизу)"""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    xs = xs or (W * 0.26, W * 0.5, W * 0.74)
    for i in range(3):
        k = ks[i]
        if k <= 0:
            continue
        kk = C.out_cubic(k)
        tex = papka(int(360 * scale), int(460 * scale), opens[i], lights[i], erases[i], i, labels[i] if labels else None)
        yy = cy + 60 * (1 - kk)
        sh, sx, sy = fx.shadow_of(tex.size, W / 2, -300.0, xs[i] + tex.size[0] * 0.24, yy, blur=20, a=int(150 * kk))
        lay.alpha_composite(sh, (sx, sy))
        lay.alpha_composite(C.alpha(tex, C.clamp(k * 2)), (int(xs[i] - tex.size[0] * 0.74), int(yy - tex.size[1] / 2)))
    return C.alpha(lay, a)


# ─────────────────────────── зал с колоннами — плоская графика ───────────────────────────
_zal = {}


def zal(dark=0.0, seed=1):
    """большой зал: пол в перспективе, ряд колонн, стол по центру. Графит и приглушённое золото, без фотореализма"""
    key = (round(dark, 2),)
    if key in _zal:
        return _zal[key]
    s = 2
    im = Image.new("RGB", (W * s, H * s), (14, 13, 15))
    d = ImageDraw.Draw(im)
    hz = int(H * 0.46) * s
    # стены-полосы
    d.rectangle([0, 0, W * s, hz], fill=(24, 22, 24))
    # пол: сходящиеся линии
    vx = W * s // 2
    for i in range(-14, 15):
        x0 = vx + i * 150 * s
        d.line([(x0, H * s), (vx + i * 18 * s, hz)], fill=(42, 40, 42), width=2)
    for j in range(1, 10):
        y = hz + int((H * s - hz) * (j / 10) ** 1.8)
        d.line([(0, y), (W * s, y)], fill=(40, 38, 40), width=1)
    # колонны: от краёв к центру, меньше к горизонту
    gold = (120, 100, 60)
    gold2 = (84, 70, 44)
    for side in (-1, 1):
        for i in range(6):
            tscale = 1 - i * 0.14
            cw = int(70 * s * tscale)
            ch = int(H * 0.72 * s * tscale)
            x = vx + side * int((W * 0.47 - i * W * 0.062) * s)
            ybase = hz + int((H * s - hz) * (0.95 - i * 0.16))
            d.rectangle([x - cw // 2, ybase - ch, x + cw // 2, ybase], fill=gold2)
            d.rectangle([x - cw // 2 + 6 * s, ybase - ch, x - cw // 2 + 16 * s, ybase], fill=gold)
            d.rectangle([x - cw // 2 - 10 * s, ybase - ch - 14 * s, x + cw // 2 + 10 * s, ybase - ch], fill=gold)
    # стол
    tw, th = int(W * 0.34) * s, int(H * 0.06) * s
    ty = int(H * 0.60) * s
    d.polygon([(vx - tw // 2, ty + th), (vx + tw // 2, ty + th), (vx + int(tw * 0.42), ty), (vx - int(tw * 0.42), ty)], fill=(58, 48, 40))
    d.rectangle([vx - tw // 2, ty + th, vx + tw // 2, ty + th + 12 * s], fill=(40, 34, 30))
    out = im.resize((W, H), Image.LANCZOS)
    out = C.vignette(out, 0.6)
    if dark > 0:
        out = C.fade(out, 1 - dark)
    _zal[key] = out
    return out


# ─────────────────────────── крупная дата (одинаково в обеих частях) ───────────────────────────
def big_date(text, k, strike=0.0, sub=None, y=H * 0.5, px=170, sub_k=None):
    """дата крупно по центру; strike — красная черта поверх (часть вторая)"""
    lays = [word(text, k, y + px * 0.36, px, "head", C.WHITE, 0.08, rise=26)]
    if sub:
        lays.append(label(sub, C.seg(k, 0.5, 1.0) if sub_k is None else sub_k, y + px * 0.36 + 70, 30))
    if strike > 0:
        d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        tw = C.text_w(d, text, C.font("head", px * SS), 0.08) / SS
        lays.append(red_line(strike, W / 2 - tw / 2 - 30, W / 2 + tw / 2 + 30, y + px * 0.02, 10))
    return lays


# ─────────────────────────── штамп (приём Верицы/Ванги) ───────────────────────────
_shtamp = {}


def shtamp(text, k, cx, cy, angle=-8.0, color=C.RED, px=84):
    if k <= 0:
        return None
    key = (text, tuple(color), px)
    if key not in _shtamp:
        s = 2
        f = C.font("head", px * s)
        d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        tw = C.text_w(d0, text, f, 0.12)
        w, h = int(tw + 100 * s), int(px * 1.8 * s)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4 * s, 4 * s, w - 4 * s, h - 4 * s], radius=14 * s, outline=color + (255,), width=6 * s)
        C.tracked(d, w / 2, h / 2 + px * 0.36 * s, text, f, color + (255,), 0.12, "ms")
        n = np.asarray(C.noise(w, h, 71, 1.3), np.float32) / 255.0
        n2 = np.asarray(C.noise(w, h, 72, 6.0), np.float32) / 255.0
        al = np.asarray(im.getchannel("A"), np.float32) * np.clip(0.35 + 0.9 * n * (0.6 + 0.6 * n2), 0, 1)
        im.putalpha(Image.fromarray(np.clip(al, 0, 255).astype(np.uint8), "L"))
        _shtamp[key] = im.resize((w // s, h // s), Image.LANCZOS)
    im = _shtamp[key]
    kk = C.out_expo(k)
    sc = 1.8 - 0.8 * kk
    rot = im.rotate(angle, Image.BICUBIC, expand=True)
    if sc != 1.0:
        rot = rot.resize((max(2, int(rot.size[0] * sc)), max(2, int(rot.size[1] * sc))), Image.LANCZOS)
    rot = C.alpha(rot, C.clamp(k * 3) * (0.55 + 0.45 * kk))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(rot, (int(cx - rot.size[0] / 2), int(cy - rot.size[1] / 2)))
    return out


# ─────────────────────────── доска: строки с штампами ───────────────────────────
def doska(rows, ks, stamps, head_k=1.0, heads=("ПО РОЛИКУ", "НА ДЕЛЕ"), y0=250, rh=118, xm=W * 0.55, stamp_px=40, dim=1.0, stamp_x=None):
    """rows — [(название, по ролику, на деле, штамп-текст, цвет штампа)]; ks — появление строк; stamps — удар штампов"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    A = lambda a: int(255 * C.clamp(a) * dim)
    xl, xr = SAFE_X, W - SAFE_X
    if head_k > 0:
        a = A(head_k)
        C.tracked(d, xl * s, (y0 - 40) * s, heads[0], C.font("head", 40 * s), C.WHITE + (a,), 0.12, "ls")
        C.tracked(d, xm * s, (y0 - 40) * s, heads[1], C.font("head", 40 * s), C.WHITE + (a,), 0.12, "ls")
        d.line([(xl * s, (y0 - 22) * s), (xr * s, (y0 - 22) * s)], fill=C.RED + (a,), width=3 * s)
    for i, row in enumerate(rows):
        name, story, fact = row[0], row[1], row[2]
        k = ks[i] if i < len(ks) else 0.0
        if k <= 0:
            continue
        y = y0 + i * rh
        a = A(k)
        d.line([(xl * s, (y + rh - 16) * s), (xr * s, (y + rh - 16) * s)], fill=(70, 68, 64, a), width=1 * s)
        C.tracked(d, xl * s, (y + 44) * s, name.upper(), C.font("head", 40 * s), C.WHITE + (a,), 0.08, "ls")
        if story:
            C.tracked(d, xl * s, (y + 80) * s, story.upper(), C.font("head_l", 22 * s), C.GREY_L + (a,), 0.22, "ls")
        if fact:
            ks2 = stamps[i] if i < len(stamps) else 0.0
            af = A(C.clamp(ks2 * 3)) if ks2 > 0 else 0
            if af > 0:
                C.tracked(d, xm * s, (y + 44) * s, fact.upper(), C.font("head_r", 30 * s), C.WHITE + (af,), 0.08, "ls")
    out = C.done(lay)
    for i, row in enumerate(rows):
        ks2 = stamps[i] if i < len(stamps) else 0.0
        if ks2 <= 0 or len(row) < 4 or not row[3]:
            continue
        y = y0 + i * rh
        col = row[4] if len(row) > 4 else C.RED
        st = shtamp(row[3].upper(), ks2, (stamp_x or (W - SAFE_X - 180)), y + 50, angle=-6.0 if i % 2 == 0 else 5.0, color=col, px=stamp_px)
        if st is not None:
            out = Image.alpha_composite(out, C.alpha(st, dim) if dim < 1 else st)
    return out


# ─────────────────────────── карточка из снимка страницы ───────────────────────────
SHOT_CROP = {
    # имя → (файл, x0, y0, x1, y1 в px снимка, подпись-издание, дата на экране)
    "moysssr": ("shots/moysssr.jpg", 20, 950, 1500, 1700, "YouTube · канал «Мой СССР»", "11 сентября 2025"),
    "moysssr_disc": ("shots/moysssr.jpg", 20, 2700, 1500, 3020, "YouTube · описание под роликом «Мой СССР»", "11 сентября 2025"),
    "moysssr_top": ("shots/moysssr.jpg", 20, 950, 1500, 1200, "YouTube · канал «Мой СССР»", "11 сентября 2025"),
    "odnim": ("shots/odnim.jpg", 20, 950, 1500, 1230, "YouTube · канал «Одним глазком»", "11 мая 2024"),
    "kopiya_putina": ("shots/kopiya_putina.jpg", 20, 950, 1500, 1230, "YouTube · копия", "13 сентября 2025"),
    "kopiya_sovetera": ("shots/kopiya_sovetera.jpg", 20, 950, 1500, 1230, "YouTube · SovetEra", "9 января 2026"),
    "kopiya_shok": ("shots/kopiya_shok.jpg", 20, 950, 1500, 1230, "YouTube · «Пророчества времени»", "25 января 2026"),
    "rambler26": ("shots/rambler26.jpg", 20, 560, 1180, 1100, "Рамблер", "31 декабря 2025"),
    "rodina": ("shots/rodina.jpg", 60, 560, 1260, 1240, "«Родина» · rodina-history.ru", "28 ноября 2025"),
    "newsru27": ("shots/newsru27.jpg", 90, 520, 1440, 1200, "News.ru", "9 января 2026"),
    "runews24": ("shots/runews24.jpg", 380, 170, 1400, 600, "RuNews24", "12 января 2026"),
    "planetarium": ("shots/planetarium.jpg", 0, 170, 1200, 900, "Московский планетарий · planetarium-moscow.ru", "17 февраля 2026"),
    "lenta_zatm": ("shots/lenta_zatm.jpg", 740, 100, 1500, 900, "Лента.ру", "15 февраля 2026"),
    "azbyka": ("shots/azbyka.jpg", 450, 4330, 1500, 4800, "azbyka.ru · «1941 год. В двух книгах», кн. 1", "журнал посетителей"),
    "azbyka_top": ("shots/azbyka.jpg", 450, 200, 1700, 700, "azbyka.ru · «1941 год. В двух книгах», кн. 1", ""),
    "kometa": ("shots/kometa.jpg", 740, 40, 1500, 760, "Погода Mail.ru", "февраль 2026"),
    "kp_parad": ("shots/kp_parad.jpg", 0, 80, 1000, 760, "Комсомольская правда", "февраль 2026"),
    "y2022": ("shots/y2022.jpg", 1160, 1100, 2160, 1460, "Сиб.фм", "21 июня 2022"),
    "y2023": ("shots/y2023.jpg", 110, 720, 600, 1100, "Толк", "29 марта 2023"),
    "y2024a": ("shots/y2024a.jpg", 760, 570, 1500, 1000, "Вечерняя Москва", "2024"),
    "y2024b": ("shots/y2024b.jpg", 1560, 620, 2160, 1000, "Хибины.ru", "2023"),
    "y2024c": ("shots/y2024c.jpg", 90, 520, 1440, 1200, "News.ru", "декабрь 2023"),
    "y2025": ("shots/y2025.jpg", 1520, 1600, 2160, 2000, "Царьград", "2025"),
}
_sc = {}


def shot_card(name, size=None):
    """карточка-кроп настоящего снимка страницы (RGB); size — (w,h) итоговой карточки, пропорция кропа сохраняется по ширине"""
    key = (name, size)
    if key in _sc:
        return _sc[key]
    fn, x0, y0, x1, y1, outlet, date = SHOT_CROP[name]
    p = C.apath(fn)
    if not os.path.exists(p):
        card = C.placeholder(name, size or (1200, 600))
    else:
        im = Image.open(p).convert("RGB")
        card = im.crop((x0, y0, x1, y1))
        if size:
            w, h = size
            r = w / card.size[0]
            card = card.resize((w, int(card.size[1] * r)), Image.LANCZOS)
            if card.size[1] > h:
                card = card.crop((0, 0, w, h))
        a = np.asarray(card, np.float32) * 0.92
        card = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    _sc[key] = card
    return card


def outlet_tag(name, k, x=W - SAFE_X, y=140, px=48):
    """плашка издания и даты — справа сверху"""
    if k <= 0:
        return None
    _, _, _, _, _, outlet, date = SHOT_CROP[name]
    im = C.layer()
    d = ImageDraw.Draw(im)
    a = int(255 * C.smoother(k))
    f = C.font("head", px * SS)
    px2 = fit_px(outlet, "head", px, W * 0.5, 0.06)
    f = C.font("head", px2 * SS)
    C.tracked(d, x * SS, y * SS, outlet, f, C.WHITE + (a,), 0.06, "rs")
    d.rectangle([(x - 170) * SS, (y + 14) * SS, x * SS, (y + 17) * SS], fill=C.RED + (a,))
    if date:
        f2 = C.font("head_l", 26 * SS)
        C.tracked(d, x * SS, (y + 52) * SS, date.upper(), f2, C.GREY_L + (a,), 0.3, "rs")
    return C.done(im)


def card_in(name, k, cx=W / 2, cy=H * 0.5, size=(1300, 740), scale=1.0, tilt=0.0, rot=0.0, rise=40, a=1.0):
    """карточка снимка влетает снизу с лёгким наклоном"""
    if k <= 0:
        return None
    kk = C.out_cubic(k)
    card = shot_card(name, size)
    return V.card_layer(card, cx, cy + rise * (1 - kk), scale=scale * (0.92 + 0.08 * kk), tilt=tilt, rot=rot, a=C.clamp(k * 2) * a)


def highlight(k, x0, y0, x1, y1, color=C.RED, w=5, a=255):
    """рамка-подсветка на кадре: обводка растёт по периметру"""
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    kk = C.out_cubic(k)
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    total = 2 * ((x1 - x0) + (y1 - y0))
    left = total * kk
    for i in range(4):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        L = abs(bx - ax) + abs(by - ay)
        if left <= 0:
            break
        f = min(1.0, left / L)
        d.line([(ax * s, ay * s), ((ax + (bx - ax) * f) * s, (ay + (by - ay) * f) * s)], fill=color + (a,), width=w * s)
        left -= L
    return C.done(lay)


# ─────────────────────────── силуэты (лента преемников) ───────────────────────────
def siluet(k, cx, cy, h=260, lit=1.0, mark=False, faceless=False, name=None, name_k=0.0, color=None):
    """силуэт по плечи: голова и плечи; lit — яркость; mark — родимое пятно; faceless — пунктирный контур"""
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    kk = C.out_cubic(k)
    col = color or C.mix((54, 54, 58), (214, 212, 206), lit)
    a = int(255 * C.clamp(k * 2))
    r = h * 0.19
    hy = cy - h * 0.22 + (1 - kk) * 30
    if faceless:
        # пунктирный контур
        for i in range(0, 360, 14):
            x = cx + r * math.cos(math.radians(i))
            y = hy + r * math.sin(math.radians(i))
            d.ellipse([(x - 3) * s, (y - 3) * s, (x + 3) * s, (y + 3) * s], fill=C.GREY + (a,))
        for i in range(0, 20):
            fr = i / 20
            x = cx - h * 0.42 + h * 0.84 * fr
            y = cy + h * 0.30 - 0.12 * h * math.sin(fr * math.pi)
            d.ellipse([(x - 3) * s, (y - 3) * s, (x + 3) * s, (y + 3) * s], fill=C.GREY + (a,))
        d.text((cx * s, hy * s), "?", font=C.font("head", int(h * 0.3) * s), fill=C.RED + (a,), anchor="mm")
    else:
        d.ellipse([(cx - r) * s, (hy - r) * s, (cx + r) * s, (hy + r) * s], fill=col + (a,))
        d.rounded_rectangle([(cx - h * 0.42) * s, (cy + h * 0.05) * s, (cx + h * 0.42) * s, (cy + h * 0.5) * s], radius=int(h * 0.2) * s, fill=col + (a,))
        d.rectangle([(cx - h * 0.42) * s, (cy + h * 0.3) * s, (cx + h * 0.42) * s, (cy + h * 0.5) * s], fill=col + (a,))
        if mark:
            d.ellipse([(cx - r * 0.1) * s, (hy - r * 0.95) * s, (cx + r * 0.45) * s, (hy - r * 0.45) * s], fill=C.RED + (a,))
    out = C.done(lay)
    if name and name_k > 0:
        out = C.over(out, label(name, name_k, cy + h * 0.5 + 44, 24, C.GREY_L, x=cx, track=0.2))
    return out
