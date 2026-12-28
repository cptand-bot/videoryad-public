"""ОСКОЛКИ — вид `oskolki` (14.12.2026, его слово «делай оба и ложи на дашборд»;
образец — коллаж «Капитолий / Кремль / карта Украины / флаги ЕС» в трещинах).

Что в кадре: подложка из флагов стран, названных в тексте (флаги рисуются
кодом, с фактурой бетона), вокруг центра пять-шесть осколков с рваными
краями — в каждом настоящий кадр по смыслу сцены (здания власти из базы,
техника, разрушения, переговорный стол), между осколками прорастают
трещины и светятся цветом канала; в центре контур страны (geojson, тот же,
что у картограммы) с кадром внутри и флагом страны поверх. Камера едет от
осколка к осколку и заканчивает на карте. Образец у него нейросетевой, мы
собираем из настоящих снимков — правило конвейера.

Полотно 2x и камера — общие с коллажем (`kollazh.py`).
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageChops

import cinematic as cn
import kollazh as kz
import style_cards as sc

W, H = sc.W, sc.H
S, CW, CH = kz.S, kz.CW, kz.CH
_CACHE = {}

# ───────────────────────────── флаги кодом ──────────────────────────────────
SLOVA_FLAGOV = [
    ("US", ("сша", "вашингтон", "трамп", "америк", "пентагон", "белый дом", "конгресс")),
    ("RU", ("росси", "москв", "кремл", "путин", "лавров")),
    ("UA", ("украин", "киев", "зеленск")),
    ("EU", ("евросоюз", " ес ", "брюссел", "еврокомисс", "европ", "фон дер ляйен")),
    ("NATO", ("нато", "альянс", "рютте")),
    ("DE", ("герман", "берлин", "мерц", "бундес")),
    ("FR", ("франц", "париж", "макрон", "елисейск")),
    ("UK", ("британ", "лондон", "стармер", "даунинг")),
    ("PL", ("польш", "варшав", "туск")),
    ("CN", ("кита", "пекин", "си цзиньпин")),
]
STRANY_KARTY = [("UA", "Украина"), ("RU", "Россия"), ("US", "США"), ("DE", "Германия"),
                ("FR", "Франция"), ("PL", "Польша"), ("UK", "Великобритания"), ("CN", "Китай")]


def _zvezda(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def flag(code, w, h):
    """Флаг страны RGBA, упрощённый, без гербов (лишь полосы, звёзды, кресты)."""
    key = ("flag", code, w, h)
    if key in _CACHE:
        return _CACHE[key]
    im = Image.new("RGBA", (w, h), (90, 90, 96, 255))
    d = ImageDraw.Draw(im)
    if code == "US":
        for i in range(13):
            d.rectangle([0, i * h / 13, w, (i + 1) * h / 13], fill=(178, 34, 52) if i % 2 == 0 else (240, 240, 240))
        d.rectangle([0, 0, w * 0.4, h * 7 / 13], fill=(60, 59, 110))
        for r in range(9):
            for c in range(6 if r % 2 == 0 else 5):
                x = w * 0.4 * ((c + (0.5 if r % 2 == 0 else 1.0)) / 6.0)
                y = h * 7 / 13 * ((r + 0.6) / 9.3)
                _zvezda(d, x, y, h * 0.016, (240, 240, 240))
    elif code == "RU":
        for i, c in enumerate(((240, 240, 240), (0, 57, 166), (213, 43, 30))):
            d.rectangle([0, i * h / 3, w, (i + 1) * h / 3], fill=c)
    elif code == "UA":
        d.rectangle([0, 0, w, h / 2], fill=(0, 87, 183)); d.rectangle([0, h / 2, w, h], fill=(255, 215, 0))
    elif code == "DE":
        for i, c in enumerate(((20, 20, 20), (221, 0, 0), (255, 206, 0))):
            d.rectangle([0, i * h / 3, w, (i + 1) * h / 3], fill=c)
    elif code == "FR":
        for i, c in enumerate(((0, 85, 164), (240, 240, 240), (239, 65, 53))):
            d.rectangle([i * w / 3, 0, (i + 1) * w / 3, h], fill=c)
    elif code == "PL":
        d.rectangle([0, 0, w, h / 2], fill=(240, 240, 240)); d.rectangle([0, h / 2, w, h], fill=(220, 20, 60))
    elif code == "UK":
        d.rectangle([0, 0, w, h], fill=(1, 33, 105))
        d.line([(0, 0), (w, h)], fill=(240, 240, 240), width=int(h * 0.2)); d.line([(0, h), (w, 0)], fill=(240, 240, 240), width=int(h * 0.2))
        d.line([(0, 0), (w, h)], fill=(200, 16, 46), width=int(h * 0.07)); d.line([(0, h), (w, 0)], fill=(200, 16, 46), width=int(h * 0.07))
        d.rectangle([w / 2 - h * 0.17, 0, w / 2 + h * 0.17, h], fill=(240, 240, 240)); d.rectangle([0, h / 2 - h * 0.17, w, h / 2 + h * 0.17], fill=(240, 240, 240))
        d.rectangle([w / 2 - h * 0.1, 0, w / 2 + h * 0.1, h], fill=(200, 16, 46)); d.rectangle([0, h / 2 - h * 0.1, w, h / 2 + h * 0.1], fill=(200, 16, 46))
    elif code == "EU":
        d.rectangle([0, 0, w, h], fill=(0, 51, 153))
        for i in range(12):
            a = i * math.pi / 6
            _zvezda(d, w / 2 + h * 0.3 * math.cos(a), h / 2 + h * 0.3 * math.sin(a), h * 0.045, (255, 204, 0))
    elif code == "NATO":
        d.rectangle([0, 0, w, h], fill=(0, 48, 135))
        cx, cy, r = w / 2, h / 2, h * 0.28
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(240, 240, 240), width=int(h * 0.02))
        pts = []
        for i in range(8):
            a = i * math.pi / 4
            rr = r * 1.5 if i % 2 == 0 else r * 0.18
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        d.polygon(pts, fill=(240, 240, 240))
    elif code == "CN":
        d.rectangle([0, 0, w, h], fill=(222, 41, 16))
        _zvezda(d, w * 0.17, h * 0.25, h * 0.15, (255, 222, 0))
        for (x, y) in ((0.33, 0.1), (0.4, 0.2), (0.4, 0.33), (0.33, 0.43)):
            _zvezda(d, w * x, h * y, h * 0.05, (255, 222, 0))
    _CACHE[key] = im
    return im


def flagi_iz_teksta(text, maks=3):
    t = " " + (text or "").lower() + " "
    out = []
    for code, slova in SLOVA_FLAGOV:
        if any(s in t for s in slova) and code not in out:
            out.append(code)
    return out[:maks]


def strana_iz_teksta(text):
    t = (text or "").lower()
    for code, name in STRANY_KARTY:
        slova = dict(SLOVA_FLAGOV).get(code, ())
        if any(s in t for s in slova):
            return name
    return ""


# ───────────────────────────── фактуры ──────────────────────────────────────
def _grunge(w, h, seed=4):
    """Бетон: крупное и мелкое зерно, царапины. Множитель 0.6..1.05."""
    key = ("grunge", w, h, seed)
    if key in _CACHE:
        return _CACHE[key]
    a = np.asarray(Image.effect_noise((w, h), 70).filter(ImageFilter.GaussianBlur(14)), np.float32) / 255.0
    b = np.asarray(Image.effect_noise((w, h), 90), np.float32) / 255.0
    v = 0.62 + 0.35 * a + 0.10 * b
    im = Image.fromarray(np.clip(v * 255, 0, 255).astype(np.uint8), "L")
    d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    for _ in range(70):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        ln, ang = rnd.uniform(80, 600), rnd.uniform(0, math.pi)
        d.line((x, y, x + ln * math.cos(ang), y + ln * math.sin(ang)), fill=rnd.randint(120, 200), width=1)
    _CACHE[key] = im
    return im


def _s_fakturoj(im, seed=4, sila=1.0):
    g = _grunge(im.size[0], im.size[1], seed)
    if sila < 1.0:
        g = Image.blend(Image.new("L", g.size, 255), g, sila)
    rgb = ImageChops.multiply(im.convert("RGB"), Image.merge("RGB", (g, g, g)))
    out = rgb.convert("RGBA")
    if im.mode == "RGBA":
        out.putalpha(im.split()[3])
    return out


def _ton_kadra(im):
    """Кадр осколка: полуобесцвечен, контраст выше, чуть холоднее."""
    im = im.convert("RGB")
    g = ImageOps.grayscale(im)
    im = Image.blend(im, Image.merge("RGB", (g, g, g)), 0.40)
    im = ImageOps.autocontrast(im, cutoff=1)
    from PIL import ImageEnhance
    im = ImageEnhance.Brightness(im).enhance(1.12)
    return ImageChops.multiply(im, Image.new("RGB", im.size, (240, 242, 250)))


def _cover(path, w, h):
    key = ("cover", path, w, h)
    if key in _CACHE:
        return _CACHE[key]
    im = Image.open(path).convert("RGB")
    im.draft("RGB", (w * 2, h * 2))
    k = max(w / im.size[0], h / im.size[1])
    im = im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))), Image.LANCZOS)
    x0, y0 = (im.size[0] - w) // 2, (im.size[1] - h) // 2
    im = _ton_kadra(im.crop((x0, y0, x0 + w, y0 + h)))
    _CACHE[key] = im
    return im


# ───────────────────────────── геометрия ────────────────────────────────────
# осколки в долях полотна; порядок заполнения кадрами: TL, TR, BL, BR, TC, BC
OSKOLKI = [
    [(0.00, 0.00), (0.42, 0.00), (0.36, 0.30), (0.22, 0.48), (0.00, 0.40)],
    [(0.66, 0.00), (1.00, 0.00), (1.00, 0.40), (0.78, 0.44), (0.60, 0.26)],
    [(0.00, 0.40), (0.22, 0.48), (0.30, 0.72), (0.26, 1.00), (0.00, 1.00)],
    [(0.78, 0.44), (1.00, 0.40), (1.00, 1.00), (0.60, 1.00), (0.66, 0.70)],
    [(0.42, 0.00), (0.66, 0.00), (0.60, 0.26), (0.36, 0.30)],
    [(0.26, 1.00), (0.30, 0.72), (0.66, 0.70), (0.60, 1.00)],
]
KARTA_BOX = (0.30, 0.26, 0.70, 0.78)      # окно под контур страны


def _rvanaya(poly, size, seed, amp=22):
    """Маска многоугольника с рваным краем (шум ломает кромку)."""
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(amp * 0.5))
    n = np.asarray(Image.effect_noise(size, 60).filter(ImageFilter.GaussianBlur(4)), np.float32)
    a = np.asarray(m, np.float32)
    out = np.where(a - (n - 128) * (amp / 12.0) > 128, 255, 0).astype(np.uint8)
    return Image.fromarray(out, "L").filter(ImageFilter.GaussianBlur(1.2))


def _centroid(poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def _kontur_strany(name):
    """Контур страны из geojson картограммы → список колец в долях 0..1 (вписан)."""
    key = ("kontur", name)
    if key in _CACHE:
        return _CACHE[key]
    rings = []
    try:
        import charts
        f = charts._find_feature(name, "country", None)
        g = f["geometry"] if f else None
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        polys = sorted(polys, key=lambda p: -len(p[0]))[:3]          # материк + крупные острова
        pts_all = [pt for p in polys for pt in p[0]]
        lat0 = sum(p[1] for p in pts_all) / len(pts_all)
        k = math.cos(math.radians(lat0))
        xs = [p[0] * k for p in pts_all]; ys = [-p[1] for p in pts_all]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        sc_ = max(x1 - x0, y1 - y0)
        for p in polys:
            rings.append([((pt[0] * k - x0) / sc_ + (1 - (x1 - x0) / sc_) / 2,
                           (-pt[1] - y0) / sc_ + (1 - (y1 - y0) / sc_) / 2) for pt in p[0]])
    except Exception as e:
        print("осколки: контур «%s» не найден (%s) — центр без карты" % (name, e))
    _CACHE[key] = rings
    return rings


def _treshchiny(size, poly_edges, seed, dolya):
    """Трещины вдоль границ осколков: ломаная с дрожанием и ветками, растёт по dolya."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(seed)
    for (a, b) in poly_edges:
        n = 14
        pts = []
        for i in range(n + 1):
            u = i / n
            x = a[0] + (b[0] - a[0]) * u + rnd.uniform(-9, 9) * S
            y = a[1] + (b[1] - a[1]) * u + rnd.uniform(-9, 9) * S
            pts.append((x, y))
        m = max(2, int(round(len(pts) * dolya)))
        seg = pts[:m]
        if len(seg) >= 2:
            d.line(seg, fill=(0, 0, 0, 210), width=5 * S)
            d.line(seg, fill=(240, 236, 228, 240), width=3 * S // 2 + 1)
            for i in range(1, len(seg) - 1, 4):            # ветки
                x, y = seg[i]
                ang = rnd.uniform(0, 2 * math.pi); ln = rnd.uniform(20, 70) * S
                d.line([(x, y), (x + ln * math.cos(ang), y + ln * math.sin(ang))],
                       fill=(220, 216, 208, 180), width=S)
    return lay


# ───────────────────────────── состав ───────────────────────────────────────
def _sostav(kadry, flagi, strana, pal):
    key = ("sostav", tuple(kadry), tuple(flagi), strana, id(pal))
    if key in _CACHE:
        return _CACHE[key]
    size = (CW, CH)
    # подложка: флаги диагональными полями + бетон
    fon = Image.new("RGBA", size, pal["fon"] + (255,))
    fl = flagi or ["EU", "RU"]
    polya = [[(0, 0), (CW * 0.62, 0), (CW * 0.38, CH), (0, CH)],
             [(CW * 0.62, 0), (CW, 0), (CW, CH), (CW * 0.38, CH)]]
    if len(fl) >= 3:
        polya = [[(0, 0), (CW * 0.45, 0), (CW * 0.28, CH), (0, CH)],
                 [(CW * 0.45, 0), (CW * 0.75, 0), (CW * 0.62, CH), (CW * 0.28, CH)],
                 [(CW * 0.75, 0), (CW, 0), (CW, CH), (CW * 0.62, CH)]]
    for i, poly in enumerate(polya):
        f = flag(fl[i % len(fl)], CW, CH).convert("RGB")
        f = Image.blend(f, ImageOps.grayscale(f).convert("RGB"), 0.45)
        f = ImageChops.multiply(f, Image.new("RGB", size, (112, 112, 118)))
        m = Image.new("L", size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
        fon.paste(f, (0, 0), m)
    fon = _s_fakturoj(fon, seed=4)
    # осколки
    oskolki = []
    v_karte = kadry[-1] if (strana and _kontur_strany(strana) and len(kadry) >= 3) else None
    po_oskolkam = kadry[:-1] if v_karte else kadry
    for i, poly_f in enumerate(OSKOLKI):
        if i >= len(po_oskolkam):
            break
        poly = [(x * CW, y * CH) for x, y in poly_f]
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        bx0, by0, bx1, by1 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
        kadr = _cover(po_oskolkam[i], bx1 - bx0, by1 - by0)
        m = _rvanaya(poly, size, seed=20 + i).crop((bx0, by0, bx1, by1))
        lay = Image.new("RGBA", (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
        lay.paste(kadr, (0, 0)); lay.putalpha(m)
        lay = _s_fakturoj(lay, seed=5 + i, sila=0.6)
        # внутренняя тень по кромке
        edge = ImageChops.subtract(m, m.filter(ImageFilter.GaussianBlur(10)))
        тёмн = Image.new("RGBA", lay.size, (0, 0, 0, 0)); тёмн.putalpha(edge.point(lambda v: int(v * 0.9)))
        lay.alpha_composite(тёмн)
        c = _centroid(poly)
        dirv = (c[0] - CW / 2, c[1] - CH / 2); ln = math.hypot(*dirv) or 1
        oskolki.append({"lay": lay, "x": bx0, "y": by0, "c": c, "dir": (dirv[0] / ln, dirv[1] / ln),
                        "at": 0.10 + 0.13 * i, "poly": poly})
    # рёбра для трещин: стороны осколков (без внешних границ кадра)
    edges = []
    for o in oskolki:
        p = o["poly"]
        for j in range(len(p)):
            a, b = p[j], p[(j + 1) % len(p)]
            if (a[0] <= 1 and b[0] <= 1) or (a[0] >= CW - 1 and b[0] >= CW - 1) or \
               (a[1] <= 1 and b[1] <= 1) or (a[1] >= CH - 1 and b[1] >= CH - 1):
                continue
            edges.append((a, b))
    # центр: контур страны с кадром и флагом
    karta = None
    rings = _kontur_strany(strana) if strana else []
    if rings:
        x0, y0, x1, y1 = [v * (CW if i % 2 == 0 else CH) for i, v in enumerate(KARTA_BOX)]
        bw, bh = int(x1 - x0), int(y1 - y0)
        m = Image.new("L", (bw, bh), 0)
        for r in rings:
            ImageDraw.Draw(m).polygon([(x * bw, y * bh) for x, y in r], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(1.0))
        kadr = _cover(v_karte or kadry[-1], bw, bh) if kadry else Image.new("RGB", (bw, bh), pal["fon"])
        code = next((c for c, n in STRANY_KARTY if n == strana), None)
        if code:
            f = flag(code, bw, bh).convert("RGB")
            kadr = Image.blend(kadr.convert("RGB"), f, 0.28)
        lay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); lay.paste(kadr, (0, 0)); lay.putalpha(m)
        lay = _s_fakturoj(lay, seed=9, sila=0.7)
        # светлая кромка контура
        kr = ImageChops.subtract(m, m.filter(ImageFilter.GaussianBlur(3)))
        k_lay = Image.new("RGBA", (bw, bh), (240, 236, 226, 0)); k_lay.putalpha(kr.point(lambda v: min(255, v * 2)))
        lay.alpha_composite(k_lay)
        karta = {"lay": lay, "x": int(x0), "y": int(y0), "at": 1.45}
    comp = {"fon": fon, "oskolki": oskolki, "edges": edges, "karta": karta}
    _CACHE[key] = comp
    return comp


def _polotno(comp, t, pal):
    static = t is None or t >= 2.6
    if static and "static" in comp:
        return comp["static"].copy()
    im = comp["fon"].copy()
    for o in comp["oskolki"]:
        a = 1.0 if static else kz._ease((t - o["at"]) / 0.55)
        if a <= 0:
            continue
        over = 1.0 - a
        off = (0.30 * CW) * (1 - a) ** 1.5
        bounce = -0.03 * CW * math.sin(min(1.0, a) * math.pi) if a < 1 else 0
        dx = o["dir"][0] * (off + bounce); dy = o["dir"][1] * (off + bounce)
        shadow = Image.new("RGBA", o["lay"].size, (0, 0, 0, 0))
        shadow.putalpha(o["lay"].split()[3].point(lambda v: int(v * 0.55)))
        shadow = shadow.filter(ImageFilter.GaussianBlur(18))
        kz._put(im, shadow, o["x"] + dx + 14, o["y"] + dy + 18, a)
        kz._put(im, o["lay"], o["x"] + dx, o["y"] + dy, a)
    dolya = 1.0 if static else kz._ease((t - 0.9) / 1.0)
    if dolya > 0:
        tr = _treshchiny((CW, CH), comp["edges"], 7, dolya)
        glow = tr.filter(ImageFilter.GaussianBlur(18))
        g_rgb = Image.new("RGBA", (CW, CH), pal["klyaksa"] + (0,)); g_rgb.putalpha(glow.split()[3].point(lambda v: min(255, int(v * 1.6))))
        im.alpha_composite(g_rgb)
        im.alpha_composite(tr)
    k = comp["karta"]
    if k:
        a = 1.0 if static else kz._ease((t - k["at"]) / 0.7)
        if a > 0:
            lay = k["lay"]
            sc_ = 0.92 + 0.08 * a
            l2 = lay if sc_ > 0.999 else lay.resize((int(lay.size[0] * sc_), int(lay.size[1] * sc_)), Image.BILINEAR)
            ox = k["x"] + (lay.size[0] - l2.size[0]) / 2; oy = k["y"] + (lay.size[1] - l2.size[1]) / 2
            sh = Image.new("RGBA", l2.size, (0, 0, 0, 0)); sh.putalpha(l2.split()[3].point(lambda v: int(v * 0.7)))
            kz._put(im, sh.filter(ImageFilter.GaussianBlur(24)), ox + 10, oy + 16, a)
            kz._put(im, l2, ox, oy, a)
    if static:
        comp["static"] = im.copy()
    return im


def _kamera(t, seconds, comp):
    wide = (CW / 2, CH / 2, 1.0)
    if t is None:
        return wide
    keys = [wide]
    for o in comp["oskolki"][:2]:
        keys.append((o["c"][0], o["c"][1], 1.5))
    if comp["karta"]:
        keys.append((CW / 2, CH * 0.52, 1.35))
    keys.append(wide)
    wts = [1.1] + [1.0] * (len(keys) - 2) + [0.8]
    seg = [w / sum(wts) * seconds for w in wts]
    t0 = 0.0
    for i, d in enumerate(seg):
        if t < t0 + d or i == len(seg) - 1:
            prev, cur = (keys[i - 1] if i else keys[0]), keys[i]
            if i == len(seg) - 1:
                e = kz._ease((t - t0) / max(0.1, d))
                return tuple(p + (c - p) * e for p, c in zip(prev, cur))
            mv = min(1.0, 0.45 * d); u = t - t0
            if u < mv:
                e = kz._ease(u / mv)
                return tuple(p + (c - p) * e for p, c in zip(prev, cur))
            q = (u - mv) / max(0.1, d - mv)
            return (cur[0] + (1 if i % 2 else -1) * 0.01 * CW * q, cur[1], cur[2] * (1 + 0.04 * q))
        t0 += d
    return wide


def _zerno_vinjetka(im, t):
    key = ("vin",)
    if key not in _CACHE:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.3
        v = Image.new("RGBA", (W, H), (0, 0, 0, 255)); v.putalpha(Image.fromarray((np.clip(r, 0, 1) ** 2.2 * 170).astype(np.uint8), "L"))
        g = Image.fromarray(np.random.default_rng(9).integers(0, 255, (H + 256, W + 256), dtype=np.uint8), "L").convert("RGBA")
        g.putalpha(Image.new("L", g.size, 16))
        _CACHE[key] = (v, g)
    v, g = _CACHE[key]
    im = im.convert("RGBA"); im.alpha_composite(v)
    if t is not None:
        ox, oy = int(t * 97) % 256, int(t * 61) % 256
        im.alpha_composite(g.crop((ox, oy, ox + W, oy + H)))
    return im.convert("RGB")


def oskolki(out=None, *, kadry=(), flagi=(), karta="", kick="", title="", sub="", text="",
            watermark="", seconds=10.0, t=None, sfx=None, palitra="", seed=3):
    """Осколки: кадры сцены в трещинах на флагах, в центре контур страны.

    kadry — 2-6 кадров по смыслу (здания власти, техника, разрушения…);
    flagi — коды флагов (US RU UA EU NATO DE FR UK PL CN), без них — по тексту;
    karta — страна для контура («Украина»), без неё — по тексту, «none» — без карты.
    """
    if not kadry:
        raise ValueError("oskolki: нужны кадры (kadry=[...])")
    pal = kz._palitra(palitra, watermark)
    fl = list(flagi) if flagi else flagi_iz_teksta(text)
    strana = "" if str(karta).lower() == "none" else (karta or strana_iz_teksta(text))
    comp = _sostav(list(kadry)[:6], fl, strana, pal)
    if t is not None and sfx is not None:
        for o in comp["oskolki"]:
            sc._ev(sfx, o["at"] + 0.4, "card")
        sc._ev(sfx, 1.0, "accent")
        if comp["karta"]:
            sc._ev(sfx, comp["karta"]["at"] + 0.3, "label")
    im = kz._kadr(_polotno(comp, t, pal), _kamera(t, seconds, comp))
    im = _zerno_vinjetka(im, t)
    im = cn._head(im, kick, title, sub, watermark or sc._CHANNEL_NOW, t)
    if out:
        im.save(out, quality=94)
    return im
