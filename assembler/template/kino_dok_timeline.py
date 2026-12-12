# -*- coding: utf-8 -*-
"""D16 ИЗ KINO-DOK, ПЕРЕНЕСЕНО ОДИН В ОДИН С ПАРАМЕТРИЗАЦИЕЙ (03.12.2026,
его вопрос — «привести в работоспособный механизм» весь список кандидатов
на мелкий материал георадара).

Источник — фильм «Последний прогноз Киссинджера» (скилл `kino-dok`),
`~/kino-kissinger/engine/hook3.py` (`timeline`/`tl_x`/`thumb_of`): ось
лет, вехи-точки, отрезки «заморозки» обрывом линии, миниатюры кадров на
вехах. В фильме тайминг появления был расписан вручную по монтажным
склейкам конкретной сцены — здесь карточка сама раскладывает вехи по
очереди (та же механика появления, что у остальных перенесённых видов).

    card:shkala_vremeni   D16   ось лет, вехи, обрывы-«заморозки»,
                                  миниатюры кадров на вехах

--mark «ГОД=подпись» (повторить 2-6) — точка на оси. --span
«ГОД0=ГОД1=подпись[=broken]» (повторить 0-2) — красный отрезок
«заморозки», `broken` — обрыв линии на конце. --thumb «ГОД=путь.jpg»
(повторить 0-4) — миниатюра настоящего кадра на вехе (мелкий материал
георадара сюда и ложится). --lo/--hi — границы оси годами (по умолчанию
считаются от данных с запасом).

Возвращает RGB-кадр 1920×1080 (этого ждёт `style_cards.render_anim`).
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
W, H = 1920, 1080
SS = 2
FPS = 25
SAFE_X = 96

WHITE = (235, 236, 240)
GREY = (150, 152, 158)
GREY2 = (90, 92, 98)
RED = (204, 34, 30)

FONTS = os.path.join(HERE, "fonts")
F_HEAD = os.path.join(FONTS, "Oswald-Bold.ttf")
F_HEAD_L = os.path.join(FONTS, "Oswald-Light.ttf") if os.path.exists(
    os.path.join(FONTS, "Oswald-Light.ttf")) else F_HEAD

_fc = {}


def font(path, size):
    size = max(4, int(round(size)))
    key = (path, size)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(path, size)
    return _fc[key]


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def seg(t, a, b):
    return clamp((t - a) / max(1e-6, b - a))


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def out_cubic(t):
    t = clamp(t)
    return 1 - pow(1 - t, 3)


def tracked(d, x, y, text, f, fill, track=0.0, anchor="la"):
    if track <= 0:
        d.text((x, y), text, font=f, fill=fill, anchor=anchor)
        return
    letters = list(text)
    widths = [d.textlength(ch, font=f) for ch in letters]
    total = sum(widths) + track * f.size * max(0, len(letters) - 1)
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch, w in zip(letters, widths):
        d.text((x, y), ch, font=f, fill=fill, anchor="l" + anchor[1])
        x += w + track * f.size


def _studio_bg():
    a = np.zeros((H, W, 3), np.float32)
    a[:, :] = (16, 17, 20)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    a[:, :, :] += (18 * (1 - yy))[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def _cover(im, size):
    w, h = size
    iw, ih = im.size
    s = max(w / iw, h / ih)
    nw, nh = int(iw * s) + 1, int(ih * s) + 1
    big = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return big.crop((x0, y0, x0 + w, y0 + h))


def _parse_year(s, default=0):
    m = re.search(r"-?\d+", str(s or ""))
    return int(m.group(0)) if m else default


def shkala_vremeni(out=None, t=None, marks=None, spans=None, thumbs=None,
                    lo=None, hi=None, kick="", channel="", watermark="",
                    photo=None, dur=6.0, sfx=None, **_):
    """D16. --mark «ГОД=подпись» (2-6), --span «ГОД0=ГОД1=подпись[=broken]»
    (0-2), --thumb «ГОД=путь.jpg» (0-4, мелкий материал георадара).
    --photo «путь.jpg» — большой кадр НАД осью (12.12.2026, его слово:
    «верхняя часть пустая, туда тоже нужно что-то ложить» — одна ось лет
    без иллюстрации наверху читалась пустой половиной карточки)."""
    marks = marks or []
    spans = spans or []
    thumbs = thumbs or []
    годы = [_parse_year(m.split("=", 1)[0]) for m in marks] or [2020, 2024]
    lo = int(lo) if lo else min(годы) - 2
    hi = int(hi) if hi else max(годы) + 2
    if hi <= lo:
        hi = lo + 10
    tl_x0, tl_x1, tl_y = SAFE_X + 70, W - SAFE_X - 70, H - 230

    def x_of(year):
        return tl_x0 + (tl_x1 - tl_x0) * (year - lo) / (hi - lo)

    n = max(1, len(marks))
    step = 0.6
    window = max(1.6, 0.6 + n * step + 0.4)
    real_t = (window - 0.3) if t is None else float(t)
    k_axis = smoother(seg(real_t, 0.0, 0.5))

    img = _studio_bg().convert("RGBA")
    d = ImageDraw.Draw(img)

    # БОЛЬШОЙ КАДР НАД ОСЬЮ — верхние две трети иначе пустуют (12.12.2026).
    if photo and os.path.isfile(photo):
        kp = smoother(seg(real_t, 0.0, 0.4))
        if kp > 0:
            px0, py0, px1, py1 = SAFE_X, 130, W - SAFE_X, tl_y - 110
            try:
                ph_im = _cover(Image.open(photo).convert("RGB"), (px1 - px0, py1 - py0))
                panel = Image.new("RGBA", (px1 - px0 + 4, py1 - py0 + 4), GREY2 + (255,))
                panel.paste(ph_im, (2, 2))
                ap = panel.split()[3].point(lambda v: int(v * kp))
                panel.putalpha(ap)
                img.alpha_composite(panel, (px0 - 2, py0 - 2))
            except Exception:
                pass

    a = int(255 * clamp(k_axis * 2))
    xe = tl_x0 + (tl_x1 - tl_x0) * out_cubic(k_axis)
    d.rectangle([tl_x0, tl_y, xe, tl_y + 2], fill=GREY2 + (a,))
    f_tick = font(F_HEAD_L, 20)
    step_yr = max(1, (hi - lo) // 8)
    yr = lo
    while yr <= hi:
        x = x_of(yr)
        if x <= xe:
            d.rectangle([x, tl_y - 6, x + 1, tl_y + 8], fill=GREY2 + (a,))
            tracked(d, x, tl_y + 36, str(yr), f_tick, GREY2 + (a,), 0.16, "ms")
        yr += step_yr

    for i, s in enumerate(spans[:2]):
        parts = str(s).split("=")
        if len(parts) < 3:
            continue
        y0, y1, label = _parse_year(parts[0]), _parse_year(parts[1]), parts[2]
        broken = len(parts) > 3 and parts[3].strip().lower() in ("1", "true", "broken", "да")
        ki = smoother(seg(real_t, 0.5 + i * step, 0.5 + i * step + 0.5))
        if ki <= 0:
            continue
        xa, xb = x_of(y0), x_of(y0 + (y1 - y0) * out_cubic(ki))
        d.rectangle([xa, tl_y - 22, xb, tl_y - 12], fill=RED + (230,))
        if broken and ki >= 1:
            d.line([(xb, tl_y - 36), (xb + 12, tl_y - 2)], fill=WHITE + (255,), width=3)
        if ki > 0.5:
            ka = int(255 * seg(ki, 0.5, 1.0))
            tracked(d, (xa + xb) / 2, tl_y - 36, label, font(F_HEAD, 28), WHITE + (ka,), 0.1, "ms")

    for i, m in enumerate(marks[:6]):
        parts = str(m).split("=", 1)
        year = _parse_year(parts[0])
        label = parts[1].strip() if len(parts) > 1 else ""
        ki = smoother(seg(real_t, 0.55 + i * step, 0.55 + i * step + 0.45))
        if ki <= 0:
            continue
        x = x_of(year)
        ka = int(255 * ki)
        r = 7
        d.ellipse([x - r, tl_y + 1 - r, x + r, tl_y + 1 + r], fill=RED + (ka,))
        tracked(d, x, tl_y + 70, str(year), font(F_HEAD, 30), WHITE + (ka,), 0.06, "ms")
        if label:
            tracked(d, x, tl_y + 96, label.upper(), font(F_HEAD_L, 20), GREY + (ka,), 0.22, "ms")

    for i, th in enumerate(thumbs[:4]):
        parts = str(th).split("=", 1)
        if len(parts) < 2:
            continue
        year, path = _parse_year(parts[0]), parts[1].strip()
        if not path or not os.path.isfile(path):
            continue
        ki = smoother(seg(real_t, 0.9 + i * step, 0.9 + i * step + 0.45))
        if ki <= 0:
            continue
        bw, bh = 176, 99
        x = int(x_of(year))
        try:
            th_im = _cover(Image.open(path).convert("RGB"), (bw, bh))
        except Exception:
            continue
        card = Image.new("RGBA", (bw + 4, bh + 4), GREY + (255,))
        card.paste(th_im, (2, 2))
        a2 = card.split()[3].point(lambda v: int(v * ki))
        card.putalpha(a2)
        cx = min(max(x - bw // 2, SAFE_X), W - SAFE_X - bw)
        img.alpha_composite(card, (cx, tl_y + 108))

    img = img.convert("RGB")
    if kick:
        d = ImageDraw.Draw(img)
        d.rectangle([96, 54, 104, 70], fill=WHITE)
        d.text((118, 54), kick.upper(), font=font(F_HEAD_L, 24), fill=WHITE, anchor="la")
    if out:
        img.save(out, quality=92)
        return out
    return img
