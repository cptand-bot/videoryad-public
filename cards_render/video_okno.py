# -*- coding: utf-8 -*-
"""ВИДЕО-ОКНО (29.11.2026) — маленькое видео из георадара в своей рамке,
рядом факты. Техника окна (`framed`) и класс чтения кадров по времени (`Vid`)
перенесены из `~/olga-digest/engine/studio.py`/`core.py`, один в один по
правилу «Верицы» — тот же приём, что уже стоит в `olga_cards.py`/
`verica_cards.py`, только фон и текстовая колонка свои.

ПОВОД: `template/dossier_otbor.py` отбраковывает вложения Телеграма ниже
800 px по длинной стороне (веб-превью, порог сцены) — живой случай 29.11,
тема «Ядерка-Беларусь»: 6 видео-постеров 320x180, все отклонены, материал
терялся целиком. Его прямое слово 29.11: такое видео не растягивать в мыло
и не выбрасывать — ставить в СВОЙ размер по центру/сбоку, рядом текст из
реплики, как уже сделано в «ОЛЬГА ДАЙДЖЕСТ» (скриншот-образец).

Возвращает RGB-кадр 1920×1080 (ждёт `render_cards`/`style_cards.render_anim`,
режим "frame" — функция сама не пишет mp4, за неё это делает рендерер).
"""
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
_TEMPLATE = os.path.join(os.path.dirname(HERE), "template")
if _TEMPLATE not in sys.path:
    sys.path.insert(0, _TEMPLATE)

import olga_core as oc
try:
    import palitra
except Exception:
    palitra = None
try:
    from olga_cards import _finish, _accent
except Exception:
    _accent = None
try:
    from olga_cards import _map_base, _geo, _rings, _name_ru, _focus_hit
except Exception:
    _map_base = None
    def _finish(img, out, real_t, dur, fi=0.25, fo=0.3):
        if out:
            img.save(out, quality=92)
            return out
        return img

W, H = oc.W, oc.H
SS = oc.SS
SAFE_X, SAFE_Y = 96, 54

clamp, smoother, seg, out_expo = oc.clamp, oc.smoother, oc.seg, oc.out_expo
layer, layer1, done, over, alpha, shadow = oc.layer, oc.layer1, oc.done, oc.over, oc.alpha, oc.shadow
tracked, text_w, fit_px = oc.tracked, oc.text_w, oc.fit_px
RED, WHITE, GREY, GREY2, BLUE, LINE = oc.RED, oc.WHITE, oc.GREY, oc.GREY2, oc.BLUE, oc.LINE

# СЛУЖЕБНЫЕ ПОМЕТКИ ИСТОЧНИКА НЕ ИДУТ В КАДР (24.12.2026, его прямое слово
# по готовым роликам 24.12: «зачем служебные метки тащить в кадр, кто знает,
# что такое георадар»). `card_put.py` уже отказывает такому значению на
# входе (та же дверь, тот же паттерн) — здесь ПОСЛЕДНЕЕ СИТО: если текст
# всё же дошёл до рисовалки в обход двери (прямой вызов функции, старое
# задание в очереди), служебная часть НЕ рисуется. Подписи по смыслу (имя,
# место, число) не трогаем — банится только название инструмента и ссылки.
_SLUZH_RE = re.compile(r"(?i)геораз\w*|георадар\w*|georadar|https?://|www\.|t\.me/|\bt\.me\b")


def _bez_sluzhebnogo(text):
    if text and _SLUZH_RE.search(str(text)):
        return ""
    return text


def _acc(channel):
    if _accent is not None:
        try:
            return _accent(channel)
        except Exception:
            pass
    return RED


# ─────────────────────────── чтение видео по времени ───────────────────────
def _ffmpeg():
    for p in (os.path.expanduser("~/.local/bin/ffmpeg"), "/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if os.path.exists(p):
            return p
    return "ffmpeg"


def _probe_dur(path):
    try:
        err = subprocess.run([_ffmpeg(), "-nostdin", "-i", path],
                             capture_output=True, text=True).stderr
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", err)
        return (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else None
    except Exception:
        return None


def _material_wh(path):
    """ширина×высота фото или видео (ffprobe/PIL); None — не узнали."""
    try:
        if str(path).lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".bmp")):
            with Image.open(path) as im:
                return im.size
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                              "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
        return (int(out[0]), int(out[1])) if len(out) >= 2 and out[0].isdigit() else None
    except Exception:
        return None


def _box_po_materialu(path, base=(900, 650), max_w=1100, max_h=820, min_w=420, min_h=360):
    """Рамка под пропорции материала (его слово 23.12): площадь ≈ base, стороны в пределах SAFE; неизвестно — base."""
    wh = _material_wh(path) if path else None
    if not wh or not wh[0] or not wh[1]:
        return base
    asp = wh[0] / wh[1]
    area = base[0] * base[1]
    w = (area * asp) ** 0.5; h = w / asp
    k = min(1.0, max_w / w, max_h / h); w *= k; h *= k
    if w < min_w:
        w = min_w; h = w / asp
    if h > max_h:
        h = max_h; w = h * asp
    if h < min_h:
        h = min_h; w = h * asp
    if w > max_w:
        w = max_w; h = w / asp
    return int(w) // 2 * 2, int(h) // 2 * 2


def _photo_contain(path, size, bg=(12, 12, 14)):
    """Фото ЦЕЛИКОМ внутри окна заданного размера (поля по краям), без обрезки — для экранов с фиксированной геометрией."""
    w, h = size
    try:
        im = Image.open(path).convert("RGB")
    except Exception:
        return _placeholder(os.path.basename(path or "нет файла"), size)
    sw, sh = im.size
    scale = min(w / sw, h / sh)
    nw, nh = max(1, int(sw * scale + 0.5)), max(1, int(sh * scale + 0.5))
    im = im.resize((nw, nh), Image.LANCZOS)
    out = Image.new("RGB", size, bg)
    out.paste(im, ((w - nw) // 2, (h - nh) // 2))
    return out


def _placeholder(label, size):
    im = Image.new("RGB", size, (40, 40, 48))
    d = ImageDraw.Draw(im)
    d.text((size[0] // 2, size[1] // 2), str(label)[:30], fill=(200, 200, 200),
           anchor="mm", font=oc.font("head", 32))
    return im


def _photo_frame(path, size):
    """Фото (не видео) в окно того же размера — та же обрезка под рамку
    (увеличить под меньшую сторону, обрезать лишнее), что у видео."""
    w, h = size
    # ЗАГЛУШКИ В КАДР НЕ ИДУТ (его слово 23.12, mv-2412 сц. 41): файла нет — ошибка рендера, карточка не рисуется,
    # гейт «карточка без файла» остановит до дашборда; серый прямоугольник с именем файла в эфир больше не уезжает
    try:
        im = Image.open(path).convert("RGB")
    except Exception as e:
        raise FileNotFoundError("video_okno: нет файла фото «%s» (%s)" % (path, e))
    sw, sh = im.size
    scale = max(w / sw, h / sh)
    nw, nh = int(sw * scale + 0.5), int(sh * scale + 0.5)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


class Vid:
    """Кадры видео: ОДИН проход ffmpeg с его собственным зацикливанием
    (`-stream_loop -1 -t <dur>`), разобранный в память по кадрам.

    Было: живой перескок потоком (seek + последовательное чтение, ручной
    пересчёт точки цикла). Баг, пойманный 29.11 на тесте: на границе длины
    исходника (секунда цикла) арифметика want/t_open расходилась с реальным
    EOF потока, и видео замирало на последнем прочитанном кадре навсегда —
    на двух разных секундах сцены (3с и 6с) выходил ОДИН И ТОТ ЖЕ кадр.
    Один проход с `-stream_loop` отдаёт цикл ffmpeg'у — он это умеет
    надёжно, велосипед не нужен."""

    def __init__(self, path, size, dur=7.0, fps=30, loop=True):
        self.path, self.size, self.fps = path, size, fps
        self.ok = bool(path) and os.path.isfile(path)
        self.frames = []
        if self.ok:
            self._extract(dur, loop)
        self.label = os.path.basename(path or "нет файла")

    def _vf(self):
        w, h = self.size
        return ("scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=%d:%d,fps=%d" % (w, h, w, h, self.fps))

    def _extract(self, dur, loop):
        w, h = self.size
        cmd = [_ffmpeg(), "-nostdin", "-loglevel", "error"]
        # КЛИП ЧИТАЕТСЯ С КОНЦА (его слово 16.12 по Ольге, в конвейер — 23.12): кульминация почти всегда в хвосте,
        # поэтому клип длиннее окна теряет НАЧАЛО, а не хвост. Запас 0,2 с, чтобы не упереться в EOF.
        try:
            full = float(_probe_dur(self.path) or 0.0)
        except Exception:
            full = 0.0
        if full > dur + 0.6 and os.environ.get("VIDEO_OKNO_S_NACHALA", "0") != "1":
            cmd += ["-ss", "%.3f" % (full - dur - 0.2)]
            loop = False
        if loop:
            cmd += ["-stream_loop", "-1"]
        cmd += ["-i", self.path, "-t", "%.3f" % max(0.2, dur), "-vf", self._vf(),
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        try:
            raw = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 timeout=90).stdout
        except Exception:
            raw = b""
        fb = w * h * 3
        n = len(raw) // fb if fb else 0
        self.frames = [Image.frombytes("RGB", (w, h), raw[i * fb:(i + 1) * fb]) for i in range(n)]
        if not self.frames:
            self.ok = False

    def at(self, t):
        if not self.ok or not self.frames:
            return _placeholder(self.label, self.size)
        idx = min(len(self.frames) - 1, max(0, int(round(t * self.fps))))
        return self.frames[idx]


_VIDS = {}


def _video_for(path, size, dur=7.0, fps=30):
    key = (path, size, round(dur, 2), fps)
    v = _VIDS.get(key)
    if v is None:
        v = Vid(path, size, dur=dur, fps=fps)
        _VIDS[key] = v
    return v


# ─────────────────────────────── окно с рамкой ──────────────────────────────
def _rounded_mask(size, r):
    m = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] * SS - 1, size[1] * SS - 1], radius=r * SS, fill=255)
    return m.resize(size, Image.LANCZOS)


def framed(img, box, k=1.0, r=14, accent=RED, label=None, live=True):
    """Картинка/кадр в окне box=(x,y,w,h): скругление, тень, тонкая рамка,
    бейдж «ВИДЕО» с пульсирующей точкой, подпись снизу. Порт `studio.framed`."""
    if k <= 0:
        return None
    x, y, w, h = box
    kk = out_expo(k)
    s = 0.92 + 0.08 * kk
    ww, hh = int(w * s), int(h * s)
    xx, yy = int(x + (w - ww) / 2), int(y + (h - hh) / 2)
    im = layer1()
    sh, pad = shadow((ww, hh), 26, int(150 * kk), r)
    im.paste(sh, (xx - pad, yy - pad), sh)
    pic = img.convert("RGBA").resize((ww, hh), Image.LANCZOS) if img.size != (ww, hh) else img.convert("RGBA")
    pic.putalpha(_rounded_mask((ww, hh), r))
    im.paste(pic, (xx, yy), pic)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([xx, yy, xx + ww - 1, yy + hh - 1], radius=r, outline=LINE + (255,), width=2)
    if live:
        d.rounded_rectangle([xx + 14, yy + 14, xx + 92, yy + 44], radius=4, fill=(6, 10, 18, 200))
        d.ellipse([xx + 19, yy + 24, xx + 29, yy + 34], fill=accent + (255,))
        d.text((xx + 40, yy + 30), "ВИДЕО", font=oc.font("head", 20), fill=WHITE + (255,), anchor="lm")
    if label:
        f = oc.font("head_r", 22)
        txt = label.upper()
        tw = d.textlength(txt, font=f) + 28
        # ОТСТУП ОТ КРАЯ (09.12.2026, улов usuario-c1): подпись росла вширь
        # без предела и вылезала за правый край окна/кадра (safe_area —
        # до 96px) на длинных словах. Полоса подписи не шире самого окна —
        # при переполнении сжимаем кегль, а не даём строке убежать за раму.
        max_tw = ww - 8
        if tw > max_tw:
            scale = max(0.5, (max_tw - 28) / (tw - 28))
            f = oc.font("head_r", max(14, int(22 * scale)))
            tw = min(d.textlength(txt, font=f) + 28, max_tw)
        d.rectangle([xx, yy + hh - 40, xx + tw, yy + hh], fill=(6, 10, 18, 210))
        d.rectangle([xx, yy + hh - 40, xx + 5, yy + hh], fill=accent + (255,))
        d.text((xx + 16, yy + hh - 20), txt, font=f, fill=WHITE + (255,), anchor="lm")
    return alpha(im, kk) if kk < 1 else im


# ───────────────────────────────── сама сцена ───────────────────────────────
def _map_in_box(box, k, acc, lon_c=0.0, lat_c=0.0, span=14.0,
                point_lon=None, point_lat=None, country="", kick=""):
    """Карта с кольцом-подсветкой, порт `olga_cards.karta_koltso`, но
    в ПРОИЗВОЛЬНЫЙ box вместо фиксированного полноэкранного 1400x820 —
    02.12.2026, его прямое слово: «география этой дамбы, где она
    находится... в Ольга Дайджест это очень хорошо реализовано, надо
    перетащить к себе эту логику»."""
    x, y, w, h = box
    if _map_base is None:
        return None
    cosl = max(0.2, __import__("math").cos(__import__("math").radians(lat_c)))
    dlon = span / 2
    dlat = span * (h / w) * cosl / 2
    lon = (lon_c - dlon, lon_c + dlon)
    lat = (lat_c - dlat, lat_c + dlat)
    base = _map_base((w, h), lon, lat, focus=country or None, accent=acc)

    ov = layer(w, h)
    d = ImageDraw.Draw(ov)

    def xy(lo, la):
        u = (lo - lon[0]) / (lon[1] - lon[0])
        v = 1 - (la - lat[0]) / (lat[1] - lat[0])
        return (u * w * SS, v * h * SS)

    # ПРАВИЛО: точка рисуется ТОЛЬКО если явно заданы point_lon/point_lat
    # Если они не заданы, карта покажет ТОЛЬКО контур страны без точки и подписи
    if point_lon is not None and point_lat is not None:
        plon = point_lon
        plat = point_lat
        px, py = xy(plon, plat)
        kp = seg(k, 0.4, 1.0)
        if kp > 0:
            for j in range(3):
                ph = (k * 0.7 + j * 0.33) % 1.0
                r = (8 + 46 * ph) * SS
                a = int(200 * (1 - ph) * kp)
                d.ellipse([px - r, py - r, px + r, py + r], outline=acc + (a,), width=2 * SS)
            r0 = 7 * SS
            d.ellipse([px - r0, py - r0, px + r0, py + r0], fill=acc + (int(255 * kp),))
            d.ellipse([px - 3 * SS, py - 3 * SS, px + 3 * SS, py + 3 * SS], fill=WHITE + (int(255 * kp),))
        if kick and kp > 0.3:
            kl = seg(kp, 0.3, 1.0)
            f = oc.font("head_r", 20 * SS)
            tw = text_w(d, kick.upper(), f, 0.1)
            lx, ly = px + 16 * SS, py - 20 * SS
            if lx + tw + 24 * SS > w * SS:
                lx = max(6 * SS, px - 16 * SS - tw - 20 * SS)
            ly = max(24 * SS, ly)
            d.rectangle([lx, ly - 16 * SS, lx + tw + 18 * SS, ly + 12 * SS], fill=(6, 10, 18, int(220 * kl)))
            d.rectangle([lx, ly - 16 * SS, lx + 3 * SS, ly + 12 * SS], fill=acc + (int(255 * kl),))
            tracked(d, lx + 10 * SS, ly + 3 * SS, kick.upper(), f, WHITE + (int(255 * kl),), 0.1)
    ov = done(ov, w, h)
    pic = Image.alpha_composite(base.convert("RGBA"), ov)
    return framed(pic, box, k=k, accent=acc, label=None, live=False)


def video_okno(out=None, t=None, video="", photo="", rows=None, kick="", title="",
               caption="", channel="", watermark="", dur=7.0, side="right",
               map_lon=None, map_lat=None, map_span=14.0,
               map_point_lon=None, map_point_lat=None, map_country="",
               map_kick="", sfx=None, **_):
    """ВИДЕО/ФОТО-ОКНО: маленький материал георадара (ниже порога сцены) в
    рамке СВОЕГО размера; рядом — либо колонка фактов, либо карта места
    (02.12.2026, добавлено по его слову — см. `_map_in_box`).
    --video путь.mp4 ИЛИ --photo путь.jpg (ровно один из двух)
    · --rows «факт» (повторять) — текстовая колонка, ЕСЛИ карта не задана
    · --map-lon/--map-lat (+ --map-point-lon/--map-point-lat, --map-country,
      --map-kick) — карта вместо колонки, та же подсветка, что у karta_koltso
    · --kick/--title — заголовок текстовой колонки (не используется с картой)
    · --caption — подпись под окном материала
    · --side right|left — с какой стороны окно (по умолчанию справа)."""
    kick = _bez_sluzhebnogo(kick); title = _bez_sluzhebnogo(title)
    caption = _bez_sluzhebnogo(caption); map_kick = _bez_sluzhebnogo(map_kick)
    # t=None — ПОСТЕР, НЕ СТАРТ АНИМАЦИИ (известная гоча арсенала): нужна
    # точка ПОСЛЕ появления всего (видео, колонки) и ДО угасания в конце.
    real_t = max(1.3, dur - 0.5) if t is None else t
    appear = smoother(seg(real_t, 0.1, 0.7))
    acc = _acc(channel)

    im = oc.studio_bg(real_t)

    # ОТСТУП ОТ КРАЯ — SAFE_X (05.12.2026, П-0722). Было: край окна (и его
    # подпись-label внутри framed()) сидел на голом `gap=64` при side=left —
    # ниже требуемых SAFE_X=96, safe_area отказывал на тексте подписи. `gap`
    # остаётся МЕЖдуэлементным зазором (окно ↔ текстовая колонка), а край
    # кадра всегда SAFE_X, с обеих сторон.
    # КОНТЕЙНЕР ПОДГОНЯЕТСЯ ПОД МАТЕРИАЛ, А НЕ МАТЕРИАЛ ПОД КОНТЕЙНЕР (его слово 23.12 по кадру ds-2412-1: вертикальный скрин
    # статьи в окне 900×650 резался до «losion in Serbien hat»): рамка берёт пропорции кадра/фото, материал внутри целиком.
    # Разные пропорции рамок от ролика к ролику — заодно и не шаблон. Колонка/карта остаются на прежнем месте.
    box_w, box_h = _box_po_materialu(photo or video)
    gap = 64
    if side == "left":
        vx = SAFE_X
        tx = SAFE_X + box_w + gap
    else:
        vx = W - SAFE_X - box_w
        tx = SAFE_X
    vy = (H - box_h) // 2

    if photo:
        frame = _photo_frame(photo, (box_w, box_h))
        is_video = False
    else:
        v = _video_for(video, (box_w, box_h), dur=dur, fps=30)
        frame = v.at(real_t)
        is_video = True
    win = framed(frame, (vx, vy, box_w, box_h), k=appear, accent=acc, label=caption, live=is_video)
    if win is not None:
        im = over(im, win)

    if map_lon is not None and map_lat is not None:
        map_win = _map_in_box((tx, vy, box_w, box_h), appear, acc,
                              lon_c=map_lon, lat_c=map_lat, span=map_span,
                              point_lon=map_point_lon, point_lat=map_point_lat,
                              country=map_country, kick=map_kick)
        if map_win is not None:
            im = over(im, map_win)
        return _finish(im.convert("RGB"), out, real_t, dur)

    # текстовая колонка — тот же стиль, что у device_scene: кикер + заголовок
    # + факты столбиком, появляются по одной (его правило 07.11 «левая
    # колонка не должна быть пустой»). ВЕРТИКАЛЬНОЕ ЦЕНТРИРОВАНИЕ (17.12.2026,
    # его прямое слово: «текст слева должен быть по центру, а не сверху» —
    # короткий контент раньше оставлял пустую нижнюю половину окна). Высота
    # блока считается ЗАРАНЕЕ, теми же формулами, что ниже в проходе отрисовки
    # (строка в строку), а старт `ty` ставится так, чтобы блок встал по
    # центру вертикали окна (vy..vy+box_h), не от верхнего края кадра.
    _rows_list = list(rows or [])[:5]
    _block_h = 0
    if kick:
        _block_h += 40
    if title:
        _block_h += 54 * len(oc.wrap(title, "head", 44, 540)[:3]) + 20
    _block_h += 20
    for _row in _rows_list:
        _block_h += 10 + 38 * len(oc.wrap(str(_row), "head_r", 32, 560)[:3]) + 22

    lay = layer()
    d = ImageDraw.Draw(lay)
    ty = vy + max(0, (box_h - _block_h) // 2)
    if kick:
        a0 = smoother(seg(real_t, 0.05, 0.4))
        if a0 > 0:
            d.rectangle([tx * SS, ty * SS, (tx + 10) * SS, (ty + 10) * SS], fill=acc + (int(255 * a0),))
            tracked(d, (tx + 24) * SS, (ty + 9) * SS, kick.upper(), oc.font("head_r", 24 * SS),
                    GREY + (int(230 * a0),), 0.18)
        ty += 40
    if title:
        a1 = smoother(seg(real_t, 0.15, 0.55))
        if a1 > 0:
            for i, ln in enumerate(oc.wrap(title, "head", 44, 540)[:3]):
                tracked(d, tx * SS, (ty + i * 54 + 44) * SS, ln, oc.font("head", 44 * SS),
                        WHITE + (int(255 * a1),), 0.01)
            ty += 54 * len(oc.wrap(title, "head", 44, 540)[:3]) + 20
    ty += 20
    for i, row in enumerate(list(rows or [])[:5]):
        ai = smoother(seg(real_t, 0.45 + 0.18 * i, 0.85 + 0.18 * i))
        if ai <= 0:
            continue
        dx = int((1 - out_expo(ai)) * 26)
        d.rectangle([(tx + dx) * SS, (ty + 6) * SS, (tx + dx + 26) * SS, (ty + 12) * SS],
                    fill=acc + (int(255 * ai),))
        for k, ln in enumerate(oc.wrap(str(row), "head_r", 32, 560)[:3]):
            tracked(d, (tx + dx + 40) * SS, (ty + 10 + k * 38) * SS, ln, oc.font("head_r", 32 * SS),
                    WHITE + (int(240 * ai),), 0.0)
        ty += 10 + 38 * len(oc.wrap(str(row), "head_r", 32, 560)[:3]) + 22
    im = over(im, done(lay))
    return _finish(im.convert("RGB"), out, real_t, dur)


def video_okno_dannye(out=None, t=None, video="", photo="", rows=None, kick="", title="",
                       caption="", channel="", watermark="", dur=7.0, side="right",
                       counter_total=None, counter_unit="", counter_kick="",
                       sfx=None, **_):
    """ВИДЕО-ОКНО + ДАННЫЕ (03.12.2026) — насыщенный стиль арсенальной
    «Дата-карты» (A1, `datamap.py`: пульс-кольца на точке, крупный
    акцентный счётчик с накоплением, датированная лента, тонкая красная
    пульс-волна по низу), но с тем, чего у A1 физически нет — своим окном
    видео/фото из георадара. Его прямое слово 03.12: «если оно не годится,
    как ты говоришь, физически нечем, значит сделать на её основе то, что
    физически есть чем. Положить его туда и сделать отдельным видом
    карточек».

    --video путь.mp4 ИЛИ --photo путь.jpg (как у video_okno, ровно одно)
    · --row «ДАТА|текст» (повторять, до 5) — датированная лента; без «|» —
      просто текст без плашки-даты
    · --counter-total N (+ --counter-unit, --counter-kick) — крупный
      акцентный счётчик; НЕТ настоящего числа — ключ не задавай, счётчик
      тогда просто не рисуется (правило A1: нет чисел — нет счётчика)
    · --kick/--title — заголовок колонки · --caption — подпись под окном
    · --side right|left."""
    kick = _bez_sluzhebnogo(kick); title = _bez_sluzhebnogo(title)
    caption = _bez_sluzhebnogo(caption); counter_kick = _bez_sluzhebnogo(counter_kick)
    real_t = max(1.5, dur - 0.6) if t is None else t
    appear = smoother(seg(real_t, 0.1, 0.7))
    acc = _acc(channel)
    im = oc.studio_bg(real_t)

    # ОТСТУП ОТ КРАЯ — SAFE_X (05.12.2026, П-0722), см. тот же фикс в
    # video_okno() чуть выше в файле.
    # КОНТЕЙНЕР ПОДГОНЯЕТСЯ ПОД МАТЕРИАЛ, А НЕ МАТЕРИАЛ ПОД КОНТЕЙНЕР (его слово 23.12 по кадру ds-2412-1: вертикальный скрин
    # статьи в окне 900×650 резался до «losion in Serbien hat»): рамка берёт пропорции кадра/фото, материал внутри целиком.
    # Разные пропорции рамок от ролика к ролику — заодно и не шаблон. Колонка/карта остаются на прежнем месте.
    box_w, box_h = _box_po_materialu(photo or video)
    gap = 64
    if side == "left":
        vx = SAFE_X
        tx = SAFE_X + box_w + gap
    else:
        vx = W - SAFE_X - box_w
        tx = SAFE_X
    vy = (H - box_h) // 2

    if photo:
        frame = _photo_frame(photo, (box_w, box_h))
        is_video = False
    else:
        v = _video_for(video, (box_w, box_h), dur=dur, fps=30)
        frame = v.at(real_t)
        is_video = True
    win = framed(frame, (vx, vy, box_w, box_h), k=appear, accent=acc, label=caption, live=is_video)
    if win is not None:
        im = over(im, win)

    # ПУЛЬС-КОЛЬЦА НА УГЛУ ОКНА — приём A1 (events_list на точке события):
    # три тающих кольца + плотная точка держат внимание на живом материале,
    # вместо того чтобы окно стояло просто статичной рамкой.
    corner_x = vx if side == "left" else vx + box_w
    corner_y = vy
    ring = layer()
    rd = ImageDraw.Draw(ring)
    for j in range(3):
        ph = (real_t * 0.5 + j * 0.33) % 1.0
        r = (10 + 42 * ph) * SS
        al = int(180 * (1 - ph) * appear)
        rd.ellipse([corner_x * SS - r, corner_y * SS - r,
                    corner_x * SS + r, corner_y * SS + r],
                   outline=acc + (al,), width=2 * SS)
    r0 = 7 * SS
    rd.ellipse([corner_x * SS - r0, corner_y * SS - r0,
                corner_x * SS + r0, corner_y * SS + r0],
               fill=acc + (int(255 * appear),))
    rd.ellipse([corner_x * SS - 3 * SS, corner_y * SS - 3 * SS,
                corner_x * SS + 3 * SS, corner_y * SS + 3 * SS],
               fill=WHITE + (int(255 * appear),))
    im = over(im, done(ring))

    lay = layer()
    d = ImageDraw.Draw(lay)
    ty = SAFE_Y + 40
    if kick:
        a0 = smoother(seg(real_t, 0.05, 0.4))
        if a0 > 0:
            d.rectangle([tx * SS, ty * SS, (tx + 10) * SS, (ty + 10) * SS], fill=acc + (int(255 * a0),))
            tracked(d, (tx + 24) * SS, (ty + 9) * SS, kick.upper(), oc.font("head_r", 24 * SS),
                    GREY + (int(230 * a0),), 0.18)
        ty += 40
    if title:
        a1 = smoother(seg(real_t, 0.15, 0.55))
        if a1 > 0:
            tlines = oc.wrap(title, "head", 38, 540)[:2]
            for i, ln in enumerate(tlines):
                tracked(d, tx * SS, (ty + i * 48 + 38) * SS, ln, oc.font("head", 38 * SS),
                        WHITE + (int(255 * a1),), 0.01)
            ty += 48 * len(tlines) + 14
        ty += 10

    # АКЦЕНТНЫЙ СЧЁТЧИК — приём A1: нет настоящего числа — не рисуем его
    # вообще (правило системы, см. комментарий в datamap.py про `counters`).
    if counter_total is not None and str(counter_total).strip():
        try:
            total = float(str(counter_total).replace(" ", "").replace(",", "."))
        except ValueError:
            total = None
        if total is not None:
            a2 = smoother(seg(real_t, 0.2, 0.45))
            kf = out_expo(seg(real_t, 0.25, 1.4))
            cur = total * kf
            shown = "{:,.0f}".format(cur).replace(",", " ")
            if counter_kick:
                fk = oc.font("head_r", 22 * SS)
                tracked(d, tx * SS, (ty + 10) * SS, counter_kick.upper(), fk,
                        GREY + (int(230 * a2),), 0.18)
            fn = oc.font("head", 86 * SS)
            tracked(d, tx * SS, (ty + 80) * SS, shown, fn, acc + (int(255 * a2),), 0.0)
            nw = text_w(d, shown, fn, 0.0)
            if counter_unit:
                fu = oc.font("head_l", 30 * SS)
                tracked(d, tx * SS + nw + 14 * SS, (ty + 80) * SS, counter_unit, fu,
                        WHITE + (int(255 * a2),), 0.1)
            ty += 130

    # ДАТИРОВАННАЯ ЛЕНТА — «ДАТА|текст» построчно; без «|» — просто текст,
    # та же логика появления по одной, что у обычного `video_okno`.
    for i, row in enumerate(list(rows or [])[:5]):
        ai = smoother(seg(real_t, 0.45 + 0.18 * i, 0.85 + 0.18 * i))
        if ai <= 0:
            continue
        dx = int((1 - out_expo(ai)) * 26)
        s = str(row)
        if "|" in s:
            date_s, text_s = s.split("|", 1)
        else:
            date_s, text_s = "", s
        yy = ty
        if date_s.strip():
            fd = oc.font("head_r", 23 * SS)
            tracked(d, (tx + dx) * SS, (yy + 6) * SS, date_s.strip(), fd,
                    acc + (int(235 * ai),), 0.14)
            yy += 32
        d.rectangle([(tx + dx) * SS, (yy + 6) * SS, (tx + dx + 26) * SS, (yy + 12) * SS],
                    fill=acc + (int(255 * ai),))
        tlines = oc.wrap(text_s.strip(), "head_r", 30, 560)[:2]
        for k, ln in enumerate(tlines):
            tracked(d, (tx + dx + 40) * SS, (yy + 10 + k * 36) * SS, ln, oc.font("head_r", 30 * SS),
                    WHITE + (int(240 * ai),), 0.0)
        ty = yy + 10 + 36 * len(tlines) + 20

    im = over(im, done(lay))

    # КРАСНАЯ ПУЛЬС-ВОЛНА ПО НИЖНЕМУ КРАЮ — декоративная, приём A1 (нижний
    # график area+line); не изображает данных, просто держит низ кадра живым.
    wave = layer()
    wd = ImageDraw.Draw(wave)
    gy = int(H * 0.92)
    pts = []
    n = 48
    for i in range(n + 1):
        x = i / n * W
        ph2 = x / 140.0 - real_t * 1.3
        yy2 = gy + math.sin(ph2) * 10 * appear
        pts.append((x * SS, yy2 * SS))
    if len(pts) > 1:
        wd.line(pts, fill=acc + (int(110 * appear),), width=2 * SS)
    im = over(im, done(wave))

    return _finish(im.convert("RGB"), out, real_t, dur)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("video", nargs="?", default="")
    p.add_argument("out")
    p.add_argument("--photo", default="", help="фото вместо видео (ровно один из двух)")
    p.add_argument("--kick", default="")
    p.add_argument("--title", default="маленькое видео, своя рамка")
    p.add_argument("--caption", default="")
    p.add_argument("--row", dest="rows", action="append", default=[])
    p.add_argument("--side", default="right")
    p.add_argument("--map-lon", dest="map_lon", type=float, default=None)
    p.add_argument("--map-lat", dest="map_lat", type=float, default=None)
    p.add_argument("--map-span", dest="map_span", type=float, default=14.0)
    p.add_argument("--map-point-lon", dest="map_point_lon", type=float, default=None)
    p.add_argument("--map-point-lat", dest="map_point_lat", type=float, default=None)
    p.add_argument("--map-country", dest="map_country", default="")
    p.add_argument("--map-kick", dest="map_kick", default="")
    a = p.parse_args()
    kw = dict(video=a.video, photo=a.photo, kick=a.kick, title=a.title,
              caption=a.caption, rows=a.rows, side=a.side,
              map_lon=a.map_lon, map_lat=a.map_lat, map_span=a.map_span,
              map_point_lon=a.map_point_lon, map_point_lat=a.map_point_lat,
              map_country=a.map_country, map_kick=a.map_kick)
    if a.out.endswith(".mp4"):
        sys.path.insert(0, _TEMPLATE)
        import style_cards as sc
        sc.render_anim(video_okno, kw, 7.0, a.out, fps=30, anim_seconds=2.0, tail_zoom=0.0)
    else:
        video_okno(a.out, **kw)
    print("готово:", a.out)
