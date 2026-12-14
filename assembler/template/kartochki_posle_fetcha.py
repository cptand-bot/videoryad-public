#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КАРТОЧКА БЕЗ МАТЕРИАЛА — ФОТО СТАВИТСЯ ВНУТРЬ НЕЁ, НЕ РЯДОМ.

Его слово 15.12.2026: «надо сделать так, чтобы они не могли не доехать... а
если в карточке ничего не ставится, то пускай всё равно идёт в поиск за
фото — пускай ставит фото в эту карточку».

Было: сцена без материала (`kartochki_srazu.py`) превращалась в обычный
`press_photo` — фото находится, но в кадре голый снимок, карточки нет
вообще. Фото для неё и правда нужно искать и качать — но `card_put.py`
НАСТРОГО запрещает кадр ИЗ `images/scene_NNN.*` внутри карточки (правило
12.11: гейт повтора считает кадр сцены и фото карточки одним пулом).
Поэтому `fetch_assets_news.py` (правка той же даты) качает для такой сцены
ВТОРОЙ, отдельный файл в `cards/photo/card_NNN.jpg` — обычным водопадом
press_photo, те же сита (бан, клейма, тяжёлый текст).

Этот скрипт — звено МЕЖДУ фетчем и рисовалкой карточек: зовётся из
`posle_fetcha` (faza.sh), когда `cards/photo/card_NNN.jpg` уже может лежать
на диске. Смотрит пометку `card_photo_view` (ставит `kartochki_srazu.py`) —
нашёлся файл, зовёт `card_put.py` с этим видом (`split` — лицо/кадр слева,
текст справа, единственный вид библиотеки, кому для материала хватает
одного фото). Вид встаёт тем же путём, что и у обычной раскадровки
(`card_put.py` сам меняет `source` на `card:<вид>` и кладёт задание в
очередь). Не докачалось вовсе, или `card_put` отказал (текст не влез, вид
уже занят) — сцена остаётся обычным `press_photo` со своим обычным кадром
в `images/` (его туда кладёт та же правка `fetch_assets_news.py` —
запасной путь всегда цел, дыры в ролике не будет).

    python3 kartochki_posle_fetcha.py <ролик>.scenes.json

Папка `cards/photo/` берётся рядом со сценарием.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
CARD_PUT = os.path.join(SKILL, "fullcycle", "card_put.py")


def _сцены(scenes_path):
    d = json.load(open(scenes_path, encoding="utf-8"))
    sc = d["scenes"] if isinstance(d, dict) and isinstance(d.get("scenes"), list) else d
    return d, sc


def _снять_pometku(scenes_path, sid):
    """Перечитывает файл заново и убирает `card_photo_view` у ОДНОЙ сцены.

    Читать заново перед КАЖДОЙ правкой обязательно (не одним общим
    словарём на весь прогон) — `card_put.py` при успехе САМ пишет файл на
    диск (меняет `source` на `card:<вид>`), и устаревшая копия в памяти
    этим изменением затёрла бы его правку на любой уже обработанной сцене."""
    d, sc = _сцены(scenes_path)
    for s in sc:
        if isinstance(s, dict) and s.get("id") == sid:
            s.pop("card_photo_view", None)
            break
    json.dump(d, open(scenes_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def main():
    if len(sys.argv) < 2:
        sys.exit("нужен путь к <ролик>.scenes.json")
    scenes_path = sys.argv[1]
    proj_dir = os.path.dirname(os.path.abspath(scenes_path)) or "."
    cards_photo = os.path.join(proj_dir, "cards", "photo")
    _, sc = _сцены(scenes_path)
    # Список кандидатов снимаем ОДИН раз в начале — дальше на каждую
    # правку файл перечитывается заново (см. `_снять_pometku`).
    кандидаты = [(s.get("id"), str(s.get("card_photo_view")),
                  str(s.get("text") or s.get("текст") or "").strip())
                 for s in sc if isinstance(s, dict)
                 and s.get("card_photo_view")
                 and str(s.get("source") or "") == "press_photo"]
    if not кандидаты:
        print("kartochki_posle_fetcha: нет сцен на отметке — пропуск")
        return 0
    поставлено, осталось_фото = 0, 0
    for sid, вид, текст in кандидаты:
        try:
            sid = int(sid)
        except (TypeError, ValueError):
            continue
        kadr = os.path.join(cards_photo, "card_%03d.jpg" % sid)
        if not os.path.isfile(kadr):
            осталось_фото += 1
            continue
        r = subprocess.run(
            [sys.executable, CARD_PUT, scenes_path, str(sid), вид,
             "--photo", kadr, "--text", текст],
            capture_output=True, text=True)
        # ПОМЕТКА СНИМАЕТСЯ В ЛЮБОМ ИСХОДЕ. Успех — `card_put` уже заменил
        # `source` на `card:<вид>` сам, снимаем только служебное поле.
        # Отказ — сцена остаётся обычным `press_photo` НАВСЕГДА, а не на
        # следующий повторный заход: вторая попытка с тем же текстом даст
        # тот же отказ (слишком длинный текст/вид уже занят), пробовать
        # снова на каждом fetch-only круге смысла нет.
        _снять_pometku(scenes_path, sid)
        if r.returncode == 0:
            поставлено += 1
            print("  [ОК]    сцена %d → card:%s (фото %s)"
                  % (sid, вид, os.path.basename(kadr)))
        else:
            хвост = (r.stderr or r.stdout or "").strip().splitlines()
            print("  [ОСТАЁТСЯ ФОТО] сцена %d: %s"
                  % (sid, хвост[-1] if хвост else "код %d" % r.returncode))
    print("kartochki_posle_fetcha: в карточку поставлено %d, фото без "
          "файла пока %d (ждут фетча)" % (поставлено, осталось_фото))
    return 0


if __name__ == "__main__":
    sys.exit(main())
