#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НОВЫЕ ВИДЫ КАРТОЧЕК 26.12.2026 — приняты автором по витрине прототипов («все отличные, забираем»).
Восемь видов, чистый PIL, интерфейс рисовалки облака: fn(out=None, *, ..., watermark="", seconds=6.0, t=None, sfx=None, palitra="")
— при t возвращает кадр момента t, при out=путь сохраняет постер.
  karta_rasstoyanie  две точки на карте, растущая линия и счётчик километров   (--tochki «ИМЯ=широта,долгота» ×2..5, --title, --kick)
  odna_doroga        мосты гаснут по одному, остаётся одна подсвеченная дорога (--title, --kick, --text подпись дороги)
  granica_es         участки границы ЕС—Россия загораются по очереди, страна-вопрос пунктиром (--oblasti страны ЕС, --accent страна-вопрос, --title, --kick)
  dolya              число из текста считается под голос, полоса заполняется   (--value «8 %», --title, --kick, --text подпись справа)
  dve_mery           две шкалы с разной скоростью                                (--row «ПОДПИСЬ|ЕДИНИЦА|скорость 0..1» ×2, --title, --kick, --text финальное слово)
  protiv             заявление против факта: вторая плашка перечёркивает первую (--top-text/--top-source, --bottom-text/--bottom-source, --title, --kick)
  publikaciya        наш рендер поста без чужих клейм                             (--author, --role «@handle · роль», --text, --source дата, --title)
  kto_podpishet      документ с пустой строкой подписи и два силуэта «?»          (--title, --kick, --text название документа)
Правила автора зашиты: текст в полях 5 %, ничего поверх другого текста, движение с первого кадра."""
import json, math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
try:
    import bezopasny_tekst as _bt; _bt.vklyuchit()   # 27.12 общая защита текста (ширина + полоса субтитров)
except Exception:
    pass

W, H = 1920, 1080
MX, MY = int(W * 0.05), int(H * 0.05)
HERE = os.path.dirname(os.path.abspath(__file__))
BG = (14, 15, 18); INK = (236, 236, 232); GREY = (120, 122, 128); RED = (204, 34, 30); GOLD = (232, 180, 40); BLUE = (62, 96, 150); TEAL = (36, 178, 170)

def _font(name, size):
    for d in (os.path.join(HERE, "fonts"), "/usr/share/fonts/truetype/dejavu", os.path.join(HERE, "..", "..", "dvizhok", "fonts")):
        p = os.path.join(d, name)
        if os.path.exists(p): return ImageFont.truetype(p, max(8, int(size)))
    return ImageFont.load_default()
HEAD, BODY, BODYB = "Oswald-Bold.ttf", "PTSerif-Regular.ttf", "RobotoCondensed-Bold.ttf"   # только шрифты из fullcycle/fonts — они едут на раннер

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def seg(t, a, b): return clamp((t - a) / max(b - a, 1e-6))
def ease_out(x): return 1 - (1 - x) ** 3
def ease_out_expo(x): return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)
def ease_io(x): return x * x * (3 - 2 * x)
def rgba(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))
def over(a, b): return Image.alpha_composite(a, b)

def text_fit(d, xy, text, fname, size, max_w, fill, anchor="la", min_size=24):
    f = _font(fname, size)
    while size > min_size and d.textlength(text, font=f) > max_w:
        size -= 2; f = _font(fname, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor); return f

def plate(d, box, fill=(0, 0, 0, 160), r=10): d.rounded_rectangle(box, radius=r, fill=fill)
def _title(d, text, size=64, fill=INK):
    if text: text_fit(d, (MX, MY), str(text).upper(), HEAD, size, W - 2 * MX, fill)
def _kicker(d, text, size=34, fill=INK):
    if text: text_fit(d, (MX, H - MY - 12), str(text).upper(), HEAD, size, W - 2 * MX, fill, anchor="ld")
def znak(d, watermark):
    if watermark: d.text((W - MX, MY), str(watermark).upper(), font=_font(HEAD, 26), fill=GREY, anchor="ra")

# ── геоданные (fullcycle/geo/countries.geojson, Natural Earth; ADMIN по-английски)
_GEO = None
def geo():
    global _GEO
    if _GEO is None:
        for p in (os.path.join(HERE, "geo", "countries.geojson"), os.path.join(HERE, "..", "..", "dvizhok", "geo", "ne50.geojson")):
            if os.path.exists(p): _GEO = json.load(open(p, encoding="utf-8")); break
        else: _GEO = {"features": []}
    return _GEO
def polys(admin):
    out = []
    for f in geo()["features"]:
        if f["properties"].get("ADMIN") != admin: continue
        g = f["geometry"]
        if g["type"] == "Polygon": out.append(g["coordinates"][0])
        elif g["type"] == "MultiPolygon": out += [p[0] for p in g["coordinates"]]
    return out
RU2EN = {"ФИНЛЯНДИЯ": "Finland", "ЭСТОНИЯ": "Estonia", "ЛАТВИЯ": "Latvia", "ЛИТВА": "Lithuania", "ПОЛЬША": "Poland", "УКРАИНА": "Ukraine",
         "РОССИЯ": "Russia", "БЕЛАРУСЬ": "Belarus", "БЕЛОРУССИЯ": "Belarus", "НОРВЕГИЯ": "Norway", "ШВЕЦИЯ": "Sweden", "ГЕРМАНИЯ": "Germany",
         "РУМЫНИЯ": "Romania", "МОЛДОВА": "Moldova", "МОЛДАВИЯ": "Moldova", "ВЕНГРИЯ": "Hungary", "СЛОВАКИЯ": "Slovakia", "ТУРЦИЯ": "Turkey",
         "ГРУЗИЯ": "Georgia", "КАЗАХСТАН": "Kazakhstan", "КИТАЙ": "China", "США": "United States of America", "ФРАНЦИЯ": "France", "ИТАЛИЯ": "Italy"}
EN_RU = {v: k for k, v in RU2EN.items()}
def en(name): return RU2EN.get(str(name).strip().upper().replace("Ё", "Е"), str(name))

class Okno:
    def __init__(self, lon0, lon1, lat0, lat1):
        k = math.cos(math.radians((lat0 + lat1) / 2)); self.k = k
        self.s = min(W / ((lon1 - lon0) * k), H / (lat1 - lat0)); self.cx, self.cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
        self.lon0, self.lon1, self.lat0, self.lat1 = lon0, lon1, lat0, lat1
    def xy(self, lon, lat): return (W / 2 + (lon - self.cx) * self.k * self.s, H / 2 - (lat - self.cy) * self.s)
def draw_country(layer, ok, admin, fill, outline=None, width=1):
    d = ImageDraw.Draw(layer)
    for ring in polys(admin):
        pts = [ok.xy(x, y) for x, y in ring]
        if len(pts) > 2: d.polygon(pts, fill=fill, outline=outline, width=width) if outline else d.polygon(pts, fill=fill)
def shared_border(a, b, ok, d_deg=0.12):
    bpts = [(x, y) for ring in polys(b) for x, y in ring if ok.lon0 - 1 <= x <= ok.lon1 + 1 and ok.lat0 - 1 <= y <= ok.lat1 + 1]
    bpts = bpts[::max(1, len(bpts) // 4000)]; cells = {}
    for x, y in bpts: cells.setdefault((int(x / d_deg), int(y / d_deg)), []).append((x, y))
    def near(x, y):
        cx, cy = int(x / d_deg), int(y / d_deg)
        return any((bx - x) ** 2 + (by - y) ** 2 <= d_deg * d_deg for i in (-1, 0, 1) for j in (-1, 0, 1) for bx, by in cells.get((cx + i, cy + j), ()))
    chains = []
    for ring in polys(a):
        cur = []
        for x, y in ring:
            if near(x, y): cur.append(ok.xy(x, y))
            else:
                if len(cur) > 2: chains.append(cur)
                cur = []
        if len(cur) > 2: chains.append(cur)
    return chains
def glow_line(layer, pts, color, width=8, k=1.0):
    if len(pts) < 2: return
    n = max(2, int(len(pts) * clamp(k))); p = pts[:n]
    g = rgba(); ImageDraw.Draw(g).line(p, fill=color + (120,), width=width * 3, joint="curve"); layer.alpha_composite(g.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(layer).line(p, fill=color + (255,), width=width, joint="curve")

def _tochki(tochki):
    """«ИМЯ=широта,долгота» → [(имя, lon, lat)] (порядок как у map_dist: широта, долгота)."""
    out = []
    for raw in tochki or ():
        nm, _, rest = str(raw).partition("="); parts = [x.strip() for x in rest.split(",") if x.strip()]
        try: la, lo = float(parts[0]), float(parts[1]); out.append((nm.strip(), lo, la))
        except Exception: continue
    return out
def _hav(lo1, la1, lo2, la2):
    R = 6371.0; p1, p2 = math.radians(la1), math.radians(la2); dp, dl = p2 - p1, math.radians(lo2 - lo1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2; return 2 * R * math.asin(math.sqrt(a))

def _wrap(fn):
    def view(out=None, *, seconds=6.0, t=None, watermark="", sfx=None, palitra="", **kw):
        T = float(seconds or 6.0); tt = min(T * 0.6, 3.4) if t is None else float(t)
        im = fn(tt, T, **kw); d = ImageDraw.Draw(im); znak(d, watermark); im = im.convert("RGB")
        if out: im.save(out, quality=92); return out
        return im
    view.__name__ = fn.__name__; view.__doc__ = fn.__doc__; return view

# ── 1. расстояние на карте
def _karta_rasstoyanie(t, T, tochki=(), title="", kick="", **_):
    pts = _tochki(tochki)
    if len(pts) < 2: pts = [("ДРУЖКОВКА", 37.53, 48.62), ("КРАМАТОРСК", 37.58, 48.72)]
    lons = [p[1] for p in pts]; lats = [p[2] for p in pts]; pad = max(0.25, (max(lons) - min(lons)) * 0.9, (max(lats) - min(lats)) * 1.2)
    ok = Okno(min(lons) - pad * 1.3, max(lons) + pad * 1.3, min(lats) - pad * 0.8, max(lats) + pad * 0.8)
    im = Image.new("RGBA", (W, H), BG + (255,)); lay = rgba()
    for adm in ("Ukraine", "Russia", "Belarus", "Poland", "Moldova", "Romania"): draw_country(lay, ok, adm, (30, 32, 38, 255), (46, 48, 56, 255), 1)
    im = over(im, lay); d = ImageDraw.Draw(im)
    for gx in range(MX, W - MX, 120): d.line([(gx, MY), (gx, H - MY)], fill=(24, 26, 31))
    for gy in range(MY, H - MY, 120): d.line([(MX, gy), (W - MX, gy)], fill=(24, 26, 31))
    for i, (nm, lo, la) in enumerate(pts):
        t0 = 0.3 + i * 0.35; kk = ease_out(seg(t, t0, t0 + 0.4)); x, y = ok.xy(lo, la)
        if kk <= 0: continue
        col = RED if i == 0 else (INK if i == 1 else GREY); r = 10 * kk; d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        f = _font(HEAD, 34 * kk + 1); side = "l" if i % 2 else "r"
        if side == "l": d.text((x - 18, y - 20), nm.upper(), font=f, fill=col, anchor="ra")
        else: d.text((x + 18, y - 20), nm.upper(), font=f, fill=col)
    x, y = ok.xy(pts[0][1], pts[0][2]); x2, y2 = ok.xy(pts[1][1], pts[1][2])
    if t > 1.0:
        for i in range(3):
            ph = ((t - 1.0) / 1.4 + i / 3) % 1.0; r = 18 + 70 * ph; a = int(200 * (1 - ph))
            ring = rgba(); ImageDraw.Draw(ring).ellipse([x - r, y - r, x + r, y + r], outline=RED + (a,), width=4); im = over(im, ring)
    kk = ease_io(seg(t, 1.8, 4.0)); km = _hav(pts[0][1], pts[0][2], pts[1][1], pts[1][2])
    if kk > 0:
        lay = rgba(); px, py = x + (x2 - x) * kk, y + (y2 - y) * kk; glow_line(lay, [(x, y), (px, py)], RED, 7); im = over(im, lay); d = ImageDraw.Draw(im)
        v = km * kk; label = (("%.1f" % v).replace(".", ",") if km < 20 else "%d" % round(v)) + " КМ"
        f = _font(HEAD, 96); tw = d.textlength(label, font=f); bx = clamp(px + 40, MX, W - MX - tw - 40); by = clamp(py - 130, MY + 90, H - MY - 150)
        plate(d, [bx - 20, by, bx + tw + 20, by + 110]); d.text((bx, by + 5), label, font=f, fill=INK)
    d = ImageDraw.Draw(im); _title(d, title or "%s — %s" % (pts[0][0], pts[1][0]))
    if t > 4.2: _kicker(d, kick)
    return im

# ── 2. одна дорога
def _odna_doroga(t, T, title="", kick="", text="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im)
    river = [(W * 0.56, -20), (W * 0.52, H * 0.25), (W * 0.47, H * 0.5), (W * 0.50, H * 0.75), (W * 0.45, H + 20)]
    d.line(river, fill=(40, 70, 100), width=150, joint="curve"); rnd = random.Random(7)
    for x0, x1 in ((MX, W * 0.40), (W * 0.60, W - MX)):
        for _ in range(140):
            x = rnd.uniform(x0, x1 - 60); y = rnd.uniform(MY + 60, H - MY - 60); d.rectangle([x, y, x + rnd.uniform(18, 50), y + rnd.uniform(14, 40)], fill=(44, 46, 52))
    for y, t0 in ((H * 0.28, 1.4), (H * 0.52, 2.3), (H * 0.76, 3.2)):
        xa, xb = W * 0.42, W * 0.60; d.rectangle([xa, y - 9, xb, y + 9], fill=INK if t < t0 else (90, 40, 40))
        kk = ease_out_expo(seg(t, t0, t0 + 0.35))
        if kk > 0:
            cx, s = (xa + xb) / 2, 46 * kk; d.line([(cx - s, y - s), (cx + s, y + s)], fill=RED, width=12); d.line([(cx - s, y + s), (cx + s, y - s)], fill=RED, width=12)
    road = [(W * 0.36, H * 0.86), (W * 0.26, H * 0.62), (W * 0.18, H * 0.40), (W * 0.10, H * 0.14)]
    d.line(road, fill=(70, 72, 78), width=14, joint="curve"); kk = ease_io(seg(t, 3.8, 5.0))
    if kk > 0:
        lay = rgba(); glow_line(lay, road, GOLD, 12, kk); im = over(im, lay); d = ImageDraw.Draw(im)
        for j in range(6):
            ph = ((t * 0.35) + j / 6) % 1.0
            if ph < kk:
                n = ph * (len(road) - 1); i0 = int(n); fr = n - i0; i1 = min(i0 + 1, len(road) - 1)
                x = road[i0][0] + (road[i1][0] - road[i0][0]) * fr; y = road[i0][1] + (road[i1][1] - road[i0][1]) * fr; d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=INK)
        text_fit(d, (W * 0.11 + 30, H * 0.14 - 10), (text or "ЕДИНСТВЕННЫЙ ВЫЕЗД").upper(), HEAD, 44, W * 0.5, GOLD)
    _title(d, title)
    if t > 3.4: _kicker(d, kick)
    return im

# ── 3. граница ЕС — Россия уже есть
_B = {}
def _granica_es(t, T, oblasti=(), accent="", title="", kick="", **_):
    ok = Okno(17.5, 42.5, 43.5, 70.5)
    strany = [en(x) for x in (oblasti or ("Финляндия", "Эстония", "Латвия", "Литва", "Польша"))]; vopros = en(accent or "Украина")
    key = tuple(strany) + (vopros,)
    if key not in _B:
        _B[key] = ({a: shared_border(a, "Russia", ok) for a in strany}, [[ok.xy(x, y) for x, y in ring] for ring in polys(vopros)])
    borders, voutline = _B[key]
    im = Image.new("RGBA", (W, H), BG + (255,)); lay = rgba()
    for a in ("Finland", "Sweden", "Estonia", "Latvia", "Lithuania", "Poland", "Germany", "Denmark", "Czechia", "Slovakia", "Hungary", "Romania", "Bulgaria", "Austria", "Croatia", "Slovenia", "Greece", "Italy", "Netherlands", "Belgium", "France"):
        draw_country(lay, ok, a, (38, 52, 78, 255), (60, 80, 115, 255), 1)
    for a in ("Norway", "Belarus", "Moldova", "Serbia", "Bosnia and Herzegovina", "Turkey", "United Kingdom", "Georgia", "Kazakhstan"): draw_country(lay, ok, a, (30, 32, 38, 255), (46, 48, 54, 255), 1)
    draw_country(lay, ok, vopros, (34, 36, 42, 255), (70, 72, 80, 255), 1)
    kk = seg(t, 0.2, 0.9); draw_country(lay, ok, "Russia", (int(60 + 40 * kk), 28, 28, 255), (120, 40, 40, 255), 1); im = over(im, lay)
    lay = rgba(); labels = []
    for i, a in enumerate(strany):
        t0 = 1.2 + i * 0.55; k2 = ease_io(seg(t, t0, t0 + 0.6))
        if k2 <= 0: continue
        for ch in borders[a]: glow_line(lay, ch, GOLD, 7, k2)
        if borders[a]: labels.append((EN_RU.get(a, a), ) + borders[a][0][0])
    im = over(im, lay); d = ImageDraw.Draw(im); f = _font(HEAD, 30); used = []
    for lab, x, y in labels:
        tx = clamp(x + 24, MX, W - MX - d.textlength(lab, font=f)); ty = clamp(y - 18, MY + 90, H - MY - 90)
        while any(abs(ty - u) < 36 for u in used): ty += 38
        used.append(ty); plate(d, [tx - 8, ty - 4, tx + d.textlength(lab, font=f) + 8, ty + 34], (0, 0, 0, 170), 6); d.text((tx, ty), lab, font=f, fill=GOLD)
    k3 = seg(t, 1.2 + len(strany) * 0.55 + 0.4, 1.2 + len(strany) * 0.55 + 1.2)
    if k3 > 0:
        lay = rgba(); dl = ImageDraw.Draw(lay)
        for ring in voutline:
            n = max(2, int(len(ring) * k3)); pts = ring[:n]
            for i in range(0, len(pts) - 1, 2): dl.line([pts[i], pts[i + 1]], fill=RED + (255,), width=5)
        im = over(im, lay); d = ImageDraw.Draw(im)
        if voutline:
            ring = max(voutline, key=len); cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
            d.text((cx, cy), "?", font=_font(HEAD, 120), fill=RED, anchor="mm")
    d = ImageDraw.Draw(im); _title(d, title)
    if t > T - 1.6: _kicker(d, kick)
    return im

# ── 4. доля на полосе
def _dolya(t, T, value="", title="", kick="", text="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title)
    import re
    m = re.search(r"\d+(?:[.,]\d+)?", str(value or "0")); target = float(m.group(0).replace(",", ".")) if m else 0.0
    unit = re.sub(r"[\d\s.,]", "", str(value or "")) or "%"; pct = unit.strip() == "%"
    scale = 100.0 if pct else max(target, 1.0) * 1.25
    kk = ease_out(seg(t, 0.6, 3.2)); val = target * kk
    x0, x1, y0, y1 = MX, W - MX, H * 0.46, H * 0.60; d.rectangle([x0, y0, x1, y1], fill=(36, 38, 44))
    if pct:
        for i in range(0, 101, 10):
            x = x0 + (x1 - x0) * i / 100; d.line([(x, y1 + 6), (x, y1 + 26)], fill=GREY, width=3); d.text((x, y1 + 36), "%d" % i, font=_font(HEAD, 26), fill=GREY, anchor="mt")
    xf = x0 + (x1 - x0) * clamp(val / scale); d.rectangle([x0, y0, xf, y1], fill=RED)
    lay = rgba(); ImageDraw.Draw(lay).rectangle([xf - 6, y0 - 10, xf + 6, y1 + 10], fill=INK + (255,)); im = over(im, lay.filter(ImageFilter.GaussianBlur(2))); d = ImageDraw.Draw(im)
    big = (("%.1f" % val).replace(".", ",") if target < 100 and target != int(target) or (pct and target < 20) else "%d" % round(val)) + " " + unit
    text_fit(d, (MX, H * 0.42), big, HEAD, 220, W * 0.55, INK, anchor="ld")
    if text: text_fit(d, (W - MX, H * 0.42), str(text).upper(), HEAD, 40, W * 0.40, GREY, anchor="rd")
    if t > 3.4: _kicker(d, kick)
    return im

# ── 5. две меры времени
def _dve_mery(t, T, rows=(), title="", kick="", text="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title)
    rr = []
    for r in (rows or ("ПЕРЕГОВОРЫ|ГОДЫ|0.12", "ДОРОГА ИЗ ГОРОДА|ЧАСЫ|1.0"))[:2]:
        p = [x.strip() for x in str(r).split("|")] + ["", "1.0"]
        try: sp = float(p[2])
        except Exception: sp = 1.0
        rr.append((p[0], p[1], clamp(sp, 0.02, 1.0)))
    ys = (H * 0.40, H * 0.70); cols = (BLUE, RED)
    for (lab, unit, speed), y, col in zip(rr, ys, cols):
        f = _font(HEAD, 44); text_fit(d, (MX, y - 80), lab.upper(), HEAD, 44, W * 0.6, INK); d.text((W - MX, y - 80), unit.upper(), font=f, fill=col, anchor="ra")
        d.rectangle([MX, y - 8, W - MX, y + 8], fill=(40, 42, 48)); p = clamp(ease_io(seg(t, 0.5, 4.5)) * speed); x = MX + (W - 2 * MX) * p
        d.rectangle([MX, y - 8, x, y + 8], fill=col); d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=INK)
    if text and t > 4.6:
        kk = ease_out_expo(seg(t, 4.6, 5.0)); text_fit(d, (W - MX, ys[1] + 50), str(text).upper(), HEAD, int(96 * kk) + 1, W * 0.6, RED, anchor="ra")
    if t > 5.2: _kicker(d, kick)
    return im

# ── 6. заявление против факта
def _protiv(t, T, top=None, bottom=None, title="", kick="", **_):
    top = top or {}; bottom = bottom or {}
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title)
    k1 = ease_out_expo(seg(t, 0.3, 0.9)); pw = int(W * 0.58); x1 = -pw - 50 + (MX + pw + 50) * k1
    plate(d, [x1, H * 0.30, x1 + pw, H * 0.30 + 200], (40, 42, 48, 255), 14)
    text_fit(d, (x1 + 40, H * 0.30 + 30), str(top.get("text") or "").upper(), HEAD, 72, pw - 80, INK); text_fit(d, (x1 + 40, H * 0.30 + 130), str(top.get("source") or "").upper(), HEAD, 36, pw - 80, GREY)
    k2 = ease_out_expo(seg(t, 2.2, 2.7)); pw2 = int(W * 0.62); x2 = W + 100 - (W + 100 - (W - MX - pw2)) * k2
    if k2 > 0:
        plate(d, [x2, H * 0.58, x2 + pw2, H * 0.58 + 200], RED + (255,), 14)
        text_fit(d, (x2 + 40, H * 0.58 + 30), str(bottom.get("text") or "").upper(), HEAD, 72, pw2 - 80, INK); text_fit(d, (x2 + 40, H * 0.58 + 130), str(bottom.get("source") or "").upper(), HEAD, 36, pw2 - 80, INK)
    k3 = ease_io(seg(t, 3.0, 3.6))
    if k3 > 0: d.line([(MX + 30, H * 0.30 + 100), (MX + 30 + (pw - 60) * k3, H * 0.30 + 100)], fill=RED, width=16)
    if t > 4.2: _kicker(d, kick)
    return im

# ── 7. публикация без чужих клейм
def _publikaciya(t, T, author="", role="", text="", source="", title="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im)
    kk = ease_out(seg(t, 0.0, 0.6)); cw, ch = 1500, 760; cx, cy = W / 2, H / 2 + 20; s = 0.92 + 0.08 * kk
    box = [cx - cw * s / 2, cy - ch * s / 2, cx + cw * s / 2, cy + ch * s / 2]
    plate(d, box, (24, 26, 31, 255), 28); d.rounded_rectangle(box, radius=28, outline=(60, 64, 72), width=2)
    x0, y0 = box[0] + 48, box[1] + 44; ini = "".join(w[0] for w in str(author or "A").split()[:2]).upper()
    d.ellipse([x0, y0, x0 + 96, y0 + 96], fill=(70, 90, 130)); d.text((x0 + 48, y0 + 48), ini, font=_font(HEAD, 44), fill=INK, anchor="mm")
    fb = _font(BODYB, 40); d.text((x0 + 120, y0 + 6), str(author), font=fb, fill=INK); nw = d.textlength(str(author), font=fb)
    d.ellipse([x0 + 134 + nw, y0 + 14, x0 + 164 + nw, y0 + 44], fill=(29, 155, 240)); d.text((x0 + 120, y0 + 54), str(role), font=_font(BODY, 30), fill=GREY)
    # перенос текста по ширине карточки
    f = _font(BODY, 38); words = str(text).split(); lines = []; cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=f) > cw - 120 and cur: lines.append(cur); cur = w
        else: cur = trial
    if cur: lines.append(cur)
    lines = lines[:9]; total = sum(len(l) + 1 for l in lines); n = int(total * ease_io(seg(t, 0.5, T - 1.4))); y = y0 + 140; left = n
    for l in lines:
        take = l[:max(0, min(len(l), left))]; left -= len(l) + 1
        if take: d.text((x0, y), take, font=f, fill=INK)
        y += 52
    if left < 0 and int(t * 3) % 2 == 0 and lines:
        pass
    if source: d.text((x0, box[3] - 70), str(source), font=_font(BODY, 30), fill=GREY)
    _title(d, title)
    return im

# ── 8. кто подпишет
def _kto_podpishet(t, T, title="", kick="", text="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im)
    kk = ease_out(seg(t, 0.0, 0.7)); pw, ph = 760, 760; px, py = W / 2 - pw / 2, H * 0.16 + (1 - kk) * 60
    d.rectangle([px, py, px + pw, py + ph], fill=(228, 224, 212))
    text_fit(d, (px + pw / 2, py + 70), (text or "СОГЛАШЕНИЕ О МИРЕ").upper(), HEAD, 48, pw - 100, (40, 38, 36), anchor="mm"); rnd = random.Random(3)
    for i in range(11):
        y = py + 140 + i * 42; w = rnd.uniform(0.55, 0.9) * (pw - 120); vis = seg(t, 0.4 + i * 0.12, 0.6 + i * 0.12)
        if vis > 0: d.rectangle([px + 60, y, px + 60 + w * vis, y + 12], fill=(150, 146, 138))
    sy = py + ph - 120; d.text((px + 60, sy), "ПОДПИСЬ:", font=_font(HEAD, 40), fill=(40, 38, 36)); d.line([(px + 260, sy + 44), (px + pw - 60, sy + 44)], fill=(40, 38, 36), width=3)
    if int(t * 2) % 2 == 0 and t > 2.0: d.rectangle([px + 270, sy - 6, px + 276, sy + 40], fill=RED)
    for sx, t0 in ((W * 0.13, 2.6), (W * 0.87, 3.2)):
        k2 = ease_out(seg(t, t0, t0 + 0.5))
        if k2 <= 0: continue
        cy = H * 0.50; r = 80 * k2; d.ellipse([sx - r, cy - r - 120, sx + r, cy + r - 120], fill=(50, 52, 58))
        d.rounded_rectangle([sx - 170 * k2, cy - 20, sx + 170 * k2, cy + 260], radius=60, fill=(50, 52, 58)); d.text((sx, cy - 120), "?", font=_font(HEAD, int(110 * k2) + 1), fill=RED, anchor="mm")
    _title(d, title)
    if t > 4.2: _kicker(d, kick)
    return im

karta_rasstoyanie = _wrap(_karta_rasstoyanie); odna_doroga = _wrap(_odna_doroga); granica_es = _wrap(_granica_es); dolya = _wrap(_dolya)
dve_mery = _wrap(_dve_mery); protiv = _wrap(_protiv); publikaciya = _wrap(_publikaciya); kto_podpishet = _wrap(_kto_podpishet)
VIDY = ("karta_rasstoyanie", "odna_doroga", "granica_es", "dolya", "dve_mery", "protiv", "publikaciya", "kto_podpishet")

# ════════ ВТОРАЯ ПАРТИЯ 26.12.2026 (его слово «тоже годятся все, раскатывай на завтра») ════════
def _rows(rows, n=None):
    out = [[x.strip() for x in str(r).split("|")] for r in (rows or ())]
    return out[:n] if n else out

# 9. перевод термина — фраза политика → что это значит (фирменный приём канала)
def _perevod_termina(t, T, text="", author="", fix="", title="", kick="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title or "ПЕРЕВОД С ДИПЛОМАТИЧЕСКОГО")
    k1 = ease_out(seg(t, 0.2, 0.8))
    text_fit(d, (W / 2, H * 0.40 - (1 - k1) * 40), "«%s»" % str(text).upper().strip("«»\""), HEAD, 110, W - 2 * MX, INK, anchor="mm")
    if author: text_fit(d, (W / 2, H * 0.40 + 90), str(author).upper(), HEAD, 34, W - 2 * MX, GREY, anchor="mm")
    k2 = ease_io(seg(t, 1.6, 2.2)); yl = H * 0.54
    if k2 > 0: d.line([(W / 2 - 300 * k2, yl), (W / 2 + 300 * k2, yl)], fill=TEAL, width=6)
    k3 = ease_out_expo(seg(t, 2.3, 2.9))
    if k3 > 0 and fix: text_fit(d, (W / 2, H * 0.68 + (1 - k3) * 40), str(fix).upper(), HEAD, 64, W - 2 * MX, TEAL, anchor="mm")
    if t > 4.2: _kicker(d, kick)
    return im

# 10. лента хроники — --row «МЕСЯЦ|подпись|позиция 0..1|!» (! = акцент)
def _hronika_lenta(t, T, rows=(), title="", kick="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title)
    ev = []
    for i, r in enumerate(_rows(rows, 8)):
        mes = r[0] if r else ""; lab = r[1] if len(r) > 1 else ""
        try: pos = float(r[2]) if len(r) > 2 and r[2] else None
        except Exception: pos = None
        ev.append((mes, lab, pos, len(r) > 3 and r[3].strip() in ("!", "акцент")))
    n = max(1, len(ev) - 1)
    for i, e in enumerate(ev):
        if e[2] is None: ev[i] = (e[0], e[1], i / n, e[3])
    y = H * 0.56; x0, x1 = MX + 120, W - MX - 120; shift = -ease_io(seg(t, 0.0, T)) * 44
    d.line([(MX, y), (W - MX, y)], fill=(60, 62, 70), width=6)
    for i in range(13):
        x = x0 + (x1 - x0) * i / 12 + shift; d.line([(x, y - 14), (x, y + 14)], fill=(90, 92, 100), width=3)
    for i, (mes, lab, pos, acc) in enumerate(ev):
        t0 = 0.6 + i * 0.9; kk = ease_out_expo(seg(t, t0, t0 + 0.4))
        if kk <= 0: continue
        x = x0 + (x1 - x0) * pos + shift; col = RED if acc else INK
        d.line([(x, y), (x, y - 120 * kk)], fill=col, width=5); d.ellipse([x - 14 * kk, y - 14 * kk, x + 14 * kk, y + 14 * kk], fill=col)
        d.text((x, y - 150), mes.upper(), font=_font(HEAD, 40), fill=col, anchor="mm")
        tf = _font(HEAD, 30); tw = d.textlength(lab, font=tf); tx = clamp(x - tw / 2, MX, W - MX - tw); d.text((tx, y + 40 + (i % 2) * 44), lab, font=tf, fill=GREY)
    if t > T - 1.8: _kicker(d, kick)
    return im

# 11. счётчик дней — --value дни, --text единица, --source месяц на календаре, --mark число на листке
def _schetchik_dney(t, T, value="", text="ДНЕЙ", source="", mark="", title="", kick="", **_):
    import re
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title)
    m = re.search(r"\d+", str(value or "0")); total = int(m.group(0)) if m else 0
    n = int(total * ease_out(seg(t, 0.3, 3.0)))
    d.text((W * 0.30, H * 0.52), "%d" % n, font=_font(HEAD, 420), fill=INK, anchor="mm")
    text_fit(d, (W * 0.30, H * 0.82), str(text or "ДНЕЙ").upper(), HEAD, 70, W * 0.5, RED, anchor="mm")
    px, py, pw, ph = W * 0.60, H * 0.22, 520, 600
    for i in range(3, -1, -1):
        off = i * 10; d.rounded_rectangle([px + off, py + off, px + pw + off, py + ph + off], radius=18, fill=(40 + i * 6, 42 + i * 6, 48 + i * 6))
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=18, fill=(230, 226, 214)); d.rectangle([px, py, px + pw, py + 110], fill=RED)
    text_fit(d, (px + pw / 2, py + 55), str(source or "").upper(), HEAD, 54, pw - 40, INK, anchor="mm")
    m2 = re.search(r"\d+", str(mark or "")); day = (int(m2.group(0)) if m2 else 1) + n if m2 else n
    d.text((px + pw / 2, py + 360), "%d" % day, font=_font(HEAD, 300), fill=(40, 38, 36), anchor="mm")
    k = (t * 3.5) % 1.0
    if n > 0 and n < total and k < 0.3:
        lay = rgba(); dl = ImageDraw.Draw(lay); yy = ph * (k / 0.3) * 0.5
        dl.rectangle([px, py + 110, px + pw, py + 110 + yy], fill=(230, 226, 214, int(255 * (1 - k / 0.3)))); im = over(im, lay); d = ImageDraw.Draw(im)
    if t > 3.4: _kicker(d, kick)
    return im

# 12. карта удара — --tochki «МЕСТО=широта,долгота» (первая — удар), --text подпись события
def _karta_udar(t, T, tochki=(), text="", title="", kick="", **_):
    pts = _tochki(tochki) or [("КИЕВ", 30.52, 50.45)]
    nm, lo, la = pts[0]; ok = Okno(lo - 1.8, lo + 1.8, la - 0.9, la + 0.9)
    im = Image.new("RGBA", (W, H), BG + (255,)); lay = rgba()
    for adm in ("Ukraine", "Russia", "Belarus", "Poland", "Moldova", "Romania", "Hungary", "Slovakia", "Germany", "France", "United States of America", "Israel", "Iran", "Syria", "Turkey"):
        draw_country(lay, ok, adm, (30, 32, 38, 255), (46, 48, 56, 255), 1)
    im = over(im, lay); x, y = ok.xy(lo, la)
    for i in range(4):
        ph = ((t - 0.6) / 1.6 + i / 4) % 1.0
        if t > 0.6:
            r = 20 + 260 * ph; a = int(220 * (1 - ph) ** 1.5); ring = rgba(); ImageDraw.Draw(ring).ellipse([x - r, y - r, x + r, y + r], outline=RED + (a,), width=6); im = over(im, ring)
    k = ease_out_expo(seg(t, 0.5, 0.8))
    if k > 0:
        fl = rgba(); ImageDraw.Draw(fl).ellipse([x - 60 * k, y - 60 * k, x + 60 * k, y + 60 * k], fill=(255, 240, 200, int(255 * (1 - seg(t, 0.8, 1.6))))); im = over(im, fl.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(im); d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=RED); d.text((x + 26, y - 24), nm.upper(), font=_font(HEAD, 44), fill=INK)
    for nm2, lo2, la2 in pts[1:4]:
        x2, y2 = ok.xy(lo2, la2); d.ellipse([x2 - 7, y2 - 7, x2 + 7, y2 + 7], fill=GREY); d.text((x2 + 16, y2 - 18), nm2.upper(), font=_font(HEAD, 28), fill=GREY)
    k2 = ease_out(seg(t, 1.4, 1.9))
    if k2 > 0 and text:
        f = _font(HEAD, 38); tw = d.textlength(str(text).upper(), font=f); bx = clamp(x + 26, MX, W - MX - tw - 40); by = clamp(y + 30, MY + 80, H - MY - 140)
        plate(d, [bx, by, bx + (tw + 36) * k2, by + 90])
        if k2 > 0.8: d.text((bx + 18, by + 22), str(text).upper(), font=f, fill=INK)
    _title(d, title)
    if t > 3.6: _kicker(d, kick)
    return im

# 13. цитата по словам — --text цитата, --author кто
def _tsitata_slova(t, T, text="", author="", title="", kick="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im)
    words = str(text).upper().split(); n = int(len(words) * ease_io(seg(t, 0.3, 3.0))); f = _font(HEAD, 84)
    lines, cur = [], []
    for w in words[:n]:
        trial = " ".join(cur + [w])
        if d.textlength(trial, font=f) > W - 2 * MX - 200: lines.append(" ".join(cur)); cur = [w]
        else: cur.append(w)
    if cur: lines.append(" ".join(cur))
    lines = lines[:5]
    d.rectangle([MX, H * 0.28, MX + 14, H * 0.28 + 100 * max(1, len(lines))], fill=RED)
    for i, l in enumerate(lines): d.text((MX + 60, H * 0.28 + i * 100), l, font=f, fill=INK)
    if n >= len(words) and author:
        k = ease_out(seg(t, 3.0, 3.5)); text_fit(d, (MX + 60, H * 0.28 + len(lines) * 100 + 30), str(author).upper(), HEAD, int(40 * k) + 1, W - 2 * MX - 60, GREY)
    _title(d, title)
    if t > 4.4: _kicker(d, kick)
    return im

# 14. весы — --row «СТОРОНА|пункт» (первая названная сторона — левая чаша)
def _vesy(t, T, rows=(), title="", kick="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title)
    sides = []; items = {}
    for r in _rows(rows, 10):
        if len(r) < 2: continue
        sd = r[0].upper()
        if sd not in sides: sides.append(sd)
        items.setdefault(sd, []).append(r[1])
    if not sides: sides = ["СТОРОНА 1", "СТОРОНА 2"]; items = {sides[0]: [], sides[1]: []}
    if len(sides) == 1: sides.append("—"); items[sides[1]] = []
    L, R = items.get(sides[0], [])[:4], items.get(sides[1], [])[:4]
    nl = min(len(L), int(ease_io(seg(t, 0.6, 3.0)) * len(L) + 0.999)) if L else 0; nr = min(len(R), int(ease_io(seg(t, 1.0, 3.4)) * len(R) + 0.999)) if R else 0
    tilt = (nl - nr) * 0.05; cx, cy = W / 2, H * 0.50; arm = 560
    d.rectangle([cx - 14, cy, cx + 14, H * 0.86], fill=(70, 72, 80)); d.polygon([(cx - 120, H * 0.86), (cx + 120, H * 0.86), (cx, H * 0.80)], fill=(70, 72, 80))
    ax, ay = cx - arm * math.cos(tilt), cy + arm * math.sin(tilt); bx, by = cx + arm * math.cos(tilt), cy - arm * math.sin(tilt)
    d.line([(ax, ay), (bx, by)], fill=INK, width=12)
    for (px, py, its, nn, col) in ((ax, ay, L, nl, BLUE), (bx, by, R, nr, RED)):
        d.line([(px, py), (px, py + 160)], fill=GREY, width=4); d.rounded_rectangle([px - 230, py + 160, px + 230, py + 200], radius=10, fill=(60, 62, 70))
        for i in range(nn):
            d.rounded_rectangle([px - 200, py + 150 - (i + 1) * 54, px + 200, py + 150 - i * 54 - 6], radius=8, fill=col)
            text_fit(d, (px, py + 150 - i * 54 - 30), its[i].upper(), HEAD, 32, 380, INK, anchor="mm")
    text_fit(d, (ax, H * 0.90), sides[0], HEAD, 40, 500, BLUE, anchor="mm"); text_fit(d, (bx, H * 0.90), sides[1], HEAD, 40, 500, RED, anchor="mm")
    if t > 4.2: _kicker(d, kick, fill=INK)
    return im

# 15. два числа — --row «ЧИСЛО|подпись» ровно две (первое красное)
def _dva_chisla(t, T, rows=(), title="", kick="", **_):
    import re
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title)
    rr = _rows(rows, 2)
    while len(rr) < 2: rr.append(["0", ""])
    vals = []
    for r in rr:
        m = re.search(r"\d+(?:[.,]\d+)?", r[0] if r else "0"); vals.append(float(m.group(0).replace(",", ".")) if m else 0.0)
    mx = max(vals + [1.0]); k = ease_out(seg(t, 0.4, 2.8))
    for i, (r, v) in enumerate(zip(rr, vals)):
        col = RED if i == 0 else GREY; x = W * 0.28 if i == 0 else W * 0.72; val = v * k
        lab = (("%.1f" % val).replace(".", ",") if v != int(v) else "%d" % round(val)); unit = re.sub(r"[\d\s.,]", "", r[0]).strip()
        text_fit(d, (x, H * 0.40), (lab + (" " + unit if unit else "")), HEAD, 300, W * 0.42, col, anchor="mm")
        hh = 220 * (val / mx); d.rectangle([x - 180, H * 0.78 - hh, x + 180, H * 0.78], fill=col)
        text_fit(d, (x, H * 0.835), (r[1] if len(r) > 1 else "").upper(), HEAD, 32, 600, INK, anchor="mm")
    d.line([(W / 2, H * 0.22), (W / 2, H * 0.80)], fill=(60, 62, 70), width=4)
    if t > 3.4: _kicker(d, kick)
    return im

# 16. маршрут столиц — --tochki «ГОРОД=широта,долгота» по порядку маршрута (2–6)
def _marshrut_stolic(t, T, tochki=(), title="", kick="", **_):
    pts = _tochki(tochki)
    if len(pts) < 2: pts = [("ВАШИНГТОН", -77.04, 38.9), ("БРЮССЕЛЬ", 4.35, 50.85), ("КИЕВ", 30.52, 50.45)]
    lons = [p[1] for p in pts]; lats = [p[2] for p in pts]; padx = max(6.0, (max(lons) - min(lons)) * 0.25); pady = max(4.0, (max(lats) - min(lats)) * 0.6)
    ok = Okno(min(lons) - padx, max(lons) + padx, min(lats) - pady, max(lats) + pady * 1.4)
    im = Image.new("RGBA", (W, H), BG + (255,)); lay = rgba()
    for f in geo()["features"]:
        a = f["properties"].get("ADMIN"); draw_country(lay, ok, a, (30, 32, 38, 255), (46, 48, 56, 255), 1)
    im = over(im, lay); d = ImageDraw.Draw(im); xy = [ok.xy(lo, la) for _, lo, la in pts]
    for i in range(len(xy) - 1):
        t0 = 0.6 + i * (max(0.8, (T - 2.0) / max(1, len(xy) - 1))); k = ease_io(seg(t, t0, t0 + 1.0))
        if k <= 0: continue
        (x0, y0), (x1, y1) = xy[i], xy[i + 1]; arc = []
        for j in range(0, int(60 * k) + 1):
            u = j / 60; arc.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - math.sin(u * math.pi) * 160))
        lay = rgba(); glow_line(lay, arc, GOLD if i < len(xy) - 2 else RED, 6); im = over(im, lay); d = ImageDraw.Draw(im)
        if arc: d.ellipse([arc[-1][0] - 12, arc[-1][1] - 12, arc[-1][0] + 12, arc[-1][1] + 12], fill=INK)
    for (nm, _, _), (x, y) in zip(pts, xy):
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=INK); d.text((clamp(x, MX + 80, W - MX - 80), clamp(y - 44, MY + 80, H - MY - 60)), nm.upper(), font=_font(HEAD, 34), fill=INK, anchor="mm")
    _title(d, title)
    if t > T - 1.8: _kicker(d, kick)
    return im

# 17. досье со штампом — --row «ПОЛЕ|значение» (2–6), --title номер дела, --stamp текст штампа
def _dosye_shtamp(t, T, rows=(), title="", stamp="", kick="", **_):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, "ПРОВЕРКА ЗАЯВЛЕНИЯ" if not title else "")
    k = ease_out(seg(t, 0.1, 0.7)); px, py, pw, ph = W * 0.18, H * 0.20 + (1 - k) * 300, W * 0.64, H * 0.64
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=14, fill=(226, 220, 200)); d.rectangle([px, py, px + pw, py + 70], fill=(180, 170, 140))
    text_fit(d, (px + 30, py + 18), str(title or "ДЕЛО").upper(), HEAD, 36, pw - 60, (40, 38, 36))
    rr = _rows(rows, 6)
    for i, r in enumerate(rr):
        vis = seg(t, 0.9 + i * 0.5, 1.3 + i * 0.5)
        if vis <= 0: continue
        y = py + 100 + i * 82; d.text((px + 40, y), (r[0] if r else "").upper(), font=_font(HEAD, 28), fill=(120, 110, 90))
        v = r[1] if len(r) > 1 else ""; text_fit(d, (px + 40, y + 32), v[:int(len(v) * vis)], BODYB, 34, pw - 80, (40, 38, 36))
    ts = 1.3 + len(rr) * 0.5 + 0.4; ks = ease_out_expo(seg(t, ts, ts + 0.3))
    if ks > 0 and stamp:
        sc = 1.8 - 0.8 * ks; st = Image.new("RGBA", (1000, 260), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([10, 10, 990, 250], radius=20, outline=RED + (255,), width=14)
        f = _font(HEAD, 110)
        while sd.textlength(str(stamp).upper(), font=f) > 940 and f.size > 40: f = _font(HEAD, f.size - 6)
        sd.text((500, 130), str(stamp).upper(), font=f, fill=RED + (255,), anchor="mm")
        st = st.rotate(-12, expand=True, resample=Image.BICUBIC); st = st.resize((int(st.width * sc), int(st.height * sc)))
        lay = rgba(); lay.alpha_composite(st, (int(px + pw * 0.45 - st.width / 2), int(py + ph * 0.60 - st.height / 2))); im = over(im, lay); d = ImageDraw.Draw(im)
    if t > ts + 0.8: _kicker(d, kick)
    return im

# 18. табло голосов — --row «ЗА|52» и «ПРОТИВ|47», --value порог, --text вердикт
def _tablo_golosov(t, T, rows=(), value="", text="", title="", kick="", **_):
    import re
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im); _title(d, title)
    rr = _rows(rows, 2)
    while len(rr) < 2: rr.append(["—", "0"])
    k = ease_out(seg(t, 0.4, 3.2)); vals = []
    for i, r in enumerate(rr):
        m = re.search(r"\d+", r[1] if len(r) > 1 else "0"); tot = int(m.group(0)) if m else 0; val = int(tot * k); vals.append((tot, val))
        col = TEAL if i == 0 else RED; x = W * 0.30 if i == 0 else W * 0.70; s = "%02d" % val
        for j, ch in enumerate(s):
            bx = x - 80 * len(s) + j * 160; d.rounded_rectangle([bx, H * 0.30, bx + 140, H * 0.62], radius=16, fill=(30, 32, 38)); d.line([(bx, H * 0.46), (bx + 140, H * 0.46)], fill=BG, width=6)
            d.text((bx + 70, H * 0.46), ch, font=_font(HEAD, 220), fill=col, anchor="mm")
        text_fit(d, (x, H * 0.72), (r[0] or "").upper(), HEAD, 60, W * 0.4, col, anchor="mm")
    d.line([(W / 2, H * 0.26), (W / 2, H * 0.80)], fill=(60, 62, 70), width=4)
    m = re.search(r"\d+", str(value or "")); porog = int(m.group(0)) if m else None
    if porog is not None: d.text((W / 2, H * 0.86), "ПОРОГ — %d" % porog, font=_font(HEAD, 40), fill=GREY, anchor="mm")
    if text and t > 3.4 and (porog is None or vals[0][1] >= porog):
        kk = ease_out_expo(seg(t, 3.4, 3.8)); text_fit(d, (W / 2, H * 0.16), str(text).upper(), HEAD, int(80 * kk) + 1, W * 0.5, TEAL, anchor="mm")
    if t > 4.4: _kicker(d, kick)
    return im

perevod_termina = _wrap(_perevod_termina); hronika_lenta = _wrap(_hronika_lenta); schetchik_dney = _wrap(_schetchik_dney); karta_udar = _wrap(_karta_udar)
tsitata_slova = _wrap(_tsitata_slova); vesy = _wrap(_vesy); dva_chisla = _wrap(_dva_chisla); marshrut_stolic = _wrap(_marshrut_stolic)
dosye_shtamp = _wrap(_dosye_shtamp); tablo_golosov = _wrap(_tablo_golosov)
VIDY = VIDY + ("perevod_termina", "hronika_lenta", "schetchik_dney", "karta_udar", "tsitata_slova", "vesy", "dva_chisla", "marshrut_stolic", "dosye_shtamp", "tablo_golosov")
