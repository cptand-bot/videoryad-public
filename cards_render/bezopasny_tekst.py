#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""БЕЗОПАСНЫЙ ТЕКСТ ДЛЯ ВСЕХ КАРТОЧЕК — одна защита на весь рендер (27.12.2026).

Его слова 27.12 по сданным роликам: «все фразы вылетают за экран, нечитаемы» и «надписи карточек
прячутся под субтитрами… проверить каждую карточку, чтобы ни одна надпись не попадала под субтитры».
Замер по пяти темам дня: 44 карточки из 190 с текстом в полосе субтитров, 25 видов, половина — старые
модули (video_okno, stena_ulik, oskolki, vesy, zal, gruppa_podsvetka), куда точечная защита не доставала.

Решение: подменяем PIL.ImageDraw.Draw на весь процесс рендера. Каждый Draw, где бы его ни создали
(холст, слой rgba, старый модуль), умеет две вещи:
  1) ШИРИНА: надпись, не влезающая от своей точки до края кадра (поле 3 %), ужимается до 55 % кегля,
     дальше подрезается с многоточием;
  2) ПОЛОСА СУБТИТРОВ: всё, что рисуется ниже 0.78 высоты кадра, поднимается на эту границу
     (субтитры канала: кегль 52, отступ 75, две строки + подложка ≈ нижние 20 %).
Включается вызовом vklyuchit() — его делает render_cards.py (вход облачного рендера) и novye_2612.
Выключить для отладки: BEZOPASNY_TEKST=0.
"""
import os
from PIL import Image, ImageDraw, ImageFont

BAND = float(os.environ.get("BEZOPASNY_BAND", "0.78"))
MIN_K = 0.55
_orig_Draw = ImageDraw.Draw
_vkl = False


class _SafeDraw:
    __slots__ = ("_d", "_W", "_H")

    def __init__(self, d, W, H):
        object.__setattr__(self, "_d", d); object.__setattr__(self, "_W", W); object.__setattr__(self, "_H", H)

    def __getattr__(self, n):
        return getattr(self._d, n)

    def __setattr__(self, n, v):
        setattr(self._d, n, v)

    def _fit(self, x, s, font, anchor):
        d = self._d; W = self._W; MX = W * 0.03
        a = (anchor or "la")
        try:
            w = d.textlength(s, font=font)
        except Exception:
            return s, font
        if a[0] == "r":
            room = x - MX
        elif a[0] in "mc":
            room = 2 * min(x - MX, W - MX - x)
        else:
            room = W - MX - x
        room = max(room, 120.0)
        if w <= room:
            return s, font
        size = getattr(font, "size", 0) or 0; path = getattr(font, "path", "") or ""
        f = font; k = 1.0
        while size and path and w > room and k > MIN_K:
            k -= 0.07
            try:
                f = ImageFont.truetype(path, max(10, int(size * k)))
            except Exception:
                break
            w = d.textlength(s, font=f)
        if w > room and len(s) > 1:
            lo, hi = 1, len(s)
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if d.textlength(s[:mid] + "…", font=f) <= room:
                    lo = mid
                else:
                    hi = mid - 1
            s = s[:lo] + "…"
        return s, f

    def _lift(self, xy, anchor, font=None):
        """Поднять точку так, чтобы НИЗ текста не заходил за границу полосы.
        У якоря сверху (la/lt/ma…) тело текста лежит НИЖЕ точки — учитываем высоту кегля;
        у якоря по базовой линии/низу (ls/ld/lb) точка и есть низ."""
        try:
            x, y = float(xy[0]), float(xy[1])
        except Exception:
            return xy
        a = (anchor or "la"); v = a[1] if len(a) > 1 else "a"
        size = float(getattr(font, "size", 0) or 0)
        lim = self._H * BAND
        if v in ("a", "t"):
            lim -= size * 1.15
        elif v == "m":
            lim -= size * 0.6
        if y > lim:
            return (x, lim)
        return xy

    def text(self, xy, text, fill=None, font=None, anchor=None, *a, **kw):
        s = "" if text is None else str(text)
        if not s:
            return self._d.text(xy, s, fill=fill, font=font, anchor=anchor, *a, **kw)
        try:
            xy = self._lift(xy, anchor, font)
            if font is not None and "\n" not in s:
                s, font = self._fit(float(xy[0]), s, font, anchor)
        except Exception:
            pass
        return self._d.text(xy, s, fill=fill, font=font, anchor=anchor, *a, **kw)

    # 27.12 ПОДЛОЖКА-ФОТО (fon_karty): виды, которые заливают весь кадр или его половины сплошным цветом
    # (dva_ekrana, zal_*, бланки), закрывали бы фото целиком. Большая сплошная заливка (≥ 30 % кадра) при
    # активной подложке рисуется ПОЛУПРОЗРАЧНОЙ — графика остаётся, фото просвечивает.
    def _bolshoy(self, xy):
        try:
            (x0, y0), (x1, y1) = (xy[0], xy[1]) if isinstance(xy[0], (list, tuple)) else ((xy[0], xy[1]), (xy[2], xy[3]))
            return abs((x1 - x0) * (y1 - y0)) >= 0.30 * self._W * self._H
        except Exception:
            return False

    def _poluprozrachno(self, metod, xy, fill, kw):
        try:
            import fon_karty as _fk
            if getattr(_fk, "_FON", None) is None or fill is None:
                return False
            im = getattr(self._d, "_image", None)
            if im is None or im.mode not in ("RGB", "RGBA"):
                return False
            if isinstance(fill, (list, tuple)) and len(fill) >= 4 and fill[3] < 255:
                return False                      # уже полупрозрачно — вид знает, что делает
            col = tuple(fill[:3]) if isinstance(fill, (list, tuple)) else fill
            # СВЕТЛАЯ «БУМАГА»/БЛАНК — НЕ ТЁМНЫЙ ФОН-«СТЕНА» (29.12.2026, улов dosye_shtamp,
            # ds-2912-3 сц.58: лист дела (226,220,200) попал под то же правило 178/255, что и
            # тёмные заливки dva_ekrana/zal_* — получилась серая муть поверх тёмного фото,
            # тёмный текст дела на ней утонул («пустая плашка без текста»). Светлой заливке
            # (её и задумывали как ПОВЕРХНОСТЬ ПОД ТЕКСТ, не как фон для просвечивания фото)
            # оставляем почти полную непрозрачность — тёмной «стене» прежняя доля, для неё
            # просвечивание и задумано.
            try:
                _r, _g, _b = col if isinstance(col, (list, tuple)) else (col, col, col)
                _luma = 0.299 * _r + 0.587 * _g + 0.114 * _b
            except Exception:
                _luma = 0
            _alpha = 232 if _luma >= 150 else 178
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dl = _orig_Draw(lay)
            getattr(dl, metod)(xy, fill=col + (_alpha,) if isinstance(col, tuple) else col, **kw)
            if im.mode == "RGBA":
                im.alpha_composite(lay)
            else:
                im.paste(Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB"))
            return True
        except Exception:
            return False

    def _lift_box(self, xy):
        """Поднять ПЛАШКУ (не фон на весь кадр) выше полосы субтитров — то же самое,
        что `_lift` уже делает тексту (29.12.2026, улов `protiv`, mv-2912-2 сц.81:
        нижняя плашка кончалась в 16 px от границы полосы субтитров — bezopasny_tekst
        её не поднимал, потому что ловит только `.text()`, а плашка рисуется
        прямоугольником). Полноэкранные/полукадровые заливки (`_bolshoy`, ≥30 % кадра
        и выше) не трогаем — это фон, не плашка под текст."""
        try:
            (x0, y0), (x1, y1) = (xy[0], xy[1]) if isinstance(xy[0], (list, tuple)) else ((xy[0], xy[1]), (xy[2], xy[3]))
        except Exception:
            return xy
        h = y1 - y0
        if h <= 0 or h >= 0.40 * self._H:
            return xy
        lim = self._H * BAND
        if y1 > lim:
            dy = y1 - lim
            y0 -= dy; y1 -= dy
            if isinstance(xy[0], (list, tuple)):
                return [(x0, y0), (x1, y1)]
            return (x0, y0, x1, y1)
        return xy

    def rectangle(self, xy, fill=None, outline=None, width=1, *a, **kw):
        xy = self._lift_box(xy)
        if fill is not None and self._bolshoy(xy) and self._poluprozrachno("rectangle", xy, fill, {}):
            if outline is not None:
                self._d.rectangle(xy, fill=None, outline=outline, width=width)
            return None
        return self._d.rectangle(xy, fill=fill, outline=outline, width=width, *a, **kw)

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1, *a, **kw):
        xy = self._lift_box(xy)
        if fill is not None and self._bolshoy(xy) and self._poluprozrachno("rounded_rectangle", xy, fill, {"radius": radius}):
            if outline is not None:
                self._d.rounded_rectangle(xy, radius=radius, fill=None, outline=outline, width=width)
            return None
        return self._d.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width, *a, **kw)

    def multiline_text(self, xy, text, fill=None, font=None, anchor=None, *a, **kw):
        try:
            xy = self._lift(xy, anchor, font)
        except Exception:
            pass
        return self._d.multiline_text(xy, text, fill=fill, font=font, anchor=anchor, *a, **kw)


def _Draw(im, mode=None):
    d = _orig_Draw(im, mode) if mode is not None else _orig_Draw(im)
    try:
        W, H = im.size
    except Exception:
        return d
    if W < 640 or H < 360:          # миниатюры, иконки, листы — не трогаем
        return d
    return _SafeDraw(d, W, H)


def vklyuchit():
    """Подменить ImageDraw.Draw на весь процесс. Повторный вызов безвреден."""
    global _vkl
    if _vkl or os.environ.get("BEZOPASNY_TEKST", "1") == "0":
        return False
    ImageDraw.Draw = _Draw
    _vkl = True
    return True


def vyklyuchit():
    global _vkl
    ImageDraw.Draw = _orig_Draw; _vkl = False
