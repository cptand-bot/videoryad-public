# -*- coding: utf-8 -*-
"""D1 ИЗ KINO-DOK, ПЕРЕНЕСЕНО ОДИН В ОДИН С ПАРАМЕТРИЗАЦИЕЙ (03.12.2026,
его вопрос — «привести в работоспособный механизм» весь список кандидатов
на мелкий материал георадара).

Источник — фильм «Последний прогноз Киссинджера» (скилл `kino-dok`),
`~/kino-kissinger/engine/hook2.py` (`tv`/`room`): телевизор наискосок в
тёмной комнате, экран в перспективе (`paste_quad`, тот же приём, что у
`zal_core.py`/`sceny_kodom.py`), свечение на стене, отражение на полу,
тёмная рамка кинескопа. В фильме на экране шло конкретное архивное
интервью Киссинджера — здесь материал (видео/фото) приходит СНАРУЖИ, как
у `video_okno`: это и есть естественное место для мелкого материала
георадара (карточка целиком про то, что показывают на экране, а не
бонусное окошко сбоку).

    card:tv_v_komnate   D1   телевизор наискосок в тёмной комнате,
                              материал на экране, свечение, отражение

--video путь.mp4 ИЛИ --photo путь.jpg (ровно один, ОБЯЗАТЕЛЬНО — без
материала телевизору нечего показывать). --kick/--title — надпись в поле
кадра, --caption — подпись под экраном.

Возвращает RGB-кадр 1920×1080 (этого ждёт `style_cards.render_anim`).
"""
import math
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

FONTS = os.path.join(HERE, "fonts")
F_HEAD = os.path.join(FONTS, "Oswald-Bold.ttf")
F_HEAD_R = os.path.join(FONTS, "Oswald-Regular.ttf") if os.path.exists(
    os.path.join(FONTS, "Oswald-Regular.ttf")) else F_HEAD

WHITE = (235, 236, 240)
GREY = (150, 152, 158)

# СЛУЖЕБНЫЕ ПОМЕТКИ ИСТОЧНИКА НЕ ИДУТ В КАДР (24.12.2026, его прямое слово
# по готовым роликам 24.12: «зачем служебные метки тащить в кадр, кто
# знает, что такое георадар»). `card_put.py` уже отказывает такому
# значению на входе — здесь ПОСЛЕДНЕЕ СИТО на случай прямого вызова мимо
# двери. Подписи по смыслу (имя, место, число) не трогаем.
_SLUZH_RE = re.compile(r"(?i)геораз\w*|георадар\w*|georadar|https?://|www\.|t\.me/|\bt\.me\b")


def _bez_sluzhebnogo(text):
    if text and _SLUZH_RE.search(str(text)):
        return ""
    return text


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


def noise(w, h, seed=1):
    rng = np.random.default_rng(seed)
    n = rng.random((h, w)).astype(np.float32)
    return Image.fromarray((n * 255).astype(np.uint8), "L")


def _coeffs(dst, src):
    m = []
    for (dx, dy), (sx, sy) in zip(dst, src):
        m.append([dx, dy, 1, 0, 0, 0, -sx * dx, -sx * dy])
        m.append([0, 0, 0, dx, dy, 1, -sy * dx, -sy * dy])
    A = np.array(m, dtype=np.float64)
    B = np.array(src, dtype=np.float64).reshape(8)
    res, *_ = np.linalg.lstsq(A, B, rcond=None)
    return res


def paste_quad(canvas, tex, pts2d, opacity=1.0):
    """tex — RGBA; pts2d — четыре экранные точки TL, TR, BR, BL. Порт
    `zal_core.paste_quad` — тот же приём, своя копия (файл самостоятелен)."""
    xs = [p[0] for p in pts2d]
    ys = [p[1] for p in pts2d]
    x0, x1 = int(math.floor(min(xs))), int(math.ceil(max(xs)))
    y0, y1 = int(math.floor(min(ys))), int(math.ceil(max(ys)))
    x0, y0 = max(x0, -W), max(y0, -H)
    x1, y1 = min(x1, 2 * W), min(y1, 2 * H)
    bw, bh = x1 - x0, y1 - y0
    if bw < 2 or bh < 2 or x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= H:
        return
    dst = [(p[0] - x0, p[1] - y0) for p in pts2d]
    tw, th = tex.size
    src = [(0, 0), (tw, 0), (tw, th), (0, th)]
    try:
        c = _coeffs(dst, src)
    except Exception:
        return
    warped = tex.transform((bw, bh), Image.PERSPECTIVE, c, Image.BICUBIC)
    if opacity < 1.0:
        a = warped.split()[3].point(lambda v: int(v * opacity))
        warped.putalpha(a)
    canvas.alpha_composite(warped, (max(0, x0), max(0, y0)),
                           (max(0, -x0), max(0, -y0), bw, bh))


def room(seed=41):
    a = np.zeros((H, W, 3), np.float32)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    wall = 14 + 10 * np.exp(-((yy - 0.45) / 0.35) ** 2)
    a[:, :, :] = wall[:, :, None]
    a[int(H * 0.72):, :, :] += 6
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    grain = noise(W, H, seed).filter(ImageFilter.GaussianBlur(0.6))
    g = np.asarray(im, np.float32)
    n = (np.asarray(grain, np.float32) / 255.0 - 0.5) * 8
    g += n[:, :, None]
    im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB")
    yy2, xx2 = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx2 - W / 2) / (W / 2)) ** 2 + ((yy2 - H / 2) / (H / 2)) ** 2)
    v = np.clip(r - 0.45, 0, 1.2) ** 1.6
    a2 = np.asarray(im, np.float32)
    a2 *= (1.0 - 0.5 * v)[:, :, None]
    return Image.fromarray(np.clip(a2, 0, 255).astype(np.uint8), "RGB")


def shadow_box(size, blur=30, a=160):
    w, h = size
    pad = blur * 3
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle([pad, pad, pad + w, pad + h], fill=(0, 0, 0, a))
    return im.filter(ImageFilter.GaussianBlur(blur)), pad


def _tv(img, frame, k=1.0, cx=W * 0.42, cy=H * 0.50, w_px=1180, yaw=26.0):
    """телевизор наискосок: экран в перспективе, свечение, отражение на полу."""
    h_px = w_px * 9 / 16
    f = math.cos(math.radians(yaw))
    near, far = 1.0 + (1 - f) * 0.42, 1.0 - (1 - f) * 0.42
    xl, xr = cx - w_px / 2 * f, cx + w_px / 2 * f
    hl, hr = h_px * near, h_px * far
    pts = [(xl, cy - hl / 2), (xr, cy - hr / 2), (xr, cy + hr / 2), (xl, cy + hl / 2)]
    img = img.convert("RGBA")
    glow, pad = shadow_box((int(xr - xl), int(h_px)), blur=70, a=int(120 * k))
    gal = glow.split()[3]
    glow = Image.merge("RGBA", (Image.new("L", gal.size, 190), Image.new("L", gal.size, 192),
                                 Image.new("L", gal.size, 200), gal))
    img.alpha_composite(glow, (int(xl - pad), int(cy - h_px / 2 - pad)))
    refl = frame.transpose(Image.FLIP_TOP_BOTTOM).convert("RGBA")
    refl.putalpha(int(70 * k))
    rp = [(xl, cy + hl / 2 + 10), (xr, cy + hr / 2 + 10),
          (xr, cy + hr / 2 + hr * 0.7), (xl, cy + hl / 2 + hl * 0.7)]
    paste_quad(img, refl, rp)
    bez = Image.new("RGBA", (frame.size[0] + 40, frame.size[1] + 40), (22, 22, 25, int(255 * k)))
    bp = [(x + (-22 if i in (0, 3) else 22), y + (-22 if i in (0, 1) else 22))
          for i, (x, y) in enumerate(pts)]
    paste_quad(img, bez, bp)
    fr = frame.convert("RGBA")
    fr.putalpha(int(255 * k))
    paste_quad(img, fr, pts)
    return img.convert("RGB")


def _kicker(img, text, color=WHITE):
    if not text:
        return img
    img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    f = font(F_HEAD_R, 24)
    d.rectangle([96, 54, 104, 70], fill=color)
    d.text((118, 54), text.upper(), font=f, fill=color, anchor="la")
    return img


def tv_v_komnate(out=None, t=None, video="", photo="", kick="", title="",
                  caption="", channel="", watermark="", dur=6.0, sfx=None, **_):
    """D1. --video путь.mp4 ИЛИ --photo путь.jpg (ровно один, обязательно)
    — материал георадара на экране телевизора. --kick/--title — надпись в
    поле кадра, --caption — подпись под комнатой."""
    kick = _bez_sluzhebnogo(kick); title = _bez_sluzhebnogo(title)
    caption = _bez_sluzhebnogo(caption)
    real_t = dur * 0.6 if t is None else float(t)
    k = smoother(seg(real_t, 0.15, 1.0))

    import video_okno as vo
    box_w, box_h = 1180, 664
    if photo:
        # ФОТО НА ЭКРАНЕ ЦЕЛИКОМ, НЕ ОБРЕЗКОЙ (его слово 23.12 по кадру ds-2412-1: вертикальный скрин статьи на экране резался до
        # «Explosion in Serbien hat wo»): геометрия экрана телевизора фиксирована, поэтому фото вписывается целиком с тёмными
        # полями по краям — как настоящая картинка на экране; обрезать нижние 10% у фото нечего (чужие субтитры бывают у видео).
        frame = vo._photo_contain(photo, (box_w, box_h))
    else:
        v = vo._video_for(video, (box_w, box_h), dur=float(dur or 6.0), fps=30)
        frame = v.at(real_t).convert("RGB")
    # НИЖНЯЯ ПОЛОСА ЭКРАНА СРЕЗАЕТСЯ (09.12.2026, ДС «Переговоры Европа»,
    # сцена 51): у архивного видео с георадара часто вшиты чужие субтитры
    # у самого нижнего края — после перспективного наклона экрана они
    # падали в нашу полосу субтитров. Обрезаем нижние 10% кадра ДО вставки
    # в рамку телевизора и растягиваем остаток назад на box_h — чужой текст
    # просто не попадает в кадр, пропорции экрана (box_w×box_h) не меняются.
    if not photo:   # фото уже вписано целиком (23.12) — срез низа только у видео
        _crop_h = int(box_h * 0.90)
        frame = frame.crop((0, 0, box_w, _crop_h)).resize((box_w, box_h))

    img = room()
    img = _tv(img, frame, k=k)
    img = _kicker(img, kick)
    if title:
        d = ImageDraw.Draw(img)
        f = font(F_HEAD, 48)
        a1 = smoother(seg(real_t, 0.3, 0.8))
        if a1 > 0:
            col = tuple(int(c * a1 + 10 * (1 - a1)) for c in WHITE)
            d.text((96, 760), title.upper()[:60], font=f, fill=col, anchor="la")
    if caption:
        d = ImageDraw.Draw(img)
        f = font(F_HEAD_R, 22)
        d.text((96, H - 60), caption, font=f, fill=GREY, anchor="la")
    if out:
        img.save(out, quality=92)
        return out
    return img
