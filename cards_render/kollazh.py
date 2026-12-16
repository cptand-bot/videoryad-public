"""КОЛЛАЖ ИЗ ВЫРЕЗАННЫХ ФИГУР — вид `kollazh` (14.12.2026, его заказ по образцу
`video_2026-11-23_17-53-03.mp4`: «сделать эффект универсальным, чтобы туда
ложились разные фотографии по смыслу текста… новость про Макрона — следующая
про другого человека»).

Что в кадре: тёмное полотно в клетку, красные кляксы с потёками и охристые
рваные пятна за фигурами, 1-4 персоны, вырезанные по силуэту (маска та же,
что у `vyrezka_kontur`: rembg/u2net_human_seg или готовая `<фото>.alpha.png`),
выборочный цвет (лицо ч/б, костюм — синий, красное — красным), силуэты
самолётов, которые медленно плывут, и камера, которая едет от фигуры к
фигуре ВСЮ сцену (поэтому `anim == dur`, хвостового зума нет).

Палитра — словарь `PALITRY`; сейчас одна («plakat»). На каждый канал своя —
следующим шагом по его слову 14.12: «сначала одну, посмотреть, потом палитру
поменять — плёвое дело. Саму механику и саму карточку сделать надо».

Полотно рисуется вдвое крупнее кадра (S=2) и кэшируется: камера наезжает до
x2 без мыла, а каждый кадр после посадки фигур — обрез и resize, не отрисовка.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import cinematic as cn
import style_cards as sc
import vyrezka as vz

W, H = sc.W, sc.H
S = 2
CW, CH = W * S, H * S

# ПУТЬ К ПОЛКЕ РЕКВИЗИТА — ВСЕГДА СВОЙ, ОТ `__file__` (15.12.2026, находка
# по его вопросу «почему N106 не работала»): `card_put.py` писал в задание
# АБСОЛЮТНЫЙ путь машины вкладки — на раннере облака такого пути нет вовсе.
# `GEO` в `datamap.py`/`charts.py` уже резолвится так же, этим же способом;
# здесь то же самое для `rekvizit/`.
REKVIZIT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rekvizit")


def _rk_path(p):
    """Берёт файл реквизита ЗДЕСЬ, рядом с собой — неважно, что записано в
    задании (голое имя или прежний чужой абсолютный путь), важен только
    basename."""
    return os.path.join(REKVIZIT_DIR, os.path.basename(p))

# ПАЛИТРА НА КАЖДЫЙ КАНАЛ (14.12.2026, его слово: «в разных палитрах для
# разных каналов… раскатать прямо сегодня»). Клякса — акцент канала из
# `template/palitra.py`, охра — тёплый контраст к нему, костюм — тёмный
# родственный тон, красное (галстуки, жакеты) остаётся красным везде, кроме
# ОЛЬКИ (там малиновое). «plakat» — образец 23.11, запасной вариант.
PALITRY = {
    "plakat": {"fon": (24, 25, 28), "setka": (46, 48, 54),
               "klyaksa": (216, 28, 26), "ohra": (226, 170, 62),
               "pesok": (192, 150, 98), "kostyum": (26, 96, 212),
               "krasnoe": (222, 32, 30), "samolet": (12, 12, 14)},
    "ПЛАНЕТА": {"fon": (14, 17, 24), "setka": (34, 40, 52),
                "klyaksa": (74, 144, 226), "ohra": (232, 196, 88),
                "pesok": (180, 186, 200), "kostyum": (40, 96, 190),
                "krasnoe": (220, 40, 40), "samolet": (8, 10, 14)},
    "5 МИНУТ": {"fon": (24, 8, 12), "setka": (54, 22, 30),
                "klyaksa": (210, 30, 30), "ohra": (224, 179, 58),
                "pesok": (190, 150, 98), "kostyum": (34, 78, 196),
                "krasnoe": (222, 32, 30), "samolet": (10, 6, 8)},
    "ДИПЛОМАТИЯ СИЛЫ": {"fon": (8, 20, 14), "setka": (22, 48, 34),
                        "klyaksa": (72, 187, 120), "ohra": (226, 196, 96),
                        "pesok": (150, 170, 140), "kostyum": (30, 130, 84),
                        "krasnoe": (220, 40, 40), "samolet": (6, 12, 8)},
    "ОЛЬКА": {"fon": (14, 12, 20), "setka": (38, 32, 56),
              "klyaksa": (168, 130, 232), "ohra": (236, 186, 90),
              "pesok": (200, 190, 220), "kostyum": (118, 78, 200),
              "krasnoe": (230, 60, 90), "samolet": (10, 8, 16)},
    "ПЕРЕВОД С ДИПЛОМАТИЧЕСКОГО": {"fon": (4, 18, 18), "setka": (12, 46, 46),
                                   "klyaksa": (6, 199, 199), "ohra": (230, 190, 80),
                                   "pesok": (160, 200, 200), "kostyum": (18, 140, 150),
                                   "krasnoe": (230, 70, 60), "samolet": (4, 10, 10)},
}


def _palitra(name, watermark):
    """Явное имя палитры → она; иначе палитра канала по водяному знаку или
    по каналу, выставленному `sc.use_channel`; неизвестный канал → plakat."""
    if name and name in PALITRY:
        return PALITRY[name]
    for probe in (watermark, sc._CHANNEL_NOW):
        kanal = sc._pal.kanal(probe or "") if probe else None
        if kanal in PALITRY:
            return PALITRY[kanal]
    return PALITRY["plakat"]

# (центр по x в долях полотна, высота фигуры в долях полотна); низ фигуры —
# за нижним краем кадра. Главная персона — вторая слева, она крупнее всех.
RASKLADKA = {
    1: [(0.58, 0.96)],
    2: [(0.38, 0.94), (0.66, 0.84)],
    3: [(0.27, 0.86), (0.54, 0.98), (0.78, 0.82)],
    4: [(0.18, 0.84), (0.42, 0.98), (0.63, 0.80), (0.84, 0.90)],
}
T_IN = 1.1              # до этой секунды фигуры и кляксы ещё садятся
_CACHE = {}


# ───────────────────────────── элементы полотна ─────────────────────────────
def _put(dst, layer, x, y, alpha=1.0):
    """Наложить RGBA-слой на полотно на месте, с обрезкой по краям."""
    x, y = int(x), int(y)
    lw, lh = layer.size
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(lw, CW - x), min(lh, CH - y)
    if alpha <= 0 or x1 <= x0 or y1 <= y0:
        return
    part = layer.crop((x0, y0, x1, y1))
    if alpha < 1:
        part.putalpha(part.split()[3].point(lambda v: int(v * alpha)))
    dst.alpha_composite(part, (x + x0, y + y0))


def _fon(pal, seed):
    im = Image.new("RGB", (CW, CH), pal["fon"])
    d = ImageDraw.Draw(im)
    step = 48 * S
    for x in range(0, CW, step):
        d.line((x, 0, x, CH), fill=pal["setka"], width=1)
    for y in range(0, CH, step):
        d.line((0, y, CW, y), fill=pal["setka"], width=1)
    rnd = random.Random(seed)
    for _ in range(26):                                   # царапины
        x, y = rnd.uniform(0, CW), rnd.uniform(0, CH)
        ln, ang = rnd.uniform(60, 420), rnd.uniform(0, math.pi)
        d.line((x, y, x + ln * math.cos(ang), y + ln * math.sin(ang)),
               fill=(72, 74, 80), width=1)
    g = Image.new("L", (CW // 16, CH // 16), 0)
    ImageDraw.Draw(g).ellipse((-CW // 64, -CH // 64, CW // 16 + CW // 64,
                               CH // 16 + CH // 64), fill=255)
    g = g.filter(ImageFilter.GaussianBlur(18)).resize((CW, CH), Image.BILINEAR)
    im = Image.composite(im, Image.new("RGB", (CW, CH), (6, 6, 8)), g)
    return im.convert("RGBA")


def _forma(size, seed, lobes=7, spread=0.30, poteki=True):
    """Маска кляксы: несколько налезающих овалов + потёки вниз, сглажено."""
    rnd = random.Random(seed)
    w, h = size
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for _ in range(lobes):
        cx = w * (0.5 + rnd.uniform(-spread, spread))
        cy = h * (0.5 + rnd.uniform(-spread, spread))
        rw, rh = w * rnd.uniform(0.13, 0.28), h * rnd.uniform(0.13, 0.28)
        d.ellipse((cx - rw, cy - rh, cx + rw, cy + rh), fill=255)
    if poteki:
        for _ in range(rnd.randint(2, 4)):
            x = w * rnd.uniform(0.3, 0.7)
            y0, ln = h * 0.52, h * rnd.uniform(0.18, 0.42)
            tw = w * rnd.uniform(0.018, 0.04)
            d.rounded_rectangle((x - tw, y0, x + tw, y0 + ln), radius=tw, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w * 0.03)).point(lambda v: 255 if v > 128 else 0)
    return m.filter(ImageFilter.GaussianBlur(1.6))


def _klyaksa(size, pal, seed):
    m = _forma(size, seed)
    lay = Image.new("RGBA", size, pal["klyaksa"] + (255,))
    lay.putalpha(m)
    return lay


def _ohra(size, pal, seed, color=None):
    """Охристое пятно с рваной кромкой и зернистой фактурой."""
    m = np.asarray(_forma(size, seed, lobes=9, spread=0.28, poteki=False),
                   np.float32)
    n = np.asarray(Image.effect_noise(size, 64).filter(ImageFilter.GaussianBlur(5)),
                   np.float32)
    a = np.clip(m - (n - 128) * 1.8, 0, 255)                # шум ломает кромку
    tex = np.asarray(Image.effect_noise(size, 80).filter(ImageFilter.GaussianBlur(1)),
                     np.float32) / 255.0
    col = np.array(color or pal["ohra"], np.float32)
    rgb = col[None, None, :] * (0.72 + 0.5 * tex)[..., None]
    rgb = np.where((tex < 0.16)[..., None], rgb * 0.25, rgb)   # тёмные крапины
    out = np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def _samolet(size, pal):
    """Силуэт самолёта сверху: фюзеляж, стреловидные крылья, хвост."""
    w, h = size, int(size * 0.9)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = pal["samolet"] + (255,)
    d.polygon([(w * .5, 0), (w * .56, h * .15), (w * .56, h * .85), (w * .5, h),
               (w * .44, h * .85), (w * .44, h * .15)], fill=c)
    d.polygon([(w * .5, h * .30), (w * .98, h * .68), (w * .98, h * .76),
               (w * .5, h * .58)], fill=c)
    d.polygon([(w * .5, h * .30), (w * .02, h * .68), (w * .02, h * .76),
               (w * .5, h * .58)], fill=c)
    d.polygon([(w * .5, h * .78), (w * .72, h * .97), (w * .72, h), (w * .5, h * .92)], fill=c)
    d.polygon([(w * .5, h * .78), (w * .28, h * .97), (w * .28, h), (w * .5, h * .92)], fill=c)
    return im


def _ton(im, a, pal):  # noqa: C901
    """Выборочный цвет: лицо и фон ч/б, тёмная одежда ниже лица — синяя,
    насыщенно-красное (галстук, жакет) — красным."""
    arr = np.asarray(im.convert("RGB"), np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    mx, mn = arr.max(-1), arr.min(-1)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    # КОЖА — НЕ КРАСНОЕ И НЕ КОСТЮМ (улов первого прогона 14.12: лица в
    # красных крапинах, у крупных планов — синие). Красное только по-настоящему
    # насыщенное (галстук, жакет), костюм — только НЕЙТРАЛЬНО-тёмное (без
    # тёплого сдвига кожи) и ниже линии подбородка; обе маски чистятся
    # размытием с порогом, чтобы не оставалось зерна.
    red = (r > g * 1.9) & (r > b * 1.9) & (sat > 0.55) & (mx > 70)
    # КОСТЮМ ЦВЕТОМ КАНАЛА (14.12.2026, его слово «сделай, если разнообразит
    # визуал»): раньше красилось только тёмное нейтральное, и серые пиджаки
    # Мерца и Рютте оставались серыми рядом с синим Макроном — приём читался
    # как случайность. Теперь ВСЯ одежда ниже линии подбородка идёт в цвет
    # канала, складки и тени сохраняются через яркость. Не трогаем: кожу
    # (тёплый сдвиг), белые рубашки (очень светлое) и красное.
    h = arr.shape[0]
    yy = np.arange(h)[:, None]
    # линия подбородка: где маска фигуры впервые шире 1,35 ширины головы
    am = np.asarray(a) > 128
    rows = am.sum(1)
    head_w = float(np.median(rows[int(h * 0.04):int(h * 0.20)][rows[int(h * 0.04):int(h * 0.20)] > 0])) \
        if (rows[int(h * 0.04):int(h * 0.20)] > 0).any() else arr.shape[1] * 0.4
    y_chin = h * 0.40
    for y in range(int(h * 0.18), h):
        if rows[y] > head_w * 1.35:
            y_chin = y
            break
    nizh = yy > y_chin
    kozha = ((r - b) > 18) & (r > g) & (sat > 0.10) & (lum > 60)
    kost = nizh & ~kozha & ~red & (lum < 205)
    gray = np.clip((lum - 128) * 1.12 + 134, 0, 255)
    base = Image.fromarray(np.dstack([gray] * 3).astype(np.uint8))
    kb = np.array(pal["kostyum"], np.float32)
    shade = np.clip(lum / 115.0, 0.22, 1.55)[..., None]
    kost_rgb = np.clip(kb * shade, 0, 255)
    kr = np.array(pal["krasnoe"], np.float32)
    red_rgb = np.clip(kr * np.clip(lum / 150.0, 0.45, 1.25)[..., None], 0, 255)

    def _m(mask):
        m = Image.fromarray((mask * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(3.0)).point(lambda v: 255 if v > 150 else 0)
        return m.filter(ImageFilter.GaussianBlur(1.6))
    base = Image.composite(Image.fromarray(kost_rgb.astype(np.uint8)), base, _m(kost))
    base = Image.composite(Image.fromarray(red_rgb.astype(np.uint8)), base, _m(red))
    base.putalpha(a)
    return base


def _figura(photo, head_w, pal):
    """Фигура МЕРИТСЯ ПО ГОЛОВЕ (улов первого прогона 14.12: крупный план
    Рютте, отмасштабированный по высоте силуэта, дал лицо во весь кадр,
    срезанное по лбу). Ширина головы — медиана ширины маски в верхней пятой
    части силуэта; её и подгоняем под `head_w`."""
    key = ("fig", photo, head_w, id(pal))
    if key not in _CACHE:
        im, a = vz._silhouette(photo, CH, pad=0.03, bust=False, max_w=int(CW * 0.5))
        arr = np.asarray(a) > 128
        h = arr.shape[0]
        rows = arr[int(h * 0.04):int(h * 0.22)].sum(1)
        hw = float(np.median(rows[rows > 0])) if (rows > 0).any() else arr.shape[1]
        k = max(0.3, min(1.3, head_w / max(1.0, hw)))
        k = min(k, CH * 0.97 / h)                      # голова не выше кадра
        size = (max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k)))
        im, a = im.resize(size, Image.LANCZOS), a.resize(size, Image.LANCZOS)
        _CACHE[key] = _ton(im, a, pal)
    return _CACHE[key]


def _ten(layer, blur=26, dx=16, dy=20, op=120):
    a = layer.split()[3]
    s = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    s.putalpha(a.point(lambda v: int(v * op / 255)))
    s = s.filter(ImageFilter.GaussianBlur(blur))
    o = Image.new("RGBA", (layer.size[0] + abs(dx), layer.size[1] + abs(dy)),
                  (0, 0, 0, 0))
    o.paste(s, (max(0, dx), max(0, dy)), s)
    return o


# ─────────────────────────────── реквизит ───────────────────────────────────
# РЕКВИЗИТ (14.12.2026, его слово «давай реквизит сначала»): вырезанные
# предметы с прозрачным фоном из `fullcycle/rekvizit/` — танк, самолёт,
# корабль, пусковая, дрон, солдаты. Дверь выбирает их по ключевым словам
# текста сцены и отдаёт путями в `rekvizit=[...]`. Род предмета читается из
# имени файла: земля (танк, гаубица, пусковая, солдаты) стоит внизу в углу
# перед фигурами, небо (самолёт, вертолёт, дрон, пуск) плывёт сверху над
# охрой, море (корабль, лодка) — в нижнем углу напротив земли. Всё ч/б, как
# в образце 23.11, и всё движется — ни одного неподвижного кадра.
ROD = (("sub", "more"), ("ship", "more"), ("jet", "nebo"), ("heli", "nebo"),
       ("drone", "nebo"), ("missile_launch", "nebo"), ("tank", "zemlya"),
       ("howitzer", "zemlya"), ("missile", "zemlya"), ("soldiers", "zemlya"))


def _rod(path):
    base = os.path.basename(path).lower()
    for pref, rod in ROD:
        if base.startswith(pref):
            return rod
    return "zemlya"


def _predmet(path, width=0, height=0):
    key = ("predmet", path, width, height)
    if key not in _CACHE:
        im = Image.open(path).convert("RGBA")
        a = im.split()[3]
        g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1)
        g = Image.merge("RGB", (g, g, g)).convert("RGBA")
        g.putalpha(a)
        k = (width / g.size[0]) if width else (height / g.size[1])
        g = g.resize((max(1, int(g.size[0] * k)), max(1, int(g.size[1] * k))), Image.LANCZOS)
        _CACHE[key] = g
    return _CACHE[key]


def _rekvizit(paths, rods, side, mcx):
    """Слои реквизита с местом и ходом: не больше одного на род.
    Род приходит от двери списком `rods` (zemlya / zemlya_v / more / nebo):
    очередь карточек переименовывает файлы в card_NNN_k.png, и по имени
    файла род на раннере уже не прочитать (улов 14.12 на первом же демо)."""
    out, zanyato = [], set()
    for i, p in enumerate(paths or ()):
        rod = rods[i] if rods and i < len(rods) and rods[i] else _rod(p)
        if rod.split("_")[0] in zanyato or not os.path.exists(p):
            continue
        zanyato.add(rod.split("_")[0])
        if rod.startswith("zemlya"):
            lay = _predmet(p, height=int(CH * 0.42)) if rod == "zemlya_v" \
                else _predmet(p, width=int(CW * 0.34))
            x = CW * 0.03 if side == 1 else CW * 0.97 - lay.size[0]
            out.append({"lay": lay, "x": x, "y": CH + CH * 0.015 - lay.size[1],
                        "vx": side * 5 * S, "vy": 0, "at": 0.55, "vhod": -side * CW * 0.25})
        elif rod == "more":
            lay = _predmet(p, width=int(CW * 0.30))
            x = CW * 0.985 - lay.size[0] if side == 1 else CW * 0.015
            out.append({"lay": lay, "x": x, "y": CH + CH * 0.01 - lay.size[1],
                        "vx": -side * 4 * S, "vy": 0, "at": 0.70, "vhod": side * CW * 0.2})
        else:
            lay = _predmet(p, width=int(CW * 0.21))
            x = CW * (0.5 + side * 0.30) - lay.size[0] / 2
            out.append({"lay": lay, "x": x, "y": CH * 0.05, "vx": -side * 16 * S,
                        "vy": 3 * S, "at": 0.40, "vhod": side * CW * 0.12})
    return out


# ───────────────────────────────── состав ───────────────────────────────────
def _sostav(lica, pal, seed, rekvizit=(), rekvizit_rod=()):
    """Все слои полотна с местами и моментами появления (без камеры)."""
    key = ("sostav", tuple(lica), id(pal), seed, tuple(rekvizit or ()), tuple(rekvizit_rod or ()))
    if key in _CACHE:
        return _CACHE[key]
    rnd = random.Random(seed)
    n = max(1, min(4, len(lica)))
    rask = RASKLADKA[n]
    figs = []
    for i, (xf, hf) in enumerate(rask):
        head_w = CW * 0.12 * hf
        lay = _figura(lica[i], head_w, pal)
        fw, fh = lay.size
        x, y = int(xf * CW - fw / 2), int(CH + 0.02 * CH - fh)
        face = (x + fw / 2, y, head_w)
        figs.append({"lay": lay, "x": x, "y": y, "at": 0.22 + 0.16 * i,
                     "face": face, "h": hf})
    main = max(figs, key=lambda f: f["h"])
    mcx = main["face"][0]
    side = -1 if mcx > CW / 2 else 1
    blobs = []
    o1 = _ohra((int(CW * 0.58), int(CH * 0.80)), pal, seed + 1)
    blobs.append({"lay": o1, "x": mcx - o1.size[0] / 2, "y": CH * 0.02, "at": 0.04})
    o2 = _ohra((int(CW * 0.36), int(CH * 0.52)), pal, seed + 2, color=pal["pesok"])
    blobs.append({"lay": o2, "x": CW * (0.5 + side * 0.36) - o2.size[0] / 2,
                  "y": CH * 0.06, "at": 0.10})
    k1 = _klyaksa((int(CW * 0.42), int(CH * 0.56)), pal, seed + 3)
    blobs.append({"lay": k1, "x": CW * 0.02, "y": CH * 0.40, "at": 0.08})
    k2 = _klyaksa((int(CW * 0.30), int(CH * 0.58)), pal, seed + 4)
    blobs.append({"lay": k2, "x": CW * 0.78, "y": CH * 0.22, "at": 0.14})
    k3 = _klyaksa((int(CW * 0.26), int(CH * 0.30)), pal, seed + 5)
    # передняя клякса — внизу между фигурами, НЕ на лице (улов второго
    # прогона 14.12: при наезде на Макрона она закрывала подбородок)
    front = {"lay": k3, "x": CW * 0.53 - k3.size[0] / 2,
             "y": CH * 0.86, "at": 0.90}
    planes = []
    bx = CW * (0.5 + side * 0.36)
    for i in range(6):
        sz = int(rnd.uniform(70, 125) * S)
        lay = _samolet(sz, pal).rotate(rnd.uniform(-28, 28), resample=Image.BICUBIC,
                                        expand=True)
        planes.append({"lay": lay,
                       "x": bx + rnd.uniform(-0.17, 0.17) * CW,
                       "y": CH * rnd.uniform(0.04, 0.40),
                       "vx": side * rnd.uniform(10, 24) * S,
                       "vy": rnd.uniform(-6, 6) * S})
    for i in range(2):
        sz = int(rnd.uniform(60, 90) * S)
        lay = _samolet(sz, pal).rotate(rnd.uniform(-20, 20), resample=Image.BICUBIC,
                                        expand=True)
        planes.append({"lay": lay, "x": mcx + rnd.uniform(-0.22, 0.22) * CW,
                       "y": CH * rnd.uniform(0.03, 0.16),
                       "vx": -side * rnd.uniform(8, 18) * S, "vy": rnd.uniform(-4, 4) * S})
    comp = {"fon": _fon(pal, seed), "blobs": blobs, "figs": figs,
            "front": front, "planes": planes,
            "rekvizit": _rekvizit(rekvizit, rekvizit_rod, side, mcx)}
    _CACHE[key] = comp
    return comp


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _polotno(comp, t):
    """Полотно 2x на момент t (None — всё на местах). После посадки — кэш."""
    static = t is None or t >= T_IN
    if static and "static" in comp:
        im = comp["static"].copy()
    else:
        im = comp["fon"].copy()
        for b in comp["blobs"]:
            a = 1.0 if static else _ease((t - b["at"]) / 0.34)
            if a <= 0:
                continue
            k = 0.6 + 0.4 * a
            lay = b["lay"] if k >= 0.999 else b["lay"].resize(
                (max(1, int(b["lay"].size[0] * k)), max(1, int(b["lay"].size[1] * k))),
                Image.BILINEAR)
            _put(im, lay, b["x"] + (b["lay"].size[0] - lay.size[0]) / 2,
                 b["y"] + (b["lay"].size[1] - lay.size[1]) / 2, a)
        for f in sorted(comp["figs"], key=lambda f: f["h"]):
            a = 1.0 if static else _ease((t - f["at"]) / 0.30)
            if a <= 0:
                continue
            k = 1.0 + 0.06 * (1 - a)
            lay = f["lay"]
            if k > 1.001:
                lay = lay.resize((int(lay.size[0] * k), int(lay.size[1] * k)), Image.BILINEAR)
            ox = f["x"] - (lay.size[0] - f["lay"].size[0]) / 2
            oy = f["y"] - (lay.size[1] - f["lay"].size[1])
            _put(im, _ten(lay), ox, oy, a)
            _put(im, lay, ox, oy, a)
        fr = comp["front"]
        a = 1.0 if static else _ease((t - fr["at"]) / 0.3)
        _put(im, fr["lay"], fr["x"], fr["y"], a * 0.92)
        if static:
            comp["static"] = im.copy()
    tt = 0.0 if t is None else t
    for r in comp["rekvizit"]:                     # реквизит: въезжает и ползёт
        a = 1.0 if t is None else _ease((tt - r["at"]) / 0.5)
        if a <= 0:
            continue
        _put(im, _ten(r["lay"], blur=30, dx=14, dy=18, op=110),
             r["x"] + r["vhod"] * (1 - a) + r["vx"] * tt, r["y"] + r["vy"] * tt, a)
        _put(im, r["lay"], r["x"] + r["vhod"] * (1 - a) + r["vx"] * tt,
             r["y"] + r["vy"] * tt, a)
    for p in comp["planes"]:                       # плывут всю сцену
        _put(im, p["lay"], p["x"] + p["vx"] * tt, p["y"] + p["vy"] * tt)
    return im


# ───────────────────────────────── камера ───────────────────────────────────
def _kamera(t, seconds, figs, sfx=None):
    """(cx, cy, zoom) в координатах полотна. Общий → по фигурам → общий."""
    wide = (CW / 2, CH / 2, 1.0)
    if t is None or not figs:
        return wide
    keys = [wide]
    for f in figs:
        fx, top, _hw = f["face"]
        z = 1.65                                 # голова и плечи, лоб не режется
        keys.append((fx, top + 0.40 * CH / z, z))
    keys.append(wide)
    wts = [1.0] + [1.0] * len(figs) + [0.7]
    seg = [w / sum(wts) * seconds for w in wts]
    t0 = 0.0
    for i, d in enumerate(seg):
        if t < t0 + d or i == len(seg) - 1:
            prev = keys[i - 1] if i else keys[0]
            cur = keys[i]
            if i == len(seg) - 1:                       # отъезд на общий — весь отрезок
                e = _ease((t - t0) / max(0.1, d))
                sc._ev(sfx, t0, "accent")
                return tuple(p + (c - p) * e for p, c in zip(prev, cur))
            mv = min(0.9, 0.45 * d)
            u = t - t0
            if i:
                sc._ev(sfx, t0, "accent")
            if u < mv:
                e = _ease(u / mv)
                return tuple(p + (c - p) * e for p, c in zip(prev, cur))
            q = (u - mv) / max(0.1, d - mv)             # медленный наезд на месте
            drift = (1 if i % 2 else -1) * 0.012 * CW * q
            return (cur[0] + drift, cur[1], cur[2] * (1 + 0.05 * q))
        t0 += d
    return wide


def _kadr(polotno, cam):
    cx, cy, z = cam
    cw, ch = CW / z, CH / z
    x0 = max(0.0, min(CW - cw, cx - cw / 2))
    y0 = max(0.0, min(CH - ch, cy - ch / 2))
    box = (int(x0), int(y0), int(x0 + cw), int(y0 + ch))
    return polotno.crop(box).convert("RGB").resize((W, H), Image.LANCZOS)


# ─────────────────────────────────── вид ────────────────────────────────────
def kollazh(out=None, *, lica=(), kto=(), rekvizit=(), rekvizit_rod=(), kick="", title="", sub="",
            text="", watermark="", seconds=10.0, t=None, sfx=None, palitra="", seed=3):
    """Коллаж из вырезанных фигур: 1-4 портрета, кляксы, самолёты, камера.

    lica — пути к портретам (по смыслу текста сцены: Макрон, Мерц…), kto —
    имена в том же порядке (на подписи не выводятся, служат двери для сверки
    имени с путём файла). text — реплика диктора, в кадре не рисуется.
    """
    if not lica:
        raise ValueError("kollazh: нужен хотя бы один портрет (lica=[...])")
    pal = _palitra(palitra, watermark)
    comp = _sostav(list(lica)[:4], pal, seed,
                    tuple(_rk_path(r) for r in (rekvizit or ())), tuple(rekvizit_rod or ()))
    if t is not None and sfx is not None:
        for f in comp["figs"]:
            sc._ev(sfx, f["at"], "card")
        for r in comp["rekvizit"]:
            sc._ev(sfx, r["at"], "accent")
        sc._ev(sfx, 0.05, "label")
    im = _kadr(_polotno(comp, t), _kamera(t, seconds, comp["figs"], sfx))
    im = cn._head(im, kick, title, sub, watermark or sc._CHANNEL_NOW, t)
    if out:
        im.save(out, quality=94)
    return im
