# -*- coding: utf-8 -*-
"""ДВЕНАДЦАТЬ КАРТОЧЕК ИЗ «ВЕРИЦЫ» — ВТОРОЙ ЗАХОД (27.11.2026).

ПЕРВЫЙ ЗАХОД (один файл, голая геометрия PIL — круги, прямоугольники,
линии) ПРИЗНАН НЕГОДНЫМ. Его прямое слово: «какое убожество... это как
получилось, чтобы было такое убогое качество после фабла». Причина
найдена предметно: настоящие функции фильма (`~/kino-verica/engine/
scenes3-6.py`) используют совсем другую технику — тень от лампы
(`fx.shadow_of`), текстуру бумаги (`core.paper`), анимированное зерно
плёнки + виньетку + наплыв на каждом кадре (`core.finish`), и везде
физику (поворот вокруг кромки, пружинный вылет, затухающие колебания),
а не линейное появление. Первый заход взял голую геометрию функций и
отбросил именно это.

Перенесено ВТОРОЙ РАЗ — техника один в один из исходника (модуль
`verica_core.py`, портирован из `core.py`/`fx.py`), содержание обобщено
в аргументы там, где в оригинале были намертво зашиты имена, даты и
места фильма (это НЕЛЬЗЯ перенести один в один по определению — не наш
текст). Контрольная сверка техники — у каждой функции в докстроке
названа исходная.

Возвращает RGB-кадр 1920×1080 (этого ждёт `style_cards.render_anim`).
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import verica_core as vc

HERE = os.path.dirname(os.path.abspath(__file__))
# НЕ `../template/fonts` — ЭТО ЛОКАЛЬНЫЙ ПУТЬ, НА РАННЕРЕ ЕГО НЕТ (27.11.2026,
# живой случай: `kalendar` падал `OSError: cannot open resource`). На раннере
# `cards_cloud.py` кладёт весь код фуллсайкла и `template` ПЛОСКО в одну папку,
# а шрифты — в `<та же папка>/fonts/`, без вложенного «template». Тот же
# приём, что уже у `kino_dok_text.py`: шрифты рядом со СКРИПТОМ, не рядом с
# «template». Локально копия всех нужных шрифтов лежит здесь же,
# `fullcycle/fonts/` — не только Caveat (было раньше), но и Oswald/Roboto/Tinos.
if HERE not in sys.path:
    sys.path.insert(0, HERE)
_TEMPLATE = os.path.join(os.path.dirname(HERE), "template")
if _TEMPLATE not in sys.path:
    sys.path.insert(0, _TEMPLATE)          # запасной путь — только локально
try:
    import palitra
except Exception:
    palitra = None

W, H = vc.W, vc.H
SS = vc.SS
SAFE_X, SAFE_Y = 96, 54

FONTS = os.path.join(HERE, "fonts")
F_HEAD = os.path.join(FONTS, "Oswald-Bold.ttf")
F_SANS = os.path.join(FONTS, "RobotoCondensed-Bold.ttf")
F_SERIF = os.path.join(FONTS, "Tinos-Bold.ttf")
F_HAND = os.path.join(FONTS, "Caveat-Bold.ttf")

PAPER = (210, 201, 181)
INK = (32, 30, 27)
GRAPHITE = (18, 18, 22)
WHITE = (240, 238, 234)
GREY = (150, 150, 156)
GREY2 = (90, 90, 96)
LAMP = (W * 0.5, -300)          # условная лампа сверху — тот же угол, что в фильме


def _accent(channel):
    if palitra is not None and channel:
        try:
            return tuple(palitra.accent(channel, tiho=True))
        except Exception:
            pass
    return (204, 34, 30)


# clamp/lerp/easing — тонкие обёртки над verica_core
clamp, lerp, smoother = vc.clamp, vc.lerp, vc.smoother
out_cubic, out_expo, out_back, seg = vc.out_cubic, vc.out_expo, vc.out_back, vc.seg
layer, done, over, alpha = vc.layer, vc.done, vc.over, vc.alpha
tracked, text_w = vc.tracked, vc.text_w




def _v_safe_text(d, text, px, x, font_path, track, anchor, mk_font, text_w_fn):
    """26.12.2026, его слово: «справа и слева границы — текст не должен в них упираться». Ужимаем кегль (не ниже 55 %%)
    и сдвигаем якорь, пока строка не ляжет внутрь [SAFE_X, W - SAFE_X]. Возвращает (px, x)."""
    try:
        lim = W - 2 * SAFE_X; px0 = px; anc = (anchor or "ms")[0]
        def _w(p): return text_w_fn(d, str(text), mk_font(font_path, p * SS), track) / SS
        w = _w(px)
        while w > lim and px > px0 * 0.55:
            px -= 2; w = _w(px)
        left = x - (w if anc == "r" else w / 2 if anc == "m" else 0)
        if left < SAFE_X: x += SAFE_X - left
        elif left + w > W - SAFE_X: x -= (left + w) - (W - SAFE_X)
        return px, x
    except Exception:
        return px, x


def text_layer(text, px, color, x, y, font_path=F_HEAD, anchor="ms", track=0.02, a=1.0):
    im = layer()
    d = ImageDraw.Draw(im)
    px, x = _v_safe_text(d, text, px, x, font_path, track, anchor, vc.font, vc.text_w)
    f = vc.font(font_path, px * SS)
    col = tuple(color) + (int(255 * clamp(a)),)
    tracked(d, x * SS, y * SS, text, f, col, track, anchor)
    return done(im)


def fit_px(text, px, maxw, font_path=F_HEAD, track=0.0):
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    while px > 18 and text_w(d, text, vc.font(font_path, px * SS), track) / SS > maxw:
        px -= 4
    return px


def wrap(text, px, maxw, font_path=F_SERIF, track=0.0):
    return vc.wrap(text, font_path, px, maxw, track)


def _graphite_bg(seed=7):
    base = Image.new("RGB", (W, H), GRAPHITE)
    g = vc.noise(W, H, seed, 2.4)
    a = np.asarray(base, np.float32) + (np.asarray(g, np.float32)[..., None] / 255 - 0.5) * 14
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "RGB")
    return vc.vignette(im, 0.42)


def _kicker(img, text, channel, color=None, y=SAFE_Y + 50):
    # ЗАПАС ДО ГРАНИЦЫ, НЕ НОЛЬ (28.11) — было x=SAFE_X/y=SAFE_Y+26, ровно
    # на линии safe_area.py (POLE=0.05=96/54px), гейт ловил 9-48px
    # нарушений на этом кикере («ШТАМП»/«ПИСЬМО»/«ПЕРЕСКАЗ» и т.п.).
    if not text:
        return img
    col = color or _accent(channel)
    lay = text_layer(text.strip().upper(), 34, col, SAFE_X + 40, y,
                      font_path=F_SANS, anchor="ls", track=0.14)
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")


def _settle(t, window, dur):
    """tt (0..1, окно приёма) и real_t (секунды в сцене) из входа render_anim.
    t=None (постер) — приём сыгран (tt=1), а real_t — СЕРЕДИНА ролика, не
    конец: конец сидит в зоне fade-out у `finish()` и кадр уходит в чёрное
    (живой баг первой сборки: постеры всех 12 карточек оказались чёрным
    кадром). Постеру нужна точка ПОСЛЕ приёма и ДО угасания."""
    if t is None:
        settled = window + 0.15
        return 1.0, min(settled, max(0.0, dur - 0.5))
    return clamp(t / window), t


# ===========================================================================
# P1 · kalendar — ОТРЫВНОЙ КАЛЕНДАРЬ
# источник: scenes4.kalendar — лист отрывается, поворот вокруг верхней
# кромки, улёт вверх-вправо с угасанием; тень от лампы, бумага, переплётные
# дырочки. Было: статичная сетка из 31 цифры.
# ===========================================================================
def kalendar(out=None, t=None, accent="", value="", kick="", channel="",
            watermark="", dur=6.0, sfx=None, **_):
    """P1. --accent — текущий лист (остаётся), --value — прошлый лист (если
    задан, срывается и улетает), --kick — подпись под блоком."""
    tt, real_t = _settle(t, 1.5, dur)
    acc = _accent(channel)
    img = _graphite_bg()
    pw, ph = 620, 560
    cx, cy = W / 2, H * 0.52
    x0, y0 = int(cx - pw / 2), int(cy - ph / 2)
    base = Image.new("RGBA", (pw + 40, ph + 60), (0, 0, 0, 0))
    ImageDraw.Draw(base).rounded_rectangle([0, 0, pw + 39, ph + 59], radius=14,
                                            fill=(40, 36, 34, 255), outline=(70, 66, 62, 255), width=3)
    sh, sx, sy = vc.shadow_of((pw + 40, ph + 60), *LAMP, cx, cy + 10, blur=26, a=180)
    img = img.convert("RGBA")
    img.alpha_composite(sh, (sx, sy))
    img.alpha_composite(base, (x0 - 20, y0 - 20))

    def sheet(label, tone=(222, 214, 196)):
        im = vc.paper(pw, ph, seed=120 + (hash(label) % 50), tone=tone).convert("RGBA")
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, pw - 1, 70], fill=acc)
        d.text((pw / 2, 52), "ДАТА", font=vc.font(F_SANS, 32), fill=(250, 248, 244, 255), anchor="ms")
        px = fit_px(label, 150, pw - 60)
        d.text((pw / 2, ph * 0.64), label, font=vc.font(F_HEAD, px), fill=INK + (255,), anchor="ms")
        for j in range(7):
            d.ellipse([60 + j * 85, 8, 60 + j * 85 + 14, 22], fill=(30, 28, 26, 255))
        return im

    img.alpha_composite(sheet(accent or "ДАТА"), (x0, y0))
    if value:
        e = smoother(tt)
        if e < 1.0:
            old = sheet(str(value), tone=(206, 196, 176))
            ang = -70 * e
            old = old.rotate(ang, Image.BICUBIC, expand=True, center=(0, 0))
            old = vc.alpha(old, 1 - seg(e, 0.6, 1.0))
            img.alpha_composite(old, (int(x0 + 300 * e), int(y0 - 420 * e)))
    img = img.convert("RGB")
    if kick:
        y = y0 + ph + 56
        for ln in wrap(str(kick), 34, pw, font_path=F_SERIF)[:2]:
            lay = text_layer(ln, 34, WHITE, cx, y, font_path=F_SERIF, anchor="ms", track=0.0)
            img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
            y += 46
    img = _kicker(img, kick, channel)
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P2 · kartoteka — КАРТОТЕЧНЫЙ ЯЩИК
# источник: scenes3.kartoteka — ящик выезжает сверху, карточки в глубину
# (масштаб и альфа по depth), одна вылетает вперёд с поворотом; тень,
# текстура дерева/бумаги, ручка. Было: ряд одинаковых серых столбиков.
# ===========================================================================
def kartoteka(out=None, t=None, accent="", kick="", channel="", watermark="",
              dur=6.0, sfx=None, **_):
    """P2. --accent — имя на карточке, которая выезжает вперёд, --kick —
    категория на ярлычке ящика."""
    tt, real_t = _settle(t, 1.2, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=11)
    kk = out_cubic(tt)
    bw, bh = 1180, 620
    bx = int(W / 2 - bw / 2)
    by = int(H * 0.56 - bh / 2 - (1 - kk) * (H * 0.9))
    box = vc.paper(bw, bh, seed=95, tone=(96, 80, 62)).convert("RGBA")
    d = ImageDraw.Draw(box)
    d.rectangle([0, 0, bw - 1, bh - 1], outline=(40, 32, 24, 255), width=5)
    d.rectangle([14, 14, bw - 15, bh - 15], fill=(28, 23, 18, 255))
    n = 9
    hero = n // 2
    rng = random.Random(3)
    for i in range(n - 1, -1, -1):
        depth = i / (n - 1)
        cw, ch = 460, 300
        scl = 1.0 - 0.18 * depth
        card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rectangle([0, 0, cw - 1, ch - 1], fill=(214, 206, 186, 255), outline=(130, 120, 100, 255), width=2)
        cd.rectangle([0, 0, cw - 1, 14], fill=acc + (255,) if i == hero else (120, 110, 90, 255))
        label = (accent or "ДЕЛО").strip().upper() if i == hero else "ДЕЛО №%d" % (i + 1)
        cd.text((22, 56), label[:22], font=vc.font(F_SANS, 26), fill=(50, 44, 38, 255), anchor="ls")
        for j in range(3):
            wl = rng.randint(140, 320)
            cd.rectangle([22, 90 + j * 46, 22 + wl, 90 + j * 46 + 22], fill=(190, 182, 164, 255))
        card = card.resize((int(cw * scl), int(ch * scl)), Image.LANCZOS)
        cx_ = bw / 2 + depth * 40
        cy_ = bh * 0.60 - depth * 110
        if i == hero:
            prog = clamp((tt - 0.35) / 0.55)
            cy_ -= out_cubic(prog) * 150
            card = vc.alpha(card, 1.0)
            card = card.rotate(-6 * (1 - out_cubic(prog)), Image.BICUBIC, expand=True)
        else:
            card = vc.alpha(card, 1.0 - 0.45 * depth)
        box.alpha_composite(card, (int(cx_ - card.size[0] / 2), int(cy_ - card.size[1] / 2)))
    d.rectangle([0, bh - 150, bw - 1, bh - 1], fill=(112, 94, 72, 255), outline=(40, 32, 24, 255), width=5)
    d.rounded_rectangle([bw / 2 - 90, bh - 95, bw / 2 + 90, bh - 55], radius=16, fill=(170, 150, 118, 255))
    sh, sx, sy = vc.shadow_of((bw, bh), *LAMP, bx + bw / 2, by + bh / 2, blur=30, a=190)
    img = img.convert("RGBA")
    img.alpha_composite(sh, (sx, sy))
    img.alpha_composite(vc.alpha(box, kk), (bx, by))
    img = img.convert("RGB")
    img = _kicker(img, kick or "КАРТОТЕКА", channel)
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P3 · oscillo — ОСЦИЛЛОГРАФ
# источник: scenes5.oscillo (бегущая огибающая звука). Своего аудио у
# карточки нет — оставлен сгенерированный сигнал, но добавлены реальные
# штрихи оригинала: мягкое свечение под кривой, зеркальные столбики.
# ===========================================================================
def oscillo(out=None, t=None, accent="", value="", channel="", watermark="",
           dur=6.0, sfx=None, **_):
    """P3. --accent — подпись сигнала, --value — число у кривой."""
    tt, real_t = _settle(t, 2.2, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=13)
    d = ImageDraw.Draw(img)
    gx0, gx1 = SAFE_X + 40, W - SAFE_X - 40
    gy0, gy1 = H * 0.30, H * 0.72
    for i in range(0, 11):
        x = gx0 + (gx1 - gx0) * i / 10
        d.line([(x, gy0), (x, gy1)], fill=(42, 72, 50), width=1)
    n = max(2, int(1200 * clamp(tt)))
    pts = []
    for i in range(n):
        frac = i / 1200
        x = gx0 + (gx1 - gx0) * frac
        env = math.exp(-3.2 * frac)
        yv = env * math.sin(frac * 46)
        y = (gy0 + gy1) / 2 - yv * (gy1 - gy0) * 0.42
        pts.append((x, y))
    if len(pts) >= 2:
        glow = vc.layer()
        gd = ImageDraw.Draw(glow)
        gd.line([(p[0] * SS, p[1] * SS) for p in pts], fill=acc + (120,), width=14 * SS, joint="curve")
        glow = glow.filter(ImageFilter.GaussianBlur(10 * SS))
        img = Image.alpha_composite(img.convert("RGBA"), vc.done(glow)).convert("RGB")
        d = ImageDraw.Draw(img)
        d.line(pts, fill=acc, width=5, joint="curve")
    if accent:
        lay = text_layer(accent.strip().upper(), 42, WHITE, gx0, gy0 - 36,
                         font_path=F_SANS, anchor="ls", track=0.08)
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    if value:
        lay = text_layer(str(value), 30, vc.mix(acc, WHITE, 0.4), gx1, gy1 + 50,
                         font_path=F_SANS, anchor="rs", track=0.02)
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P8 · pismo — ПИСЬМО
# источник: scenes3.pismo/pismo_frame/rukopis — лист бумаги под лампой,
# машинописный текст проявляется по буквам, поверх — рукописная пометка,
# написанная по маске (а не отдельным шрифтом поверх). Тень, бумага,
# виньетка стола.
# ===========================================================================
def pismo(out=None, t=None, text="", kick="", author="", channel="",
         watermark="", dur=6.0, sfx=None, **_):
    """P8. --text — текст письма (печатается по буквам), --author —
    рукописная пометка-подпись (пишется по маске, не наложенный шрифт).

    ТРИ РЕАЛЬНЫХ СОБЫТИЯ ПО ВСЕЙ ДЛИТЕЛЬНОСТИ, НЕ ОДНО В НАЧАЛЕ (18.12.2026,
    его прямое слово — отзыв YouTube Studio поймал статику именно здесь:
    письмо допечатывалось за ~2,4с из заявленных 10+, остальное держало тот
    же кадр). Было: `tt` насыщался за фиксированное окно 2,4с, типирование
    и подпись заканчивались почти сразу. Стало: (1) бумага въезжает сверху
    с тенью — 1с; (2) текст печатается ПО ВСЕЙ сцене, скорость считается от
    `dur`, а не от короткого окна — на 14-секундной сцене печать идёт все
    14, а не 2; (3) подпись появляется ОТДЕЛЬНЫМ, более поздним движением —
    только когда письмо дописано, не одновременно с ним."""
    real_t = t if t is not None else max(0.0, dur - 0.5)
    ENTR = min(1.0, dur * 0.25)
    tt_entr = clamp(real_t / max(0.05, ENTR))
    TYPE0 = ENTR
    TYPE1 = TYPE0 + max(1.2, (dur - TYPE0) * 0.62)
    tt_type = clamp((real_t - TYPE0) / max(0.1, TYPE1 - TYPE0))
    SIGN0 = TYPE1
    SIGN1 = max(SIGN0 + 0.4, dur - 0.3)
    tt_sign = clamp((real_t - SIGN0) / max(0.1, SIGN1 - SIGN0))

    img = Image.new("RGB", (W, H), (14, 13, 12))
    img = vc.vignette(img, 0.6)
    # ВЫСОТА ЛИСТА ПОД ПОЛОСУ СУБТИТРОВ (18.12.2026, его прямое слово —
    # «внизу есть письмо, на письме фамилия, их перекроют субтитры, надо
    # сдвигать наверх»). Было: pw,ph=1180,980, лист центрировался по
    # H*0.52 — низ листа садился на y≈1052 из 1080, глубоко в полосе
    # субтитров (`template/safe_area.py`: POLOSA=0.18 → граница y≈885.6).
    # Стало: лист ниже (780) и стоит от фиксированного верхнего отступа,
    # а не от центра экрана — низ листа ≈855, с запасом ~30px до границы.
    pw, ph = 1180, 780
    x0 = int(W / 2 - pw / 2)
    # БУМАГА ВЪЕЗЖАЕТ СВЕРХУ (была статичной, появлялась сразу на месте) —
    # первое из трёх событий, своя небольшая дистанция, не весь экран.
    y0 = 75 - int((1 - out_cubic(tt_entr)) * 90)
    sh, sx, sy = vc.shadow_of((pw, ph), *LAMP, W / 2, 75 + ph / 2, blur=28, a=170)
    img = img.convert("RGBA")
    img.alpha_composite(sh, (sx, sy))
    sheet = vc.paper(pw, ph, seed=81, tone=(196, 187, 168)).convert("RGBA")
    d = ImageDraw.Draw(sheet)
    d.line([(90, 120), (pw - 90, 120)], fill=(130, 120, 104, 255), width=2)
    lines = wrap(text or "", 48, pw - 220, font_path=F_SERIF)
    total_chars = sum(len(ln) for ln in lines) or 1
    budget = int(total_chars * tt_type)
    y = 220
    for ln in lines:
        n = min(len(ln), budget)
        budget -= n
        if n > 0:
            d.text((110, y), ln[:n], font=vc.font(F_SERIF, 46), fill=INK + (255,), anchor="ls")
        y += 64
        if budget <= 0 and n < len(ln):
            break
    if author:
        note = vc.masked_write(("— " + str(author)).strip(), 58, F_HAND,
                               (40, 32, 64), tt_sign, (pw, ph))
        note = note.rotate(-3, Image.BICUBIC, expand=False,
                            center=(pw - 420, ph - 220))
        sheet.alpha_composite(note, (pw - 780, ph - 320))
    img.alpha_composite(sheet, (x0, y0))
    img = img.convert("RGB")
    img = _kicker(img, kick or "ПИСЬМО", channel)
    return _finish(img, out, real_t, dur, grain_k=0.04, vig=0.5)


# ===========================================================================
# P11 · schyot_palochek — СЧЁТ ПАЛОЧКАМИ
# источник: scenes6.schyot_palochek — слово крупно всплывает, под ним
# группами по пять растут насечки (пятая наискось), на бумаге с тенью.
# ===========================================================================
def schyot_palochek(out=None, t=None, accent="", value="", channel="",
                    watermark="", dur=6.0, sfx=None, **_):
    """P11. --accent — что считаем, --value — число (по умолчанию 23)."""
    tt, real_t = _settle(t, 1.8, dur)
    acc = _accent(channel)
    img = vc.paper(W, H, seed=5, tone=PAPER).convert("RGBA")
    try:
        n = max(1, min(60, int(str(value).strip() or 23)))
    except ValueError:
        n = 23
    a = int(255 * smoother(clamp(tt * 2)))
    rise = (1 - out_cubic(clamp(tt * 2))) * 30
    if accent:
        lay = text_layer(("«%s»" % accent.strip().upper()), 96, INK, W / 2, H * 0.34 + rise,
                         font_path=F_HEAD, anchor="ms", track=0.03, a=a / 255)
        img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    shown = int(round(n * clamp((tt - 0.15) / 0.85)))
    x0 = W / 2 - 150
    y0, y1 = H * 0.46, H * 0.58
    for j in range(shown):
        g, r = j // 5, j % 5
        bx = x0 + g * 110 + r * 18
        if r < 4:
            d.line([(bx, y0), (bx, y1)], fill=(30, 28, 26, 255), width=9)
        else:
            d.line([(bx - 80, y1 - 6), (bx + 8, y0 + 6)], fill=(170, 30, 26, 255), width=9)
    img = img.convert("RGB")
    lay = text_layer(str(n), 150, (170, 30, 26), W - SAFE_X - 220, H - 200,
                     font_path=F_HEAD, anchor="rs", track=0.0)
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    return _finish(img, out, real_t, dur, vig=0.25)


# ===========================================================================
# P12 · liniya_zhizni — ЛИНИЯ ЖИЗНИ
# источник: scenes3.liniya_zhizni — шкала, красный бегунок со свечением,
# вехи встают с подъёмом текста, пройденный путь красный.
# ===========================================================================
def liniya_zhizni(out=None, t=None, accent="", value="", channel="",
                  watermark="", dur=6.0, sfx=None, **_):
    """P12. --accent — подпись отметки, --value — доля пути 0-100."""
    tt, real_t = _settle(t, 1.8, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=17)
    d = ImageDraw.Draw(img)
    x0, x1 = SAFE_X + 60, W - SAFE_X - 60
    y = H / 2
    d.line([(x0, y), (x1, y)], fill=GREY2, width=5)
    for frac, lbl in ((0.0, "НАЧАЛО"), (1.0, "СЕГОДНЯ")):
        x = x0 + (x1 - x0) * frac
        a = int(255 * clamp(tt * 3))
        d.line([(x, y - 20), (x, y + 20)], fill=GREY, width=3)
        img2 = img.convert("RGBA")
        lay = text_layer(lbl, 28, GREY, x, y + 56, font_path=F_SANS,
                         anchor="ms" if frac else "ls", track=0.08, a=clamp(tt * 3))
        img = Image.alpha_composite(img2, lay).convert("RGB")
        d = ImageDraw.Draw(img)
    try:
        target = max(0.0, min(100.0, float(str(value).strip() or 70))) / 100.0
    except ValueError:
        target = 0.7
    frac_now = out_cubic(tt) * target
    xp = x0 + (x1 - x0) * frac_now
    d.line([(x0, y), (xp, y)], fill=(204, 34, 30), width=6)
    glow = vc.layer()
    gd = ImageDraw.Draw(glow)
    gd.ellipse([(xp - 30) * SS, (y - 30) * SS, (xp + 30) * SS, (y + 30) * SS], fill=(204, 34, 30, 140))
    glow = glow.filter(ImageFilter.GaussianBlur(10 * SS))
    img = Image.alpha_composite(img.convert("RGBA"), vc.done(glow))
    d = ImageDraw.Draw(img)
    d.ellipse([xp - 12, y - 12, xp + 12, y + 12], fill=(204, 34, 30, 255))
    img = img.convert("RGB")
    if accent:
        rise = (1 - out_cubic(tt)) * 26
        lay = text_layer(accent.strip().upper(), 44, WHITE, xp, y - 64 - rise,
                         font_path=F_SANS, anchor="ms", track=0.04, a=clamp(tt * 2))
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P14 · pereskaz — ПЕРЕСКАЗ ПО ИЗДАНИЯМ
# источник: scenes5.pereskaz — ряд карточек-изданий, каждая влетает левее
# предыдущей с задержкой, рамка+шапка, стрелка-переход между панелями.
# ===========================================================================
def pereskaz(out=None, t=None, items=None, channel="", watermark="",
            dur=6.0, sfx=None, **_):
    """P14. --item — один пункт (ключ повторить 2-4 раза); каждый ложится
    в свою панель-карточку слева направо, панели соединены стрелкой."""
    tt, real_t = _settle(t, 1.8, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=19)
    pts = [str(p).strip() for p in (items or []) if str(p).strip()][:4]
    n = max(1, len(pts))
    pw, ph = 420, 200
    gap = 60
    total_w = n * pw + (n - 1) * gap
    # БЕЗОПАСНАЯ ЗОНА (09.12.2026, живой случай ДС «Переговоры Европа»,
    # сцена 31): центрирование не учитывало SAFE_X вовсе — при 4 панелях
    # x0 уходил на 30 px, подпись панели («ВЕРСИЯ») стартовала на x=18
    # внутри неё и вылезала на 81 px за безопасную рамку слева. Панели
    # сжимаются (без потери количества), если не влезают в W-2*SAFE_X.
    avail = W - 2 * SAFE_X - 40  # +40 запас: подпись панели сидит на 18 px от края панели
    if total_w > avail:
        scale = avail / total_w
        pw = int(pw * scale)
        gap = int(gap * scale)
        total_w = n * pw + (n - 1) * gap
    x0 = max(SAFE_X, (W - total_w) / 2)
    y0 = H * 0.5 - ph / 2
    img = img.convert("RGBA")
    for i, p in enumerate(pts):
        ki = seg(tt, i / n, (i + 1) / n + 0.15)
        if ki <= 0:
            break
        kk = out_cubic(ki)
        xi = x0 + i * (pw + gap)
        panel = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        pd = ImageDraw.Draw(panel)
        pd.rectangle([0, 0, pw - 1, ph - 1], fill=(26, 26, 31, 235), outline=(90, 90, 98, 255), width=2)
        pd.rectangle([0, 0, pw - 1, 46], fill=acc)
        pd.text((18, 33), "ВЕРСИЯ %d" % (i + 1), font=vc.font(F_SANS, 24), fill=(20, 18, 16, 255), anchor="ls")
        yy = 96
        for ln in wrap(p, 32, pw - 40, font_path=F_SERIF)[:4]:
            pd.text((20, yy), ln, font=vc.font(F_SERIF, 32), fill=WHITE + (255,), anchor="ls")
            yy += 42
        panel = vc.alpha(panel, clamp(ki * 2.2))
        img.alpha_composite(panel, (int(xi + (1 - kk) * 70), int(y0)))
        if i > 0 and kk > 0.3:
            ad = ImageDraw.Draw(img)
            xa, xb = xi - gap + 12, xi - 12
            yc = y0 + ph / 2
            a = int(255 * kk)
            ad.line([(xa, yc), (xb, yc)], fill=acc + (a,), width=4)
            ad.polygon([(xb, yc), (xb - 16, yc - 9), (xb - 16, yc + 9)], fill=acc + (a,))
    img = img.convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P16 · otschet_dney — ОТСЧЁТ ДНЕЙ
# источник: scenes5.otschet_dney — шкала делений заполняется слева
# направо (седьмая насечка выше), подписи по краям, счётчик растёт.
# ===========================================================================
def otschet_dney(out=None, t=None, accent="", value="", channel="", watermark="",
                 dur=6.0, sfx=None, **_):
    """P16. --value — итоговое число, --accent — подпись под числом."""
    tt, real_t = _settle(t, 1.8, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=23)
    d = ImageDraw.Draw(img)
    x0, x1 = SAFE_X + 60, W - SAFE_X - 60
    y = H * 0.66
    try:
        target = max(1, int(str(value).strip() or 100))
    except ValueError:
        target = 100
    n = min(92, max(14, target))
    kk = out_cubic(tt)
    m = int(n * kk)
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        on = i < m
        hh = 32 if i % 7 == 0 else 18
        col = acc if on else (66, 66, 72)
        d.rectangle([x - 2, y - hh, x + 2, y + hh], fill=col)
    img = img.convert("RGB")
    shown = int(round(target * kk))
    lay = text_layer(str(shown), 260, acc, W / 2, y - 120, font_path=F_HEAD, anchor="ms", track=0.0)
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    lay = text_layer((accent or "ДНЕЙ").strip().upper(), 42, WHITE, W / 2, y - 60,
                     font_path=F_SANS, anchor="ms", track=0.12)
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P17 · shtamp_lestnica — ШТАМП + ЛЕСТНИЦА ПРОМАХОВ
# источник: scenes6.shtamp/lestnica_promahov — штамп падает с высоты
# (масштаб 1,8→1), резиновая краска с пропусками (шум по альфе), в
# момент удара — кольцо пыли; строки лестницы с красным индексом слева.
# ===========================================================================
_shtamp_cache = {}


def _stamp_texture(text, color):
    key = (text, color)
    if key not in _shtamp_cache:
        s = 2
        f = vc.font(F_SANS, 78 * s)
        d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        tw = text_w(d0, text, f, 0.12)
        w, h = int(tw + 110 * s), 150 * s
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4 * s, 4 * s, w - 4 * s, h - 4 * s], radius=14 * s,
                            outline=color + (255,), width=6 * s)
        tracked(d, w / 2, h / 2 + 30 * s, text, f, color + (255,), 0.12, "ms")
        n1 = np.asarray(vc.noise(w, h, 71, 1.3), np.float32) / 255.0
        n2 = np.asarray(vc.noise(w, h, 72, 6.0), np.float32) / 255.0
        al = np.asarray(im.getchannel("A"), np.float32) * np.clip(0.35 + 0.9 * n1 * (0.6 + 0.6 * n2), 0, 1)
        im.putalpha(Image.fromarray(np.clip(al, 0, 255).astype(np.uint8), "L"))
        _shtamp_cache[key] = im.resize((w // s, h // s), Image.LANCZOS)
    return _shtamp_cache[key]


def _stamp_stroke(text, color, k, cx, cy, angle=-8.0):
    if k <= 0:
        return None
    im = _stamp_texture(text, color)
    kk = out_expo(k)
    sc = 1.8 - 0.8 * kk
    rot = im.rotate(angle, Image.BICUBIC, expand=True)
    if sc != 1.0:
        rot = rot.resize((max(2, int(rot.size[0] * sc)), max(2, int(rot.size[1] * sc))), Image.LANCZOS)
    rot = vc.alpha(rot, clamp(k * 3) * (0.55 + 0.45 * kk))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(rot, (int(cx - rot.size[0] / 2), int(cy - rot.size[1] / 2)))
    if 0.85 < k < 1.0:
        dust = vc.layer()
        dd = ImageDraw.Draw(dust)
        ph = (k - 0.85) / 0.15
        r = (40 + 220 * ph) * SS
        dd.ellipse([cx * SS - r, cy * SS - r * 0.45, cx * SS + r, cy * SS + r * 0.45],
                   outline=(230, 225, 215, int(160 * (1 - ph))), width=int(6 * SS * (1 - ph) + 1))
        out = Image.alpha_composite(out, vc.done(dust))
    return out


def shtamp_lestnica(out=None, t=None, kick="", accent="", items=None,
                    channel="", watermark="", dur=6.0, sfx=None, **_):
    """P17. --kick — заголовок листа, --item — строка лестницы (повторить
    2-4 раза), --accent — слово штампа (по умолчанию «ОТКАЗ»)."""
    tt, real_t = _settle(t, 1.8, dur)
    acc = _accent(channel)
    img = vc.paper(W, H, seed=9, tone=PAPER).convert("RGBA")
    if kick:
        lay = text_layer(kick.strip().upper(), 44, INK, SAFE_X + 40, 220,
                         font_path=F_HEAD, anchor="ls", track=0.03)
        img.alpha_composite(lay)
    pts = [str(p).strip() for p in (items or []) if str(p).strip()][:4]
    n = max(1, len(pts))
    y = 300
    for i, p in enumerate(pts):
        ki = seg(tt, i / n, (i + 1) / n + 0.1)
        if ki <= 0:
            break
        a = int(255 * smoother(ki))
        yy = y + i * 110 + (1 - out_cubic(ki)) * 30
        lay = text_layer("%02d" % (i + 1), 54, (170, 30, 26), SAFE_X + 150, yy,
                         font_path=F_HEAD, anchor="rs", track=0.03, a=a / 255)
        img.alpha_composite(lay)
        lay = text_layer(p, 38, INK, SAFE_X + 200, yy - 4, font_path=F_SERIF,
                         anchor="ls", track=0.0, a=a * 0.9 / 255)
        img.alpha_composite(lay)
        d = ImageDraw.Draw(img)
        d.line([(SAFE_X + 40, yy + 24), (SAFE_X + 110, yy + 24)], fill=acc + (a,), width=3)
        d.line([(SAFE_X + 110, yy + 24), (W - SAFE_X - 40, yy + 24)], fill=(60, 56, 50, a))
    img = img.convert("RGB")
    k_stamp = clamp((tt - 0.45) / 0.5)
    st = _stamp_stroke((accent or "ОТКАЗ").strip().upper(), (170, 28, 24), k_stamp,
                       W - SAFE_X - 260, 320, -10.0)
    if st is not None:
        img = Image.alpha_composite(img.convert("RGBA"), st).convert("RGB")
    img = _kicker(img, kick, channel, color=INK)
    return _finish(img, out, real_t, dur, vig=0.25)


# ===========================================================================
# P18 · sortirovka — СОРТИРОВКА ПО ДВУМ СТОЛБЦАМ
# источник: scenes6.sortirovka — центральная черта растёт, левый столбец
# влетает с зачёркиванием, правый — с точкой-маркером на пружинном вылете.
# ===========================================================================
def sortirovka(out=None, t=None, left="", right="", items=None, channel="",
              watermark="", dur=6.0, sfx=None, video="", photo="", **_):
    """P18. --left/--right — ярлыки столбцов, --item (повторить) —
    распределяются по очереди в левый/правый столбец.
    --video/--photo (03.12.2026, его вопрос) — необязательное окно
    мелкого материала георадара справа; без них раскладка прежняя,
    колонки на всю ширину."""
    tt, real_t = _settle(t, 1.8, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=29)
    pts = [str(p).strip() for p in (items or []) if str(p).strip()][:8]
    # КОЛОНКИ СЖИМАЮТСЯ, КОГДА РЯДОМ ВСТАЁТ ОКНО (та же причина, что у
    # `olga_cards.polosy` — правый столбец иначе лёг бы прямо под окно).
    _есть_окно = bool(video or photo)
    _w_eff = (W - 560) if _есть_окно else W
    lx, rx = _w_eff * 0.27, _w_eff * 0.73
    # ширина строки столбца: от начала текста до разделителя (левый) / до края колонок перед окном (правый), с полями
    _col_w = int(min((_w_eff / 2) - (lx - 240) - 40, (_w_eff - 40) - (rx - 20)))
    k_div = clamp(tt * 2)
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([_w_eff / 2 - 2, H * 0.5 - H * 0.30 * k_div, _w_eff / 2 + 2, H * 0.5 + H * 0.30 * k_div], fill=GREY2)
    a_h = int(255 * k_div)
    for x, lbl in ((lx, left or "ОДНО"), (rx, right or "ДРУГОЕ")):
        lay = text_layer(lbl.strip().upper(), 36, WHITE, x, H * 0.22, font_path=F_SANS,
                         anchor="ms", track=0.2, a=a_h / 255)
        img.alpha_composite(lay)
    left_items = pts[0::2][:4]
    right_items = pts[1::2][:4]
    for i, p in enumerate(left_items):
        ki = seg(tt, i / max(1, len(left_items)), (i + 1) / max(1, len(left_items)) + 0.1)
        if ki <= 0:
            continue
        a = int(255 * smoother(ki))
        x = lx - 240 + (1 - out_cubic(ki)) * 260
        y = H * 0.34 + i * 96
        # 26.12.2026 (его скрин, ds-2712-2 сц. 37): срез p[:28] резал слова («над Финлянд») — теперь кегль подгоняется под ширину столбца
        _px = max(22, fit_px(p, 34, _col_w, font_path=F_SERIF, track=0.0))
        lay = text_layer(p, _px, WHITE, x, y, font_path=F_SERIF, anchor="ls", track=0.0, a=a / 255)
        img.alpha_composite(lay)
    for i, p in enumerate(right_items):
        ki = seg(tt, i / max(1, len(right_items)), (i + 1) / max(1, len(right_items)) + 0.1)
        if ki <= 0:
            continue
        a = int(255 * smoother(ki))
        x = rx - 20 - (1 - out_cubic(ki)) * 260
        y = H * 0.34 + i * 96
        d = ImageDraw.Draw(img)
        r = 10 * out_back(ki)
        d.ellipse([x - 180 - r, y - 14 - r, x - 180 + r, y - 14 + r], fill=acc + (a,))
        _px = max(22, fit_px(p, 34, _col_w, font_path=F_SERIF, track=0.0))
        lay = text_layer(p, _px, WHITE, x, y, font_path=F_SERIF, anchor="ls", track=0.0, a=a / 255)
        img.alpha_composite(lay)
    if _есть_окно:
        _fc = os.path.dirname(os.path.abspath(__file__))
        if _fc not in sys.path:
            sys.path.insert(0, _fc)
        from olga_cards import _georadar_okno
        _окно_box = (int(_w_eff) + 40, int(H * 0.5 - 150), 420, 300)
        _georadar_okno(img, channel, video=video, photo=photo, t=real_t,
                       dur=dur, box=_окно_box)
    img = img.convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P19 · kompas — КОМПАС
# источник: scenes6.kompas — кольцо с 36 делениями, стрелка мечется
# затухающими колебаниями (exp-decay sine) и останавливается на курсе,
# дву­тоновая стрелка (красный нос / серый хвост).
# ===========================================================================
_СТОРОНЫ = {"С": -90, "В": 0, "Ю": 90, "З": 180}


def kompas(out=None, t=None, accent="", value="", channel="", watermark="",
          dur=6.0, sfx=None, **_):
    """P19. --value — угол 0-360 либо буква С/В/Ю/З, --accent — подпись
    под циферблатом."""
    tt, real_t = _settle(t, 2.0, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=31)
    d = ImageDraw.Draw(img)
    cx, cy, R = W / 2, H * 0.46, 280
    a = int(255 * clamp(tt * 3))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(150, 150, 156, a), width=4)
    for i in range(36):
        ang = math.radians(i * 10)
        L = 22 if i % 9 == 0 else 11
        x0, y0 = cx + (R - 4) * math.cos(ang), cy + (R - 4) * math.sin(ang)
        x1, y1 = cx + (R - 4 - L) * math.cos(ang), cy + (R - 4 - L) * math.sin(ang)
        d.line([(x0, y0), (x1, y1)], fill=(150, 150, 156, a), width=2)
    # СТОРОНЫ СВЕТА НА ЦИФЕРБЛАТЕ (27.11.2026, его слово: «разбавить
    # надписями» — принят условно, был самым голым из 12 на отборе).
    img = img.convert("RGBA")
    for letter, deg in _СТОРОНЫ.items():
        rad = math.radians(deg)
        lx = cx + (R - 54) * math.cos(rad)
        ly = cy + (R - 54) * math.sin(rad)
        lay = text_layer(letter, 38, WHITE, lx, ly + 14, font_path=F_SANS,
                         anchor="mm", track=0.0, a=clamp(tt * 3))
        img.alpha_composite(lay)
    img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    v = str(value).strip().upper()
    target = _СТОРОНЫ.get(v)
    if target is None:
        try:
            target = float(v or 0)
            if target > 180:
                target -= 360
        except ValueError:
            target = 0.0
    kk = clamp(tt)
    swing = 140 * math.exp(-3.2 * kk) * math.sin(kk * 22.0) + \
        target * smoother(min(1.0, kk * 1.3))
    ang = math.radians(swing)
    tip = (cx + (R - 40) * math.cos(ang), cy + (R - 40) * math.sin(ang))
    tail = (cx - (R - 70) * math.cos(ang), cy - (R - 70) * math.sin(ang))
    px, py = -math.sin(ang) * 16, math.cos(ang) * 16
    d.polygon([tip, (cx + px, cy + py), (cx - px, cy - py)], fill=acc + (a,))
    d.polygon([tail, (cx + px, cy + py), (cx - px, cy - py)], fill=(200, 200, 206, a))
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=WHITE + (a,))
    # ОКОШКО ОТСЧЁТА (27.11.2026, та же правка «разбавить надписями»):
    # рамка с градусом/буквой курса, как застеклённый индикатор прибора.
    kw = clamp((tt - 0.6) / 0.35)
    if kw > 0:
        bx, by, bw_, bh_ = cx + R + 50, cy - 36, 150, 72
        d.rectangle([bx, by, bx + bw_, by + bh_], outline=(150, 150, 156, int(255 * kw)), width=2)
        disp = v if v in _СТОРОНЫ else "%03d°" % (int(round(target)) % 360)
        img = img.convert("RGBA")
        lay = text_layer(disp, 40, acc, bx + bw_ / 2, by + bh_ / 2 + 14,
                         font_path=F_HEAD, anchor="mm", track=0.0, a=kw)
        img.alpha_composite(lay)
        img = img.convert("RGB")
        d = ImageDraw.Draw(img)
    img = img.convert("RGB")
    if accent:
        lay = text_layer(accent.strip().upper(), 38, WHITE, cx, cy + R + 64,
                         font_path=F_SANS, anchor="ms", track=0.05)
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P20 · chertezh — СИНЬКА ЧЕРТЕЖА
# источник: scenes6.chertezh — тёмно-синяя сетка с виньеткой, пунктирный
# маршрут проявляется по длине пути, точки с подписями «ПУНКТ N», стрелка
# в конце.
# ===========================================================================
def chertezh(out=None, t=None, accent="", items=None, channel="", watermark="",
            dur=6.0, sfx=None, **_):
    """P20. --accent — название объекта, --item (повторить 2-4 раза) —
    подпись у точки маршрута."""
    tt, real_t = _settle(t, 2.0, dur)
    acc = _accent(channel)
    BLUE = (18, 30, 48)
    im = Image.new("RGB", (W, H), BLUE)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 56):
        d.line([(x, 0), (x, H)], fill=(40, 56, 78), width=1)
    for y in range(0, H, 56):
        d.line([(0, y), (W, y)], fill=(40, 56, 78), width=1)
    img = vc.vignette(im, 0.32)
    pts_lbl = [str(p).strip() for p in (items or []) if str(p).strip()][:5] or ["ТОЧКА"]
    m = max(2, len(pts_lbl) + 1)
    path = [(W * (0.14 + 0.72 * i / (m - 1)),
             H * (0.68 if i % 2 == 0 else 0.34)) for i in range(m)]
    d = ImageDraw.Draw(img)
    kk = out_cubic(tt)
    total = sum(math.dist(path[i], path[i + 1]) for i in range(len(path) - 1))
    drawn = total * kk
    acc_len = 0.0
    for i in range(len(path) - 1):
        (xa, ya), (xb, yb) = path[i], path[i + 1]
        seg_len = math.dist(path[i], path[i + 1])
        if acc_len >= drawn:
            break
        frac = min(1.0, (drawn - acc_len) / seg_len)
        n_dash = int(seg_len * frac / 22)
        for j in range(n_dash):
            u0, u1 = j * 22 / seg_len, (j * 22 + 12) / seg_len
            d.line([(xa + (xb - xa) * u0, ya + (yb - ya) * u0),
                    (xa + (xb - xa) * u1, ya + (yb - ya) * u1)], fill=(205, 212, 222), width=3)
        acc_len += seg_len
    img = img.convert("RGBA")
    for i, (x, y) in enumerate(path[:-1]):
        ki = seg(tt, i / m, (i + 0.6) / m)
        if ki <= 0:
            continue
        a = int(255 * smoother(ki))
        d2 = ImageDraw.Draw(img)
        r = 9
        d2.ellipse([x - r, y - r, x + r, y + r], outline=(204, 34, 30, a), width=3)
        label = pts_lbl[i] if i < len(pts_lbl) else "ТОЧКА %d" % (i + 1)
        lay = text_layer(label[:24], 26, (205, 212, 222), x + 26, y - 22,
                         font_path=F_SANS, anchor="ls", track=0.08, a=a / 255)
        img.alpha_composite(lay)
    if kk >= 0.98 and len(path) >= 2:
        x, y = path[-1]
        d2 = ImageDraw.Draw(img)
        d2.polygon([(x + 34, y), (x + 6, y - 14), (x + 6, y + 14)], fill=(204, 34, 30, 255))
    img = img.convert("RGB")
    img = _kicker(img, (accent or "ЧЕРТЁЖ"), channel, color=acc)
    return _finish(img, out, real_t, dur, vig=0.3)


# ===========================================================================
# P16 · pustaya_shkala — ПУСТАЯ ШКАЛА СРОКА (перенесена 03.12.2026, его
# вопрос «почему не положить»). Источник — `~/kino-verica/engine/
# scenes5.py:pustye_grafy`: у каждого пункта списка пунктирная шкала со
# словом «СРОК:», но без единого заполненного значения; в конце шкалы
# гаснут, вместо них встаёт прочерк, внизу — итоговая подпись.
# ===========================================================================
def pustaya_shkala(out=None, t=None, items=None, itog="", channel="",
                    watermark="", dur=6.0, sfx=None, **_):
    """P16. --item (повторить 2-4 раза) — пункты списка, у каждого пустая
    шкала «СРОК:». --itog — итоговая подпись внизу (например «сроков нет»).

    БЫЛО ДО 5 ПУНКТОВ И ИТОГ НА y=H*0.88≈950 (18.12.2026) — при пяти
    пунктах нижняя строка последнего пункта уже сама садилась на y≈915,
    а «итог» на 950 падал в полосу субтитров (safe_area.py: POLOSA=0.18,
    граница y≈886) при ЛЮБОМ числе пунктов. Потолок пунктов снижен до 4,
    шаг и «итог» подняты — низ последнего пункта ≈714, «итог» ≈799, оба
    с запасом до границы."""
    items = [str(x).strip() for x in (items or []) if str(x).strip()][:4]
    if len(items) < 2:
        items = (items + ["ПУНКТ", "ПУНКТ"])[:2]
    n = len(items)
    step_items = 0.9 / n
    window = max(1.6, step_items * n + 1.1)
    tt, real_t = _settle(t, window, dur)
    k_items = clamp(tt / 0.55)
    k_flash = seg(tt, 0.65, 1.0)
    img = _graphite_bg(seed=37).convert("RGBA")
    lay = layer()
    d = ImageDraw.Draw(lay)
    f_num = vc.font(F_HEAD, 40 * SS)
    f_txt = vc.font(F_SERIF, 44 * SS)
    f_lab = vc.font(F_SANS, 28 * SS)
    f_dash = vc.font(F_HEAD, 44 * SS)
    f_itog = vc.font(F_HEAD, 46 * SS)
    for i, txt in enumerate(items):
        ki = seg(k_items, i / n, (i + 1) / n + 0.1)
        if ki <= 0:
            break
        a = int(255 * smoother(ki))
        y = H * 0.22 + i * 140
        dx = (1 - out_cubic(ki)) * 40
        tracked(d, (SAFE_X + 40 + dx) * SS, y * SS, "%02d" % (i + 1), f_num, GREY + (a,), 0.1, "ls")
        tracked(d, (SAFE_X + 120 + dx) * SS, y * SS, txt[:40], f_txt, WHITE + (a,), 0.04, "ls")
        tracked(d, (SAFE_X + 120 + dx) * SS, (y + 52) * SS, "СРОК:", f_lab, GREY + (a,), 0.3, "ls")
        gx0, gx1 = SAFE_X + 230 + dx, SAFE_X + 620 + dx
        for xx in range(int(gx0), int(gx1), 14):
            d.rectangle([xx * SS, (y + 54) * SS, (xx + 7) * SS, (y + 56) * SS], fill=GREY2 + (a,))
        if k_flash <= 0 and (int(tt * 2 + i) % 2 == 0):
            d.rectangle([(gx0 + 4) * SS, (y + 26) * SS, (gx0 + 7) * SS, (y + 56) * SS], fill=WHITE + (a,))
        if k_flash > 0:
            af = int(255 * smoother(k_flash))
            tracked(d, ((gx0 + gx1) / 2) * SS, (y + 52) * SS, "—", f_dash, (204, 34, 30) + (af,), 0.0, "ms")
    if itog:
        # Та же мина, что в shtamp_kaskad (найдено и там же починено 08.12.2026):
        # сегмент seg(tt, 0.8, 1.3) недостижим — tt клипуется settle'ом до 1.0,
        # подпись навсегда застревала на 40% непрозрачности; и тот же тёмный
        # (204, 34, 30) на графите не проходит порог контраста даже при 100%.
        ai = smoother(seg(tt, 0.8, 1.0))
        if ai > 0:
            tracked(d, W * SS / 2, H * 0.74 * SS, itog.upper(), f_itog,
                    (250, 150, 120) + (int(255 * ai),), 0.08, "ms")
    img = Image.alpha_composite(img, done(lay)).convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P17 · shtamp_kaskad — КАСКАД ШТАМПОВ (перенесена 03.12.2026, его вопрос).
# Источник — `~/kino-verica/engine/scenes6.py:shtamp`: несколько штампов с
# одной и той же надписью шлёпаются один за другим внахлёст под углом, в
# конце добавляется итоговое слово.
# ===========================================================================
_shtamp_cache = {}


def _shtamp_tex(text, color):
    key = (text, tuple(color))
    if key in _shtamp_cache:
        return _shtamp_cache[key]
    s = 2
    f = vc.font(F_HEAD, 84 * s)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = text_w(d0, text, f, 0.12)
    w, h = int(tw + 100 * s), 150 * s
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4 * s, 4 * s, w - 4 * s, h - 4 * s], radius=14 * s,
                         outline=color + (255,), width=6 * s)
    tracked(d, w / 2, h / 2 + 30 * s, text, f, color + (255,), 0.12, "ms")
    rng = np.random.default_rng(71)
    n = rng.random((h, w)).astype(np.float32)
    n2 = np.random.default_rng(72).random((h, w)).astype(np.float32)
    al = np.asarray(im.getchannel("A"), np.float32) * np.clip(0.35 + 0.9 * n * (0.6 + 0.6 * n2), 0, 1)
    im.putalpha(Image.fromarray(np.clip(al, 0, 255).astype(np.uint8), "L"))
    im = im.resize((w // s, h // s), Image.LANCZOS)
    _shtamp_cache[key] = im
    return im


def _stamp_hit(img, text, k, cx, cy, angle, color):
    if k <= 0:
        return
    im = _shtamp_tex(text, color)
    kk = out_expo(k)
    sc = 1.8 - 0.8 * kk
    rot = im.rotate(angle, Image.BICUBIC, expand=True)
    if sc != 1.0:
        rot = rot.resize((max(2, int(rot.size[0] * sc)), max(2, int(rot.size[1] * sc))), Image.LANCZOS)
    a_mask = rot.split()[3].point(lambda v: int(v * clamp(k * 3) * (0.55 + 0.45 * kk)))
    rot.putalpha(a_mask)
    img.alpha_composite(rot, (int(cx - rot.size[0] / 2), int(cy - rot.size[1] / 2)))


def shtamp_kaskad(out=None, t=None, text="", accent="", channel="",
                   watermark="", dur=5.0, sfx=None, **_):
    """P17. --text — надпись штампа (одна на все повторы, например «НЕ
    СБЫЛОСЬ»), --accent — итоговое слово в конце (необязательно)."""
    text = (text or "НЕ СБЫЛОСЬ").upper()
    n = 4
    step = 0.8 / n
    window = max(1.6, step * n + 0.9)
    tt, real_t = _settle(t, window, dur)
    img = _graphite_bg(seed=41).convert("RGBA")
    positions = [(W * 0.30, H * 0.40, -9), (W * 0.58, H * 0.46, 6),
                 (W * 0.42, H * 0.62, -4), (W * 0.65, H * 0.68, 10)]
    # БЫЛО (204, 34, 30) — тёмно-кирпичный красный, который даже на полной
    # непрозрачности и без фильтра JPEG не проходит порог «чернила ярче фона
    # на 110 из 255» на графитовом фоне (замер 08.12.2026: пик яркости кадра
    # 94-106 из нужных ~125+, контраст 0.00% — гейт `chitaemost.py` видит
    # пустой кадр, хотя штампы на экране есть). Ярче, тот же тон.
    КРАСНЫЙ_ШТАМП = (250, 150, 120)
    for i, (cx, cy, ang) in enumerate(positions[:n]):
        ki = seg(tt, i * step, i * step + 0.22)
        _stamp_hit(img, text, ki, cx, cy, ang, КРАСНЫЙ_ШТАМП)
    if accent:
        # БЫЛО seg(tt, 0.9, 1.3) — конец сегмента за пределами tt (клипуется
        # settle'ом до 1.0), слово навсегда застревало на четверти прозрачности,
        # контраст кадра — 0 (найдено 08.12.2026, его слово «чини»). Сегмент
        # теперь укладывается в [0,1] и доходит до полной непрозрачности к
        # моменту, когда штампы уже легли (step*n=0.8).
        ai = smoother(seg(tt, step * n, 1.0))
        if ai > 0:
            lay = layer()
            d = ImageDraw.Draw(lay)
            tracked(d, W * SS / 2, H * 0.85 * SS, accent.upper(),
                    vc.font(F_HEAD, 52 * SS), WHITE + (int(255 * ai),), 0.06, "ms")
            img = Image.alpha_composite(img, done(lay))
    img = img.convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# ФИНАЛЬНАЯ ОБРАБОТКА + СОХРАНЕНИЕ — ЕДИНАЯ ТОЧКА ДЛЯ ВСЕХ 12
# ===========================================================================
def _finish(img, out, real_t, dur, grain_k=0.03, vig=0.35, fi=0.3, fo=0.3):
    img = vc.finish(img, real_t, dur, fi=fi, fo=fo, grain_k=grain_k, vig=vig)
    if out:
        img.save(out, quality=92)
        return out
    return img


# ===========================================================================
# P25 · dokument_podsvetka — СКАН ДОКУМЕНТА С ПОДСВЕТКОЙ СТРОКИ (перенесена
# 08.12.2026, его отбор на дашборде). Источник — ~/kino-nostradamus/engine/
# n.py:scan_panel — архивная страница карточкой на столе, нужная строка
# подчёркнута красным, рядом плашка источника.
# ===========================================================================
def dokument_podsvetka(out=None, t=None, text="", accent="", kick="", channel="",
                        watermark="", dur=6.0, sfx=None, **_):
    """P25. --text — текст документа (несколько строк, перенос автоматом),
    --accent — короткая подсвеченная строка (печатается ниже текста,
    подчёркивается), --kick — подпись источника (издание/год/страница)."""
    tt, real_t = _settle(t, 1.6, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=43).convert("RGBA")
    k_in = smoother(seg(tt, 0.05, 0.6))
    if k_in > 0:
        cw, ch = 980, 560
        cx, cy = W * 0.46, H * 0.52
        paper_im = vc.paper(cw, ch, seed=11, tone=PAPER, dark=0.05)
        sh, sx, sy = vc.shadow_of((cw, ch), LAMP[0], LAMP[1], cx, cy, blur=30, a=160)
        img.paste(sh, (sx, sy), sh)
        d = ImageDraw.Draw(paper_im)
        lines = wrap((text or "ТЕКСТ ДОКУМЕНТА").upper(), 34, cw - 110, F_SERIF, 0.0)[:7]
        yy = 76
        for ln in lines:
            tracked(d, 56, yy, ln, vc.font(F_SERIF, 34), INK + (255,), 0.0, "ls")
            yy += 54
        if accent:
            yy += 14
            tracked(d, 56, yy, accent.upper(), vc.font(F_SERIF, 34), (170, 24, 24, 255), 0.0, "ls")
            d.line([54, yy + 10, cw - 56, yy + 10], fill=(170, 24, 24, 255), width=3)
        pic = paper_im.convert("RGBA")
        pic.putalpha(int(255 * k_in))
        img.alpha_composite(pic, (int(cx - cw / 2), int(cy - ch / 2)))
        if kick:
            lay = layer()
            dd = ImageDraw.Draw(lay)
            tw = text_w(dd, kick.upper(), vc.font(F_SANS, 24 * SS), 0.1) / SS
            x0, y0b = cx - cw / 2, cy - ch / 2 - 46
            dd.rectangle([x0 * SS, y0b * SS, (x0 + tw + 36) * SS, (y0b + 40) * SS],
                         fill=(10, 10, 12, int(230 * k_in)))
            dd.rectangle([x0 * SS, y0b * SS, (x0 + 4) * SS, (y0b + 40) * SS],
                         fill=acc + (int(255 * k_in),))
            tracked(dd, (x0 + 16) * SS, (y0b + 25) * SS, kick.upper(), vc.font(F_SANS, 24 * SS),
                    WHITE + (int(255 * k_in),), 0.1)
            img = Image.alpha_composite(img, done(lay))
    return _finish(img.convert("RGB"), out, real_t, dur)


# ===========================================================================
# P26 · kartochka_naklon — НАКЛОННАЯ КАРТОЧКА С УДАРНЫМ ТЕКСТОМ (перенесена
# 08.12.2026, его отбор). Источник — n.py:portret — изображение карточкой
# под углом с тенью, поверх наезжает крупный текст построчно.
# ===========================================================================
def _sketch_filler(w, h, acc, seed):
    """Набросок от руки (столбцы/линия-граф/круг) на листе бумаги — чтобы
    `kartochka_naklon` без --photo читался как НАМЕРЕННЫЙ рисунок-заметка,
    а не пустой/сломанный кадр (12.12.2026, его прямое слово: «пускай
    будет тот лист, но на этом листе фото, график, диаграмма, рисунки,
    иконки — всё что хочешь, лишь бы не пустовало»; живой повод — ЧЕТЫРЕ
    независимых случая за один день, разные вкладки, разные ролики).
    Чистые PIL-примитивы, без внешних файлов — надёжно в облаке."""
    rnd = random.Random(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = tuple(int(c * 0.45) for c in acc) + (190,)
    kind = rnd.choice(("bars", "line", "circle"))
    pad = int(w * 0.16)
    if kind == "bars":
        n = rnd.randint(4, 6)
        bw = (w - 2 * pad) / (n * 1.6)
        base_y = h * 0.62
        for i in range(n):
            bh = rnd.uniform(0.18, 0.42) * h
            x0 = pad + i * bw * 1.6
            d.rectangle([x0, base_y - bh, x0 + bw, base_y], outline=ink, width=4)
        d.line([(pad, base_y), (w - pad, base_y)], fill=ink, width=5)
    elif kind == "line":
        n = rnd.randint(5, 7)
        xs = [pad + i * (w - 2 * pad) / (n - 1) for i in range(n)]
        ys = [rnd.uniform(0.3, 0.6) * h for _ in range(n)]
        d.line(list(zip(xs, ys)), fill=ink, width=6, joint="curve")
        for x, y in zip(xs, ys):
            r = 9
            d.ellipse([x - r, y - r, x + r, y + r], outline=ink, width=4)
    else:
        cx, cy, r = w / 2, h * 0.42, min(w, h) * 0.22
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ink, width=6)
        a0 = rnd.uniform(0, 360)
        a1 = a0 + rnd.uniform(90, 230)
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=ink, width=14)
    # пара строк-«заметок» снизу — как пометки от руки, не текст-гейт
    ny = h * 0.78
    for i in range(rnd.randint(2, 3)):
        lw = rnd.uniform(0.3, 0.55) * (w - 2 * pad)
        d.line([(pad, ny + i * 34), (pad + lw, ny + i * 34)], fill=ink, width=4)
    return im


def kartochka_naklon(out=None, t=None, photo="", text="", channel="",
                      watermark="", dur=5.0, sfx=None, **_):
    """P26. --photo — картинка внутрь карточки (путь, необязательно —
    без неё карточка несёт набросок-заметку вместо фото, см.
    `_sketch_filler`), --text — ударный текст поверх, печатается построчно
    (разделяй «|», если нужно несколько строк)."""
    tt, real_t = _settle(t, 1.3, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=47).convert("RGBA")
    k_in = smoother(seg(tt, 0.0, 0.5))
    cw, ch = 760, 980
    ang = -4.0
    if photo:
        from video_okno import _photo_frame
        pic = _photo_frame(photo, (cw, ch)).convert("RGBA")
    else:
        pic = vc.paper(cw, ch, seed=17, tone=(196, 190, 176), dark=0.12).convert("RGBA")
        _seed = sum(ord(c) for c in (text or "nakl")) or 1
        pic.alpha_composite(_sketch_filler(cw, ch, acc, _seed))
    pic = pic.rotate(ang, Image.BICUBIC, expand=True)
    rw, rh = pic.size
    cx, cy = W * 0.70, H * 0.52
    sh, sx, sy = vc.shadow_of((rw, rh), LAMP[0], LAMP[1], cx, cy, blur=26, a=150)
    img.paste(sh, (sx, sy), sh)
    pic.putalpha(int(255 * k_in))
    img.alpha_composite(pic, (int(cx - rw / 2), int(cy - rh / 2)))
    lines = [ln for ln in (text or "").upper().split("|") if ln.strip()][:3] or ["ТЕКСТ"]
    lay = layer()
    d = ImageDraw.Draw(lay)
    n = len(lines)
    y0 = H * 0.5 - (n - 1) * 68
    for i, ln in enumerate(lines):
        ki = smoother(seg(tt, 0.15 + i * 0.22, 0.45 + i * 0.22))
        if ki <= 0:
            continue
        px = fit_px(ln, 96, W * 0.52, F_HEAD, 0.02)
        tracked(d, SAFE_X * SS, (y0 + i * 136) * SS, ln, vc.font(F_HEAD, px * SS),
                WHITE + (int(255 * ki),), 0.02, "ls")
    img = Image.alpha_composite(img, done(lay)).convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P27 · stena_ulik — СТЕНА КАДРОВ-УЛИК (перенесена 08.12.2026, его отбор).
# Источник — n.py:wall_layer — несколько скринов/вырезок вразнобой на
# тёмной стене, у каждой красная булавка.
# ===========================================================================
def stena_ulik(out=None, t=None, items=None, channel="", watermark="",
               dur=6.0, sfx=None, **_):
    """P27. --item (повторить 2-6 раз) — путь к картинке (скрин/вырезка/
    фото), каждая приходит на стену по очереди со своей булавкой."""
    tt, real_t = _settle(t, 1.8, dur)
    acc = _accent(channel)
    # «путь=подпись» / «подпись=путь» — тот же формат, что у chain_cards/dok_mosaic (его кадр 23.12, mv-2412 сц. 41: на стене
    # висели плитки с надписью «card_041.jpg=Ле Монд о воздушн…» — строка целиком ушла в открытие файла, файл не нашёлся,
    # заглушка нарисовала её текстом). Файла нет — ОШИБКА, а не заглушка.
    pics, podpisi = [], []
    for p in (items or []):
        s = str(p).strip()
        if not s:
            continue
        path, cap = s, ""
        if "=" in s:
            a, b = s.split("=", 1)
            if a.strip().lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                path, cap = a.strip(), b.strip()
            elif b.strip().lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                path, cap = b.strip(), a.strip()
        if not os.path.isfile(path):
            raise FileNotFoundError("stena_ulik: нет файла кадра «%s» (из --item «%s»)" % (path, s[:60]))
        pics.append(path); podpisi.append(cap)
    pics, podpisi = pics[:6], podpisi[:6]
    img = _graphite_bg(seed=53).convert("RGBA")
    if not pics:
        return _finish(img.convert("RGB"), out, real_t, dur)
    from video_okno import _photo_frame
    n = len(pics)
    cols = min(3, n)
    rows = (n + cols - 1) // cols
    cw, ch = 460, 320
    gx, gy = 40, 40
    tw = cols * cw + (cols - 1) * gx
    th = rows * ch + (rows - 1) * gy
    x0 = (W - tw) / 2
    y0 = (H - th) / 2
    rng = random.Random(11)
    for i, p in enumerate(pics):
        start_i = (i / (n - 1)) * 0.65 if n > 1 else 0.0
        ki = smoother(seg(tt, start_i, start_i + 0.35))
        if ki <= 0:
            continue
        col, row = i % cols, i // cols
        cx = x0 + col * (cw + gx) + cw / 2
        cy = y0 + row * (ch + gy) + ch / 2
        ang = rng.uniform(-6, 6)
        pic = _photo_frame(p, (cw, ch)).convert("RGBA")
        pic = pic.rotate(ang, Image.BICUBIC, expand=True)
        rw, rh = pic.size
        sh, sx, sy = vc.shadow_of((rw, rh), LAMP[0], LAMP[1], cx, cy, blur=16, a=140)
        img.paste(sh, (sx, sy), sh)
        pic.putalpha(int(255 * ki))
        img.alpha_composite(pic, (int(cx - rw / 2), int(cy - rh / 2)))
        if ki > 0.3:
            d = ImageDraw.Draw(img)
            r = 9
            pa = int(255 * clamp((ki - 0.3) / 0.2))
            d.ellipse([cx - r, cy - ch / 2 - 4 - r, cx + r, cy - ch / 2 - 4 + r],
                      fill=acc + (pa,))
            # подпись под кадром (из «путь=подпись»), одной строкой
            cap = podpisi[i] if i < len(podpisi) else ""
            if cap:
                try:
                    f = vc.font(F_SANS, 26)
                    cap1 = cap if len(cap) <= 34 else cap[:33].rsplit(" ", 1)[0] + "…"
                    d.text((cx, cy + ch / 2 + 18), cap1, fill=(235, 232, 225, pa), font=f, anchor="ma")
                except Exception:
                    pass
    img = img.convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P29 · poisk_naydeno — ПОИСК ПО ДОКУМЕНТУ + «НАЙДЕНО» (перенесена
# 08.12.2026, его отбор). Источник — k.py:search_field/found — поверх
# документа печатается запрос в строке поиска, рядом вспыхивает «НАЙДЕНО».
# ===========================================================================
def poisk_naydeno(out=None, t=None, text="", accent="", kick="", channel="",
                   watermark="", dur=5.0, sfx=None, **_):
    """P29. --text — поисковый запрос (печатается по буквам в строке
    поиска), --accent — короткая строка из документа под ней (контекст),
    --kick — подпись источника."""
    tt, real_t = _settle(t, 1.5, dur)
    acc = _accent(channel)
    img = _graphite_bg(seed=59).convert("RGBA")
    cw, ch = 1000, 420
    cx, cy = W / 2, H * 0.5
    k_in = smoother(seg(tt, 0.0, 0.4))
    if k_in > 0:
        paper_im = vc.paper(cw, ch, seed=23, tone=PAPER, dark=0.08)
        sh, sx, sy = vc.shadow_of((cw, ch), LAMP[0], LAMP[1], cx, cy, blur=28, a=150)
        img.paste(sh, (sx, sy), sh)
        d = ImageDraw.Draw(paper_im)
        if accent:
            for i, ln in enumerate(wrap(accent.upper(), 30, cw - 100, F_SERIF, 0.0)[:4]):
                tracked(d, 50, 54 + i * 46, ln, vc.font(F_SERIF, 30), INK + (255,), 0.0, "ls")
        pic = paper_im.convert("RGBA")
        pic.putalpha(int(255 * k_in))
        img.alpha_composite(pic, (int(cx - cw / 2), int(cy - ch / 2)))
    query = (text or "").upper()
    k_type = clamp(seg(tt, 0.25, 0.7))
    shown = query[:max(0, int(len(query) * k_type + 0.999))]
    bw, bh = cw - 40, 86
    bx, by = cx - bw / 2, cy - bh / 2
    lay = layer()
    d2 = ImageDraw.Draw(lay)
    a_box = int(255 * smoother(seg(tt, 0.2, 0.45)))
    d2.rounded_rectangle([bx * SS, by * SS, (bx + bw) * SS, (by + bh) * SS], radius=10 * SS,
                          fill=(18, 18, 22, a_box), outline=WHITE + (a_box,), width=2 * SS)
    tracked(d2, (bx + 28) * SS, (by + bh / 2 + 14) * SS, shown + ("|" if 0 < k_type < 1 else ""),
            vc.font(F_SANS, 42 * SS), WHITE + (a_box,), 0.0, "ls")
    k_found = smoother(seg(tt, 0.75, 0.95))
    if k_found > 0:
        label_w = text_w(d2, "НАЙДЕНО", vc.font(F_HEAD, 34 * SS), 0.08) / SS
        fx0 = bx + bw - label_w - 40
        fy = by + bh + 36
        d2.rectangle([fx0 * SS, fy * SS, (fx0 + label_w + 32) * SS, (fy + 48) * SS],
                      fill=acc + (int(220 * k_found),))
        tracked(d2, (fx0 + 16) * SS, (fy + 32) * SS, "НАЙДЕНО", vc.font(F_HEAD, 34 * SS),
                WHITE + (int(255 * k_found),), 0.08, "ls")
    img = Image.alpha_composite(img, done(lay))
    if kick:
        lay2 = layer()
        d3 = ImageDraw.Draw(lay2)
        a_k = int(255 * smoother(seg(tt, 0.0, 0.3)))
        tracked(d3, SAFE_X * SS, (H - SAFE_Y - 10) * SS, kick.upper(), vc.font(F_SANS, 24 * SS),
                GREY + (a_k,), 0.14, "ls")
        img = Image.alpha_composite(img, done(lay2))
    img = img.convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P11 · reshetka_schetchik — СЧЁТЧИК С ТОЧЕЧНОЙ РЕШЁТКОЙ (перенесена
# 08.12.2026, его отбор). Источник — ~/kino-verica/engine/scenes4.py:
# genom_pole — решётка точек наливается слева направо построчно, под ней
# растёт крупное число итога.
# ===========================================================================
def reshetka_schetchik(out=None, t=None, value="", accent="", channel="",
                        watermark="", dur=6.0, sfx=None, **_):
    """P11. --value — итоговое число (например «100 000»), --accent —
    подпись-единица под числом (например «ГЕНОМОВ»)."""
    tt, real_t = _settle(t, 2.0, dur)
    acc = _accent(channel)
    lay = layer()
    d = ImageDraw.Draw(lay)
    cols, rows = 50, 16
    x0, y0 = SAFE_X + 60, H * 0.22
    gx = (W - 2 * SAFE_X - 120) / (cols - 1)
    gy = (H * 0.36) / (rows - 1)
    kk = clamp(tt)
    total = cols * rows
    m = kk * total
    for i in range(total):
        ki = clamp(m - i)
        if ki <= 0:
            break
        r, c = divmod(i, cols)
        x, y = x0 + c * gx, y0 + r * gy
        rad = (3.2 + 2.5 * (1 - ki)) * SS
        fresh = clamp(1 - (m - i) / 60.0)
        col = vc.mix(WHITE, acc, fresh)
        d.ellipse([x * SS - rad, y * SS - rad, x * SS + rad, y * SS + rad],
                  fill=col + (int(255 * (0.55 + 0.45 * ki)),))
    if kk >= 0.98:
        v = (value or "0").upper()
        num_px = fit_px(v, 150, W - 2 * SAFE_X, F_HEAD, 0.04)
        a2 = clamp((kk - 0.98) * 50)
        lay2 = layer()
        d2 = ImageDraw.Draw(lay2)
        # БЫЛО H*0.78 (18.12.2026) — подпись-единица под числом (+56) садилась
        # на y≈898, за границей субтитров (safe_area.py POLOSA=0.18, граница
        # y≈886); поймано реальным OCR-прогоном ещё 14.12. Число подняли на
        # H*0.72 — подпись теперь на y≈834, с запасом ~32px.
        tracked(d2, W / 2 * SS, H * 0.72 * SS, v, vc.font(F_HEAD, num_px * SS),
                acc + (int(255 * a2),), 0.04, "ms")
        if accent:
            tracked(d2, W / 2 * SS, (H * 0.72 + 56) * SS, accent.upper(), vc.font(F_SANS, 36 * SS),
                    WHITE + (int(255 * a2),), 0.1, "ms")
        lay = Image.alpha_composite(lay, lay2)
    img = Image.alpha_composite(_graphite_bg(seed=67).convert("RGBA"), done(lay))
    img = img.convert("RGB")
    return _finish(img, out, real_t, dur)


# ===========================================================================
# P12 · liniya_do_daty — ЛИНИЯ ЖИЗНИ ДО ДАТЫ (перенесена 08.12.2026, его
# ПОВТОРНЫЙ отбор — ранее отклонена 27.11 «слишком пусто»; тот же класс
# брака гейта читаемости, что чинили сегодня у shtamp_kaskad/chertezh, так
# что отказ мог быть ложным. Источник — scenes3.py:liniya_zhizni, СИЛЬНО
# упрощена (один бегунок до одной даты вместо трёх вех с движением камеры —
# то держалось только на тексте конкретного фильма, не переносится).
# ===========================================================================
def liniya_do_daty(out=None, t=None, value="", accent="", kick="", channel="",
                    watermark="", dur=6.0, sfx=None, **_):
    """P12. --value — дата/год, к которой бежит отсчёт (например «2036»),
    --accent — подпись вехи (например «ПОСЛЕДНИЙ ДЕНЬ»), --kick — строка
    ниже (например «до дня, когда власть можно передать»)."""
    tt, real_t = _settle(t, 2.2, dur)
    acc = _accent(channel)
    y = H * 0.55
    k_line = smoother(seg(tt, 0.05, 0.55))
    x0 = SAFE_X
    x_end = SAFE_X + (W - 2 * SAFE_X) * out_cubic(k_line)
    lay = layer()
    d = ImageDraw.Draw(lay)
    d.line([(x0 * SS, y * SS), (x_end * SS, y * SS)], fill=GREY2 + (255,), width=3 * SS)
    k_run = smoother(seg(tt, 0.3, 0.9))
    bx = lerp(x0, W * 0.74, out_cubic(k_run))
    if k_run > 0:
        d.line([(x0 * SS, y * SS), (bx * SS, y * SS)], fill=acc + (255,), width=4 * SS)
        g = layer()
        dg = ImageDraw.Draw(g)
        dg.ellipse([(bx - 30) * SS, (y - 30) * SS, (bx + 30) * SS, (y + 30) * SS], fill=acc + (140,))
        g = g.filter(ImageFilter.GaussianBlur(10 * SS))
        lay = Image.alpha_composite(lay, g)
        d = ImageDraw.Draw(lay)
        d.ellipse([(bx - 11) * SS, (y - 11) * SS, (bx + 11) * SS, (y + 11) * SS], fill=acc + (255,))
    k_lbl = smoother(seg(tt, 0.85, 1.0))
    if k_lbl > 0:
        rise = (1 - out_cubic(k_lbl)) * 30
        tracked(d, bx * SS, (y - 60 - rise) * SS, (value or "").upper(), vc.font(F_HEAD, 96 * SS),
                acc + (int(255 * k_lbl),), 0.04, "ms")
        if accent:
            tracked(d, bx * SS, (y - 150 - rise) * SS, accent.upper(), vc.font(F_HEAD, 48 * SS),
                    WHITE + (int(255 * k_lbl),), 0.06, "ms")
        if kick:
            tracked(d, bx * SS, (y + 80) * SS, kick.upper(), vc.font(F_SANS, 30 * SS),
                    GREY + (int(255 * k_lbl),), 0.2, "ms")
    img = Image.alpha_composite(_graphite_bg(seed=61).convert("RGBA"), done(lay))
    img = img.convert("RGB")
    return _finish(img, out, real_t, dur)
