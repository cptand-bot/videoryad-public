#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""БИБЛИОТЕКА ВЫРЕЗАННЫХ ФИГУР — ОН НАЗЫВАЕТ ИМЯ, А НЕ КАРТИНКУ (07.12.2026).

Его слово: «ты генерируешь персонажей... допустим, Путин, Трамп, Зеленский.
Когда ты это сгенерируешь, я тебе дам команду, какие надписи применять и
где они должны стоять». То есть превью строится ИМЕНАМИ, не конкретными
файлами привязанной темы — библиотека общая на ВСЕ видео канала, не на один
ролик.

    python3 prevyu_figura.py Путин Трамп Зеленский        # вырезать (если нет в кэше)
    python3 prevyu_figura.py --list                        # кто уже в библиотеке
    python3 prevyu_figura.py Путин --redo                  # пересчитать заново

РЕЗУЛЬТАТ КЭШИРУЕТСЯ НАВСЕГДА в media-library, рядом с исходником:
    ~/projects/media-library/ПОЛИТИКА/<ПАПКА>/_вырезка.png
Второй вызов для того же имени — мгновенный, файл просто существует.

Силуэт режет `rembg` (та же модель, что у `vyrezka_kontur`,
`fullcycle/vyrezka.py`, код переиспользован, не продублирован) — тяжёлая
модель, по правилу проекта должна считаться в облаке, а не на машине
пользователя. Сейчас (07.12) запускается ЛОКАЛЬНО по его разовому
разрешению на эту сессию («разово на ПК, быстро») — когда библиотека
понадобится регулярно (новое видео почти наверняка берёт готовых людей из
кэша, а не считает заново), перевести вызов на облако тем же путём, что
карточки (`cards_cloud.py` → `cards-render.yml`): отдельный джоб, что
читает список недостающих имён и кладёт готовые PNG обратно. Инфраструктура
для этого уже есть (та же модель, тот же раннер), просто не подключена —
НЕ делать этот шаг без его отдельного «да» на разовый локальный счёт.
"""
import argparse
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "fullcycle"))

MEDIA = os.path.expanduser("~/projects/media-library/ПОЛИТИКА")

# ИМЯ → ПАПКА. Только то, что реально есть в медиатеке (`ls ПОЛИТИКА/`);
# добавлять новое имя — новой строкой, не выдумывать папку.
ПСЕВДОНИМЫ = {
    "путин": "ПУТИН",
    "трамп": "TRAMP",
    "зеленский": "ЗЕЛЕНСКИЙ",
    "лавров": "ЛАВРОВ",
    "пашинян": None,   # в медиатеке нет — брать из cards/photo/ или dossier/ проекта
}

# СКРИНШОТЫ И НАРЕЗКИ ПРОПУСКАЕМ СРАЗУ — экономит попытки: скриншот почти
# всегда текстовый коллаж или сетка кадров, не один портрет.
ПЛОХИЕ_ИМЕНА = ("screenshot", "нарезк", "index.json")


def _кандидаты(folder):
    paths = sorted(glob.glob(os.path.join(MEDIA, folder, "*")))
    out = []
    for p in paths:
        base = os.path.basename(p).lower()
        if any(b in base for b in ПЛОХИЕ_ИМЕНА):
            continue
        if not base.endswith((".jpg", ".jpeg", ".png")):
            continue
        out.append(p)
    return out


def ensure(name, redo=False):
    """Вернуть путь к кэшированной вырезке, посчитав её при необходимости."""
    key = name.strip().lower()
    folder = ПСЕВДОНИМЫ.get(key)
    if folder is None:
        raise SystemExit(
            f"!! «{name}» не в списке ПСЕВДОНИМЫ этого инструмента — "
            f"впиши соответствие имя→папка медиатеки в prevyu_figura.py "
            f"(или укажи путь к фото напрямую через prevyu_vyrezka.py)."
        )
    outdir = os.path.join(MEDIA, folder)
    cache = os.path.join(outdir, "_вырезка.png")
    if os.path.exists(cache) and not redo:
        return cache

    import vyrezka as vz
    from PIL import Image
    import numpy as np

    candidates = _кандидаты(folder)
    if not candidates:
        raise SystemExit(f"!! в {outdir} нет ни одной годной фотографии (не скриншот, не видео)")

    last_err = None
    for photo in candidates:
        try:
            im = Image.open(photo).convert("RGB")
            im.thumbnail((1600, 1600), Image.LANCZOS)
            alpha = vz._mask_figure(im)
            vz._проверить_маску(alpha, photo)
        except RuntimeError as e:
            last_err = e
            continue
        rgba = Image.new("RGBA", im.size)
        rgba.paste(im, (0, 0))
        rgba.putalpha(alpha)
        arr = (np.asarray(alpha, np.uint8) > 24)
        ys, xs = arr.nonzero()
        pad = int((xs.max() - xs.min()) * 0.06) + 1
        x0, x1 = max(0, xs.min() - pad), min(im.width, xs.max() + pad)
        y0, y1 = max(0, ys.min()), min(im.height, ys.max() + 2)
        cut = rgba.crop((x0, y0, x1, y1))
        cut.save(cache)
        print(f"вырезано: {name} <- {os.path.basename(photo)} -> {cache}")
        return cache

    raise SystemExit(f"!! ни одно фото в {outdir} не дало чистого силуэта: {last_err}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    if a.list:
        for name, folder in ПСЕВДОНИМЫ.items():
            if folder is None:
                print(f"  {name}: нет папки в медиатеке")
                continue
            cache = os.path.join(MEDIA, folder, "_вырезка.png")
            print(f"  {name}: {'в кэше' if os.path.exists(cache) else 'НЕ посчитан'} ({cache})")
        return

    if not a.names:
        print("укажи хотя бы одно имя, или --list", file=sys.stderr)
        sys.exit(1)

    for n in a.names:
        path = ensure(n, redo=a.redo)
        print(path)


if __name__ == "__main__":
    main()
