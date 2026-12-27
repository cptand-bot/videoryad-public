#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""БАТЧ-ДВЕРЬ КЛЮЧЕЙ КАРТОЧЕК — один вход на весь комплект.

Улов 93 и 93-А (14.11, вкладка `usuario-b2`, цена — ЧЕТЫРЕ захода к агенту
на один ролик). Путь был такой: `kartochki_srazu --naznachennye --stavit`
вывел ключи из текста для 7 карточек из 56, а остальные вкладка заказывала у
агента — и он раз за разом возвращал то, чего у вида нет:

  * плюральные имена вместо флагов: `--repliki`, `--pary`, `--tezisy`,
    `--soobshcheniya`, `--rows` (у `card_put` флаги одиночные: `--replika`,
    `--para`, `--tezis`, `--soobshchenie`, `--row`). Такой вызов argparse
    отбивает целиком — «unrecognized arguments», карточка не встаёт;
  * ЧУЖИЕ содержательные ключи: `--row` виду, у которого рядов не бывает;
  * ВЫДУМАННЫЕ пути: `--photo images/022.jpg`, `--shot images/043.jpg` —
    это кадры СЦЕН (их правило 12.11 внутрь карточки не пускает), и вдобавок
    таких файлов на диске нет.

Заходами это не лечится: вкладка трижды цитировала агенту его же подсказку, и
трижды получала те же ключи. Поэтому фильтрация переехала из обвязки вкладки
в КОД — одна дверь принимает список `{id, view, args}` как есть, сама
приводит имена к флагам двери, выбрасывает чужое и выдуманное, добирает
обязательное из текста той же сцены и ставит карточку.

    python3 template/kartochki_batch.py <ролик>.scenes.json --zadanie ответ.json
    python3 template/kartochki_batch.py <ролик>.scenes.json --zadanie - --stavit
    cat ответ.json | python3 … --zadanie - --stavit --otpravit

Без `--stavit` печатается только разбор (что встанет, что отброшено, чего не
хватает) — ничего не пишется. Формат задания терпимый, у агента он гуляет:

    [{"id": 22, "view": "lenta", "args": {"--text": "…",
                                          "--soobshchenie": ["…", "…"]}}]
    [{"sid": 22, "вид": "lenta", "ключи": "--text «…» --soobshchenie «…»"}]

Код возврата: 0 — отказов нет; 1 — часть сцен не встала (их список в отчёте).
"""
import argparse
import importlib.util as _ilu
import json
import os
import re
import shlex
import subprocess
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD_PUT = os.path.join(SKILL, "fullcycle", "card_put.py")
CARDS_CLOUD = os.path.join(SKILL, "fullcycle", "cards_cloud.py")
SRAZU = os.path.join(SKILL, "template", "kartochki_srazu.py")

# Ключи-РАМКА: подпись, кикер, первоисточник, должность, автор. Они не
# принадлежат ни одному виду и у любого вида безвредны — их не трогаем.
РАМКА = {"text", "title", "source", "kick", "role", "author", "accent",
         "watermark", "anim", "tail_zoom", "force", "dry_run", "images"}

# Флаги, в которых стоит ПУТЬ К ФАЙЛУ, — их проверяем диском (улов 93-А).
ПУТЕВЫЕ = {"--photo", "--shot", "--a-photo", "--b-photo", "--photo-b"}

# ── БЕСЧИСЛОВОЙ ВХОД ВИДА — ЭТО СВОЙ КЛЮЧ, А НЕ ЧУЖОЙ (16.11, блокер
# `usuario-ed`, восемь сцен ролика `planeta-1-peregovory-kitay-1711`) ──
# Таблица `card_put.VIEWS` называет только ОБЯЗАТЕЛЬНЫЕ ключи, поэтому
# `sobytiya` стоит в ней одной строкой — у `relsy`. Для `line`, `slope`,
# `pie`, `waterfall` и `network` это ВТОРОЙ, равноправный вход: перечень
# названий без величин, значения равные, ось и подписи значений гасятся
# (П-0097, раскатано 13.11). Батч-дверь же считала ключ «чужим видом»,
# выбрасывала его ДО вызова двери — и дверь честно требовала «метка=12».
# Вкладке оставалось выдумать цифры или оставить сцены пустыми при живом
# гейте рисовки. Его правило 28.10 дословно: «если нет цифр, не ставим
# цифры… не надо какие-то точности, нам наглядно надо показать».
ДОП_КЛЮЧИ = {
    "sobytiya": {"relsy", "line", "slope", "pie", "waterfall", "network"},
    # Расширено 01.12.2026 по факту — 484 живых отказа из
    # kartochki_chuzhie_klyuchi.tsv (26.11-01.12), не по догадке. Его
    # прямое слово: «быстро это сделать сейчас же и раскатать».
    "soobshcheniya": {
        "bubbles", "device", "doc", "dok_mosaic", "dok_title", "dok_wall",
        "dok_word", "dossier", "duel", "film_frame", "globus_map",
        "karta_brifing", "kreslo", "lenta_foto", "line", "map", "map_dist",
        "map_regions", "marker_serif", "mehanizm", "network", "paper_hand",
        "paper_typed", "pechat", "perematka", "pereskaz", "pie", "prohod",
        "prolog", "pull", "quote", "radar", "relsy", "repliki",
        "shtamp_lestnica", "slope", "sortirovka", "split", "strike",
        "tape", "torn", "tribuna", "vyrezka", "vyrezka_kontur", "kollazh", "oskolki", "pritsel", "waterfall",
        "zal", "zal_efir", "zal_ekran", "zal_g01", "zal_g18", "zal_g44",
        "zal_g48", "zal_kub", "zal_makety", "zal_pol", "zal_schetchik",
        "zal_shkala", "zal_slova", "zastavka",
    },
    "items": {
        "bubbles", "chertezh", "device", "dok_mosaic", "dok_wall",
        "dossier", "film", "karta_brifing", "kartoteka", "kompas",
        "line", "map_dist", "network", "otschet_dney", "paper_hand",
        "paper_typed", "pechat", "relsy", "repliki", "slope", "strike",
        "waterfall", "zal", "zal_g18", "zal_g44", "zal_makety", "zal_pol",
        "zal_slova",
    },
    "left": {"chertezh", "duel", "map_regions", "relsy", "slope", "split",
              "torn"},
    "right": {"chertezh", "duel", "map_regions", "relsy", "slope", "split",
               "torn"},
    "value": {"map_regions", "otbivka", "pie"},
    "kadry": {"film"},
    "points": {"map", "zal_shkala"},
    "repliki": {"split"},
    "region": {"map_regions"},
}

# ЖУРНАЛ ЧУЖИХ КЛЮЧЕЙ — ЧТОБЫ ДАННЫЕ НЕ ТЕРЯЛИСЬ (26.11.2026). Улов
# usuario-8f: Codex шлёт другие синонимы (--storony/--obekty/--punkty/
# --fakt/--ocenka) под виды, которых в ДОП_КЛЮЧИ нет — расширять таблицу
# по смыслу слова, не видя реальных данных, означает рисковать принять
# чужое содержание в неверный вид молча. Проект, где это случилось,
# к вечеру обычно уже сдан и убран — улики теряются. Теперь каждый такой
# отказ пишется сюда, с реальным видом, флагом и куском значения, чтобы
# расширять ДОП_КЛЮЧИ можно было по факту, а не по догадке.
_ЧУЖИЕ_ЖУРНАЛ = os.path.join(SKILL, "template", "upakovka_lib",
                              "kartochki_chuzhie_klyuchi.tsv")


def _зафиксировать_chuzhoy(вид, флаг, значения):
    try:
        os.makedirs(os.path.dirname(_ЧУЖИЕ_ЖУРНАЛ), exist_ok=True)
        _зн = str(значения[0] if значения else "")[:80].replace("\t", " ")
        import datetime
        with open(_ЧУЖИЕ_ЖУРНАЛ, "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\t%s\n"
                    % (datetime.datetime.now().isoformat(timespec="seconds"),
                       вид, флаг, _зн))
    except OSError:
        pass

# Виды, которые величин не знают вовсе и ждут названия в `--place`.
КАРТОЧНЫЕ_МЕСТА = ("map", "bubbles", "map_regions", "map_dist")


def _v_imena(вид, ключи):
    """Перечень названий — в тот ключ, которым вид его принимает.

    Тот же блокер 16.11: агент пишет названия через `--row`/`--sobytiya` на
    всех видах подряд, а карты и кружки знают только `--place` (величины им
    не нужны вовсе, у вида нет шкалы). Ключ выбрасывался как чужой, дверь
    отвечала «не хватает --place», сцена уезжала пустой. Перекладываем сами,
    правую часть «=» срезаем.
    """
    if вид not in КАРТОЧНЫЕ_МЕСТА:
        return ключи, []
    if ключи.get("--place") or ключи.get("--places"):
        return ключи, []
    ключи = dict(ключи)
    имена, откуда = [], []
    for ф in ("--row", "--rows", "--sobytiya", "--sobytie"):
        for зн in (ключи.pop(ф, None) or []):
            имя = str(зн).split("=", 1)[0].split(">", 1)[0].strip()
            if not имя:
                continue
            имена.append(имя)
            if ф not in откуда:
                откуда.append(ф)
    if not имена:
        return ключи, []
    ключи["--place"] = имена
    return ключи, ["названия переложены %s → --place (%d шт.): виду «%s» "
                   "величины не нужны" % ("/".join(откуда), len(имена), вид)]


def _modul(path):
    sp = _ilu.spec_from_file_location("_m_" + os.path.basename(path), path)
    m = _ilu.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _vidy(дверь=None):
    """Таблица видов ДВЕРИ: вид → список обязательных ключей (dest).

    15.11, улов `usuario-27` и `usuario-55`: таблица бралась ВСЕГДА у
    `card_put`, а `poster`, `dof`, `wall` живут в `element_put`, `photo` —
    в `style_card`. Их видов в таблице нет, значит «свои» ключи пусты, и
    `--photo` попадал в «чужие» и выбрасывался — через батч эти виды
    нельзя было поставить В ПРИНЦИПЕ, хотя прямой вызов двери те же ключи
    принимает. Теперь таблица читается у ТОЙ двери, которая будет звана.
    """
    try:
        return dict(getattr(_modul(дверь or CARD_PUT), "VIEWS", {}) or {})
    except Exception:
        return {}


def _dver(вид):
    """Дверь вида — та же логика, что у `kartochki_srazu` (не дублируем)."""
    try:
        return _modul(SRAZU)._dver_vida(вид)
    except Exception:
        return CARD_PUT


def _vyzovy(текст):
    """Куски исходника двери: содержимое каждого `add_argument(...)`.

    Считаем скобки, а не ловим регуляркой до конца строки: в `card_put`
    два вызова стоят в одной строке (`--top-who`; `--top-text`), а другие
    растянуты на пять строк — регулярка склеивала их в один и теряла `dest`.
    """
    out = []
    for м in re.finditer(r"add_argument\(", текст):
        i, глубина = м.end(), 1
        while i < len(текст) and глубина:
            if текст[i] == "(":
                глубина += 1
            elif текст[i] == ")":
                глубина -= 1
            i += 1
        out.append(текст[м.end():i - 1])
    return out


def _flagi(дверь):
    """Что дверь принимает: {флаг}, {чужое имя → флаг}, {флаг → dest}, append.

    Читается из САМОГО исходника двери, а не из списка в этом файле: иначе
    новый ключ двери молча стал бы «чужим» и выбрасывался. Это тот же урок,
    что с видами эффектов — список в двух местах расходится.
    Плюс замечание `usuario-b2` 14.11: у части видов ключ «динамический»
    (`--repliki` у вида `repliki`) и в `--help` его нет вовсе — поэтому
    берём и dest-имена, они и есть то, чем зовёт агент.
    """
    флаги, алиасы, dest_po_flagu, многократные = set(), {}, {}, set()
    try:
        текст = open(дверь, encoding="utf-8").read()
    except OSError:
        return флаги, алиасы, dest_po_flagu, многократные
    for вызов in _vyzovy(текст):
        имена = re.findall(r'"(--[a-z0-9][a-z0-9-]*)"', вызов)
        if not имена:
            continue
        флаги.update(имена)
        м = re.search(r'dest="([a-z0-9_]+)"', вызов)
        dest = м.group(1) if м else имена[0][2:].replace("-", "_")
        for ф in имена:
            dest_po_flagu[ф] = dest
            if 'action="append"' in вызов:
                многократные.add(ф)
        # Агент зовёт ключ ИМЕНЕМ ПОЛЯ, а не флагом: `--repliki` вместо
        # `--replika`. Алиас строится сам из `dest=` — ровно те пять случаев,
        # на которых сгорели три захода 14.11.
        for вариант in ("--" + dest, "--" + dest.replace("_", "-")):
            if вариант not in флаги:
                алиасы.setdefault(вариант, имена[0])
    return флаги, алиасы, dest_po_flagu, многократные


def _klyuchi_iz_teksta(вид, текст):
    """Ключи, которые выводятся из текста сцены (`kartochki_srazu._klyuchi`).

    Нужно для «подставляет обязательные»: если агент забыл `--value` или
    `--na-polu`, добирать их из текста ЭТОЙ ЖЕ сцены законно — числа и
    фамилии при этом не выдумываются, они берутся из реплики.
    """
    try:
        m = _modul(SRAZU)
        # ТОЛЬКО ПОДОГНАННАЯ ПОД ВИД ФРАЗА (15.11, улов `usuario-55`):
        # запасной путь `or m._fraza(текст)` подставлял текст сцены ЦЕЛИКОМ,
        # он не влезал в ёмкость вида, и дверь отбивала сцену — то есть
        # «агент не дал ключ» наказывалось СИЛЬНЕЕ, чем «дал плохой».
        # Не вышло целой фразы — ключей не добираем, вид честно уходит
        # вкладке с понятной причиной.
        фраза = m._fraza_pod_vid(вид, текст)
        if not (фраза or "").strip():
            return []
        return m._klyuchi(вид, фраза, текст) or []
    except Exception:
        return []


КАВЫЧКИ = "«»\u201c\u201d\u201e\u201f\"\u2018\u2019"


def _bez_kavychek(зн):
    """Снять кавычки агента: он пишет `--author «Сергей Рябков»`.

    `shlex` ёлочки за кавычки не считает — значение рвалось по пробелу, и
    гейт имени видел ««Сергей» вместо «Сергей Рябков» (поймано живьём
    14.11 на пробе батч-двери).
    """
    т = str(зн).strip()
    # ПУСТОЕ ЗНАЧЕНИЕ ВЕШАЛО ДВЕРЬ НАВСЕГДА (16.11, улов `usuario-81`: два
    # прогона по 30 и 15 минут съедены МОЛЧА, без ошибки и без таймаута).
    # `КАВЫЧКИ` — строка, а пустая подстрока входит в ЛЮБУЮ строку: на пустом
    # `т` условие `т[:1] in КАВЫЧКИ` давало True, срез ничего не менял, и
    # цикл крутился вечно. Тот же класс, что правка 15.11, из-за которой и
    # появилась дымовая проба дверей. Сама `card_put.py` на тех же данных
    # отвечает за секунду «не хватает --source» — то есть виновата была
    # именно чистка кавычек в батч-двери.
    while т and т[:1] in КАВЫЧКИ:
        т = т[1:]
    while т and т[-1:] in КАВЫЧКИ:
        т = т[:-1]
    return т.strip()


def _tokeny(стр):
    """Разбор строки ключей с уважением к ёлочкам: «…» — один токен."""
    out, буфер, внутри = [], "", False
    for ч in стр:
        if ч == "\u00ab":
            внутри, буфер = True, буфер
            continue
        if ч == "\u00bb":
            внутри = False
            continue
        if ч.isspace() and not внутри:
            if буфер:
                out.append(буфер)
                буфер = ""
            continue
        буфер += ч
    if буфер:
        out.append(буфер)
    return out


def _podognat_frazu(вид, фраза, текст_сцены=""):
    """Фраза под ёмкость вида. Возвращает (фраза, правилась, беда).

    `card_put` отбивает «текст не влезает в вид: 5 строк при 2» — отказ
    законный, но заходом к агенту он не лечится: вид ёмкостью две строки
    физически не возьмёт абзац. Логика подгонки уже есть в
    `kartochki_srazu._fraza_pod_vid` (мерит ШРИФТОМ, а не знаками), здесь
    она применяется к тексту АГЕНТА, а не к выбранному нами.

    ОБРЫВОК МОЛЧА НЕ СТАВИМ (его слово 14.11, поймал трижды за час:
    «Ответ из Европы уже начинает»): если целой мысли не выходит ни из
    фразы агента, ни из текста сцены, вид отдаётся вкладке — это
    самоотвод, а не обрезка.
    """
    try:
        m = _modul(SRAZU)
    except Exception:
        return фраза, False, ""
    for источник in (фраза, текст_сцены):
        if not str(источник or "").strip():
            continue
        try:
            подогнанная = m._fraza_pod_vid(вид, источник)
        except Exception:
            return фраза, False, ""
        if подогнанная and подогнанная.strip():
            п = подогнанная.strip()
            if п == фраза.strip():
                return фраза, False, ""
            return п, True, ""
    return фраза, False, ("фраза не влезает в вид «%s», а целой мысли из "
                          "текста сцены не выходит — вид ставит вкладка "
                          "своей формулировкой" % вид)


def _pary_klyuchey(argv):
    """Разбор готовой командной строки в {флаг: [значения]}."""
    out, i = {}, 0
    while i < len(argv):
        т = argv[i]
        if not т.startswith("--"):
            i += 1
            continue
        if "=" in т:
            ф, зн = т.split("=", 1)
            out.setdefault(ф, []).append(_bez_kavychek(зн))
            i += 1
            continue
        зн = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else ""
        out.setdefault(т, []).append(_bez_kavychek(зн) if зн else зн)
        i += 2 if зн else 1
    return out


def _args_zapisi(запись):
    """Ключи записи в виде {флаг: [значения]} — формат у агента гуляет."""
    сыро = None
    for к in ("args", "klyuchi", "ключи", "keys", "cmd", "command", "команда"):
        if к in запись:
            сыро = запись[к]
            break
    if сыро is None:
        # Ключи разложены прямо в записи: {"id":…, "view":…, "--text":…}
        сыро = {к: v for к, v in запись.items() if str(к).startswith("--")}
    if isinstance(сыро, str):
        стр = сыро
        # В строке может стоять и сама команда — хвост после имени вида.
        стр = re.sub(r"^.*?card_put\.py\s+\S+\s+\d+\s+\S+\s*", "", стр)
        return _pary_klyuchey(_tokeny(стр))
    if isinstance(сыро, list):
        return _pary_klyuchey([str(x) for x in сыро])
    if isinstance(сыро, dict):
        out = {}
        for к, v in сыро.items():
            ф = str(к)
            if not ф.startswith("--"):
                ф = "--" + ф.strip("-").replace("_", "-")
            зн = v if isinstance(v, list) else [v]
            out[ф] = ["" if x is None else _bez_kavychek(x) for x in зн]
        return out
    return {}


def _zapisi(задание):
    """Список записей из ответа агента — хоть списком, хоть словарём."""
    if isinstance(задание, dict):
        for к in ("cards", "карточки", "scenes", "сцены", "items", "list"):
            if isinstance(задание.get(к), list):
                задание = задание[к]
                break
        else:
            задание = [задание]
    out = []
    for з in задание or []:
        if not isinstance(з, dict):
            continue
        ном = None
        for к in ("id", "sid", "scene", "сцена", "номер", "no", "n"):
            if з.get(к) not in (None, ""):
                try:
                    ном = int(str(з[к]).strip().lstrip("0") or "0")
                except ValueError:
                    ном = None
                break
        вид = ""
        for к in ("view", "vid", "вид", "kind", "card", "карточка"):
            if з.get(к):
                вид = str(з[к]).strip()
                break
        if вид.startswith("card:"):
            вид = вид[len("card:"):].strip()
        if ном and вид:
            out.append((ном, вид, _args_zapisi(з)))
    return out


def _tekst_sceny(scenes, ном):
    try:
        d = json.load(open(scenes, encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    сц = d.get("scenes", d) if isinstance(d, dict) else d
    for i, s in enumerate(сц, 1):
        н = s.get("id") or s.get("sid") or i
        try:
            н = int(str(н).lstrip("0") or "0")
        except ValueError:
            н = i
        if н == ном:
            return (s.get("text") or s.get("текст") or "").strip()
    return ""


def _proverit_put(флаг, значение, корень):
    """Путь на диске и ВНЕ `images/` — иначе это выдумка или кадр сцены.

    Формат `путь.jpg=подпись` у `--shot` сохраняем: проверяем только путь.
    """
    путь = значение.split("=", 1)[0].strip()
    if not путь:
        return None, "пустой путь"
    полн = путь if os.path.isabs(путь) else os.path.join(корень, путь)
    if not os.path.exists(полн):
        return None, "такого файла нет на диске: %s" % путь
    низ = os.path.basename(путь)
    в_images = (os.sep + "images" + os.sep) in os.path.abspath(полн) + os.sep
    if в_images or re.match(r"^scene_?\d{2,3}\.", низ):
        return None, ("это кадр СЦЕНЫ (%s) — правило 12.11 внутрь карточки "
                      "его не пускает" % низ)
    return значение, ""


# ── ПРЕДПОЛЁТ: ЖИВЫЕ ОТКАЗЫ ВИДОВ, ПОЙМАННЫЕ НА РОЛИКЕ (14.11) ──
# Улов `usuario-b2` на комплекте 56: четыре вида отбиваются уже ПОСЛЕ вызова
# двери, причём отказ стоит круга — агенту надо заказывать ключи заново.
# Дешевле сказать это здесь, на разборе, пока ничего не поставлено. Класс
# тот же, что улов 77: отказ, не названный заранее, стоит ровно один круг.
МАКЕТЫ = ("банк", "больница", "лэп", "корабль", "самолёт", "вертолёт", "ракета")  # 22.11


def _predpolyot(вид, ключи):
    """Замечания, которые видны ДО вызова двери. Список строк."""
    out = []
    зн = lambda ф: [str(x) for x in (ключи.get(ф) or [])]
    if вид == "zal_makety":
        мак = зн("--maket") + зн("--makety")
        for м in мак:
            if "=" not in м:
                out.append("--maket «%s» — нужен формат «модель=подпись»" % м[:30])
            elif м.split("=", 1)[0].strip().lower() not in МАКЕТЫ:
                out.append("--maket «%s» — модели бывают только %s"
                           % (м.split("=", 1)[0].strip()[:20], "/".join(МАКЕТЫ)))
    if вид == "zal" and len(зн("--sheet") + зн("--sheets")) < 6:
        out.append("виду «zal» нужно ШЕСТЬ --sheet, иначе дверь отобьёт "
                   "«пустым коридором»")
    перечень = зн("--sobytiya") + зн("--sobytie")
    # РАДАР ПЕРЕЧЕНЬ НЕ БЕРЁТ, И ЭТО НЕ НЕДОСМОТР (его разбор 13.11): без
    # разных величин по осям профиль вырождается в правильный многоугольник,
    # 85% кадра остаётся чёрным. Сказать это ДО вызова двери дешевле круга.
    if вид == "radar" and перечень:
        out.append("радар перечень НЕ берёт: без РАЗНЫХ величин по осям "
                   "профиль вырождается в многоугольник (его разбор 13.11). "
                   "Перечень названий — это relsy или bubbles; радар "
                   "обязателен только там, где в тексте есть ряд величин")
    if вид == "bars" and перечень:
        out.append("bars ставится дверью element_put и берёт ОТНОСИТЕЛЬНУЮ "
                   "высоту 0..1: --bar «КИТАЙ=0.9» --bar «ИРАН=0.55». Это не "
                   "цифры из текста, а соотношение — его слово 28.10")
    if вид == "slope" and not перечень:
        for р in зн("--row") + зн("--rows"):
            if "=" in р and ">" not in р:
                out.append("--row «%s» — у slope ряд пишется «было>стало», "
                           "без знака равенства" % р[:30])
    if вид == "line" and not перечень:
        for р in зн("--row") + зн("--rows"):
            if "=" not in р:
                out.append("--row «%s» — у line ряд пишется «метка=значение»"
                           % р[:30])
    if вид in ("vyrezka_kontur", "kollazh"):
        out.append("вид режет маской СИЛУЭТ ЧЕЛОВЕКА: на фото без фигуры "
                   "облако молча не нарисует ничего — проверь кадр глазами")
    return out


def _sobrat(ном, вид, ключи, scenes, корень, виды):
    """Разбор одной записи: (argv, что отброшено, причина отказа, замечания)."""
    # РОТАЦИЯ ВИДОВ — ГЕЙТ В ДВЕРИ (23.12, его слово «одни и те же карточки = шаблон = бан канала»): вид из
    # .konveyer/format.json ne_brat (шёл в последних роликах канала) в кадр не ставится, кто бы его ни назначил —
    # Codex, круг правок, kartochki_srazu. Файла нет (старый конвейер) — гейт молчит. Контейнеры и обязательная оболочка не в ne_brat.
    try:
        _fp = os.path.join(корень, ".konveyer", "format.json")
        if os.path.exists(_fp):
            _ff = json.load(open(_fp, encoding="utf-8"))
            if вид in set(_ff.get("ne_brat") or []):
                return [], [], ("вид «%s» шёл в последних роликах канала (%s) — ротация: взять вид из НОВЫХ (format.json novye) "
                                "или свободный не из запрещённых" % (вид, ", ".join(_ff.get("istoriya") or []))), []
    except Exception:
        pass
    дверь = _dver(вид) or CARD_PUT
    флаги, алиасы, dest_po_flagu, многократные = _flagi(дверь)
    # таблица ТОЙ двери, которую позовём (15.11): у element_put и
    # style_card свои виды и свои обязательные ключи
    свои_виды = виды if дверь == CARD_PUT else _vidy(дверь)
    обязательные = list((свои_виды.get(вид) or ([],))[0]) \
        if вид in свои_виды else []
    свои = set(обязательные)
    # Содержательные ключи ДРУГИХ видов — то, что агент подставляет чаще
    # всего. Рамка (подпись, кикер, источник) чужой не бывает.
    # ЕСЛИ ВИДА НЕТ В ТАБЛИЦЕ СВОЕЙ ДВЕРИ — НЕ ФИЛЬТРУЕМ ВОВСЕ: пусть
    # дверь сама скажет, чего ей не хватает. Выбрасывать ключи по чужой
    # таблице значит ломать постановку на ровном месте.
    чужие = (_soderzhatelnye(свои_виды) - РАМКА - свои) \
        if вид in свои_виды else set()
    # Второй вход вида чужим ключом не считается (16.11, см. ДОП_КЛЮЧИ).
    чужие -= {к for к, где in ДОП_КЛЮЧИ.items() if вид in где}

    ключи, _перевод = _v_imena(вид, ключи)
    argv, отброшено, замечания, стоит = [], [], [], set()
    замечания += _перевод
    for флаг, значения in ключи.items():
        ф = флаг if флаг in флаги else алиасы.get(флаг, "")
        if not ф:
            отброшено.append("%s — у двери %s такого ключа нет"
                             % (флаг, os.path.basename(дверь)))
            continue
        dest = dest_po_flagu.get(ф, ф[2:].replace("-", "_"))
        if dest in чужие:
            _зафиксировать_chuzhoy(вид, флаг, значения)
            отброшено.append("%s — ключ ЧУЖОГО вида (виду «%s» он не нужен; "
                             "записано в kartochki_chuzhie_klyuchi.tsv для "
                             "расширения ДОП_КЛЮЧИ по факту)"
                             % (флаг, вид))
            continue
        взято = 0
        for зн in (значения if ф in многократные else значения[:1]):
            if ф in ПУТЕВЫЕ:
                годный, беда = _proverit_put(ф, str(зн), корень)
                if годный is None:
                    отброшено.append("%s %s — %s" % (ф, зн, беда))
                    continue
                зн = годный
            зн = str(зн)
            # ПРИЗЫВЫ ДИКТОРА — НЕ СОДЕРЖАНИЕ КАРТОЧКИ (23.12, его кадр: card:bullets «Подпишитесь на канал / Напишите в
            # комментариях» в пунктах «Заявление конгрессмена»). Такие значения отбрасываем; останется мало пунктов — дверь
            # сама скажет «не хватает», и вид уйдёт в круг правок/самоотвод, а не в эфир с мусором.
            if dest not in ("photo", "video", "lica", "kadry") and re.search(
                    r"подпис(ыва)?йтесь|подпишитесь|подписк[аи] на канал|напишите в коммент|пишите в коммент|в комментариях|"
                    r"ставьте лайк|поставьте лайк|жми(те)? колокол|не забудьте подписаться|если вам интересн", зн, re.I):
                отброшено.append("%s «%s» — призыв диктора (подписка/комментарии), в карточку не идёт" % (ф, зн[:50]))
                continue
            if dest == "text":
                зн, правилась, беда_текста = _podognat_frazu(
                    вид, зн, _tekst_sceny(scenes, ном))
                if беда_текста:
                    return argv, отброшено, беда_текста, замечания
                # ТЕКСТ КАРТОЧКИ — ТОЛЬКО ЦЕЛОЕ ПРЕДЛОЖЕНИЕ (его кадр 23.12, mv-2412 сц. 21 card:pismo «…после завершения»):
                # сцена режется по фразам SRT, и Codex отдаёт обрывок как есть; дверь срезает до последнего знака конца
                # предложения, а если целого предложения нет — самоотвод, карточку формулирует круг правок
                _з = " ".join(str(зн).split())
                if _з and not re.search(r"[.!?…»\"]$", _з):
                    _mm = list(re.finditer(r"[.!?…]", _з))
                    if _mm and _mm[-1].end() >= 25:
                        зн = _з[:_mm[-1].end()].strip(); правилась = True
                        замечания.append("--text срезан до целого предложения (был обрывок)")
                    else:
                        return argv, отброшено, ("--text обрывок без конца предложения: «…%s» — дай целую мысль"
                                                 % _з[-40:]), замечания
                if правилась:
                    замечания.append("--text подогнан под ёмкость вида «%s» "
                                     "(иначе дверь отбила бы «не влезает»)" % вид)
            argv += [ф, зн]
            взято += 1
        if взято:
            стоит.add(dest)
        # ЛИСТ ИЗ ОДНОЙ СТРОКИ ИНСТРУМЕНТ СЧИТАЕТ ПУСТЫМ (замечание
        # `usuario-b2` 14.11, проверено на живом ролике): просить у агента
        # 3-6 строк, а не одну фразу. Это замечание, а не отказ.
        if dest == "text" and взято and len(str(значения[0])) < 90 \
                and not any("подогнан" in з for з in замечания):
            замечания.append("--text короче 90 знаков (%d) — лист выйдет "
                             "пустым, проси у агента 3-6 строк"
                             % len(str(значения[0])))

    # ПЕРЕЧЕНЬ ЗАКРЫВАЕТ ТРЕБОВАНИЕ «rows» (16.11, тот же блокер): у этих
    # видов `--sobytiya` — ВТОРОЙ ВХОД, а не недостающий ключ. Без этой
    # строки дверь брала перечень, а потом сама же объявляла самоотвод «не
    # хватает обязательного: rows» и ДОБИРАЛА ряд из текста сцены — то есть
    # подставляла в диаграмму то, чего в тексте как данных нет.
    if "sobytiya" in стоит and вид in ДОП_КЛЮЧИ["sobytiya"]:
        стоит.add("rows")

    # «VIDEO» И «PHOTO» У «VIDEO_OKNO» — ЭТО «ИЛИ», НЕ ДВА ОБЯЗАТЕЛЬНЫХ
    # (03.12.2026, живой случай: --video дан, --photo не дан — батч-дверь
    # требовала ОБА, хотя сама `card_put.py` эту пару уже разводит как «ровно
    # один из двух» в своём main()). Та же логика — «rows» у этого вида
    # заменяется картой места (--map-lon/--map-lat), сюда пока не дотянуто
    # за отсутствием живого случая.
    if вид in ("video_okno", "tv_v_komnate"):
        if "video" in стоит and "photo" in обязательные:
            стоит.add("photo")
        elif "photo" in стоит and "video" in обязательные:
            стоит.add("video")

    # ── ДОБОР ВОЗМОЖНОСТЕЙ ВИДА — ДО проверки обязательного (его слово 23.12): фото персоны из базы закрывает и обязательное photo ──
    try:
        argv, _доб0 = _dobor_vozmozhnostey(вид, argv, стоит, dest_po_flagu, _tekst_sceny(scenes, ном), корень, set(обязательные), многократные, ном)
        замечания += _доб0
    except Exception as _e:
        замечания.append("добор возможностей не отработал: %s" % _e)
    # ── ДОБОР ОБЯЗАТЕЛЬНОГО ИЗ ТЕКСТА ТОЙ ЖЕ СЦЕНЫ ──
    нехватка = [к for к in обязательные if к not in стоит]
    if нехватка:
        текст = _tekst_sceny(scenes, ном)
        добор = _pary_klyuchey(_klyuchi_iz_teksta(вид, текст)) if текст else {}
        for ф, зн in добор.items():
            d = dest_po_flagu.get(ф, ф[2:].replace("-", "_"))
            if d not in нехватка:
                continue
            for v in (зн if ф in многократные else зн[:1]):
                argv += [ф, v]
            нехватка.remove(d)
            замечания.append("%s добран из текста сцены" % ф)
    if нехватка:
        return argv, отброшено, ("не хватает обязательного: %s — из текста "
                                 "сцены не выводится" % ", ".join(нехватка)), замечания
    return argv, отброшено, "", замечания


_KICK_USED = set()   # кикеры, уже выданные в этом прогоне (ротация §2.1)


# ВИДЫ ПОД МАТЕРИАЛ, которые Codex не берёт «потому что нечего положить» (КАРТОЧКИ-ПЛАН-2412 §2.7): dest → откуда (konveyer/material.py)
МАТЕРИАЛ_ВИДЫ = {"kto_est_kto": "lica", "oskolki": "kadry", "stena_ulik": "items", "dok_mosaic": "okna", "wall": "shot"}  # wall: 25.12


def _material():
    sys.path.insert(0, os.path.expanduser("~/.claude/skills/konveyer"))
    import material
    return material


def _dobor_vozmozhnostey(вид, argv, стоит, dest_po_flagu, текст, корень, obyaz=None, mnogo=None, nom=None):
    """Необязательные ключи вида, под которые материал есть в тексте/базе: карта места, фото персоны, подпись."""
    доб = []
    kl = {}
    try:
        kl = json.load(open(os.path.expanduser("~/.claude/skills/konveyer/vidy_klyuchi.json"), encoding="utf-8"))
    except Exception:
        pass
    params = set(kl.get(вид) or []) | set(obyaz or [])
    flag = {d: f for f, d in dest_po_flagu.items()}
    т = " ".join(str(текст or "").split())
    # 1. карта места: ключи map_lon/map_lat есть у вида, город из текста есть в словаре движка
    if "map_lon" in params and "map_lon" not in стоит and т:
        try:
            src = open(os.path.expanduser("~/projects/videoryad-cloud-rezerv/dvizhok/karta.py"), encoding="utf-8").read()
            cities = dict(re.findall(r'"([А-ЯЁ][а-яёА-ЯЁ\- ]+)":\s*\(([-\d.]+,\s*[-\d.]+)\)', src))
            tl = т.lower(); hit = None; best = 10 ** 9
            for name in cities:   # ПЕРВЫЙ по тексту город — место события; не самый длинный по имени
                stem = name.lower()[:-1] if len(name) > 5 else name.lower()
                mm = re.search(r"\b" + re.escape(stem), tl)
                if mm and mm.start() < best:
                    best = mm.start(); hit = name
            if hit:
                lon, lat = [float(x) for x in cities[hit].split(",")]
                for d, v in (("map_lon", lon), ("map_lat", lat), ("map_point_lon", lon), ("map_point_lat", lat), ("map_kick", hit)):
                    f = flag.get(d) or "--" + d.replace("_", "-")
                    if d not in стоит:
                        argv += [f, str(v)]; стоит.add(d)
                доб.append("карта места добрана: %s" % hit)
        except Exception as e:
            доб.append("карта места не добрана: %s" % e)
    # 2. фото персоны из базы — ТОЛЬКО по фамилии из sloy/pravila.PERSONY (material.portrety). Было: первое слово имени папки
    #    по корню без последней буквы — «АЛЕКСАНДР-СТУББ» ловился на «Владимир Александрович» и Стубб ехал в сцену про Зеленского
    #    (сухая проба 23.12 22:50). Один портрет — одна карточка (foto_ispolzovano).
    if "photo" in params and "photo" not in стоит and "video" not in стоит and т and вид not in ("video_okno", "tv_v_komnate", "video_okno_dannye"):
        try:
            _mt = _material(); pp = _mt.portrety(т, _mt.Ispolzovano(корень), 1, корень)
            if pp:
                argv += [flag.get("photo") or "--photo", pp[0][0]]; стоит.add("photo")
                доб.append("фото персоны добрано из базы: %s" % pp[0][1])
        except Exception as e:
            доб.append("фото персоны не добрано: %s" % e)
        # 2а. персоны в базе нет — файл досье ТОГО ЖЕ ПОСТА (lica_dosye: люди поста ∩ люди сцены) или папка медиатеки по словам
        #     сцены (§2.3); один файл — одна карточка (.konveyer/foto_ispolzovano.json, в т.ч. кадры тела)
        if "photo" not in стоит:
            try:
                m = _material().material_dlya_sceny(корень, т, n=1)
                if m:
                    argv += [flag.get("photo") or "--photo", m[0][0]]; стоит.add("photo")
                    доб.append("фото добрано из %s: %s" % ("досье" if "/dossier/" in m[0][0] else "медиатеки", os.path.basename(m[0][0])))
            except Exception as e:
                доб.append("материал сцены не добран: %s" % e)
    # 7. ВИДЫ ПОД МАТЕРИАЛ (§2.7): пустые lica/kadry/items/okna — собрать из базы персон, досье, медиатеки; нет ≥2 (окон 4) — не ставим
    if вид in МАТЕРИАЛ_ВИДЫ and МАТЕРИАЛ_ВИДЫ[вид] not in стоит and т:
        try:
            m = _material().material_dlya_vida(вид, корень, т)
            for d, vals in m.items():
                f = flag.get(d) or "--" + d.replace("_", "-")
                if d in стоит or not vals:
                    continue
                if f in (mnogo or ()):
                    for v in vals:
                        argv += [f, v]
                else:
                    argv += [f] + list(vals)
                стоит.add(d)
            if m:
                доб.append("материал вида «%s» собран: %d шт." % (вид, len(m.get(МАТЕРИАЛ_ВИДЫ[вид]) or [])))
            else:
                доб.append("материал вида «%s» не найден (база/досье/медиатека) — вид не поставить" % вид)
        except Exception as e:
            доб.append("материал вида не собран: %s" % e)
    # 2б. автор и роль у цитатных видов (split/portret_quote/pull/doc/quote…): персона с глаголом речи в тексте сцены
    if ("author" in params or "role" in params) and "author" not in стоит and т:
        try:
            sys.path.insert(0, os.path.expanduser("~/projects/videoryad-cloud-rezerv/sloy"))
            import pravila as _pr
            tl = т.lower(); who = None
            if re.search(r"сказа|заяви|написа|назва|по словам|по мнению|отмети|подчеркн|добави|уверя|счита|предупред|сообщ", tl):
                for stem, (name, role) in _pr.PERSONY.items():
                    if re.search(r"\b" + stem, tl):
                        who = (name, role); break
            if who:
                if "author" in params and "author" not in стоит:
                    argv += [flag.get("author") or "--author", who[0]]; стоит.add("author")
                if "role" in params and "role" not in стоит:
                    argv += [flag.get("role") or "--role", who[1]]; стоит.add("role")
                доб.append("автор цитаты добран: %s" % who[0])
        except Exception as e:
            доб.append("автор цитаты не добран: %s" % e)
    # 3. подпись под материалом (caption) — первое целое предложение сцены, если поле есть и пусто
    if "caption" in params and "caption" not in стоит and т:
        m = re.match(r"(.{20,140}?[.!?…])\s", т + " ")
        if m:
            argv += [flag.get("caption") or "--caption", m.group(1)]; стоит.add("caption")
            доб.append("подпись добрана из текста")
    # 4. ЗАГОЛОВОК/КИКЕР (план КАРТОЧКИ-ПЛАН-2412 §2.1, его слово 23.12 «добери функционал, который сидит в движке»):
    #    kick — 2–4 слова ЗАГЛАВНЫМИ: персона → место → источник → слова с большой буквы внутри первого предложения; иначе не ставим
    #    (выдуманный кикер хуже пустого). title — первое целое предложение ≤60 знаков, иначе его начало до запятой; обрывков не ставим.
    #    Только если у ДВЕРИ есть такой флаг (`flag`) — ключ рисовалки без флага двери сломал бы вызов.
    _nado_kick = "kick" in params and "kick" not in стоит and "kick" in flag
    _nado_title = "title" in params and "title" not in стоит and "title" in flag
    if т and (_nado_kick or _nado_title):
        try:
            sys.path.insert(0, os.path.expanduser("~/projects/videoryad-cloud-rezerv/sloy"))
            import pravila as _pr
            первое = re.split(r"(?<=[.!?…])\s", т, maxsplit=1)[0].strip()
            if _nado_kick:
                # кандидаты по порядку: персоны → места → издания; в пределах одного прогона (темы) один и тот же кикер
                # не повторяем, пока есть другой кандидат — иначе на теме про Зеленского все карточки кричат одно имя
                tl = т.lower()
                канд = [n for n, _r, _s in _pr.persony(т)] + [m[0] for m in _pr.mesta(т)] + \
                       [name.strip("«»") for stem, (name, _r) in _pr.ISTOCHNIKI.items() if stem in tl]
                kick = next((k for k in канд if k.upper() not in _KICK_USED), канд[0] if канд else None)
                if not kick:
                    слова = re.findall(r"[А-ЯЁа-яёA-Za-z][А-ЯЁа-яёA-Za-z\-]{2,}", первое)
                    caps = [w for w in слова[1:] if w[0].isupper()]
                    kick = " ".join(caps[:3]) if caps else ""
                kick = " ".join(kick.replace("«", "").replace("»", "").split()[:4]).upper()
                if kick:
                    _KICK_USED.add(kick)
                    argv += [flag["kick"], kick]; стоит.add("kick"); доб.append("кикер добран: %s" % kick)
                else:
                    доб.append("кикер не добран: в сцене нет персоны/места/источника")
            if _nado_title:
                # сцены режутся по субтитрам и часто начинаются с середины фразы («плана украинцам предъявить…») —
                # берём первое предложение, которое НАЧИНАЕТСЯ с заглавной и ЦЕЛИКОМ влезает в 60 знаков; иначе не ставим
                предл = [x.strip() for x in re.split(r"(?<=[.!?…])\s", т) if x.strip()]
                title = next((x for x in предл if re.match(r"[А-ЯЁA-Z«]", x) and re.search(r"[.!?…]$", x)
                              and 8 <= len(x) <= 60), None)
                if title:
                    title = re.sub(r"\.$", "", title)
                    argv += [flag["title"], title]; стоит.add("title"); доб.append("заголовок добран: %s" % title)
                else:
                    доб.append("заголовок не добран: нет целого предложения ≤60 знаков")
        except Exception as e:
            доб.append("кикер/заголовок не добран: %s" % e)
    # 5. ИСТОЧНИК (§2.2): издание из pravila.ISTOCHNIKI в тексте сцены, иначе канал поста досье, откуда взято фото/видео
    #    (имя файла досье начинается с <channel>_<id>, см. lica_dosye.py).
    if "source" in params and "source" not in стоит and "source" in flag and т:
        try:
            sys.path.insert(0, os.path.expanduser("~/projects/videoryad-cloud-rezerv/sloy"))
            import pravila as _pr
            src = None; tl = т.lower()
            for stem, (name, _r) in _pr.ISTOCHNIKI.items():
                if stem in tl:
                    src = name; break
            if not src:
                for i, a in enumerate(argv[:-1]):
                    if a in (flag.get("photo"), flag.get("video")) and "dossier" in str(argv[i + 1]):
                        m = re.match(r"([A-Za-z][A-Za-z0-9_]{2,})_\d{3,}", os.path.basename(str(argv[i + 1])))
                        if m:
                            src = "t.me/" + m.group(1); break
            if src:
                argv += [flag["source"], src]; стоит.add("source"); доб.append("источник добран: %s" % src)
        except Exception as e:
            доб.append("источник не добран: %s" % e)
    # 6. ПРИМЕЧАНИЕ (§2.2, note у диаграмм/карт) — ВТОРОЕ целое предложение сцены (первое уходит в title, не дублировать)
    if "note" in params and "note" not in стоит and "note" in flag and т:
        предл = [x.strip() for x in re.split(r"(?<=[.!?…])\s", т) if x.strip()]
        if len(предл) >= 2 and 20 <= len(предл[1]) <= 140:
            argv += [flag["note"], предл[1]]; стоит.add("note"); доб.append("примечание добрано из текста")
    # 8. ДИАГРАММЫ И КАРТЫ (§2.4): единица из текста (--unit), страна по-русски (--region у globus_map); ряды не выдумываем
    #    (его правило). labels/show_values/legend у рисовалок без флага двери — не трогаем (мина: ключи без CLI).
    if т:
        try:
            if "unit" in params and "unit" not in стоит and "unit" in flag:
                u = _material().edinica(т)
                if u:
                    argv += [flag["unit"], u]; стоит.add("unit"); доб.append("единица добрана: %s" % u.strip())
            if "region" in params and "region" not in стоит and "region" in flag:
                r = _material().strana(т)
                if r:
                    argv += [flag["region"], r]; стоит.add("region"); доб.append("регион добран: %s" % r)
        except Exception as e:
            доб.append("единица/регион не добраны: %s" % e)
    # 9. ОФОРМЛЕНИЕ (§2.5): сторона окна чередуется по чётности сцены (video_okno/split) — подряд одинаковых окон не бывает
    if "side" in params and "side" not in стоит and "side" in flag and nom is not None:
        st = "left" if int(nom) % 2 else "right"
        argv += [flag["side"], st]; стоит.add("side"); доб.append("сторона: %s" % st)
    return argv, доб


def _soderzhatelnye(виды):
    """Все содержательные ключи таблицы видов (dest-имена)."""
    out = set()
    for v in виды.values():
        треб = v[0] if v and isinstance(v[0], (list, tuple)) else []
        out.update(треб)
    return out


def _uzhe_stoit(корень, ном):
    """Задание уже в `cards/queue` — `card_put` его НЕ перезаписывает.

    Замечание `usuario-b2` 14.11: чтобы добавить фото к готовой карточке,
    ей пришлось править `cards/queue/scene_014.json` руками. Поэтому дверь
    не делает вид, что поставила: говорит прямо, что задание уже есть.
    """
    return os.path.isfile(os.path.join(корень, "cards", "queue",
                                       "scene_%03d.json" % ном))


def main():
    ap = argparse.ArgumentParser(
        description="батч-дверь: список карточек от агента → поставленные сцены")
    ap.add_argument("scenes")
    ap.add_argument("--zadanie", required=True,
                    help="файл с ответом агента (json) или «-» для stdin")
    ap.add_argument("--stavit", action="store_true",
                    help="поставить; без него только разбор")
    ap.add_argument("--otpravit", action="store_true",
                    help="после постановки отправить рисовку в облако")
    ap.add_argument("--force", action="store_true",
                    help="передать --force двери (плотность и повтор)")
    a = ap.parse_args()

    if not os.path.isfile(a.scenes):
        raise SystemExit("нет файла сцен: %s" % a.scenes)
    корень = os.path.dirname(os.path.abspath(a.scenes)) or "."
    сыро = sys.stdin.read() if a.zadanie == "-" else open(
        a.zadanie, encoding="utf-8").read()
    # Агент любит обернуть ответ в ```json — снимаем, это не ошибка задания.
    м = re.search(r"```(?:json)?\s*(.+?)```", сыро, re.S)
    if м:
        сыро = м.group(1)
    try:
        задание = json.loads(сыро)
    except ValueError as e:
        raise SystemExit("задание не читается как json: %s" % e)

    записи = _zapisi(задание)
    if not записи:
        raise SystemExit("в задании нет ни одной записи вида {id, view, args}")
    виды = _vidy()
    print("В ЗАДАНИИ КАРТОЧЕК: %d" % len(записи))

    план, самоотводы, уже = [], [], []
    # 25.12 17:25 (mv-2612-1, ds-2612-2): --stavit применял ВСЕ задания codex.cards.json и card_put переписывал source живой сцены
    # обратно на card:<вид> — «откат правок». Задание ставится только если сцена сейчас карточка того же вида или ещё без решения.
    try:
        _d = json.load(open(a.scenes, encoding="utf-8")); _sc = _d.get("scenes", _d) if isinstance(_d, dict) else _d
        _src = {int(x.get("id")): str(x.get("source", "")) for x in _sc}
    except Exception:
        _src = {}
    for ном, вид, ключи in записи:
        _cur = _src.get(int(ном), "")
        if _cur and not _cur.startswith("card") and not a.force:
            print("  [ПРОПУСК] сцена %-3d %-16s сцена уже живая (%s) — задание не ставлю" % (ном, вид, _cur[:40]))
            continue
        if _cur.startswith("card:") and _cur.split(":", 1)[1].split()[0] != вид and not a.force:
            print("  [ПРОПУСК] сцена %-3d %-16s вид сцены сменён на %s — задание не ставлю" % (ном, вид, _cur[:40]))
            continue
        if виды and вид not in виды and not _dver(вид):   # вид ничей
            самоотводы.append((ном, вид, "такого вида нет ни у одной двери"))
            continue
        if _uzhe_stoit(корень, ном):
            уже.append((ном, вид))
            continue
        argv, отброшено, беда, замечания = _sobrat(
            ном, вид, ключи, a.scenes, корень, виды)
        замечания += _predpolyot(вид, ключи)
        for о in отброшено:
            print("  отброшено:  сцена %-3d %s" % (ном, о))
        for з in замечания:
            print("  замечание:  сцена %-3d %s" % (ном, з))
        if беда:
            самоотводы.append((ном, вид, беда))
            continue
        план.append((ном, вид, argv))

    if уже:
        print("\nзадание уже лежит в cards/queue (%d) — `card_put` его НЕ "
              "перезапишет:" % len(уже))
        print("  " + " · ".join("%d %s" % (н, в) for н, в in уже))
    print("\nготово к постановке: %d · самоотвод: %d"
          % (len(план), len(самоотводы)))
    for ном, вид, беда in самоотводы:
        print("  [САМООТВОД] сцена %-3d %-16s %s" % (ном, вид, беда))
    if not a.stavit:
        print("\nничего не поставлено (нужен ключ --stavit)")
        return 0

    поставлено, отказы = 0, []
    for ном, вид, argv in план:
        дверь = _dver(вид) or CARD_PUT
        кмд = [sys.executable, дверь, a.scenes, str(ном), вид] + argv
        if a.force:
            кмд.append("--force")
        r = subprocess.run(кмд, capture_output=True, text=True, cwd=корень)
        if r.returncode == 0:
            поставлено += 1
            print("  [ОК]    сцена %-3d → %s" % (ном, вид))
        else:
            хвост = [с for с in (r.stderr or r.stdout or "").splitlines() if с.strip()]
            отказы.append((ном, вид, хвост[0] if хвост else "код %d" % r.returncode))

    print("\nпоставлено карточек: %d из %d" % (поставлено, len(план)))
    for ном, вид, беда in отказы:
        print("  [ОТКАЗ] сцена %-3d %-16s %s" % (ном, вид, беда))
    if a.otpravit and поставлено:
        print("\nотправляю рисовку в облако:")
        subprocess.run([sys.executable, CARDS_CLOUD, a.scenes], cwd=корень)
    return 0 if not отказы and not самоотводы else 1


if __name__ == "__main__":
    sys.exit(main())
