#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СНИМАЕТ ЛОЖНЫЕ ЖЁЛТЫЕ КАРТОЧКИ «НУЖНО ТВОЁ ФОТО», НЕ ТОЛЬКО ЗАДНИМ ЧИСЛОМ.

15.12.2026, его слово «делай всё». Улов usuario-ec: `needs_upload.json`
снимался ТОЛЬКО когда вкладка явно звала `refetch.py` — если кадр докачан
в обход него (`ship.sh`/`get.sh` напрямую, фетч не через круг правок),
запись оставалась, и дашборд показывал ложную тревогу «нужно твоё фото»
на сцене, где кадр давно на месте.

Сама логика (что снимать, что оставлять — сознательные жёлтые карточки
вкладки не трогаем) уже есть в `refetch.prune_needs_upload()`, этот файл
только зовёт её БЕЗ УСЛОВИЙ, каждый раз после фетча (`faza.sh
posle_fetcha`), а не только когда вкладка вспомнила про `refetch.py`.

    python3 needs_upload_prune.py [путь/к/needs_upload.json]

Без аргумента — `needs_upload.json` в текущей папке (так зовёт `faza.sh`,
уже стоя в `$PROJ`).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from refetch import prune_needs_upload


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "needs_upload.json"
    if not os.path.isfile(path):
        print("needs_upload_prune: нет %s — нечего снимать" % path)
        return 0
    prune_needs_upload(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
