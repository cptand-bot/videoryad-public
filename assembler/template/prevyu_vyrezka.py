#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРЕВЬЮ БЕЗ АГЕНТА: РЕАЛЬНЫЕ ФИГУРЫ ВЫРЕЗКОЙ + ТРИ СТРОКИ ТЕКСТА (07.12.2026).

Его образец (ДИПЛОМАТИЯ СИЛЫ, скриншот с превью «ВРЕМЯ ПОШЛО!»): чёрный фон,
две-три реальные фигуры действующих лиц темы крупно, вырезанные по силуэту
(не ИИ-генерация — у нас для этого agent/image_gen не вызывается вовсе),
три строки капсом с толстой чёрной обводкой — верхняя жёлтая, средняя белая,
нижняя жёлтая. Принцип работы с пользователем прежний: мы даём варианты
превью, он утверждает ТЕКСТ — только теперь полей для текста три, а не два.

    python3 prevyu_vyrezka.py <фото1.jpg> <фото2.jpg> [<фото3.jpg>] \\
        --top "ВРЕМЯ ПОШЛО!" --mid "СОЮЗНИКИ" --bottom "НАЧАЛИ СКУЛИТЬ" \\
        --out превью.png

СИЛУЭТ РЕЖЕТ `rembg` (модель `u2net_human_seg`) — ТА ЖЕ, ЧТО У `vyrezka_kontur`
(`fullcycle/vyrezka.py`), код переиспользован оттуда, не продублирован.
Модели нет локально и не будет — «на его ПК ничего не считаем» (правило
проекта) распространяется и на сегментацию: это тяжёлая модель, и запускать
её нужно ТАМ ЖЕ, где уже стоит `rembg` для карточек — на облачном раннере,
тем же путём, что `cards_cloud.py`/`cards-render.yml`. Сам компоновка (чёрный
фон + фигуры + текст) — лёгкий PIL, можно и на машине, как `prevyu_text.py`.

Канал без гаммы превью падает вслух, а не подставляет чужой цвет — как у
`prevyu_text.py`. Гамма ДИПЛОМАТИЯ СИЛЫ сейчас ЕСТЬ только в этом файле
(`GAMMA_VYREZKA`), в `palitra.prevyu()` этого вида нет — он для ДРУГОГО
принципа (полосы), а не вырезки.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "fullcycle"))

import prevyu_text as pt  # fit_font, to_square, theme_name, channel_of
import palitra

FONT = os.path.join(HERE, "fonts", "ArialBlack.ttf")

# ГАММА ПО ВЫРЕЗКЕ, ОТДЕЛЬНАЯ ОТ `prevyu_text.GAMMA` (другой принцип —
# нет полос, текст лежит прямо на фоне с толстой обводкой). Задана его
# образцом 07.12.2026: верх жёлтый, середина белая, низ жёлтый, обводка
# чёрная у всех трёх. Добавлять канал сюда — только по его прямому слову,
# как и в `prevyu_text.py`.
GAMMA_VYREZKA = {
    "ДИПЛОМАТИЯ СИЛЫ": {"top": "#FFD400", "mid": "#FFFFFF", "bottom": "#FFD400",
                         "stroke": "#000000"},
}

CANVAS_W, CANVAS_H = 1280, 720
BG = (8, 8, 8)


def _cut_figure(photo_path, height):
    """Вырезает человека из фото и отдаёт RGBA-кадр нужной высоты, обрезанный
    по силуэту (bbox маски + небольшой запас). Падает вслух, если rembg нет
    или маска пустая/рассыпанная — та же защита, что у `vyrezka_kontur`
    (`_проверить_маску`), код не копирован, а вызван оттуда."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "fullcycle"))
    import vyrezka as vz

    im = Image.open(photo_path).convert("RGB")
    im.thumbnail((1600, 1600), Image.LANCZOS)
    alpha = vz._mask_figure(im)
    vz._проверить_маску(alpha, photo_path)

    rgba = Image.new("RGBA", im.size)
    rgba.paste(im, (0, 0))
    rgba.putalpha(alpha)

    import numpy as np
    arr = (np.asarray(alpha, np.uint8) > 24)
    ys, xs = arr.nonzero()
    pad_x = int((xs.max() - xs.min()) * 0.06) + 1
    x0 = max(0, xs.min() - pad_x)
    x1 = min(im.width, xs.max() + pad_x)
    y0 = max(0, ys.min())
    y1 = min(im.height, ys.max() + 2)
    cut = rgba.crop((x0, y0, x1, y1))

    scale = height / cut.height
    cut = cut.resize((max(1, int(cut.width * scale)), height), Image.LANCZOS)
    return cut


# РАМКА «ПО ГРУДЬ» — ВЫБОРОМ ИСХОДНИКА, НЕ ОБРЕЗКОЙ (его слово 07.12, зло:
# «вместо того, чтобы найти другие более адекватные, качественные, чёткие
# фотографии, ты обрезаешь им ноги»). Механическая обрезка по доле высоты
# уродует кадр — плечи и грудь обрублены произвольно, пропорции не те.
# Правильно — САМ ИСТОЧНИК уже должен быть медиум/крупным планом (портрет
# по плечи-грудь), это дело подбора фото в `prevyu_figura.py`, не этой
# функции. Здесь только лёгкая страховка: если фигура ВСЁ ЖЕ пришла в
# полный рост (источник выбран неудачно), не растягиваем её на весь холст
# силой, а оставляем как есть — пусть будет видно, что кадр не тот, и
# нужно заменить ИСТОЧНИК, а не чинить результат обрезкой.
def _bust_crop(im):
    return im


def _draw_line(draw, text, y, color, stroke, canvas_w, max_h, align="left",
                margin=56):
    font, box = pt.fit_font(draw, text, canvas_w - margin, max_h, path=FONT)
    w = box[2] - box[0]
    x = margin if align == "left" else canvas_w - margin - w
    # ОБВОДКА ТОЛСТАЯ, КАК НА ОБРАЗЦЕ — не тонкий контур, а литая чёрная
    # подложка буквы: `stroke_width` считается от кегля, не константой.
    sw = max(6, font.size // 14)
    draw.text((x, y), text, font=font, fill=color,
               stroke_width=sw, stroke_fill=stroke)
    return box[3] - box[1]


def _load_precut(path):
    """Фигура уже вырезана (PNG с альфой из библиотеки `prevyu_figura.py`) —
    просто читаем, повторно rembg не зовём."""
    return Image.open(path).convert("RGBA")


def _measure_text_block(draw, lines, max_h_each=150, margin=56):
    """Сухой прогон: высота текстового блока БЕЗ рисования — чтобы фигуры
    узнали, где заканчивается текст, и не лезли под него (живой провал
    07.12: голова и подпись Путина легли прямо под буквами)."""
    y = 36
    for text, _key in lines:
        if not text:
            continue
        font, box = pt.fit_font(draw, text.upper(), CANVAS_W - margin,
                                 max_h_each, path=FONT)
        y += (box[3] - box[1]) + 14
    return y + 10


def build(photos, top, mid, bottom, channel, out, square_too=True,
          precut=False):
    gamma = GAMMA_VYREZKA.get(channel)
    if gamma is None:
        print(f"!! у канала «{channel}» нет гаммы вырезки-превью — "
              f"впиши GAMMA_VYREZKA сама по его прямому слову, не гадай "
              f"цвет", file=sys.stderr)
        sys.exit(1)

    canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), BG)
    draw = ImageDraw.Draw(canvas)
    lines = ((top, "top"), (mid, "mid"), (bottom, "bottom"))
    text_bottom = _measure_text_block(draw, lines)

    # ФИГУРЫ ЖИВУТ СТРОГО НИЖЕ ТЕКСТА (text_bottom..CANVAS_H) — так голова
    # и подпись никогда не попадают под буквы, при любом числе фигур и
    # любой длине текста. Порядок имён = порядок полос слева направо, как
    # он просил («Путина, Трамп позади» — в полосах это первый слева).
    n = min(len(photos), 3)
    band_w = CANVAS_W // n
    avail_h = CANVAS_H - text_bottom
    for i, p in enumerate(photos[:3]):
        if precut:
            im = Image.open(p).convert("RGBA")
        else:
            im = _cut_figure(p, height=int(CANVAS_H * 0.9))
        im = _bust_crop(im)
        scale = avail_h / im.height
        max_w = int(band_w * 1.3)  # фигуре можно чуть шире своей полосы
        if im.width * scale > max_w:
            scale = max_w / im.width
        im = im.resize((max(1, int(im.width * scale)),
                         max(1, int(im.height * scale))), Image.LANCZOS)
        band_x0 = i * band_w
        x = band_x0 + (band_w - im.width) // 2
        canvas.paste(im, (x, CANVAS_H - im.height), im)

    y = 36
    for text, key in lines:
        if not text:
            continue
        text = text.upper()
        h = _draw_line(draw, text, y, gamma[key], gamma["stroke"],
                        CANVAS_W, max_h=150)
        y += h + 14

    canvas.save(out)
    print(f"превью: {out}")
    if square_too:
        sq_out = out.rsplit(".", 1)[0] + "-КВАДРАТ.png"
        pt.to_square(canvas).save(sq_out)
        print(f"квадрат: {sq_out}")


def уже_с_надписью(im):
    """Тот же приём, что у `prevyu_text.уже_с_надписью` — свой тут не
    нужен, у нас текст рисуется прямо на холсте с фигурами, а не полосой,
    так что считаем «с надписью», если в верхней трети есть непустые
    (не почти-чёрные) пиксели вне зоны, где обычно стоят головы по бокам."""
    import numpy as np
    arr = np.asarray(im.convert("L"))
    top = arr[: arr.shape[0] // 4, :]
    return bool((top > 60).mean() > 0.02)


def put(src, dst, top, mid, bottom, channel, square=False):
    """Берёт ЧИСТУЮ (без текста) картинку фигур на чёрном — результат
    `build()` с пустыми текстами — и накладывает три строки. Вызывается
    из дашборда (`upakovka_dash.py`), когда у темы есть гамма вырезки.

    РАСКЛАДКА ПО ЕГО СЛОВУ (07.12): «верхняя надпись вверху, почти под
    самый край верхнего угла. Следующая — внизу, под низ, кромка
    превьюшки» — строки стоят у ВЕРХНЕГО и НИЖНЕГО края кадра, а не
    стопкой друг под другом у верха. Средняя — ровно посредине между ними."""
    gamma = GAMMA_VYREZKA.get(channel)
    if gamma is None:
        raise ValueError(f"у канала «{channel}» нет гаммы вырезки-превью")
    canvas = Image.open(src).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    margin = 56
    edge = 6  # 07.12, его слово: «почти до самого конца, чтобы чуть-чуть оставалось»

    # ВЕРХНЯЯ СТРОКА — В ДВА РАЗА МЕЛЬЧЕ (07.12, разбираем по одной
    # строке за раз, остальные пока держим как было).
    MAX_H = {"top": 75, "mid": 150, "bottom": 150}

    def _line_h(text, key):
        if not text:
            return 0
        _f, box = pt.fit_font(draw, text.upper(), canvas.width - margin,
                               MAX_H[key], path=FONT)
        return box[3] - box[1]

    h_top = _line_h(top, "top")
    h_mid = _line_h(mid, "mid")
    h_bot = _line_h(bottom, "bottom")

    y_top = edge
    y_bot = canvas.height - edge - h_bot
    y_mid = (canvas.height - h_mid) // 2

    positions = {"top": y_top, "mid": y_mid, "bottom": y_bot}
    for text, key in ((top, "top"), (mid, "mid"), (bottom, "bottom")):
        if not text:
            continue
        _draw_line(draw, text.upper(), positions[key], gamma[key],
                   gamma["stroke"], canvas.width, max_h=MAX_H[key])
    if square:
        canvas = pt.to_square(canvas)
    canvas.save(dst)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos", nargs="*", help="1-3 реальных фото фигур (без --names)")
    ap.add_argument("--names", default="",
                     help="имена через запятую — «Путин,Трамп,Зеленский»: берутся "
                          "из библиотеки `prevyu_figura.py` (кэш, без повторной rembg)")
    ap.add_argument("--top", default="")
    ap.add_argument("--mid", default="")
    ap.add_argument("--bottom", default="")
    ap.add_argument("--channel", default="ДИПЛОМАТИЯ СИЛЫ")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    if a.names:
        import prevyu_figura as pf
        photos = [pf.ensure(n) for n in a.names.split(",")]
        precut = True
    else:
        photos = a.photos
        precut = False

    build(photos, a.top, a.mid, a.bottom, a.channel.upper(), a.out, precut=precut)


if __name__ == "__main__":
    main()
