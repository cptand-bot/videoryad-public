"""ПРИЦЕЛ — вид `pritsel` (14.12.2026, его слово «делай оба и ложи на дашборд»;
образец — Telegraph: круг-прицел, глаз Путина ч/б, траулеры, кабель по
диагонали, жёлтые провода, перекрестие).

Что в кадре: круг с секторами, в каждом настоящий кадр по смыслу — лицо
персоны чёрно-белым крупно (левая половина), техника или место, деталь;
в центре фактура темы (море / карта / данные — рисуется кодом); по
диагонали предмет с полки реквизита; поверх перекрестие с делениями.
Развёртка радара открывает сектора по очереди, прицел дрожит, наводится
и щёлкает на лицо, камера медленно наезжает в сектор персоны и отходит.
Сектора тонированы цветом канала. Вырезка фона не нужна: кадры режутся
маской сектора, поэтому rembg в облаке не ставится.

Полотно 2x и камера — общие с коллажем (`kollazh.py`).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageChops

import cinematic as cn
import kollazh as kz
import style_cards as sc

W, H = sc.W, sc.H
S, CW, CH = kz.S, kz.CW, kz.CH
_CACHE = {}
C = (int(CW * 0.56), int(CH * 0.50))        # центр прицела на полотне
R = int(CH * 0.46)                          # внешний радиус
R_IN = int(R * 0.40)                        # центральный диск

SLOVA_FAKTURY = [("more", ("мор", "флот", "кабел", "корабл", "траулер", "балтик", "черномор", "порт")),
                 ("dannye", ("кибер", "данн", "хакер", "связ", "сеть", "интернет", "спутник")),
                 ("karta", ("границ", "территор", "карт", "регион", "област", "фронт"))]


def faktura_iz_teksta(text):
    t = (text or "").lower()
    for name, slova in SLOVA_FAKTURY:
        if any(s in t for s in slova):
            return name
    return "karta"


# ───────────────────────────── фактуры центра ───────────────────────────────
def _faktura(name, pal, size):
    key = ("faktura", name, id(pal), size)
    if key in _CACHE:
        return _CACHE[key]
    w, h = size
    base = (58, 74, 92) if name == "more" else tuple(int(v * 0.5 + c * 0.5) for v, c in zip(pal["fon"], pal["klyaksa"]))
    im = Image.new("RGB", size, base)
    d = ImageDraw.Draw(im)
    if name == "more":
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        v = (np.sin(xx * 0.020 + yy * 0.008) + np.sin(xx * 0.011 - yy * 0.017 + 1.3)
             + 0.6 * np.sin(xx * 0.05 + yy * 0.03)) / 2.6
        n = np.asarray(Image.effect_noise(size, 40).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255.0
        v = 0.55 + 0.45 * v + 0.30 * (n - 0.5)
        col = np.array(base, np.float32)
        rgb = np.clip(col[None, None, :] * (0.35 + 1.3 * v[..., None]), 0, 255)
        im = Image.fromarray(rgb.astype(np.uint8), "RGB")
    elif name == "dannye":
        rnd = random.Random(5)
        for y in range(0, h, 18 * S // 2):
            x = 0
            while x < w:
                ln = rnd.randint(6, 40) * S // 2
                if rnd.random() < 0.55:
                    d.rectangle([x, y, x + ln, y + 6 * S // 2], fill=tuple(min(255, c + 70) for c in base))
                x += ln + rnd.randint(4, 16)
        for x in range(0, w, 60 * S // 2):
            d.line([(x, 0), (x, h)], fill=tuple(min(255, c + 25) for c in base), width=1)
    else:                                          # карта: контуры стран
        try:
            import charts
            feats = charts._geo_features("country", None)
            lon0, lon1, lat0, lat1 = -12.0, 48.0, 34.0, 66.0
            k = math.cos(math.radians(50))
            def pr(pt):
                return ((pt[0] - lon0) * k / ((lon1 - lon0) * k) * w, (lat1 - pt[1]) / (lat1 - lat0) * h)
            for f in feats:
                g = f.get("geometry")
                if not g:
                    continue
                polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
                for p in polys:
                    pts = [pr(q) for q in p[0]]
                    if len(pts) > 2 and any(0 <= x <= w and 0 <= y <= h for x, y in pts):
                        d.polygon(pts, fill=tuple(min(255, c + 18) for c in base),
                                  outline=tuple(min(255, c + 90) for c in base))
        except Exception as e:
            print("прицел: карта не нарисована (%s)" % e)
        for i in range(0, w, 90 * S // 2):
            d.line([(i, 0), (i, h)], fill=tuple(min(255, c + 14) for c in base), width=1)
        for j in range(0, h, 90 * S // 2):
            d.line([(0, j), (w, j)], fill=tuple(min(255, c + 14) for c in base), width=1)
    g = np.asarray(Image.effect_noise(size, 60), np.float32) / 255.0
    gm = Image.fromarray((200 + 55 * g).astype(np.uint8), "L")
    im = ImageChops.multiply(im, Image.merge("RGB", (gm, gm, gm)))
    _CACHE[key] = im
    return im


def _cover(path, w, h, chb=False, tint=None, sdvig=0.0):
    key = ("cover", path, w, h, chb, tint, sdvig)
    if key in _CACHE:
        return _CACHE[key]
    im = Image.open(path).convert("RGB")
    im.draft("RGB", (w * 2, h * 2))
    k = max(w / im.size[0], h / im.size[1])
    im = im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))), Image.LANCZOS)
    x0, y0 = (im.size[0] - w) // 2, (im.size[1] - h) // 2
    x0 = int(max(0, min(im.size[0] - w, x0 + sdvig * w)))     # окно вправо → лицо уходит в ЛЕВЫЙ сектор
    im = im.crop((x0, y0, x0 + w, y0 + h))
    g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1)
    im = Image.merge("RGB", (g, g, g))
    if not chb and tint:
        im = Image.blend(im, ImageChops.multiply(im, Image.new("RGB", im.size, tint)), 0.75)
    _CACHE[key] = im
    return im


def _sektor(size, c, r_out, r_in, a0, a1):
    """Маска кольцевого сектора (градусы по часовой, 0 — вправо)."""
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.pieslice([c[0] - r_out, c[1] - r_out, c[0] + r_out, c[1] + r_out], a0, a1, fill=255)
    if r_in > 0:
        d.ellipse([c[0] - r_in, c[1] - r_in, c[0] + r_in, c[1] + r_in], fill=0)
    return m


# ───────────────────────────── состав ───────────────────────────────────────
def _sostav(lica, kadry, rekvizit, faktura, pal):
    key = ("sostav", tuple(lica), tuple(kadry), tuple(rekvizit or ()), faktura, id(pal))
    if key in _CACHE:
        return _CACHE[key]
    size = (CW, CH)
    fon = Image.new("RGBA", size, pal["fon"] + (255,))
    d = ImageDraw.Draw(fon, "RGBA")
    setka = tuple(min(255, v + 14) for v in pal["fon"])
    for x in range(0, CW, 60 * S):
        d.line([(x, 0), (x, CH)], fill=setka + (255,), width=1)
    for y in range(0, CH, 60 * S):
        d.line([(0, y), (CW, y)], fill=setka + (255,), width=1)
    for rr in (R * 1.25, R * 1.6, R * 2.0):
        d.ellipse([C[0] - rr, C[1] - rr, C[0] + rr, C[1] + rr], outline=setka + (255,), width=2)
    # сектора: лицо — левая половина, остальные делят правую
    sektora = []
    a_face = (100, 260)
    sektora.append({"path": lica[0], "a": a_face, "chb": True, "tint": None, "at": 0.0})
    ost = list(kadry)[:3]
    if ost:
        span = 200.0 / len(ost)
        tints = [tuple(min(255, int(v)) for v in kz.PALITRY["plakat"]["ohra"]),
                 pal["klyaksa"], tuple(int(v * 0.8 + 40) for v in pal["klyaksa"])]
        for i, p in enumerate(ost):
            a0 = 260 + span * i
            sektora.append({"path": p, "a": (a0, a0 + span), "chb": False, "tint": tints[i % 3], "at": 0.0})
    sloi = []
    box = (C[0] - R, C[1] - R, C[0] + R, C[1] + R)
    for s_ in sektora:
        kadr = _cover(s_["path"], 2 * R, 2 * R, chb=s_["chb"], tint=s_["tint"],
                      sdvig=0.26 if s_["chb"] else 0.0)
        lay = Image.new("RGBA", size, (0, 0, 0, 0))
        lay.paste(kadr, (box[0], box[1]))
        lay.putalpha(_sektor(size, C, R, R_IN - 2 * S, s_["a"][0], s_["a"][1]))
        sloi.append({"lay": lay.crop(box), "x": box[0], "y": box[1], "a": s_["a"]})
    fk = _faktura(faktura, pal, (2 * R_IN, 2 * R_IN))
    m = Image.new("L", (2 * R_IN, 2 * R_IN), 0)
    ImageDraw.Draw(m).ellipse([0, 0, 2 * R_IN - 1, 2 * R_IN - 1], fill=255)
    centr = fk.convert("RGBA"); centr.putalpha(m)
    predmet = None
    if rekvizit:
        try:
            lay = kz._predmet(rekvizit[0], width=int(R * 1.05))
            lay = lay.rotate(28, resample=Image.BICUBIC, expand=True)
            predmet = {"lay": lay, "x": C[0] - lay.size[0] * 0.15, "y": C[1] + R * 0.12 - lay.size[1] * 0.5}
        except Exception as e:
            print("прицел: предмет не поставлен (%s)" % e)
    comp = {"fon": fon, "sloi": sloi, "centr": centr, "predmet": predmet}
    _CACHE[key] = comp
    return comp


def _perekrestie(im, pal, t, lock):
    d = ImageDraw.Draw(im, "RGBA")
    бел = (240, 242, 246, 215)
    d.line([(0, C[1]), (CW, C[1])], fill=бел, width=2 * S // 2 + 1)
    d.line([(C[0], 0), (C[0], CH)], fill=бел, width=2 * S // 2 + 1)
    for rr, wd in ((R, 3), (R_IN, 3)):
        d.ellipse([C[0] - rr, C[1] - rr, C[0] + rr, C[1] + rr], outline=бел, width=wd)
    for i in range(36):                                   # деления
        a = math.radians(i * 10)
        ln = 22 * S // 2 if i % 3 == 0 else 11 * S // 2
        x0, y0 = C[0] + R * math.cos(a), C[1] + R * math.sin(a)
        x1, y1 = C[0] + (R - ln) * math.cos(a), C[1] + (R - ln) * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=бел, width=2)
    # малый прицел: дрожит, потом щёлкает на цель
    tgt = (C[0] - R * 0.52, C[1] - R * 0.12)              # глаз персоны в левом секторе
    if t is None or t >= lock:
        p = tgt
        pulse = 0.0 if t is None else max(0.0, 1.0 - (t - lock) / 0.6)
    else:
        j = (1.0 - t / lock)
        p = (tgt[0] + 90 * S * j * math.sin(t * 9.1), tgt[1] + 70 * S * j * math.cos(t * 7.3))
        pulse = 0.0
    r = int(R * 0.11)
    acc = pal["klyaksa"] + (255,)
    for a0 in (20, 110, 200, 290):
        d.arc([p[0] - r, p[1] - r, p[0] + r, p[1] + r], a0, a0 + 50, fill=acc, width=3)
    d.line([(p[0] - r * 1.5, p[1]), (p[0] - r * 0.6, p[1])], fill=acc, width=2)
    d.line([(p[0] + r * 0.6, p[1]), (p[0] + r * 1.5, p[1])], fill=acc, width=2)
    d.line([(p[0], p[1] - r * 1.5), (p[0], p[1] - r * 0.6)], fill=acc, width=2)
    d.line([(p[0], p[1] + r * 0.6), (p[0], p[1] + r * 1.5), ], fill=acc, width=2)
    if pulse > 0:
        rr = r * (1 + 2.5 * (1 - pulse))
        d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], outline=pal["klyaksa"] + (int(200 * pulse),), width=4)
    # уголки кадра
    for sx in (-1, 1):
        for sy in (-1, 1):
            x = C[0] + sx * R * 1.08; y = C[1] + sy * R * 1.08
            d.line([(x, y), (x - sx * 40 * S // 2, y)], fill=бел, width=3)
            d.line([(x, y), (x, y - sy * 40 * S // 2)], fill=бел, width=3)


def _polotno(comp, t, pal):
    im = comp["fon"].copy()
    tt = 0.0 if t is None else t
    sweep = (tt * 95.0) % 360.0                           # градусов в секунду
    first = tt * 95.0 < 360.0
    for s_ in comp["sloi"]:
        a0 = s_["a"][0] % 360
        if first and t is not None and sweep < a0 and not (a0 > 300 and sweep < 60 and False):
            # сектор ещё не открыт развёрткой — приглушённо
            kz._put(im, s_["lay"], s_["x"], s_["y"], 0.18)
            continue
        kz._put(im, s_["lay"], s_["x"], s_["y"], 1.0)
    kz._put(im, comp["centr"], C[0] - R_IN, C[1] - R_IN, 1.0 if t is None else kz._ease((tt - 0.3) / 0.6))
    if comp["predmet"]:
        a = 1.0 if t is None else kz._ease((tt - 0.9) / 0.6)
        p = comp["predmet"]
        kz._put(im, kz._ten(p["lay"], blur=24, dx=12, dy=16, op=120), p["x"] + 40 * S * (1 - a), p["y"], a)
        kz._put(im, p["lay"], p["x"] + 40 * S * (1 - a), p["y"], a)
    # развёртка радара со шлейфом
    if t is not None:
        lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay, "RGBA")
        for i in range(14):
            a1 = sweep - i * 4.5
            d.pieslice([C[0] - R, C[1] - R, C[0] + R, C[1] + R], a1 - 4.5, a1,
                       fill=pal["klyaksa"] + (int(150 * (1 - i / 14.0) ** 1.6),))
        x1 = C[0] + R * math.cos(math.radians(sweep)); y1 = C[1] + R * math.sin(math.radians(sweep))
        d.line([C, (x1, y1)], fill=(255, 255, 255, 230), width=3)
        im.alpha_composite(lay)
    _perekrestie(im, pal, t, lock=2.2)
    return im


def _kamera(t, seconds):
    wide = (C[0] - 0.06 * CW, CH / 2, 1.0)
    if t is None:
        return wide
    face = (C[0] - R * 0.5, C[1] - R * 0.1, 1.45)
    keys = [wide, face, (C[0], C[1], 1.25), wide]
    seg = [0.3 * seconds, 0.35 * seconds, 0.35 * seconds]
    t0 = 0.0
    for i, d in enumerate(seg):
        if t < t0 + d or i == len(seg) - 1:
            e = kz._ease(min(1.0, (t - t0) / max(0.1, d)))
            return tuple(p + (c - p) * e for p, c in zip(keys[i], keys[i + 1]))
        t0 += d
    return wide


def pritsel(out=None, *, lica=(), kadry=(), rekvizit=(), rekvizit_rod=(), faktura="",
            kick="", title="", sub="", text="", watermark="", seconds=10.0, t=None,
            sfx=None, palitra="", seed=3):
    """Прицел: персона ч/б в левом секторе, 1-3 кадра справа, фактура в центре,
    предмет по диагонали, перекрестие и развёртка радара."""
    if not lica:
        raise ValueError("pritsel: нужен портрет персоны (lica=[...])")
    pal = kz._palitra(palitra, watermark)
    fk = faktura or faktura_iz_teksta(text)
    # путь к реквизиту — всегда от своего файла на этой машине (15.12.2026,
    # тот же фикс, что в kollazh.py: kz._rk_path)
    comp = _sostav(list(lica)[:1], list(kadry), [kz._rk_path(r) for r in (rekvizit or ())], fk, pal)
    if t is not None and sfx is not None:
        sc._ev(sfx, 0.3, "label"); sc._ev(sfx, 1.0, "card"); sc._ev(sfx, 2.2, "accent")
    im = kz._kadr(_polotno(comp, t, pal), _kamera(t, seconds))
    import oskolki
    im = oskolki._zerno_vinjetka(im, t)
    im = cn._head(im, kick, title, sub, watermark or sc._CHANNEL_NOW, t)
    if out:
        im.save(out, quality=94)
    return im
