#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Предметы фильма «Эдгар Кейси 2027»: страница стенограммы чтения (машинопись по подлинному тексту базы A.R.E.),
стена карточек (D6), голос Кейси кривой звука (окно оригинала), счётчик чтений, титр.

Всё нарисованное — явная графика по подлинному тексту: страница набирается моноширинным шрифтом из слов чтения,
подпись честная («чтение 3976-29 · 22 июня 1944 · текст по базе A.R.E.»). Чужой материал на экране без подписи не идёт.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C
import fx
import vfx as V
from core import W, H, SS
from vfx import SAFE_X, SAFE_Y, word, label, red_line, black

HERE = os.path.dirname(os.path.abspath(__file__))

# ─────────────────────────── подлинные тексты чтений (сверены 04.12, CHECK_text_v1.md) ───────────────────────────
R29_HEAD = ["READING 3976-29",
            "",
            "This Psychic Reading given by Edgar Cayce at the office of",
            "the Association, Arctic Crescent, Virginia Beach, Va., this",
            "22nd day of June, 1944, before the Thirteenth Annual Congress",
            "of the Association, in accordance with request made by those",
            "present.",
            "",
            "Present: Edgar Cayce; Gertrude Cayce, Conductor; Gladys Davis and",
            "Mildred Tansey, Stenos.",
            "",
            "Time: 3:30 P. M."]
R29_RUSSIA = ["What then of nations?  In Russia there comes the hope of the",
              "world, not as that sometimes termed of the Communistic, of the",
              "Bolshevistic; no.  But freedom, freedom! that each man",
              "will live for his fellow man!  The principle has been born.",
              "It will take years for it to be crystallized, but out of",
              "Russia comes again the hope of the world.  Guided by what?",
              "That friendship with the nation that hath even set on its",
              "present monetary unit \"In God We Trust.\""]
R29_SINS = ["...America may boast, but rather is that principle being",
            "forgotten when such is the case, and that is the sin of America.",
            "",
            "So in England, from whence have come the ideas - not ideals",
            "- ideas of being just a little bit better than the other",
            "fellow. ... That has been, that is, the sin of England.",
            "",
            "As in France, to which this principle first appealed,",
            "to which then came that which was the gratifying of the",
            "desires of the body - that is the sin of France.",
            "",
            "The sin of China?  Yea, there is the quietude that will not",
            "be turned aside, saving itself by the slow growth."]
R29_Q = ["GC: It has been indicated through this channel that much",
         "might be given regarding what the vibrations of nations,",
         "as individuals, might mean.  You will give such information",
         "concerning these vibrations and their relations to the spirit",
         "of the various nations, particularly in connection with the",
         "seven sins and twelve virtues in the human family, which will",
         "be helpful to us as an organization and as individuals in our",
         "attempt to be channels of blessing to our fellow men."]
PAGE1 = R29_HEAD + ["", "TEXT", ""] + R29_Q          # шапка 0–11, TEXT 13, вопрос Гертруды с 15
PAGE_R = ["", "", ""] + R29_RUSSIA                   # строки о России с 3 (3 … 10)
PAGE_S = ["", ""] + R29_SINS                         # грехи народов с 2: Америка 3 · Англия 7 · Франция 11 · Китай 13
CAP_R29 = ("чтение 3976-29", "22 июня 1944", "текст по базе A.R.E. · набор наш")
TITLE_1 = "БУДУЩЕЕ ПУТИНА И РОССИИ 2027"
TITLE_2 = "что сказал «спящий пророк» Эдгар Кейси"

# ─────────────────────────── страница стенограммы: машинопись ───────────────────────────
_pg = {}
PAGE_W, PAGE_H = 1240, 1600          # лист в px (пропорция письма 8,5×11)
MONO_PX = 26
LINE_H = 40


def page(lines, size=(PAGE_W, PAGE_H), top=120, left=110, px=MONO_PX, lh=LINE_H, seed=4, key=None):
    """лист бумаги с машинописью; возвращает (RGB-картинка, список рамок строк (x0,y0,x1,y1) в px листа)"""
    k = key or (tuple(lines), size, top, left, px, lh)
    if k in _pg:
        return _pg[k]
    w, h = size
    im = C.paper(w, h, seed=seed, tone=(214, 205, 186), dark=0.0)
    d = ImageDraw.Draw(im)
    f = C.font("mono", px)
    boxes = []
    y = top
    rng = np.random.default_rng(seed)
    for ln in lines:
        if ln:
            # лёгкий «машинописный» разброс: ±1 px по строке, чуть разная плотность чернил
            dy = int(rng.integers(-1, 2))
            ink = tuple(int(v + rng.integers(-6, 7)) for v in (36, 33, 31))
            d.text((left, y + dy), ln, font=f, fill=ink)
            tw = d.textlength(ln, font=f)
            boxes.append((left, y, left + tw, y + px * 1.25))
        else:
            boxes.append(None)
        y += lh
    # лёгкая неровность оттиска: размытие + шум
    arr = np.asarray(im, np.float32)
    n = np.asarray(C.noise(w, h, seed + 11, 2.0), np.float32)[:, :, None] / 255.0
    arr = arr * (0.94 + 0.08 * n)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    _pg[k] = (im, boxes)
    return _pg[k]


def _sub_box(lines, li, substr):
    """рамка подстроки substr в строке li (px листа) — моноширинный набор, ширина по шрифту"""
    ln = lines[li]
    i = ln.find(substr)
    if i < 0:
        i, substr = 0, ln
    d = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    f = C.font("mono", MONO_PX)
    x0 = 110 + d.textlength(ln[:i], font=f)
    x1 = x0 + d.textlength(substr, font=f)
    y0 = 120 + li * LINE_H
    return (x0, y0, x1, y0 + MONO_PX * 1.25)


def page_view(lines, cy, scale, marks=(), focus=None, t=0.0, light=1.0, drift=(0.0, 0.0), key=None):
    """лист на тёмном фоне: показан участок вокруг строки cy (индекс, можно дробный), масштаб scale (px кадра на px листа);
    marks — [(строка, подстрока, k)] красное подчёркивание подстроки, растёт по k; focus — (строка, подстрока) — центр
    по горизонтали на ней (иначе середина листа); drift — медленный сдвиг камеры в px листа. Возвращает RGB-кадр."""
    im, boxes = page(lines, key=key)
    pw, ph = im.size
    vw, vh = W / scale, H / scale
    yc = 120 + cy * LINE_H + MONO_PX * 0.6 + drift[1]
    xc = pw / 2 + drift[0]
    if focus:
        b = _sub_box(lines, *focus)
        xc = (b[0] + b[2]) / 2 + drift[0]
    x0 = min(max(0, xc - vw / 2), max(0, pw - vw))
    y0 = min(max(0, yc - vh / 2), max(0, ph - vh))
    crop = im.crop((int(x0), int(y0), int(x0 + vw) + 1, int(y0 + vh) + 1)).resize((W, H), Image.LANCZOS)
    arr = np.asarray(crop, np.float32) * (0.95 * light)
    arr[:, :, 2] *= 0.93
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    out = C.vignette(out, 0.4)
    lays = []
    for li, sub, k in marks:
        if k <= 0:
            continue
        b = _sub_box(lines, li, sub)
        fx0, fx1 = (b[0] - x0) * scale, (b[2] - x0) * scale
        fy = (b[3] - y0) * scale - 2
        lays.append(red_line(k, fx0 - 6, fx1 + 6, fy, max(3, int(scale * 3.2)), a=235))
    return C.over(out, *lays).convert("RGB")


def page_card_img(lines, size=(620, 800), key=None):
    """карточка-уменьшение листа для стены (RGB)"""
    im, _ = page(lines, key=key)
    return im.resize(size, Image.LANCZOS)


# ─────────────────────────── стена карточек (D6) ───────────────────────────
_wall = {}


def wall(seed=3):
    """тёмная стена: графит с лёгкой фактурой и пятном света сверху"""
    if seed in _wall:
        return _wall[seed]
    im = C.paper(W, H, seed=seed, tone=(28, 28, 32), dark=0.0)
    arr = np.asarray(im, np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    light = np.exp(-(((xx - W * 0.5) / (W * 0.62)) ** 2 + ((yy - H * 0.25) / (H * 0.9)) ** 2))
    arr = arr * (0.55 + 0.75 * light[:, :, None])
    _wall[seed] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    return _wall[seed]


# пять карточек: центры и наклоны (стена А1–А8; №1 слева сверху, дальше по часовой)
CARDS = {1: (430, 400, -2.5), 2: (960, 380, 1.8), 3: (1490, 410, -1.2), 4: (640, 790, 2.2), 5: (1280, 800, -1.9)}
CARD_SIZE = (400, 500)


def pin(d, x, y, a=255):
    s = SS
    d.ellipse([(x - 9) * s, (y - 9) * s, (x + 9) * s, (y + 9) * s], fill=(190, 40, 36, a))
    d.ellipse([(x - 4) * s, (y - 6) * s, (x + 1) * s, (y - 1) * s], fill=(255, 200, 200, int(a * 0.8)))


def card_on_wall(img, n, k, card_img=None, label_text=None, label_k=None, a=1.0):
    """карточка №n ложится на стену: падает сверху с поворотом, встаёт, кнопка"""
    if k <= 0:
        return img
    cx, cy, rot = CARDS[n]
    kk = C.out_cubic(k)
    w, h = CARD_SIZE
    card = card_img if card_img is not None else Image.new("RGB", (w, h), (214, 205, 186))
    card = card.resize((w, h), Image.LANCZOS)
    lay = V.card_layer(card, cx, cy - (1 - kk) * 120, scale=1.0 + 0.12 * (1 - kk), rot=rot + (1 - kk) * 9.0, a=C.clamp(k * 2) * a)
    out = C.over(img, lay)
    if k >= 0.85:
        pl = C.layer()
        pin(ImageDraw.Draw(pl), cx + int(math.sin(math.radians(rot)) * h / 2 * 0), cy - h / 2 + 14, int(255 * C.clamp((k - 0.85) / 0.15) * a))
        out = C.over(out, C.done(pl))
    if label_text and (label_k or 0) > 0:
        out = C.over(out, label(label_text, label_k, cy + h / 2 + 46, 26, C.GREY_L, x=cx, track=0.3))
    return out.convert("RGB")


def empty_slots(img, ks, a=0.9):
    """контуры пустых мест под карточки (пунктир) — «соберём всё»"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    w, h = CARD_SIZE
    for n, k in ks.items():
        if k <= 0:
            continue
        cx, cy, _ = CARDS[n]
        al = int(255 * a * C.clamp(k))
        x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
        per = 2 * (w + h)
        left = per * C.out_cubic(k)
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        for i in range(4):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            L = abs(bx - ax) + abs(by - ay)
            if left <= 0:
                break
            f = min(1.0, left / L)
            ex, ey = ax + (bx - ax) * f, ay + (by - ay) * f
            # пунктир
            segs = int(L * f / 18)
            for j in range(segs):
                ta, tb = j / max(1, segs) * f, (j + 0.55) / max(1, segs) * f
                d.line([((ax + (bx - ax) * ta) * s, (ay + (by - ay) * ta) * s), ((ax + (bx - ax) * tb) * s, (ay + (by - ay) * tb) * s)],
                       fill=(182, 182, 188, al), width=3 * s)
            left -= L
        f2 = C.font("head_l", 34 * s)
        d.text((cx * s, cy * s), "№%d" % n, font=f2, fill=(160, 160, 166, int(al * 0.9)), anchor="mm")
    return C.over(img, C.done(lay)).convert("RGB")


# ─────────────────────────── голос Кейси: кривая звука (окно оригинала) ───────────────────────────
CAYCE = "audio/cayce_442-2.m4a"       # A.R.E. 2008 (YouTube oeQ6qcZVs5E), фонограф 1934, чтение 442-2
HOOK_AT = 79.0                         # 01:19 — три секунды для хука (самый разборчивый участок записи)
VOICE_AT = 89.0                        # 01:29–01:45 — кусок для блока «Кто он»


def krivaya(tt, at, dur, y=H * 0.5, h=150, x0=SAFE_X + 40, x1=W - SAFE_X - 40, window=5.0, color=C.WHITE):
    env = V.envelope(CAYCE, at, dur)
    return V.oscillo([(env, 0.0, color)], tt, y, h, x0, x1, window=window)


# ─────────────────────────── счётчик чтений ───────────────────────────
def schet(value, k, label_top=None, label_bottom=None, cx=W / 2, cy=H / 2, px=240, color=C.WHITE, count_from=0):
    """число добегает (14 307), подпись сверху/снизу"""
    if k <= 0:
        return None
    s = C.layer()
    d = ImageDraw.Draw(s)
    kk = C.out_expo(C.clamp(k))
    cur = int(round(C.lerp(count_from, value, kk)))
    shown = "{:,}".format(cur).replace(",", " ")
    a = int(255 * C.clamp(k * 3))
    f = C.font("head", px * SS)
    C.tracked(d, cx * SS, (cy + px * 0.36) * SS, shown, f, color + (a,), 0.03, "ms")
    if label_top:
        C.tracked(d, cx * SS, (cy - px * 0.6) * SS, label_top.upper(), C.font("head_l", int(px * 0.16) * SS), C.GREY_L + (a,), 0.38, "ms")
    if label_bottom:
        C.tracked(d, cx * SS, (cy + px * 0.78) * SS, label_bottom.upper(), C.font("head_l", int(px * 0.14) * SS), C.GREY_L + (a,), 0.38, "ms")
    return C.done(s)


# ─────────────────────────── монета (явная плоская графика, не фото) ───────────────────────────
def coin(k, t, cx=W / 2, cy=H * 0.5, r=330):
    """круг монеты и надпись дугой IN GOD WE TRUST — честная графика, не снимок"""
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    kk = C.out_cubic(k)
    a = int(255 * C.clamp(k * 2))
    rr = r * (0.9 + 0.1 * kk)
    for i, (dr_, col, wd) in enumerate([(0, (200, 190, 160), 6), (-26, (160, 150, 124), 2)]):
        d.ellipse([(cx - rr - dr_) * s, (cy - rr - dr_) * s, (cx + rr + dr_) * s, (cy + rr + dr_) * s], outline=col + (a,), width=wd * s)
    # надпись дугой сверху
    text = "IN GOD WE TRUST"
    f = C.font("serif_b", 64 * s)
    n = len(text)
    span = math.radians(118)
    for i, ch in enumerate(text):
        ang = -math.pi / 2 - span / 2 + span * (i / (n - 1))
        px_, py_ = cx + (rr - 70) * math.cos(ang), cy + (rr - 70) * math.sin(ang)
        g = Image.new("RGBA", (120 * s, 120 * s), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((60 * s, 60 * s), ch, font=f, fill=(228, 220, 196, a), anchor="mm")
        g = g.rotate(-math.degrees(ang) - 90, Image.BICUBIC)
        lay.alpha_composite(g, (int(px_ * s - 60 * s), int(py_ * s - 60 * s)))
    out = C.done(lay)
    return out


# ─────────────────────────── ЭКРАН-КОНТЕЙНЕР (косая рамка из «Животных», доведённая) ───────────────────────────
# Плоскость 16:9 стоит в тёмном пространстве под углом к камере: скруглённые углы, двойная светлая кромка со свечением,
# плашка названия над верхним ребром, пол с перспективной сеткой и пятном света, тень и отражение в полу, вторая страница
# вдали в расфокусе (глубина), пыль в луче; камера подлетает (yaw и дистанция по времени). Всё — честная перспектива.
def _coeffs(dst, src):
    A = []
    for (X, Y), (x, y) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y])
        A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y])
    B = np.array([v for p in dst for v in p], np.float64)
    return np.linalg.solve(np.array(A, np.float64), B).tolist()


FCAM, SCAM = 1.9, 1120.0


def _project(pts3, yaw, pitch, dist, f=FCAM, cx=W / 2, cy=H / 2, S=SCAM, ox=0.0):
    """точки (x, y, z) → px кадра; yaw — поворот панели вокруг вертикали, pitch — наклон камеры, dist — удаление, ox — сдвиг по x"""
    cy_, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    out = []
    for x, y, z in pts3:
        x1, z1 = x * cy_ - z * sy_, x * sy_ + z * cy_
        x1 += ox
        y2, z2 = y * cp - z1 * sp, y * sp + z1 * cp
        d = max(0.05, dist + z2)
        out.append((cx + f * x1 / d * S, cy - f * y2 / d * S))
    return out


def _blur_fast(img, r):
    """размытие на половинном разрешении — вчетверо быстрее, на глаз то же"""
    w, h = img.size
    small = img.resize((w // 2, h // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r / 2))
    return small.resize((w, h), Image.BILINEAR)


def _rounded(img, r=26):
    """скруглённые углы картинки панели (RGBA)"""
    im = img.convert("RGBA")
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], radius=r, fill=255)
    im.putalpha(m)
    return im


def _warp(img, quad):
    cw, ch = img.size
    return img.transform((W, H), Image.PERSPECTIVE, _coeffs([(0, 0), (cw, 0), (cw, ch), (0, ch)], quad), Image.BICUBIC)


def _poly_layer(quad, color, width, blur=0.0, a=255):
    s = SS
    g = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    ImageDraw.Draw(g).polygon([(x * s, y * s) for x, y in quad], outline=color + (a,), width=max(1, int(width * s)))
    g = g.resize((W, H), Image.LANCZOS)
    return _blur_fast(g, blur) if blur > 0 else g


def floor_layer(t, pitch, dist, floor_y, a=1.0, grid=True):
    """пол под контейнером: пятно света и перспективная сетка, гаснущая вдаль"""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if grid:
        s = 1
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(g)
        P = lambda pts: _project(pts, 0.0, pitch, dist)
        for i in range(-10, 11):
            x = i * 0.42
            (x0, y0), (x1, y1) = P([(x, floor_y, -0.3), (x, floor_y, 7.0)])
            d.line([(x0, y0), (x1, y1)], fill=(200, 194, 178, int(62 * a)), width=1)
        for j in range(0, 18):
            z = -0.3 + j * 0.42
            (x0, y0), (x1, y1) = P([(-4.5, floor_y, z), (4.5, floor_y, z)])
            al = int(78 * a * (1 - j / 18) ** 1.2)
            d.line([(x0, y0), (x1, y1)], fill=(200, 194, 178, al), width=1)
        # сетка тает к горизонту
        (_, yh), = P([(0, floor_y, 7.0)])
        yy = np.arange(H, dtype=np.float32)
        fade = np.clip((yy - yh) / max(1.0, (H - yh) * 0.9), 0, 1) ** 0.9
        al = np.asarray(g.getchannel("A"), np.float32) * fade[:, None]
        g.putalpha(Image.fromarray(al.astype(np.uint8), "L"))
        lay.alpha_composite(g)
    # пятно света на полу под панелью
    (_, yf), = _project([(0, floor_y, 0)], 0.0, pitch, dist)
    q = 8
    yy, xx = np.mgrid[0:H // q, 0:W // q].astype(np.float32) * q
    pool = np.exp(-(((xx - W / 2) / (W * 0.30)) ** 2 + ((yy - yf) / (H * 0.13)) ** 2)) * 150 * a
    hq, wq = pool.shape
    pl = Image.fromarray(np.dstack([np.full((hq, wq), 214, np.uint8), np.full((hq, wq), 204, np.uint8), np.full((hq, wq), 180, np.uint8),
                                    np.clip(pool, 0, 255).astype(np.uint8)]), "RGBA").resize((W, H), Image.BILINEAR)
    lay.alpha_composite(pl)
    return lay


def dust_layer(t, n=70, seed=11, a=1.0):
    """пыль в луче: мягкие точки медленно плывут вверх, мерцают"""
    rng = np.random.default_rng(seed)
    xs, ys, rs, ph = rng.random(n), rng.random(n), rng.random(n), rng.random(n)
    s = 1
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    for i in range(n):
        x = (xs[i] + 0.012 * math.sin(t * 0.37 + ph[i] * 6.3)) * W
        y = ((ys[i] - t * 0.009 * (0.5 + rs[i])) % 1.0) * H
        r = (1.0 + 2.2 * rs[i]) * s
        al = int(a * (70 + 90 * (0.5 + 0.5 * math.sin(t * 1.3 + ph[i] * 9.0))) * (0.4 + 0.6 * rs[i]))
        d.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=(226, 218, 196, al))
    return g.filter(ImageFilter.GaussianBlur(0.7))


def panel3d(img, t, yaw=18.0, pitch=4.0, dist=2.35, title=None, sub=None, a=1.0, reflect=0.26, rim=1.0,
            w=1.6, h=0.9, floor_y=-0.56, ox=0.0, shadow=True, specular=True, cy=H * 0.545):
    """img — картинка панели (кладётся как 16:9). RGBA-слой: тень, отражение, панель, кромка, плашка."""
    dist = max(dist, 2.62)
    P = lambda pts: _project(pts, yaw, pitch, dist, cy=cy, ox=ox)
    quad = P([(-w / 2, h / 2, 0), (w / 2, h / 2, 0), (w / 2, -h / 2, 0), (-w / 2, -h / 2, 0)])
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    card = _rounded(img, 18)
    if specular:
        # блик: мягкий светлый градиент по верхнему левому краю и лёгкое затемнение к правому нижнему
        cw, ch = card.size
        yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
        spec = 1.0 + 0.10 * np.exp(-(((xx - cw * 0.18) / (cw * 0.45)) ** 2 + ((yy - ch * 0.1) / (ch * 0.5)) ** 2)) - 0.07 * (xx / cw) * (yy / ch)
        arr = np.asarray(card, np.float32)
        arr[:, :, :3] = np.clip(arr[:, :, :3] * spec[:, :, None], 0, 255)
        card = Image.fromarray(arr.astype(np.uint8), "RGBA")
    # тень на полу
    if shadow:
        sq = P([(-w / 2 - 0.05, floor_y, -0.02), (w / 2 + 0.05, floor_y, -0.02), (w / 2 + 0.1, floor_y, 0.35), (-w / 2 - 0.1, floor_y, 0.35)])
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).polygon(sq, fill=(0, 0, 0, int(150 * a)))
        lay.alpha_composite(_blur_fast(sh, 18))
    # отражение
    if reflect > 0:
        yr = 2 * floor_y
        rq = P([(-w / 2, yr - h / 2, 0), (w / 2, yr - h / 2, 0), (w / 2, yr + h / 2, 0), (-w / 2, yr + h / 2, 0)])
        rl = _warp(card.transpose(Image.FLIP_TOP_BOTTOM), rq)
        top, bot = min(p[1] for p in rq), max(p[1] for p in rq)
        grad = np.clip(1 - (np.arange(H) - top) / max(1, (bot - top) * 0.75), 0, 1) ** 1.5
        al = np.asarray(rl.getchannel("A"), np.float32) * grad[:, None] * reflect * a
        rl.putalpha(Image.fromarray(np.clip(al, 0, 255).astype(np.uint8), "L"))
        lay.alpha_composite(_blur_fast(rl, 3.0))
    # кромка: широкое свечение + тонкая линия
    if rim > 0:
        lay.alpha_composite(_poly_layer(quad, (232, 220, 190), 7, blur=12, a=int(120 * a * rim)))
        lay.alpha_composite(_poly_layer(quad, (232, 220, 190), 3, blur=3, a=int(110 * a * rim)))
    pan = _warp(card, quad)
    lay.alpha_composite(C.alpha(pan, a) if a < 1 else pan)
    if rim > 0:
        lay.alpha_composite(_poly_layer(quad, (242, 236, 218), 1.5, a=int(230 * a * rim)))
    # плашка названия над верхним ребром, в той же плоскости
    if title:
        ph, gap = 0.095, 0.022
        pw_, ph_ = 1300, 95
        plate = Image.new("RGBA", (pw_, ph_), (0, 0, 0, 0))
        dp = ImageDraw.Draw(plate)
        dp.rounded_rectangle([0, 0, pw_, ph_], radius=10, fill=(16, 16, 19, 240))
        dp.rectangle([0, ph_ - 4, pw_, ph_], fill=(204, 34, 30, 255))
        fnt = C.font("head", 46)
        dp.text((34, ph_ * 0.5 - 2), title.upper(), font=fnt, fill=(240, 238, 234, 255), anchor="lm")
        if sub:
            dp.text((34 + dp.textlength(title.upper(), font=fnt) + 28, ph_ * 0.5 - 1), sub.upper(), font=C.font("head_l", 28), fill=(206, 206, 210, 255), anchor="lm")
        # плашка — 62% ширины панели, прижата к левому краю
        pwid = w * 0.62
        pq = P([(-w / 2, h / 2 + gap + ph, 0), (-w / 2 + pwid, h / 2 + gap + ph, 0), (-w / 2 + pwid, h / 2 + gap, 0), (-w / 2, h / 2 + gap, 0)])
        pl = _warp(plate, pq)
        lay.alpha_composite(C.alpha(pl, a) if a < 1 else pl)
    return lay


def space_bg(t, d, seed=5):
    """тёмное пространство: графит с фактурой, свет сверху, пол чуть светлее"""
    key = ("space", seed)
    if key not in _wall:
        im = C.paper(W, H, seed=seed, tone=(15, 15, 19), dark=0.0)
        arr = np.asarray(im, np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        top = np.exp(-(((xx - W * 0.5) / (W * 0.6)) ** 2 + ((yy - H * 0.05) / (H * 0.8)) ** 2))
        floor = np.clip((yy - H * 0.6) / (H * 0.4), 0, 1) ** 1.4 * np.exp(-((xx - W * 0.5) / (W * 0.5)) ** 2)
        beam = np.exp(-(((xx - W * 0.25 - (yy / H) * W * 0.25) / (W * 0.13)) ** 2)) * np.clip(1 - yy / H, 0, 1) ** 1.2
        arr = arr * (0.45 + 1.0 * top[:, :, None]) + 22.0 * floor[:, :, None] + 20.0 * beam[:, :, None]
        _wall[key] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    return C.kb(_wall[key], t / max(d, 0.1), 0.02, 0.5, 0.5)


def page_flat(lines, cy, scale, marks=(), drift=(0.0, 0.0), key=None, size=(1600, 900)):
    """картинка страницы для контейнера: участок листа размером size, подчёркивания красным"""
    im, boxes = page(lines, key=key)
    pw, ph = im.size
    vw, vh = size[0] / scale, size[1] / scale
    yc = 120 + cy * LINE_H + MONO_PX * 0.6 + drift[1]
    # окно по горизонтали — от левого поля листа (текст начинается с 110 px), не от центра
    x0 = min(max(0, 70 + drift[0]), max(0, pw - vw))
    y0 = min(max(0, yc - vh / 2), max(0, ph - vh))
    crop = im.crop((int(x0), int(y0), int(x0 + vw) + 1, int(y0 + vh) + 1)).resize(size, Image.LANCZOS)
    arr = np.asarray(crop, np.float32) * 0.97
    arr[:, :, 2] *= 0.93
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(out)
    for li, sub, k in marks:
        if k <= 0:
            continue
        b = _sub_box(lines, li, sub)
        fx0, fx1 = (b[0] - x0) * scale, (b[2] - x0) * scale
        fy = (b[3] - y0) * scale - 2
        d.rectangle([fx0 - 6, fy, fx0 - 6 + (fx1 - fx0 + 12) * C.out_cubic(k), fy + max(3, int(scale * 3.2))], fill=(204, 34, 30, 235))
    return out


# ─────────────────────────── 3D-контейнер (Three.js, облако): экспорт спецификаций и подмена фона ───────────────────────────
CUR_SID = None            # выставляют shard.py / proby / trid/export.py
# геометрия 3D-экрана (Нострадамус, 05.12): экран чуть меньше и выше в кадре — под ним видна полоса зеркального пола с отражением
PW3D, PH3D, CY3D = 1.42, 0.80, H * 0.42
FLOOR3D = -PH3D / 2 - 0.006    # экран стоит НА полу: отражение начинается от нижней кромки рамки (его слово 05.12)
_vid3d = {}


def _trid_key(title, sub):
    import hashlib
    return hashlib.md5(("%s|%s|%s" % (CUR_SID, title or "", sub or "")).encode("utf-8")).hexdigest()[:8]


def _trid_export(key, d, fly, title, sub, face, back_img, k_in):
    """режим KINO_3D_EXPORT: сохранить текстуры и спецификацию для рендера Three.js"""
    out = os.path.join(os.environ["KINO_3D_EXPORT"], key)
    if os.path.exists(os.path.join(out, "spec.json")):
        return
    os.makedirs(out, exist_ok=True)
    face.convert("RGB").save(os.path.join(out, "face.png"))
    if back_img is not None:
        _blur_fast(back_img.convert("RGBA"), 2.0).convert("RGB").save(os.path.join(out, "back.png"))
    import json as _json
    spec = {"sid": CUR_SID, "key": key, "dur": round(float(d), 3), "fps": C.FPS, "fly": [float(x) for x in fly], "pitch": 3.0,
            "w": PW3D, "h": PH3D, "floor_y": FLOOR3D, "cy_px": CY3D, "title": title, "sub": sub,
            "face": "face.png", "back": "back.png" if back_img is not None else None,
            "ox_back": (1.35 if fly[0] >= 0 else -1.35), "fade_in": 0.6 if k_in < 1.0 else 0.0}
    _json.dump(spec, open(os.path.join(out, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _trid_video(key):
    """видео 3D-пространства для контейнера, если оно посчитано (archiv/video/3d_<key>.mp4), иначе None"""
    if os.environ.get("KINO_3D_EXPORT") or os.environ.get("KINO_NO_3D"):
        return None
    if key not in _vid3d:
        p = C.apath("3d_%s.mp4" % key)
        _vid3d[key] = C.Vid("3d_%s.mp4" % key, 0.0) if os.path.exists(p) else None
    return _vid3d[key]


def _trid_compose(vid, pg, t, yaw, pitch, dist, k_in):
    """кадр 3D-пространства + живая страница (с подчёркиваниями) в тот же четырёхугольник, что считала камера Three.js"""
    base = vid.at(t)
    face = panel3d(pg, t, yaw=yaw, pitch=pitch, dist=dist, title=None, a=C.clamp(k_in), reflect=0.0, rim=0.0, shadow=False, specular=False, w=PW3D, h=PH3D, cy=CY3D)
    return C.vignette(C.over(base, face).convert("RGB"), 0.3)


def page_panel(lines, cy, scale, t, d, marks=(), key=None, title="чтение 3976-29", sub="22 июня 1944",
               fly=(26.0, 3.0, 9.0, 2.6), k_in=1.0, drift=(0.0, 0.0), size=(1600, 900), back=None, back_key=None):
    """страница в контейнере с подлётом камеры: fly=(yaw0, dist0, yaw1, dist1) за время d; k_in — появление;
    back — строки второй страницы вдали (глубина), в расфокусе"""
    u = C.smoother(C.clamp(t / max(d, 0.1)))
    yaw = C.lerp(fly[0], fly[2], u)
    dist = C.lerp(fly[1], fly[3], u)
    pitch = 3.0
    pg = page_flat(lines, cy, scale, marks, drift=drift, key=key, size=size)
    tk = _trid_key(title, sub)
    if os.environ.get("KINO_3D_EXPORT"):
        _trid_export(tk, d, fly, title, sub, page_flat(lines, cy, scale, (), drift=drift, key=key, size=size),
                     page_flat(back, 6.0, 1.3, key=back_key, size=(800, 450)) if back else None, k_in)
    v3 = _trid_video(tk)
    if v3 is not None:
        return _trid_compose(v3, pg, t, yaw, pitch, dist, k_in)
    img = space_bg(t, d)
    lays = [floor_layer(t, pitch, dist, -0.56, a=C.clamp(k_in))]
    if back:
        bp = page_flat(back, 6.0, 1.3, key=back_key, size=(800, 450))
        bl = panel3d(bp, t, yaw=yaw * 0.6, pitch=pitch, dist=dist + 2.6, a=0.42 * C.clamp(k_in), reflect=0.0, rim=0.5, ox=(1.35 if fly[0] >= 0 else -1.35), shadow=False, specular=False)
        lays.append(_blur_fast(bl, 7.0))
    lays.append(panel3d(pg, t, yaw=yaw, pitch=pitch, dist=dist, title=title, sub=sub, a=C.clamp(k_in)))
    lays.append(dust_layer(t, a=0.8 * C.clamp(k_in)))
    out = C.over(img, *lays).convert("RGB")
    return C.vignette(out, 0.3)


# ─────────────────────────── стена: карточки-призраки того, что ляжет дальше (его замечание 04.12: «пусто, слабо») ───────────────────────────
R10_HEAD = ["READING 3976-10",
            "",
            "This Psychic Reading given by Edgar Cayce at his office,",
            "105th St. & Ocean, Virginia Beach, Va., this 8th day of",
            "February, 1932, in accordance with request made by [943]",
            "and [2119], Active Members of the Ass'n for Research &",
            "Enlightenment, Inc.",
            "",
            "Present: Edgar Cayce; Gertrude Cayce, Conductor; Gladys Davis, Steno."]
_gh = {}


def _fit_card(im, size=CARD_SIZE):
    """картинка в размер карточки с обрезкой по центру верха"""
    w, h = size
    r = max(w / im.size[0], h / im.size[1])
    im = im.resize((max(1, int(im.size[0] * r)), max(1, int(im.size[1] * r))), Image.LANCZOS)
    x0 = (im.size[0] - w) // 2
    return im.crop((x0, 0, x0 + w, h))


def ghost_cards():
    """пять настоящих материалов стены: страница 3976-29, страница 3976-10 (1932), карта Сибири, обложка RAND, Сфинкс LOC"""
    if "cards" in _gh:
        return _gh["cards"]
    import karta as K
    cards = {}
    cards[1] = page_card_img(PAGE1, CARD_SIZE, key="p1")
    cards[2] = page_card_img(R10_HEAD + ["", "TEXT"], CARD_SIZE, key="p10")
    ok = K.Okno(lon=(28.0, 142.0), lat=(41.0, 76.0))
    mp = K.base(ok, hot="Russia", size=(W, H))
    mp = Image.fromarray(np.clip(np.asarray(mp, np.float32) * 2.1 + 20, 0, 255).astype(np.uint8), "RGB")
    cards[3] = _fit_card(mp.crop((W // 2 - 420, H // 2 - 500, W // 2 + 420, H // 2 + 500)))
    cards[4] = _fit_card(C.foto("rand_cover.png"))
    sph = C.foto("sphinx_loc_17964.jpg")
    sph = Image.fromarray(np.clip(np.asarray(sph, np.float32) * 1.25 + 10, 0, 255).astype(np.uint8), "RGB")
    cards[5] = _fit_card(sph.crop((int(sph.size[0] * 0.15), 0, int(sph.size[0] * 0.85), sph.size[1])))
    _gh["cards"] = cards
    return cards


def ghost_layer(ks, blur=6.0, tone=0.55, a=0.75):
    """карточки-призраки на стене: в расфокусе и полутоне, проявляются по ks[n]"""
    key = ("ghost2", tuple(round(ks.get(n, 0), 2) for n in range(1, 6)), blur, tone, a)
    if key in _gh:
        return _gh[key]
    cards = ghost_cards_v2()   # набор по тексту А9: надежда · лидер · война · смена власти · Сфинкс
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for n in range(1, 6):
        k = ks.get(n, 0.0)
        if k <= 0:
            continue
        cx, cy, rot = CARDS[n]
        kk = C.out_cubic(k)
        im = cards[n].convert("L").convert("RGB")
        arr = np.asarray(im, np.float32) * tone
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        cl = V.card_layer(im, cx, cy + (1 - kk) * 30, scale=1.0, rot=rot, a=a * C.clamp(k * 2), shadow=True)
        if blur > 0:
            cl = _blur_fast(cl, blur)
        lay.alpha_composite(cl)
    _gh[key] = lay
    return lay


def thread_layer(k, color=C.RED, width=4):
    """красная нить по карточкам 1→2→3→5→4→1 и к центру; k — доля пройденного пути"""
    if k <= 0:
        return None
    pts = [CARDS[n][:2] for n in (1, 2, 3, 5, 4, 1)]
    total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    left = total * C.clamp(k)
    s = SS
    g = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.dist(a, b)
        if left <= 0:
            break
        f = min(1.0, left / L)
        e = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
        d.line([(a[0] * s, a[1] * s), (e[0] * s, e[1] * s)], fill=color + (230,), width=width * s)
        d.ellipse([(a[0] - 7) * s, (a[1] - 7) * s, (a[0] + 7) * s, (a[1] + 7) * s], fill=color + (255,))
        left -= L
    return g.resize((W, H), Image.LANCZOS)


PORTRETY = {"studio": ("cayce_1910.jpg", "Эдгар Кейси, около 1910"),
            "nyt": ("cayce_nyt_1910.jpg", "Эдгар Кейси · «Нью-Йорк Таймс», 1910"),
            "face": ("cayce_1910_face.jpg", "Эдгар Кейси · 1910, фрагмент"),
            "molodoy": ("cayce_molodoy.jpg", "Эдгар Кейси, около 1903"),
            "kushetka": ("cayce_kushetka.jpg", "Эдгар Кейси на кушетке, 1930-е"),
            "studiya": ("cayce_fotostudiya.jpg", "Кейси в своей фотостудии"),
            "gertruda": ("gertruda.jpg", "Гертруда Кейси, около 1903")}


def portret_center(k, t, cx=W / 2, cy=H * 0.56, h=560, a=1.0, who="studio"):
    """портрет Кейси — фотоотпечаток с подписью (приём Верицы); who — какой снимок (его слово 04.12: не один и тот же подряд)"""
    if k <= 0:
        return None
    key = ("portret", h, who)
    if key not in _gh:
        fname, cap_txt = PORTRETY[who]
        im = C.foto(fname).convert("RGB") if who == "face" else C.foto(fname).convert("L").convert("RGB")
        r = h / im.size[1]
        im = im.resize((int(im.size[0] * r), h), Image.LANCZOS)
        w = im.size[0] + 44
        card = Image.new("RGB", (w, h + 44 + 56), (232, 226, 212))
        card.paste(im, (22, 22))
        d = ImageDraw.Draw(card)
        px = 26
        while px > 12 and d.textlength(cap_txt, font=C.font("serif_i", px)) > w - 24:   # его слово 04.12: подпись не влезала в узкую карточку
            px -= 1
        d.text((w / 2, h + 44 + 22), cap_txt, font=C.font("serif_i", px), fill=(60, 56, 52), anchor="mm")
        _gh[key] = card
    card = _gh[key]
    kk = C.out_cubic(k)
    return V.card_layer(card, cx, cy + (1 - kk) * 40, scale=0.94 + 0.06 * kk, rot=-1.5, a=a * C.clamp(k * 2), shadow=True)


def coin_photo(size=900):
    """фото монеты (вырезка с прозрачным фоном) → RGBA нужного размера с мягкой тенью по краю и тёплым светом"""
    key = ("coin", size)
    if key not in _gh:
        im = Image.open(C.apath("coin_dime_1943.png")).convert("RGBA")
        im = im.resize((size, size), Image.LANCZOS)
        arr = np.asarray(im, np.float32)
        # тёплый свет слева сверху, мягкая тень справа снизу
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
        lt = 1.0 + 0.14 * np.exp(-(((xx - 0.3) / 0.5) ** 2 + ((yy - 0.25) / 0.5) ** 2)) - 0.10 * np.clip((xx + yy - 1.1), 0, 1)
        arr[:, :, :3] = np.clip(arr[:, :, :3] * lt[:, :, None], 0, 255)
        im = Image.fromarray(arr.astype(np.uint8), "RGBA")
        sh = Image.new("RGBA", (size + 80, size + 80), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([40, 60, size + 40, size + 70], fill=(0, 0, 0, 150))
        sh = sh.filter(ImageFilter.GaussianBlur(22))
        out = Image.new("RGBA", (size + 80, size + 80), (0, 0, 0, 0))
        out.alpha_composite(sh)
        out.alpha_composite(im, (40, 40))
        _gh[key] = out
    return _gh[key]


# ─────────────────────────── второй отрезок: страницы других чтений, карты, фотокарточки ───────────────────────────
R10_PAGE = R10_HEAD + ["", "TEXT", "",
                       "(Q) What should be the attitude of so-called capitalist",
                       "nations toward Russia?",
                       "(A) On Russia's religious development will come the greater",
                       "hope of the world.  Then that one, or group, that is the",
                       "closer in its relationships, may fare the better in the",
                       "gradual changes and final settlement of conditions as to",
                       "the rule of the world.",
                       "",
                       "...As for those of raw resources, Russia surpasses all",
                       "other nations.  As for abilities for development of same,",
                       "those in the United States are the farthest ahead."]
# индексы: шапка 0–8, TEXT 10, вопрос 12–13, ответ 14–18, сырьё 20–22
R8_PAGE = ["READING 3976-8",
           "",
           "This psychic reading given by Edgar Cayce at his office,",
           "105th St. & Ocean, Va. Beach, Va., this 15th day of January,",
           "1932, in accordance with request made by those present...",
           "",
           "(Q) What can be expected in the trend of events in the",
           "political and economic conditions in Europe?",
           "(A) Europe is as a house broken up.  Some years ago there",
           "was the experience of a mighty peoples being overridden for",
           "the gratification and satisfaction of a few, IRRESPECTIVE of",
           "any other man's right.  That peoples are going through the",
           "experience of being born again, and is the thorn in the flesh",
           "to many a political and financial nation in Europe, in the",
           "world...",
           "",
           "(Q) What is the name of that nation referred to?",
           "(A) Russia!"]
# индексы: house broken up 8, born again 11–12, thorn 12–13, вопрос 16, Russia! 17
R26_PAGE = ["READING 3976-26",
            "",
            "This psychic reading given by Edgar Cayce at the home of Mr.",
            "and Mrs. Milton W. Harrison, 56 Highland Circle, Bronxville,",
            "New York, this 28th day of April, 1941, in accordance",
            "with request made by those present...",
            "",
            "Present: Edgar Cayce; Gertrude Cayce, Conductor; Gladys Davis, Steno.",
            "",
            "TEXT",
            "",
            "...Strifes will arise through the period.  Watch for them near",
            "Davis Strait in the attempts there for the keeping of the",
            "life line to a land open.  Watch for them in Libya and in",
            "Egypt, in Ankara and in Syria, through the straits about",
            "those areas above Australia, in the Indian Ocean and the",
            "Persian Gulf."]
# индексы: дата 4, Strifes 11, Libya/Egypt 13–14, Ankara/Syria 14, straits 14–16
CAP_R10 = ("чтение 3976-10", "8 февраля 1932", "текст по базе A.R.E. · набор наш")
CAP_R8 = ("чтение 3976-8", "15 января 1932", "текст по базе A.R.E. · набор наш")
CAP_R26 = ("чтение 3976-26", "28 апреля 1941", "текст по базе A.R.E. · набор наш")
CAP_SOUP = ("Чикаго · очередь за супом", "февраль 1931", "Национальный архив США · общественное достояние")
CAP_BANK = ("Нью-Йорк · толпа у банка", "1931", "Национальный архив США · общественное достояние")
CAP_BREAD = ("Нью-Йорк · очередь за хлебом", "Великая депрессия", "Национальный архив США · общественное достояние")
CAP_OCHERED = ("Очередь безработных · США", "начало 1930-х · кинохроника", "Национальный архив США · общественное достояние")
CAP_OCHERED2 = ("Безработные · США", "начало 1930-х · кинохроника", "Национальный архив США · общественное достояние")
CAP_ARMADA = ("Флот США идёт на манёвры", "февраль 1932 · Universal Newsreel", "archive.org · общественное достояние")
CAP_HHS = ("Москва · храм Христа Спасителя", "декабрь 1931", "Викисклад · общественное достояние")
CAP_HHS2 = ("Москва · снос храма", "1931 · фото Ильи Ильфа", "Викисклад · общественное достояние")
POD_PERESKAZ = "в пересказах"


def foto_card(name, k, t, cx=W / 2, cy=H * 0.5, w=1100, cap=None, bw=True, rot=0.0, rise=36):
    """слабое (мелкое) фото — только небольшим: отпечаток с белым полем и подписью, не на весь кадр"""
    if k <= 0:
        return None
    key = ("fc", name, w)
    if key not in _gh:
        im = C.foto(name)
        if bw:
            im = im.convert("L").convert("RGB")
        r = w / im.size[0]
        im = im.resize((w, int(im.size[1] * r)), Image.LANCZOS)
        card = Image.new("RGB", (w + 40, im.size[1] + 40 + (52 if cap else 0)), (232, 226, 212))
        card.paste(im, (20, 20))
        if cap:
            ImageDraw.Draw(card).text((card.size[0] / 2, im.size[1] + 40 + 18), cap, font=C.font("serif_i", 26), fill=(60, 56, 52), anchor="mm")
        _gh[key] = card
    card = _gh[key]
    kk = C.out_cubic(k)
    return V.card_layer(card, cx, cy + (1 - kk) * rise, scale=0.96 + 0.04 * kk, rot=rot, a=C.clamp(k * 2), shadow=True)


def three_pages(ks, dim=1.0):
    """три страницы чтений в ряд (3976-29 · 3976-10 · 3976-8) с подписями; ks — появление каждой"""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    items = [(PAGE1, "p1", "3976-29 · 22 июня 1944"), (R10_PAGE, "p10f", "3976-10 · 8 февраля 1932"), (R8_PAGE, "p8", "3976-8 · 15 января 1932")]
    xs = [W * 0.24, W * 0.5, W * 0.76]
    for (lines, key, cap), x, k in zip(items, xs, ks):
        if k <= 0:
            continue
        card = page_card_img(lines, (440, 560), key=key)
        if dim < 1.0:
            card = Image.fromarray(np.clip(np.asarray(card, np.float32) * dim, 0, 255).astype(np.uint8), "RGB")
        kk = C.out_cubic(k)
        lay.alpha_composite(V.card_layer(card, x, H * 0.46 + (1 - kk) * 40, scale=1.0, rot=(-1.5, 1.0, -0.8)[xs.index(x)], a=C.clamp(k * 2), shadow=True))
        lab = label(cap, k, H * 0.46 + 340, 26, C.GREY_L, x=x, track=0.3)
        if lab is not None:
            lay.alpha_composite(lab)
    return lay


# карты: окна и точки (координаты условные — наглядность, не картография)
import karta as K
RUS = K.Okno(lon=(26.0, 150.0), lat=(40.0, 77.0))
EUR = K.Okno(lon=(-11.0, 60.0), lat=(34.0, 66.0))
BV = K.Okno(lon=(8.0, 66.0), lat=(9.0, 46.0))
K.CITIES.update({"Москва": (37.62, 55.75), "Урал": (59.5, 57.0), "Юг Сибири": (84.5, 53.0), "Новосибирск": (82.9, 55.0),
                 "Ливия": (17.5, 27.0), "Египет": (30.5, 26.5), "Сирия": (38.5, 35.0), "Анкара": (32.9, 39.9),
                 "Персидский залив": (51.5, 26.5), "Ормузский пролив": (56.3, 26.6)})


def map_base(okno, hot, size=(W, H), light=2.1, key=None):
    k = ("map", key or hot, okno.lon, okno.lat)
    if k not in _gh:
        mp = K.base(okno, hot=hot, size=size)
        _gh[k] = Image.fromarray(np.clip(np.asarray(mp, np.float32) * light, 0, 255).astype(np.uint8), "RGB")
    return _gh[k]


def light_sweep(img, t, x_from, x_to, k, ry=H * 0.9, rx=W * 0.42, dark=0.55):
    """свет медленно уходит: пятно света движется по карте, остальное темнеет"""
    x = C.lerp(x_from, x_to, C.smoother(C.clamp(k)))
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4
    spot = np.exp(-(((xx - x) / rx) ** 2 + ((yy - H * 0.5) / ry) ** 2))
    m = Image.fromarray(np.clip(255 * ((1 - dark) + dark * spot), 0, 255).astype(np.uint8), "L").resize((W, H), Image.BILINEAR)
    arr = np.asarray(img, np.float32) * (np.asarray(m, np.float32)[:, :, None] / 255.0)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


_cl = {}


def country_layer(okno, names, k=1.0, color=C.RED, fill_a=70, key=None):
    """страны по именам Natural Earth (ADMIN) — заливка светлее и красная кромка со свечением; k — появление"""
    if k <= 0:
        return None
    ck = (tuple(names), okno.lon, okno.lat, color, key)
    if ck not in _cl:
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        glow = C.layer()
        dg = ImageDraw.Draw(glow)
        want = set(names)
        for ft in K.feats():
            if K.name_of(ft) not in want:
                continue
            for ring in K.rings(ft):
                pts = okno.pts(ring, SS)
                if len(pts) < 3:
                    continue
                d.polygon(pts, fill=color + (fill_a,))
                d.line(pts + [pts[0]], fill=color + (255,), width=3 * SS)
                dg.line(pts + [pts[0]], fill=color + (160,), width=12 * SS)
        g = C.done(glow).filter(ImageFilter.GaussianBlur(10))
        _cl[ck] = Image.alpha_composite(g, C.done(lay))
    lay = _cl[ck]
    return C.alpha(lay, C.clamp(k)) if k < 1 else lay


def pulse(okno, name, t, k=1.0, color=C.RED, n=3):
    """кольцо-пульс на точке карты (D19)"""
    if k <= 0:
        return None
    x, y = okno.xy(*K.CITIES[name])
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    for j in range(n):
        ph = (t * 0.8 + j / n) % 1.0
        r = (10 + 150 * ph) * SS
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], outline=color + (int(220 * (1 - ph) * k),), width=3 * SS)
    d.ellipse([(x - 9) * SS, (y - 9) * SS, (x + 9) * SS, (y + 9) * SS], fill=color + (int(255 * k),))
    return C.done(lay)


def rand_line_card(size=(1600, 900)):
    """страница RAND со строкой «not a prediction»: кроп вокруг строки, рамка строки в px карточки"""
    key = ("rand_line", size)
    if key not in _gh:
        import json as _json
        meta = _json.load(open(C.apath("rand_notprediction.json")))
        im = Image.open(C.apath("rand_notprediction.png")).convert("RGB")
        x0, y0, x1, y1 = meta["box_px"]
        cw, ch = size
        sc = cw / (im.size[0] * 0.82)
        vw, vh = cw / sc, ch / sc
        cx0 = min(max(0, (x0 + x1) / 2 - vw / 2), max(0, im.size[0] - vw))
        cy0 = min(max(0, (y0 + y1) / 2 - vh * 0.5), max(0, im.size[1] - vh))
        crop = im.crop((int(cx0), int(cy0), int(cx0 + vw), int(cy0 + vh))).resize(size, Image.LANCZOS)
        box = ((x0 - cx0) * sc, (y0 - cy0) * sc, (x1 - cx0) * sc, (y1 - cy0) * sc)
        _gh[key] = (crop, box)
    return _gh[key]


def rand_line_img(k_mark, size=(1600, 900)):
    crop, (x0, y0, x1, y1) = rand_line_card(size)
    out = crop.convert("RGBA")
    if k_mark > 0:
        d = ImageDraw.Draw(out)
        d.rectangle([x0 - 6, y1 + 2, x0 - 6 + (x1 - x0 + 12) * C.out_cubic(k_mark), y1 + 7], fill=(204, 34, 30, 235))
    return out


def shot_img(name, size=(1600, 900), top=0):
    """верх снимка страницы издания как картинка панели 16:9"""
    key = ("shot", name, size, top)
    if key not in _gh:
        im = Image.open(C.apath(name)).convert("RGB")
        w = im.size[0]
        h = int(w * size[1] / size[0])
        _gh[key] = im.crop((0, top, w, top + h)).resize(size, Image.LANCZOS).convert("RGBA")
    return _gh[key]


def panel_scene(img, t, d, title, sub, fly=(26.0, 3.0, 9.0, 2.6), k_in=1.0, back=None, back_key=None, back_img=None):
    """любая картинка в экране-контейнере с подлётом (обёртка page_panel для не-страниц)"""
    u = C.smoother(C.clamp(t / max(d, 0.1)))
    yaw, dist, pitch = C.lerp(fly[0], fly[2], u), C.lerp(fly[1], fly[3], u), 3.0
    bi = back_img if back_img is not None else (page_flat(back, 6.0, 1.3, key=back_key, size=(800, 450)) if back else None)
    tk = _trid_key(title, sub)
    if os.environ.get("KINO_3D_EXPORT"):
        _trid_export(tk, d, fly, title, sub, img, bi, k_in)
    v3 = _trid_video(tk)
    if v3 is not None:
        return _trid_compose(v3, img, t, yaw, pitch, dist, k_in)
    base = space_bg(t, d)
    lays = [floor_layer(t, pitch, dist, FLOOR3D, a=C.clamp(k_in))]
    if bi is not None:
        bl = panel3d(bi, t, yaw=yaw * 0.6, pitch=pitch, dist=dist + 2.6, a=0.42 * C.clamp(k_in), reflect=0.0, rim=0.5, ox=(1.35 if fly[0] >= 0 else -1.35), shadow=False, specular=False)
        lays.append(_blur_fast(bl, 7.0))
    lays.append(panel3d(img, t, yaw=yaw, pitch=pitch, dist=dist, title=title, sub=sub, a=C.clamp(k_in), w=PW3D, h=PH3D, cy=CY3D, floor_y=FLOOR3D))
    lays.append(dust_layer(t, a=0.8 * C.clamp(k_in)))
    return C.vignette(C.over(base, *lays).convert("RGB"), 0.3)


# ─────────────────────────── третий отрезок: шкала, распад, список, календарь, ЦРУ, карта трёх точек ───────────────────────────
CAP_QUMRAN = ("Кумран · вид из пещеры 4", "коллекция Мэтсона, 1950-е", "Библиотека Конгресса · общественное достояние")
CAP_BIMINI = ("Бимини · Багамы", "снимок NASA", "общественное достояние")
CAP_SPHINX = ("Сфинкс · Гиза", "1930-е", "Библиотека Конгресса · общественное достояние")
CAP_CIA = ("документ ЦРУ", "CIA-RDP83-00423R000100200001-7 · 1952", "опись негативов · рассекречено 1999")
WORLD3 = K.Okno(lon=(-100.0, 45.0), lat=(5.0, 50.0))
K.CITIES.update({"Бимини": (-79.3, 25.7), "Юкатан": (-89.0, 20.5), "Гиза": (31.13, 29.98)})


def shkala(k, marks, x0=SAFE_X + 60, x1=W - SAFE_X - 60, y=H * 0.52, empty_from=None):
    """шкала времени (D16 без миниатюр): линия, засечки с годами; empty_from — доля, после которой линия пунктиром «пусто»"""
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    kk = C.out_cubic(k)
    xe = x0 + (x1 - x0) * kk
    solid_to = x1 if empty_from is None else x0 + (x1 - x0) * empty_from
    d.line([(x0 * s, y * s), (min(xe, solid_to) * s, y * s)], fill=C.GREY_L + (255,), width=5 * s)
    if empty_from is not None and xe > solid_to:
        x = solid_to
        while x < xe:
            d.line([(x * s, y * s), (min(x + 14, xe) * s, y * s)], fill=C.GREY2 + (255,), width=5 * s)
            x += 26
    f = C.font("head", 96 * s)
    for frac, text in marks:
        xm = x0 + (x1 - x0) * frac
        if xm > xe:
            continue
        d.line([(xm * s, (y - 34) * s), (xm * s, (y + 34) * s)], fill=C.RED + (255,), width=6 * s)
        C.tracked(d, xm * s, (y - 64) * s, text, f, C.WHITE + (255,), 0.04, "ms")
    return C.done(lay)


_rs = {}


def raspad_word(text, k_show, k_rasp, px=300, y=H * 0.5):
    """слово появляется и рассыпается (fx.raspad) — «Советского Союза больше нет»"""
    key = (text, px)
    if key not in _rs:
        _rs[key] = C.over(black(), word(text, 1.0, y + px * 0.36, px, "head", C.WHITE, 0.08, rise=0)).convert("RGB")
    frozen = _rs[key]
    if k_rasp > 0:
        return fx.raspad(frozen, k_rasp)
    if k_show < 1:
        return C.over(black(), word(text, k_show, y + px * 0.36, px, "head", C.WHITE, 0.08, rise=30)).convert("RGB")
    return frozen


SCHET_ITEMS = ["Крах биржи 1929 года", "Обе мировые войны и победа СССР", "Смерть Рузвельта в 1945-м", "Убийство Кеннеди",
               "Государство Израиль", "Лазер", "Ураган «Катрина»"]


def schet_list(n_shown, k_last, x=SAFE_X + 40, y=200, px=46):
    """нумерованные тезисы (D10): показано n_shown пунктов, последний появляется по k_last; у каждого подпись «по пересказу»"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    fn = C.font("head_l", int(px * 0.7) * s)
    ft = C.font("head_r", px * s)
    fp = C.font("head_l", 22 * s)
    for i in range(n_shown):
        k = k_last if i == n_shown - 1 else 1.0
        if k <= 0:
            continue
        a = int(255 * (1.0 if i == n_shown - 1 else 0.62) * C.smoother(k))
        dx = (1 - C.out_cubic(k)) * 40
        yy = (y + i * px * 1.75) * s
        C.tracked(d, (x + dx) * s, yy, "%02d" % (i + 1), fn, C.RED + (a,), 0.1)
        C.tracked(d, (x + 70 + dx) * s, yy, SCHET_ITEMS[i], ft, C.WHITE + (a,), 0.04)
        C.tracked(d, (x + 70 + dx) * s, yy + 30 * s, "ПО ПЕРЕСКАЗУ", fp, C.GREY + (a,), 0.36)
    return C.done(lay)


def kalendar(k, k_circle, year="2026", month="МАРТ", day=20, cx=W / 2, cy=H * 0.52):
    """лист календаря: месяц, сетка дней, нужный день обведён красным (растёт по k_circle)"""
    if k <= 0:
        return None
    key = ("kal", year, month)
    if key not in _gh:
        w, h = 900, 760
        card = Image.new("RGB", (w, h), (236, 232, 222))
        d = ImageDraw.Draw(card)
        d.rectangle([0, 0, w, 120], fill=(22, 22, 26))
        d.text((w / 2, 60), "%s %s" % (month, year), font=C.font("head", 60), fill=(240, 238, 234), anchor="mm")
        days = ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]
        for i, nm in enumerate(days):
            d.text((70 + i * 110 + 55, 160), nm, font=C.font("head_l", 26), fill=(120, 120, 126), anchor="mm")
        # март 2026 начинается с воскресенья
        start = 6
        n = 1
        for r in range(6):
            for c in range(7):
                if (r == 0 and c < start) or n > 31:
                    continue
                d.text((70 + c * 110 + 55, 230 + r * 90), str(n), font=C.font("head_r", 40), fill=(40, 40, 44), anchor="mm")
                if n == day:
                    _gh[("kal_day", year, month)] = (70 + c * 110 + 55, 230 + r * 90)
                n += 1
        _gh[key] = card
    card = _gh[key]
    dx, dy = _gh[("kal_day", year, month)]
    kk = C.out_cubic(k)
    lay = V.card_layer(card, cx, cy + (1 - kk) * 40, scale=0.98 + 0.02 * kk, rot=-1.0, a=C.clamp(k * 2), shadow=True)
    if k_circle > 0:
        w, h = card.size
        px_, py_ = cx - w / 2 + dx, cy - h / 2 + dy
        g = C.layer()
        dg = ImageDraw.Draw(g)
        s = SS
        ang = int(360 * C.out_cubic(k_circle))
        dg.arc([(px_ - 46) * s, (py_ - 46) * s, (px_ + 46) * s, (py_ + 46) * s], start=-90, end=-90 + ang, fill=C.RED + (255,), width=6 * s)
        lay = Image.alpha_composite(lay, C.done(g))
    return lay


def cia_panel_img(k_mark, size=(1600, 900)):
    """страница 2 описи ЦРУ: участок со строкой 15, рамка строки растёт по k_mark"""
    key = ("cia", size)
    if key not in _gh:
        im = Image.open(C.apath("cia_p02.png")).convert("RGB")
        iw, ih = im.size
        # участок страницы вокруг строк 11–18 (координаты по снимку 935×1210)
        y0, y1 = 380, 380 + int(iw * size[1] / size[0])
        _gh[key] = (im.crop((0, y0, iw, y1)).resize(size, Image.LANCZOS), (0, y0, iw / size[0]))
    crop, (x0, y0, sc) = _gh[key]
    out = crop.convert("RGBA")
    if k_mark > 0:
        d = ImageDraw.Draw(out)
        bx0, by0, bx1, by1 = (205 - x0) / sc, (510 - y0) / sc, (520 - x0) / sc, (540 - y0) / sc
        kk = C.out_cubic(k_mark)
        d.rectangle([bx0 - 10, by0 - 6, bx0 - 10 + (bx1 - bx0 + 20) * kk, by1 + 6], outline=(204, 34, 30, 240), width=5)
    return out


# ─────────────────────────── четвёртый отрезок: А9 · КТО ОН · поворот ───────────────────────────
R442_PAGE = ["READING 442-2",
             "",
             "Shake these together each time before a small quantity",
             "is poured to be massaged into this portion of the body as",
             "indicated, from the 6th and 7th dorsal to the 1st and 2nd",
             "cervical, and in that direction.  Not from the cervical area",
             "towards the dorsal, but from the 6th and 7th dorsal towards",
             "the cervical - just what the body will absorb, see?",
             "We would also after such manipulation, then massage, after",
             "the fourth or fifth treatment of this compound, use or make",
             "corrective measures in the alignment along the cerebro-spinal",
             "system."]
CAP_442 = ("чтение 442-2", "1934 · запись A.R.E., 2008", "текст по базе A.R.E. · набор наш")
CAP_NYT = ("The New York Times", "9 октября 1910 · SM11", "TimesMachine · общественное достояние")
CAP_HK = ("Hopkinsville Kentuckian", "12 февраля 1901 · с. 8", "Библиотека Конгресса / archive.org · общественное достояние")
CARD_NAMES = {1: "НАДЕЖДА МИРА", 2: "НОВЫЙ ЛИДЕР", 3: "БОЛЬШАЯ ВОЙНА", 4: "СМЕНА ВЛАСТИ", 5: "ТАЙНА ПОД СФИНКСОМ"}


def spirit_card(size=CARD_SIZE):
    """карточка «дух народа» — явная типографская карточка по пересказу (не документ)"""
    key = ("spirit", size)
    if key not in _gh:
        w, h = size
        card = C.paper(w, h, seed=9, tone=(214, 205, 186), dark=0.0)
        d = ImageDraw.Draw(card)
        y = 60
        for ln, f, col in (("ПО ПЕРЕСКАЗАМ", C.font("head_l", 22), (120, 116, 110)), ("", None, None),
                           ("Власть в России", C.font("serif", 34), (40, 38, 36)), ("будет меняться.", C.font("serif", 34), (40, 38, 36)),
                           ("Флаги будут", C.font("serif", 34), (40, 38, 36)), ("меняться.", C.font("serif", 34), (40, 38, 36)), ("", None, None),
                           ("А дух народа", C.font("serif_b", 34), (40, 38, 36)), ("останется прежним.", C.font("serif_b", 34), (40, 38, 36))):
            if f:
                d.text((w / 2, y), ln, font=f, fill=col, anchor="mm")
            y += 44
        _gh[key] = card
    return _gh[key]


def ghost_cards_v2():
    """пять карточек стены по тексту А9: надежда мира · новый лидер · большая война · смена власти · тайна под Сфинксом"""
    if "cards2" in _gh:
        return _gh["cards2"]
    cards = {}
    cards[1] = page_card_img(PAGE1, CARD_SIZE, key="p1")
    def lighten(im, k_=1.9, add=34):
        return Image.fromarray(np.clip(np.asarray(im, np.float32) * k_ + add, 0, 255).astype(np.uint8), "RGB")
    mp = lighten(map_base(RUS, "Russia", key="rus"))
    cards[2] = _fit_card(mp.crop((W // 2 - 420, H // 2 - 500, W // 2 + 420, H // 2 + 500)))
    me = lighten(map_base(BV, "Egypt", key="bv", light=2.0))
    cards[3] = _fit_card(me.crop((W // 2 - 420, H // 2 - 500, W // 2 + 420, H // 2 + 500)))
    cards[4] = spirit_card()
    sph = C.foto("sphinx_loc_17964.jpg")
    sph = Image.fromarray(np.clip(np.asarray(sph, np.float32) * 1.25 + 10, 0, 255).astype(np.uint8), "RGB")
    cards[5] = _fit_card(sph.crop((int(sph.size[0] * 0.15), 0, int(sph.size[0] * 0.85), sph.size[1])))
    _gh["cards2"] = cards
    return cards


def wall_cards(ks, bright=None, blur=0.0, tone=0.85, a=1.0, names=None):
    """стена А9: карточки v2 в полный тон; bright — номер карточки, которую подсветить (остальные притемнены);
    names — {n: k} подписи-имена под карточками"""
    cards = ghost_cards_v2()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for n in range(1, 6):
        k = ks.get(n, 0.0)
        if k <= 0:
            continue
        cx, cy, rot = CARDS[n]
        kk = C.out_cubic(k)
        im = cards[n] if n != 4 else cards[n]
        tn = tone if bright is None or bright == n else tone * 0.45
        arr = np.asarray(im.convert("RGB"), np.float32) * tn
        im2 = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        sc = 1.0 if bright != n else 1.06
        cl = V.card_layer(im2, cx, cy + (1 - kk) * 30, scale=sc, rot=rot, a=a * C.clamp(k * 2), shadow=True)
        if blur > 0:
            cl = _blur_fast(cl, blur)
        lay.alpha_composite(cl)
        if bright == n:
            # красная рамка вокруг подсвеченной карточки
            w_, h_ = CARD_SIZE[0] * sc + 24, CARD_SIZE[1] * sc + 24
            fr = Image.new("RGBA", (int(w_) + 8, int(h_) + 8), (0, 0, 0, 0))
            ImageDraw.Draw(fr).rectangle([4, 4, int(w_) + 3, int(h_) + 3], outline=(204, 34, 30, 235), width=5)
            fr = fr.rotate(-rot, Image.BICUBIC, expand=True)
            lay.alpha_composite(fr, (int(cx - fr.size[0] / 2), int(cy + (1 - kk) * 30 - fr.size[1] / 2)))
        if names and names.get(n, 0) > 0:
            lb = label(CARD_NAMES[n], names[n], cy + CARD_SIZE[1] / 2 + 44, 26, C.GREY_L if bright != n else C.WHITE, x=cx, track=0.4)
            if lb is not None:
                lay.alpha_composite(lb)
    return lay


def scan_panel(name, box, size=(1600, 900)):
    """участок скана как картинка контейнера: box — (x0, y0, x1, y1) в px скана, приводится к 16:9"""
    key = ("scan", name, box, size)
    if key not in _gh:
        im = Image.open(C.apath(name)).convert("RGB")
        x0, y0, x1, y1 = box
        w = x1 - x0
        h = int(w * size[1] / size[0])
        cy = (y0 + y1) / 2
        crop = im.crop((int(x0), int(cy - h / 2), int(x1), int(cy + h / 2))).resize(size, Image.LANCZOS)
        arr = np.asarray(crop, np.float32) * 0.96
        _gh[key] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return _gh[key]


def portret_in(k, t, cx=W * 0.72, cy=H * 0.5, h=640, ang_from=9.0, who="studio"):
    """портрет въезжает справа сверху под углом ~9°, за время k 0→1 встаёт в рамку (его слово); who — какой снимок"""
    if k <= 0:
        return None
    key = ("portret_big", h, who)
    if key not in _gh:
        fname, cap_txt = PORTRETY[who]
        im = C.foto(fname).convert("RGB") if who == "face" else C.foto(fname).convert("L").convert("RGB")
        r = h / im.size[1]
        im = im.resize((int(im.size[0] * r), h), Image.LANCZOS)
        w = im.size[0] + 44
        card = Image.new("RGB", (w, h + 44 + 56), (232, 226, 212))
        card.paste(im, (22, 22))
        dcap = ImageDraw.Draw(card)
        px = 28
        while px > 12 and dcap.textlength(cap_txt, font=C.font("serif_i", px)) > w - 24:
            px -= 1
        dcap.text((w / 2, h + 44 + 22), cap_txt, font=C.font("serif_i", px), fill=(60, 56, 52), anchor="mm")
        _gh[key] = card
    card = _gh[key]
    kk = C.out_cubic(C.clamp(k))
    x = C.lerp(W + 300, cx, kk)
    y = C.lerp(-200, cy, kk)
    ang = C.lerp(ang_from, 0.0, kk)
    return V.card_layer(card, x, y, scale=1.0, rot=ang, a=1.0, shadow=True)


# ─────────────────────────── часть вторая: поиск по архиву, строки корпуса, цепочки, доска, книги, титры ───────────────────────────
R2027_PAGE = ["READING 2027-1", "", "Yes, we have the body here, [2027].", "",
              "Now as we find, there are disturbing conditions and",
              "influences in the physical forces of the body..."]
R364_PAGE = ["READING 364-4", "", "...those in what is NOW as Siberia - or that as of Hudson",
             "Bay - was rather in that region of the tropics, or those", "regions of the tropical..."]
CAP_2027 = ("чтение 2027-1", "номер клиента", "текст по базе A.R.E. · набор наш")
CAP_364 = ("чтение 364-4", "география древнего мира", "текст по базе A.R.E. · набор наш")
CAP_BIN = ("beforeitsnews.com", "блог · 2015", "снимок страницы")
CAP_ARE = ("edgarcayce.org · блог A.R.E.", "18 марта 2016 · Кирк Нельсон", "снимок страницы")


def search_field(text, k_type, t, y=H * 0.40, w=1300, px=64):
    """строка поиска по архиву: тёмное поле со скруглением, лупа, текст набирается по буквам, курсор"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    x0, x1 = W / 2 - w / 2, W / 2 + w / 2
    d.rounded_rectangle([x0 * s, (y - 60) * s, x1 * s, (y + 60) * s], radius=16 * s, fill=(22, 22, 26, 255), outline=(90, 90, 96, 255), width=2 * s)
    # лупа
    lx, ly = x0 + 64, y
    d.ellipse([(lx - 16) * s, (ly - 16) * s, (lx + 16) * s, (ly + 16) * s], outline=C.GREY_L + (255,), width=4 * s)
    d.line([((lx + 12) * s, (ly + 12) * s), ((lx + 26) * s, (ly + 26) * s)], fill=C.GREY_L + (255,), width=5 * s)
    out = C.done(lay)
    typed = fx.typed(text, k_type, "head_r", px, C.WHITE, x0 + 120, y + px * 0.36, 0.02, True, t)
    return C.over(out, typed) if typed is not None else out


def found(n, k, y=H * 0.62, color=C.WHITE, px=200):
    """НАЙДЕНО: N — крупно под строкой поиска"""
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    a = int(255 * C.clamp(k * 2))
    C.tracked(d, W / 2 * s, (y - 20) * s, "НАЙДЕНО", C.font("head_l", 30 * s), C.GREY_L + (a,), 0.5, "ms")
    C.tracked(d, W / 2 * s, (y + px * 0.9) * s, str(n), C.font("head", px * s), color + (a,), 0.03, "ms")
    return C.done(lay)


def chain(items, ks, y=H * 0.5, px=34, gap=60):
    """цепочка: ПЛАШКА → ПЛАШКА → … ; ks — появление каждой; стрелки растут между ними"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    f = C.font("head", px * s)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    widths = [C.text_w(d0, it.upper(), f, 0.08) / s + 56 for it in items]
    total = sum(widths) + gap * (len(items) - 1)
    x = W / 2 - total / 2
    for i, (it, k) in enumerate(zip(items, ks)):
        w = widths[i]
        if k > 0:
            a = int(255 * C.clamp(k * 2))
            dy = (1 - C.out_cubic(k)) * 20
            d.rounded_rectangle([x * s, (y - 36 + dy) * s, (x + w) * s, (y + 36 + dy) * s], radius=10 * s, outline=C.GREY_L + (a,), width=2 * s, fill=(18, 18, 22, a))
            C.tracked(d, (x + w / 2) * s, (y + px * 0.36 + dy) * s, it.upper(), f, C.WHITE + (a,), 0.08, "ms")
        if i < len(items) - 1 and k > 0:
            ka = C.clamp((k - 0.5) * 2)
            if ka > 0:
                ax0, ax1 = x + w + 10, x + w + gap - 10
                ex = ax0 + (ax1 - ax0) * C.out_cubic(ka)
                d.line([(ax0 * s, y * s), (ex * s, y * s)], fill=C.RED + (255,), width=4 * s)
                if ka >= 0.99:
                    d.polygon([(ex * s, y * s), ((ex - 14) * s, (y - 9) * s), ((ex - 14) * s, (y + 9) * s)], fill=C.RED + (255,))
        x += w + gap
    return C.done(lay)


def books(k, titles=("АТЛАНТИДА", "ТАЙНЫЕ УЧЕНИЯ ВОСТОКА", "ПРОШЛЫЕ ЖИЗНИ"), cx=W * 0.5, cy=H * 0.5):
    """стопка книг начала века — явная плоская графика: три корешка с названиями тем"""
    if k <= 0:
        return None
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    cols = [(92, 62, 48), (56, 64, 84), (74, 56, 56)]
    bw, bh = 820, 84
    for i, (tt, col) in enumerate(zip(titles, cols)):
        kk = C.seg(k, i * 0.25, i * 0.25 + 0.5)
        if kk <= 0:
            continue
        a = int(255 * C.clamp(kk * 2))
        y = cy + 120 - i * (bh + 6) - (1 - C.out_cubic(kk)) * 40
        x0 = cx - bw / 2 + (i % 2) * 30
        d.rectangle([x0 * s, (y - bh / 2) * s, (x0 + bw) * s, (y + bh / 2) * s], fill=col + (a,), outline=(20, 18, 16, a), width=2 * s)
        d.rectangle([(x0 + 14) * s, (y - bh / 2 + 10) * s, (x0 + bw - 14) * s, (y - bh / 2 + 13) * s], fill=(214, 196, 150, a))
        d.rectangle([(x0 + 14) * s, (y + bh / 2 - 13) * s, (x0 + bw - 14) * s, (y + bh / 2 - 10) * s], fill=(214, 196, 150, a))
        C.tracked(d, (x0 + bw / 2) * s, (y + 14) * s, tt, C.font("serif_b", 38 * s), (232, 222, 196, a), 0.14, "ms")
    return C.done(lay)


TITRY = [
    "ИСТОЧНИКИ",
    "",
    "Чтения Эдгара Кейси 3976-29 (22.06.1944), 3976-10 (08.02.1932), 3976-8 (15.01.1932),",
    "3976-26 (28.04.1941), 442-2 (1934), 2027-1, 364-4 — тексты по базе A.R.E. (Edgar Cayce Foundation), набор наш",
    "Голос Эдгара Кейси: запись 1934 года, чтение 442-2 — A.R.E., YouTube, 2008",
    "Фотографии Эдгара и Гертруды Кейси, фотостудии, кушетки и здания A.R.E. — архив фонда A.R.E., edgarcayce.org",
    "",
    "The New York Times, 9 октября 1910, SM11 — TimesMachine · общественное достояние",
    "Hopkinsville Kentuckian, 12 февраля 1901, с. 8 — Библиотека Конгресса / archive.org · общественное достояние",
    "Фото Эдгара Кейси, около 1910 — Wikimedia Commons · общественное достояние",
    "Сфинкс, Гиза, 1930-е — коллекция Мэтсона, Библиотека Конгресса · общественное достояние",
    "Кинохроника: United News (Нормандия, 1944), Universal Newsreel (флот, 1932), Pathé News (1933), «Father Nile» (Bray Studios, 1931),",
    "«The Plow That Broke the Plains» (1936), очередь безработных (Национальный архив США) — archive.org, Prelinger Archives · общественное достояние",
    "",
    "Фото: толпа у биржи 1929 (AP), кортеж Кеннеди 1963 (Victor Hugo King), знамя над Рейхстагом 1945 (Евгений Халдей),",
    "«Катрина» 2005 (NASA), Бимини (NASA/USGS), Сталин (гос. портрет), снос храма Христа Спасителя 1931 — общественное достояние",
    "Фото по лицензиям Creative Commons: танки и баррикады в Москве 1991 (Ole Husby, Tove Knutsen, Ivan Simochkin),",
    "Ельцин 1991 (ИТАР-ТАСС), Кумран и свиток Исайи (Dennis G. Jarvis, Tamarah), Мёртвое море (James Emery), Бимини с воздуха (Oscar Flowers, LBM1948),",
    "Бен-Гурион 1948 (Rudi Weissenstein), Рузвельт 1944 (Leon Perskie), лазер (NOIRLab), Караганов (Chatham House), Шойгу (Минобороны России),",
    "Путин (tatarstan.ru), Гарднер (RobertoTenore), Рэнди (JREF), Никелл (Sgerbic) — Wikimedia Commons, CC BY / CC BY-SA",
    "Десятицентовик США 1943 года — Wikimedia Commons (BrandonBigheart) · общественное достояние",
    "",
    "RAND Corporation, PEA5505-1, 2026 — отчёт, стр. 4",
    "Документ ЦРУ CIA-RDP83-00423R000100200001-7, форма 1952 — рассекречен в 1999",
    "Снимки страниц: Tyla, УНИАН, Life.ru, Рамблер, Before It's News, Ancient Origins, блог A.R.E.",
    "",
    "Карты условны, границы современные. Нарисованное — наша графика.",
    "Музыка: Eyes of Glory · Inception · Immortality · To Pass",
]


def titry_layer(t, dur, lines=TITRY, px=30, speed=None):
    """титры источников бегут снизу вверх"""
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    s = SS
    lh = px * 1.6
    total = len(lines) * lh
    v = (total + H) / max(dur - 1.0, 1.0) if speed is None else speed
    y = H + 40 - v * max(0.0, t - 0.5)
    for i, ln in enumerate(lines):
        yy = y + i * lh
        if -lh < yy < H + lh:
            if i == 0:
                C.tracked(d, W / 2 * s, yy * s, ln, C.font("head", 44 * s), C.WHITE + (255,), 0.3, "ms")
            else:
                C.tracked(d, W / 2 * s, yy * s, ln, C.font("head_l", px * s), C.GREY_L + (255,), 0.08, "ms")
    return C.done(lay)
