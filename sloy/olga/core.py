#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ядро студии «ОЛЬГА Дайджест» — свой код, numpy + PIL, кадр 1920×1080, 30 к/с.

Единая шкала времени = звук Ольги (golos/olga.mp3, синхрон из olga.mov).
Сцена — отрезок этой шкалы [t0, t1); кадры считаются по мастер-времени,
Ольга читается из того же момента записи, голос не режется.
"""
import json
import math
import os
import re
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
FPS = 30
SS = 2                      # суперсэмплинг текстовых слоёв

# ── палитра студии: ночной синий, белый, красный акцент, голубой для данных
BG = (8, 13, 24)
BG2 = (14, 22, 38)
PANEL = (18, 28, 48)
PANEL2 = (26, 38, 62)
LINE = (46, 62, 92)
WHITE = (246, 247, 250)
GREY = (164, 172, 186)
GREY2 = (104, 112, 128)
RED = (214, 38, 44)
RED2 = (160, 26, 30)
BLUE = (64, 148, 255)
BLUE2 = (30, 90, 180)
GOLD = (236, 190, 60)
SPOT = (0.6, 0.8, 1.2)   # оттенок светового пятна студии (RGB-множители); раскадровка дня может переопределить
HEAD_TTF = None          # шрифт заголовков вместо Oswald (скин языковой версии): имя файла в fonts/ или {kind: файл}

FONTS = os.path.join(HERE, "fonts")
ARCHIV = os.environ.get("OLGA_ARCHIV", os.path.join(HERE, "archiv"))

_fc = {}


def font(kind, size):
    """head (Oswald Bold) · head_m · head_r · head_l · sans_b (Arimo Bold) · sans (Arimo) · black"""
    size = max(4, int(round(size)))
    k = (kind, size)
    if k in _fc:
        return _fc[k]
    if kind in ("head", "head_r", "head_l", "head_m"):
        if HEAD_TTF:   # скин языковой версии: другой шрифт заголовков (skins.py)
            name = HEAD_TTF.get(kind, HEAD_TTF.get("head")) if isinstance(HEAD_TTF, dict) else HEAD_TTF
            f = ImageFont.truetype(os.path.join(FONTS, name), size)
        else:
            f = ImageFont.truetype(os.path.join(FONTS, "Oswald-VF.ttf"), size)
            try:
                f.set_variation_by_name({"head": "Bold", "head_r": "Regular",
                                         "head_l": "Light", "head_m": "Medium"}[kind])
            except Exception:
                pass
    elif kind == "sans":
        p = os.path.join(FONTS, "Arimo-Regular.ttf")
        if not os.path.exists(p):
            p = os.path.join(FONTS, "Arimo-Bold.ttf")
        f = ImageFont.truetype(p, size)
    else:
        name = {"sans_b": "Arimo-Bold.ttf", "black": "ArialBlack.ttf",
                "serif": "PTSerif-Regular.ttf", "serif_i": "PTSerif-Italic.ttf",
                "serif_b": "PTSerif-Bold.ttf"}[kind]
        f = ImageFont.truetype(os.path.join(FONTS, name), size)
    _fc[k] = f
    return f


# ── ход движения
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def out_expo(t):
    t = clamp(t)
    return 1.0 if t >= 1.0 else 1 - math.pow(2, -10 * t)


def out_back(t, s=1.4):
    t = clamp(t) - 1
    return 1 + t * t * ((s + 1) * t + s)


def out_cubic(t):
    t = clamp(t) - 1
    return 1 + t * t * t


def in_out(t):
    t = clamp(t)
    return 0.5 - 0.5 * math.cos(math.pi * t)


def seg(t, a, b):
    """0..1 на отрезке [a, b]"""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return clamp((t - a) / (b - a))


def pulse(t, period=1.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / period)


def mix(c1, c2, t):
    return tuple(int(round(lerp(a, b, t))) for a, b in zip(c1, c2))


# ── слои
def layer(w=W, h=H):
    return Image.new("RGBA", (int(w * SS), int(h * SS)), (0, 0, 0, 0))


def done(im, w=W, h=H):
    """слой SS×  → размер кадра: уменьшаем только занятую область (box-фильтр), остальное прозрачное"""
    if im.size == (w, h):
        return im
    if im.size == (w * SS, h * SS) and im.mode == "RGBA":
        bb = im.getbbox()
        if bb is None:
            return Image.new("RGBA", (w, h), (0, 0, 0, 0))
        x0, y0, x1, y1 = bb
        x0, y0 = (x0 // SS) * SS, (y0 // SS) * SS
        x1, y1 = min(w * SS, ((x1 + SS - 1) // SS) * SS), min(h * SS, ((y1 + SS - 1) // SS) * SS)
        part = im.crop((x0, y0, x1, y1)).reduce(SS)
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        out.paste(part, (x0 // SS, y0 // SS))
        return out
    return im.resize((w, h), Image.LANCZOS)


def layer1(w=W, h=H):
    """слой без суперсэмплинга (для фото и видео)"""
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def over(base, *layers):
    base = base.convert("RGBA")
    for L in layers:
        if L is None:
            continue
        if L.size != base.size:
            L = L.resize(base.size, Image.LANCZOS)
        bb = L.getbbox()
        if bb is None:
            continue
        if bb[0] > 0 or bb[1] > 0 or bb[2] < L.size[0] or bb[3] < L.size[1]:
            part = L.crop(bb)
            sub = base.crop(bb)
            base.paste(Image.alpha_composite(sub, part), bb[:2])
        else:
            base = Image.alpha_composite(base, L)
    return base


def alpha(im, a):
    if a >= 1.0:
        return im
    if a <= 0.0:
        return None
    im = im.copy()
    ch = im.split()[3].point(lambda v: int(v * a))
    im.putalpha(ch)
    return im


def shift(im, dx, dy):
    """сдвиг слоя на dx, dy (в пикселях кадра) с прозрачным заполнением"""
    if dx == 0 and dy == 0:
        return im
    return ImageChops.offset(im, int(dx), int(dy)) if False else im.transform(
        im.size, Image.AFFINE, (1, 0, -dx * (im.size[0] / W), 0, 1, -dy * (im.size[1] / H)), Image.BILINEAR)


def text_w(d, text, fnt, track=0.0):
    if track == 0.0:
        return d.textlength(text, font=fnt)
    return sum(d.textlength(ch, font=fnt) + fnt.size * track for ch in text) - fnt.size * track


def tracked(d, x, y, text, fnt, fill, track=0.0, anchor="ls"):
    """текст с разрядкой; anchor ls/ms/rs по горизонтали"""
    w = text_w(d, text, fnt, track)
    if anchor[0] == "m":
        x -= w / 2
    elif anchor[0] == "r":
        x -= w
    if track == 0.0:
        d.text((x, y), text, font=fnt, fill=fill, anchor="ls")
        return w
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill, anchor="ls")
        x += d.textlength(ch, font=fnt) + fnt.size * track
    return w


def wrap(text, kind, px, maxw):
    """перенос по словам под ширину maxw (пиксели кадра)"""
    f = font(kind, px * SS)
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    lines, cur = [], ""
    for wd in text.split():
        probe = (cur + " " + wd).strip()
        if d.textlength(probe, font=f) / SS <= maxw or not cur:
            cur = probe
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def fit_px(text, kind, px, maxw, track=0.0):
    """кегль, при котором строка влезает в maxw"""
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    while px > 10:
        if text_w(d, text, font(kind, px * SS), track) / SS <= maxw:
            return px
        px -= 2
    return px


def text_layer(lines, kind, px, color, x, y, anchor="ls", track=0.0, lead=1.2, a=1.0):
    im = layer()
    d = ImageDraw.Draw(im)
    f = font(kind, px * SS)
    col = color + (int(255 * a),)
    for i, ln in enumerate(lines):
        tracked(d, x * SS, (y + i * px * lead) * SS, ln, f, col, track, anchor)
    return done(im)


def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def shadow(size, blur=28, a=150, r=0):
    """мягкая тень под плашку/окно: слой размером size+поля"""
    w, h = size
    pad = blur * 2
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + w, pad + h], radius=r, fill=(0, 0, 0, a))
    return im.filter(ImageFilter.GaussianBlur(blur)), pad


def glow(im, radius=18, strength=1.0):
    """свечение вокруг непрозрачных частей слоя"""
    g = im.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        g = alpha(g, strength) or g
    return Image.alpha_composite(g, im)


# ── фон студии: ночной градиент с лёгкой сеткой и дыханием света
_bg_cache = {}


def studio_bg(t=0.0, tone=0.0):
    key = (int(t * 2) % 40, round(tone, 1))
    if key in _bg_cache:
        return _bg_cache[key].copy()
    ys = np.linspace(0, 1, H)[:, None]
    xs = np.linspace(0, 1, W)[None, :]
    base = np.array(BG, np.float32)[None, None, :]
    top = np.array(BG2, np.float32)[None, None, :]
    g = np.broadcast_to(base + (top - base) * (1 - ys)[:, :, None] * 0.9, (H, 1, 3))
    g = np.repeat(g, W, axis=1).astype(np.float32)
    # световое пятно слева сверху, медленно дышит
    cx, cy = 0.28 + 0.03 * math.sin(t * 0.25), 0.22
    rr = (xs - cx) ** 2 * 1.4 + (ys - cy) ** 2
    spot = np.exp(-rr * 4.5) * (26 + 6 * tone)
    g = g + spot[:, :, None] * np.array(SPOT, np.float32)[None, None, :]
    # виньетка
    vr = ((xs - 0.5) ** 2 * 1.2 + (ys - 0.5) ** 2) * 0.9
    g = g * (1 - vr * 0.55)[:, :, None]
    im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # тонкая сетка
    grid = layer1()
    d = ImageDraw.Draw(grid)
    for x in range(0, W, 96):
        d.line([x, 0, x, H], fill=(255, 255, 255, 5))
    for y in range(0, H, 96):
        d.line([0, y, W, y], fill=(255, 255, 255, 5))
    im = Image.alpha_composite(im, grid)
    _bg_cache[key] = im
    return im.copy()


def noise(w, h, seed=1, scale=1.0):
    rs = np.random.RandomState(seed)
    n = rs.rand(max(1, int(h / scale)), max(1, int(w / scale))).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8), "L")
    return im.resize((w, h), Image.BILINEAR)


def grain(img, t, amount=0.03, seed_mod=97):
    if amount <= 0:
        return img
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    rs = np.random.RandomState(int(t * FPS) % seed_mod + 1)
    n = rs.standard_normal((H // 2, W // 2, 1)).astype(np.float32)
    n = np.repeat(np.repeat(n, 2, 0), 2, 1)[:H, :W]
    arr = arr + n * amount * 255
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def fade(img, k):
    if k >= 1.0:
        return img
    return Image.eval(img.convert("RGB"), lambda v: int(v * k))


# ── фото и видео
def apath(name):
    p = os.path.join(ARCHIV, name)
    if os.path.exists(p):
        return p
    return os.path.join(HERE, "archiv", name)


_foto_cache = {}


def foto(name, size=None):
    key = (name, size)
    if key in _foto_cache:
        return _foto_cache[key]
    p = apath(name)
    if not os.path.exists(p):
        im = placeholder(name, size or (W, H))
    else:
        im = Image.open(p).convert("RGB")
        if size:
            im = cover(im, size)
    _foto_cache[key] = im
    return im


def cover(im, size=(W, H), cx=0.5, cy=0.5):
    w, h = size
    s = max(w / im.size[0], h / im.size[1])
    nw, nh = int(math.ceil(im.size[0] * s)), int(math.ceil(im.size[1] * s))
    im = im.resize((nw, nh), Image.LANCZOS)
    ox, oy = int((nw - w) * cx), int((nh - h) * cy)
    return im.crop((ox, oy, ox + w, oy + h))


def kb(im, t, zoom=0.06, cx=0.5, cy=0.5, size=(W, H), dur=10.0):
    """медленный наезд ступенями smootherstep"""
    k = smoother(seg(t, 0, dur))
    z = 1.0 + zoom * k
    w, h = size
    base = cover(im, (int(w * z) + 2, int(h * z) + 2), cx, cy)
    ox = int((base.size[0] - w) * cx)
    oy = int((base.size[1] - h) * cy)
    return base.crop((ox, oy, ox + w, oy + h))


def placeholder(label, size=(W, H)):
    im = Image.new("RGB", size, (40, 40, 48))
    d = ImageDraw.Draw(im)
    d.text((size[0] // 2, size[1] // 2), str(label), fill=(200, 200, 200), anchor="mm",
           font=font("head", 40))
    return im


def ffmpeg():
    for p in (os.path.expanduser("~/.local/bin/ffmpeg"), "/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if os.path.exists(p):
            return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def probe_dur(path):
    try:
        err = subprocess.run([ffmpeg(), "-nostdin", "-i", path], capture_output=True, text=True).stderr
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", err)
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None
    except Exception:
        return None


class Vid:
    """Кадры видео по времени: v.at(t) — кадр момента src_start + t.

    size — размер выдачи; crop=(x0,y0,x1,y1) в долях исходного кадра (срезать чужие
    знаки); fit cover/contain; sharpen — лёгкая резкость при растяжке.
    Читается последовательно, скачок назад/далеко вперёд — переоткрытие.
    """

    def __init__(self, name, src_start=0.0, size=(W, H), fps=FPS, fit="cover",
                 crop=None, cx=0.5, cy=0.5, sharpen=0.0, loop=False, src_end=None, speed=1.0):
        self.src_end, self.speed = src_end, speed
        self.path = apath(name)
        self.size, self.fps, self.fit = size, fps, fit
        self.src_start, self.crop, self.cx, self.cy = src_start, crop, cx, cy
        self.sharpen, self.loop = sharpen, loop
        self.ok = os.path.exists(self.path)
        self.p, self.i, self.t_open, self.last, self.eof = None, -1, None, None, False
        self.label = os.path.splitext(name)[0]
        self.dur = probe_dur(self.path) if self.ok else None

    def _vf(self):
        w, h = self.size
        vf = []
        if self.crop:
            x0, y0, x1, y1 = self.crop
            vf.append("crop=iw*%.4f:ih*%.4f:iw*%.4f:ih*%.4f" % (x1 - x0, y1 - y0, x0, y0))
        if self.fit == "cover":
            vf.append("scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos" % (w, h))
            vf.append("crop=%d:%d:(iw-%d)*%.3f:(ih-%d)*%.3f" % (w, h, w, self.cx, h, self.cy))
        else:
            vf.append("scale=%d:%d:force_original_aspect_ratio=decrease:flags=lanczos" % (w, h))
            vf.append("pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=black" % (w, h))
        vf.append("fps=%d" % self.fps)
        return ",".join(vf)

    def _open(self, t):
        if self.p is not None:
            try:
                self.p.kill()
            except Exception:
                pass
        ss = self.src_start + t
        if self.dur:
            if self.loop:
                ss = ss % max(0.5, self.dur - 0.2)
            else:
                ss = min(ss, max(0.0, self.dur - 0.6))
        self.p = subprocess.Popen(
            [ffmpeg(), "-nostdin", "-loglevel", "error", "-ss", "%.3f" % ss, "-i", self.path,
             "-vf", self._vf(), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10 ** 7)
        self.t_open, self.i, self.eof = t, -1, False

    def at(self, t):
        if not self.ok:
            return placeholder(self.label, self.size)
        t = t * self.speed
        if self.src_end is not None:
            t = min(t, max(0.0, self.src_end - self.src_start - 0.05))
        if self.loop and self.dur:
            tt = (self.src_start + t) % max(0.5, self.dur - 0.2) - self.src_start
        else:
            tt = t
        want = int(round((tt - (self.t_open or 0.0)) * self.fps)) if self.t_open is not None else 0
        if self.p is None or want < self.i or want - self.i > self.fps * 3:
            self._open(tt)
            want = 0
        w, h = self.size
        while self.i < want and not self.eof:
            raw = self.p.stdout.read(w * h * 3)
            if len(raw) < w * h * 3:
                self.eof = True
                break
            self.last = Image.frombytes("RGB", (w, h), raw)
            if self.sharpen > 0:
                # резкость через PIL, не ffmpeg: unsharp-фильтр ffmpeg в этой связке
                # (scale+crop+unsharp) рвёт кадр — верх и низ получаются из разных
                # мгновений ("эффект телевизора"); PIL-маска того же эффекта не даёт.
                self.last = self.last.filter(ImageFilter.UnsharpMask(radius=2, percent=int(60 * self.sharpen), threshold=3))
            self.i += 1
        return self.last if self.last is not None else placeholder(self.label, self.size)


# ── речь Ольги: пословная расшифровка → реплики
_WORDS = None


def words():
    """список слов [{'t0','t1','w'}] по golos/olga.json"""
    global _WORDS
    if _WORDS is None:
        p = os.path.join(HERE, "golos", "olga.json")
        _WORDS = []
        if os.path.exists(p):
            for s in json.load(open(p, encoding="utf-8")):
                for w in s.get("words", []):
                    _WORDS.append({"t0": w["t0"], "t1": w["t1"], "w": w["w"].strip(), "seg": s["t0"]})
    return _WORDS


def _norm(s):
    return re.sub(r"[^а-яёa-z0-9]+", "", s.lower().replace("ё", "е"))


def _same(a, b):
    if a == b:
        return True
    if len(a) < 4 or len(b) < 4 or abs(len(a) - len(b)) > 2:
        return False
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def cue(phrase, after=0.0, default=None):
    """мастер-время начала фразы (первое слово), ищется от момента after"""
    ws = words()
    target = [_norm(x) for x in phrase.split() if _norm(x)]
    if not ws or not target:
        return default if default is not None else after
    n = len(target)
    for i in range(len(ws)):
        if ws[i]["t0"] < after - 0.05:
            continue
        ok = True
        for j in range(n):
            if i + j >= len(ws):
                ok = False
                break
            a, b = _norm(ws[i + j]["w"]), target[j]
            if not _same(a, b):
                ok = False
                break
        if ok:
            return ws[i]["t0"]
    return default if default is not None else after


def cue_end(phrase, after=0.0, default=None):
    """мастер-время конца фразы (последнее слово)"""
    t = cue(phrase, after, None)
    if t is None:
        return default if default is not None else after
    n = len([x for x in phrase.split() if _norm(x)])
    ws = words()
    for i in range(len(ws)):
        if abs(ws[i]["t0"] - t) < 1e-6:
            return ws[min(len(ws) - 1, i + n - 1)]["t1"]
    return t


def master_dur():
    p = os.path.join(HERE, "golos", "olga.mp3")
    d = probe_dur(p) if os.path.exists(p) else None
    return d or 531.37
