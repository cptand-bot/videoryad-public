#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПОЛНЫЙ ПРОХОД ПО МЕНЮ КАРТОЧЕК И ДОСЬЕ — ОБЯЗАТЕЛЬНАЯ ЗАПИСЬ (04.12.2026).

Его прямое слово 04.12 после живого случая (тема «Отказ Москвы»: 3 карточки
из 80, 2 готовых фото досье лежали без дела, а гейт сказал «чисто» — он
проверяет только МИНИМАЛЬНУЮ плотность, не полный проход):

«Сначала берётся текст, анализируется... берётся весь массив наших данных,
все эти карточки, которые у нас есть, сопоставляется с текстом... Можем ли
мы брать эту карточку в работу согласно этого текста? И если есть хоть
небольшая доля вероятности, что мы можем, значит мы берём её. И так
пройтись по всем карточкам... до 80. Можем ли мы вставить картинки, или
видео из георадара... И так по всем. ...Это должно быть частью алгоритма.
Если оно не сделано, дальше не идти.»

ЧТО ЭТО ДОБАВЛЯЕТ. Раньше «прошёлся по меню» было нигде не записано и
ничем не проверялось — решение «взять/не взять» существовало только в
голове вкладки на секунду. Теперь это файл `menu-reshenie.json` в папке
проекта: по ОДНОЙ записи на каждую карточку текущего меню и на каждый файл
в `dossier/`, с явным «взял: сцена N» или «не взял: причина». Пустых/
отсутствующих записей быть не может — гейт это печатает, а не предполагает.

    python3 menu_sverka.py <папка проекта> --skeleton > menu-reshenie.json
        # шаблон: каждая карточка меню + каждый файл досье, значение "" —
        # заполнить ДО КОНЦА, иначе --check не пройдёт
    python3 menu_sverka.py <папка проекта> --check <scenes.json>
        # печатает отказ или «проход полный»; код выхода 1/0

ПОКА WARN, НЕ FAIL (04.12.2026, не блокируем три сданных сегодня ролика
задним числом) — обязательным (FAIL) становится со следующего ролика,
начатого ПОСЛЕ сегодняшней раскатки; `obyazatelno.py` зовёт этот файл сам
и решает сам, в тот же гейт встроено ничего менять не нужно.
"""
import argparse
import importlib.util as _ilu
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _menu_card_codes():
    """card:<вид> из текущего обязательного меню — зовём obyazatelno.py
    --list тем же интерпретатором, чтобы список был ровно тот, что видит
    гейт, а не отдельно угаданный здесь."""
    out = subprocess.run([sys.executable, os.path.join(HERE, "obyazatelno.py"), "--list"],
                         capture_output=True, text=True).stdout
    return sorted(set(re.findall(r"card:([a-z0-9_]+)", out)))


def _dossier_files(proj):
    d = os.path.join(proj, "dossier")
    if not os.path.isdir(d):
        return []
    return sorted(f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f)))


def skeleton(proj):
    data = {}
    for c in _menu_card_codes():
        data["card:%s" % c] = ""
    for f in _dossier_files(proj):
        data["dossier:%s" % f] = ""
    return data


def _scenes_views(scenes_path):
    try:
        d = json.load(open(scenes_path, encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    scenes = d.get("scenes", d) if isinstance(d, dict) else d
    if not isinstance(scenes, list):
        return set()
    out = set()
    for s in scenes:
        if not isinstance(s, dict):
            continue
        src = str(s.get("source") or "")
        if src.startswith("card:"):
            out.add(src.split(":", 1)[1])
        elif s.get("view"):
            out.add(str(s["view"]))
    return out


def check(proj, scenes_path):
    path = os.path.join(proj, "menu-reshenie.json")
    cards = _menu_card_codes()
    dossier = _dossier_files(proj)
    need = ["card:%s" % c for c in cards] + ["dossier:%s" % f for f in dossier]
    if not need:
        return True, "меню пустое и досье нет — проход тривиален"
    if not os.path.isfile(path):
        return False, (
            "НЕТ ПРОХОДА ПО МЕНЮ: файла menu-reshenie.json в папке проекта нет. "
            "Нужно решение по каждой из %d карточек меню и %d файлам досье — "
            "python3 menu_sverka.py <папка> --skeleton > menu-reshenie.json, "
            "заполнить каждую запись «взял: сцена N» или «не взял: причина»."
            % (len(cards), len(dossier)))
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return False, "menu-reshenie.json не читается: %s" % e
    missing = [k for k in need if not str(data.get(k) or "").strip()]
    if missing:
        return False, (
            "ПРОХОД ПО МЕНЮ НЕПОЛНЫЙ: %d записей без решения из %d. Первые: %s"
            % (len(missing), len(need), ", ".join(missing[:12])))
    views = _scenes_views(scenes_path) if scenes_path else set()
    bad = []
    for c in cards:
        v = str(data.get("card:%s" % c) or "")
        if v.lower().startswith("взял") and c not in views:
            bad.append(c)
    if bad:
        return False, (
            "РЕШЕНИЕ «ВЗЯЛ» НЕ ПОДТВЕРЖДЕНО СЦЕНОЙ: %s — отмечено взятым в "
            "menu-reshenie.json, а в сценарии такого вида card:<вид> нет. "
            "Поставь карточку либо исправь запись." % ", ".join(bad[:12]))
    взято = sum(1 for k in need if str(data.get(k) or "").lower().startswith("взял"))
    return True, ("проход по меню полный: %d карточек меню, %d файлов досье, "
                   "взято %d, все решения подтверждены" % (len(cards), len(dossier), взято))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proj")
    ap.add_argument("--skeleton", action="store_true")
    ap.add_argument("--check", metavar="SCENES_JSON")
    a = ap.parse_args()
    if a.skeleton:
        print(json.dumps(skeleton(a.proj), ensure_ascii=False, indent=2))
        return 0
    if a.check:
        ok, msg = check(a.proj, a.check)
        print(msg)
        return 0 if ok else 1
    print("скажи --skeleton или --check <scenes.json>")
    return 2


if __name__ == "__main__":
    sys.exit(main())
