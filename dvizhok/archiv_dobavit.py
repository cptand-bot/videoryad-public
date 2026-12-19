#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Точечно добавить ОДИН файл в archiv/ и пересобрать media.tgz — БЕЗ повторного запуска
всего podgotovka.py (19.12.2026, его слово — живой случай usuario-ae: карточка §14 или
восстановленный после раскатки файл стоили ПОЛНОГО цикла podgotovka заново, хотя сцены,
proekt.json и anketa.json уже собраны и трогать их не нужно).

    python3 archiv_dobavit.py <dvizhok-папка> <файл> [--kak kadry|kartochki|dossier|persony/<Фамилия>]

По умолчанию кладёт в archiv/kadry/ под исходным именем файла (не перезаписывает, если уже
есть файл того же размера). Пересобирает media.tgz ЦЕЛИКОМ из уже лежащего archiv/+golos+
captions.ass — это быстрая упаковка готового, не сбор материала заново; proekt.json/
anketa.json/timing.json не трогает вообще.
"""
import os
import shutil
import sys
import tarfile


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    out, src = sys.argv[1], sys.argv[2]
    kak = "kadry"
    if "--kak" in sys.argv:
        kak = sys.argv[sys.argv.index("--kak") + 1]
    assert os.path.isdir(out), "нет папки движка: %s" % out
    assert os.path.isfile(src), "нет файла: %s" % src
    dst_dir = os.path.join(out, "archiv", *kak.split("/"))
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, os.path.basename(src))
    if os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src):
        print("уже есть, тот же размер — не трогаю:", dst)
    else:
        shutil.copy2(src, dst)
        print("добавлено:", dst)
    tgz = os.path.join(out, "media.tgz")
    with tarfile.open(tgz, "w:gz") as tf:
        for sub in ("archiv", "golos", "captions.ass"):
            pth = os.path.join(out, sub)
            if os.path.exists(pth):
                tf.add(pth, arcname=sub)
    print("media.tgz пересобран: %.1f МБ (без повторного podgotovka)" % (os.path.getsize(tgz) / 1048576))


if __name__ == "__main__":
    main()
