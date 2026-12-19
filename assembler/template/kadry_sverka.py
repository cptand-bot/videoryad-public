#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВИЗУАЛЬНАЯ СВЕРКА НАЙДЕННЫХ КАДРОВ — ОБЯЗАТЕЛЬНАЯ ЗАПИСЬ (10.12.2026).

Его прямое слово 10.12, после живого случая (ролик
perevod-vret-kak-sivyy-merin-1112): сцена с запросом «Путин и королева
Елизавета II, Лондон 2003» вернула с поиска мертвецов Гражданской войны США
(Сан-Антонио, Техас), другая сцена — готовый превью-баннер ЧУЖОГО канала с
чужим заголовком, третья — пустую чёрную заглушку. Все три прошли
`accept_scenes.py`/`query_lint.py` и дошли до дашборда, потому что эти гейты
читают ТЕКСТ запроса, а не то, что реально прилетело файлом.

Алгоритм «после фетча, до дашборда — контактный лист + субагент смотрит
подозрительные» уже был записан в SKILL.md с 23.10 — но держался только на
памяти вкладки, а не на коде, и вкладка его в этот раз не вызвала. Его слово:
«Не в память это писать надо... Это надо писать в код, чтобы эта процедура
не надеялась на твою внимательность, а была закреплена — чтобы ты без неё не
мог двигаться».

ЧТО ПРОВЕРЯЕТ. Не качество кадра (это `photo_quality.py`) и не наличие файла
(это `obyazatelno.py`/`sverka_kartochek.py`) — а был ли СДЕЛАН визуальный
проход по кадрам, которые НАШЁЛ ПОИСК (а не наша медиатека/наши карточки:
им уже верим — медиатека куратором проверена заранее, карточки рисуются
нашим же кодом). Источники под сверку: `press_photo`, `web_search`,
`direct_url` (вложения досье — тоже поиск по сути, просто телеграма, и
ровно эти сцены сегодня и подвели).

ОТПЕЧАТОК, А НЕ ФАЙЛ. Отметка `.kadry-sverka.json` хранит mtime+размер
каждого проверенного кадра. Если после отметки кадр сцены ПОДМЕНИЛИ (новый
фетч, переснятие, правка) — отпечаток разойдётся, и `--status` потребует
пересверки именно этой сцены, не всего ролика заново.

    python3 kadry_sverka.py <проект> --status <scenes.json>
        # печатает, что проверять, код выхода 1 — пока не пройдено
    python3 kadry_sverka.py <проект> --otметить <scenes.json> --kto <имя> \\
        [--podozritelno "7=мертвецы вместо Путина" "72=чужой баннер"]
        # пишет отметку; --podozritelno фиксирует НАЙДЕННОЕ, не оправдание —
        # если нашёл и не поправил, гейт следующего --status всё равно
        # потребует пересверки ПОСЛЕ правки (отпечаток той сцены изменится)

Порядок на практике (субагент `listy`/`kadry`, не вкладка — экономия
токенов, те же правила «тайлами, не полными кадрами», см. SKILL.md
«ЭКОНОМИЯ ТОКЕНОВ: КАРТИНКИ»):
    python3 contact_sheet.py <проект>/<scenes>.json <проект>/images thumbs
    # субагент смотрит thumbs/sheet_*.jpg, называет подозрительные номера
    python3 kadry_sverka.py <проект> --otметить <scenes>.json --kto listy \\
        --podozritelno "<номер>=<что увидел>" ...
"""
import argparse
import glob
import hashlib
import json
import os
import sys
import time

МЕТКА = ".kadry-sverka.json"
ПОД_СВЕРКУ = ("press_photo", "web_search", "direct_url")


def _сцены_под_сверку(scenes_path):
    data = json.load(open(scenes_path, encoding="utf-8"))
    out = {}
    for s in data.get("scenes", []):
        src = str(s.get("source") or "")
        if src in ПОД_СВЕРКУ:
            out[s["id"]] = src
    return out


def _файл_сцены(проект, sid):
    hits = glob.glob(os.path.join(проект, "images", "scene_%03d.*" % sid))
    hits = [h for h in hits if not h.endswith(".json")]
    return hits[0] if hits else None


def _отпечаток(path):
    # ПО СОДЕРЖИМОМУ (md5), А НЕ mtime+размер (19.12.2026, его слово — живой
    # случай сразу на трёх темах: fetch перезаписывает ВСЕ файлы images/ при
    # каждом новом фетче, даже те, что по содержимому не менялись, а mtime у
    # перезаписанного файла всегда новый — отпечаток расходился у ВСЕХ сцен
    # разом, и --status требовал полную пересверку всего комплекта вместо
    # только реально подменённых кадров. Тот же приём, что уже доверен в
    # cloud/ship.sh для .fetch_md5.json — отпечаток по содержимому не меняется
    # от простого перекопирования тех же байт.
    try:
        h = hashlib.md5()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def cmd_status(a):
    нужные = _сцены_под_сверку(a.scenes)
    if not нужные:
        print("сцен с поисковым источником нет — сверка не нужна")
        return 0

    метка_путь = os.path.join(a.проект, МЕТКА)
    метка = {}
    if os.path.isfile(метка_путь):
        try:
            метка = json.load(open(метка_путь, encoding="utf-8"))
        except (OSError, ValueError):
            метка = {}
    проверено = метка.get("отпечатки") or {}

    нет_файла, не_сверено = [], []
    for sid, src in sorted(нужные.items()):
        f = _файл_сцены(a.проект, sid)
        if not f:
            нет_файла.append(sid)
            continue
        текущий = _отпечаток(f)
        если_было = проверено.get(str(sid))
        if если_было != текущий:
            не_сверено.append((sid, src, os.path.basename(f)))

    if нет_файла:
        print("сцены без кадра вообще (сначала фетч, потом сверка): %s"
              % ", ".join(str(x) for x in нет_файла))

    if не_сверено:
        print("ВИЗУАЛЬНАЯ СВЕРКА НЕ ПРОЙДЕНА — %d сцен с поисковым "
              "источником не смотрены (или кадр сменился после прошлой "
              "сверки):" % len(не_сверено))
        for sid, src, fn in не_сверено:
            print("  сцена %d (%s): %s" % (sid, src, fn))
        print()
        print("Прогони контактный лист и посмотри глазами (субагентом "
              "listy/kadry, не сам полными кадрами):")
        print("  python3 contact_sheet.py %r %s/images thumbs"
              % (a.scenes, a.проект))
        print("  python3 kadry_sverka.py %s --otметить %r --kto <имя> \\"
              % (a.проект, a.scenes))
        print("      --podozritelno \"<номер>=<что увидел>\" ...  "
              "# пусто, если чисто")
        return 1

    print("визуальная сверка пройдена: %d сцен, отметка от %s (%s)"
          % (len(нужные), метка.get("время", "?"), метка.get("кто", "?")))
    if метка.get("подозрительные"):
        print("  найдено и требует внимания при следующей правке: %s"
              % json.dumps(метка["подозрительные"], ensure_ascii=False))
    return 0


def cmd_otmetit(a):
    нужные = _сцены_под_сверку(a.scenes)
    отпечатки = {}
    for sid in нужные:
        f = _файл_сцены(a.проект, sid)
        if f:
            отпечатки[str(sid)] = _отпечаток(f)

    подозрительные = {}
    for item in (a.podozritelno or []):
        if "=" not in item:
            sys.exit("--podozritelno ждёт «номер=что увидел», получил: %r" % item)
        sid, why = item.split("=", 1)
        подозрительные[sid.strip()] = why.strip()

    метка = {
        "время": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "кто": a.kto,
        "отпечатки": отпечатки,
        "подозрительные": подозрительные,
    }
    json.dump(метка, open(os.path.join(a.проект, МЕТКА), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("отметка записана: %d сцен, подозрительных %d"
          % (len(отпечатки), len(подозрительные)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("проект")
    ap.add_argument("--status", metavar="SCENES")
    ap.add_argument("--otметить", dest="otmetit_scenes", metavar="SCENES")
    ap.add_argument("--kto", default="")
    ap.add_argument("--podozritelno", nargs="*")
    a = ap.parse_args()

    if a.status:
        a.scenes = a.status
        sys.exit(cmd_status(a))
    if a.otmetit_scenes:
        if not a.kto:
            sys.exit("--otметить требует --kto (кто смотрел)")
        a.scenes = a.otmetit_scenes
        sys.exit(cmd_otmetit(a))
    sys.exit("нужен --status <scenes.json> или --otметить <scenes.json> --kto <имя>")


if __name__ == "__main__":
    main()
