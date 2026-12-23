#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СЕМЬ ПЕРЕХОДОВ ВТОРОЙ ВОЛНЫ (24.12.2026, его слово на список предложений: «Ну давай, сделай это, я хочу посмотреть»).
Вход тот же, что у fx_trans / fx_trans5 / fx_trans6: кадр ПРОШЛОЙ сцены → кадр СВОЕЙ, 1,2–1,5 с, дальше плавный зум своей сцены.
  shtamp     — новый кадр падает сверху, как печать: удар, отскок, кольцо от удара, кадр вздрагивает.
               Уместно: решение принято, указ, подпись, санкции, «утверждено».
  ciferblat  — новый кадр открывается по кругу, как стрелка часов, с риской-стрелкой и делениями.
               Уместно: срок, ультиматум, «через N дней», отсчёт, время вышло.
  prozhektor — темнота, луч прожектора ходит по кадру и находит новый кадр, потом заливает весь экран.
               Уместно: поиск, расследование, разоблачение, «нашли», «вот кто».
  domino     — кадр разложен на вертикальные плитки, они падают вперёд одна за другой, за ними новый кадр.
               Уместно: цепная реакция, последствия, «одно за другим», обвал по цепочке.
  komok      — старый кадр сминается в комок (ячейки гнутся в разные стороны), сжимается и улетает, под ним новый.
               Уместно: отмена, провал плана, отказ, «выбросили», «порвали договорённость».
  steklo     — по старому кадру от точки удара идут трещины, он осыпается осколками, под ним новый.
               Уместно: крах, обвал, разбитые надежды, конец иллюзий.
  marshrut   — пунктир прочерчивает путь из точки в точку поверх старого кадра, в конце пути открывается новый.
               Уместно: визит, поездка, поставки, перелёт, «из Киева в Вашингтон».
ОТДЕЛЬНЫЙ ФАЙЛ по тому же правилу, что fx_trans5/fx_trans6: принятое не трогаем. Только pillow.
    python3 fx_trans7.py <кадр прошлой сцены|-> <кадр своей сцены> <out.mp4> --kind shtamp|… --seconds 11.5 [--trans 1.3]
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
from fx_trans6 import _ease, _seg, _dark  # noqa

KINDS = ("shtamp", "ciferblat", "prozhektor", "domino", "komok", "steklo", "marshrut")
TRANS_SEC = {"shtamp": 1.2, "ciferblat": 1.3, "prozhektor": 1.5, "domino": 1.5, "komok": 1.4, "steklo": 1.4, "marshrut": 1.5}
CHANNEL = "МАТРИЦА ВЛАСТИ"
ALLOWED_CHANNELS = ("5 МИНУТ", "ПЛАНЕТА", "ДИПЛОМАТИЯ СИЛЫ", "МАТРИЦА ВЛАСТИ", "ПЕРЕВОД С ДИПЛОМАТИЧЕСКОГО")
YELLOW = (255, 212, 0)
DOMINO_N = 10


def _chan_norm(c):
    return str(c or "").strip().upper().replace("Ё", "Е")


def _warp(img, dst, shade=1.0):
    """Кадр целиком → четырёхугольник dst (с маской), яркость shade."""
    from PIL import Image, ImageEnhance
    co = _persp_coeffs(dst, [(0, 0), (W, 0), (W, H), (0, H)])
    if not co:
        return None, None
    im = ImageEnhance.Brightness(img).enhance(shade) if shade != 1.0 else img
    return (im.transform((W, H), Image.PERSPECTIVE, co, Image.BILINEAR),
            Image.new("L", (W, H), 255).transform((W, H), Image.PERSPECTIVE, co, Image.BILINEAR))


def _warp_part(img, box, dst, shade=1.0):
    """КУСОК кадра (box) → четырёхугольник dst. Кусок сначала вырезается: гомография целого кадра «протекала» бы за свой
    четырёхугольник (точки вне dst отображаются в соседние части кадра, а не в пустоту) — так домино рисовалось одной панелью."""
    from PIL import Image, ImageEnhance
    part = img.crop(box)
    pw, ph = part.size
    if pw < 2 or ph < 2:
        return None, None
    co = _persp_coeffs(dst, [(0, 0), (pw, 0), (pw, ph), (0, ph)])
    if not co:
        return None, None
    if shade != 1.0:
        part = ImageEnhance.Brightness(part).enhance(shade)
    return (part.transform((W, H), Image.PERSPECTIVE, co, Image.BILINEAR),
            Image.new("L", (pw, ph), 255).transform((W, H), Image.PERSPECTIVE, co, Image.BILINEAR))


# ------------------------------------------------------------------ штамп
def _shtamp_frame(p, st):
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
    A, B = st["A"], st["B"]
    hit = 0.55
    out = ImageEnhance.Brightness(A).enhance(1.0 - 0.45 * _seg(p, 0.0, hit))
    if p < hit:
        q = _seg(p, 0.0, hit); q = q * q                       # ускоряется к удару
        s = 1.7 - 0.7 * q; rot = -7.0 * (1 - q)
        # тень растёт под падающим кадром
        sh = Image.new("L", (W, H), 0)
        m = 0.5 - 0.5 * q
        ImageDraw.Draw(sh).rectangle((W * (0.5 - 0.5 * (1 - m * 0.6)), H * (0.5 - 0.5 * (1 - m * 0.6)),
                                      W * (0.5 + 0.5 * (1 - m * 0.6)), H * (0.5 + 0.5 * (1 - m * 0.6))), fill=int(160 * q))
        out.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), sh.filter(ImageFilter.GaussianBlur(60)))
        card = B.resize((int(W * s), int(H * s)), Image.BILINEAR).rotate(rot, Image.BILINEAR, expand=True)
        blur = 18 * (1 - q)
        if blur > 0.5:
            card = card.filter(ImageFilter.GaussianBlur(blur))
        mask = Image.new("L", card.size, int(255 * (0.15 + 0.85 * q ** 0.7)))
        out.paste(card, ((W - card.width) // 2, (H - card.height) // 2), mask)
        return out
    q = _seg(p, hit, 1.0)
    # удар: короткий отскок масштаба, кольцо, встряска
    bounce = 1.0 + 0.04 * math.exp(-q * 9) * math.cos(q * 26)
    card = _zoom_frame(st["Bbig"], W, H, max(1.0, bounce))
    shake = int(10 * math.exp(-q * 7))
    rnd = random.Random(int(q * 1000))
    dx, dy = (rnd.randint(-shake, shake), rnd.randint(-shake, shake)) if shake else (0, 0)
    out = Image.new("RGB", (W, H), (0, 0, 0)); out.paste(card, (dx, dy))
    if q < 0.6:
        ring = Image.new("L", (W, H), 0)
        R = 60 + (math.hypot(W, H) * 0.6) * _ease(q / 0.6)
        ImageDraw.Draw(ring).ellipse((W / 2 - R, H / 2 - R * 0.6, W / 2 + R, H / 2 + R * 0.6), outline=int(220 * (1 - q / 0.6)), width=14)
        out.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), ring.filter(ImageFilter.GaussianBlur(10)))
    if q < 0.12:
        out = Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), 0.5 * (1 - q / 0.12))
    return out


# ------------------------------------------------------------------ циферблат
def _ciferblat_frame(p, st):
    from PIL import Image, ImageDraw, ImageFilter
    A, B = st["A"], st["B"]
    ang = 360.0 * _ease(p)
    cx, cy = W / 2, H / 2
    R = math.hypot(W, H)
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    if ang > 0.5:
        d.pieslice((cx - R, cy - R, cx + R, cy + R), -90, -90 + ang, fill=255)
    out = A.copy(); out.paste(B, (0, 0), mask)
    lay = Image.new("L", (W, H), 0); dl = ImageDraw.Draw(lay)
    if p < 0.98:
        a = math.radians(-90 + ang)
        dl.line([(cx, cy), (cx + R * math.cos(a), cy + R * math.sin(a))], fill=255, width=5)   # стрелка
    # деления циферблата, гаснут в конце
    rr = H * 0.44; fade = 1.0 - _seg(p, 0.75, 1.0)
    for k in range(60):
        a = math.radians(k * 6 - 90); L = 26 if k % 5 == 0 else 12
        dl.line([(cx + (rr - L) * math.cos(a), cy + (rr - L) * math.sin(a)), (cx + rr * math.cos(a), cy + rr * math.sin(a))],
                fill=int(170 * fade), width=4 if k % 5 == 0 else 2)
    dl.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=int(255 * fade))
    out.paste(Image.new("RGB", (W, H), (250, 245, 225)), (0, 0), lay.filter(ImageFilter.GaussianBlur(1.2)))
    glow = lay.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.5))
    out.paste(Image.new("RGB", (W, H), YELLOW), (0, 0), glow)
    return out


# ------------------------------------------------------------------ прожектор
def _prozhektor_frame(p, st):
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
    A, B = st["A"], st["B"]
    dimA = ImageEnhance.Brightness(A).enhance(0.14)
    p1 = _seg(p, 0.0, 0.62); p2 = _ease(_seg(p, 0.58, 1.0))
    # путь луча: слева сверху → вправо → к центру
    pts = [(0.18, 0.30), (0.62, 0.22), (0.78, 0.62), (0.50, 0.50)]
    n = len(pts) - 1; k = min(n - 1e-6, p1 * n); i = int(k); u = _smootherstep(k - i)
    cx = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u) * W
    cy = (pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u) * H
    r0 = H * 0.21
    r = r0 + (math.hypot(W, H) * 0.6 - r0) * p2
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse((cx - r, cy - r * 0.92, cx + r, cy + r * 0.92), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(28 + 60 * p2))
    out = dimA.copy(); out.paste(B, (0, 0), mask)
    if p2 < 1.0:
        # тёплый ореол луча
        halo = Image.new("L", (W, H), 0)
        ImageDraw.Draw(halo).ellipse((cx - r * 1.25, cy - r * 1.15, cx + r * 1.25, cy + r * 1.15), fill=int(90 * (1 - p2)))
        out.paste(Image.new("RGB", (W, H), (255, 236, 190)), (0, 0), halo.filter(ImageFilter.GaussianBlur(50)))
    return out


# ------------------------------------------------------------------ домино
def _domino_frame(p, st):
    from PIL import Image
    A, B = st["A"], st["B"]
    out = B.copy()
    w = W / float(DOMINO_N)
    fall = 0.42; step = (1.0 - fall) / float(DOMINO_N)
    for i in range(DOMINO_N):
        q = _seg(p, i * step, i * step + fall)
        x0, x1 = i * w, (i + 1) * w
        if q <= 0:
            out.paste(A.crop((int(x0), 0, int(x1), H)), (int(x0), 0))
            continue
        if q >= 1:
            continue
        k = _ease(q); k = k * k
        # плитка падает вперёд: верхняя кромка едет вниз к нижней и сужается, низ на месте
        top = H * k * 0.96; inset = w * 0.5 * k
        dst = [(x0 + inset, top), (x1 - inset, top), (x1, H), (x0, H)]
        strip, sm = _warp_part(A, (int(x0), 0, int(x1), H), dst, 1.0 - 0.6 * k)
        if strip is not None:
            out.paste(strip, (0, 0), sm)
    return out


# ------------------------------------------------------------------ комок
def _komok_frame(p, st):
    from PIL import Image, ImageEnhance
    A, B = st["A"], st["B"]
    out = B.copy()
    if p >= 0.98:
        return out
    cells = st["cells"]; rnd = st["krnd"]
    q = _ease(p)
    s = 1.0 - 0.78 * q                      # общий размер
    cx = W / 2 + W * 0.65 * (q ** 2)        # улетает вправо-вверх
    cy = H / 2 - H * 0.55 * (q ** 2)
    rot = 0.9 * q
    for (gx, gy, tilt_x, tilt_y, bright) in cells:
        # угол ячейки в сетке 6×4, гнётся с ростом q
        x0, y0 = gx * W / 6.0, gy * H / 4.0
        x1, y1 = x0 + W / 6.0, y0 + H / 4.0
        bend = q * 0.9
        def tr(x, y, jx, jy):
            # к центру, масштаб, складка, поворот
            ux, uy = (x - W / 2) * s, (y - H / 2) * s
            ux += jx * tilt_x * bend * 60; uy += jy * tilt_y * bend * 60
            rx = ux * math.cos(rot) - uy * math.sin(rot); ry = ux * math.sin(rot) + uy * math.cos(rot)
            return (cx + rx, cy + ry)
        dst = [tr(x0, y0, -1, -1), tr(x1, y0, 1, -1), tr(x1, y1, 1, 1), tr(x0, y1, -1, 1)]
        cell, cm = _warp_part(A, (int(x0), int(y0), int(x1), int(y1)), dst, 1.0 - (1 - bright) * bend)
        if cell is not None:
            out.paste(cell, (0, 0), cm)
    return out


# ------------------------------------------------------------------ стекло
def _steklo_frame(p, st):
    from PIL import Image, ImageDraw, ImageFilter
    A, B = st["A"], st["B"]
    ix, iy = st["impact"]; shards = st["shards"]
    out = B.copy()
    p1 = _seg(p, 0.0, 0.28)                 # трещины
    for poly, dist, seed in shards:
        q = _seg(p, 0.26 + dist * 0.25, 0.26 + dist * 0.25 + 0.45)
        if q >= 1:
            continue
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
        dy = int(H * 1.2 * q * q); dx = int(((seed % 7) - 3) * 30 * q)
        piece = Image.new("RGB", (W, H), (0, 0, 0)); piece.paste(A, (dx, dy))
        pm = Image.new("L", (W, H), 0); pm.paste(m, (dx, dy))
        if q > 0:
            from PIL import ImageEnhance
            piece = ImageEnhance.Brightness(piece).enhance(1.0 - 0.5 * q)
        out.paste(piece, (0, 0), pm)
    if p < 0.75:
        lay = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lay)
        fade = int(255 * (1 - _seg(p, 0.45, 0.75)))
        for poly, dist, seed in shards:
            if dist <= p1 * 1.05:
                d.polygon(poly, outline=fade, width=2)
        out.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), lay.filter(ImageFilter.GaussianBlur(0.8)))
        if p1 < 1.0:
            fl = Image.new("L", (W, H), 0)
            ImageDraw.Draw(fl).ellipse((ix - 90, iy - 90, ix + 90, iy + 90), fill=int(200 * (1 - p1)))
            out.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), fl.filter(ImageFilter.GaussianBlur(40)))
    return out


# ------------------------------------------------------------------ маршрут
def _bez(p0, p1, p2, u):
    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
            (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1])


def _marshrut_frame(p, st):
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
    A, B = st["A"], st["B"]
    P0, P1, P2 = (W * 0.16, H * 0.68), (W * 0.5, H * 0.18), (W * 0.84, H * 0.42)
    pts = [_bez(P0, P1, P2, u / 160.0) for u in range(161)]
    p1 = _ease(_seg(p, 0.0, 0.55)); p2 = _ease(_seg(p, 0.55, 1.0))
    out = ImageEnhance.Brightness(A).enhance(1.0 - 0.35 * p1)
    if p2 > 0:
        R = 40 + math.hypot(W, H) * 0.7 * p2
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse((P2[0] - R, P2[1] - R, P2[0] + R, P2[1] + R), fill=255)
        out.paste(B, (0, 0), m.filter(ImageFilter.GaussianBlur(30)))
    lay = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lay)
    n = int(len(pts) * p1)
    for i in range(0, max(0, n - 1)):
        if (i // 5) % 2 == 0:                   # пунктир: 5 точек штрих, 5 пропуск
            d.line([pts[i], pts[i + 1]], fill=255, width=6)
    # старт и финиш: точка + пульсирующее кольцо
    for (x, y), on in ((P0, True), (P2, p1 >= 0.999)):
        d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=255 if on else 120)
        if on:
            k = (p * 6) % 1.0
            d.ellipse((x - 14 - 30 * k, y - 14 - 30 * k, x + 14 + 30 * k, y + 14 + 30 * k), outline=int(220 * (1 - k)), width=3)
    if 0 < n < len(pts):
        hx, hy = pts[n - 1]
        d.ellipse((hx - 12, hy - 12, hx + 12, hy + 12), fill=255)
    fade = 1.0 - _seg(p, 0.8, 1.0)
    lay = lay.point(lambda v: int(v * fade))
    out.paste(Image.new("RGB", (W, H), YELLOW), (0, 0), lay)
    out.paste(Image.new("RGB", (W, H), YELLOW), (0, 0), lay.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.6)))
    return out


# ------------------------------------------------------------------ сборка
_ST = {}


def _init(state):
    _ST.update(state)


def _frame(kind, p, st):
    return {"shtamp": _shtamp_frame, "ciferblat": _ciferblat_frame, "prozhektor": _prozhektor_frame, "domino": _domino_frame,
            "komok": _komok_frame, "steklo": _steklo_frame, "marshrut": _marshrut_frame}[kind](p, st)


def _one(arg):
    i, total, tf, kind, zoom, out_dir = arg
    if i < tf:
        im = _frame(kind, i / float(max(1, tf - 1)), _ST)
    else:
        q = (i - tf) / float(max(1, total - tf - 1))
        im = _zoom_frame(_ST["base"], W, H, 1.0 + zoom * _smootherstep(q))
    im.save(os.path.join(out_dir, "f_%05d.jpg" % i), quality=95)
    return i


def prepare(kind, A, B, seed=20261224):
    rnd = random.Random(seed)
    if A is None:
        A = _dark(B, 0.35, 6)
    st = {"A": A, "B": B}
    if kind == "shtamp":
        st["Bbig"] = _cover(B, W, H, headroom=1.06)
    if kind == "komok":
        st["cells"] = [(gx, gy, rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.45, 1.0)) for gx in range(6) for gy in range(4)]
        st["krnd"] = rnd
    if kind == "steklo":
        ix, iy = W * 0.56, H * 0.44
        st["impact"] = (ix, iy)
        S, Rn = 14, 4                                  # секторов и колец
        Rmax = math.hypot(W, H) * 0.75
        radii = [0.0] + [Rmax * (k / Rn) ** 1.6 for k in range(1, Rn + 1)]
        angs = [k * 2 * math.pi / S + rnd.uniform(-0.12, 0.12) for k in range(S)]
        jag = {(k, r): rnd.uniform(0.85, 1.15) for k in range(S + 1) for r in range(Rn + 1)}
        shards = []
        for k in range(S):
            a0, a1 = angs[k], angs[(k + 1) % S] + (2 * math.pi if k == S - 1 else 0)
            for r in range(Rn):
                r0, r1 = radii[r], radii[r + 1]
                j00, j01, j10, j11 = jag[(k, r)], jag[(k, r + 1)], jag[(k + 1, r)], jag[(k + 1, r + 1)]
                am = (a0 + a1) / 2
                poly = [(ix + r0 * j00 * math.cos(a0), iy + r0 * j00 * math.sin(a0)),
                        (ix + r1 * j01 * math.cos(a0), iy + r1 * j01 * math.sin(a0)),
                        (ix + r1 * rnd.uniform(0.9, 1.1) * math.cos(am), iy + r1 * rnd.uniform(0.9, 1.1) * math.sin(am)),
                        (ix + r1 * j11 * math.cos(a1), iy + r1 * j11 * math.sin(a1)),
                        (ix + r0 * j10 * math.cos(a1), iy + r0 * j10 * math.sin(a1))]
                shards.append((poly, (r + 0.5) / Rn, rnd.randint(0, 1000)))
        st["shards"] = shards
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
    ap.add_argument("--kind", default="shtamp", choices=KINDS)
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
    tmp = tempfile.mkdtemp(prefix="fx7_")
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
