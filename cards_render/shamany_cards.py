# -*- coding: utf-8 -*-
"""ДВАДЦАТЬ ПРИЁМОВ ИЗ «ШАМАНОВ» (12.12.2026, его прямое слово — «забрать именно
так, как сделал Fable, один в один»), перенесены в боевой news-video.

Источник — kino-dok, копия движка Ванги, фильм «Шаманы о Путине»
(~/projects/videoryad-cloud-shest/shamany). Тела функций — ДОСЛОВНО как в
фильме (не переписаны заново), чтобы визуально совпадало с оригиналом;
адаптированы только: 1) входные данные — там, где в фильме был жёсткий
film-specific словарь/путь, здесь обычные параметры дверцы card_put.py
(--text/--accent/--kick/--photo/--row/--item); 2) цвет акцента — в фильме был
фиксированный красный, здесь `_accent(channel)` — у каждого канала своя
гамма (его правило «каждому каналу своя гамма», новости должны уметь ВСЕ
четыре канала: 5 МИНУТ, ПЛАНЕТА, ДИПЛОМАТИЯ СИЛЫ, ПЕРЕВОД С ДИПЛОМАТИЧЕСКОГО).

Фон у всех карточек — общая графитовая бумага (shamany_vfx.dark_bg), как в
фильме; это не кадр ролика, значит photo/video не обязателен.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import shamany_core as C
import shamany_vfx as V
import shamany_fx as fx
from shamany_core import W, H, SS
from shamany_vfx import SAFE_X

try:
    import palitra
except Exception:
    palitra = None


def _accent(channel):
    if palitra is not None and channel:
        try:
            return tuple(palitra.accent(channel, tiho=True))
        except Exception:
            pass
    return C.RED


def _kicker(img, text, channel, y=96):
    if not text:
        return img
    col = _accent(channel)
    lay = C.text_layer([text.strip().upper()], "head_l", 32, col, SAFE_X, y,
                        anchor="ls", track=0.14)
    return Image.alpha_composite(img.convert("RGBA"), lay)


def _bg(seed=7):
    return V.dark_bg(seed=seed).convert("RGBA")


def _finish(img, out):
    img = img.convert("RGB")
    if out:
        img.save(out, quality=92)
        return out
    return img


def _foto_otpechatok(photo="", video="", lines=(), w=480, h=460):
    """Фото/кадр видео на «бумажном отпечатке» с подписью — ТОТ ЖЕ приём,
    что в video_card (P43), вынесен сюда 17.12.2026, чтобы другие виды
    добавляли фото-половину ИМЕННО этим, не своим собственным вариантом
    (его прямое слово: не изобретать по-другому). Возвращает None, если
    фото/видео не передано или файл не найден — вызывающий код тогда просто
    не композит ничего (поведение без фото не меняется)."""
    im = None
    if photo and os.path.isfile(photo):
        im = Image.open(photo).convert("RGB")
    elif video and os.path.isfile(video):
        try:
            from moviepy.editor import VideoFileClip
            clip = VideoFileClip(video)
            im = Image.fromarray(clip.get_frame(min(1.0, clip.duration / 2))).convert("RGB")
            clip.close()
        except Exception:
            im = None
    if im is None:
        return None
    s_ = 2
    m = 12 * s_
    lines = [l for l in lines if l]
    card = C.paper(w * s_, h * s_, seed=5 + len(lines), tone=(236, 232, 222), dark=0.0).convert("RGB")
    cap_h = (int(44 * 1.25) * len(lines) + 10) * s_ if lines else 0
    box = (m, m, w * s_ - m, h * s_ - m - cap_h)
    bw_, bh_ = box[2] - box[0], box[3] - box[1]
    r = max(bw_ / im.size[0], bh_ / im.size[1])
    ph = im.resize((max(1, int(im.size[0] * r)), max(1, int(im.size[1] * r))), Image.LANCZOS)
    x0 = (ph.size[0] - bw_) // 2
    y0 = (ph.size[1] - bh_) // 2
    ph = V.grade(ph.crop((x0, y0, x0 + bw_, y0 + bh_)), 0.6)
    card.paste(ph, (box[0], box[1]))
    d = ImageDraw.Draw(card)
    d.rectangle(box, outline=(120, 110, 95), width=2)
    if lines:
        yy = h * s_ - m - cap_h + int(44 * 1.15) * s_
        for ln in lines:
            d.text((m + 4 * s_, yy), ln, font=C.font("serif_i", 44 * s_), fill=(74, 66, 58))
            yy += int(44 * 1.25) * s_
    return card.resize((w, h), Image.LANCZOS).convert("RGBA")


# ─────────────────────────── P30 — бейдж-метка ──────────────────────────
MARKS_GLYPH = {"mic": "mic", "bars": "bars", "cloud": "cloud"}


def badge(out=None, t=None, accent="", kick="", channel="", watermark="",
          glyph="mic", dur=3.0, **_):
    """D16-Ш1. --accent — слово на плашке (по умолчанию «СКАЗАЛ САМ»);
    --kick — подпись сверху кадра."""
    text = (accent or "СКАЗАЛ САМ").strip()
    acc = _accent(channel)
    img = _bg(11)
    # БОЛЬШАЯ ПРИЗРАЧНАЯ НАДПИСЬ ЗА ПЛАШКОЙ (17.12.2026, его слово: «вот это
    # вот что за бздюлька, 95% экрана пусто» — у `badge` длительность бывает
    # 8-10+ с на одну и ту же неподвижную плашку в центре чёрного кадра,
    # особенно в первой минуте, где «нельзя отпускать взгляд ничем». Сама
    # плашка по приёму остаётся плашкой (кадр не меняем на другой вид) —
    # просто фон за ней больше не пустой чёрный лист, а крупное слово ВО ВЕСЬ
    # КАДР тем же текстом, еле заметное, тем же акцентным цветом.
    _glay = C.text_layer([text.upper()], "head", int(W * 0.17 / SS), acc,
                          W / 2, H * 0.5, anchor="mm", track=0.02, a=0.10)
    img = Image.alpha_composite(img, _glay)
    k = 1.0
    kk = C.out_back(C.clamp(k))
    sc = 1.3 * (0.6 + 0.4 * kk)
    px = 44
    f = C.font("head", int(px * sc * SS))
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = C.text_w(d0, text, f, 0.1) / SS
    r = px * 0.55 * sc
    pad = px * 0.55 * sc
    w = tw + r * 2.6 + pad * 2.2
    h = px * 1.9 * sc
    cx, cy = W / 2, H / 2
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    box = [(cx - w / 2) * SS, (cy - h / 2) * SS, (cx + w / 2) * SS, (cy + h / 2) * SS]
    d.rounded_rectangle(box, int(h * 0.3 * SS), fill=(14, 14, 17, 210),
                         outline=acc + (255,), width=int(3 * SS))
    gx = (cx - w / 2 + pad + r * 1.1) * SS
    _glyph(d, glyph, gx, cy * SS, r, C.WHITE + (255,))
    C.tracked(d, (cx - w / 2 + pad + r * 2.6) * SS, (cy + px * 0.36 * sc) * SS,
              text, f, C.WHITE + (255,), 0.1)
    img = Image.alpha_composite(img, C.done(lay))
    img = _kicker(img, kick, channel)
    return _finish(img, out)


def _glyph(d, kind, x, y, r, col):
    s = SS
    if kind == "mic":
        d.rounded_rectangle([x - r * 0.42 * s, y - r * 1.1 * s, x + r * 0.42 * s, y + r * 0.25 * s],
                             int(r * 0.42 * s), fill=col)
        d.arc([x - r * 0.75 * s, y - r * 0.55 * s, x + r * 0.75 * s, y + r * 0.6 * s], 0, 180, fill=col, width=int(3 * s))
        d.rectangle([x - 1.5 * s, y + r * 0.6 * s, x + 1.5 * s, y + r * 1.05 * s], fill=col)
        d.rectangle([x - r * 0.45 * s, y + r * 1.05 * s, x + r * 0.45 * s, y + r * 1.15 * s], fill=col)
    elif kind == "bars":
        d.rectangle([x - r * 1.1 * s, y - r * 0.25 * s, x + r * 1.1 * s, y + r * 0.05 * s], fill=col)
        d.rectangle([x - r * 0.7 * s, y + r * 0.35 * s, x + r * 0.7 * s, y + r * 0.65 * s], fill=col)
    else:
        d.rounded_rectangle([x - r * 1.1 * s, y - r * 0.9 * s, x + r * 1.1 * s, y + r * 0.5 * s],
                             int(r * 0.35 * s), outline=col, width=int(3 * s))
        d.polygon([(x - r * 0.5 * s, y + r * 0.45 * s), (x - r * 0.2 * s, y + r * 0.45 * s),
                   (x - r * 0.75 * s, y + r * 1.05 * s)], fill=col)


# ─────────────────────── P31 — публикация-карточка ──────────────────────
def _page_card(photo, outlet, date, head, line, size=(1280, 760)):
    cw, ch = size
    if photo and os.path.isfile(photo):
        im = Image.open(photo).convert("RGB")
        iw, ih = im.size
        hh = iw * ch / cw
        crop = im.crop((0, 0, iw, int(min(ih, hh))))
        return crop.resize((cw, ch), Image.LANCZOS)
    card = Image.new("RGB", (cw, ch), (244, 242, 238))
    d = ImageDraw.Draw(card)
    d.rectangle([0, 0, cw, 92], fill=(22, 22, 26))
    d.text((48, 46), outlet or "ИСТОЧНИК", font=C.font("black", 44), fill=(245, 245, 245), anchor="lm")
    d.text((cw - 48, 46), (date or "").upper(), font=C.font("head_l", 30), fill=(190, 190, 190), anchor="rm")
    y = 170
    for ln in C.wrap(head or "", "sans_b", 54, cw - 96):
        d.text((48, y), ln, font=C.font("sans_b", 54), fill=(20, 20, 24))
        y += 66
    y += 30
    d.rectangle([48, y, cw - 48, y + 2], fill=(200, 200, 200))
    y += 36
    for ln in C.wrap(line or "", "serif", 40, cw - 96):
        d.text((48, y), ln, font=C.font("serif", 40), fill=(40, 40, 44))
        y += 52
    return card


def _page_card_s_foto(photo, outlet, date, head, line, size=(1280, 760)):
    """Та же газетная карточка, что `_page_card`, НО с фото: раньше --photo
    у card_in ПОЛНОСТЬЮ заменяло газетный текст одним кадром без единой
    подписи (18.12.2026, живой случай: его прямое слово «вставить фото,
    обогатить» — а карточка вместо этого осталась БЕЗ заголовка вообще).
    Теперь фото — верхние ~42% карты, снизу та же шапка издания + заголовок
    + строка текста, что и в типографском варианте."""
    cw, ch = size
    card = Image.new("RGB", (cw, ch), (244, 242, 238))
    d = ImageDraw.Draw(card)
    ph = int(ch * 0.42)
    if photo and os.path.isfile(photo):
        im = Image.open(photo).convert("RGB")
        iw, ih = im.size
        hh = iw * ph / cw
        crop = im.crop((0, 0, iw, int(min(ih, hh))))
        card.paste(crop.resize((cw, ph), Image.LANCZOS), (0, 0))
    d.rectangle([0, ph, cw, ph + 92], fill=(22, 22, 26))
    d.text((48, ph + 46), outlet or "ИСТОЧНИК", font=C.font("black", 44), fill=(245, 245, 245), anchor="lm")
    d.text((cw - 48, ph + 46), (date or "").upper(), font=C.font("head_l", 30), fill=(190, 190, 190), anchor="rm")
    y = ph + 92 + 48
    for ln in C.wrap(head or "", "sans_b", 48, cw - 96):
        d.text((48, y), ln, font=C.font("sans_b", 48), fill=(20, 20, 24))
        y += 58
    y += 20
    d.rectangle([48, y, cw - 48, y + 2], fill=(200, 200, 200))
    y += 30
    for ln in C.wrap(line or "", "serif", 36, cw - 96):
        if y > ch - 40:
            break
        d.text((48, y), ln, font=C.font("serif", 36), fill=(40, 40, 44))
        y += 46
    return card


def card_in(out=None, t=None, text="", title="", author="", kick="", source="",
            photo="", channel="", watermark="", dur=3.0, **_):
    """D16-Ш2. Карточка публикации на весь кадр: --author — издание,
    --kick — дата, --title — заголовок, --text — первая строка текста,
    --photo — настоящий скрин/тематическое фото (необязательно; ЕСТЬ фото —
    карта делится на фото сверху + ту же шапку/заголовок/строку снизу, а не
    голый кадр без единой подписи)."""
    img = _bg(13)
    if photo and os.path.isfile(photo):
        card = _page_card_s_foto(photo, author, kick, title, text)
    else:
        card = _page_card(photo, author, kick, title, text)
    # УКРУПНЕНО 18.12.2026 (его прямое слово: «карточка маленькая, сделай
    # больше, укрупни шрифты») — было scale=0.62 (карточка читалась как
    # маленькая вкладка браузера посреди тёмного кадра). 0.92 — почти во
    # всю безопасную ширину кадра, текст внутри растёт вместе с размером
    # холста (шрифты в _page_card не трогаем — они уже крупнее вместе с
    # картой).
    lay = V.card_layer(card, W / 2, H / 2, scale=0.92, tilt=-0.4, rot=2.0, a=1.0)
    img = Image.alpha_composite(img, lay)
    if source:
        acc = _accent(channel)
        lay2 = C.layer()
        d = ImageDraw.Draw(lay2)
        x, y = W - SAFE_X, 250
        C.tracked(d, x * SS, y * SS, source, C.font("head", 56 * SS), C.WHITE + (255,), 0.08, "rs")
        d.rectangle([(x - 170) * SS, (y + 14) * SS, x * SS, (y + 17) * SS], fill=acc + (255,))
        img = Image.alpha_composite(img, C.done(lay2))
    return _finish(img, out)


# ───────────────────── P32 — цепочка карточек ───────────────────────────
def chain_cards(out=None, t=None, kick="", channel="", watermark="",
                kadry=None, dur=4.0, **_):
    """D16-Ш3. До пяти карточек в ряд, связаны пунктиром. --kadr «путь.jpg=
    подпись», повторить 2-5 раз (путь можно пустым — тогда просто бумажный
    бланк с подписью)."""
    kadry = [tuple((str(p).split("=", 1) + [""])[:2]) for p in (kadry or [])][:5] \
        or [("", "ПУБЛИКАЦИЯ %d" % (i + 1)) for i in range(5)]
    acc = _accent(channel)
    img = _bg(17)
    n = len(kadry)
    xs = [SAFE_X + 140 + (W - 2 * SAFE_X - 280) * i / max(1, n - 1) for i in range(n)]
    y = H * 0.56
    if n > 1:
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        x = xs[0] + 120
        xend = xs[-1] - 20
        while x < xend:
            d.line([(x * SS, y * SS), ((x + 18) * SS, y * SS)], fill=acc + (230,), width=4 * SS)
            x += 30
        img = Image.alpha_composite(img, C.done(lay))
    for i, (photo, caption) in enumerate(kadry):
        card = _page_card(photo, caption, "", "", "", size=(640, 460))
        lay = V.card_layer(card, xs[i], y, scale=0.33, tilt=0.0, rot=(-3 + i * 1.5), a=1.0)
        img = Image.alpha_composite(img, lay)
        lab = C.text_layer([caption.upper()], "head_l", 26, C.GREY_L, xs[i], y + 110,
                            anchor="ms", track=0.3, a=1.0)
        img = Image.alpha_composite(img, lab)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P33 — хронология по секундам ─────────────────────
def chrono_frame(out=None, t=None, video="", photo="", kick="", title="",
                  counter_total=None, channel="", watermark="", side="right",
                  dur=5.0, **_):
    """D16-Ш4. Телефон с видео/фото в рамке + счётчик секунд и полоса хода —
    «разбор по секундам», не только по датам. --video/--photo — материал,
    --counter-total — длительность в секундах (по умолчанию длина видео)."""
    if counter_total is not None and str(counter_total).strip():
        try:
            counter_total = float(str(counter_total).replace(",", "."))
        except ValueError:
            counter_total = None
    else:
        counter_total = None
    img = _bg(21)
    PH_W, PH_H = 540, 960
    cx = W * 0.26 if side != "left" else W * 0.74
    if video and os.path.isfile(video):
        try:
            from moviepy.editor import VideoFileClip
            clip = VideoFileClip(video)
            total = counter_total or clip.duration
            frame = clip.get_frame(min(1.0, clip.duration / 2))
            ph = Image.fromarray(frame).convert("RGB")
            clip.close()
        except Exception:
            ph, total = Image.new("RGB", (PH_W, PH_H), (30, 30, 34)), counter_total or 22
    elif photo and os.path.isfile(photo):
        ph, total = Image.open(photo).convert("RGB"), counter_total or 22
    else:
        ph, total = Image.new("RGB", (PH_W, PH_H), (30, 30, 34)), counter_total or 22
    ph = V._cover(ph, (PH_W, PH_H)) if hasattr(V, "_cover") else ph.resize((PH_W, PH_H))
    frame_im = Image.new("RGBA", (PH_W + 16, PH_H + 16), (10, 10, 12, 255))
    frame_im.paste(ph, (8, 8))
    mask = Image.new("L", frame_im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, frame_im.size[0], frame_im.size[1]], 44, fill=255)
    frame_im.putalpha(mask)
    img.alpha_composite(frame_im, (int(cx - frame_im.size[0] / 2), int(H / 2 - frame_im.size[1] / 2)))
    acc = _accent(channel)
    x0, y0 = int(cx - PH_W / 2), int(H / 2 + PH_H / 2 + 60)
    s = min(total * 0.5, total)
    txt = "0:%02d / 0:%02d" % (int(s), int(round(total)))
    lay = C.text_layer([txt], "head_r", 40, C.WHITE, x0, y0, "ls", 0.06)
    d = ImageDraw.Draw(lay)
    d.rectangle([x0 * SS, (y0 + 18) * SS, (x0 + 420) * SS, (y0 + 22) * SS], fill=(90, 92, 98, 255))
    d.rectangle([x0 * SS, (y0 + 18) * SS, (x0 + 420 * 0.5) * SS, (y0 + 22) * SS], fill=acc + (255,))
    img = Image.alpha_composite(img, lay)
    if title:
        lab = C.text_layer([title.upper()], "head", 46, C.WHITE, W / 2, H * 0.18, "ms", 0.1)
        img = Image.alpha_composite(img, lab)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P34 — город-полароид ──────────────────────────────
def city_polaroid(out=None, t=None, photo="", accent="", kick="", channel="",
                   watermark="", dur=3.0, **_):
    """D16-Ш5. Полароидный снимок (--photo) с подписью города (--accent)
    выезжает в кадр с лёгким поворотом и тенью."""
    img = _bg(23)
    w, h = 420, 460
    if photo and os.path.isfile(photo):
        tex = V.portret(photo, w, h, [accent or ""], bw=False, cy_crop=0.4)
    else:
        tex = _page_card("", accent or "", "", "", "", size=(w, h))
    cx, cy = W / 2, H / 2
    t2 = tex.resize((w, h), Image.LANCZOS).rotate(-4, Image.BICUBIC, expand=True).convert("RGBA")
    sh, sx, sy = fx.shadow_of(t2.size, W / 2, -300.0, cx, cy, blur=16, a=150)
    img.alpha_composite(sh, (sx, sy))
    img.alpha_composite(t2, (int(cx - t2.size[0] / 2), int(cy - t2.size[1] / 2)))
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P35 — монета-символ ───────────────────────────────
def coin_layer(out=None, t=None, accent="", title="", kick="", channel="",
               watermark="", photo="", video="", dur=3.0, **_):
    """D16-Ш6. Крупная золотая монета с подписью (--accent — слово в центре,
    --title — подпись под ней). --photo/--video (необязательно) — фото-
    отпечаток слева, тем же приёмом, что в video_card (P43)."""
    img = _bg(27)
    insert = _foto_otpechatok(photo, video)
    if insert is not None:
        img = Image.alpha_composite(img, V.card_layer(insert, W * 0.24, H * 0.52, scale=0.62, tilt=-2.0, rot=2.0))
    cx, cy, r = (W * 0.68 if insert is not None else W / 2), H / 2, 220
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    tone, dark = (206, 186, 120), (120, 100, 50)
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=tone + (255,), outline=dark + (255,), width=4 * SS)
    d.ellipse([(cx - r * 0.82) * SS, (cy - r * 0.82) * SS, (cx + r * 0.82) * SS, (cy + r * 0.82) * SS], outline=dark + (255,), width=2 * SS)
    C.tracked(d, cx * SS, (cy + r * 0.12) * SS, (accent or "МОНЕТА").upper(), C.font("head", int(r * 0.34 * SS)), dark + (255,), 0.1, "ms")
    if title:
        C.tracked(d, cx * SS, (cy + r * 0.42) * SS, title.upper(), C.font("head_l", int(r * 0.13 * SS)), dark + (255,), 0.3, "ms")
    img = Image.alpha_composite(img, C.done(lay))
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P36 — трещины расползаются ────────────────────────
# ───────────────────── P38 — пустое досье ────────────────────────────────
def dossier_empty(out=None, t=None, title="", rows=None, kick="", channel="",
                   watermark="", photo="", video="", dur=3.0, **_):
    """D16-Ш8. Карточка-досье с пустыми строками рядом с силуэтом-заглушкой
    и знаком вопроса. --title — шапка («женщина во главе России»), --row
    «поле=значение» (пусто — просто черта, значение — красным). --photo/
    --video (необязательно) — если есть, слева встаёт фото-отпечаток (тот
    же приём, что в video_card/P43) ВМЕСТО силуэта-заглушки."""
    rows = [tuple((str(r).split("=", 1) + [""])[:2]) for r in (rows or [])] \
        or [("ИМЯ", ""), ("ВОЗРАСТ", ""), ("СЕМЬЯ", ""), ("ГОД", "")]
    acc = _accent(channel)
    img = _bg(33)
    cx, cy, hgt = W * 0.17, H * 0.52, 420
    insert = _foto_otpechatok(photo, video)
    if insert is not None:
        img = Image.alpha_composite(img, V.card_layer(insert, cx, cy, scale=0.62, tilt=-2.0, rot=2.0))
    else:
        # силуэт слева (фото нет)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        hh = hgt
        r = hh * 0.17
        hy = cy - hh * 0.28
        col = (70, 70, 76, 255)
        d.ellipse([(cx - r) * SS, (hy - r) * SS, (cx + r) * SS, (hy + r) * SS], fill=col)
        sw = hh * 0.62
        d.rounded_rectangle([(cx - sw / 2) * SS, (hy + r * 1.25) * SS, (cx + sw / 2) * SS, (cy + hh * 0.5) * SS],
                             int(sw * 0.35 * SS), fill=col)
        C.tracked(d, cx * SS, (hy - r * 0.95) * SS, "?", C.font("head", int(r * 1.5 * SS)), acc + (255,), 0.0, "ms")
        img = Image.alpha_composite(img, C.done(lay))
    # карточка справа
    cw, ch = 760, 620
    cx2, cy2 = W * 0.62, H * 0.52
    card = Image.new("RGBA", (cw, ch), (226, 222, 212, 255))
    d2 = ImageDraw.Draw(card)
    d2.rectangle([0, 0, cw, 6], fill=(30, 28, 26, 255))
    d2.text((40, 40), "ДОСЬЕ", font=C.font("black", 46), fill=(30, 28, 26))
    d2.text((cw - 40, 50), (title or "").upper(), font=C.font("head_l", 26), fill=(90, 86, 80), anchor="ra")
    y = 140
    for name, val in rows:
        d2.text((40, y), name.upper(), font=C.font("head_r", 32), fill=(40, 38, 36))
        lx0 = 480
        d2.line([(lx0, y + 36), (lx0 + 420, y + 36)], fill=(60, 56, 52) if not val else tuple(acc), width=3)
        if val:
            d2.text((lx0 + 10, y + 10), val.upper(), font=C.font("head_r", 26), fill=tuple(acc))
        y += 95
    img.alpha_composite(card, (int(cx2 - cw / 2), int(cy2 - ch / 2)))
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P39 — глитч-разрыв кадра ──────────────────────────
def glitch(out=None, t=None, photo="", video="", text="", kick="", channel="",
           watermark="", k=0.6, dur=1.0, **_):
    """D16-Ш9. Короткий цифровой разрыв поверх кадра: горизонтальные полосы
    со сдвигом, R/B расходятся. --photo/--video — базовый кадр, без них —
    тёмный фон. --text — крупная подпись поверх (например, год)."""
    if photo and os.path.isfile(photo):
        base = Image.open(photo).convert("RGB").resize((W, H))
    else:
        base = _bg(37).convert("RGB")
    out_im = fx.glitch(base, k)
    img = out_im.convert("RGBA")
    if text:
        lab = C.text_layer([text], "black", 160, _accent(channel), W / 2, H * 0.52, "ms", 0.0)
        img = Image.alpha_composite(img, lab)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P41 — записка печатается ──────────────────────────
def note_typed(out=None, t=None, text="", author="", kick="", channel="",
               watermark="", photo="", video="", dur=4.0, **_):
    """D16-Ш10. Рукописная записка на листке, печатается по буквам.
    --text — строки через «|», --author — подпись в углу. --photo/--video
    (необязательно) — фото-отпечаток слева, тот же приём, что в video_card.

    ТЕКСТ ПЕЧАТАЕТСЯ ПО ВСЕЙ СЦЕНЕ, НЕ ФИКСИРОВАННЫМ ОКНОМ (24.12.2026, тот
    же класс мины, что `pismo` поймала 18.12: окно печати было отвязано от
    `dur`, и на длинной сцене фраза обрывалась на полуслове, а остаток
    сцены держал тот же кадр). Скорость = все знаки записки, делённые на
    `max(1,5 с, dur − 1,5 с)` — текст дописан минимум за 1,5 с до конца
    сцены, одинаково с остальными печатающими видами (`pismo`, `qa_scene`).
    Подпись `--author» приходит, только когда записка дописана."""
    real_t = t if t is not None else max(0.0, dur - 0.3)
    img = _bg(41)
    insert = _foto_otpechatok(photo, video)
    if insert is not None:
        img = Image.alpha_composite(img, V.card_layer(insert, W * 0.24, H * 0.52, scale=0.62, tilt=-2.0, rot=2.0))
    cx, cy, w, h = (W * 0.68 if insert is not None else W / 2), H / 2, 900, 520
    card = Image.new("RGB", (w, h), (238, 232, 218))
    d = ImageDraw.Draw(card)
    for ln_y in range(60, h - 40, 46):
        d.line([(40, ln_y), (w - 40, ln_y)], fill=(210, 200, 182), width=2)
    # ПЕРЕНОС ПО ШИРИНЕ, НЕ ГОЛЫЙ split("|") (17.12.2026, живой случай
    # usuario-86: «Нидерланд» вместо «Нидерланды» — строка рисовалась
    # ОДНИМ куском от x=70 без замера, при недостатке места буквы просто
    # срезало краем холста. Предпроверка в card_put.py («~44 знака влезает»)
    # не совпадает с реальной шириной этого шрифта. `|` в тексте — это
    # НАМЕРЕННЫЙ разрыв абзаца (автор так расставил), внутри него каждый
    # кусок переносим по словам, если не влезает.
    _f_note = C.font("serif_i", 54)
    _maxw_note = w - 140
    def _перенос(s):
        out, cur = [], ""
        for слово in s.split():
            проба = (cur + " " + слово).strip()
            if d.textlength(проба, font=_f_note) <= _maxw_note or not cur:
                cur = проба
            else:
                out.append(cur); cur = слово
        if cur:
            out.append(cur)
        return out or [""]
    lines = []
    for raw in (text or "через два года будут|большие события, перемены").split("|"):
        lines.extend(_перенос(raw))
    total_chars = sum(len(ln) for ln in lines) or 1
    speed = total_chars / max(1.5, dur - 1.5)
    budget = int(min(total_chars, max(0.0, real_t) * speed))
    y, допечатано = 90, True
    for ln in lines:
        n = min(len(ln), budget)
        budget -= n
        if n > 0:
            d.text((70, y), ln[:n], font=_f_note, fill=(54, 48, 44))
        y += 70
        if n < len(ln):
            допечатано = False
            break
    if author and допечатано:
        d.text((w - 70, h - 90), author, font=C.font("serif_i", 50), fill=(54, 48, 44), anchor="ra")
    card_im = card.convert("RGBA")
    shadow, sx, sy = fx.shadow_of(card_im.size, W / 2, -260.0, cx, cy, blur=20, a=140)
    img.alpha_composite(shadow, (sx, sy))
    img.alpha_composite(card_im, (int(cx - w / 2), int(cy - h / 2)))
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P42 — девять ячеек ────────────────────────────────
def nine_cells(out=None, t=None, sobytiya=None, title="", kick="", channel="",
               watermark="", dur=4.0, **_):
    """D16-Ш11. Сетка 3×3: названные варианты слева, «?» справа.
    --sobytiya «имя» (повторить 2-9 раз; пустая строка — знак вопроса)."""
    items = list(sobytiya or []) or ["РОССИЯ", "КАЗАХСТАН", "", "", "", "", "", "", ""]
    items = (items + [""] * 9)[:9]
    acc = _accent(channel)
    img = _bg(43)
    n, gap = 9, 16
    cw = (W - 2 * SAFE_X - (n - 1) * gap) / n
    ch = 150
    y = H * 0.56
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    avail = (cw - 20) * SS  # поля внутри плитки, чтобы буквы не упирались в края
    for i, txt in enumerate(items):
        x0 = SAFE_X + i * (cw + gap)
        named = bool(txt)
        box = [x0 * SS, (y - ch / 2) * SS, (x0 + cw) * SS, (y + ch / 2) * SS]
        d.rectangle(box, fill=(236, 236, 240, 255) if named else (34, 34, 38, 255), outline=(70, 70, 76, 255), width=SS)
        if named:
            # СЛОВО МОЖЕТ НЕ ВЛЕЗТЬ В ПЛИТКУ (живой случай: «РЕШЕНИЕ СУДА»
            # и «ИНАЯ ПРОЦЕДУРА» обрезались по краю при фиксированном
            # кегле 26). Сначала пробуем ужать шрифт, если всё ещё не
            # влезает — переносим по пробелу на две строки.
            word = txt.upper()
            size, fnt, lines = 26, None, [word]
            while size >= 13:
                fnt = C.font("head", size * SS)
                if C.text_w(d, word, fnt, 0.06) <= avail:
                    lines = [word]
                    break
                size -= 1
            else:
                size = 13
                fnt = C.font("head", size * SS)
                if " " in word:
                    words = word.split(" ")
                    best = None
                    for k in range(1, len(words)):
                        l1, l2 = " ".join(words[:k]), " ".join(words[k:])
                        w1 = C.text_w(d, l1, fnt, 0.06)
                        w2 = C.text_w(d, l2, fnt, 0.06)
                        cand = max(w1, w2)
                        if best is None or cand < best[0]:
                            best = (cand, [l1, l2])
                    lines = best[1]
                else:
                    lines = [word]
            lh = size * 1.15
            y0 = (y + 10) - lh * (len(lines) - 1) / 2
            for li, ln in enumerate(lines):
                C.tracked(d, (x0 + cw / 2) * SS, (y0 + li * lh) * SS, ln, fnt, (20, 20, 24, 255), 0.06, "ms")
        else:
            C.tracked(d, (x0 + cw / 2) * SS, (y + 30) * SS, "?", C.font("head", 80 * SS), acc + (255,), 0.0, "ms")
    img = Image.alpha_composite(img, C.done(lay))
    if title:
        lab = C.text_layer([title.upper()], "head", 46, C.WHITE, SAFE_X, H * 0.18, "ls", 0.08)
        img = Image.alpha_composite(img, lab)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ─────────── P43 — наклонная карточка фото/видео/газеты ──────────────────
def video_card(out=None, t=None, photo="", video="", text="", author="",
               kick="", channel="", watermark="", dur=3.0, **_):
    """D16-Ш12. Карточка-отпечаток (фото/кадр видео/газетная вырезка),
    выезжает с поворотом. --photo/--video — материал, --text — подпись
    (строки через «|»), без материала — газетный вариант (--author/--title)."""
    img = _bg(47)
    w, h = 480, 460
    lines = (text or author or "").split("|") or [""]
    if photo and os.path.isfile(photo):
        im = Image.open(photo).convert("RGB")
    elif video and os.path.isfile(video):
        try:
            from moviepy.editor import VideoFileClip
            clip = VideoFileClip(video)
            im = Image.fromarray(clip.get_frame(min(1.0, clip.duration / 2))).convert("RGB")
            clip.close()
        except Exception:
            im = None
    else:
        im = None
    if im is not None:
        s_ = 2
        m = 12 * s_
        card = C.paper(w * s_, h * s_, seed=5 + len(lines), tone=(236, 232, 222), dark=0.0).convert("RGB")
        cap_h = (int(44 * 1.25) * len(lines) + 10) * s_
        box = (m, m, w * s_ - m, h * s_ - m - cap_h)
        bw_, bh_ = box[2] - box[0], box[3] - box[1]
        r = max(bw_ / im.size[0], bh_ / im.size[1])
        ph = im.resize((max(1, int(im.size[0] * r)), max(1, int(im.size[1] * r))), Image.LANCZOS)
        x0 = (ph.size[0] - bw_) // 2
        y0 = (ph.size[1] - bh_) // 2
        ph = V.grade(ph.crop((x0, y0, x0 + bw_, y0 + bh_)), 0.6)
        card.paste(ph, (box[0], box[1]))
        d = ImageDraw.Draw(card)
        d.rectangle(box, outline=(120, 110, 95), width=2)
        yy = h * s_ - m - cap_h + int(44 * 1.15) * s_
        for ln in lines:
            d.text((m + 4 * s_, yy), ln, font=C.font("serif_i", 44 * s_), fill=(74, 66, 58))
            yy += int(44 * 1.25) * s_
        card = card.resize((w, h), Image.LANCZOS)
    else:
        card = _page_card("", author, kick, "", text, size=(w, h))
    lay = V.card_layer(card, W / 2, H / 2, scale=0.78, tilt=-2.0, rot=2.0, a=1.0)
    img = Image.alpha_composite(img, lay)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P44 — пирамида власти ─────────────────────────────
def piramida(out=None, t=None, sobytiya=None, kick="", channel="", watermark="",
             photo="", video="", pod_foto="СКАЗАЛ САМ",
             title="", title_sub="", itog="", data="", cherez="", dur=3.0, **_):
    """D16-Ш13. Три яруса-прямоугольника. --sobytiya «текст» ровно 3 раза
    (верх/середина/низ), по умолчанию ВЕРХИ/РУКОВОДИТЕЛИ/МИНИСТРЫ. --photo/
    --video (необязательно) — фото-отпечаток слева, тот же приём, что в
    video_card (P43), под ним — плашка-бейдж (--pod_foto, по умолчанию
    «СКАЗАЛ САМ», пусто — убрать совсем). --title/--title_sub — заголовок и
    подзаголовок НАД пирамидой. --itog — строка ПОД пирамидой. --data/
    --cherez — штамп даты в правом верхнем углу (крупно/мелко).

    ДОПИСАНО ДО ПОЛНОГО ОРИГИНАЛА 18.12.2026 (его слово — предыдущая правка
    того же дня, добавившая только плашку под фото, оказалась «жалким
    подобием»: в демо-кадре из `kino-shamany` есть ЕЩЁ заголовок над
    пирамидой, строка-итог под ней и штамп даты в углу — при переносе 08.12
    унесли только фото и три яруса, остальной текст сцены пропал. Исходника
    `scenes5.py` на этой машине больше нет (не нашёлся ни в одной из папок
    фильма) — геометрия ниже подобрана по самому демо-кадру и проверена
    числом против `safe_area.py`, не идёт один в один по пикселю с
    оригиналом, но содержание теперь то же самое, не обрезанное."""
    labels = list(sobytiya or [])[:3] or ["ВЕРХИ", "РУКОВОДИТЕЛИ", "МИНИСТРЫ"]
    labels = (labels + ["", "", ""])[:3]
    acc = _accent(channel)
    img = _bg(51)
    insert = _foto_otpechatok(photo, video)
    foto_cx, foto_cy, foto_bottom = W * 0.22, H * 0.52, None
    if insert is not None:
        img = Image.alpha_composite(img, V.card_layer(insert, foto_cx, foto_cy, scale=0.56, tilt=-2.0, rot=2.0))
        foto_bottom = foto_cy + 460 * 0.56 / 2 * 1.04  # небольшой запас на разворот rot=2°
    if insert is not None and pod_foto:
        bd_lay = C.layer()
        bd = ImageDraw.Draw(bd_lay)
        px = 22
        f = C.font("head", int(px * SS))
        _d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        tw = C.text_w(_d0, pod_foto, f, 0.1) / SS
        r, pad = px * 0.55, px * 0.55
        bw = tw + r * 2.6 + pad * 2.2
        bh = px * 1.9
        by = foto_bottom + 24 + bh / 2
        box = [(foto_cx - bw / 2) * SS, (by - bh / 2) * SS, (foto_cx + bw / 2) * SS, (by + bh / 2) * SS]
        bd.rounded_rectangle(box, int(bh * 0.3 * SS), fill=(14, 14, 17, 210),
                             outline=acc + (255,), width=int(3 * SS))
        gx = (foto_cx - bw / 2 + pad + r * 1.1) * SS
        _glyph(bd, "mic", gx, by * SS, r, C.WHITE + (255,))
        C.tracked(bd, (foto_cx - bw / 2 + pad + r * 2.6) * SS, (by + px * 0.36) * SS,
                  pod_foto, f, C.WHITE + (255,), 0.1)
        img = Image.alpha_composite(img, C.done(bd_lay))
    cx, cy = (W * 0.62 if insert is not None else W * 0.5), H * 0.5

    # ШТАМП ДАТЫ В УГЛУ (как в демо-кадре): крупно дата, мельче — через
    # сколько. Отдельный слой, правый край — тот же SAFE_X, что и везде.
    if data:
        st_lay = C.layer()
        sd = ImageDraw.Draw(st_lay)
        fd = C.font("head", 46 * SS)
        tw = C.text_w(sd, data.upper(), fd, 0.04) / SS
        C.tracked(sd, (W - SAFE_X) * SS, 130 * SS, data.upper(), fd, C.WHITE + (255,), 0.04, "rs")
        sd.line([((W - SAFE_X - tw) * SS, 140 * SS), ((W - SAFE_X) * SS, 140 * SS)],
                fill=acc + (255,), width=4 * SS)
        if cherez:
            C.tracked(sd, (W - SAFE_X) * SS, 172 * SS, cherez.upper(),
                       C.font("head_l", 24 * SS), C.GREY_L + (255,), 0.12, "rs")
        img = Image.alpha_composite(img, C.done(st_lay))

    # ЗАГОЛОВОК НАД ПИРАМИДОЙ — та же cx, что у неё (сдвигается вместе с
    # пирамидой, когда слева встаёт фото). Низ подзаголовка оставляет ~40px
    # до верхнего яруса (y=310 при dy=-170).
    if title:
        tt_lay = C.layer()
        td = ImageDraw.Draw(tt_lay)
        C.tracked(td, cx * SS, 230 * SS, title.upper(), C.font("head", 50 * SS),
                   C.WHITE + (255,), 0.04, "ms")
        if title_sub:
            C.tracked(td, cx * SS, 268 * SS, title_sub.upper(),
                       C.font("head_l", 26 * SS), C.GREY_L + (255,), 0.1, "ms")
        img = Image.alpha_composite(img, C.done(tt_lay))

    rows = [(labels[0], 420, -170), (labels[1], 620, -10), (labels[2], 820, 150)]
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    for i, (txt, w, dy) in enumerate(rows):
        y = cy + dy
        d.rectangle([(cx - w / 2) * SS, (y - 60) * SS, (cx + w / 2) * SS, (y + 60) * SS],
                    fill=(34, 34, 38, 255), outline=C.WHITE + (255,), width=2 * SS)
        C.tracked(d, cx * SS, (y + 14) * SS, txt.upper(), C.font("head", 40 * SS), C.WHITE + (255,), 0.1, "ms")
        if i == 0:
            d.line([((cx - w / 2 + 20) * SS, (y - 44) * SS), ((cx + w / 2 - 20) * SS, (y + 44) * SS)],
                   fill=acc + (255,), width=6 * SS)
    img = Image.alpha_composite(img, C.done(lay))

    # СТРОКА-ИТОГ ПОД ПИРАМИДОЙ — низ нижнего яруса 750 (dy=150, h=820/2=
    # 60 → 690+60), 820 оставляет границе субтитров (y≈886, safe_area.py
    # POLOSA=0.18) запас ~45px.
    if itog:
        it_lay = C.layer()
        idw = ImageDraw.Draw(it_lay)
        C.tracked(idw, cx * SS, 820 * SS, itog.upper(), C.font("head", 46 * SS),
                   C.WHITE + (255,), 0.04, "ms")
        img = Image.alpha_composite(img, C.done(it_lay))

    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────────── P45 — портрет с цитатой ───────────────────────────
def portret_quote(out=None, t=None, photo="", text="", author="", role="",
                   kick="", channel="", watermark="", dur=4.0, **_):
    """D16-Ш14. Крупный портрет сбоку + декоративная кавычка + строки
    цитаты. --photo — лицо, --text — цитата, --author/--role — подпись."""
    img = _bg(53)
    if photo and os.path.isfile(photo):
        tex = V.portret(photo, 520, 760, [author or ""], bw=False)
        img.alpha_composite(tex.convert("RGBA"), (SAFE_X, int(H / 2 - 380)))
    acc = _accent(channel)
    qf = C.font("black", 220)
    d = ImageDraw.Draw(img)
    _qy = H * 0.18
    d.text(((SAFE_X + 620) * SS // SS, _qy), "“", font=qf, fill=acc)
    # ЗАЗОР ПОД РЕАЛЬНЫЙ ГЛИФ, НЕ НА ГЛАЗ (17.12.2026, живой случай
    # usuario-86: «Пменение» вместо «Применение» — кавычка кеглем 220
    # реально занимает больше высоты, чем зазор H*0.10 между её y и
    # началом текста H*0.28). Меряем настоящую нижнюю границу глифа через
    # getbbox и кладём текст строго под неё, а не угадываем долю экрана.
    _qbbox = qf.getbbox("“")
    y = max(H * 0.28, _qy + _qbbox[3] + 20)
    lines = C.wrap(text or "", "serif_i", 54, W - SAFE_X - 700)
    for ln in lines:
        d.text((SAFE_X + 620, y), ln, font=C.font("serif_i", 54), fill=C.WHITE)
        y += 70
    if author:
        d.text((SAFE_X + 620, y + 30), author + (("  ·  " + role) if role else ""),
                font=C.font("head_l", 32), fill=C.GREY_L)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────── P46 — вопрос-ответ с подсветкой ───────────────────────
def qa_scene(out=None, t=None, text="", sobytiya=None, rows=None, kick="",
             channel="", watermark="", dur=5.0, **_):
    """D16-Ш15. Листок с цитатой (ключевые слова подсвечены) + пары
    вопрос-ответ ниже, ответ — крупным словом со свечением. --text —
    вырезка цитаты, --sobytiya «слово» (какие слова в цитате подсветить,
    1-4 раза), --row «вопрос=ответ» (1-2 раза).

    ЧЕТЫРЕ РЕАЛЬНЫХ СОБЫТИЯ ПО ВСЕЙ ДЛИТЕЛЬНОСТИ, НЕ ОДИН СТАТИЧНЫЙ КАДР
    (18.12.2026, его прямое слово — YouTube Studio поймал этот вид статичным
    на сцене 22: параметр `t` раньше не читался вообще, кадр был один и тот
    же с первой секунды до последней). Было: листок и обе пары появлялись
    разом. Стало: (1) листок въезжает/проявляется; (2) цитата печатается
    слово за словом (как письмо); (3)-(4) каждая пара вопрос-ответ всплывает
    своим чередом ПОСЛЕ того, как цитата дочитана — вопрос, затем ответ."""
    real_t = t if t is not None else max(0.0, dur - 0.5)
    hl_words = [w.strip().lower() for w in (sobytiya or []) if w.strip()]
    rows_list = list(rows or [])[:2]

    SHEET_END = min(0.8, dur * 0.12)
    tt_sheet = C.clamp(real_t / max(0.05, SHEET_END))
    TEXT_END = SHEET_END + max(1.0, (dur - SHEET_END) * (0.45 if rows_list else 0.8))
    tt_text = C.clamp((real_t - SHEET_END) / max(0.1, TEXT_END - SHEET_END))

    img = _bg(57)
    sheet = _sentence_sheet(text or "", hl_words, _accent(channel), reveal=tt_text)
    if tt_sheet < 1.0:
        sheet = Image.blend(Image.new("RGBA", sheet.size, (0, 0, 0, 0)), sheet, tt_sheet)
    img = Image.alpha_composite(img, sheet)

    y = H * 0.62
    # ШАГ 60 px (14.12) САЖАЛ ВОПРОС СЛЕДУЮЩЕЙ ПАРЫ НА ОТВЕТ ПРЕДЫДУЩЕЙ
    # (15.12.2026, улов usuario-50 — «два --row рендерятся друг на друге»,
    # сцена 64 «каша»). Внутри одной пары ответ стоит на y+60 — ровно там
    # же, где должен был начаться ВОПРОС следующей пары при шаге 60.
    # Третья пара при этом физически не помещается НАД полосой субтитров
    # (H*0.82≈886 px) без наложения ни при каком разумном шаге — бюджет
    # высоты (H*0.62..H*0.82 = 216 px) делится на максимум ДВЕ пары по
    # 110 px, не три. Докстринг и дверь (`card_put.VIEWS`) ограничены до
    # 1-2 вместо 1-3 — честно, по месту, а не оптимистично.
    qa_start = TEXT_END
    slice_len = max(0.6, (dur - 0.3 - qa_start) / max(1, len(rows_list)))
    for i, row in enumerate(rows_list):
        q, a = (row.split("=", 1) + [""])[:2]
        row_t0 = qa_start + i * slice_len
        tt_q = C.clamp((real_t - row_t0) / (slice_len * 0.35))
        tt_a = C.clamp((real_t - row_t0 - slice_len * 0.4) / (slice_len * 0.45))
        if tt_q > 0:
            rise_q = int((1 - C.out_cubic(tt_q)) * 24)
            lab = C.text_layer([q], "head_l", 34, C.GREY_L, SAFE_X, y + rise_q, "ls", 0.35,
                                a=tt_q, halo=0.85)
            img = Image.alpha_composite(img, lab)
        if tt_a > 0:
            rise_a = int((1 - C.out_cubic(tt_a)) * 24)
            w_lab = C.text_layer([a.upper()], "head", 56, C.WHITE, SAFE_X, y + 50 + rise_a, "ls", 0.08,
                                   a=tt_a, halo=0.7)
            img = Image.alpha_composite(img, w_lab)
        y += 110
    img = _kicker(img, kick, channel)
    return _finish(img, out)


def _sentence_sheet(text, hl_words, acc, cx=None, cy=None, w=1600, h=240, reveal=1.0):
    """reveal — 0..1, доля слов цитаты, уже написанных (18.12.2026: цитата
    печатается постепенно, как письмо, а не ложится на лист разом)."""
    cx = cx if cx is not None else W * 0.5
    cy = cy if cy is not None else H * 0.30
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    x0, y0 = cx - w / 2, cy - h / 2
    d.rectangle([x0 * SS, y0 * SS, (x0 + w) * SS, (y0 + h) * SS], fill=(226, 220, 204, 255),
                outline=(150, 140, 120, 255), width=2 * SS)
    f = C.font("serif", 40 * SS)
    lines = C.wrap(text, "serif", 40, w - 80)
    all_words = [wd for ln in lines for wd in ln.split(" ")]
    budget = int(len(all_words) * C.clamp(reveal))
    y = y0 + 70
    for ln in lines:
        x = x0 + 40
        for wd in ln.split(" "):
            if budget <= 0:
                break
            budget -= 1
            tw = d.textlength(wd + " ", font=f) / SS
            key = wd.strip(",.:;«»").lower()
            hl = any(key.startswith(h_) for h_ in hl_words)
            if hl:
                d.rectangle([(x - 4) * SS, (y - 36) * SS, (x + tw - 8) * SS, (y + 12) * SS], fill=acc + (220,))
            d.text((x * SS, y * SS), wd, font=f, fill=((245, 245, 245, 255) if hl else (50, 46, 42, 255)), anchor="ls")
            x += tw
        y += 56
        if budget <= 0:
            break
    return C.done(lay)


# ───────────────────── P47 — линейка-поиск ───────────────────────────────
def search_ruler(out=None, t=None, value=0.5, sobytiya=None, kick="", channel="",
                  watermark="", total=47, photo="", video="", dur=3.0, **_):
    """D16-Ш16. Линейка с делениями и курсор-поиском. --value 0..1 — где
    остановился курсор; --sobytiya «слово=число» (1-3 раза) — найденные
    совпадения рядом. --photo/--video (необязательно) — фото-отпечаток в
    верхнем левом углу, тот же приём, что в video_card (P43); поставлен
    отдельно от линейки и слов-совпадений, чтобы не перекрывать их."""
    acc = _accent(channel)
    img = _bg(61)
    insert = _foto_otpechatok(photo, video)
    if insert is not None:
        img = Image.alpha_composite(img, V.card_layer(insert, W * 0.18, H * 0.26, scale=0.42, tilt=-2.0, rot=2.0))
    y, x0, x1 = H * 0.80, SAFE_X, W - SAFE_X
    kk = max(0.0, min(1.0, float(value)))
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.line([(x0 * SS, y * SS), (x1 * SS, y * SS)], fill=(96, 92, 100, 255), width=2 * SS)
    for m in range(0, total + 1, 5):
        x = x0 + (x1 - x0) * m / total
        d.line([(x * SS, (y - 12) * SS), (x * SS, y * SS)], fill=(150, 150, 154, 255), width=SS)
        C.tracked(d, x * SS, (y + 30) * SS, "%d" % m, C.font("head_r", 22 * SS), (150, 150, 154, 255), 0.04, "ms")
    xs = x0 + (x1 - x0) * kk
    d.line([(x0 * SS, (y - 3) * SS), (xs * SS, (y - 3) * SS)], fill=acc + (255,), width=6 * SS)
    d.rectangle([(xs - 3) * SS, (y - 34) * SS, (xs + 3) * SS, (y + 10) * SS], fill=C.WHITE + (255,))
    img = Image.alpha_composite(img, C.done(lay))
    for i, pair in enumerate(list(sobytiya or [])[:3]):
        wd, n = (pair.split("=", 1) + ["0"])[:2]
        x = SAFE_X + 60 + i * 560
        lab = C.text_layer([wd], "head", 44, C.WHITE, x, H * 0.55, "ls", 0.08)
        img = Image.alpha_composite(img, lab)
        lab2 = C.text_layer([n], "head", 96, acc if n.strip() == "0" else C.WHITE, x + 380, H * 0.55 + 10, "ls", 0.04)
        img = Image.alpha_composite(img, lab2)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────── P49 — силуэт безымянного ──────────────────────────────
def silhouette(out=None, t=None, accent="", title="", kick="", channel="",
               watermark="", dur=3.0, **_):
    """D16-Ш17. Серый силуэт со знаком вопроса вместо лица — «личность не
    установлена». --accent — подпись под силуэтом, --title — заголовок."""
    acc = _accent(channel)
    img = _bg(63)
    # БЫЛО cy=H*0.56 — подпись под силуэтом (cy+hgt*0.5+60) садилась на
    # y≈915 из 1080, глубоко за границей субтитров (y≈886, safe_area.py
    # POLOSA=0.18). Поймано 14.12.2026 реальным OCR-прогоном safe_area —
    # фигуру и подпись подняли, запас теперь ~35px.
    cx, cy, hgt = W / 2, H * 0.50, 500
    r = hgt * 0.17
    hy = cy - hgt * 0.28
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    col = (70, 70, 76, 255)
    d.ellipse([(cx - r) * SS, (hy - r) * SS, (cx + r) * SS, (hy + r) * SS], fill=col)
    sw = hgt * 0.62
    d.rounded_rectangle([(cx - sw / 2) * SS, (hy + r * 1.25) * SS, (cx + sw / 2) * SS, (cy + hgt * 0.5) * SS],
                         int(sw * 0.35 * SS), fill=col)
    C.tracked(d, cx * SS, (hy - r * 0.95) * SS, "?", C.font("head", int(r * 1.5 * SS)), acc + (255,), 0.0, "ms")
    img = Image.alpha_composite(img, C.done(lay))
    if accent:
        lab = C.text_layer([accent.upper()], "head_l", 30, C.GREY_L, cx, cy + hgt * 0.5 + 60, "ms", 0.2)
        img = Image.alpha_composite(img, lab)
    if title:
        lab2 = C.text_layer([title.upper()], "head", 54, C.WHITE, SAFE_X, H * 0.18, "ls", 0.08)
        img = Image.alpha_composite(img, lab2)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ─────────────── P50 — предметы на столе под светом ──────────────────────
def stol_predmeta(out=None, t=None, sobytiya=None, photo="", kick="", channel="",
                   watermark="", dur=3.0, **_):
    """D16-Ш18. Один-три предмета (конверт/записка/фото) на тёмном столе
    под конусом света. --sobytiya «подпись» (1-3 раза, по умолчанию
    КОНВЕРТ/ЗАПИСКА/ФОТО), --photo — третий предмет, если он есть."""
    labels = list(sobytiya or [])[:3] or ["01", "02", "03"]
    acc = _accent(channel)
    base = V.dark_bg(seed=67).convert("RGB")
    lit = fx.lampa(base, W / 2, -260.0, r=1200.0, dark=0.14, cone=0.8).convert("RGBA")
    img = lit
    n = len(labels)
    xs = [W * (0.3 + 0.2 * i) for i in range(n)]
    shapes = ["env", "note", "photo"]
    # ПРЕДМЕТ ПО СМЫСЛУ ПОДПИСИ, НЕ ПО НОМЕРУ (29.12.2026, улов mv-2912-2 сц.33: подписи
    # «Схема движения»/«Секундомер» получали пустой контур конверта и заметку с
    # декоративными линиями — предмета, похожего на то, что написано, не было вовсе.
    # Конверт/записка годятся для писем/заметок; для схемы/маршрута и часов/секундомера
    # рисуем то, что реально значит эта подпись — иначе карточка пуста по смыслу,
    # даже если контур на экране не пуст технически.
    def _kind_po_smyslu(label):
        l = (label or "").lower()
        if any(w in l for w in ("секундомер", "часы", "таймер", "время")):
            return "clock"
        if any(w in l for w in ("схема", "маршрут", "карта", "путь", "дорог")):
            return "route"
        return None
    for i, lab in enumerate(labels):
        kind = _kind_po_smyslu(lab) or (shapes[i] if i < 3 else "env")
        x, y = xs[i], H * 0.58
        if kind == "clock":
            w_, h_ = 300, 300
            card = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
            d = ImageDraw.Draw(card)
            cx, cy, r = w_ / 2, h_ / 2, w_ / 2 - 16
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(224, 220, 210, 255), outline=(90, 86, 80, 255), width=6)
            for ang in range(0, 360, 30):
                import math as _m
                x1 = cx + (r - 16) * _m.cos(_m.radians(ang)); y1 = cy + (r - 16) * _m.sin(_m.radians(ang))
                x2 = cx + (r - 30) * _m.cos(_m.radians(ang)); y2 = cy + (r - 30) * _m.sin(_m.radians(ang))
                d.line([(x1, y1), (x2, y2)], fill=(90, 86, 80, 255), width=4)
            d.line([(cx, cy), (cx, cy - r * 0.55)], fill=(40, 38, 36, 255), width=7)
            d.line([(cx, cy), (cx + r * 0.35, cy + r * 0.2)], fill=(40, 38, 36, 255), width=5)
            d.rectangle([cx - 20, cy - r - 24, cx + 20, cy - r - 2], fill=(90, 86, 80, 255))
            d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(40, 38, 36, 255))
        elif kind == "route":
            w_, h_ = 340, 230
            card = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
            d = ImageDraw.Draw(card)
            d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=10, fill=(40, 42, 48, 230), outline=(90, 86, 80, 255), width=3)
            pts = [(30, h_ * 0.75), (w_ * 0.4, h_ * 0.3), (w_ * 0.62, h_ * 0.62), (w_ - 30, h_ * 0.22)]
            for j in range(len(pts) - 1):
                d.line([pts[j], pts[j + 1]], fill=(230, 180, 60, 255), width=5)
            for j, (px, py) in enumerate(pts):
                col = (210, 60, 50, 255) if j in (0, len(pts) - 1) else (230, 180, 60, 255)
                d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=col)
        elif kind == "env" or (kind == "photo" and not (photo and os.path.isfile(photo))):
            w_, h_ = 340, 230
            card = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
            d = ImageDraw.Draw(card)
            d.polygon([(0, 0), (w_, 0), (w_ / 2, h_ * 0.55), (0, 0)], outline=(90, 86, 80, 255))
            d.rectangle([0, 0, w_ - 1, h_ - 1], outline=(90, 86, 80, 255), width=3)
            d.line([(0, 0), (w_ / 2, h_ * 0.6)], fill=(90, 86, 80, 255), width=3)
            d.line([(w_, 0), (w_ / 2, h_ * 0.6)], fill=(90, 86, 80, 255), width=3)
        elif kind == "note":
            w_, h_ = 320, 260
            card = Image.new("RGBA", (w_, h_), (236, 230, 216, 255))
            d = ImageDraw.Draw(card)
            for ly in range(30, h_ - 20, 32):
                d.line([(20, ly), (w_ - 20, ly)], fill=(200, 192, 174, 255))
        else:
            im = Image.open(photo).convert("RGB")
            card = im.resize((300, 220)).convert("RGBA")
        img.alpha_composite(card, (int(x - card.size[0] / 2), int(y - card.size[1] / 2)))
        labimg = C.text_layer([lab.upper()], "head_l", 24, acc, x, y + card.size[1] / 2 + 40, "ms", 0.3)
        img = Image.alpha_composite(img, labimg)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────── P51 — шкала срока с бегунком ──────────────────────────
def term_bar(out=None, t=None, title="", kick="", kadry=None, channel="",
             watermark="", value=0.5, dur=3.0, **_):
    """D16-Ш19. Горизонтальная шкала «с даты по дату» с бегунком «сейчас».
    --title — заголовок («срок полномочий…»), --kadr «ГОД=подпись»
    (ровно 2 — начало и конец), --value 0..1 — положение бегунка «сейчас»."""
    pairs = list(kadry or [])[:2] or ["2024=с 7 мая 2024", "2030=по 7 мая 2030"]
    acc = _accent(channel)
    img = _bg(71)
    x0, x1, y = SAFE_X + 80, W - SAFE_X - 80, H * 0.56
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0 * SS, (y - 22) * SS, x1 * SS, (y + 22) * SS], 22 * SS, fill=(236, 236, 240, 255))
    kv = max(0.0, min(1.0, float(value)))
    xs = x0 + (x1 - x0) * kv
    d.line([(xs * SS, (y - 40) * SS), (xs * SS, (y + 40) * SS)], fill=acc + (255,), width=5 * SS)
    C.tracked(d, xs * SS, (y - 55) * SS, "СЕЙЧАС", C.font("head_l", 24 * SS), acc + (255,), 0.2, "ms")
    img = Image.alpha_composite(img, C.done(lay))
    for i, p in enumerate(pairs):
        _, label_ = (p.split("=", 1) + [""])[:2]
        x = x0 if i == 0 else x1
        anchor = "ls" if i == 0 else "rs"
        lab = C.text_layer([label_.upper()], "head_l", 32, C.WHITE, x, y - 60, anchor, 0.1)
        img = Image.alpha_composite(img, lab)
    if title:
        lab2 = C.text_layer([title.upper()], "head", 54, C.WHITE, W / 2, H * 0.28, "ms", 0.08)
        img = Image.alpha_composite(img, lab2)
    img = _kicker(img, kick, channel)
    return _finish(img, out)


# ───────────────── P52 — счётчик времени ролика ──────────────────────────
def timer_overlay(out=None, t=None, photo="", video="", counter_total=None,
                   kick="", channel="", watermark="", dur=2.0, **_):
    """D16-Ш20. Телефонная рамка с видео/фото + бегущий счётчик времени и
    тонкая полоса хода. --video/--photo — материал, --counter-total —
    длина ролика в секундах (значение «сейчас» — половина)."""
    if counter_total is not None and str(counter_total).strip():
        try:
            counter_total = float(str(counter_total).replace(",", "."))
        except ValueError:
            counter_total = None
    else:
        counter_total = None
    acc = _accent(channel)
    img = _bg(81)
    PH_W, PH_H = 540, 960
    cx, cy = W / 2, H / 2
    if photo and os.path.isfile(photo):
        ph = Image.open(photo).convert("RGB").resize((PH_W, PH_H))
    elif video and os.path.isfile(video):
        try:
            from moviepy.editor import VideoFileClip
            clip = VideoFileClip(video)
            ph = Image.fromarray(clip.get_frame(min(1.0, clip.duration / 2))).convert("RGB").resize((PH_W, PH_H))
            clip.close()
        except Exception:
            ph = Image.new("RGB", (PH_W, PH_H), (30, 30, 34))
    else:
        ph = Image.new("RGB", (PH_W, PH_H), (30, 30, 34))
    frame_im = Image.new("RGBA", (PH_W + 16, PH_H + 16), (10, 10, 12, 255))
    frame_im.paste(ph, (8, 8))
    mask = Image.new("L", frame_im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, frame_im.size[0], frame_im.size[1]], 44, fill=255)
    frame_im.putalpha(mask)
    img.alpha_composite(frame_im, (int(cx - frame_im.size[0] / 2), int(cy - frame_im.size[1] / 2)))
    total = counter_total or 22
    s = total / 2
    x0, y0 = int(cx - PH_W / 2), int(cy + PH_H / 2 + 60)
    txt = "0:%02d / 0:%02d" % (int(s), int(round(total)))
    lay = C.text_layer([txt], "head_r", 40, C.WHITE, x0, y0, "ls", 0.06)
    d = ImageDraw.Draw(lay)
    d.rectangle([x0 * SS, (y0 + 18) * SS, (x0 + 420) * SS, (y0 + 22) * SS], fill=(90, 92, 98, 255))
    d.rectangle([x0 * SS, (y0 + 18) * SS, (x0 + 420 * 0.5) * SS, (y0 + 22) * SS], fill=acc + (255,))
    img = Image.alpha_composite(img, lay)
    img = _kicker(img, kick, channel)
    return _finish(img, out)
