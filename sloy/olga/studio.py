#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Оболочка телеканала: знак, бегущая строка, субтитры по слову, нижние трети,
отбивки сюжетов, раскладки Ольги, окно вертикального видео, карта с кольцом,
карточки фактов, счётчики, выноски, хронология, чек-лист, мозаика, переходы.
Всё — слои RGBA поверх кадра; каждая функция возвращает слой или None.
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C
from core import W, H, SS, font, layer, layer1, done, over, alpha, clamp, lerp, smoother, out_expo, out_back, out_cubic, seg

SAFE_X = 84
TICKER_H = 56
PANEL_FILL = (12, 20, 36, 225)   # заливка панелей/чипов/цитат; раскадровка дня может переопределить под свою палитру
BUG_SUB = "ВЫПУСК НОВОСТЕЙ"     # вторая строка знака выпуска
BUG_LABEL = "ОЛЬГА ДАЙДЖЕСТ"    # имя знака и заставки (языковая версия: «OLGA DIGEST», skins.py)
TXT_TODAY = "СЕГОДНЯ"           # вкладка бегущей строки
TXT_VIDEO = "ВИДЕО"             # бейдж живого окна
GOLOS_SUFFIX = ""               # языковая версия: субтитры из golos/olga<suffix>.json + olga<suffix>_text.txt
CAP_MAX = 38                    # предел знаков в строке субтитров (латиница уже — скин ставит 44–46)
CAP_Y = H - TICKER_H - 70       # базовая линия субтитров (ниже ещё на 40px — его слово 26.11.2026, первого сдвига было мало)

# ────────────────────────────────────────────────────────────────── речь
_CAP = None


def cap_words():
    """выверенные слова с таймкодами: [{'t0','t1','w','seg'}]"""
    global _CAP
    if _CAP is not None:
        return _CAP
    segs = json.load(open(os.path.join(C.HERE, "golos", "olga%s.json" % GOLOS_SUFFIX), encoding="utf-8"))
    lines = [l for l in open(os.path.join(C.HERE, "golos", "olga%s_text.txt" % GOLOS_SUFFIX), encoding="utf-8").read().split("\n") if l.strip()]
    out = []
    for i, s in enumerate(segs):
        text = lines[i] if i < len(lines) else s["text"]
        ws = text.split()
        tw = s.get("words", [])
        if len(tw) == len(ws) and tw:
            for w, x in zip(ws, tw):
                out.append({"t0": x["t0"], "t1": x["t1"], "w": w, "seg": i})
        else:
            # пропорционально длине слов внутри отрезка
            t0, t1 = s["t0"], s["t1"]
            tot = sum(len(w) + 1 for w in ws) or 1
            cur = t0
            for w in ws:
                d = (t1 - t0) * (len(w) + 1) / tot
                out.append({"t0": cur, "t1": cur + d, "w": w, "seg": i})
                cur += d
    _CAP = out
    return out


CAP_BREAKS = []   # [(a, b)] мастер-время вырезов речи (scenes.CUTS): строка субтитров не пересекает границу выреза —
                  # иначе на склейке в строке стоят слова, которых в ролике нет («довольна. Продолжим тему», отсмотр 29.11.2026)


def _cap_zone(t):
    z = 0
    for a, b in CAP_BREAKS:
        z += (t >= a) + (t >= b)
    return z


def _cap_lines():
    """разбивка слов на строки субтитров ≤ 36 знаков, не рвём сегмент посередине фразы, если влезает"""
    ws = cap_words()
    lines, cur, n = [], [], 0
    for w in ws:
        if cur and (n + len(w["w"]) + 1 > CAP_MAX or w["seg"] != cur[-1]["seg"] and n > 18
                    or _cap_zone(w["t0"]) != _cap_zone(cur[-1]["t0"])):
            lines.append(cur)
            cur, n = [], 0
        cur.append(w)
        n += len(w["w"]) + 1
    if cur:
        lines.append(cur)
    return lines


_LINES = None


def captions(t, y=CAP_Y, px=42, a=1.0):
    """субтитры: строка целиком, текущее слово голубым; плашка полупрозрачная"""
    global _LINES
    if _LINES is None:
        _LINES = _cap_lines()
    line = None
    for ln in _LINES:
        if ln[0]["t0"] - 0.15 <= t <= ln[-1]["t1"] + 0.35:
            line = ln
            break
    if line is None:
        return None
    im = layer()
    d = ImageDraw.Draw(im)
    f = font("sans_b", px * SS)
    gap = px * 0.3 * SS
    widths = [d.textlength(w["w"], font=f) for w in line]
    total = sum(widths) + gap * (len(line) - 1)
    padx, pady = 26 * SS, 14 * SS
    x0 = W * SS / 2 - total / 2
    y0 = y * SS
    k_in = smoother(seg(t, line[0]["t0"] - 0.15, line[0]["t0"] + 0.1))
    aa = int(255 * a * k_in)
    d.rounded_rectangle([x0 - padx, y0 - px * SS - pady * 0.6, x0 + total + padx, y0 + pady],
                        radius=10 * SS, fill=(6, 10, 18, int(165 * a * k_in)))
    x = x0
    for w, wd in zip(line, widths):
        active = w["t0"] - 0.04 <= t < w["t1"] + 0.08
        past = t >= w["t1"] + 0.08
        col = C.BLUE if active else (C.WHITE if past else (210, 214, 222))
        d.text((x, y0), w["w"], font=f, fill=col + (aa,), anchor="ls")
        if active:
            d.rounded_rectangle([x, y0 + 7 * SS, x + wd, y0 + 10 * SS], radius=2 * SS, fill=C.BLUE + (aa,))
        x += wd + gap
    return done(im)


# ────────────────────────────────────────────────────────────────── знак и бегущая строка
def bug(t, k=1.0, label=None):
    """знак выпуска слева сверху: красный квадрат с точкой + имя"""
    if k <= 0:
        return None
    label = label or BUG_LABEL
    im = layer()
    d = ImageDraw.Draw(im)
    a = int(255 * smoother(k))
    x, y = SAFE_X * SS, 52 * SS
    s = 30 * SS
    d.rounded_rectangle([x, y, x + s, y + s], radius=5 * SS, fill=C.RED + (a,))
    pr = 5 * SS + int(2 * SS * C.pulse(t, 1.6))
    d.ellipse([x + s / 2 - pr, y + s / 2 - pr, x + s / 2 + pr, y + s / 2 + pr], fill=C.WHITE + (a,))
    f = font("head", 30 * SS)
    C.tracked(d, x + s + 14 * SS, y + s - 3 * SS, label, f, C.WHITE + (a,), 0.08)
    f2 = font("head_l", 18 * SS)
    C.tracked(d, x + s + 14 * SS, y + s + 20 * SS, BUG_SUB, f2, C.GREY + (a,), 0.22)
    return done(im)


_TICK_CACHE = {}


def ticker(t, items, k=1.0, speed=150.0):
    """бегущая строка внизу: тёмная полоса, красная вкладка «СЕГОДНЯ», заголовки прописными через ромбы"""
    if k <= 0:
        return None
    key = tuple(items)
    if key not in _TICK_CACHE:
        f = font("head_m", 28 * SS)
        d0 = ImageDraw.Draw(Image.new("L", (4, 4)))
        parts = []
        for it in items:
            parts.append((it.upper(), C.text_w(d0, it.upper(), f, 0.04)))
        _TICK_CACHE[key] = parts
    parts = _TICK_CACHE[key]
    im = layer()
    d = ImageDraw.Draw(im)
    kk = smoother(k)
    y0 = H * SS - int(TICKER_H * SS * kk)
    d.rectangle([0, y0, W * SS, H * SS], fill=(8, 12, 22, 240))
    d.rectangle([0, y0, W * SS, y0 + 2 * SS], fill=C.LINE + (255,))
    # вкладка
    tab_w = 196 * SS
    d.rectangle([0, y0, tab_w, H * SS], fill=C.RED + (255,))
    f = font("head", 26 * SS)
    C.tracked(d, tab_w / 2, y0 + 39 * SS, TXT_TODAY, f, C.WHITE + (255,), 0.16, "ms")
    # текст
    fm = font("head_m", 28 * SS)
    sepw = 60 * SS
    total = sum(w + sepw for _, w in parts)
    x = tab_w + 40 * SS - (t * speed * SS) % total
    while x < W * SS:
        for txt, w in parts:
            if x + w > tab_w:
                C.tracked(d, x, y0 + 39 * SS, txt, fm, C.WHITE + (255,), 0.04)
                cx = x + w + sepw / 2
                d.polygon([(cx, y0 + 22 * SS), (cx + 6 * SS, y0 + 29 * SS), (cx, y0 + 36 * SS), (cx - 6 * SS, y0 + 29 * SS)],
                          fill=C.RED + (255,))
            x += w + sepw
    # вкладка поверх текста
    d.rectangle([0, y0, tab_w, H * SS], fill=C.RED + (255,))
    C.tracked(d, tab_w / 2, y0 + 39 * SS, TXT_TODAY, f, C.WHITE + (255,), 0.16, "ms")
    return done(im)


# ────────────────────────────────────────────────────────────────── нижняя треть и отбивка
def lower_third(k, title, sub=None, x=SAFE_X, y=H - TICKER_H - 360, kicker=None):
    """нижняя треть: красная вкладка, белый заголовок, серая подпись; въезжает слева"""
    if k <= 0:
        return None
    im = layer()
    d = ImageDraw.Draw(im)
    kk = out_expo(k)
    f1 = font("head", 46 * SS)
    f2 = font("head_l", 26 * SS)
    d0 = d
    tw = max(C.text_w(d0, title.upper(), f1, 0.04), C.text_w(d0, (sub or "").upper(), f2, 0.16))
    w = tw + 60 * SS
    h = (92 if sub else 66) * SS
    x0 = x * SS - (1 - kk) * (w + 80 * SS)
    y0 = y * SS
    sh, pad = C.shadow((int(w / SS), int(h / SS)), 22, 120, 4)
    im.paste(sh, (int(x0 / SS) - pad, int(y0 / SS) - pad), sh) if False else None
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=6 * SS, fill=(10, 16, 30, 232))
    d.rectangle([x0, y0, x0 + 8 * SS, y0 + h], fill=C.RED + (255,))
    a = int(255 * clamp(k * 2))
    C.tracked(d, x0 + 30 * SS, y0 + 50 * SS, title.upper(), f1, C.WHITE + (a,), 0.04)
    if sub:
        C.tracked(d, x0 + 30 * SS, y0 + 80 * SS, sub.upper(), f2, C.GREY + (a,), 0.16)
    if kicker:
        fk = font("head", 20 * SS)
        kw = C.text_w(d, kicker.upper(), fk, 0.2) + 24 * SS
        d.rectangle([x0, y0 - 30 * SS, x0 + kw, y0], fill=C.RED + (a,))
        C.tracked(d, x0 + 12 * SS, y0 - 8 * SS, kicker.upper(), fk, C.WHITE + (a,), 0.2)
    return done(im)


def story_open(tt, num, title, place, dur=2.4):
    """отбивка сюжета: красная шторка проходит, номер, заголовок, место; возвращает (слой, непрозрачность шторки 0..1)"""
    if tt < 0 or tt > dur:
        return None
    im = layer()
    d = ImageDraw.Draw(im)
    k1 = seg(tt, 0.0, 0.45)           # шторка входит
    k2 = seg(tt, dur - 0.5, dur)      # уходит
    # диагональная красная полоса-шторка
    x_in = lerp(-W * 0.6, W * 1.3, out_cubic(k1)) * SS
    x_out = lerp(-W * 0.6, W * 1.3, smoother(k2)) * SS
    poly = [(x_out - 380 * SS, 0), (x_in, 0), (x_in - 380 * SS, H * SS), (x_out - 760 * SS, H * SS)]
    d.polygon(poly, fill=C.RED + (255,))
    poly2 = [(x_out - 440 * SS, 0), (x_out - 380 * SS, 0), (x_out - 760 * SS, H * SS), (x_out - 820 * SS, H * SS)]
    d.polygon(poly2, fill=(255, 255, 255, 200))
    # тёмная подложка под текст появляется, когда шторка прошла
    k3 = seg(tt, 0.35, 0.7)
    a = int(255 * smoother(k3) * (1 - smoother(seg(tt, dur - 0.55, dur - 0.2))))
    if a > 0:
        d.rectangle([0, 0, W * SS, H * SS], fill=(6, 10, 20, int(a * 0.86)))
        fn = font("head", 300 * SS)
        kn = out_back(seg(tt, 0.45, 0.95))
        C.tracked(d, SAFE_X * SS + (1 - kn) * -200 * SS, (H * 0.55 + 100) * SS, "%02d" % num, fn, C.RED + (int(a * kn),), 0.0)
        ft = font("head", 84 * SS)
        lines = C.wrap(title.upper(), "head", 84, W - SAFE_X - 560)
        kt = seg(tt, 0.6, 1.1)
        for i, ln in enumerate(lines):
            ka = smoother(seg(kt, i * 0.2, i * 0.2 + 0.6))
            C.tracked(d, (SAFE_X + 470) * SS, (H * 0.5 - 20 + i * 92) * SS + (1 - ka) * 30 * SS, ln, ft, C.WHITE + (int(a * ka),), 0.02)
        fp = font("head_r", 32 * SS)
        kp = smoother(seg(tt, 0.95, 1.35))
        yy = (H * 0.5 - 20 + len(lines) * 92 + 10) * SS
        d.rectangle([(SAFE_X + 470) * SS, yy - 2 * SS, (SAFE_X + 470) * SS + 240 * SS * kp, yy + 2 * SS], fill=C.RED + (int(a * kp),))
        C.tracked(d, (SAFE_X + 470) * SS, yy + 48 * SS, place.upper(), fp, C.GREY + (int(a * kp),), 0.2)
    return done(im)


# ────────────────────────────────────────────────────────────────── Ольга
_OLGA = {}


OLGA_HOLD = []   # [(a, b)] мастер-время: переходы между дублями, вшитые в запись (сдвиг/размытие/белая
                 # рамка из приложения) — вместо них держим первый чистый кадр после b: получается
                 # обычная монтажная склейка на паузе речи (28.11.2026, Fable; список задаёт scenes.py)


def olga_hold(t):
    for h in OLGA_HOLD:
        if h[0] <= t < h[1]:
            return h
    return None


def olga_time(t):
    # (a, b) — держим первый чистый кадр после b; (a, b, tf) — явный кадр tf (когда после b ещё переход)
    h = olga_hold(t)
    if not h:
        return t
    return h[2] if len(h) > 2 else h[1] + 0.04


def olga(t, size=(W, H), cx=0.5, cy=0.42, sharpen=0.3):
    key = (size, cx, cy)
    if key not in _OLGA:
        _OLGA[key] = C.Vid("olga.mov", 0.0, size=size, cx=cx, cy=cy, sharpen=sharpen)
    h = olga_hold(t)
    fr = _OLGA[key].at(olga_time(t))
    if h:
        # стоп-кадр на стыке дублей — не мёртвая статика, а медленный наезд ×1,035 (его слово 28.11: «экран замирает»)
        a, b = h[0], h[1]
        z = 1.0 + 0.035 * smoother(min(1.0, (t - a) / max(0.2, b - a)))
        w, hh = fr.size
        cw, ch = int(w / z), int(hh / z)
        x0, y0 = (w - cw) // 2, int((hh - ch) * 0.4)
        fr = fr.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, hh), Image.LANCZOS)
    return fr


_VIG = None


def olga_full(t):
    """Ольга на весь кадр: чуть контраста и цвета, мягкая виньетка студии"""
    global _VIG
    from PIL import ImageEnhance
    fr = olga(t).convert("RGB")
    fr = ImageEnhance.Contrast(fr).enhance(1.08)
    fr = ImageEnhance.Color(fr).enhance(1.06)
    if _VIG is None:
        ys = np.linspace(-1, 1, H)[:, None]
        xs = np.linspace(-1, 1, W)[None, :]
        r = np.sqrt((xs * 0.85) ** 2 + ys ** 2)
        v = np.clip(1 - 0.22 * np.clip(r - 0.55, 0, 1.2) ** 1.6, 0, 1)
        _VIG = v.astype(np.float32)[:, :, None]
    arr = np.asarray(fr).astype(np.float32) * _VIG
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def rounded_mask(size, r):
    m = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] * SS - 1, size[1] * SS - 1], radius=r * SS, fill=255)
    return m.resize(size, Image.LANCZOS)


def framed(img, box, k=1.0, r=14, border=C.LINE, border_w=2, label=None, live=False, slide=(0, 0)):
    """картинка в окне box=(x,y,w,h) со скруглением, тенью, тонкой рамкой; k — появление (масштаб+прозрачность)"""
    if k <= 0:
        return None
    x, y, w, h = box
    kk = out_expo(k)
    sc = 0.92 + 0.08 * kk
    dx, dy = slide[0] * (1 - kk), slide[1] * (1 - kk)
    ww, hh = int(w * sc), int(h * sc)
    xx, yy = int(x + (w - ww) / 2 + dx), int(y + (h - hh) / 2 + dy)
    im = layer1()
    sh, pad = C.shadow((ww, hh), 26, int(150 * kk), r)
    im.paste(sh, (xx - pad, yy - pad), sh)
    pic = img.convert("RGBA").resize((ww, hh), Image.LANCZOS) if img.size != (ww, hh) else img.convert("RGBA")
    pic.putalpha(rounded_mask((ww, hh), r))
    im.paste(pic, (xx, yy), pic)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([xx, yy, xx + ww - 1, yy + hh - 1], radius=r, outline=border + (255,), width=border_w)
    if live:
        d.rounded_rectangle([xx + 14, yy + 14, xx + 92, yy + 44], radius=4, fill=(6, 10, 18, 200))
        rr = 5 + int(2 * C.pulse(k * 10, 1.0))
        d.ellipse([xx + 24 - rr, yy + 29 - rr, xx + 24 + rr, yy + 29 + rr], fill=C.RED + (255,))
        d.text((xx + 40, yy + 30), TXT_VIDEO, font=font("head", 20), fill=C.WHITE + (255,), anchor="lm")
    if label:
        f = font("head_r", 22)
        tw = d.textlength(label.upper(), font=f) + 28
        d.rectangle([xx, yy + hh - 40, xx + tw, yy + hh], fill=(6, 10, 18, 210))
        d.rectangle([xx, yy + hh - 40, xx + 5, yy + hh], fill=C.RED + (255,))
        d.text((xx + 16, yy + hh - 20), label.upper(), font=f, fill=C.WHITE + (255,), anchor="lm")
    return alpha(im, kk) if kk < 1 else im


OLGA_WIN = (W - SAFE_X - 560, 120, 560, 315)      # окно Ольги справа сверху
OLGA_WIN_L = (SAFE_X, 120, 560, 315)


def olga_window(t, k=1.0, box=OLGA_WIN):
    fr = olga(t, size=(box[2], box[3]), cx=0.5, cy=0.4, sharpen=0.4)
    return framed(fr, box, k, r=12, border=C.LINE, live=False, slide=(60, 0))


# ────────────────────────────────────────────────────────────────── вертикальное видео
_VIDS = {}


def vid(name, src_start=0.0, size=(608, 1080), crop=None, fit="cover", loop=False, cx=0.5, cy=0.5):
    key = (name, src_start, size, crop, fit, loop, cx, cy)
    if key not in _VIDS:
        _VIDS[key] = C.Vid(name, src_start, size=size, crop=crop, fit=fit, loop=loop, cx=cx, cy=cy, sharpen=0.15)
    return _VIDS[key]


def blur_fill(fr, size=(W, H), dark=0.45, blur=38):
    """размытая заливка под вертикальный кадр"""
    b = C.cover(fr.convert("RGB"), (size[0] // 4, size[1] // 4)).filter(ImageFilter.GaussianBlur(blur // 4))
    b = b.resize(size, Image.BILINEAR)
    return C.fade(b, 1 - dark).convert("RGBA")


def vertical_stage(fr, k=1.0, x=None, w=608, label=None, live=True):
    """вертикальный кадр в центре на размытой заливке"""
    base = blur_fill(fr)
    if x is None:
        x = (W - w) // 2
    win = framed(fr, (x, 0, w, H), k, r=0, border=(0, 0, 0), border_w=0, label=label, live=live)
    return over(base, win)


# ────────────────────────────────────────────────────────────────── панели и карточки
def panel(box, k=1.0, title=None, r=10, fill=None, slide=(-40, 0)):
    """тёмная панель с заголовком-плашкой; появление сдвигом"""
    if k <= 0:
        return None
    fill = fill or PANEL_FILL
    x, y, w, h = box
    kk = out_expo(k)
    dx, dy = slide[0] * (1 - kk), slide[1] * (1 - kk)
    im = layer()
    d = ImageDraw.Draw(im)
    a = kk
    X, Y = (x + dx) * SS, (y + dy) * SS
    d.rounded_rectangle([X, Y, X + w * SS, Y + h * SS], radius=r * SS, fill=fill[:3] + (int(fill[3] * a),))
    d.rounded_rectangle([X, Y, X + w * SS, Y + h * SS], radius=r * SS, outline=C.LINE + (int(255 * a),), width=1 * SS)
    if title:
        f = font("head", 24 * SS)
        tw = C.text_w(d, title.upper(), f, 0.14) + 32 * SS
        d.rounded_rectangle([X, Y, X + tw, Y + 44 * SS], radius=r * SS, fill=C.RED + (int(255 * a),))
        d.rectangle([X, Y + 20 * SS, X + tw, Y + 44 * SS], fill=C.RED + (int(255 * a),))
        C.tracked(d, X + 16 * SS, Y + 31 * SS, title.upper(), f, C.WHITE + (int(255 * a),), 0.14)
    return done(im)


def fact_rows(box, rows, k, start=0.0, step=0.28, px=30, label_px=18):
    """строки фактов: серая подпись сверху, белое значение; появляются по одной; k — ход 0..∞ (секунды)"""
    x, y, w, h = box
    im = layer()
    d = ImageDraw.Draw(im)
    fl = font("head_r", label_px * SS)
    fv = font("head", px * SS)
    yy = y * SS
    for i, (lab, val) in enumerate(rows):
        kk = smoother(seg(k, start + i * step, start + i * step + 0.4))
        if kk <= 0:
            break
        a = int(255 * kk)
        dx = (1 - kk) * 30 * SS
        d.rectangle([x * SS + dx, yy, x * SS + dx + 4 * SS, yy + (label_px + px + 8) * SS], fill=C.BLUE + (a,))
        C.tracked(d, x * SS + 18 * SS + dx, yy + label_px * SS, lab.upper(), fl, C.GREY + (a,), 0.2)
        vpx = C.fit_px(val, "head", px, w - 30)
        C.tracked(d, x * SS + 18 * SS + dx, yy + (label_px + vpx + 4) * SS, val, font("head", vpx * SS), C.WHITE + (a,), 0.01)
        yy += (label_px + px + 30) * SS
    return done(im)


def big_number(value, unit, k, cx, cy, px=190, color=C.RED, label=None, count_from=0, rings=True, fmt=None):
    """крупное число со счётчиком и кольцами; value — число, unit — слово рядом"""
    if k <= 0:
        return None
    im = layer()
    d = ImageDraw.Draw(im)
    kk = out_expo(k)
    a = int(255 * clamp(k * 3))
    try:
        cur = lerp(count_from, float(value), kk)
        shown = (fmt or "{:,.0f}").format(cur).replace(",", " ")
    except (TypeError, ValueError):
        shown = str(value)
    fn = font("head", px * SS)
    fu = font("head_l", px * 0.42 * SS)
    nw = C.text_w(d, shown, fn, 0.0)
    uw = C.text_w(d, unit, fu, 0.1) if unit else 0
    gap = px * 0.16 * SS if unit else 0
    x = cx * SS - (nw + gap + uw) / 2
    y = cy * SS + px * 0.36 * SS
    C.tracked(d, x, y, shown, fn, color + (a,), 0.0)
    if unit:
        C.tracked(d, x + nw + gap, y, unit, fu, C.WHITE + (a,), 0.1)
    if label:
        fl = font("head_r", px * 0.17 * SS)
        C.tracked(d, cx * SS, (cy - px * 0.58) * SS, label.upper(), fl, C.GREY + (a,), 0.3, "ms")
    if rings and 0 < k < 1.2:
        for j in range(3):
            r = (px * 0.8 + j * px * 0.3) * SS * (0.5 + 0.9 * kk)
            ra = int(110 * (1 - kk) * (1 - j * 0.3))
            if ra > 0:
                d.ellipse([cx * SS - r, cy * SS - r, cx * SS + r, cy * SS + r], outline=color + (ra,), width=2 * SS)
    return done(im)


def callout(k, px0, py0, text, sub=None, side="right", length=160, color=C.BLUE):
    """выноска HUD: точка, линия к плашке, текст"""
    if k <= 0:
        return None
    im = layer()
    d = ImageDraw.Draw(im)
    kk = out_expo(k)
    a = int(255 * clamp(k * 2.5))
    X, Y = px0 * SS, py0 * SS
    r = 7 * SS
    d.ellipse([X - r, Y - r, X + r, Y + r], outline=color + (a,), width=2 * SS)
    d.ellipse([X - 3 * SS, Y - 3 * SS, X + 3 * SS, Y + 3 * SS], fill=color + (a,))
    sgn = 1 if side == "right" else -1
    L = length * SS * kk
    x1 = X + sgn * 34 * SS
    y1 = Y - 34 * SS
    x2 = x1 + sgn * L
    d.line([X + sgn * r, Y - r, x1, y1], fill=color + (a,), width=2 * SS)
    d.line([x1, y1, x2, y1], fill=color + (a,), width=2 * SS)
    if kk > 0.5:
        f = font("head", 34 * SS)
        f2 = font("head_l", 22 * SS)
        tx = x2 + sgn * 10 * SS
        anc = "ls" if sgn > 0 else "rs"
        ta = int(a * seg(kk, 0.5, 1.0))
        C.tracked(d, tx, y1 - 8 * SS, text, f, C.WHITE + (ta,), 0.02, anc)
        if sub:
            C.tracked(d, tx, y1 + 20 * SS, sub.upper(), f2, C.GREY + (ta,), 0.16, anc)
    return done(im)


def timeline(box, steps, k, color=C.RED):
    """хронология: точки по горизонтали, линия растёт, подписи появляются; steps=[(время, текст)]"""
    if k <= 0:
        return None
    x, y, w, h = box
    im = layer()
    d = ImageDraw.Draw(im)
    n = len(steps)
    xs = [x + w * (i + 0.5) / n for i in range(n)]
    kk = clamp(k)
    d.rectangle([xs[0] * SS, y * SS - 2 * SS, (xs[0] + (xs[-1] - xs[0]) * smoother(kk)) * SS, y * SS + 2 * SS], fill=C.LINE + (255,))
    for i, (when, txt) in enumerate(steps):
        ki = smoother(seg(k, i / n, i / n + 0.35))
        if ki <= 0:
            continue
        a = int(255 * ki)
        cx = xs[i] * SS
        r = 14 * SS * (0.6 + 0.4 * ki)
        d.ellipse([cx - r, y * SS - r, cx + r, y * SS + r], fill=color + (a,))
        d.ellipse([cx - 6 * SS, y * SS - 6 * SS, cx + 6 * SS, y * SS + 6 * SS], fill=C.WHITE + (a,))
        fw = font("head", 30 * SS)
        C.tracked(d, cx, (y - 30) * SS, when.upper(), fw, C.WHITE + (a,), 0.08, "ms")
        ft = font("sans", 24 * SS)
        for j, ln in enumerate(C.wrap(txt, "sans", 24, w / n - 30)):
            C.tracked(d, cx, (y + 48 + j * 30) * SS, ln, ft, C.GREY + (a,), 0.0, "ms")
    return done(im)


def checklist(box, items, k, step=0.5):
    """чек-лист: галочка или крест, зачёркивание; items=[(текст, True/False)]"""
    if k <= 0:
        return None
    x, y, w, h = box
    im = layer()
    d = ImageDraw.Draw(im)
    f = font("head_m", 40 * SS)
    for i, (txt, ok) in enumerate(items):
        ki = seg(k, i * step, i * step + 0.5)
        if ki <= 0:
            break
        a = int(255 * smoother(ki))
        yy = (y + i * 72) * SS
        bx = x * SS
        d.rounded_rectangle([bx, yy - 24 * SS, bx + 48 * SS, yy + 24 * SS], radius=8 * SS, outline=C.LINE + (a,), width=2 * SS)
        km = smoother(seg(ki, 0.5, 1.0))
        if ok is None:
            d.text((bx + 24 * SS, yy), "?", font=font("head", 44 * SS), fill=C.RED + (int(a * km),), anchor="mm")
        elif ok:
            d.line([bx + 12 * SS, yy, bx + 12 * SS + 10 * SS * km, yy + 10 * SS * km], fill=C.BLUE + (a,), width=5 * SS)
            d.line([bx + 22 * SS, yy + 10 * SS, bx + 22 * SS + 16 * SS * km, yy + 10 * SS - 22 * SS * km], fill=C.BLUE + (a,), width=5 * SS)
        else:
            d.line([bx + 12 * SS, yy - 12 * SS, bx + 12 * SS + 24 * SS * km, yy - 12 * SS + 24 * SS * km], fill=C.RED + (a,), width=5 * SS)
            d.line([bx + 36 * SS, yy - 12 * SS, bx + 36 * SS - 24 * SS * km, yy - 12 * SS + 24 * SS * km], fill=C.RED + (a,), width=5 * SS)
        tw = C.tracked(d, bx + 70 * SS, yy + 14 * SS, txt, f, (C.RED if ok is None else C.WHITE) + (a,), 0.02)
        if ok is False and km > 0:
            d.line([bx + 70 * SS, yy, bx + 70 * SS + tw * km, yy], fill=C.RED + (a,), width=4 * SS)
    return done(im)


def quote_card(box, who, role, text, k, accent=C.RED, glyph=True, title=None):
    """цитата: большая кавычка, текст, кто сказал"""
    if k <= 0:
        return None
    x, y, w, h = box
    im = layer()
    d = ImageDraw.Draw(im)
    kk = smoother(seg(k, 0, 0.5))
    a = int(255 * kk)
    d.rounded_rectangle([x * SS, y * SS, (x + w) * SS, (y + h) * SS], radius=10 * SS, fill=PANEL_FILL[:3] + (int(PANEL_FILL[3] * kk),))
    d.rectangle([x * SS, y * SS, (x + 8) * SS, (y + h) * SS], fill=accent + (a,))
    if glyph:
        fq = font("serif_b", 150 * SS)
        d.text(((x + 28) * SS, (y + 120) * SS), "„", font=fq, fill=accent + (int(a * 0.55),), anchor="ls")
    if title:
        ftt = font("head", 24 * SS)
        tw = C.text_w(d, title.upper(), ftt, 0.14) + 32 * SS
        d.rounded_rectangle([x * SS, y * SS, x * SS + tw, (y + 44) * SS], radius=10 * SS, fill=accent + (a,))
        d.rectangle([x * SS, (y + 20) * SS, x * SS + tw, (y + 44) * SS], fill=accent + (a,))
        C.tracked(d, (x + 16) * SS, (y + 31) * SS, title.upper(), ftt, C.WHITE + (a,), 0.14)
    ft = font("serif_i", 38 * SS)
    lines = C.wrap(text, "serif_i", 38, w - 90)
    kt = seg(k, 0.25, 0.25 + 0.12 * len(lines))
    for i, ln in enumerate(lines):
        la = int(255 * smoother(seg(kt, i / max(1, len(lines)), (i + 1) / max(1, len(lines)))))
        C.tracked(d, (x + 44) * SS, (y + 90 + i * 50) * SS, ln, ft, C.WHITE + (la,), 0.0)
    yy = y + 90 + len(lines) * 50 + 24
    ka = smoother(seg(k, 0.7, 1.0))
    d.rectangle([(x + 44) * SS, yy * SS, (x + 44 + 80 * ka) * SS, (yy + 3) * SS], fill=accent + (a,))
    C.tracked(d, (x + 44) * SS, (yy + 40) * SS, who.upper(), font("head", 30 * SS), C.WHITE + (int(a * ka),), 0.08)
    if role:
        C.tracked(d, (x + 44) * SS, (yy + 68) * SS, role.upper(), font("head_l", 22 * SS), C.GREY + (int(a * ka),), 0.16)
    return done(im)


# ────────────────────────────────────────────────────────────────── карта
_GEO = None


def geo():
    global _GEO
    if _GEO is None:
        _GEO = json.load(open(os.path.join(C.HERE, "geo", "ne50.geojson"), encoding="utf-8"))["features"]
    return _GEO


def _rings(ft):
    g = ft["geometry"]
    if g["type"] == "Polygon":
        return [g["coordinates"][0]]
    if g["type"] == "MultiPolygon":
        return [p[0] for p in g["coordinates"]]
    return []


def _name(ft):
    p = ft["properties"]
    return p.get("ADMIN") or p.get("NAME") or ""


_MAP_CACHE = {}


def map_base(size, lon, lat, focus=None, seed=0):
    """контурная карта окна lon=(a,b), lat=(a,b): суша графит, фокус-страна светлее; кэш"""
    key = (size, lon, lat, focus)
    if key in _MAP_CACHE:
        return _MAP_CACHE[key].copy()
    w, h = size
    im = Image.new("RGBA", (w * SS, h * SS), (10, 16, 30, 255))
    d = ImageDraw.Draw(im)

    def xy(p):
        u = (p[0] - lon[0]) / (lon[1] - lon[0])
        v = 1 - (p[1] - lat[0]) / (lat[1] - lat[0])
        return (u * w * SS, v * h * SS)

    for ft in geo():
        nm = _name(ft)
        rs = _rings(ft)
        for ring in rs:
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            if max(xs) < lon[0] - 5 or min(xs) > lon[1] + 5 or max(ys) < lat[0] - 5 or min(ys) > lat[1] + 5:
                continue
            pts = [xy(p) for p in ring]
            if len(pts) < 3:
                continue
            fill = (44, 58, 86, 255) if nm == focus else (26, 36, 56, 255)
            d.polygon(pts, fill=fill, outline=(70, 90, 130, 255))
    # сетка широт/долгот
    step = 1.0 if (lon[1] - lon[0]) < 8 else 5.0
    g0 = math.floor(lon[0] / step) * step
    while g0 <= lon[1]:
        x0, _ = xy((g0, lat[0]))
        d.line([x0, 0, x0, h * SS], fill=(255, 255, 255, 14), width=1)
        g0 += step
    g0 = math.floor(lat[0] / step) * step
    while g0 <= lat[1]:
        _, y0 = xy((lon[0], g0))
        d.line([0, y0, w * SS, y0], fill=(255, 255, 255, 14), width=1)
        g0 += step
    im = im.resize((w, h), Image.LANCZOS)
    _MAP_CACHE[key] = im
    return im.copy()


def map_window(size, lon_c, lat_c, span):
    """окно карты по центру и ширине в градусах, широта сжата по cos"""
    w, h = size
    cosl = max(0.2, math.cos(math.radians(lat_c)))
    dlon = span / 2
    dlat = span * (h / w) * cosl / 2
    return (lon_c - dlon, lon_c + dlon), (lat_c - dlat, lat_c + dlat)


def map_panel(box, k, country, lon_c, lat_c, span, point=None, label=None, title=None, zone_r=0.0, zone_label=None):
    """карта в окне: страна подсвечена, точка с кольцом-пульсом, подпись; k — секунды от появления"""
    if k <= 0:
        return None
    x, y, w, h = box
    lon, lat = map_window((w, h), lon_c, lat_c, span)
    base = map_base((w, h), lon, lat, country)
    # наезд: лёгкий зум от 1.06 к 1.0
    kk = out_expo(seg(k, 0, 1.2))
    z = 1.06 - 0.06 * kk
    bw, bh = int(w * z), int(h * z)
    base = base.resize((bw, bh), Image.LANCZOS).crop(((bw - w) // 2, (bh - h) // 2, (bw - w) // 2 + w, (bh - h) // 2 + h))
    ov = layer(w, h)
    d = ImageDraw.Draw(ov)

    def xy(lo, la):
        u = (lo - lon[0]) / (lon[1] - lon[0])
        v = 1 - (la - lat[0]) / (lat[1] - lat[0])
        return (u * w * SS, v * h * SS)

    if point:
        px, py = xy(*point)
        kp = seg(k, 0.5, 1.0)
        if zone_r > 0:
            kz = smoother(seg(k, 0.9, 1.8))
            rz = zone_r * SS * kz
            d.ellipse([px - rz, py - rz, px + rz, py + rz], fill=C.RED + (60,), outline=C.RED + (200,), width=2 * SS)
            if zone_label and kz > 0.8:
                C.tracked(d, px, py + rz + 30 * SS, zone_label.upper(), font("head_r", 20 * SS), C.WHITE + (int(255 * seg(kz, 0.8, 1)),), 0.16, "ms")
        if kp > 0:
            for j in range(3):
                ph = (k * 0.7 + j * 0.33) % 1.0
                r = (10 + 60 * ph) * SS
                a = int(200 * (1 - ph) * kp)
                d.ellipse([px - r, py - r, px + r, py + r], outline=C.RED + (a,), width=2 * SS)
            r0 = 8 * SS
            d.ellipse([px - r0, py - r0, px + r0, py + r0], fill=C.RED + (int(255 * kp),))
            d.ellipse([px - 3 * SS, py - 3 * SS, px + 3 * SS, py + 3 * SS], fill=C.WHITE + (int(255 * kp),))
        if label and kp > 0.3:
            kl = seg(kp, 0.3, 1.0)
            f = font("head", 28 * SS)
            tw = C.text_w(d, label.upper(), f, 0.1)
            lx, ly = px + 22 * SS, py - 26 * SS
            if lx + tw + 30 * SS > w * SS:
                lx = max(8 * SS, px - 22 * SS - tw - 24 * SS)
            ly = max(30 * SS, ly)
            d.rectangle([lx, ly - 22 * SS, lx + tw + 24 * SS, ly + 16 * SS], fill=(6, 10, 18, int(220 * kl)))
            d.rectangle([lx, ly - 22 * SS, lx + 4 * SS, ly + 16 * SS], fill=C.RED + (int(255 * kl),))
            C.tracked(d, lx + 14 * SS, ly + 6 * SS, label.upper(), f, C.WHITE + (int(255 * kl),), 0.1)
    ov = done(ov, w, h)
    pic = over(base, ov)
    out = framed(pic, box, seg(k, 0, 0.5), r=10, border=C.LINE, label=title)
    return out


def _icon_silhouette(kind, sz):
    """силуэты для движения по маршруту (нос вправо): plane / ship / rocket / submarine — список полигонов"""
    o = sz * 1.3
    if kind == "ship":
        hull = [(o - sz, o - sz * 0.05), (o + sz * 0.95, o - sz * 0.05), (o + sz * 0.6, o + sz * 0.35), (o - sz * 0.8, o + sz * 0.35)]
        deck = [(o - sz * 0.5, o - sz * 0.05), (o - sz * 0.5, o - sz * 0.35), (o + sz * 0.3, o - sz * 0.35), (o + sz * 0.3, o - sz * 0.05)]
        bridge = [(o - sz * 0.3, o - sz * 0.35), (o - sz * 0.3, o - sz * 0.6), (o + sz * 0.05, o - sz * 0.6), (o + sz * 0.05, o - sz * 0.35)]
        stack = [(o - sz * 0.22, o - sz * 0.6), (o - sz * 0.22, o - sz * 0.85), (o - sz * 0.08, o - sz * 0.85), (o - sz * 0.08, o - sz * 0.6)]
        return [hull, deck, bridge, stack]
    if kind == "rocket":
        body = [(o + sz, o), (o + sz * 0.55, o - sz * 0.22), (o - sz * 0.6, o - sz * 0.22), (o - sz * 0.6, o + sz * 0.22), (o + sz * 0.55, o + sz * 0.22)]
        fin1 = [(o - sz * 0.3, o - sz * 0.22), (o - sz * 0.75, o - sz * 0.6), (o - sz * 0.95, o - sz * 0.6), (o - sz * 0.6, o - sz * 0.22)]
        fin2 = [(xx, 2 * o - yy) for (xx, yy) in fin1]
        nozzle = [(o - sz * 0.6, o - sz * 0.14), (o - sz * 0.8, o - sz * 0.2), (o - sz * 0.8, o + sz * 0.2), (o - sz * 0.6, o + sz * 0.14)]
        return [body, fin1, fin2, nozzle]
    if kind == "submarine":
        hull = [(o + sz, o), (o + sz * 0.7, o - sz * 0.2), (o - sz * 0.75, o - sz * 0.2), (o - sz, o - sz * 0.08), (o - sz, o + sz * 0.08), (o - sz * 0.75, o + sz * 0.2), (o + sz * 0.7, o + sz * 0.2)]
        sail = [(o - sz * 0.15, o - sz * 0.2), (o - sz * 0.1, o - sz * 0.5), (o + sz * 0.25, o - sz * 0.5), (o + sz * 0.3, o - sz * 0.2)]
        scope = [(o + sz * 0.05, o - sz * 0.5), (o + sz * 0.05, o - sz * 0.7), (o + sz * 0.11, o - sz * 0.7), (o + sz * 0.11, o - sz * 0.5)]
        fin = [(o - sz * 0.8, o - sz * 0.12), (o - sz * 1.0, o - sz * 0.42), (o - sz * 1.08, o - sz * 0.4), (o - sz * 0.92, o - sz * 0.12)]
        fin2 = [(xx, 2 * o - yy) for (xx, yy) in fin]
        return [hull, sail, scope, fin, fin2]
    if kind in ("truck", "car", "box"):
        # вид сбоку, нос вправо: низкое шасси + кабина/кузов, колёса — многоугольники-эллипсы (04.12.2026,
        # для наземных маршрутов — его правило 03.12: значок только по реальному транспорту сюжета)
        chassis = [(o - sz, o + sz * 0.18), (o + sz, o + sz * 0.18), (o + sz, o - sz * 0.02), (o - sz, o - sz * 0.02)]
        cab = [(o - sz * 0.55, o - sz * 0.02), (o - sz * 0.4, o - sz * 0.4), (o + sz * 0.35, o - sz * 0.4), (o + sz * 0.55, o - sz * 0.02)]

        def wheel(cx):
            r = sz * 0.22
            return [(cx + r * math.cos(a2), o + sz * 0.3 + r * 0.7 * math.sin(a2)) for a2 in [i2 * math.pi / 6 for i2 in range(12)]]

        return [chassis, cab, wheel(o - sz * 0.55), wheel(o + sz * 0.55)]
    # plane
    body = [(o + sz, o), (o + sz * 0.55, o - sz * 0.16), (o - sz * 0.7, o - sz * 0.16), (o - sz, o - sz * 0.05), (o - sz, o + sz * 0.05), (o - sz * 0.7, o + sz * 0.16), (o + sz * 0.55, o + sz * 0.16)]
    wing = [(o + sz * 0.15, o - sz * 0.1), (o - sz * 0.55, o - sz * 0.95), (o - sz * 0.8, o - sz * 0.9), (o - sz * 0.3, o - sz * 0.1)]
    wing2 = [(xx, 2 * o - yy) for (xx, yy) in wing]
    tail = [(o - sz * 0.72, o - sz * 0.08), (o - sz * 1.05, o - sz * 0.45), (o - sz * 1.15, o - sz * 0.4), (o - sz * 0.9, o - sz * 0.08)]
    tail2 = [(xx, 2 * o - yy) for (xx, yy) in tail]
    return [body, wing, wing2, tail, tail2]


def route_icon(box, k, lon_c, lat_c, span, a, b, kind="plane", t0=1.5, dur=16.0, bulge=0.18, color=C.WHITE, trail=C.BLUE, keep=False):
    """ДВИЖЕНИЕ ПО МАРШРУТУ (его слово 28.11.2026: «самолётики, кораблики, космические корабли, подводные
    лодки — применять иногда»): иконка kind (plane/ship/rocket/submarine/truck) идёт по дуге из a в b поверх
    map_panel с теми же (box, lon_c, lat_c, span); k — секунды от появления карты; движение с t0 длится dur;
    за иконкой пунктирный след. keep=False — после прибытия иконка исчезает, след остаётся; keep=True —
    остаётся стоять в точке b. Рисуется только внутри окна карты. Корабль/подлодка — bulge меньше (0.08),
    ракета — больше (0.3), и trail можно брать C.RED для тревожного сюжета."""
    if k <= t0:
        return None
    x, y, w, h = box
    lon, lat = map_window((w, h), lon_c, lat_c, span)

    def xy(lo, la):
        u = (lo - lon[0]) / (lon[1] - lon[0])
        v = 1 - (la - lat[0]) / (lat[1] - lat[0])
        return (x + u * w, y + v * h)

    ax, ay = xy(*a)
    bx, by = xy(*b)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    nx, ny = -(by - ay), (bx - ax)               # нормаль — выпуклость дуги
    ln = math.hypot(nx, ny) or 1.0
    cx, cy = mx + nx / ln * bulge * math.hypot(bx - ax, by - ay), my + ny / ln * bulge * math.hypot(bx - ax, by - ay)

    def P(u):
        return ((1 - u) ** 2 * ax + 2 * (1 - u) * u * cx + u ** 2 * bx, (1 - u) ** 2 * ay + 2 * (1 - u) * u * cy + u ** 2 * by)

    def inside(px, py, m=6):
        return x + m <= px <= x + w - m and y + m <= py <= y + h - m

    prog = clamp((k - t0) / dur, 0.0, 1.0)
    im = layer()
    d = ImageDraw.Draw(im)
    # след: точки через равные доли дуги до текущего положения
    n = 60
    for i in range(int(n * prog) + 1):
        u = i / n
        px, py = P(u)
        if not inside(px, py):
            continue
        age = prog - u
        al = int(230 * max(0.25, 1 - age * 1.6))
        r = 2.2 * SS
        d.ellipse([px * SS - r, py * SS - r, px * SS + r, py * SS + r], fill=trail + (al,))
    if prog < 1.0 or keep:
        pp = min(prog, 1.0)
        px, py = P(pp)
        qx, qy = P(min(1.0, pp + 0.01)) if pp < 1.0 else (px + 1, py)
        if pp >= 1.0:
            qx, qy = P(1.0)
            px, py = P(0.99)
            qx, qy, px, py = qx, qy, px, py
            ang = math.degrees(math.atan2(qy - py, qx - px))
            px, py = P(1.0)
        else:
            ang = math.degrees(math.atan2(qy - py, qx - px))
        if inside(px, py, 2):
            # силуэт (нос вправо), затем поворот по курсу
            sz = 19 * SS
            pl = Image.new("RGBA", (int(sz * 2.6), int(sz * 2.6)), (0, 0, 0, 0))
            pd = ImageDraw.Draw(pl)
            ox, oy = pl.size[0] / 2, pl.size[1] / 2
            for poly in _icon_silhouette(kind, sz):
                pd.polygon(poly, fill=color + (255,))
            pl = pl.rotate(-ang, resample=Image.BICUBIC)
            # тень/подложка
            sh = Image.new("RGBA", pl.size, (0, 0, 0, 0))
            sh.paste((6, 10, 18, 160), (0, 0), pl.split()[3])
            im.paste(sh, (int(px * SS - ox) + 2 * SS, int(py * SS - oy) + 2 * SS), sh)
            im.paste(pl, (int(px * SS - ox), int(py * SS - oy)), pl)
    return done(im)


def route_plane(box, k, lon_c, lat_c, span, a, b, **kw):
    """самолёт по маршруту — то же, что route_icon(kind="plane")"""
    return route_icon(box, k, lon_c, lat_c, span, a, b, kind="plane", **kw)


# ────────────────────────────────────────────────────────────────── переходы и финиш
def flash(img, k, a=0.75):
    """засвет на склейке: k 0..1 — доля прошедшего времени вспышки"""
    if k <= 0 or k >= 1:
        return img
    v = int(255 * a * (1 - k) ** 2)
    if v <= 0:
        return img
    return Image.alpha_composite(img.convert("RGBA"), Image.new("RGBA", img.size, (255, 255, 255, v)))


def wipe(a_img, b_img, k):
    """диагональный вайп с красной кромкой из a в b"""
    if k <= 0:
        return a_img
    if k >= 1:
        return b_img
    kk = smoother(k)
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    x = lerp(-300, W + 300, kk)
    d.polygon([(x - 260, 0), (W + 400, 0), (W + 400, H), (x, H)], fill=255)
    out = Image.composite(b_img.convert("RGBA"), a_img.convert("RGBA"), m)
    edge = layer1()
    de = ImageDraw.Draw(edge)
    de.polygon([(x - 260 - 26, 0), (x - 260, 0), (x, H), (x - 26, H)], fill=C.RED + (230,))
    return Image.alpha_composite(out, edge)


def dim(img, k=0.5):
    return Image.alpha_composite(img.convert("RGBA"), Image.new("RGBA", img.size, (4, 8, 16, int(255 * k))))


def chrome(img, t, k_ticker=1.0, k_bug=1.0, ticker_items=None, caps=True, cap_y=CAP_Y, t_ticker=None):
    """стандартный слой студии поверх кадра: знак, бегущая строка, субтитры.
    t — мастер-время (субтитры), t_ticker — время бегущей строки (по умолчанию = t; при паузе речи
    строка идёт по времени ролика, а не по мастер-шкале)"""
    layers = []
    tt = t if t_ticker is None else t_ticker
    if k_bug > 0:
        layers.append(bug(tt, k_bug))
    if k_ticker > 0 and ticker_items:
        layers.append(ticker(tt, ticker_items, k_ticker))
    if caps:
        layers.append(captions(t, y=cap_y))
    return over(img, *layers)


def stamp(k, text, cx, cy, angle=-12, color=C.RED, px=72):
    """штамп: рамка со словом, падает с перелётом и лёгким поворотом"""
    if k <= 0:
        return None
    kk = out_back(seg(k, 0, 0.35), 2.2)
    a = int(255 * seg(k, 0, 0.15))
    f = font("head", px * SS)
    d0 = ImageDraw.Draw(Image.new("L", (4, 4)))
    tw = C.text_w(d0, text.upper(), f, 0.08)
    w, h = int(tw / SS) + 60, px + 40
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3 * SS, 3 * SS, (w - 3) * SS, (h - 3) * SS], radius=8 * SS, outline=color + (a,), width=6 * SS)
    C.tracked(d, w * SS / 2, (h - 26) * SS, text.upper(), f, color + (a,), 0.08, "ms")
    sc = 1.6 - 0.6 * kk
    im = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS).rotate(angle, resample=Image.BICUBIC, expand=True)
    out = layer1()
    out.paste(im, (int(cx - im.size[0] / 2), int(cy - im.size[1] / 2)), im)
    return out


def bars(box, rows, k, step=0.5, color=C.BLUE, maxv=None, px=30):
    """горизонтальные полосы сравнения: rows=[(подпись, значение, текст значения)], растут по очереди"""
    if k <= 0:
        return None
    x, y, w, h = box
    im = layer()
    d = ImageDraw.Draw(im)
    mv = maxv or max(v for _, v, _ in rows) or 1
    fl = font("head_r", 22 * SS)
    fv = font("head", px * SS)
    for i, (lab, val, vtxt) in enumerate(rows):
        ki = seg(k, i * step, i * step + 0.7)
        if ki <= 0:
            break
        a = int(255 * smoother(seg(ki, 0, 0.4)))
        yy = (y + i * 96) * SS
        C.tracked(d, x * SS, yy + 20 * SS, lab.upper(), fl, C.GREY + (a,), 0.18)
        bw = (w - 170) * SS * (val / mv) * out_expo(ki)
        d.rounded_rectangle([x * SS, yy + 34 * SS, x * SS + (w - 170) * SS, yy + 62 * SS], radius=6 * SS, fill=(255, 255, 255, int(18 * a / 255)))
        if bw > 2:
            d.rounded_rectangle([x * SS, yy + 34 * SS, x * SS + max(bw, 12 * SS), yy + 62 * SS], radius=6 * SS, fill=color + (a,))
        C.tracked(d, (x + w) * SS, yy + 62 * SS, vtxt, fv, C.WHITE + (a,), 0.0, "rs")
    return done(im)


def num_list(box, items, k, step=0.9, px=40):
    """нумерованные тезисы 01 02 03: номер красным, текст белым; по одному"""
    if k <= 0:
        return None
    x, y, w, h = box
    im = layer()
    d = ImageDraw.Draw(im)
    fn = font("head", 64 * SS)
    ft = font("head_m", px * SS)
    for i, txt in enumerate(items):
        ki = seg(k, i * step, i * step + 0.5)
        if ki <= 0:
            break
        a = int(255 * smoother(ki))
        dy = (1 - out_expo(ki)) * 24 * SS
        yy = (y + i * 110) * SS + dy
        C.tracked(d, x * SS, yy + 50 * SS, "%02d" % (i + 1), fn, C.RED + (a,), 0.0)
        d.rectangle([(x + 100) * SS, yy + 8 * SS, (x + 103) * SS, yy + 56 * SS], fill=C.LINE + (a,))
        lines = C.wrap(txt, "head_m", px, w - 130)
        for j, ln in enumerate(lines[:2]):
            C.tracked(d, (x + 124) * SS, yy + (38 + j * (px + 6)) * SS, ln, ft, C.WHITE + (a,), 0.01)
    return done(im)


def pills(k, items, cy=H - TICKER_H - 120, step=0.6):
    """ряд пилюль-призывов: ЛАЙК · КОММЕНТАРИЙ · ПОДПИСКА; появляются по очереди"""
    if k <= 0:
        return None
    im = layer()
    d = ImageDraw.Draw(im)
    f = font("head", 34 * SS)
    d0 = d
    ws = [C.text_w(d0, it.upper(), f, 0.1) + 64 * SS for it, _ in items]
    gap = 24 * SS
    total = sum(ws) + gap * (len(items) - 1)
    x = W * SS / 2 - total / 2
    for (it, col), w in zip(items, ws):
        i = items.index((it, col))
        ki = seg(k, i * step, i * step + 0.5)
        if ki > 0:
            kk = out_back(ki)
            a = int(255 * seg(ki, 0, 0.3))
            hh = 64 * SS
            sc = 0.7 + 0.3 * kk
            cx = x + w / 2
            d.rounded_rectangle([cx - w / 2 * sc, cy * SS - hh / 2 * sc, cx + w / 2 * sc, cy * SS + hh / 2 * sc], radius=32 * SS, fill=col + (a,))
            C.tracked(d, cx, cy * SS + 12 * SS, it.upper(), f, C.WHITE + (a,), 0.1, "ms")
        x += w + gap
    return done(im)


def title_card(k, big=None, small=None, cy=None):
    """заставка выпуска: красная плита выезжает, имя крупно, подзаголовок; cy — центр плиты (по умолчанию
    середина кадра; в холодном старте плиту ставить НИЖЕ окон-тизеров — его замечание 30.11.2026)"""
    if k <= 0:
        return None
    big = big or BUG_LABEL
    small = small or BUG_SUB
    im = layer()
    d = ImageDraw.Draw(im)
    kk = out_expo(seg(k, 0, 0.6))
    a = int(255 * seg(k, 0, 0.3))
    f = font("head", 150 * SS)
    tw = C.text_w(d, big, f, 0.04)
    cx = W * SS / 2
    cy = (H * 0.5 if cy is None else cy) * SS
    pw = (tw + 120 * SS) * kk
    d.rectangle([cx - pw / 2, cy - 110 * SS, cx + pw / 2, cy + 70 * SS], fill=C.RED + (a,))
    kt = seg(k, 0.3, 0.8)
    if kt > 0:
        C.tracked(d, cx, cy + 50 * SS, big, f, C.WHITE + (int(255 * kt),), 0.04, "ms")
    ks = seg(k, 0.7, 1.1)
    if ks > 0:
        f2 = font("head_l", 36 * SS)
        C.tracked(d, cx, cy + 130 * SS, small, f2, C.GREY + (int(255 * ks),), 0.4, "ms")
        d.rectangle([cx - 120 * SS * ks, cy + 150 * SS, cx + 120 * SS * ks, cy + 153 * SS], fill=C.WHITE + (int(255 * ks),))
    return done(im)


def kicker_line(k, text, x=SAFE_X, y=110, color=C.RED):
    """маленькая красная плашка-кикер (СЕГОДНЯ В ВЫПУСКЕ)"""
    if k <= 0:
        return None
    im = layer()
    d = ImageDraw.Draw(im)
    a = int(255 * smoother(k))
    f = font("head", 24 * SS)
    tw = C.text_w(d, text.upper(), f, 0.2) + 28 * SS
    d.rectangle([x * SS, (y - 30) * SS, x * SS + tw * out_expo(k), (y + 6) * SS], fill=color + (a,))
    C.tracked(d, (x + 14) * SS, y * SS - 2 * SS, text.upper(), f, C.WHITE + (a,), 0.2)
    return done(im)


# ────────────────────────────────────────────────────────────────── широкая сцена и чипы
LSTAGE = (SAFE_X, 100, 1000, 562)        # широкое окно видео слева
LSTAGE_BIG = (SAFE_X, 100, 1120, 630)
RPANEL = (1130, 445, 706, 345)           # панель справа под окном Ольги
CHIPS = (SAFE_X, 700, 1000, 60)


def chips_by_cues(box, items, t, cues, px=26):
    """ряд чипов «подпись: значение», каждый появляется на своём якоре; переносится на вторую строку"""
    x, y, w, h = box
    im = layer()
    d = ImageDraw.Draw(im)
    fl = font("head_r", (px - 6) * SS)
    fv = font("head", px * SS)
    cx, cy = x * SS, y * SS
    for (lab, val), tc in zip(items, cues):
        kk = smoother(seg(t, tc, tc + 0.4))
        lw = C.text_w(d, lab.upper(), fl, 0.14)
        vw = C.text_w(d, val, fv, 0.01)
        ww = lw + vw + 54 * SS
        if cx + ww > (x + w) * SS:
            cx, cy = x * SS, cy + 62 * SS
        if kk > 0:
            a = int(255 * kk)
            dy = (1 - out_expo(kk)) * 16 * SS
            d.rounded_rectangle([cx, cy + dy, cx + ww, cy + 48 * SS + dy], radius=8 * SS, fill=PANEL_FILL[:3] + (int(PANEL_FILL[3] * kk),))
            d.rounded_rectangle([cx, cy + dy, cx + ww, cy + 48 * SS + dy], radius=8 * SS, outline=C.LINE + (a,), width=1 * SS)
            d.rectangle([cx, cy + 8 * SS + dy, cx + 4 * SS, cy + 40 * SS + dy], fill=C.BLUE + (a,))
            C.tracked(d, cx + 16 * SS, cy + 33 * SS + dy, lab.upper(), fl, C.GREY + (a,), 0.14)
            C.tracked(d, cx + 30 * SS + lw, cy + 34 * SS + dy, val, fv, C.WHITE + (a,), 0.01)
        cx += ww + 14 * SS
    return done(im)


def lstage(fr, box=LSTAGE, k=1.0, label=None, live=True):
    """широкое видео в окне на фоне студии"""
    base = C.studio_bg(0.0, 0.2)
    win = framed(fr, box, k, r=10, border=C.LINE, label=label, live=live, slide=(-50, 0))
    return over(base, win)
