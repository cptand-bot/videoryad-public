#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЧИТАЕТ ГОТОВЫЙ ОТЧЁТ БЕЗОПАСНОЙ ЗОНЫ, НЕ СЧИТАЕТ ЕГО ЗАНОВО.

15.12.2026, его прямое слово (зло): «не меня, мой компьютер не
использовать... кто-то лезет в мой ПК». `safe_area.py` (OCR tesseract)
запускался локально в двух фазах `faza.sh` — теперь считает облачный
раннер (`cloud/workflows/videoryad-cloud.yml`, шаг «Безопасная зона»,
тот же `safe_area.py`, тот же порог), кладёт разбор в `<проект>/
safe_area.json`, он приезжает вместе с остальным проектом при фетче (файл
внутри `$NAME-project.tgz`, отдельного ассета заводить не пришлось). Этот
скрипт печатает отчёт тем же языком, что раньше печатал `safe_area.py`
сам, — локально только читает JSON, ни одной буквы OCR, ни одного pixel'я
не открывает.

    python3 safe_area_otchet.py <проект>/safe_area.json

Нет файла — не отказ фазы: фетч ещё не привёз отчёт (первый фетч-онли
круг, облачный шаг не добежал) или в проекте остались кадры старше этой
правки. Печатает предупреждение и выходит 0 — не блокировать фазу тем,
чего физически ещё нет, дождаться следующего фетча.
"""
import json
import os
import sys


def main():
    if len(sys.argv) < 2:
        sys.exit("нужен путь к <проект>/safe_area.json")
    path = sys.argv[1]
    if not os.path.isfile(path):
        print("безопасная зона: отчёта пока нет (%s) — считает облако при "
              "фетче, сюда приезжает готовым. Если фетч уже прошёл, а "
              "файла всё ещё нет — проверь шаг «Безопасная зона» в логе "
              "прогона." % path)
        return 0
    try:
        всё = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("безопасная зона: отчёт не читается (%s) — %s" % (path, e))
        return 0
    плохих, без_ocr = 0, 0
    for итог in всё:
        имя = os.path.basename(итог.get("файл") or "?")
        if not итог.get("ocr") and not итог.get("кадры"):
            без_ocr += 1
            print("  %s: OCR не отработал" % имя)
            continue
        беды = [(k.get("доля"), b) for k in итог.get("кадры") or []
                for b in k.get("беда") or []]
        if not беды:
            print("  %s: чисто" % имя)
            continue
        плохих += 1
        print("  %s: НАРУШЕНИЙ %d" % (имя, len(беды)))
        показано = set()
        for доля, b in sorted(беды, key=lambda t: -(t[1].get("на") or 0)):
            ключ = (b.get("вид"), b.get("слово"))
            if ключ in показано:
                continue
            показано.add(ключ)
            x1, y1, x2, y2 = b.get("ramka") or (0, 0, 0, 0)
            print("      кадр %s: «%s» %s на %s px (рамка %s,%s-%s,%s, "
                  "граница %s)"
                  % (доля, b.get("слово"), b.get("вид"), b.get("на"),
                     x1, y1, x2, y2, b.get("granica")))
            if len(показано) >= 6:
                print("      … остальное в %s" % path)
                break
    print("\nфайлов %d · с нарушениями %d" % (len(всё), плохих)
          + (" · без OCR %d" % без_ocr if без_ocr else ""))
    return 1 if плохих else 0


if __name__ == "__main__":
    sys.exit(main())
