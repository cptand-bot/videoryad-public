#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШЕСТЬ НОВЫХ ПЕРЕХОДОВ КОНВЕЙЕРА (23.12.2026, его слово «новые эффекты и переходы придумать… ну давай, начинай, посмотрим»).
Сняты с общей полки эффектов (белый зал, стиль ЗИ, лаборатория камеры) и переложены на вход наших переходов:
кадр ПРОШЛОЙ сцены → кадр СВОЕЙ сцены, 1,2–1,6 с, дальше плавный зум своей сцены, как у fx_trans / fx_trans5.
  marker   (H-серия ЗИ, плашка-маркер) — жёлтый маркер проводит полосу по прошлому кадру, в полосе уже новый кадр,
           потом полоса раскрывается на весь экран. Уместно: «обратите внимание», главное, выделение, цитата, ключевой момент.
  tablo    (G-серия белого зала, перекидное табло) — кадр разложен на горизонтальные полосы, они перекидываются сверху вниз,
           как табло на вокзале, открывая новый кадр. Уместно: смена данных, цифры, расписание, «обновилось», очередь событий.
  kub      (G-серия, стеклянный куб) — прошлый кадр на грани куба, куб поворачивается, на соседней грани новый кадр.
           Уместно: «с другой стороны», другая грань вопроса, второй участник, альтернатива.
  zum      (лаборатория камеры, наезд в точку схода) — резкий наезд в глубину прошлого кадра с растяжкой, вспышка, новый кадр
           выходит из наезда. Уместно: «к сути», подробности, погружение, удар, «а теперь главное».
  lupa     (камера/ЗИ, деталь под лупой) — круглое стекло идёт по прошлому кадру и показывает в себе новый, увеличенный,
           потом стекло раскрывается на весь кадр. Уместно: присмотримся, деталь, расследование, улика, «вот что скрыто».
  razrez   (ЗИ, раскол) — по кадру проходит линия разреза, половины разъезжаются, под ними новый кадр.
           Уместно: раскол, разделение, «надвое», разногласия, разрыв союза, две стороны.
ПОЧЕМУ ОТДЕЛЬНЫЙ ФАЙЛ: принятое в fx_trans/fx_trans5 приравнено к сданному — регрессий быть не должно; кирпичи (вписать кадр,
покадровый зум, сглаживание, перспектива, число воркеров) берутся оттуда импортом, дублей нет. Только pillow (на раннере numpy
не обязателен). Звук на каждый приём — build_overlays.do_sfx (его слово 22.12 «всё со звуками»).
    python3 fx_trans6.py <кадр прошлой сцены|-> <кадр своей сцены> <out.mp4> \\
        --kind marker|tablo|kub|zum|lupa|razrez --seconds 11.5 [--trans 1.5] [--channel "МАТРИЦА ВЛАСТИ"]
"""
import argparse
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from fx_trans import (W, H, FPS, _cover, _zoom_frame, _smootherstep,  # noqa
                      _persp_coeffs, _workers)

KINDS = ("marker", "tablo", "kub", "zum", "lupa", "razrez")
TRANS_SEC = {"marker": 1.5, "tablo": 1.6, "kub": 1.4, "zum": 1.2, "lupa": 1.6, "razrez": 1.3}
CHANNEL = "МАТРИЦА ВЛАСТИ"
ALLOWED_CHANNELS = ("5 МИНУТ", "ПЛАНЕТА", "ДИПЛОМАТИЯ СИЛЫ", "МАТРИЦА ВЛАСТИ", "ПЕРЕВОД С ДИПЛОМАТИЧЕСКОГО")
YELLOW = (255, 212, 0)
TABLO_ROWS = 8


def _chan_norm(c):
    return str(c or "").strip().upper().replace("Ё", "Е")


def _ease(p):
    return _smootherstep(p)


def _seg(p, a, b):
    """доля p внутри отрезка [a, b] → 0..1"""
    if b <= a:
        return 1.0 if p >= b else 0.0
    return min(1.0, max(0.0, (p - a) / (b - a)))


def _dark(img, k=0.35, blur=6):
    from PIL import ImageEnhance, ImageFilter
    return ImageEnhance.Brightness(img.filter(ImageFilter.GaussianBlur(blur))).enhance(k)


# ------------------------------------------------------------------ маркер
def _marker_frame(p, st):
    from PIL import Image, ImageDraw, ImageFilter
    A, B = st["A"], st["B"]
    p1 = _ease(_seg(p, 0.0, 0.55))          # полоса едет слева направо
    p2 = _ease(_seg(p, 0.5, 1.0))           # полоса раскрывается по высоте
    tilt = -0.045                            # лёгкий наклон штриха, как от руки
    h0 = H * 0.24
    hh = h0 + (H * 1.35 - h0) * p2
    cy = H * 0.52
    xr = -W * 0.08 + (W * 1.16) * p1
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    # полоса — параллелограмм с рваной передней кромкой
    pts = [(-W * 0.1, cy - hh / 2 - tilt * (-W * 0.1 - W / 2)),
           (xr, cy - hh / 2 - tilt * (xr - W / 2)),
           (xr + 36 * (1 - p2), cy + hh / 2 - tilt * (xr - W / 2)),
           (-W * 0.1, cy + hh / 2 - tilt * (-W * 0.1 - W / 2))]
    d.polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2))
    out = A.copy()
    # внутри полосы — новый кадр с жёлтым подтоном маркера, подтон уходит на раскрытии
    tint = Image.blend(B, Image.new("RGB", (W, H), YELLOW), 0.22 * (1 - p2))
    out.paste(tint, (0, 0), mask)
    # передняя кромка — яркий жёлтый мазок
    if p1 < 1.0:
        edge = Image.new("L", (W, H), 0)
        de = ImageDraw.Draw(edge)
        ex = [(xr - 70, pts[1][1]), (xr + 30, pts[1][1]), (xr + 60, pts[2][1]), (xr - 40, pts[2][1])]
        de.polygon(ex, fill=200)
        edge = edge.filter(ImageFilter.GaussianBlur(10))
        out.paste(Image.new("RGB", (W, H), YELLOW), (0, 0), edge)
    return out


# ------------------------------------------------------------------ табло
def _tablo_frame(p, st):
    from PIL import Image, ImageEnhance
    A, B = st["A"], st["B"]
    out = B.copy()
    rh = H / float(TABLO_ROWS)
    flip = 0.42                                # длительность переворота одной полосы (доля p)
    step = (1.0 - flip) / float(TABLO_ROWS)    # сдвиг старта между полосами
    for i in range(TABLO_ROWS):
        y0 = int(round(i * rh)); y1 = int(round((i + 1) * rh)); hh = y1 - y0
        q = _seg(p, i * step, i * step + flip)
        if q <= 0.0:
            out.paste(A.crop((0, y0, W, y1)), (0, y0))
            continue
        if q >= 1.0:
            continue
        ang = q * math.pi                      # 0 → π: первая половина уходит A, вторая приходит B
        c = abs(math.cos(ang))
        src = A.crop((0, y0, W, y1)) if ang < math.pi / 2 else B.crop((0, y0, W, y1))
        nh = max(1, int(round(hh * c)))
        strip = src.resize((W, nh), Image.BILINEAR)
        shade = 0.45 + 0.55 * c                # на ребре темнее
        strip = ImageEnhance.Brightness(strip).enhance(shade)
        # за переворачивающейся полосой — ещё виден низ старой (первая половина) или уже новая (вторая)
        back = (B if ang < math.pi / 2 else B).crop((0, y0, W, y1))
        if ang < math.pi / 2:
            back = ImageEnhance.Brightness(back).enhance(0.55)
        out.paste(back, (0, y0))
        # полоса перекидывается вокруг своей середины
        out.paste(strip, (0, y0 + (hh - nh) // 2))
        # тонкая щель табло
        if hh > 4:
            out.paste(Image.new("RGB", (W, 2), (8, 8, 10)), (0, y1 - 2))
    return out


# ------------------------------------------------------------------ куб
def _project(v, cz, f):
    x, y, z = v
    k = f / (cz - z)
    return (W / 2.0 + x * k, H / 2.0 + y * k)


def _rot_y(v, th):
    x, y, z = v
    c, s = math.cos(th), math.sin(th)
    return (x * c + z * s, y, -x * s + z * c)


def _kub_frame(p, st):
    from PIL import Image, ImageEnhance
    A, B = st["A"], st["B"]
    th = (math.pi / 2) * _ease(p)
    cz = 3.4
    f0 = (W / 2.0) * (cz - 1.0)                 # при θ=0 передняя грань ровно в кадр
    pull = 1.0 - 0.18 * math.sin(th * 1.0)      # камера чуть отъезжает в середине поворота
    f = f0 * pull
    # единицы: x → W/2, y → H/2, z → W/2 (куб шириной в кадр)
    sx, sy, sz = W / 2.0, H / 2.0, W / 2.0
    faceA = [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
    faceB = [(1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)]

    def proj(face):
        pts = []
        for (x, y, z) in face:
            xr, yr, zr = _rot_y((x * sx, y * sy, z * sz), -th)
            k = f / (cz * sx - zr)
            pts.append((W / 2.0 + xr * k, H / 2.0 + yr * k))
        return pts

    out = st["bgd"].copy()
    srcq = [(0, 0), (W, 0), (W, H), (0, H)]
    # грань B рисуем первой (она дальше в начале), затем A; на второй половине — наоборот
    order = ((B, faceB, 0.55 + 0.45 * math.sin(th)), (A, faceA, 1.0 - 0.45 * math.sin(th)))
    if th > math.pi / 4:
        order = (order[1], order[0])
    for img, face, shade in order:
        dst = proj(face)
        # грань видна, если её площадь положительна (нормаль к камере)
        area = 0.0
        for i in range(4):
            x1, y1 = dst[i]; x2, y2 = dst[(i + 1) % 4]
            area += x1 * y2 - x2 * y1
        if area <= 1.0:
            continue
        co = _persp_coeffs(dst, srcq)
        if not co:
            continue
        im = ImageEnhance.Brightness(img).enhance(shade)
        # прозрачная маска грани
        mask = Image.new("L", (W, H), 255)
        warped = im.transform((W, H), Image.PERSPECTIVE, co, Image.BILINEAR)
        wm = mask.transform((W, H), Image.PERSPECTIVE, co, Image.BILINEAR)
        out.paste(warped, (0, 0), wm)
    return out


# ------------------------------------------------------------------ наезд
def _zum_frame(p, st):
    from PIL import Image, ImageEnhance
    A, B = st["A"], st["B"]
    cx, cy = 0.5, 0.46                           # точка схода чуть выше центра
    if p < 0.5:
        q = _ease(_seg(p, 0.0, 0.5))
        z = 1.0 + 2.2 * q * q                    # ускоряющийся наезд
        base, streak = A, 0.012 + 0.09 * q
        white = 0.0 + 0.95 * max(0.0, (q - 0.7) / 0.3) ** 1.5
    else:
        q = _ease(_seg(p, 0.5, 1.0))
        z = 1.55 - 0.55 * q                      # выезд в новый кадр
        base, streak = B, 0.07 * (1 - q)
        white = 0.95 * max(0.0, 1.0 - q / 0.35) ** 1.3

    def zoomed(zz):
        bw, bh = base.size
        cw, ch = bw / zz, bh / zz
        l = bw * cx - cw / 2.0; t = bh * cy - ch / 2.0
        l = min(max(0.0, l), bw - cw); t = min(max(0.0, t), bh - ch)
        return base.resize((W, H), Image.BILINEAR, box=(l, t, l + cw, t + ch))
    # радиальная растяжка — смесь нескольких зумов
    n = 5 if streak > 0.02 else 1
    out = zoomed(z)
    if n > 1:
        for i in range(1, n):
            out = Image.blend(out, zoomed(z * (1.0 + streak * i / (n - 1))), 1.0 / (i + 1))
    if white > 0.0:
        out = Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), min(1.0, white))
    return out


# ------------------------------------------------------------------ лупа
def _lupa_frame(p, st):
    from PIL import Image, ImageDraw, ImageFilter
    A, B = st["A"], st["B"]
    p1 = _ease(_seg(p, 0.0, 0.55))              # стекло идёт слева к центру
    p2 = _ease(_seg(p, 0.5, 1.0))               # раскрывается на весь кадр
    cx = W * 0.22 + (W * 0.5 - W * 0.22) * p1
    cy = H * 0.50
    r0 = H * 0.23
    r = r0 + (math.hypot(W, H) * 0.55 - r0) * p2
    mag = 1.28 - 0.28 * p2
    # увеличенный новый кадр вокруг центра стекла
    bw, bh = B.size
    cw, ch = bw / mag, bh / mag
    l = cx - cw / 2.0 * (bw / float(W)); t = cy - ch / 2.0 * (bh / float(H))
    l = min(max(0.0, l), bw - cw); t = min(max(0.0, t), bh - ch)
    Bz = B.resize((W, H), Image.BILINEAR, box=(l, t, l + cw, t + ch))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    out = A.copy()
    out.paste(Bz, (0, 0), mask)
    if p2 < 1.0:
        # ободок стекла и блик
        ring = Image.new("L", (W, H), 0)
        dr = ImageDraw.Draw(ring)
        wdt = max(3, int(10 * (1 - p2)))
        dr.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=wdt)
        ring = ring.filter(ImageFilter.GaussianBlur(1.0))
        out.paste(Image.new("RGB", (W, H), (240, 240, 244)), (0, 0), ring.point(lambda v: int(v * (1 - p2))))
        hl = Image.new("L", (W, H), 0)
        ImageDraw.Draw(hl).ellipse((cx - r * 0.55, cy - r * 0.92, cx - r * 0.1, cy - r * 0.55), fill=int(110 * (1 - p2)))
        hl = hl.filter(ImageFilter.GaussianBlur(18))
        out.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), hl)
    return out


# ------------------------------------------------------------------ разрез
def _razrez_frame(p, st):
    from PIL import Image, ImageDraw, ImageFilter
    A, B = st["A"], st["B"]
    # линия разреза из левого-низа в правый-верх
    x0, y0, x1, y1 = -W * 0.05, H * 1.12, W * 1.05, -H * 0.12
    p1 = _ease(_seg(p, 0.0, 0.28))               # линия прочерчивается
    p2 = _ease(_seg(p, 0.22, 0.85))              # половины разъезжаются
    nx, ny = (y1 - y0), -(x1 - x0)
    nl = math.hypot(nx, ny); nx, ny = nx / nl, ny / nl   # нормаль к разрезу
    sh = (0.0 + 1.25 * p2) * H * 0.75
    out = B.copy()
    if p2 < 1.0:
        up = Image.new("L", (W, H), 0)
        ImageDraw.Draw(up).polygon([(x0, y0), (x1, y1), (W * 2, -H), (W * 2, H * 3), (-W, H * 3)], fill=255)
        dn = up.point(lambda v: 255 - v)
        for mask, sgn in ((up, 1), (dn, -1)):
            dx, dy = int(round(nx * sh * sgn)), int(round(ny * sh * sgn))
            piece = Image.new("RGB", (W, H), (0, 0, 0))
            piece.paste(A, (dx, dy))
            pm = Image.new("L", (W, H), 0)
            pm.paste(mask, (dx, dy))
            # тень половины на новом кадре
            if sh > 2:
                shadow = pm.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55))
                out.paste(Image.new("RGB", (W, H), (0, 0, 0)), (int(-nx * 18 * sgn), int(-ny * 18 * sgn) + 10), shadow)
            out.paste(piece, (0, 0), pm)
    if p1 > 0.0 and p2 < 0.6:
        ln = Image.new("L", (W, H), 0)
        ex = x0 + (x1 - x0) * p1; ey = y0 + (y1 - y0) * p1
        ImageDraw.Draw(ln).line([(x0, y0), (ex, ey)], fill=255, width=4)
        ln = ln.filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: int(v * (1 - _seg(p, 0.35, 0.6))))
        out.paste(Image.new("RGB", (W, H), (255, 250, 230)), (0, 0), ln)
    return out


# ------------------------------------------------------------------ сборка
_ST = {}


def _init(state):
    _ST.update(state)


def _frame(kind, p, st):
    return {"marker": _marker_frame, "tablo": _tablo_frame, "kub": _kub_frame,
            "zum": _zum_frame, "lupa": _lupa_frame, "razrez": _razrez_frame}[kind](p, st)


def _one(arg):
    i, total, tf, kind, zoom, out_dir = arg
    if i < tf:
        im = _frame(kind, i / float(max(1, tf - 1)), _ST)
    else:
        q = (i - tf) / float(max(1, total - tf - 1))
        im = _zoom_frame(_ST["base"], W, H, 1.0 + zoom * _smootherstep(q))
    im.save(os.path.join(out_dir, "f_%05d.jpg" % i), quality=95)
    return i


def prepare(kind, A, B, seed=20261223):
    """Всё тяжёлое — ОДИН раз на переход."""
    if A is None:
        A = _dark(B, 0.35, 6)        # перехода «из ничего» нет — выходим из затемнённого своего кадра
    st = {"A": A, "B": B}
    if kind == "kub":
        st["bgd"] = _dark(A, 0.28, 10)
    return st


def render_frames(prev_img, img, out_dir, kind, seconds, trans, zoom=0.10):
    from PIL import Image
    os.makedirs(out_dir, exist_ok=True)
    B = _cover(Image.open(img).convert("RGB"), W, H)
    A = _cover(Image.open(prev_img).convert("RGB"), W, H) if prev_img else None
    st = prepare(kind, A, B)
    st["base"] = _cover(Image.open(img).convert("RGB"), W, H, headroom=1.12)
    total = int(round(seconds * FPS))
    tf = min(total - 2, int(round(trans * FPS)))
    args = [(i, total, tf, kind, zoom, out_dir) for i in range(total)]
    nw = min(_workers(), 8)
    if nw > 1 and total > 30:
        import multiprocessing as mp
        try:
            with mp.get_context("fork").Pool(nw, _init, (st,)) as pool:
                for _ in pool.imap_unordered(_one, args, chunksize=6):
                    pass
            return total, tf
        except Exception as e:
            print("пул не поднялся (%s) — считаю в одном процессе" % e, file=sys.stderr)
    _init(st)
    for a in args:
        _one(a)
    return total, tf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prev", help="кадр прошлой сцены (или '-' если его нет)")
    ap.add_argument("img", help="кадр своей сцены")
    ap.add_argument("out")
    ap.add_argument("--kind", default="marker", choices=KINDS)
    ap.add_argument("--seconds", type=float, default=11.5)
    ap.add_argument("--trans", type=float, default=0.0)
    ap.add_argument("--zoom", type=float, default=0.10)
    ap.add_argument("--channel", default=CHANNEL)
    ap.add_argument("--ffmpeg", default="ffmpeg")
    a = ap.parse_args()
    if _chan_norm(a.channel) not in (_chan_norm(c) for c in ALLOWED_CHANNELS):
        print("!! эти приёмы — только на %s. Канал «%s» — не ставлю." % (" / ".join(ALLOWED_CHANNELS), a.channel), file=sys.stderr)
        return 2
    prev = "" if a.prev in ("-", "") else a.prev
    if prev and not os.path.isfile(prev):
        prev = ""
    if not os.path.isfile(a.img):
        sys.exit("нет файла: %s" % a.img)
    trans = a.trans or TRANS_SEC[a.kind]
    if a.seconds < trans + 1.0:
        trans = max(0.4, a.seconds - 1.0)
    tmp = tempfile.mkdtemp(prefix="fx6_")
    try:
        total, tf = render_frames(prev, a.img, tmp, a.kind, a.seconds, trans, a.zoom)
        cmd = [a.ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
               "-framerate", str(FPS), "-i", os.path.join(tmp, "f_%05d.jpg"),
               "-an", "-t", "%.3f" % a.seconds, "-c:v", "libx264", "-preset", "veryfast",
               "-crf", os.environ.get("VIDEORYAD_CRF", "16"), "-pix_fmt", "yuv420p", a.out]
        r = subprocess.run(cmd, capture_output=True, text=True)
        ok = r.returncode == 0 and os.path.isfile(a.out) and os.path.getsize(a.out) > 0
        print(("готово: %s (приём «%s» %.1f с из %.1f с сцены)" % (a.out, a.kind, tf / float(FPS), a.seconds)) if ok
              else ("FAIL\n" + r.stderr[-700:]))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main() or 0)
