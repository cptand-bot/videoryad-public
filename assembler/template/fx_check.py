#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЭФФЕКТЫ КАНАЛА — ПРОВЕРКА ДО ДАШБОРДА, А НЕ ТОЛЬКО ПЕРЕД СДАЧЕЙ (08.12.2026).

Его слово 04.11 и 06.11: на ПЛАНЕТЕ и «5 МИНУТ» обязательны переходы-эффекты
(`fx_put.py --auto`), не больше трёх на ролик. Раньше этот счёт проверялся
ТОЛЬКО в `cloud/ship.sh` перед самой сдачей — вкладка узнавала об отсутствии
эффектов, когда дашборд уже УТВЕРЖДЁН и заморожен, и приходилось снимать
заморозку его словом, чтобы доставить эффекты задним числом (три известных
повтора одной и той же ошибки за проект, НА-РАСКАТКУ.md п.258).

Этот файл — ОДНА копия проверки, которую зовут И `faza.sh final` (до
дашборда, замечанием, не обязательно), И `cloud/ship.sh` (перед сдачей,
жёстким отказом) — чтобы счёт никогда не разошёлся между двумя местами.

    python3 fx_check.py <ролик>.scenes.json
Код 0 — канал без обязательных эффектов ИЛИ эффекты есть; код 1 — канал
обязан, а эффектов 0.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# БЕЛЫЙ СПИСОК — ОДИН ИСТОЧНИК, НЕ СВОЯ КОПИЯ (14.12.2026, улов usuario-00/
# usuario-81): раньше здесь жил свой жёсткий кортеж, не знавший про
# flash/sticker/proyavka/raspad/vydelenie из `fx_put.TRANS` — `fx_put.py
# --auto` честно расставлял их, а эта проверка читала «КАНАЛ БЕЗ
# ЭФФЕКТОВ» и держала сдачу (и в `ship.sh` это тихо гасило пуш `exit 1`
# сразу после инфо-строки, без явного «ОШИБКА»). Берём список у fx_put.py,
# как уже сделано для `DEFAULT_CHANNELS` (П-0819).
_FALLBACK = ("inset", "mosaic", "panels", "wipe", "depth", "tear",
             "player", "curl", "slides", "stamps", "torn", "filmwin")
try:
    sys.path.insert(0, HERE)
    import fx_put as _fxp
    FX_VIEWS = tuple(sorted(set(("inset",)) | set(_fxp.TRANS)))
except Exception:
    FX_VIEWS = _FALLBACK

ОБЯЗАНЫ = ("ПЛАНЕТА", "5 МИНУТ", "ДИПЛОМАТИЯ СИЛЫ")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    try:
        d = json.load(open(sys.argv[1], encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("fx_check: не прочитать %s (%s)" % (sys.argv[1], e))
        return 0
    ch = str(d.get("channel", "")).strip().upper().replace("Ё", "Е")
    if ch not in ОБЯЗАНЫ:
        print("эффекты канала: не требуются (%s)" % (ch or "канал не указан"))
        return 0
    n = sum(1 for s in d.get("scenes", [])
            if str(s.get("fx", "")).strip().lower() in FX_VIEWS)
    if n == 0:
        print("КАНАЛ БЕЗ ЭФФЕКТОВ. Его слово 04.11 и 06.11: ставим на ролики "
              "%s, не больше трёх. Одна команда:" % ch)
        print("    python3 ~/.claude/skills/news-video/template/fx_put.py "
              "%s --auto" % sys.argv[1])
        print("  (подходящих сцен в ролике нет вообще — VIDEORYAD_NO_FX=1)")
        return 1
    print("эффекты канала %s: %d" % (ch, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
