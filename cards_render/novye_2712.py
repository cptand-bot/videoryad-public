#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НОЧНАЯ СОТНЯ 27.12.2026 — виды карточек из прототипов, принятых автором («беру все, раскатывай на завтра»).
Девять семей (А карты · Б числа · В документы · Г персоны · Е открывашки · Ж военная схема · З экономика · И эфир · К слово), 90 видов.
Интерфейс рисовалки облака: fn(out=None, *, ..., watermark="", seconds=6.0, t=None, sfx=None, palitra="") — кадр момента t или постер в out.
ПРАВИЛО: содержательные данные (числа, подписи, точки) приходят ПАРАМЕТРАМИ (--title/--kick/--text/--value/--row/--tochki/--author/--source/--stamp/--fix/--accent/--oblasti);
значения по умолчанию — только для постера-проверки, дверь card_put требует обязательные поля вида. Текст внутри полей 5 %, ничего поверх другого текста."""
import json, math, os, random, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from novye_2612 import (W, H, MX, MY, BG, INK, GREY, RED, GOLD, BLUE, TEAL, _font, HEAD, BODY, BODYB, clamp, seg, ease_out, ease_out_expo, ease_io,
                        rgba, over, text_fit, plate, _title, _kicker, znak, geo, polys, en, EN_RU, Okno, draw_country, shared_border, glow_line, _tochki, _hav, _wrap, _rows)
PAPER = (232, 228, 216); INKD = (40, 38, 36)
def _num(s, default=0.0):
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(s or "")); return float(m.group(0).replace(",", ".")) if m else default
class _SafeDraw:
    """27.12 ЕГО СЛОВО по сданному ролику: «все фразы вылетают за экран, нечитаемы».
    Причина: 76 мест в модуле рисуют текст напрямую d.text(), без ограничения ширины —
    длинная строка уезжает за правый край («500 ЗАДЕРЖ» вместо «500 ЗАДЕРЖАНИЙ»).
    Обёртка ловит это на ВСЕХ видах сразу: если надпись не влезает в поле (MX слева и справа),
    шрифт ужимается до 55 % кегля, а если и этого мало — строка подрезается по месту с многоточием.
    Остальные вызовы (ellipse, line, rectangle) идут в настоящий Draw без изменений."""
    __slots__ = ("_d",)
    def __init__(self, d): object.__setattr__(self, "_d", d)
    def __getattr__(self, n): return getattr(self._d, n)
    # 27.12 ЕГО СЛОВО (повторяющаяся беда): «надписи карточек прячутся под субтитрами».
    # Субтитры канала: кегль 52, отступ снизу 75 → полоса примерно от 0.86*H до низа кадра
    # (две строки + подложка). Всё, что рисуется ниже SUB_Y, поднимается над полосой.
    # 27.12 ЕГО СЛОВО (карточка 48): «надписи тоже попадут под субтитры… чтобы ни одна надпись
    # не попадала под субтитры». Порог 0.84 оставлял надпись ровно на кромке полосы — поднят до 0.78.
    SUB_Y = H * 0.78

    def text(self, xy, s, font=None, fill=None, anchor=None, **kw):
        d = self._d; s = "" if s is None else str(s)
        try:
            if float(xy[1]) > _SafeDraw.SUB_Y:
                a2 = (anchor or "la")
                lift = _SafeDraw.SUB_Y
                if len(a2) > 1 and a2[1] in ("d", "s", "b"):   # якорь по низу — поднимаем выше
                    lift = _SafeDraw.SUB_Y
                xy = (xy[0], lift)
        except Exception:
            pass
        if not s or font is None:
            return d.text(xy, s, font=font, fill=fill, anchor=anchor, **kw)
        try:
            x, y = float(xy[0]), float(xy[1])
            a = (anchor or "la")
            def _w(f):
                try: return d.textlength(s, font=f)
                except Exception: return 0.0
            # сколько места есть вправо/влево от точки с учётом поля MX
            if a[0] == "r":   room = x - MX
            elif a[0] in "mc": room = 2 * min(x - MX, W - MX - x)
            else:              room = W - MX - x
            room = max(room, 120.0)
            f = font; w = _w(f)
            if w > room:
                size = getattr(font, "size", 0) or 0
                path = getattr(font, "path", "") or ""
                k = 1.0
                while size and path and w > room and k > 0.55:
                    k -= 0.07
                    try: f = ImageFont.truetype(path, max(10, int(size * k)))
                    except Exception: break
                    w = _w(f)
                if w > room and s:
                    lo, hi = 1, len(s)
                    while lo < hi:
                        mid = (lo + hi + 1) // 2
                        if _w(ImageFont.truetype(path, max(10, int(size * k))) if False else f) and d.textlength(s[:mid] + "…", font=f) <= room:
                            lo = mid
                        else:
                            hi = mid - 1
                    s = (s[:lo] + "…") if lo >= 1 else s
            return d.text((x, y), s, font=f, fill=fill, anchor=anchor, **kw)
        except Exception:
            return d.text(xy, s, font=font, fill=fill, anchor=anchor, **kw)


def _canvas(title=""):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = _SafeDraw(ImageDraw.Draw(im)); _title(d, title); return im, d
def _base_map(ok, hot="Ukraine", extra=()):
    """27.12 ЕГО СЛОВО по сцене 57 (Гавана): «почему не поставить Кубу, почему не карту полноценную,
    если Куба — рядом должна быть Флорида и Карибский бассейн, узнаваемая».
    Было: жёсткий список соседей Украины + extra из Европы и Ближнего Востока — на карте Кубы не рисовалось
    НИЧЕГО, оставалась одна точка на пустом фоне. Стало: рисуем ВСЕ страны, попадающие в окно карты,
    где бы оно ни было — Куба, Флорида, Карибы, Аргентина, Фолкленды. Подсветка hot поверх, как раньше."""
    im = Image.new("RGBA", (W, H), BG + (255,)); lay = rgba()
    nazv = []
    try:
        for f in geo()["features"]:
            pr = f.get("properties") or {}
            a = pr.get("ADMIN") or pr.get("admin") or pr.get("NAME") or ""
            if not a:
                continue
            rings = polys(a)
            if not rings:
                continue
            xs = [x for r in rings for x, y in r]; ys = [y for r in rings for x, y in r]
            if not xs:
                continue
            # страна попадает в окно, если её габариты пересекаются с окном
            if max(xs) < ok.lon0 or min(xs) > ok.lon1 or max(ys) < ok.lat0 or min(ys) > ok.lat1:
                continue
            nazv.append(a)
    except Exception:
        nazv = []
    if not nazv:   # страховка: прежний набор, если геоданные не прочитались
        nazv = ["Ukraine", "Russia", "Belarus", "Poland", "Moldova", "Romania", "Hungary", "Slovakia",
                "Turkey", "Bulgaria", "Georgia", "Lithuania", "Latvia", "Finland"] + [en(x) for x in extra]
    for a in nazv[:60]:
        try: draw_country(lay, ok, en(a), (30, 32, 38, 255), (70, 72, 80, 255), 1)
        except Exception: pass
    if hot: draw_country(lay, ok, en(hot), (42, 44, 52, 255), (100, 102, 110, 255), 2)
    return over(im, lay)
def _okno_for(pts, padk=1.3):
    lons = [p[1] for p in pts]; lats = [p[2] for p in pts]; pad = max(0.25, (max(lons) - min(lons)) * 0.9, (max(lats) - min(lats)) * 1.2)
    return Okno(min(lons) - pad * padk, max(lons) + pad * padk, min(lats) - pad * 0.8, max(lats) + pad * 0.8)
def _ring(im, x, y, t, t0=0.6, col=RED, n=3, rmax=90):
    for i in range(n):
        ph = ((t - t0) / 1.4 + i / n) % 1.0
        if t > t0:
            r = 16 + rmax * ph; a = int(210 * (1 - ph)); l = rgba(); ImageDraw.Draw(l).ellipse([x - r, y - r, x + r, y + r], outline=col + (a,), width=4); im = over(im, l)
    return im
def _siluet(d, x, y, h=300, col=(60, 62, 70), k=1.0):
    if k <= 0.02: return
    r = h * 0.17 * k; d.ellipse([x - r, y - h * 0.5 * k, x + r, y - h * 0.5 * k + 2 * r], fill=col); d.rounded_rectangle([x - h * 0.32 * k, y - h * 0.5 * k + 2 * r + 12, x + h * 0.32 * k, y + h * 0.5 * k], radius=int(h * 0.12), fill=col)
def _sheet(d, x, y, w, h, k=1.0): d.rectangle([x + 12, y + 12 + (1 - k) * 40, x + w + 12, y + h + 12 + (1 - k) * 40], fill=(0, 0, 0)); d.rectangle([x, y + (1 - k) * 40, x + w, y + h + (1 - k) * 40], fill=PAPER)
def _wrap_lines(d, text, f, maxw, nmax=6):
    lines, cur = [], ""
    for w in str(text).split():
        tr = (cur + " " + w).strip()
        if d.textlength(tr, font=f) > maxw and cur: lines.append(cur); cur = w
        else: cur = tr
    if cur: lines.append(cur)
    return lines[:nmax]

# ═══════════════ А · КАРТЫ ═══════════════
def _a_front_sdvig(t, T, tochki=(), rows=(), title="", kick="", **_):
    """--tochki города; --row «БЫЛО|долг,шир;долг,шир;…» и «СТАЛО|…» — две линии фронта (координаты через ;)"""
    def parse(r):
        try: return [(float(a), float(b)) for a, b in (x.split(",") for x in r[1].split(";"))]
        except Exception: return []
    rr = {r[0].upper(): parse(r) for r in _rows(rows) if len(r) > 1}
    old = rr.get("БЫЛО") or [(37.1, 49.3), (37.3, 48.9), (37.45, 48.6), (37.7, 48.3), (37.9, 47.9)]; new = rr.get("СТАЛО") or [(37.1, 49.3), (37.35, 48.9), (37.55, 48.62), (37.9, 48.35), (38.05, 47.95)]
    pts = _tochki(tochki) or [("СЛАВЯНСК", 37.62, 48.85), ("КРАМАТОРСК", 37.58, 48.72)]
    ok = _okno_for([("", lo, la) for lo, la in old + new] + pts); im = _base_map(ok); d = ImageDraw.Draw(im)
    k = ease_io(seg(t, 1.4, 3.4)); cur = [ok.xy(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for a, b in zip(old, new)]
    l = rgba(); ImageDraw.Draw(l).line([ok.xy(*p) for p in old], fill=GREY + (160,), width=4, joint="curve"); im = over(im, l); l = rgba(); glow_line(l, cur, RED, 8); im = over(im, l); d = ImageDraw.Draw(im)
    for nm, lo, la in pts: x, y = ok.xy(lo, la); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=INK); d.text((x - 16, y - 18), nm.upper(), font=_font(HEAD, 30), fill=INK, anchor="ra")
    lab = (_rows(rows)[0][0] if _rows(rows) else "БЫЛО") if k < 0.5 else (_rows(rows)[1][0] if len(_rows(rows)) > 1 else "СТАЛО"); d.text((W - MX, H * 0.5), lab.upper(), font=_font(HEAD, 90), fill=RED if k >= 0.5 else GREY, anchor="rm")
    _title(d, title); 
    if t > 3.8: _kicker(d, kick)
    return im

def _a_radius_ohvata(t, T, tochki=(), value="", title="", kick="", **_):
    """--tochki: первая — центр, остальные — города; --value радиус в км"""
    pts = _tochki(tochki) or [("СЛАВЯНСК", 37.62, 48.85), ("ХАРЬКОВ", 36.23, 49.99), ("ДНЕПР", 35.05, 48.47)]
    R_km = _num(value, 300); c = pts[0]; ok = Okno(c[1] - R_km / 60.0 * 1.6, c[1] + R_km / 60.0 * 1.6, c[2] - R_km / 111.0 * 1.3, c[2] + R_km / 111.0 * 1.3)
    im = _base_map(ok); d = ImageDraw.Draw(im); cx, cy = ok.xy(c[1], c[2]); k = ease_out(seg(t, 0.5, 3.0)); Rpx = (R_km / 111.0) * ok.s * k
    l = rgba(); ImageDraw.Draw(l).ellipse([cx - Rpx, cy - Rpx, cx + Rpx, cy + Rpx], fill=RED + (50,), outline=RED + (230,), width=4); im = over(im, l); d = ImageDraw.Draw(im)
    for nm, lo, la in pts[1:]:
        x, y = ok.xy(lo, la); inside = _hav(c[1], c[2], lo, la) <= R_km * k; col = RED if inside else GREY; d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=col); d.text((x + 14, y - 18), nm.upper(), font=_font(HEAD, 30), fill=col)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=INK); d.text((cx + 20, cy - 70), "%d КМ" % int(R_km * k), font=_font(HEAD, 64), fill=INK)
    _title(d, title)
    if t > 3.4: _kicker(d, kick)
    return im

def _a_marshrut_evakuacii(t, T, tochki=(), title="", kick="", **_):
    """--tochki: первые N-1 — точки сбора, последняя — безопасный город (маршрут туда)"""
    pts = _tochki(tochki) or [("ВОКЗАЛ", 35.12, 47.81), ("ХОРТИЦКИЙ Р-Н", 35.05, 47.80), ("ДНЕПР", 35.05, 48.47)]
    ok = _okno_for(pts); im = _base_map(ok); d = ImageDraw.Draw(im); dest = pts[-1]; sbor = pts[:-1]
    for i, (nm, lo, la) in enumerate(sbor):
        kk = ease_out_expo(seg(t, 0.4 + i * 0.4, 0.8 + i * 0.4))
        if kk <= 0: continue
        x, y = ok.xy(lo, la); d.ellipse([x - 12 * kk, y - 12 * kk, x + 12 * kk, y + 12 * kk], fill=GOLD); d.text((x + 18, y - 16), nm.upper(), font=_font(HEAD, 26), fill=GOLD)
    k = ease_io(seg(t, 1.8, 4.0))
    if k > 0 and sbor:
        a = ok.xy(sbor[0][1], sbor[0][2]); b = ok.xy(dest[1], dest[2]); road = [a, ((a[0] + b[0]) / 2 - 40, (a[1] + b[1]) / 2), b]
        l = rgba(); glow_line(l, road, GOLD, 8, k); im = over(im, l); d = ImageDraw.Draw(im)
    x, y = ok.xy(dest[1], dest[2]); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=TEAL); d.text((x + 16, y + 10), dest[0].upper(), font=_font(HEAD, 40), fill=TEAL)
    _title(d, title)
    if t > 4.2: _kicker(d, kick)
    return im

def _a_dolya_strany(t, T, accent="", value="", title="", kick="", text="", **_):
    """--accent страна, --value доля в %, --text подпись доли"""
    adm = en(accent or "Украина"); rings = polys(adm)
    if not rings: ok = Okno(21.0, 41.5, 43.5, 53.5)
    else:
        xs = [x for r in rings for x, y in r]; ys = [y for r in rings for x, y in r]; padx = (max(xs) - min(xs)) * 0.25; pady = (max(ys) - min(ys)) * 0.25; ok = Okno(min(xs) - padx, max(xs) + padx * 2.5, min(ys) - pady, max(ys) + pady)
    im = Image.new("RGBA", (W, H), BG + (255,)); lay = rgba()
    for a in ("Russia", "Belarus", "Poland", "Moldova", "Romania", "Hungary", "Slovakia", "Turkey", "Germany", "France", "Finland", "Sweden"): draw_country(lay, ok, a, (26, 28, 33, 255), (40, 42, 50, 255), 1)
    draw_country(lay, ok, adm, (40, 42, 50, 255), (110, 112, 120, 255), 2); im = over(im, lay)
    k = ease_out(seg(t, 0.6, 3.2)); dol = clamp(_num(value, 19) / 100.0) * k
    mask = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mask)
    for r in rings:
        pts = [ok.xy(x, y) for x, y in r]
        if len(pts) > 2: md.polygon(pts, fill=255)
    bb = mask.getbbox()
    if bb:
        cut = bb[3] - (bb[3] - bb[1]) * dol; cutm = Image.new("L", (W, H), 0); ImageDraw.Draw(cutm).rectangle([0, cut, W, H], fill=255)
        m2 = Image.composite(mask, Image.new("L", (W, H), 0), cutm); fill = Image.new("RGBA", (W, H), RED + (255,)); fill.putalpha(Image.eval(m2, lambda p: int(p * 0.85))); im = over(im, fill)
    d = ImageDraw.Draw(im); d.text((W - MX, H * 0.5), "%.0f %%" % (dol * 100), font=_font(HEAD, 220), fill=INK, anchor="rm")
    if text: text_fit(d, (W - MX, H * 0.5 + 130), str(text).upper(), HEAD, 36, W * 0.45, GREY, anchor="rm")
    _title(d, title)
    if t > 3.6: _kicker(d, kick)
    return im

def _a_dve_strany_cifry(t, T, rows=(), title="", **_):
    """--row «СТРАНА|число|подпись» ровно две"""
    rr = _rows(rows, 2)
    while len(rr) < 2: rr.append(["Украина", "0", ""])
    im = Image.new("RGBA", (W, H), BG + (255,)); half = W // 2; k = ease_out(seg(t, 0.5, 3.0))
    for i, r in enumerate(rr):
        adm = en(r[0]); rings = polys(adm)
        if rings:
            xs = [x for rg in rings for x, y in rg]; ys = [y for rg in rings for x, y in rg]; ok = Okno(min(xs) - 2, max(xs) + 2, min(ys) - 1, max(ys) + 1)
            lay = rgba(); draw_country(lay, ok, adm, (40, 60, 110, 255) if i == 0 else (110, 40, 40, 255), (120, 150, 210, 255) if i == 0 else (200, 90, 90, 255), 2); lay = lay.crop((half * i, 0, half * (i + 1), H)); im.alpha_composite(lay, (half * i, 0))
        d = ImageDraw.Draw(im); v = _num(r[1] if len(r) > 1 else 0) * k; x = W * (0.25 + 0.5 * i); unit = re.sub(r"[\d\s.,-]", "", r[1] if len(r) > 1 else "")
        d.text((x, H * 0.72), ("%d" % round(v)) + (" " + unit if unit else ""), font=_font(HEAD, 240), fill=INK, anchor="mm"); text_fit(d, (x, H * 0.88), (r[2] if len(r) > 2 else r[0]).upper(), HEAD, 40, W * 0.45, BLUE if i == 0 else RED, anchor="mm")
    d = ImageDraw.Draw(im); d.line([(half, MY), (half, H - MY)], fill=(60, 62, 70), width=4); _title(d, title)
    return im

def _a_tri_stolicy(t, T, tochki=(), rows=(), title="", kick="", **_):
    """--tochki столицы «ГОРОД=шир,долг» (2–4), --row «ГОРОД|позиция одной строкой» для каждой"""
    pts = _tochki(tochki) or [("БРЮССЕЛЬ", 4.35, 50.85), ("КИЕВ", 30.52, 50.45), ("МОСКВА", 37.62, 55.75)]
    says = {r[0].upper(): r[1] for r in _rows(rows) if len(r) > 1}; ok = _okno_for(pts, 0.9)
    im = _base_map(ok, None, extra=("France", "United Kingdom", "Belgium", "Netherlands", "Italy", "Spain", "Sweden", "Norway", "Czechia", "Austria")); d = ImageDraw.Draw(im); cols = (BLUE, GOLD, RED, TEAL)
    for i, (nm, lo, la) in enumerate(pts[:4]):
        t0 = 0.5 + i * 1.3; k = ease_out_expo(seg(t, t0, t0 + 0.5))
        if k <= 0: continue
        x, y = ok.xy(lo, la); col = cols[i % 4]; im = _ring(im, x, y, t, t0, col, 2, 60); d = ImageDraw.Draw(im)
        d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=col); d.text((x, y - 60), nm.upper(), font=_font(HEAD, 40), fill=INK, anchor="mm"); say = says.get(nm.upper(), "")
        if say:
            f = _font(HEAD, 36); tw = d.textlength(say.upper(), font=f); bx = clamp(x - tw / 2, MX, W - MX - tw - 30); by = clamp(y + 30 + (i % 2) * 60, MY + 80, H - MY - 100); plate(d, [bx - 14, by - 6, bx + tw + 14, by + 46], (0, 0, 0, 180), 8); d.text((bx, by), say.upper(), font=f, fill=col)
    _title(d, title)
    if t > 4.6: _kicker(d, kick)
    return im

def _a_udar_i_obekt(t, T, tochki=(), title="", kick="", **_):
    """--tochki: первая — место удара, вторая — объект (расстояние считается)"""
    pts = _tochki(tochki) or [("МЕСТО ВЗРЫВА", 30.55, 50.44), ("ЗДАНИЕ", 30.49, 50.45)]
    ok = _okno_for(pts, 2.0); im = _base_map(ok); d = ImageDraw.Draw(im); ux, uy = ok.xy(pts[0][1], pts[0][2]); im = _ring(im, ux, uy, t, 0.4, RED, 3, 120); d = ImageDraw.Draw(im)
    d.ellipse([ux - 12, uy - 12, ux + 12, uy + 12], fill=RED); d.text((ux + 20, uy + 10), pts[0][0].upper(), font=_font(HEAD, 34), fill=RED)
    if len(pts) > 1:
        ox, oy = ok.xy(pts[1][1], pts[1][2]); k = ease_io(seg(t, 1.5, 3.0)); km = _hav(pts[0][1], pts[0][2], pts[1][1], pts[1][2])
        if k > 0:
            l = rgba(); glow_line(l, [(ux, uy), (ux + (ox - ux) * k, uy + (oy - uy) * k)], GOLD, 5); im = over(im, l); d = ImageDraw.Draw(im)
            d.text(((ux + ox) / 2, (uy + oy) / 2 - 60), (("%.1f КМ" % (km * k)) if km < 20 else "%d КМ" % round(km * k)).replace(".", ","), font=_font(HEAD, 60), fill=INK, anchor="mm")
        if k >= 1: d.rectangle([ox - 14, oy - 14, ox + 14, oy + 14], fill=GOLD); d.text((ox - 24, oy - 20), pts[1][0].upper(), font=_font(HEAD, 34), fill=GOLD, anchor="ra")
    _title(d, title)
    if t > 3.6: _kicker(d, kick)
    return im

def _a_spornaya_granica(t, T, rows=(), title="", kick="", **_):
    """--row «ПОДПИСЬ|долг,шир;долг,шир;…» ровно две линии (первая синяя, вторая красная пунктиром)"""
    def parse(r):
        try: return [(float(a), float(b)) for a, b in (x.split(",") for x in r[1].split(";"))]
        except Exception: return []
    rr = [(r[0], parse(r)) for r in _rows(rows, 2) if len(r) > 1] or [("ВЕРСИЯ КИЕВА", [(36.8, 49.5), (37.2, 48.9), (37.6, 48.4), (38.0, 47.9)]), ("ВЕРСИЯ МОСКВЫ", [(36.9, 49.5), (37.5, 48.95), (37.95, 48.5), (38.4, 48.0)])]
    allp = [("", lo, la) for _, L in rr for lo, la in L]; ok = _okno_for(allp, 1.5); im = _base_map(ok); d = ImageDraw.Draw(im)
    for i, (lab, L) in enumerate(rr[:2]):
        pts = [ok.xy(*p) for p in L]; k = ease_io(seg(t, 0.4 + i * 1.6, 1.8 + i * 1.6))
        if k <= 0 or len(pts) < 2: continue
        if i == 0: l = rgba(); glow_line(l, pts, BLUE, 6, k); im = over(im, l); d = ImageDraw.Draw(im)
        else:
            n = max(2, int(len(pts) * k))
            for j in range(0, n - 1):
                if j % 2 == 0: d.line([pts[j], pts[j + 1]], fill=RED, width=7)
        if k > 0.9: mid = pts[len(pts) // 2]; d.text((mid[0] + (-30 if i == 0 else 30), mid[1]), lab.upper(), font=_font(HEAD, 36), fill=BLUE if i == 0 else RED, anchor="rm" if i == 0 else "lm")
    _title(d, title)
    if t > 4.0: _kicker(d, kick)
    return im

_FLAGS = {"UA": [(0, 87, 183), (255, 215, 0)], "RU": [(255, 255, 255), (0, 57, 166), (213, 43, 30)], "US": [(178, 34, 52), (255, 255, 255), (60, 59, 110)], "EU": [(0, 51, 153), (255, 204, 0)], "DE": [(0, 0, 0), (221, 0, 0), (255, 206, 0)],
          "FR": [(0, 85, 164), (255, 255, 255), (239, 65, 53)], "PL": [(255, 255, 255), (220, 20, 60)], "UK": [(1, 33, 105), (200, 16, 46), (255, 255, 255)], "TR": [(227, 10, 23)], "CN": [(222, 41, 16)]}
def _flag(code, w=120, h=76):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cols = _FLAGS.get(code.upper(), [GREY])
    if code.upper() == "EU":
        d.rectangle([0, 0, w, h], fill=cols[0] + (255,))
        for i in range(12): a = i / 12 * 2 * math.pi; x = w / 2 + 24 * math.cos(a); y = h / 2 + 24 * math.sin(a); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=cols[1] + (255,))
    elif code.upper() == "US":
        for i in range(7): d.rectangle([0, i * h / 7, w, (i + 1) * h / 7], fill=(cols[0] if i % 2 == 0 else cols[1]) + (255,))
        d.rectangle([0, 0, w * 0.4, h * 0.54], fill=cols[2] + (255,))
    elif code.upper() in ("FR",):
        for i, c in enumerate(cols): d.rectangle([i * w / 3, 0, (i + 1) * w / 3, h], fill=c + (255,))
    else:
        n = len(cols)
        for i, c in enumerate(cols): d.rectangle([0, i * h / n, w, (i + 1) * h / n], fill=c + (255,))
    return im
def _a_flagi_na_stolicah(t, T, tochki=(), rows=(), title="", kick="", **_):
    """--tochki столицы, --row «ГОРОД|КОД ФЛАГА (UA RU US EU DE FR PL UK TR CN)»"""
    pts = _tochki(tochki) or [("ВАШИНГТОН", -77.04, 38.9), ("БРЮССЕЛЬ", 4.35, 50.85), ("КИЕВ", 30.52, 50.45), ("МОСКВА", 37.62, 55.75)]
    codes = {r[0].upper(): r[1] for r in _rows(rows) if len(r) > 1}; dflt = {"ВАШИНГТОН": "US", "БРЮССЕЛЬ": "EU", "КИЕВ": "UA", "МОСКВА": "RU", "БЕРЛИН": "DE", "ПАРИЖ": "FR", "ВАРШАВА": "PL", "ЛОНДОН": "UK", "АНКАРА": "TR", "ПЕКИН": "CN"}
    ok = _okno_for(pts, 0.7); im = _base_map(ok, None, extra=("United States of America", "Canada", "United Kingdom", "France", "Belgium", "Spain", "Italy", "Sweden", "Norway", "Mexico", "China", "Kazakhstan")); d = ImageDraw.Draw(im)
    for i, (nm, lo, la) in enumerate(pts[:6]):
        t0 = 0.4 + i * 0.7; k = ease_out_expo(seg(t, t0, t0 + 0.5))
        if k <= 0: continue
        x, y = ok.xy(lo, la); x = clamp(x, MX + 20, W - MX - 150); y = clamp(y, MY + 200, H - MY - 60); fl = _flag(codes.get(nm.upper(), dflt.get(nm.upper(), "EU"))); fl = fl.resize((int(fl.width * (0.6 + 0.4 * k)), int(fl.height * (0.6 + 0.4 * k))))
        d.line([(x, y), (x, y - 110)], fill=INK, width=4); im.alpha_composite(fl, (int(x), int(y - 110 - fl.height + 2))); d = ImageDraw.Draw(im); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=INK); d.text((x + 10, y + 8), nm.upper(), font=_font(HEAD, 30), fill=INK)
    _title(d, title)
    if t > 4.4: _kicker(d, kick)
    return im

def _a_strelka_nastupleniya(t, T, tochki=(), text="", title="", kick="", **_):
    """--tochki: первая — откуда, вторая — куда (острие), дальше — подписи городов; --text подпись у основания (дата)"""
    pts = _tochki(tochki) or [("", 38.3, 48.3), ("", 37.5, 48.68), ("КРАМАТОРСК", 37.58, 48.72)]
    ok = _okno_for(pts, 1.4); im = _base_map(ok); d = ImageDraw.Draw(im); a = ok.xy(pts[0][1], pts[0][2]); b = ok.xy(pts[1][1], pts[1][2]) if len(pts) > 1 else (a[0] - 300, a[1]); k = ease_io(seg(t, 0.5, 3.2))
    ex, ey = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k; ang = math.atan2(b[1] - a[1], b[0] - a[0]); L = math.hypot(ex - a[0], ey - a[1]); wdt = 70
    if L > 10:
        px, py = -math.sin(ang) * wdt, math.cos(ang) * wdt; hx, hy = math.cos(ang) * 90, math.sin(ang) * 90
        body = [(a[0] + px / 2, a[1] + py / 2), (ex - hx + px / 2, ey - hy + py / 2), (ex - hx + px, ey - hy + py), (ex, ey), (ex - hx - px, ey - hy - py), (ex - hx - px / 2, ey - hy - py / 2), (a[0] - px / 2, a[1] - py / 2)]
        l = rgba(); ImageDraw.Draw(l).polygon(body, fill=RED + (170,), outline=RED + (255,)); im = over(im, l); d = ImageDraw.Draw(im)
    for nm, lo, la in pts[2:]:
        x, y = ok.xy(lo, la); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=INK); d.text((x - 16, y - 18), nm.upper(), font=_font(HEAD, 30), fill=INK, anchor="ra")
    if k > 0.3 and text: text_fit(d, (clamp(a[0] + 30, MX, W - MX - 300), clamp(a[1] + 40, MY + 80, H - MY - 80)), str(text).upper(), HEAD, 44, 400, RED)
    _title(d, title)
    if t > 3.8: _kicker(d, kick)
    return im

# ═══════════════ Б · ЧИСЛА И ДОЛИ ═══════════════
def _b_tri_stolbika(t, T, rows=(), title="", kick="", **_):
    """--row «ПОДПИСЬ|число ед.» 2–4 столбика"""
    rr = _rows(rows, 4) or [["ЗАЯВЛЕНО", "100 КМ²"], ["НА КАРТЕ", "0 КМ²"]]; im, d = _canvas(title); vals = [_num(r[1] if len(r) > 1 else 0) for r in rr]; mx = max(vals + [1.0]); base = H * 0.80; k = ease_out(seg(t, 0.4, 3.0)); cols = (RED, GREY, GOLD, BLUE); n = len(rr); cw = (W - 2 * MX) / n
    for i, r in enumerate(rr):
        x = MX + i * cw + cw / 2; hh = 420 * (vals[i] / mx) * k; unit = re.sub(r"[\d\s.,-]", "", r[1] if len(r) > 1 else "")
        d.rectangle([x - 150, base - hh, x + 150, base], fill=cols[i % 4]); text_fit(d, (x, base - hh - 20), ("%d" % round(vals[i] * k)) + (" " + unit if unit else ""), HEAD, 64, cw - 20, INK, anchor="md"); text_fit(d, (x, base + 20), r[0].upper(), HEAD, 34, cw - 20, GREY, anchor="mt")
    d.line([(MX, base), (W - MX, base)], fill=(60, 62, 70), width=4)
    if t > 3.4: _kicker(d, kick)
    return im

def _b_kolco_doli(t, T, value="", title="", text="", kick="", **_):
    """--value доля в %, --text подпись (2 строки через |)"""
    im, d = _canvas(title); cx, cy, R = W * 0.35, H * 0.55, 300; k = ease_out(seg(t, 0.4, 3.0)); dol = clamp(_num(value, 8) / 100.0) * k
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(40, 42, 48), width=60); l = rgba(); ImageDraw.Draw(l).arc([cx - R, cy - R, cx + R, cy + R], start=-90, end=-90 + 360 * dol, fill=RED + (255,), width=60); im = over(im, l); d = ImageDraw.Draw(im)
    d.text((cx, cy), ("%.1f %%" % (dol * 100)).replace(".", ","), font=_font(HEAD, 150), fill=INK, anchor="mm")
    for i, ln in enumerate(str(text or "").split("|")[:3]): text_fit(d, (W * 0.66, H * 0.42 + i * 80), ln.strip().upper(), HEAD, 54 if i < 2 else 34, W * 0.3, INK if i == 0 else (RED if i == 1 else GREY))
    if t > 3.4: _kicker(d, kick)
    return im

def _b_schetchik_deneg(t, T, value="", text="", title="", kick="", **_):
    """--value сумма (число), --text единица («МЛРД ЕВРО»)"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.3, 3.4)); v = _num(value, 90) * k; s = (("%.1f" % v) if _num(value, 90) < 100 else "%d" % round(v)).replace(".", ",")
    d.text((W / 2, H * 0.50), s, font=_font(HEAD, 360), fill=INK, anchor="mm"); text_fit(d, (W / 2, H * 0.74), str(text or "").upper(), HEAD, 80, W - 2 * MX, GOLD, anchor="mm")
    sym = "€" if "ЕВР" in str(text).upper() else ("$" if "ДОЛЛ" in str(text).upper() else "₴" if "ГРИВ" in str(text).upper() else "")
    if sym:
        for i in range(int(k * 20)): ph = (t * 0.8 + i * 0.37) % 1.0; x = MX + (W - 2 * MX) * ((i * 0.618) % 1.0); y = H * 0.2 + ph * H * 0.6; d.text((x, y), sym, font=_font(HEAD, 40), fill=(60, 62, 70), anchor="mm")
    if t > 3.6: _kicker(d, kick)
    return im

def _b_termometr(t, T, value="", rows=(), text="", title="", kick="", **_):
    """--value уровень 0–100, --row «ПОРОГ|уровень 0–100» (необязательно), --text подпись справа (строки через |)"""
    im, d = _canvas(title); x = W * 0.25; y0, y1 = H * 0.22, H * 0.82; k = ease_out(seg(t, 0.4, 3.2)); lvl = clamp(_num(value, 78) / 100.0) * k
    d.rounded_rectangle([x - 50, y0, x + 50, y1], radius=50, fill=(36, 38, 44)); d.ellipse([x - 90, y1 - 60, x + 90, y1 + 120], fill=(36, 38, 44)); yy = y1 - (y1 - y0) * lvl; d.rounded_rectangle([x - 30, yy, x + 30, y1 + 40], radius=30, fill=RED); d.ellipse([x - 70, y1 - 40, x + 70, y1 + 100], fill=RED)
    for i in range(0, 11): ty = y1 - (y1 - y0) * i / 10; d.line([(x + 60, ty), (x + 90, ty)], fill=GREY, width=3)
    rr = _rows(rows, 1)
    if rr and len(rr[0]) > 1: por = y1 - (y1 - y0) * clamp(_num(rr[0][1]) / 100.0); d.line([(x - 110, por), (x + 110, por)], fill=GOLD, width=5); text_fit(d, (x + 130, por), rr[0][0].upper(), HEAD, 32, W * 0.3, GOLD, anchor="lm")
    for i, ln in enumerate(str(text or "").split("|")[:3]): text_fit(d, (W * 0.62, H * 0.40 + i * 90), ln.strip().upper(), HEAD, 54 if i == 0 else 44, W * 0.33, INK if i == 0 else RED)
    if t > 3.4: _kicker(d, kick)
    return im

def _b_bylo_stalo(t, T, top=None, bottom=None, title="", kick="", **_):
    """--top-text/--top-source было (слово и когда), --bottom-text/--bottom-source стало"""
    top = top or {}; bottom = bottom or {}; im, d = _canvas(title); k = ease_io(seg(t, 0.6, 3.0))
    text_fit(d, (W * 0.24, H * 0.50), str(top.get("text") or "БЫЛО").upper(), HEAD, 96, W * 0.4, tuple(int(c * (1 - 0.6 * k)) for c in INK), anchor="mm"); text_fit(d, (W * 0.24, H * 0.64), str(top.get("source") or "").upper(), HEAD, 40, W * 0.4, GREY, anchor="mm")
    if k > 0.3:
        kk = ease_out_expo(seg(t, 1.6, 2.2)); text_fit(d, (W * 0.76, H * 0.50), str(bottom.get("text") or "СТАЛО").upper(), HEAD, int(96 * kk) + 1, W * 0.4, RED, anchor="mm"); text_fit(d, (W * 0.76, H * 0.64), str(bottom.get("source") or "").upper(), HEAD, 40, W * 0.4, RED, anchor="mm")
    ax0, ax1 = W * 0.445, W * 0.445 + (W * 0.09) * k; y = H * 0.50; d.line([(ax0, y), (ax1, y)], fill=GOLD, width=10); d.polygon([(ax1, y - 24), (ax1 + 30, y), (ax1, y + 24)], fill=GOLD)
    if t > 3.6: _kicker(d, kick)
    return im

def _b_lestnica_etapov(t, T, rows=(), title="", kick="", **_):
    """--row «ЭТАП» 3–6 по порядку, последний — под вопросом; «ЭТАП|!» — красная ступень"""
    rr = _rows(rows, 6) or [["ПЕРЕГОВОРЫ"], ["СОГЛАШЕНИЕ"], ["ПОДПИСЬ"], ["ИСПОЛНЕНИЕ"]]; im, d = _canvas(title); n = len(rr); sw = (W - 2 * MX) / n
    for i, r in enumerate(rr):
        k = ease_out_expo(seg(t, 0.4 + i * 0.7, 0.9 + i * 0.7))
        if k <= 0: continue
        x = MX + i * sw; y = H * 0.78 - i * (0.5 * H / n); col = RED if (len(r) > 1 and r[1].strip() == "!") or i == n - 1 else (GOLD if i == n - 2 else GREY)
        d.rectangle([x, y - 60 * k, x + sw - 10, H * 0.85], fill=(40, 42, 48)); d.rectangle([x, y - 60 * k, x + sw - 10, y - 60 * k + 14], fill=col); text_fit(d, (x + sw / 2, y - 60 * k + 50), (r[0] + (" ?" if i == n - 1 else "")).upper(), HEAD, 34, sw - 30, INK, anchor="mm")
    if t > 4.2: _kicker(d, kick)
    return im

def _b_obratny_otschet(t, T, value="", text="", source="", title="", kick="", **_):
    """--value число дней (стартовое), --text единица, --source подпись события/даты"""
    im, d = _canvas(title); total = int(_num(value, 365)); n = total - int(ease_out(seg(t, 0.3, 3.4)) * 5)
    d.text((W / 2, H * 0.48), "%d" % max(n, 0), font=_font(HEAD, 400), fill=INK, anchor="mm"); text_fit(d, (W / 2, H * 0.72), str(text or "ДНЕЙ").upper(), HEAD, 80, W * 0.6, RED, anchor="mm")
    if source: text_fit(d, (W / 2, H * 0.86), str(source).upper(), HEAD, 32, W - 2 * MX, GREY, anchor="mm")
    ph = (t * 1.0) % 1.0; d.rectangle([MX, H * 0.90, MX + (W - 2 * MX) * ph, H * 0.90 + 6], fill=(60, 62, 70))
    return im

def _b_stopka_kupyur(t, T, value="", text="", title="", kick="", **_):
    """--value сумма (число), --text единица и назначение (строки через |)"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.4, 3.4)); v = _num(value, 90); n = int(min(24, max(4, v / 5)) * k)
    for i in range(n): y = H * 0.80 - i * 26; x = W * 0.25 + (i % 2) * 6; d.rounded_rectangle([x, y - 40, x + 420, y], radius=8, fill=(60, 110, 80) if i % 2 == 0 else (52, 96, 70), outline=(30, 60, 40)); d.ellipse([x + 180, y - 34, x + 240, y - 6], outline=(140, 190, 150), width=3)
    parts = str(text or "").split("|"); d.text((W * 0.62, H * 0.45), ("%d" % int(v * k)) + (" " + parts[0].strip().upper() if parts and parts[0] else ""), font=_font(HEAD, 140), fill=INK)
    if len(parts) > 1: text_fit(d, (W * 0.62, H * 0.63), parts[1].strip().upper(), HEAD, 44, W * 0.33, GOLD)
    if t > 3.6: _kicker(d, kick)
    return im

def _b_masshtab_kletki(t, T, value="", text="", title="", kick="", **_):
    """--value число клеток (из 100), --text подпись (строки через |)"""
    im, d = _canvas(title); k = ease_io(seg(t, 0.4, 3.4)); tot = int(clamp(_num(value, 100), 0, 100)); n = int(tot * k); x0, y0, s = W * 0.12, H * 0.22, 56
    for i in range(100): r, c = divmod(i, 10); x, y = x0 + c * s, y0 + r * s; d.rectangle([x + 2, y + 2, x + s - 2, y + s - 2], fill=RED if i < n else (36, 38, 44))
    parts = str(text or "").split("|"); 
    if parts and parts[0]: text_fit(d, (x0 + s * 10 + 80, H * 0.40), parts[0].strip().upper(), HEAD, 60, W * 0.4, INK)
    d.text((x0 + s * 10 + 80, H * 0.50), "%d" % n, font=_font(HEAD, 120), fill=RED)
    if len(parts) > 1: text_fit(d, (x0 + s * 10 + 80, H * 0.66), parts[1].strip().upper(), HEAD, 36, W * 0.4, GREY)
    if t > 3.6: _kicker(d, kick)
    return im

def _b_sto_chelovek(t, T, value="", text="", title="", kick="", **_):
    """--value сколько из 100 окрасить, --text подпись внизу"""
    im, d = _canvas(title); k = ease_io(seg(t, 0.4, 3.4)); n = int(clamp(_num(value, 35), 0, 100) * k); x0, y0, sx, sy = W * 0.08, H * 0.20, 76, 150
    for i in range(100): r, c = divmod(i, 20); x, y = x0 + c * sx, y0 + r * sy; col = RED if i < n else (50, 52, 58); d.ellipse([x + 18, y, x + 46, y + 28], fill=col); d.rounded_rectangle([x + 10, y + 34, x + 54, y + 110], radius=14, fill=col)
    text_fit(d, (W - MX, H * 0.86), ("%d ИЗ 100 · " % n + str(text or "")).upper(), HEAD, 44, W - 2 * MX, INK, anchor="rm")
    if t > 3.8: _kicker(d, kick)
    return im

# ═══════════════ В · ДОКУМЕНТЫ И ПУБЛИКАЦИИ ═══════════════
def _c_punkt_dogovora(t, T, text="", rows=(), title="", kick="", **_):
    """--text название документа, --row строки пункта (2–4) — всплывающая выписка"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.0, 0.6)); px, py, pw, ph = W * 0.30, H * 0.14, 780, 820; _sheet(d, px, py, pw, ph, k); text_fit(d, (px + pw / 2, py + 60), str(text or "СОГЛАШЕНИЕ").upper(), HEAD, 40, pw - 80, INKD, anchor="mm"); rnd = random.Random(5)
    for i in range(16): y = py + 120 + i * 40; w = rnd.uniform(0.6, 0.92) * (pw - 100); d.rectangle([px + 50, y, px + 50 + w, y + 10], fill=(160, 156, 148))
    k2 = ease_io(seg(t, 1.2, 2.2)); y = py + 120 + 7 * 40
    if k2 > 0: l = rgba(); ImageDraw.Draw(l).rectangle([px + 44, y - 12, px + 44 + (pw - 88) * k2, y + 62], fill=GOLD + (120,)); im = over(im, l); d = ImageDraw.Draw(im)
    k3 = ease_out_expo(seg(t, 2.4, 2.9)); rr = [r[0] for r in _rows(rows, 4)] or ["ПУНКТ", "ТЕКСТ ПУНКТА"]
    if k3 > 0:
        bx, by, bw = MX, H * 0.36, W * 0.26 - 20; plate(d, [bx, by, bx + bw + 20 * k3, by + 60 + 56 * len(rr)], (0, 0, 0, 200), 12)
        for i, l_ in enumerate(rr): text_fit(d, (bx + 20, by + 20 + i * 56), l_.upper(), HEAD, 40, bw - 20, GOLD if i == 0 else INK)
    if t > 3.6: _kicker(d, kick)
    return im

def _c_mashinka(t, T, text="", author="", title="", **_):
    """--text заявление (печатается), --author подпись красным"""
    im, d = _canvas(title); _sheet(d, W * 0.12, H * 0.20, W * 0.76, H * 0.62); f = _font(HEAD, 56); lines = _wrap_lines(d, str(text).upper(), f, W * 0.68, 5) + ([""] + ["— " + str(author).upper()] if author else [])
    total = sum(len(l) + 1 for l in lines); n = int(total * ease_io(seg(t, 0.4, T - 1.2))); y = H * 0.27; left = n
    for i, l in enumerate(lines):
        take = l[:max(0, min(len(l), left))]; left -= len(l) + 1
        if take: d.text((W * 0.16, y), take, font=f, fill=INKD if not l.startswith("— ") else RED)
        if len(take) < len(l) and left + len(l) + 1 > 0: cx = W * 0.16 + d.textlength(take, font=f); d.rectangle([cx + 4, y + 6, cx + 30, y + 60], fill=(80, 78, 76)); break
        y += 90
    jolt = 3 if (int(t * 12) % 2 == 0 and n < total) else 0; d.rectangle([W * 0.12, H * 0.82 - 10 + jolt, W * 0.88, H * 0.82 + jolt], fill=(60, 58, 56))
    return im

def _c_gazeta_shapka(t, T, source="", text="", author="", title="", **_):
    """--source название издания, --author дата, --text заголовок"""
    im, d = _canvas(title); k = ease_out_expo(seg(t, 0.2, 0.8)); y0 = H * 0.16 + (1 - k) * 200
    d.rectangle([MX, y0, W - MX, y0 + H * 0.66], fill=PAPER); d.rectangle([MX, y0, W - MX, y0 + 12], fill=INKD); d.rectangle([MX, y0 + 150, W - MX, y0 + 156], fill=INKD)
    text_fit(d, (MX + 40, y0 + 40), str(source or "").upper(), HEAD, 84, W * 0.6, INKD); d.text((W - MX - 40, y0 + 80), str(author or "").upper(), font=_font(HEAD, 36), fill=(110, 106, 100), anchor="rm")
    k2 = ease_io(seg(t, 1.0, 2.6)); head = str(text or "").upper(); n = int(len(head) * k2); f = _font(HEAD, 74)
    for i, l in enumerate(_wrap_lines(d, head[:n], f, W - 2 * MX - 80, 3)): d.text((MX + 40, y0 + 200 + i * 90), l, font=f, fill=INKD)
    rnd = random.Random(9)
    if t > 3.0:
        for i in range(6): y = y0 + 500 + i * 28; d.rectangle([MX + 40, y, MX + 40 + rnd.uniform(0.4, 0.9) * (W - 2 * MX - 80), y + 8], fill=(150, 146, 138))
    return im

def _c_nota_podpis(t, T, text="", kick="", title="", **_):
    """--text шапка бланка (ведомство)"""
    im, d = _canvas(title); _sheet(d, W * 0.28, H * 0.14, 840, 820); x0, y0 = W * 0.28, H * 0.14; d.rectangle([x0, y0, x0 + 840, y0 + 90], fill=(60, 80, 130)); text_fit(d, (x0 + 420, y0 + 45), str(text or "").upper(), HEAD, 32, 800, INK, anchor="mm"); rnd = random.Random(2)
    for i in range(12):
        vis = seg(t, 0.4 + i * 0.15, 0.6 + i * 0.15); y = y0 + 140 + i * 40
        if vis > 0: d.rectangle([x0 + 60, y, x0 + 60 + rnd.uniform(0.5, 0.9) * 720 * vis, y + 10], fill=(150, 146, 138))
    k = ease_io(seg(t, 2.6, 3.8))
    if k > 0:
        pts = []; sx, sy = x0 + 480, y0 + 700
        for i in range(int(60 * k) + 1): u = i / 60; pts.append((sx + u * 260, sy + 30 * math.sin(u * 14) * (1 - u * 0.5) - u * 20))
        if len(pts) > 1: d.line(pts, fill=(20, 30, 90), width=5, joint="curve")
    d.text((x0 + 60, y0 + 700), "ПОДПИСЬ:", font=_font(HEAD, 30), fill=INKD)
    if t > 4.0: _kicker(d, kick)
    return im

def _c_shtamp_sekretno(t, T, text="", stamp="", title="", kick="", **_):
    """--text название папки, --stamp текст штампа"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.0, 0.6)); x0, y0 = W * 0.26, H * 0.16 + (1 - k) * 80
    d.rounded_rectangle([x0, y0 + 40, x0 + 900, y0 + 760], radius=16, fill=(170, 140, 90)); d.rounded_rectangle([x0, y0, x0 + 300, y0 + 60], radius=12, fill=(170, 140, 90)); text_fit(d, (x0 + 40, y0 + 90), str(text or "").upper(), HEAD, 40, 820, INKD)
    for i in range(5): d.rectangle([x0 + 40, y0 + 170 + i * 60, x0 + 700, y0 + 182 + i * 60], fill=(120, 96, 60))
    ks = ease_out_expo(seg(t, 1.8, 2.1))
    if ks > 0 and stamp:
        sc = 1.8 - 0.8 * ks; st = Image.new("RGBA", (900, 220), (0, 0, 0, 0)); sd = ImageDraw.Draw(st); sd.rounded_rectangle([8, 8, 892, 212], radius=16, outline=RED + (255,), width=12); f = _font(HEAD, 100)
        while sd.textlength(str(stamp).upper(), font=f) > 840 and f.size > 40: f = _font(HEAD, f.size - 6)
        sd.text((450, 110), str(stamp).upper(), font=f, fill=RED + (255,), anchor="mm"); st = st.rotate(-14, expand=True, resample=Image.BICUBIC); st = st.resize((int(st.width * sc), int(st.height * sc)))
        l = rgba(); l.alpha_composite(st, (int(x0 + 450 - st.width / 2), int(y0 + 450 - st.height / 2))); im = over(im, l); d = ImageDraw.Draw(im)
    if t > 3.2: _kicker(d, kick)
    return im

def _c_messendzher_post(t, T, author="", role="", text="", value="", source="", title="", **_):
    """--author название канала, --role подпись («канал»), --text пост, --value просмотры, --source время"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.0, 0.5)); cw, ch = 1100, 640; cx, cy = W / 2, H / 2 + 30; s = 0.94 + 0.06 * k; box = [cx - cw * s / 2, cy - ch * s / 2, cx + cw * s / 2, cy + ch * s / 2]; plate(d, box, (28, 34, 44, 255), 24)
    x0, y0 = box[0] + 40, box[1] + 36; ini = "".join(w[0] for w in str(author or "К").split()[:2]).upper(); d.ellipse([x0, y0, x0 + 72, y0 + 72], fill=(50, 120, 190)); d.text((x0 + 36, y0 + 36), ini, font=_font(HEAD, 32), fill=INK, anchor="mm")
    d.text((x0 + 92, y0 + 4), str(author), font=_font(BODYB, 32), fill=INK); d.text((x0 + 92, y0 + 42), str(role or "канал"), font=_font(BODY, 24), fill=GREY)
    f = _font(BODY, 32); lines = _wrap_lines(d, str(text), f, cw - 100, 7); tot = sum(len(l) + 1 for l in lines); n = int(tot * ease_io(seg(t, 0.4, 3.2))); y = y0 + 110; left = n
    for l in lines:
        take = l[:max(0, min(len(l), left))]; left -= len(l) + 1
        if take: d.text((x0, y), take, font=f, fill=INK)
        y += 44
    views = int(_num(value, 0) * ease_out(seg(t, 0.4, 4.0))); d.text((box[2] - 40, box[3] - 40), ("%s просмотров" % format(views, ",").replace(",", " ") if views else "") + (" · " + str(source) if source else ""), font=_font(BODY, 26), fill=GREY, anchor="rm")
    return im

def _c_obeshchali_sdelali(t, T, rows=(), title="", kick="", **_):
    """--row «ОБЕЩАНИЕ|да» или «ОБЕЩАНИЕ|нет» 3–6 строк"""
    rr = _rows(rows, 6) or [["ОБЕЩАНИЕ", "нет"]]; im, d = _canvas(title)
    for i, r in enumerate(rr):
        y = H * 0.24 + i * (0.6 * H / max(len(rr), 1)); k = ease_out_expo(seg(t, 0.4 + i * 0.6, 0.8 + i * 0.6)); ok = (r[1].strip().lower() in ("да", "+", "yes", "ok", "сделано")) if len(r) > 1 else False
        text_fit(d, (MX + 140, y), r[0].upper(), HEAD, 56, W - 2 * MX - 160, INK)
        if k <= 0: continue
        cx, cy = MX + 60, y + 30; s = 28 * k
        if ok: d.line([(cx - s, cy), (cx - s / 3, cy + s * 0.8), (cx + s, cy - s * 0.7)], fill=TEAL, width=12, joint="curve")
        else: d.line([(cx - s, cy - s), (cx + s, cy + s)], fill=RED, width=12); d.line([(cx - s, cy + s), (cx + s, cy - s)], fill=RED, width=12)
    if t > 4.2: _kicker(d, kick)
    return im

def _c_protokol_golosovaniya(t, T, rows=(), title="", kick="", **_):
    """--row «СТРАНА|за|против|воздержался» (одно из трёх), 3–8 строк"""
    rr = _rows(rows, 8) or [["ПОЛЬША", "за"]]; im, d = _canvas(title); cols = [("ЗА", TEAL), ("ПРОТИВ", RED), ("ВОЗДЕРЖ.", GREY)]; cw = 260
    for j, (c, col) in enumerate(cols): d.text((W * 0.5 + j * cw, H * 0.20), c, font=_font(HEAD, 34), fill=col, anchor="mm")
    for i, r in enumerate(rr):
        y = H * 0.27 + i * min(82, (0.62 * H) / max(len(rr), 1)); text_fit(d, (MX, y), r[0].upper(), HEAD, 40, W * 0.4, INK); k = ease_out_expo(seg(t, 0.4 + i * 0.45, 0.7 + i * 0.45)); d.line([(MX, y + 60), (W - MX, y + 60)], fill=(40, 42, 48), width=2)
        v = (r[1].strip().lower() if len(r) > 1 else "за"); vi = 0 if v.startswith("за") else (1 if v.startswith("прот") else 2)
        if k > 0: cx = W * 0.5 + vi * cw; d.rounded_rectangle([cx - 90 * k, y + 6, cx + 90 * k, y + 50], radius=10, fill=cols[vi][1])
    if t > 4.2: _kicker(d, kick)
    return im

def _c_kalendar_dedlayn(t, T, value="", text="", source="", title="", **_):
    """--value число-дедлайн (1–31), --text месяц и год на шапке, --source подпись справа"""
    im, d = _canvas(title); x0, y0, cw, chh = W * 0.30, H * 0.20, 110, 100; dl = int(clamp(_num(value, 15), 1, 31))
    d.rectangle([x0 - 20, y0 - 90, x0 + 7 * cw + 20, y0 + 5 * chh + 20], fill=PAPER); d.rectangle([x0 - 20, y0 - 90, x0 + 7 * cw + 20, y0 - 20], fill=RED); text_fit(d, (x0 + 3.5 * cw, y0 - 55), str(text or "").upper(), HEAD, 44, 7 * cw, INK, anchor="mm")
    for dday in range(1, 32):
        c, r = (dday + 3) % 7, (dday + 3) // 7; x, y = x0 + c * cw, y0 + r * chh; d.text((x + cw / 2, y + chh / 2), str(dday), font=_font(HEAD, 40), fill=INKD, anchor="mm")
        if dday < dl:
            k = seg(t, 0.4 + dday * (2.4 / dl), 0.5 + dday * (2.4 / dl))
            if k > 0: d.line([(x + 20, y + 20), (x + 20 + (cw - 40) * k, y + chh - 20)], fill=RED, width=6)
        if dday == dl and t > 2.8: kk = ease_out_expo(seg(t, 2.8, 3.2)); d.ellipse([x + 10 - 10 * (1 - kk), y + 5 - 10 * (1 - kk), x + cw - 10 + 10 * (1 - kk), y + chh - 5 + 10 * (1 - kk)], outline=RED, width=8)
    d.text((W * 0.80, H * 0.45), "%d" % dl, font=_font(HEAD, 120), fill=RED, anchor="mm"); text_fit(d, (W * 0.80, H * 0.56), str(source or "").upper(), HEAD, 32, W * 0.3, GREY, anchor="mm")
    return im

def _c_citata_na_blanke(t, T, text="", author="", role="", title="", **_):
    """--text цитата, --author подпись красным, --role шапка бланка"""
    im, d = _canvas(title); _sheet(d, W * 0.18, H * 0.16, W * 0.64, H * 0.70); x0, y0 = W * 0.18, H * 0.16; d.rectangle([x0, y0, x0 + 30, y0 + H * 0.70], fill=(60, 80, 130)); text_fit(d, (x0 + 70, y0 + 40), str(role or "").upper(), HEAD, 30, W * 0.55, (110, 106, 100))
    f = _font(HEAD, 62); lines = _wrap_lines(d, str(text).upper(), f, W * 0.64 - 160, 5); tot = sum(len(l) + 1 for l in lines); n = int(tot * ease_io(seg(t, 0.4, 3.6))); y = y0 + 120; left = n
    for l in lines:
        take = l[:max(0, min(len(l), left))]; left -= len(l) + 1
        if take: d.text((x0 + 70, y), take, font=f, fill=INKD)
        y += 84
    if n >= tot and author: text_fit(d, (x0 + 70, y0 + H * 0.70 - 80), str(author).upper(), HEAD, 40, W * 0.55, RED)
    return im

# ═══════════════ Г · ПЕРСОНЫ БЕЗ СТОКА ═══════════════
def _podpis(d, x, y, name, role, col=INK, size=40):
    text_fit(d, (x, y), str(name).upper(), HEAD, size, 520, col, anchor="mm"); text_fit(d, (x, y + size * 1.1), str(role).upper(), HEAD, int(size * 0.7), 520, GREY, anchor="mm")
def _d_siluet_rol_svyazi(t, T, author="", role="", rows=(), title="", kick="", **_):
    """--author кто (центр), --role его роль, --row «АДРЕСАТ» 2–4 (к кому идут стрелки)"""
    im, d = _canvas(title); cx, cy = W * 0.30, H * 0.52; _siluet(d, cx, cy, 380, (70, 72, 82)); _podpis(d, cx, cy + 250, author or "ПОСРЕДНИК", role or "")
    rr = [r[0] for r in _rows(rows, 4)] or ["КИЕВ", "МОСКВА", "БРЮССЕЛЬ"]; cols = (BLUE, RED, GOLD, TEAL); n = len(rr)
    for i, nm in enumerate(rr):
        x, y = W * 0.70 + (i % 2) * W * 0.08, H * (0.30 + 0.44 * i / max(n - 1, 1)); col = cols[i % 4]; k = ease_io(seg(t, 0.6 + i * 0.7, 1.4 + i * 0.7))
        if k <= 0: continue
        ex, ey = cx + 140 + (x - 120 - cx - 140) * k, cy + (y - cy) * k; d.line([(cx + 140, cy), (ex, ey)], fill=col, width=8)
        if k >= 1: d.polygon([(ex, ey - 16), (ex + 28, ey), (ex, ey + 16)], fill=col); _siluet(d, x, y, 180, col); text_fit(d, (x + 90, y), nm.upper(), HEAD, 40, W * 0.2, col, anchor="lm")
    if t > 3.6: _kicker(d, kick)
    return im

def _d_dva_siluet_stol(t, T, rows=(), top=None, bottom=None, title="", kick="", **_):
    """--row «СТОРОНА|подпись под силуэтом» ×2; --top-text реплика левого, --bottom-text реплика правого"""
    rr = _rows(rows, 2); top = top or {}; bottom = bottom or {}
    while len(rr) < 2: rr.append(["СТОРОНА", ""])
    im, d = _canvas(title); d.rounded_rectangle([W * 0.25, H * 0.62, W * 0.75, H * 0.70], radius=12, fill=(50, 52, 60)); k1 = ease_out(seg(t, 0.2, 0.8)); k2 = ease_out(seg(t, 0.6, 1.2))
    _siluet(d, W * 0.33, H * 0.46, 320, (60, 80, 130), k1); _siluet(d, W * 0.67, H * 0.46, 320, (130, 50, 50), k2); _podpis(d, W * 0.33, H * 0.80, rr[0][0], rr[0][1] if len(rr[0]) > 1 else "", BLUE); _podpis(d, W * 0.67, H * 0.80, rr[1][0], rr[1][1] if len(rr[1]) > 1 else "", RED)
    k3 = ease_out_expo(seg(t, 1.6, 2.1))
    if k3 > 0: d.rectangle([W * 0.46, H * 0.56 - 40 * k3, W * 0.54, H * 0.62], fill=(226, 220, 200)); d.text((W * 0.5, H * 0.59 - 20 * k3), "?", font=_font(HEAD, int(60 * k3) + 1), fill=RED, anchor="mm")
    for txt, x, col, t0 in ((top.get("text"), W * 0.33, BLUE, 2.4), (bottom.get("text"), W * 0.67, RED, 3.0)):
        k = ease_out_expo(seg(t, t0, t0 + 0.4))
        if k > 0 and txt: plate(d, [x - 220 * k, H * 0.20, x + 220 * k, H * 0.28], (0, 0, 0, 190), 10); text_fit(d, (x, H * 0.24), str(txt).upper(), HEAD, int(44 * k) + 1, 400, col, anchor="mm")
    if t > 4.0: _kicker(d, kick)
    return im

def _d_organigramma(t, T, rows=(), title="", kick="", **_):
    """--row «УРОВЕНЬ(1-3)|ДОЛЖНОСТЬ|!» — «!» подсвечивает цепочку"""
    rr = _rows(rows, 12) or [["1", "РУКОВОДИТЕЛЬ", "!"], ["2", "ЗАМ", "!"], ["2", "СОВЕТНИК"], ["3", "ИСПОЛНИТЕЛЬ", "!"]]
    lv = {1: [], 2: [], 3: []}
    for r in rr:
        try: lv[int(_num(r[0], 1))].append((r[1] if len(r) > 1 else "", len(r) > 2 and r[2].strip() == "!"))
        except Exception: pass
    im, d = _canvas(title); ys = (H * 0.28, H * 0.52, H * 0.76); hot_pts = []
    for li in (1, 2, 3):
        row = lv[li]; n = len(row)
        for j, (nm, hot) in enumerate(row):
            x = W * (0.5 if n == 1 else 0.2 + 0.6 * j / (n - 1)); k = ease_out_expo(seg(t, 0.3 + (li - 1) * 0.8, 0.7 + (li - 1) * 0.8))
            if k <= 0: continue
            col = GOLD if hot and t > 3.2 else (60, 62, 70); d.rounded_rectangle([x - 150 * k, ys[li - 1] - 40, x + 150 * k, ys[li - 1] + 40], radius=10, fill=col); text_fit(d, (x, ys[li - 1]), nm.upper(), HEAD, 32, 280, INK if col != GOLD else BG, anchor="mm")
            if li > 1 and lv[li - 1]: px = W * 0.5 if len(lv[li - 1]) == 1 else W * 0.2; d.line([(px, ys[li - 2] + 40), (x, ys[li - 1] - 40)], fill=(70, 72, 82), width=3)
            if hot: hot_pts.append((x, ys[li - 1]))
    if t > 3.2 and len(hot_pts) > 1: k = ease_io(seg(t, 3.2, 4.0)); n = max(2, int(len(hot_pts) * k)); d.line(hot_pts[:n], fill=GOLD, width=8)
    if t > 4.4: _kicker(d, kick)
    return im

def _d_rokirovka(t, T, top=None, bottom=None, title="", kick="", **_):
    """--top-text/--top-source левый (кто, роль), --bottom-text/--bottom-source правый — меняются местами"""
    top = top or {}; bottom = bottom or {}; im, d = _canvas(title); k = ease_io(seg(t, 1.2, 3.0)); xa, xb = W * 0.30, W * 0.70; y = H * 0.50
    x1 = xa + (xb - xa) * k; x2 = xb - (xb - xa) * k; y1 = y - 120 * math.sin(k * math.pi); y2 = y + 120 * math.sin(k * math.pi); _siluet(d, x2, y2, 320, (60, 62, 70)); _siluet(d, x1, y1, 320, GOLD)
    L = (top.get("text") or "", top.get("source") or ""); R = (bottom.get("text") or "", bottom.get("source") or "")
    _podpis(d, xa, H * 0.82, *(L if k < 0.5 else R), INK); _podpis(d, xb, H * 0.82, *(R if k < 0.5 else L), GREY)
    if t > 3.6: _kicker(d, kick)
    return im

def _d_tribuna_pustoy_zal(t, T, value="", text="", title="", kick="", **_):
    """--value сколько из 40 остаются, --text подпись к числу"""
    im, d = _canvas(title); d.rectangle([W * 0.40, H * 0.44, W * 0.60, H * 0.62], fill=(50, 52, 60)); _siluet(d, W * 0.5, H * 0.33, 260, (80, 82, 92)); stay = int(clamp(_num(value, 2), 0, 40)); gone_total = 40 - stay
    k = ease_io(seg(t, 1.0, 4.0)); gone = int(gone_total * k); rnd = random.Random(4); order = list(range(40)); rnd.shuffle(order); gs = set(order[:gone]); idx = 0
    for r in range(4):
        for c in range(10): x = W * 0.12 + c * (W * 0.76 / 9); y = H * 0.68 + r * 70; d.rounded_rectangle([x - 26, y, x + 26, y + 44], radius=8, fill=(36, 38, 44) if idx in gs else (90, 92, 102)); idx += 1
    d.text((W - MX, H * 0.30), "%d ИЗ 40" % (40 - gone), font=_font(HEAD, 90), fill=INK, anchor="rm"); text_fit(d, (W - MX, H * 0.40), str(text or "").upper(), HEAD, 32, W * 0.35, GREY, anchor="rm")
    if t > 4.2: _kicker(d, kick)
    return im

def _d_golos_iz_trubki(t, T, text="", author="", title="", **_):
    """--text реплика (по словам), --author кто и откуда"""
    im, d = _canvas(title); cx, cy = W * 0.22, H * 0.52; d.rounded_rectangle([cx - 60, cy - 160, cx + 60, cy + 160], radius=40, fill=(70, 72, 82)); d.ellipse([cx - 90, cy - 220, cx + 90, cy - 100], fill=(70, 72, 82)); d.ellipse([cx - 90, cy + 100, cx + 90, cy + 220], fill=(70, 72, 82))
    for i in range(1, 5): a = int(255 * clamp(1.2 - i * 0.25) * (0.5 + 0.5 * math.sin(t * 6 + i))); l = rgba(); ImageDraw.Draw(l).arc([cx + 60 - i * 70, cy - i * 70, cx + 60 + i * 70, cy + i * 70], start=-40, end=40, fill=TEAL + (a,), width=10); im = over(im, l)
    d = ImageDraw.Draw(im); words = str(text).upper().split(); n = int(len(words) * ease_io(seg(t, 0.6, 3.4))); f = _font(HEAD, 64); lines = _wrap_lines(d, " ".join(words[:n]), f, W * 0.5, 4)
    for i, l_ in enumerate(lines): d.text((W * 0.42, H * 0.36 + i * 84), l_, font=f, fill=INK)
    if n >= len(words) and author: text_fit(d, (W * 0.42, H * 0.36 + len(lines) * 84 + 20), str(author).upper(), HEAD, 34, W * 0.5, GREY)
    return im

def _d_pustoy_stul(t, T, rows=(), text="", title="", **_):
    """--row «СТОРОНА|да» пришёл / «СТОРОНА|нет» не пришёл (3–5), --text вывод"""
    rr = _rows(rows, 5) or [["США", "да"], ["УКРАИНА", "да"], ["РОССИЯ", "да"], ["ЕВРОПА", "нет"]]; im, d = _canvas(title); d.ellipse([W * 0.20, H * 0.40, W * 0.80, H * 0.80], fill=(44, 46, 54)); n = len(rr)
    for i, r in enumerate(rr):
        a = -math.pi / 2 + 2 * math.pi * i / n; x, y = W * 0.5 + W * 0.30 * math.cos(a), H * 0.60 + H * 0.26 * math.sin(a); here = (r[1].strip().lower() in ("да", "+", "yes")) if len(r) > 1 else True; k = ease_out(seg(t, 0.3 + i * 0.4, 0.7 + i * 0.4))
        if k <= 0: continue
        if here: _siluet(d, x, y - 60, 180 * k, (90, 92, 102))
        else:
            d.rounded_rectangle([x - 50, y - 110, x + 50, y - 10], radius=10, outline=RED, width=6)
            if int(t * 2) % 2 == 0: d.text((x, y - 60), "?", font=_font(HEAD, 70), fill=RED, anchor="mm")
        text_fit(d, (x, y + 50), r[0].upper(), HEAD, 34, 300, INK if here else RED, anchor="mm")
    if t > 3.4 and text: text_fit(d, (W * 0.5, H * 0.60), str(text).upper(), HEAD, 44, W * 0.5, GOLD, anchor="mm")
    return im

def _d_beydzh(t, T, author="", role="", text="", title="", **_):
    """--author имя на бейдже, --role должность, --text шапка бейджа"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.0, 0.8)); sw = 10 * math.sin(t * 2.2) * (1 - k * 0.5); bx, by, bw, bh = W * 0.5 - 320, H * 0.26 + (1 - k) * 200, 640, 620
    d.line([(W * 0.5 - 40, 0), (bx + bw / 2 + sw, by)], fill=(90, 92, 102), width=10); d.line([(W * 0.5 + 40, 0), (bx + bw / 2 + sw, by)], fill=(90, 92, 102), width=10); bx += sw
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=24, fill=(236, 232, 222)); d.rectangle([bx, by, bx + bw, by + 90], fill=BLUE); text_fit(d, (bx + bw / 2, by + 45), str(text or "").upper(), HEAD, 36, bw - 40, INK, anchor="mm"); _siluet(d, bx + bw / 2, by + 260, 240, (120, 122, 132))
    nm = str(author).upper(); rl = str(role).upper(); n = int(len(nm) * ease_io(seg(t, 1.0, 2.2))); n2 = int(len(rl) * ease_io(seg(t, 2.2, 3.2)))
    text_fit(d, (bx + bw / 2, by + 440), nm[:n], HEAD, 60, bw - 60, INKD, anchor="mm"); text_fit(d, (bx + bw / 2, by + 510), rl[:n2], HEAD, 36, bw - 60, (110, 106, 100), anchor="mm")
    for i in range(30): d.rectangle([bx + 60 + i * 17, by + 560, bx + 60 + i * 17 + (6 if i % 3 else 10), by + 600], fill=INKD)
    return im

def _d_kreslo_tablichka(t, T, text="", title="", kick="", **_):
    """--text должность на табличке"""
    im, d = _canvas(title); cx, cy = W * 0.5, H * 0.50; d.rounded_rectangle([cx - 220, cy - 260, cx + 220, cy + 120], radius=40, fill=(70, 72, 82)); d.rounded_rectangle([cx - 260, cy + 60, cx + 260, cy + 180], radius=30, fill=(60, 62, 70)); d.rectangle([cx - 30, cy + 180, cx + 30, cy + 300], fill=(60, 62, 70))
    k = ease_out_expo(seg(t, 1.0, 1.5))
    if k > 0: d.rectangle([cx - 300 * k, H * 0.80, cx + 300 * k, H * 0.80 + 80], fill=(226, 220, 200)); text_fit(d, (cx, H * 0.80 + 40), str(text or "").upper(), HEAD, int(40 * k) + 1, 560, INKD, anchor="mm")
    if t > 2.4 and int(t * 2) % 2 == 0: d.text((cx, cy - 80), "?", font=_font(HEAD, 200), fill=RED, anchor="mm")
    if t > 3.4: _kicker(d, kick)
    return im

def _d_gruppa_podsvetka(t, T, rows=(), text="", title="", **_):
    """--row «ФАМИЛИЯ» 3–6, «ФАМИЛИЯ|!» — подсвеченный; --text вывод"""
    rr = _rows(rows, 6) or [["А"], ["Б", "!"], ["В"]]; im, d = _canvas(title); k = ease_io(seg(t, 1.4, 2.4)); n = len(rr)
    for i, r in enumerate(rr):
        x = W * (0.5 if n == 1 else 0.15 + 0.7 * i / (n - 1)); hot = len(r) > 1 and r[1].strip() == "!"; col = GOLD if hot else tuple(int(c) for c in (90 - 50 * k, 92 - 50 * k, 102 - 50 * k))
        _siluet(d, x, H * 0.50, 320 if not hot else 320 + 40 * k, col); text_fit(d, (x, H * 0.78), r[0].upper(), HEAD, 38, 300, GOLD if hot and k > 0.5 else (INK if k < 0.5 else GREY), anchor="mm")
    if k >= 1 and text: text_fit(d, (W * 0.5, H * 0.88), str(text).upper(), HEAD, 40, W - 2 * MX, GOLD, anchor="mm")
    return im

# ═══════════════ Е · ОТКРЫВАШКИ ПЕРВОЙ МИНУТЫ ═══════════════
def _e_vopros_tri_podzagolovka(t, T, title="", rows=(), **_):
    """--title вопрос, --row «подзаголовок» ×3"""
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); k = ease_out_expo(seg(t, 0.2, 0.8)); text_fit(d, (MX, H * 0.22 + (1 - k) * 60), str(title or "").upper(), HEAD, 120, W - 2 * MX, INK)
    for i, r in enumerate(_rows(rows, 3)):
        kk = ease_out_expo(seg(t, 1.2 + i * 0.6, 1.7 + i * 0.6))
        if kk <= 0: continue
        y = H * 0.48 + i * 120; col = (RED, BLUE, GOLD)[i]; d.rectangle([MX, y, MX + 14, y + 70], fill=col); text_fit(d, (MX + 40 + (1 - kk) * 60, y + 10), r[0].upper(), HEAD, 52, W - 2 * MX - 60, INK)
    return im

def _e_pesochnye_chasy(t, T, rows=(), title="", **_):
    """--row «ПОДПИСЬ|ЕДИНИЦА» ×2 (медленное и быстрое)"""
    rr = _rows(rows, 2)
    while len(rr) < 2: rr.append(["", ""])
    im, d = _canvas(title); cx, cy = W * 0.28, H * 0.52; k = ease_io(seg(t, 0.3, T - 0.5)); d.polygon([(cx - 160, cy - 260), (cx + 160, cy - 260), (cx + 10, cy), (cx + 160, cy + 260), (cx - 160, cy + 260), (cx - 10, cy)], outline=INK, width=8)
    top = Image.new("L", (W, H), 0); ImageDraw.Draw(top).polygon([(cx - 150, cy - 250 + 250 * k), (cx + 150, cy - 250 + 250 * k), (cx, cy - 6)], fill=255); sand = Image.new("RGBA", (W, H), GOLD + (255,)); sand.putalpha(top); im = over(im, sand)
    bot = Image.new("L", (W, H), 0); hb = 240 * k; ImageDraw.Draw(bot).polygon([(cx - 150 * k, cy + 250), (cx + 150 * k, cy + 250), (cx, cy + 250 - hb)], fill=255); sand2 = Image.new("RGBA", (W, H), GOLD + (255,)); sand2.putalpha(bot); im = over(im, sand2); d = ImageDraw.Draw(im); d.line([(cx, cy), (cx, cy + 250 - hb)], fill=GOLD, width=4)
    for i, (y, col) in enumerate(((H * 0.34, BLUE), (H * 0.58, RED))): text_fit(d, (W * 0.50, y), rr[i][0].upper(), HEAD, 70, W * 0.45, INK); text_fit(d, (W * 0.50, y + 95), (rr[i][1] if len(rr[i]) > 1 else "").upper(), HEAD, 50, W * 0.45, col)
    return im

def _e_tri_zuma(t, T, tochki=(), accent="", title="", **_):
    """--tochki одна точка «ГОРОД=шир,долг», --accent страна"""
    pts = _tochki(tochki) or [("ЗАПОРОЖЬЕ", 35.14, 47.84)]; nm, lo, la = pts[0]; adm = en(accent or "Украина"); ph = seg(t, 0, T)
    if ph < 0.34: ok = Okno(lo - 40, lo + 30, la - 20, la + 22); hot = None
    elif ph < 0.67:
        rings = polys(adm); xs = [x for r in rings for x, y in r] or [lo]; ys = [y for r in rings for x, y in r] or [la]; ok = Okno(min(xs) - 2, max(xs) + 2, min(ys) - 1, max(ys) + 1); hot = adm
    else: ok = Okno(lo - 0.8, lo + 0.8, la - 0.5, la + 0.5); hot = adm
    im = _base_map(ok, hot, extra=("France", "United Kingdom", "Italy", "Spain", "Sweden", "Norway", "Greece", "Kazakhstan", "Iran", "Iraq", "Syria", "Egypt")); d = ImageDraw.Draw(im); x, y = ok.xy(lo, la)
    if ph >= 0.67: im = _ring(im, x, y, t, 0, RED, 3, 120); d = ImageDraw.Draw(im); d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=RED); d.text((x + 24, y - 30), nm.upper(), font=_font(HEAD, 60), fill=INK)
    else: d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=RED)
    lab = ("РЕГИОН", EN_RU.get(adm, str(accent or "").upper()), nm.upper())[0 if ph < 0.34 else (1 if ph < 0.67 else 2)]; d.text((W - MX, MY), lab, font=_font(HEAD, 54), fill=GREY, anchor="ra"); _title(d, title)
    return im

def _e_dva_slova_razlom(t, T, top=None, bottom=None, text="", title="", **_):
    """--top-text слово 1, --bottom-text слово 2, --text подпись внизу"""
    top = top or {}; bottom = bottom or {}; im, d = _canvas(title); k2 = ease_io(seg(t, 1.6, 2.6)); sh = 90 * k2
    text_fit(d, (W / 2 - sh, H * 0.38 - sh * 0.3), str(top.get("text") or "").upper(), HEAD, 200, W - 2 * MX, INK, anchor="mm"); text_fit(d, (W / 2 + sh, H * 0.64 + sh * 0.3), str(bottom.get("text") or "").upper(), HEAD, 200, W - 2 * MX, RED, anchor="mm")
    if k2 > 0: pts = [(W * 0.1 + i * W * 0.08, H * 0.51 + random.Random(i).uniform(-30, 30) * k2) for i in range(12)]; n = max(2, int(len(pts) * k2)); d.line(pts[:n], fill=GOLD, width=8, joint="curve")
    if t > 3.2 and text: text_fit(d, (W / 2, H * 0.90), str(text).upper(), HEAD, 40, W - 2 * MX, GREY, anchor="mm")
    return im

def _e_pustaya_ramka(t, T, text="", fix="", title="", **_):
    """--text фраза внутри рамки (печатается), --fix вопрос под ней"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.2, 0.8)); bw, bh = W * 0.62 * k, H * 0.62 * k; cx, cy = W / 2, H * 0.5; d.rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], outline=INK, width=6)
    for sx in (-1, 1):
        for sy in (-1, 1): x, y = cx + sx * bw / 2, cy + sy * bh / 2; d.line([(x, y), (x - sx * 60, y)], fill=GOLD, width=12); d.line([(x, y), (x, y - sy * 60)], fill=GOLD, width=12)
    if int(t * 2) % 2 == 0 and t > 0.8: d.ellipse([cx - bw / 2 + 30, cy - bh / 2 + 30, cx - bw / 2 + 50, cy - bh / 2 + 50], fill=RED)
    s = str(text or "").upper(); n = int(len(s) * ease_io(seg(t, 1.0, 2.6))); text_fit(d, (cx, cy - 40), s[:n], HEAD, 80, max(bw - 80, 200), INK, anchor="mm")
    if t > 2.8 and fix: text_fit(d, (cx, cy + 60), str(fix).upper(), HEAD, 50, max(bw - 80, 200), GOLD, anchor="mm")
    return im

def _e_tri_fakta_kaskad(t, T, rows=(), title="", **_):
    """--row «ЧИСЛО|подпись» ×3"""
    rr = _rows(rows, 3); im, d = _canvas(title); cols = (RED, GOLD, BLUE)
    for i, r in enumerate(rr):
        k = ease_out_expo(seg(t, 0.3 + i * 0.7, 0.9 + i * 0.7))
        if k <= 0: continue
        x = MX + i * 60; y = H * 0.22 + i * 230 - (1 - k) * 400; w = W - 2 * MX - i * 60; plate(d, [x, y, x + w, y + 190], (28, 30, 36, 255), 14); d.rectangle([x, y, x + 16, y + 190], fill=cols[i])
        text_fit(d, (x + 50, y + 95), r[0].upper(), HEAD, 120, 420, INK, anchor="lm"); text_fit(d, (x + 480, y + 95), (r[1] if len(r) > 1 else "").upper(), HEAD, 50, w - 520, cols[i], anchor="lm")
    return im

def _e_otschet_do_sobytiya(t, T, text="", fix="", title="", **_):
    """--text название канала/рубрики (после 3-2-1), --fix заголовок темы"""
    im, d = _canvas("")
    if t < 3.0:
        n = 3 - int(t); k = ease_out_expo((t % 1.0) / 0.4 if (t % 1.0) < 0.4 else 1.0); f = _font(HEAD, int(600 * (1.5 - 0.5 * k)))
        p = (t % 1.0); r = 200 + 500 * p; l = rgba(); ImageDraw.Draw(l).ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], outline=RED + (int(200 * (1 - p)),), width=6); im = over(im, l); d = ImageDraw.Draw(im); d.text((W / 2, H / 2), "%d" % n, font=f, fill=INK, anchor="mm")
    else:
        k = ease_out_expo(seg(t, 3.0, 3.5)); text_fit(d, (W / 2, H * 0.46), str(text or title or "").upper(), HEAD, int(110 * k) + 1, W - 2 * MX, INK, anchor="mm")
        if t > 3.6 and fix: text_fit(d, (W / 2, H * 0.60), str(fix).upper(), HEAD, 56, W - 2 * MX, GOLD, anchor="mm")
    return im

def _e_zagolovok_izdaniya(t, T, source="", author="", text="", title="", **_):
    """--source издание, --author дата, --text заголовок"""
    im, d = _canvas(title); k = ease_out_expo(seg(t, 0.2, 0.7)); text_fit(d, (MX, H * 0.22), str(source or "").upper(), HEAD, int(60 * k) + 1, W * 0.6, GREY); d.text((W - MX, H * 0.22), str(author or "").upper(), font=_font(HEAD, int(44 * k) + 1), fill=GREY, anchor="ra")
    d.line([(MX, H * 0.31), (W - MX, H * 0.31)], fill=(60, 62, 70), width=3); head = str(text or "").upper(); n = int(len(head) * ease_io(seg(t, 0.8, 3.2))); f = _font(HEAD, 96); lines = _wrap_lines(d, head[:n], f, W - 2 * MX, 3)
    for i, l in enumerate(lines): d.text((MX, H * 0.36 + i * 120), l, font=f, fill=INK)
    if n >= len(head) and head: ku = ease_io(seg(t, 3.3, 3.9)); y = H * 0.36 + len(lines) * 120 + 10; d.line([(MX, y), (MX + (W - 2 * MX) * ku, y)], fill=RED, width=10)
    return im

def _e_karta_fon_vopros(t, T, tochki=(), accent="", rows=(), title="", **_):
    """--tochki точка пульса, --accent страна, --row строки вопроса ×2–3 (последняя жёлтая)"""
    pts = _tochki(tochki) or [("", 35.14, 47.84)]; adm = en(accent or "Украина"); rings = polys(adm); xs = [x for r in rings for x, y in r] or [pts[0][1]]; ys = [y for r in rings for x, y in r] or [pts[0][2]]
    ok = Okno(min(xs) - 1, max(xs) + 1, min(ys) - 0.5, max(ys) + 0.5); im = Image.new("RGBA", (W, H), BG + (255,)); lay = rgba()
    for a in ("Russia", "Belarus", "Poland", "Moldova", "Romania", "Hungary", "Slovakia", "Turkey", "Germany", "France"): draw_country(lay, ok, a, (24, 26, 31, 255), (36, 38, 44, 255), 1)
    draw_country(lay, ok, adm, (34, 36, 44, 255), (70, 72, 82, 255), 2); im = over(im, lay); x, y = ok.xy(pts[0][1], pts[0][2]); im = _ring(im, x, y, t, 0, RED, 3, 90)
    k = ease_out_expo(seg(t, 0.4, 1.0)); im = over(im, Image.new("RGBA", (W, H), (0, 0, 0, int(110 * k)))); d = ImageDraw.Draw(im); rr = [r[0] for r in _rows(rows, 3)] or [str(title or "").upper()]
    for i, ln in enumerate(rr): text_fit(d, (MX, H * (0.30 + 0.16 * i)), ln.upper(), HEAD, int(130 * k) + 1, W - 2 * MX, GOLD if i == len(rr) - 1 else INK)
    return im

def _e_siluety_i_vopros(t, T, rows=(), text="", title="", **_):
    """--row «СТОРОНА» ×3, --text вывод"""
    rr = [r[0] for r in _rows(rows, 3)] or ["КИЕВ", "ВАШИНГТОН", "МОСКВА"]; im, d = _canvas(title); cols = (BLUE, GOLD, RED); n = len(rr)
    for i, nm in enumerate(rr):
        x = W * (0.5 if n == 1 else 0.22 + 0.56 * i / (n - 1)); k = ease_out(seg(t, 0.2 + i * 0.4, 0.7 + i * 0.4))
        if k <= 0: continue
        _siluet(d, x, H * 0.48, 320, cols[i % 3], k); text_fit(d, (x, H * 0.76), nm.upper(), HEAD, 44, 400, INK, anchor="mm")
    k2 = ease_out_expo(seg(t, 1.8, 2.3))
    if k2 > 0:
        for i in range(n - 1): x = W * (0.22 + 0.56 * (i + 0.5) / (n - 1)); d.text((x, H * 0.40), "?", font=_font(HEAD, int(160 * k2) + 1), fill=GOLD, anchor="mm")
    if t > 2.8 and text: text_fit(d, (W / 2, H * 0.90), str(text).upper(), HEAD, 50, W - 2 * MX, INK, anchor="mm")
    return im

# ═══════════════ Ж · ВОЕННАЯ СХЕМА ═══════════════
def _g_kupol_pvo(t, T, tochki=(), value="", title="", kick="", **_):
    """--tochki центр купола (город), --value радиус км"""
    pts = _tochki(tochki) or [("КИЕВ", 30.52, 50.45)]; c = pts[0]; R_km = _num(value, 150); ok = Okno(c[1] - R_km / 60.0 * 2.2, c[1] + R_km / 60.0 * 2.2, c[2] - R_km / 111.0 * 1.4, c[2] + R_km / 111.0 * 1.4)
    im = _base_map(ok); d = ImageDraw.Draw(im); cx, cy = ok.xy(c[1], c[2]); k = ease_out(seg(t, 0.4, 2.4)); R = (R_km / 111.0) * ok.s * k
    l = rgba(); ImageDraw.Draw(l).pieslice([cx - R, cy - R, cx + R, cy + R], start=180, end=360, fill=TEAL + (40,), outline=TEAL + (220,), width=5); im = over(im, l); d = ImageDraw.Draw(im); sb = 0
    for i in range(9):
        ang = math.radians(200 + i * 16); start = (cx + 900 * math.cos(ang), cy + 900 * math.sin(ang)); p = clamp((t - 0.8 - i * 0.25) / 2.2)
        if p <= 0: continue
        x, y = start[0] + (cx - start[0]) * p, start[1] + (cy - start[1]) * p
        if math.hypot(x - cx, y - cy) <= R and i % 3 != 0: sb += 1; d.text((x, y), "×", font=_font(HEAD, 44), fill=GOLD, anchor="mm")
        else: d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=RED)
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=INK); d.text((cx + 20, cy + 10), c[0].upper(), font=_font(HEAD, 40), fill=INK); d.text((W - MX, H * 0.30), "СХЕМА", font=_font(HEAD, 40), fill=GREY, anchor="rm")
    _title(d, title)
    if t > 3.6: _kicker(d, kick)
    return im

def _g_traektoriya_rakety(t, T, tochki=(), text="", value="", title="", **_):
    """--tochki: пуск, цель; --text подпись пуска; --value минуты подлёта"""
    pts = _tochki(tochki) or [("ПУСК", 39.7, 47.2), ("КИЕВ", 30.52, 50.45)]; ok = _okno_for(pts, 0.8); im = _base_map(ok); d = ImageDraw.Draw(im); a = ok.xy(pts[0][1], pts[0][2]); b = ok.xy(pts[1][1], pts[1][2]) if len(pts) > 1 else (a[0] - 500, a[1]); k = ease_io(seg(t, 0.4, 3.0)); arc = []
    for i in range(0, int(80 * k) + 1): u = i / 80; arc.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - math.sin(u * math.pi) * 260))
    l = rgba(); glow_line(l, arc, RED, 5); im = over(im, l); d = ImageDraw.Draw(im)
    if arc: d.ellipse([arc[-1][0] - 10, arc[-1][1] - 10, arc[-1][0] + 10, arc[-1][1] + 10], fill=INK)
    d.text((a[0], a[1] + 30), (text or pts[0][0]).upper(), font=_font(HEAD, 34), fill=GREY, anchor="mm"); d.text((b[0], b[1] + 34), pts[1][0].upper() if len(pts) > 1 else "", font=_font(HEAD, 40), fill=INK, anchor="mm")
    if value: d.text((W - MX, H * 0.86), "ПОДЛЁТ %d МИН" % int(_num(value) * k), font=_font(HEAD, 70), fill=RED, anchor="rm")
    _title(d, title)
    return im

def _g_roy_dronov(t, T, tochki=(), value="", title="", kick="", **_):
    """--tochki центр (цель), --value число в рое"""
    pts = _tochki(tochki) or [("", 35.0, 48.5)]; c = pts[0]; ok = Okno(c[1] - 5, c[1] + 5.5, c[2] - 3, c[2] + 3); im = _base_map(ok); d = ImageDraw.Draw(im); rnd = random.Random(7); k = seg(t, 0.3, 4.0); N = int(clamp(_num(value, 60), 5, 200)); total, sb = 0, 0
    for i in range(N):
        x0, y0 = W * 0.92 + rnd.uniform(-40, 40), H * (0.3 + rnd.uniform(0, 0.5)); x1, y1 = W * 0.18 + rnd.uniform(-60, 60), H * (0.35 + rnd.uniform(0, 0.3)); p = clamp(k * 1.3 - rnd.uniform(0, 0.3))
        if p <= 0: continue
        total += 1; x, y = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p + math.sin(t * 5 + i) * 6
        if p > 0.6 and i % 4: sb += 1; d.text((x, y), "×", font=_font(HEAD, 30), fill=GOLD, anchor="mm")
        else: d.polygon([(x, y - 7), (x + 8, y + 6), (x - 8, y + 6)], fill=RED)
    d.text((MX, H * 0.86), "В ВОЗДУХЕ %d · СБИТО %d · СХЕМА" % (total - sb, sb), font=_font(HEAD, 54), fill=INK); _title(d, title)
    if t > 4.2: _kicker(d, kick)
    return im

def _g_zona_bezopasnosti(t, T, rows=(), tochki=(), value="", title="", kick="", **_):
    """--row «ГРАНИЦА|долг,шир;долг,шир;…» линия границы, --value глубина км, --tochki города для подписи"""
    rr = _rows(rows, 1)
    try: gr = [(float(a), float(b)) for a, b in (x.split(",") for x in rr[0][1].split(";"))] if rr and len(rr[0]) > 1 else []
    except Exception: gr = []
    gr = gr or [(34.0, 51.9), (35.0, 51.6), (36.0, 51.1), (37.0, 50.7), (38.0, 50.3), (39.2, 50.0)]; cities = _tochki(tochki); ok = _okno_for([("", lo, la) for lo, la in gr] + cities, 1.2); im = _base_map(ok); d = ImageDraw.Draw(im); k = ease_io(seg(t, 0.5, 3.0))
    pts = [ok.xy(*p) for p in gr]; depth_km = _num(value, 30); depth = (depth_km / 111.0) * ok.s * k; poly = pts + [(x + depth * 0.4, y + depth) for x, y in reversed(pts)]
    l = rgba(); ImageDraw.Draw(l).polygon(poly, fill=RED + (70,)); im = over(im, l); d = ImageDraw.Draw(im); d.line(pts, fill=RED, width=6, joint="curve"); mid = pts[len(pts) // 2]; text_fit(d, (mid[0] + 20, mid[1] + depth + 30), "ГЛУБИНА %d КМ" % int(depth_km * k), HEAD, 50, W * 0.4, RED)
    for nm, lo, la in cities: x, y = ok.xy(lo, la); d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=INK); d.text((x + 16, y - 18), nm.upper(), font=_font(HEAD, 34), fill=INK)
    _title(d, title)
    if t > 3.4: _kicker(d, kick)
    return im

def _g_okop_liniya(t, T, rows=(), value="", title="", kick="", **_):
    """--row «ЭШЕЛОН» ×2–4, --value общая глубина км"""
    rr = [r[0] for r in _rows(rows, 4)] or ["ПЕРЕДОВАЯ", "ВТОРАЯ ЛИНИЯ", "ТЫЛОВАЯ"]; im, d = _canvas(title); cols = (RED, GOLD, TEAL, BLUE); n = len(rr)
    for i, lab in enumerate(rr):
        k = ease_io(seg(t, 0.4 + i * 0.9, 1.4 + i * 0.9))
        if k <= 0: continue
        x = W * (0.30 + 0.36 * i / max(n - 1, 1)); pts = [(x + math.sin(j * 0.9) * 20, H * 0.22 + (H * 0.6) * j / 20) for j in range(0, int(20 * k) + 1)]
        if len(pts) > 1: d.line(pts, fill=cols[i % 4], width=10, joint="curve")
        for j in range(0, int(20 * k), 3): px, py = pts[j]; d.line([(px - 14, py), (px + 14, py)], fill=cols[i % 4], width=4)
        if k >= 1: text_fit(d, (x, H * 0.86), lab.upper(), HEAD, 32, 320, cols[i % 4], anchor="mm")
    k3 = ease_io(seg(t, 3.4, 4.2))
    if k3 > 0 and value: d.line([(W * 0.30, H * 0.14), (W * 0.30 + W * 0.36 * k3, H * 0.14)], fill=INK, width=4); d.text((W * 0.48, H * 0.10), "ГЛУБИНА %d КМ" % int(_num(value) * k3), font=_font(HEAD, 40), fill=INK, anchor="mm")
    d.text((MX, H * 0.5), "ПРОТИВНИК", font=_font(HEAD, 40), fill=RED, anchor="lm"); d.text((W - MX, H * 0.5), "ТЫЛ", font=_font(HEAD, 40), fill=TEAL, anchor="rm")
    return im

def _g_korabl_siluet(t, T, tochki=(), value="", title="", kick="", **_):
    """--tochki порты «ПОРТ=шир,долг» (1–3), --value число кораблей"""
    ports = _tochki(tochki) or [("СЕВАСТОПОЛЬ", 33.52, 44.6)]; ok = _okno_for(ports, 3.0); im = _base_map(ok, None); d = ImageDraw.Draw(im); n = int(clamp(_num(value, 3), 1, 8))
    for nm, lo, la in ports: x, y = ok.xy(lo, la); d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=INK); d.text((x, y - 36), nm.upper(), font=_font(HEAD, 32), fill=INK, anchor="mm")
    for i in range(n):
        nm, lo, la = ports[i % len(ports)]; ang = 195 + (i * 37) % 60; k = ease_io(seg(t, 0.6 + i * 0.5, 3.6 + i * 0.5)); x0, y0 = ok.xy(lo, la); x, y = x0 + 420 * k * math.cos(math.radians(ang)), y0 - 420 * k * math.sin(math.radians(ang))
        for j in range(0, int(40 * k), 2): u = j / 40.0 / max(k, 1e-6); px, py = x0 + (x - x0) * u, y0 + (y - y0) * u; d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=GREY)
        d.polygon([(x - 40, y), (x + 40, y), (x + 28, y + 14), (x - 28, y + 14)], fill=RED); d.rectangle([x - 10, y - 16, x + 10, y], fill=RED)
    _title(d, title)
    if t > 3.6: _kicker(d, kick)
    return im

def _g_aerodrom_tochki(t, T, tochki=(), accent="", title="", kick="", **_):
    """--tochki аэродромы, --accent имя подсвеченного"""
    af = _tochki(tochki) or [("ЭНГЕЛЬС", 46.2, 51.48), ("МОРОЗОВСК", 41.8, 48.3)]; ok = _okno_for(af, 1.0); im = _base_map(ok, None); d = ImageDraw.Draw(im); hotn = str(accent or "").upper()
    for i, (nm, lo, la) in enumerate(af):
        k = ease_out(seg(t, 0.4 + i * 0.5, 0.9 + i * 0.5))
        if k <= 0: continue
        x, y = ok.xy(lo, la); x = clamp(x, MX + 180, W - MX - 180); y = clamp(y, MY + 180, H - MY - 180); col = GOLD if nm.upper() == hotn and t > 2.8 else GREY
        d.rectangle([x - 22 * k, y - 6, x + 22 * k, y + 6], fill=col); d.rectangle([x - 6, y - 22 * k, x + 6, y + 22 * k], fill=col); r = 160 * k; l = rgba(); ImageDraw.Draw(l).ellipse([x - r, y - r, x + r, y + r], outline=col + (120,), width=2); im = over(im, l); d = ImageDraw.Draw(im); d.text((x, y + 40), nm.upper(), font=_font(HEAD, 30), fill=col, anchor="mm")
    _title(d, title)
    if t > 3.6: _kicker(d, kick)
    return im

def _g_poteri_shkala(t, T, rows=(), text="", title="", **_):
    """--row «КТО ЗАЯВЛЯЕТ|число ед.» ×2, --text вывод (разрыв)"""
    rr = _rows(rows, 2)
    while len(rr) < 2: rr.append(["", "0"])
    im, d = _canvas(title); k = ease_out(seg(t, 0.5, 3.0)); vals = [_num(r[1] if len(r) > 1 else 0) for r in rr]; mx = max(vals + [1.0])
    for i, (r, v) in enumerate(zip(rr, vals)):
        y = H * (0.38 + 0.24 * i); col = (BLUE, RED)[i]; unit = re.sub(r"[\d\s.,-]", "", r[1] if len(r) > 1 else ""); text_fit(d, (MX, y - 70), r[0].upper(), HEAD, 40, W * 0.5, col); d.rectangle([MX, y - 14, W - MX, y + 14], fill=(36, 38, 44)); d.rectangle([MX, y - 14, MX + (W - 2 * MX) * (v / mx) * k, y + 14], fill=col)
        d.text((W - MX, y - 70), ("%d" % int(v * k)) + (" " + unit if unit else ""), font=_font(HEAD, 40), fill=col, anchor="ra")
    if k >= 1 and text: text_fit(d, (W / 2, H * 0.80), str(text).upper(), HEAD, 70, W - 2 * MX, GOLD, anchor="mm")
    return im

def _g_brigada_sostav(t, T, rows=(), title="", kick="", **_):
    """--row «УЧАСТОК» ×3: откуда (последний) → куда (средний)"""
    rr = [r[0] for r in _rows(rows, 3)] or ["СЛАВЯНСК", "КРАМАТОРСК", "ДРУГОЙ УЧАСТОК"]
    while len(rr) < 3: rr.append("")
    im, d = _canvas(title); k = ease_io(seg(t, 1.2, 3.2)); xs = (W * 0.25, W * 0.5, W * 0.75)
    for nm, x in zip(rr, xs): d.rounded_rectangle([x - 180, H * 0.30, x + 180, H * 0.78], radius=14, outline=(70, 72, 82), width=3); text_fit(d, (x, H * 0.84), nm.upper(), HEAD, 34, 340, INK, anchor="mm")
    for i in range(6):
        sx = xs[2] - 180 + 40 + (i % 3) * 110 + 50; sy = H * 0.36 + (i // 3) * 120 + 40; tx = xs[1] - 180 + 40 + (i % 3) * 110 + 50; p = clamp(k * 1.4 - i * 0.08); x = sx + (tx - sx) * p; d.rectangle([x - 40, sy - 30, x + 40, sy + 30], fill=BLUE if p < 1 else GOLD)
    if k >= 1 and int(t * 2) % 2 == 0: d.text((xs[2], H * 0.54), "ПУСТО", font=_font(HEAD, 70), fill=RED, anchor="mm")
    if t > 3.6: _kicker(d, kick)
    return im

def _g_front_glubina(t, T, tochki=(), value="", text="", title="", kick="", **_):
    """--tochki: откуда, куда, подписи городов; --value км; --text «за N дней»"""
    pts = _tochki(tochki) or [("", 38.2, 48.45), ("", 37.55, 48.66)]; ok = _okno_for(pts, 1.4); im = _base_map(ok); d = ImageDraw.Draw(im); a = ok.xy(pts[0][1], pts[0][2]); b = ok.xy(pts[1][1], pts[1][2]) if len(pts) > 1 else (a[0] - 400, a[1]); k = ease_io(seg(t, 0.5, 3.4))
    ex, ey = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k; d.line([a, (ex, ey)], fill=RED, width=14); ang = math.atan2(b[1] - a[1], b[0] - a[0]); d.polygon([(ex, ey), (ex - 40 * math.cos(ang - 0.5), ey - 40 * math.sin(ang - 0.5)), (ex - 40 * math.cos(ang + 0.5), ey - 40 * math.sin(ang + 0.5))], fill=RED)
    km = _num(value, _hav(pts[0][1], pts[0][2], pts[1][1], pts[1][2]) if len(pts) > 1 else 10)
    for i in range(6): u = i / 5; px, py = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + 60; d.line([(px, py - 10), (px, py + 10)], fill=INK, width=3); d.text((px, py + 36), "%d" % int(km * u), font=_font(HEAD, 26), fill=GREY, anchor="mm")
    text_fit(d, (W - MX, H * 0.78), ("%d КМ " % int(km * k) + str(text or "")).upper(), HEAD, 70, W * 0.5, INK, anchor="rm")
    for nm, lo, la in pts[2:]: x, y = ok.xy(lo, la); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=INK); d.text((x - 16, y - 40), nm.upper(), font=_font(HEAD, 30), fill=INK, anchor="ra")
    _title(d, title)
    if t > 3.8: _kicker(d, kick)
    return im

# ═══════════════ З · ЭКОНОМИКА И САНКЦИИ ═══════════════
def _h_kurs_valyut(t, T, rows=(), text="", title="", kick="", **_):
    """--row «значение» 5–40 точек по порядку (или «дата|значение»), --text единица («₴ за $»)"""
    vals = [_num(r[-1]) for r in _rows(rows, 60)] or [41 + i * 0.05 for i in range(30)]; im, d = _canvas(title); k = ease_io(seg(t, 0.4, 4.0)); n = max(2, int(len(vals) * k)); x0, x1, y0, y1 = MX, W - MX, H * 0.25, H * 0.80; lo, hi = min(vals) - 0.5, max(vals) + 0.5
    pts = [(x0 + (x1 - x0) * i / (len(vals) - 1), y1 - (y1 - y0) * (v - lo) / (hi - lo)) for i, v in enumerate(vals[:n])]
    for j in range(5): y = y0 + (y1 - y0) * j / 4; d.line([(x0, y), (x1, y)], fill=(36, 38, 44), width=2); d.text((x0 - 10, y), ("%.1f" % (hi - (hi - lo) * j / 4)).replace(".", ","), font=_font(HEAD, 24), fill=GREY, anchor="rm")
    d.line(pts, fill=RED, width=6, joint="curve"); px, py = pts[-1]; p = (t * 1.5) % 1.0; r = 10 + 30 * p; l = rgba(); ImageDraw.Draw(l).ellipse([px - r, py - r, px + r, py + r], outline=RED + (int(220 * (1 - p)),), width=4); im = over(im, l); d = ImageDraw.Draw(im)
    d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=INK); d.text((min(px + 20, W - MX - 300), py - 70), (("%.2f" % vals[n - 1]).replace(".", ",") + " " + str(text or "")).strip(), font=_font(HEAD, 60), fill=INK)
    if t > 4.2: _kicker(d, kick)
    return im

def _h_barrel_cena(t, T, value="", rows=(), text="", title="", **_):
    """--value цена, --row «ПОРОГ|число» (необязательно), --text подпись («$ за баррель Urals»)"""
    im, d = _canvas(title); cx, y0, y1 = W * 0.28, H * 0.22, H * 0.84; k = ease_out(seg(t, 0.4, 3.0)); price = _num(value, 58) * k; rr = _rows(rows, 1); por = _num(rr[0][1]) if rr and len(rr[0]) > 1 else None; scale = max(_num(value, 58), por or 0) * 1.3 or 100
    d.rounded_rectangle([cx - 160, y0, cx + 160, y1], radius=40, fill=(40, 42, 48))
    for yy in (y0 + 40, (y0 + y1) / 2, y1 - 40): d.line([(cx - 160, yy), (cx + 160, yy)], fill=(60, 62, 70), width=6)
    lvl = min(y1 - (y1 - y0) * clamp(price / scale), y1 - 40); d.rounded_rectangle([cx - 150, lvl, cx + 150, y1 - 10], radius=20, fill=(40, 40, 30)); d.rectangle([cx - 150, lvl, cx + 150, lvl + 10], fill=GOLD)
    if por is not None: py = y1 - (y1 - y0) * clamp(por / scale); d.line([(cx - 200, py), (cx + 200, py)], fill=RED, width=5); text_fit(d, (cx + 220, py), ("%s · %d" % (rr[0][0], por)).upper(), HEAD, 32, W * 0.3, RED, anchor="lm")
    d.text((W * 0.62, H * 0.42), "%d" % int(price), font=_font(HEAD, 220), fill=INK); text_fit(d, (W * 0.62, H * 0.66), str(text or "").upper(), HEAD, 36, W * 0.33, GREY)
    return im

def _h_truba_gaz(t, T, value="", text="", title="", **_):
    """--value объём до перекрытия (число), --text единица; вентиль закрывается к концу"""
    im, d = _canvas(title); y = H * 0.52; d.rectangle([MX, y - 70, W - MX, y + 70], fill=(60, 62, 70)); d.rectangle([MX, y - 70, W - MX, y - 56], fill=(90, 92, 102)); k = seg(t, 2.6, 3.4); flow = 1 - k
    for i in range(40):
        ph = ((t * 0.9) + i / 40) % 1.0; x = MX + (W - 2 * MX) * ph
        if x < W * 0.5 or flow > 0.5: d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=BLUE)
    vx = W * 0.5; d.rectangle([vx - 30, y - 150, vx + 30, y - 70], fill=(90, 92, 102)); ang = -k * math.pi / 2; d.line([(vx - 90 * math.cos(ang), y - 150 - 90 * math.sin(ang)), (vx + 90 * math.cos(ang), y - 150 + 90 * math.sin(ang))], fill=RED if k > 0.5 else GOLD, width=18)
    text_fit(d, (W * 0.5, H * 0.80), ("ПОСТАВКИ ОСТАНОВЛЕНЫ" if k >= 1 else "%d %s" % (int(_num(value, 40) * flow), str(text or ""))).upper(), HEAD, 70, W - 2 * MX, RED if k >= 1 else INK, anchor="mm")
    return im

def _h_zamok_sankcii(t, T, value="", text="", title="", **_):
    """--value число пакетов, --text подпись у замка"""
    im, d = _canvas(title); x0, y0 = W * 0.22, H * 0.78; N = int(clamp(_num(value, 19), 1, 28))
    for i in range(N):
        kk = ease_out_expo(seg(t, 0.3 + i * (3.0 / N), 0.6 + i * (3.0 / N)))
        if kk <= 0: continue
        r, c = divmod(i, 7); x = x0 + c * 150 + (r % 2) * 75; y = y0 - r * 70 - (1 - kk) * 300; d.rounded_rectangle([x, y, x + 140, y + 60], radius=6, fill=(110, 60, 50)); d.text((x + 70, y + 30), "%d" % (i + 1), font=_font(HEAD, 30), fill=INK, anchor="mm")
    k = ease_out_expo(seg(t, 3.5, 3.9))
    if k > 0:
        lx, ly = W * 0.80, H * 0.50; d.rounded_rectangle([lx - 90 * k, ly - 40, lx + 90 * k, ly + 120], radius=16, fill=GOLD); d.arc([lx - 60, ly - 140, lx + 60, ly - 20], start=180, end=360, fill=GOLD, width=22); d.line([(lx - 60, ly - 80), (lx - 60, ly - 40)], fill=GOLD, width=22); d.line([(lx + 60, ly - 80), (lx + 60, ly - 40)], fill=GOLD, width=22)
        text_fit(d, (lx, ly + 170), str(text or "%d-Й ПАКЕТ" % N).upper(), HEAD, 44, 400, GOLD, anchor="mm")
    return im

def _h_torty_byudzhet(t, T, rows=(), title="", kick="", **_):
    """--row «ДОЛЯ|процент» 2–6 (первая — выезжает)"""
    rr = _rows(rows, 6) or [["А", "60"], ["Б", "40"]]; parts = [(r[0], _num(r[1] if len(r) > 1 else 0), (RED, BLUE, TEAL, GREY, GOLD, (120, 80, 160))[i % 6]) for i, r in enumerate(rr)]; tot = sum(p[1] for p in parts) or 1
    im, d = _canvas(title); cx, cy, R = W * 0.35, H * 0.55, 300; k = ease_io(seg(t, 0.4, 3.0)); a0 = -90; shown = 360 * k
    for i, (nm, pct, col) in enumerate(parts):
        sw = 360 * pct / tot; e = min(sw, max(0, shown - (a0 + 90)))
        if e > 0:
            off = 24 if (i == 0 and t > 3.2) else 0; ang = math.radians(a0 + sw / 2); ox, oy = off * math.cos(ang), off * math.sin(ang); d.pieslice([cx - R + ox, cy - R + oy, cx + R + ox, cy + R + oy], start=a0, end=a0 + e, fill=col)
        a0 += sw
    for i, (nm, pct, col) in enumerate(parts): y = H * 0.30 + i * 80; d.rectangle([W * 0.62, y, W * 0.62 + 40, y + 40], fill=col); text_fit(d, (W * 0.62 + 60, y + 20), "%s · %d %%" % (nm.upper(), round(100 * pct / tot)), HEAD, 40, W * 0.3, INK, anchor="lm")
    if t > 3.6: _kicker(d, kick)
    return im

def _h_vesy_import_eksport(t, T, rows=(), title="", kick="", **_):
    """--row «ПОДПИСЬ|число» ×2 (вправо, влево)"""
    rr = _rows(rows, 2)
    while len(rr) < 2: rr.append(["", "1"])
    im, d = _canvas(title); k = ease_io(seg(t, 0.4, 3.0)); vals = [_num(r[1] if len(r) > 1 else 1) for r in rr]; mx = max(vals + [1.0])
    for i, (r, v) in enumerate(zip(rr, vals)):
        y = H * (0.40 + 0.24 * i); col = (RED, TEAL)[i]; w = 120 * (v / mx) * k; dirr = 1 if i == 0 else -1; x0, x1 = (MX + 100, W - MX - 200) if dirr > 0 else (W - MX - 100, MX + 200); ex = x0 + (x1 - x0) * k
        d.line([(x0, y), (ex, y)], fill=col, width=int(w) + 2); d.polygon([(ex, y - w - 30), (ex + dirr * (w + 40), y), (ex, y + w + 30)], fill=col); text_fit(d, (W / 2, y - w / 2 - 60 if dirr > 0 else y + w / 2 + 60), ("%s · %d" % (r[0], v)).upper(), HEAD, 44, W * 0.6, col, anchor="mm")
    if t > 3.4: _kicker(d, kick)
    return im

def _h_monety_padayut(t, T, value="", text="", title="", **_):
    """--value сумма, --text единица и подпись (через |)"""
    im, d = _canvas(title); x = W * 0.30; base = H * 0.84; k = ease_io(seg(t, 0.3, 4.0)); v = _num(value, 20); n = int(min(26, max(4, v)) * k); d.rounded_rectangle([x - 240, base - 40, x + 240, base + 60], radius=20, fill=(50, 52, 60))
    for i in range(n): p = clamp(k * 22 - i); y = base - 40 - i * 18 - (1 - p) * 500; d.ellipse([x - 150, y - 16, x + 150, y + 16], fill=GOLD, outline=(160, 120, 20), width=3)
    parts = str(text or "").split("|"); text_fit(d, (W * 0.60, H * 0.45), ("%d " % int(v * k) + (parts[0].strip() if parts else "")).upper(), HEAD, 92, W * 0.36, INK)   # 27.12: было d.text без ограничения ширины — «500 ЗАДЕРЖ» уезжало за правый край
    if len(parts) > 1: text_fit(d, (W * 0.60, H * 0.64), parts[1].strip().upper(), HEAD, 36, W * 0.35, GREY)
    return im

def _h_birzha_svechi(t, T, rows=(), text="", title="", **_):
    """--row «значение» 6–30 по дням (закрытие), --text подпись вывода"""
    vals = [_num(r[-1]) for r in _rows(rows, 40)] or [100, 99, 101, 97, 95, 96, 92, 90, 91, 88]; im, d = _canvas(title); y0, y1 = H * 0.22, H * 0.80; lo, hi = min(vals) * 0.98, max(vals) * 1.02; cw = (W - 2 * MX) / max(len(vals), 1)
    sy = lambda v: y1 - (y1 - y0) * (v - lo) / max(hi - lo, 1e-6)
    for i in range(1, len(vals)):
        k = ease_out_expo(seg(t, 0.3 + i * (3.4 / len(vals)), 0.6 + i * (3.4 / len(vals))))
        if k <= 0: break
        o, c = vals[i - 1], vals[i]; col = TEAL if c >= o else RED; x = MX + cw * (i - 0.5); d.line([(x, sy(max(o, c)) - 8), (x, sy(min(o, c)) + 8)], fill=col, width=3); d.rectangle([x - cw * 0.3, sy(max(o, c)), x + cw * 0.3, sy(min(o, c)) + 1], fill=col)
    if t > 4.0 and text: text_fit(d, (W - MX, H * 0.86), str(text).upper(), HEAD, 36, W * 0.6, GREY, anchor="rm")
    return im

def _h_schet_na_oplatu(t, T, rows=(), text="", author="", title="", kick="", **_):
    """--row «СТАТЬЯ|сумма» 2–6, --text шапка счёта, --author итого (строка)"""
    rr = _rows(rows, 6) or [["СТАТЬЯ", "0"]]; im, d = _canvas(title); x0, y0 = W * 0.22, H * 0.16; d.rectangle([x0, y0, x0 + 1080, y0 + 760], fill=PAPER); text_fit(d, (x0 + 40, y0 + 30), str(text or "СЧЁТ").upper(), HEAD, 32, 1000, INKD)
    for i, r in enumerate(rr):
        kk = seg(t, 0.6 + i * 0.6, 1.0 + i * 0.6)
        if kk <= 0: continue
        y = y0 + 120 + i * 80; nm = r[0].upper(); text_fit(d, (x0 + 40, y), nm[:int(len(nm) * kk)], HEAD, 40, 700, INKD)
        if kk >= 1: d.text((x0 + 1040, y), (r[1] if len(r) > 1 else "").upper(), font=_font(HEAD, 40), fill=INKD, anchor="ra")
    ts = 1.0 + len(rr) * 0.6 + 0.4
    if t > ts and author: k = ease_out_expo(seg(t, ts, ts + 0.4)); d.rectangle([x0 + 20, y0 + 580, x0 + 20 + 1040 * k, y0 + 680], fill=RED); d.text((x0 + 40, y0 + 630), "ИТОГО", font=_font(HEAD, 54), fill=INK, anchor="lm"); text_fit(d, (x0 + 1040, y0 + 630), str(author).upper(), HEAD, 54, 700, INK, anchor="rm")
    if t > ts + 0.8: _kicker(d, kick)
    return im

def _h_dolg_schetchik(t, T, value="", rows=(), text="", title="", **_):
    """--value стартовое число, --row «прирост в секунду» (число), --text подпись"""
    im, d = _canvas(title); rr = _rows(rows, 1); inc = _num(rr[0][0]) if rr else 0.0; v = _num(value, 0) + t * inc; s = "{:,.0f}".format(v).replace(",", " ")
    text_fit(d, (W / 2, H * 0.48), s, HEAD, 150, W - 2 * MX, INK, anchor="mm"); text_fit(d, (W / 2, H * 0.64), str(text or "").upper(), HEAD, 40, W - 2 * MX, RED, anchor="mm"); ph = (t * 1.0) % 1.0; d.rectangle([MX, H * 0.78, MX + (W - 2 * MX) * ph, H * 0.78 + 8], fill=RED)
    return im

# ═══════════════ И · ЭФИРНАЯ ОБОЛОЧКА ═══════════════
def _i_srochno_plashka(t, T, text="", kick="", title="", **_):
    """--text заголовок (печатается), --kick слово на красной плашке («СРОЧНО»)"""
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); k = ease_out_expo(seg(t, 0.2, 0.7)); ko = ease_io(seg(t, T - 1.1, T - 0.6)); y = MY + (1 - k) * -200 - ko * 300
    d.rectangle([MX, y, MX + 260, y + 90], fill=RED); text_fit(d, (MX + 130, y + 45), str(kick or "СРОЧНО").upper(), HEAD, 48, 240, INK, anchor="mm"); txt = str(text or "").upper(); n = int(len(txt) * ease_io(seg(t, 0.6, 2.4))); plate(d, [MX + 260, y, W - MX, y + 90], (0, 0, 0, 220), 0); text_fit(d, (MX + 290, y + 45), txt[:n], HEAD, 48, W - 2 * MX - 320, INK, anchor="lm")
    return im

def _i_svodka_dnya(t, T, rows=(), title="", **_):
    """--row «ОБЪЕКТ|статус|^ v -» 3–5 строк"""
    rr = _rows(rows, 5) or [["ОБЪЕКТ", "СТАТУС", "-"]]; im, d = _canvas(title); sh = min(150, (0.66 * H) / max(len(rr), 1))
    for i, r in enumerate(rr):
        k = ease_out_expo(seg(t, 0.4 + i * 0.6, 0.9 + i * 0.6))
        if k <= 0: continue
        y = H * 0.26 + i * sh; s = (r[2].strip() if len(r) > 2 else "-"); col = RED if s in ("^", "v", "▲", "▼") else GREY; plate(d, [MX, y, MX + (W - 2 * MX) * k, y + 110], (28, 30, 36, 255), 10); d.rectangle([MX, y, MX + 16, y + 110], fill=col)
        text_fit(d, (MX + 50, y + 55), r[0].upper(), HEAD, 54, W * 0.38, INK, anchor="lm"); text_fit(d, (W * 0.48, y + 55), (r[1] if len(r) > 1 else "").upper(), HEAD, 44, W * 0.36, GREY, anchor="lm"); d.text((W - MX - 40, y + 55), {"▲": "^", "▼": "v"}.get(s, s), font=_font(HEAD, 60), fill=col, anchor="rm")
    return im

def _i_chasy_mirovye(t, T, rows=(), title="", **_):
    """--row «ГОРОД|смещение часов относительно среднего|!» ×3 («!» — подсвеченный)"""
    rr = _rows(rows, 3) or [["ВАШИНГТОН", "-7"], ["КИЕВ", "0", "!"], ["МОСКВА", "1"]]; im, d = _canvas(title); n = len(rr)
    for i, r in enumerate(rr):
        off = _num(r[1] if len(r) > 1 else 0); hot = len(r) > 2 and r[2].strip() == "!"; col = GOLD if hot else GREY; cx, cy, R = W * (0.5 if n == 1 else 0.22 + 0.56 * i / (n - 1)), H * 0.50, 170; d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=col, width=8)
        for j in range(12): a = math.radians(j * 30); d.line([(cx + (R - 24) * math.cos(a), cy + (R - 24) * math.sin(a)), (cx + (R - 8) * math.cos(a), cy + (R - 8) * math.sin(a))], fill=col, width=4)
        hh = (12 + off + t * 0.25) % 12; mm = (t * 15) % 60; ah = math.radians(hh * 30 - 90); am = math.radians(mm * 6 - 90); d.line([(cx, cy), (cx + 90 * math.cos(ah), cy + 90 * math.sin(ah))], fill=INK, width=10); d.line([(cx, cy), (cx + 130 * math.cos(am), cy + 130 * math.sin(am))], fill=col, width=5)
        text_fit(d, (cx, cy + R + 50), r[0].upper(), HEAD, 40, 400, col, anchor="mm")
    return im

def _i_pogoda_fronta(t, T, tochki=(), rows=(), title="", **_):
    """--tochki участки «МЕСТО=шир,долг», --row «МЕСТО|статус|!» (! — красный)"""
    pts = _tochki(tochki) or [("", 36.0, 48.5)]; st = {r[0].upper(): (r[1] if len(r) > 1 else "", len(r) > 2 and r[2].strip() == "!") for r in _rows(rows)}; ok = _okno_for(pts, 1.2); im = _base_map(ok); d = ImageDraw.Draw(im)
    for i, (nm, lo, la) in enumerate(pts[:6]):
        k = ease_out_expo(seg(t, 0.4 + i * 0.6, 0.9 + i * 0.6))
        if k <= 0: continue
        x, y = ok.xy(lo, la); x = clamp(x, MX + 120, W - MX - 120); y = clamp(y, MY + 110, H - MY - 70); s, hot = st.get(nm.upper(), ("", False)); col = RED if hot else GOLD; plate(d, [x - 120 * k, y - 50, x + 120 * k, y + 50], (0, 0, 0, 200), 12); d.rectangle([x - 120 * k, y - 50, x - 120 * k + 12, y + 50], fill=col)
        if k > 0.8: text_fit(d, (x + 6, y - 20), nm.upper(), HEAD, 30, 220, INK, anchor="mm"); text_fit(d, (x + 6, y + 18), s.upper(), HEAD, 28, 220, col, anchor="mm")
    _title(d, title)
    return im

def _i_tablo_vyletov(t, T, rows=(), title="", **_):
    """--row «НАПРАВЛЕНИЕ|СТАТУС|цвет: ok/red/gold» 3–5"""
    rr = _rows(rows, 5) or [["А — Б", "ЗАДЕРЖАН", "gold"]]; im, d = _canvas(title); sh = min(150, (0.66 * H) / max(len(rr), 1))
    for i, r in enumerate(rr):
        y = H * 0.26 + i * sh; d.rectangle([MX, y, W - MX, y + 110], fill=(24, 26, 31)); k = seg(t, 0.4 + i * 0.5, 0.9 + i * 0.5); text_fit(d, (MX + 40, y + 55), r[0].upper(), HEAD, 50, W * 0.5, INK, anchor="lm")
        if k > 0:
            st = (r[1] if len(r) > 1 else "").upper(); col = {"ok": TEAL, "red": RED, "gold": GOLD}.get((r[2].strip().lower() if len(r) > 2 else "gold"), GOLD); flip = int(t * 10) % 2 == 0 and k < 1; txt = st if not flip else "".join(random.Random(int(t * 10) + i).choice("АБВГДЕЖЗ") for _ in st)
            d.rectangle([W * 0.60, y + 15, W - MX - 40, y + 95], fill=(36, 38, 44)); text_fit(d, (W * 0.62, y + 55), txt, HEAD, 48, W * 0.3, col if not flip else GREY, anchor="lm")
    return im

def _i_bars_citat(t, T, rows=(), title="", **_):
    """--row «КТО|цитата» 2–5, крутятся по очереди"""
    quotes = [(r[0], r[1] if len(r) > 1 else "") for r in _rows(rows, 5)] or [("", "")]; im, d = _canvas(title); y = H * 0.50; plate(d, [MX, y - 80, W - MX, y + 80], (24, 26, 31, 255), 12); cols = (RED, BLUE, GOLD, TEAL, GREY)
    cyc = (t * (len(quotes) / max(T - 0.5, 1))) % len(quotes); i = int(cyc); p = cyc - i; who, q = quotes[i]; kx = ease_out_expo(clamp(p / 0.25)) * (1 - ease_io(clamp((p - 0.8) / 0.2))); x = MX + 40 + (1 - kx) * 400
    text_fit(d, (x, y), str(q).upper(), HEAD, 70, W - 2 * MX - 400, INK, anchor="lm")
    if int(t * 3) % 3 != 0: text_fit(d, (W - MX - 40, y), str(who).upper(), HEAD, 40, 300, cols[i % 5], anchor="rm")
    return im

def _i_schetchik_prosmotrov(t, T, value="", text="", title="", **_):
    """--value число, --text подпись"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.3, 4.0)); v = int(_num(value, 0) * k); text_fit(d, (W / 2, H * 0.46), "{:,}".format(v).replace(",", " "), HEAD, 260, W - 2 * MX, INK, anchor="mm"); text_fit(d, (W / 2, H * 0.66), str(text or "").upper(), HEAD, 40, W - 2 * MX, GREY, anchor="mm"); d.rectangle([MX, H * 0.78, MX + (W - 2 * MX) * k, H * 0.78 + 10], fill=BLUE)
    return im

def _i_dva_ekrana(t, T, rows=(), text="", top=None, bottom=None, **_):
    """--top-text подпись левой половины, --bottom-text правой; --row «L|тезис» / «R|тезис» (по 2–3); --text вывод"""
    top = top or {}; bottom = bottom or {}; L = [r[1] for r in _rows(rows) if r and r[0].upper() in ("L", "Л") and len(r) > 1][:3]; R = [r[1] for r in _rows(rows) if r and r[0].upper() in ("R", "П") and len(r) > 1][:3]
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); d.rectangle([0, 0, W / 2 - 4, H], fill=(60, 28, 28)); d.rectangle([W / 2 + 4, 0, W, H], fill=(28, 40, 70))
    for i in range(max(len(L), len(R))):
        kl = ease_out_expo(seg(t, 0.4 + i * 1.0, 0.8 + i * 1.0)); kr = ease_out_expo(seg(t, 0.9 + i * 1.0, 1.3 + i * 1.0)); y = H * 0.30 + i * 160
        if kl > 0 and i < len(L): text_fit(d, (W * 0.25, y), L[i].upper(), HEAD, int(60 * kl) + 1, W * 0.44, INK, anchor="mm")
        if kr > 0 and i < len(R): text_fit(d, (W * 0.75, y), R[i].upper(), HEAD, int(60 * kr) + 1, W * 0.44, INK, anchor="mm")
    text_fit(d, (W * 0.25, H * 0.12), str(top.get("text") or "").upper(), HEAD, 48, W * 0.44, RED, anchor="mm"); text_fit(d, (W * 0.75, H * 0.12), str(bottom.get("text") or "").upper(), HEAD, 48, W * 0.44, BLUE, anchor="mm")
    if t > 4.0 and text: text_fit(d, (W / 2, H * 0.88), str(text).upper(), HEAD, 50, W - 2 * MX, GOLD, anchor="mm")
    return im

def _i_infopanel_strany(t, T, rows=(), accent="", title="", kick="", **_):
    """--accent код флага (UA RU US EU DE FR PL UK TR CN), --row «ПОКАЗАТЕЛЬ|значение» 2–4"""
    rr = _rows(rows, 4) or [["ПОКАЗАТЕЛЬ", "—"]]; im, d = _canvas(title); x0 = W * 0.18; k = ease_out_expo(seg(t, 0.2, 0.7)); fl = _flag(str(accent or "EU"), 300, 180).resize((int(300 * k) + 1, 180)); im.alpha_composite(fl, (int(x0), int(H * 0.22))); d = ImageDraw.Draw(im)
    for i, r in enumerate(rr):
        kk = ease_out_expo(seg(t, 1.0 + i * 0.7, 1.5 + i * 0.7))
        if kk <= 0: continue
        y = H * 0.46 + i * 120; text_fit(d, (x0, y), r[0].upper(), HEAD, 36, W * 0.6, GREY); text_fit(d, (x0, y + 40), (r[1] if len(r) > 1 else "").upper(), HEAD, int(70 * kk) + 1, W * 0.6, INK)
    if t > 3.6: _kicker(d, kick)
    return im

def _i_timer_efira(t, T, value="", text="", title="", **_):
    """--value стартовые секунды (число), --text подпись под таймером"""
    im, d = _canvas(title); secs = int(_num(value, 0) + t * 60); hh, mm, ss = secs // 3600, (secs % 3600) // 60, secs % 60; d.text((W / 2, H * 0.46), "%02d:%02d:%02d" % (hh, mm, ss), font=_font(HEAD, 300), fill=INK, anchor="mm"); text_fit(d, (W / 2, H * 0.66), str(text or "").upper(), HEAD, 60, W - 2 * MX, RED, anchor="mm")
    if int(t * 2) % 2 == 0: d.ellipse([W / 2 - 440, H * 0.44 - 14, W / 2 - 412, H * 0.44 + 14], fill=RED)
    return im

# ═══════════════ К · СЛОВО И ТЕКСТ ═══════════════
def _k_marker_slovo(t, T, text="", accent="", fix="", title="", **_):
    """--text фраза, --accent слово из неё под маркер, --fix подпись-вывод"""
    im, d = _canvas(title); words = str(text or "").upper().split(); size = 96; f = _font(HEAD, size)
    while size > 30 and sum(d.textlength(w, font=f) for w in words) + 40 * (len(words) - 1) > W - 2 * MX: size -= 4; f = _font(HEAD, size)
    x = MX; y = H * 0.46; boxes = []
    for w in words: tw = d.textlength(w, font=f); boxes.append((x, tw)); x += tw + 40
    acc = str(accent or (words[-1] if words else "")).upper(); k = ease_io(seg(t, 1.2, 2.2))
    for w, (bx, bw) in zip(words, boxes):
        if k > 0 and w.strip("«».,!?") == acc.strip("«».,!?"): l = rgba(); dl = ImageDraw.Draw(l); [dl.line([(bx - 14, y + 20 + j * size * 0.3), (bx - 14 + (bw + 28) * k, y + 24 + j * size * 0.3)], fill=GOLD + (150,), width=int(size * 0.36)) for j in range(3)]; im = over(im, l); d = ImageDraw.Draw(im)
    for w, (bx, bw) in zip(words, boxes): d.text((bx, y), w, font=f, fill=INK)
    if t > 2.6 and fix: text_fit(d, (MX, H * 0.68), str(fix).upper(), HEAD, 50, W - 2 * MX, GOLD)
    return im

def _k_zacherknuto_zameneno(t, T, text="", fix="", title="", kick="", **_):
    """--text что зачеркнуть, --fix чем заменить"""
    im, d = _canvas(title); size = 120; f = _font(HEAD, size); w = str(text or "").upper()
    while size > 40 and d.textlength(w, font=f) > W - 2 * MX: size -= 6; f = _font(HEAD, size)
    tw = d.textlength(w, font=f); x = W / 2 - tw / 2; y = H * 0.50; d.text((x, y), w, font=f, fill=GREY, anchor="lm"); k = ease_io(seg(t, 1.0, 1.8))
    if k > 0: d.line([(x - 10, y + 6), (x - 10 + (tw + 20) * k, y - 6)], fill=RED, width=14)
    k2 = ease_io(seg(t, 2.0, 3.6)); w2 = str(fix or "").upper(); n = int(len(w2) * k2)
    if n: text_fit(d, (W / 2, H * 0.30), w2[:n], HEAD, 96, W - 2 * MX, TEAL, anchor="mm")
    if t > 4.0: _kicker(d, kick)
    return im

def _k_slovar_karta(t, T, text="", role="", rows=(), title="", **_):
    """--text термин, --role пометка (часть речи/где звучит), --row «ПО-ДИПЛОМАТИЧЕСКИ|значение», «ПО-ЧЕЛОВЕЧЕСКИ|значение»"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.0, 0.6)); plate(d, [MX + 100, H * 0.16 + (1 - k) * 60, W - MX - 100, H * 0.84 + (1 - k) * 60], (24, 26, 31, 255), 20); x0, y0 = MX + 160, H * 0.16 + (1 - k) * 60 + 60
    text_fit(d, (x0, y0), str(text or "").upper(), HEAD, 110, W - 2 * MX - 320, INK); text_fit(d, (x0, y0 + 130), str(role or ""), BODY, 34, W - 2 * MX - 320, GREY)
    for i, r in enumerate(_rows(rows, 2)):
        kk = ease_io(seg(t, 1.2 + i * 1.2, 2.2 + i * 1.2))
        if kk <= 0: continue
        y = y0 + 220 + i * 190; val = r[1] if len(r) > 1 else ""; text_fit(d, (x0, y), "%d. %s" % (i + 1, r[0].upper()), HEAD, 36, W - 2 * MX - 320, GREY if i == 0 else TEAL); text_fit(d, (x0, y + 50), val[:int(len(val) * kk)], BODY, 44, W - 2 * MX - 320, INK)
    return im

def _k_chat_perevod(t, T, rows=(), title="", **_):
    """--row «L|реплика» / «R|перевод» 2–5 по порядку"""
    msgs = [(r[0].upper(), r[1] if len(r) > 1 else "") for r in _rows(rows, 5)]; im, d = _canvas(title); f = _font(BODY, 40); y = H * 0.22; step = (T - 1.4) / max(len(msgs), 1)
    for i, (side, txt) in enumerate(msgs):
        t0 = 0.2 + i * step; k = ease_out_expo(seg(t, t0, t0 + 0.4))
        if k <= 0: break
        typing = t < t0 + min(0.9, step * 0.6); left = side in ("L", "Л"); tw = min(d.textlength(txt, font=f) + 60, W * 0.6); x0 = MX if left else W - MX - tw; plate(d, [x0, y, x0 + tw, y + 90], (36, 38, 44, 255) if left else (20, 70, 70, 255), 24)
        if typing:
            for j in range(3): d.ellipse([x0 + 40 + j * 30, y + 40 - 6 + 6 * math.sin(t * 8 + j), x0 + 56 + j * 30, y + 56 - 6 + 6 * math.sin(t * 8 + j)], fill=INK)
        else: text_fit(d, (x0 + 30, y + 45), txt, BODY, 40, tw - 50, INK, anchor="lm")
        y += 130
    return im

def _k_slovo_vzryv(t, T, text="", fix="", kick="", title="", **_):
    """--text слово 1 (разлетается), --fix слово 2 (собирается), --kick подпись"""
    im, d = _canvas(title); a, b = str(text or "").upper(), str(fix or "").upper(); k = seg(t, 1.2, 2.4); k2 = seg(t, 2.4, 3.6); size = 220; f = _font(HEAD, size)
    while size > 60 and d.textlength(max(a, b, key=len), font=f) > W - 2 * MX - 100: size -= 10; f = _font(HEAD, size)
    rnd = random.Random(1); word, col, kk = (a, INK, ease_io(k)) if k2 <= 0 else (b, RED, 1 - ease_io(k2)); tw = sum(d.textlength(ch, font=f) for ch in word); x = W / 2 - tw / 2
    for ch in word: dx, dy = rnd.uniform(-600, 600) * kk, rnd.uniform(-300, 300) * kk; d.text((clamp(x + dx, MX, W - MX - size * 0.7), clamp(H / 2 + dy, MY + size * 0.6, H - MY - size * 0.6)), ch, font=f, fill=col, anchor="lm"); x += d.textlength(ch, font=f)
    if t > 3.8: _kicker(d, kick, fill=GREY)
    return im

def _k_podcherk_begushchiy(t, T, rows=(), title="", **_):
    """--row «строка» 2–4 (последняя подчёркивается красным)"""
    lines = [r[0].upper() for r in _rows(rows, 4)] or [str(title or "").upper()]; im, d = _canvas(title); f = _font(HEAD, 70); tot = sum(d.textlength(l, font=f) for l in lines) or 1; run = tot * ease_io(seg(t, 0.4, T - 0.6)); acc = 0
    for i, l in enumerate(lines):
        y = H * 0.32 + i * 130; text_fit(d, (MX, y), l, HEAD, 70, W - 2 * MX, INK); tw = max(d.textlength(l, font=f), 1.0); part = clamp((run - acc) / tw); acc += tw
        if part > 0: d.line([(MX, y + 84), (MX + min(tw, W - 2 * MX) * part, y + 84)], fill=RED if i == len(lines) - 1 else GOLD, width=10)
    return im

def _k_kavychki_krupno(t, T, text="", author="", title="", **_):
    """--text цитата, --author подпись"""
    im, d = _canvas(title); k = ease_out_expo(seg(t, 0.2, 0.7)); fq = _font(HEAD, int(520 * k) + 1); d.text((MX + 40, H * 0.10), "«", font=fq, fill=(50, 52, 60)); d.text((W - MX - 40, H * 0.30), "»", font=fq, fill=(50, 52, 60), anchor="ra")
    txt = str(text or "").upper(); n = int(len(txt) * ease_io(seg(t, 0.8, 3.2))); f = _font(HEAD, 90); lines = _wrap_lines(d, txt[:n], f, W - 2 * MX - 240, 3)
    for i, l in enumerate(lines): d.text((W / 2, H * 0.46 + (i - (len(lines) - 1) / 2) * 100), l, font=f, fill=INK, anchor="mm")
    if n >= len(txt) and author: text_fit(d, (W / 2, H * 0.80), str(author).upper(), HEAD, 40, W - 2 * MX, GREY, anchor="mm")
    return im

def _k_schetchik_slov(t, T, value="", text="", source="", title="", **_):
    """--value сколько раз, --text слово (в кавычках), --source подпись (за что)"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.3, 3.8)); n = int(_num(value, 0) * k); d.text((W * 0.30, H * 0.52), "%d" % n, font=_font(HEAD, 400), fill=INK, anchor="mm"); text_fit(d, (W * 0.66, H * 0.42), "«%s»" % str(text or "").upper().strip("«»"), HEAD, 140, W * 0.3, GOLD); text_fit(d, (W * 0.66, H * 0.60), str(source or "").upper(), HEAD, 44, W * 0.3, GREY)
    return im

def _k_kontrast_shrift(t, T, text="", fix="", kick="", title="", **_):
    """--text официальная фраза (курсив), --fix перевод крупно, --kick подпись"""
    im, d = _canvas(title); k = ease_out(seg(t, 0.2, 0.8)); text_fit(d, (W / 2, H * 0.32), "«%s»" % str(text or "").strip("«»"), "PTSerif-Italic.ttf", int(54 * k) + 1, W - 2 * MX, GREY, anchor="mm"); d.line([(W * 0.4, H * 0.44), (W * 0.6, H * 0.44)], fill=TEAL, width=6); k2 = ease_out_expo(seg(t, 1.4, 1.9))
    if k2 > 0: text_fit(d, (W / 2, H * 0.60), str(fix or "").upper(), HEAD, int(150 * k2) + 1, W - 2 * MX, INK, anchor="mm")
    if t > 2.8 and kick: text_fit(d, (W / 2, H * 0.84), str(kick).upper(), HEAD, 40, W - 2 * MX, TEAL, anchor="mm")
    return im

def _k_lupa_po_tekstu(t, T, rows=(), value="", kick="", title="", **_):
    """--row «строка» 3–6 мелким, --value номер строки под лупой (1..n), --kick вывод"""
    lines = [r[0] for r in _rows(rows, 6)] or ["строка"]; im, d = _canvas(title); f = _font(BODY, 34)
    for i, l in enumerate(lines): text_fit(d, (MX + 60, H * 0.26 + i * 70), l, BODY, 34, W - 2 * MX - 120, GREY)
    li = int(clamp(_num(value, 1), 1, len(lines))) - 1; k = ease_io(seg(t, 0.6, 3.2)); y = H * 0.26 + li * 70 + 17; x = MX + 60 + (W * 0.55) * k; R = 150
    src = im.crop((int(x - R / 2), int(y - R / 2), int(x + R / 2), int(y + R / 2))).resize((2 * R, 2 * R)); mask = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(mask).ellipse([0, 0, 2 * R, 2 * R], fill=255); im.paste(src, (int(x - R), int(y - R)), mask); d = ImageDraw.Draw(im); d.ellipse([x - R, y - R, x + R, y + R], outline=GOLD, width=10); d.line([(x + R * 0.7, y + R * 0.7), (x + R * 1.4, y + R * 1.4)], fill=GOLD, width=18)
    if t > 3.4: _kicker(d, kick, fill=GOLD)
    return im

# ═══════════════ регистрация ═══════════════
_FAM = {"a": ["front_sdvig", "radius_ohvata", "marshrut_evakuacii", "dolya_strany", "dve_strany_cifry", "tri_stolicy", "udar_i_obekt", "spornaya_granica", "flagi_na_stolicah", "strelka_nastupleniya"],
        "b": ["tri_stolbika", "kolco_doli", "schetchik_deneg", "termometr", "bylo_stalo", "lestnica_etapov", "obratny_otschet", "stopka_kupyur", "masshtab_kletki", "sto_chelovek"],
        "c": ["punkt_dogovora", "mashinka", "gazeta_shapka", "nota_podpis", "shtamp_sekretno", "messendzher_post", "obeshchali_sdelali", "protokol_golosovaniya", "kalendar_dedlayn", "citata_na_blanke"],
        "d": ["siluet_rol_svyazi", "dva_siluet_stol", "organigramma", "rokirovka", "tribuna_pustoy_zal", "golos_iz_trubki", "pustoy_stul", "beydzh", "kreslo_tablichka", "gruppa_podsvetka"],
        "e": ["vopros_tri_podzagolovka", "pesochnye_chasy", "tri_zuma", "dva_slova_razlom", "pustaya_ramka", "tri_fakta_kaskad", "otschet_do_sobytiya", "zagolovok_izdaniya", "karta_fon_vopros", "siluety_i_vopros"],
        "g": ["kupol_pvo", "traektoriya_rakety", "roy_dronov", "zona_bezopasnosti", "okop_liniya", "korabl_siluet", "aerodrom_tochki", "poteri_shkala", "brigada_sostav", "front_glubina"],
        "h": ["kurs_valyut", "barrel_cena", "truba_gaz", "zamok_sankcii", "torty_byudzhet", "vesy_import_eksport", "monety_padayut", "birzha_svechi", "schet_na_oplatu", "dolg_schetchik"],
        "i": ["srochno_plashka", "svodka_dnya", "chasy_mirovye", "pogoda_fronta", "tablo_vyletov", "bars_citat", "schetchik_prosmotrov", "dva_ekrana", "infopanel_strany", "timer_efira"],
        "k": ["marker_slovo", "zacherknuto_zameneno", "slovar_karta", "chat_perevod", "slovo_vzryv", "podcherk_begushchiy", "kavychki_krupno", "schetchik_slov", "kontrast_shrift", "lupa_po_tekstu"]}
VIDY = []
for _p, _names in _FAM.items():
    for _n in _names:
        globals()[_n] = _wrap(globals()["_%s_%s" % (_p, _n)]); VIDY.append(_n)
VIDY = tuple(VIDY)
