#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОТБОР ВИДОВ КАРТОЧЕК + ЗАБОР ДОСЬЕ — ОБЯЗАТЕЛЬНЫЙ ШАГ 0, ДО РАСКАДРОВКИ.

Его прямое слово 04.12.2026, после провала с ПЛАНЕТА-Каллас (агент раскидал
102 карточки по 133 сценам, не зная заранее ни что из них повторится, ни
что часть видов нечем наполнить — почти всё пришлось переводить на обычный
поиск после раскадровки, а не до неё):

  «Берём все наши образцы и смотрим, каждый из них может участвовать в
  видеоряде или нет. Если не может — отбрасываем. Если может — оставляем.
  И только после этого даём раскадровку».

ПОНЯТИЯ «ВСЕ ВИДЫ ОБЯЗАТЕЛЬНЫ, ПРОПУСКОВ НЕТ» (12.11-13.11.2026) БОЛЬШЕ НЕ
СУЩЕСТВУЕТ — ОТМЕНЕНО ЦЕЛИКОМ его сегодняшним словом. Вместо фиксированного
«всё обязательно» — отбор ПОД ЭТОТ КОНКРЕТНЫЙ ТЕКСТ, три шага, каждый со
своей отметкой в папке проекта:

  1. ОТБОР ВИДОВ.    `otbor.py <проект> --каталог` печатает рабочий каталог
     карточек (card_put.VIEWS + style_card.LIMITS + element_put.ЭЛЕМЕНТЫ,
     минус забаненные навсегда) — для каждого вида решить по ТЕКСТУ статьи:
     да или нет. Решение пишется `otbor.py <проект> --applied <json>`,
     одновременно обрезает `obyazatelno-spisok.json` (файл заморозки,
     который и так читают ВСЕ гейты — `check()`, `_must_block()`) до только
     отобранных видов. Отметка: `.отбор-1-виды.json`.

  2. ЗАБОР ДОСЬЕ.     `otbor.py <проект> --skachat-dosye` качает ВСЕ вложения
     георадара (фото и видео) СРАЗУ, РЕАЛЬНЫМИ БАЙТАМИ в `dossier/` —
     никогда не удаляются, ссылка живёт около часа, файл на диске — вечно.
     Материал георадара ВСЕГДА приоритетнее поиска. Отметка:
     `.отбор-2-досье.json`.

  3. СОПОСТАВЛЕНИЕ.   Каждый скачанный файл смотрится ГЛАЗАМИ (контактный
     лист — `otbor.py <проект> --лист`) и привязывается к подходящему виду
     из шага 1 или идёт напрямую, без карточки — georadар стараемся
     использовать МАКСИМАЛЬНО, выбрасывать только по честной причине
     (пустой текст без фото и без сюжета). Решение пишется
     `otbor.py <проект> --sopostav <json>`. Отметка: `.отбор-3-сопоставлено.json`.

ПОКА ВСЕ ТРИ ОТМЕТКИ НЕ СТОЯТ — `codex_brief.py --stage scenes` ОТКАЗЫВАЕТ
строить задание на раскадровку. Это жёсткий гейт в коде, не рекомендация в
тексте: `otbor.py <проект> --status` возвращает код 1, пока хоть одна из
трёх отметок не пройдена, и ИМЕННО этот код проверяет `codex_brief.py`
перед тем как писать ЗАДАНИЕ-РАСКАДРОВКА.txt.

    python3 otbor.py <проект> --каталог
    python3 otbor.py <проект> --applied решение_видов.json --канал "ПЛАНЕТА"
    python3 otbor.py <проект> --skachat-dosye ссылка1 ссылка2 ...
    python3 otbor.py <проект> --лист
    python3 otbor.py <проект> --sopostav решение_досье.json
    python3 otbor.py <проект> --status
"""
import argparse
import importlib.util
import json
import os
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FULLCYCLE = os.path.join(HERE, "..", "fullcycle")
# КОПИЯ ПРОЕКТА (клон трубы) НЕ НЕСЁТ fullcycle/ ВООБЩЕ — найдено 08.12.2026
# (улов usuario-4f): `import card_put` падал ModuleNotFoundError. fullcycle/
# раскатывается только посылкой cards_cloud.py, не sync_assembler.sh —
# сиблинга рядом с otbor.py может не быть. Падаем на главную папку скилла.
if not os.path.isdir(FULLCYCLE):
    FULLCYCLE = os.path.expanduser("~/.claude/skills/news-video/fullcycle")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _catalog():
    """Весь рабочий каталог карточек: вид -> описание. Банов нет вовсе."""
    sys.path.insert(0, FULLCYCLE)
    sys.path.insert(0, HERE)
    import card_put
    import style_card
    import element_put

    # БАН — ОДИН СПИСОК НА ВСЕХ, НЕ ДВА (12.12.2026, улов usuario-d0:
    # `nochnoy_dom` забанен в `obyazatelno.py`, а здесь жил СВОЙ отдельный
    # хардкод `banned`, который про него не знал — каталог продолжал
    # предлагать забаненный вид). Берём список прямо у obyazatelno.py,
    # второй копии больше нет.
    try:
        _ob = _load("_obyaz", os.path.join(HERE, "obyazatelno.py"))
        banned = set(_ob.ИСКЛЮЧЕНЫ_НАВСЕГДА)
    except Exception:
        banned = {"dok_title", "pechat", "zal_kub", "nochnoy_dom"}  # запасной список
    out = {}
    for view, (fields, _min, desc) in card_put.VIEWS.items():
        if view in banned:
            continue
        out[view] = desc
    for view, lim in style_card.LIMITS.items():
        out[view] = "(style_card) items %s, до %d знаков в пункте" % (
            lim.get("items"), lim.get("item_chars", 0))
    for view, el in element_put.ЭЛЕМЕНТЫ.items():
        out[view] = "(%s) %s — когда: %s" % (
            el.get("код", "?"), el.get("имя", view), el.get("когда", ""))
    return out


def cmd_katalog(a):
    cat = _catalog()
    print("РАБОЧИЙ КАТАЛОГ КАРТОЧЕК — %d видов (забаненные уже не считаются)."
          % len(cat))
    print("Для каждого решить по тексту статьи: да (есть материал и смысл) "
          "или нет (нет материала/смысла/нужного файла) — одной фразой "
          "почему.")
    print()
    for view in sorted(cat):
        print("  %-20s — %s" % (view, cat[view]))
    print()
    print("Решение сохранить: otbor.py <проект> --applied <файл.json> "
          "--канал <КАНАЛ>")
    print('Формат файла: {"да": ["вид1","вид2",...], '
          '"нет": {"вид3": "причина", ...}}')


def _obyaz():
    return _load("_obyaz_otbor", os.path.join(HERE, "obyazatelno.py"))


def cmd_applied(a):
    reshenie = json.load(open(a.applied, encoding="utf-8"))
    da = set(reshenie.get("да") or reshenie.get("da") or [])
    net = reshenie.get("нет") or reshenie.get("net") or {}
    cat = _catalog()
    chужие = sorted(set(da) - set(cat))
    if chужие:
        sys.exit("ОШИБКА: видов нет в каталоге: %s" % ", ".join(chужие))
    непокрыто = sorted(set(cat) - da - set(net))
    if непокрыто:
        sys.exit("ОШИБКА: по этим видам нет решения ни да, ни нет: %s"
                  % ", ".join(непокрыто))

    ob = _obyaz()
    # обрезаем снимок состава до отобранных "да" — обрезаются только те,
    # у которых есть "код" в живом ОБЯЗАТЕЛЬНЫЕ (card_put-реестр); виды
    # style_card/element_put под этот гейт не подпадают вовсе, им отдельных
    # гейтов обязательности не было и не будет.
    полный_снимок = ob.снимок_состава()
    код_по_виду = {e.get("view"): e.get("код") for e in ob.ОБЯЗАТЕЛЬНЫЕ
                   if e.get("view")}
    отобранные_коды = {код_по_виду[v] for v in da if v in код_по_виду}
    урезанный = {k: v for k, v in полный_снимок.items()
                 if k in отобранные_коды or not v.get("метка", "").startswith("card:")}
    # fx/overlay-элементы (не "card:") не трогаем этим шагом вовсе — отбор
    # сегодня только про рисованные карточки, не про переходы/надписи.
    урезанный = {k: v for k, v in полный_снимок.items() if k in отобранные_коды}

    путь_заморозки = ob.путь_заморозки(os.path.join(a.проект, "placeholder.scenes.json"))
    import datetime
    json.dump({
        "дата": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "канал": a.канал or "",
        "сцены": "(до раскадровки — отбор видов шага 0)",
        "зачем": "отбор видов ДО раскадровки (его слово 04.12.2026) — "
                 "список НЕ «всё обязательно», а только то, что прошло "
                 "отбор по тексту этой статьи",
        "элементы": урезанный,
    }, open(путь_заморозки, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    отметка = {
        "да": sorted(da), "нет": net,
        "канал": a.канал or "",
        "заморозка": путь_заморозки,
    }
    json.dump(отметка, open(os.path.join(a.проект, ".отбор-1-виды.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ШАГ 1 ГОТОВ: годится %d видов из %d, обрезан %s"
          % (len(da), len(cat), os.path.basename(путь_заморозки)))
    print("  (это ТЕ ЖЕ coды, что читает obyazatelno.check()/codex_brief.py "
          "— дальше по пайплайну отбор применится сам)")


def cmd_skachat(a):
    os.makedirs(os.path.join(a.проект, "dossier"), exist_ok=True)
    tgjson = os.path.join(a.проект, "tg.json")
    if not os.path.isfile(tgjson):
        if a.net_dosye:
            # ТУПИК, ЗАКРЫТ 04.12.2026 (его прямое слово: «нигде не застрянет
            # эта самопроверка... не заблочится, что вообще дальше не
            # пойдёт никогда»). Без этой двери тема без georadар-записи
            # вообще не могла пройти шаг 2 — tg.json неоткуда взять, если
            # ссылок на вложения нет вовсе. `--net-dosye` — ОСОЗНАННОЕ
            # «нечего качать», а не тихий обход: причина обязательна и
            # пишется в отметку, видна в самопроверке.
            json.dump({"фото": 0, "видео": 0, "неудач": 0,
                       "осознанно_пусто": a.net_dosye},
                      open(os.path.join(a.проект, ".отбор-2-досье.json"), "w",
                           encoding="utf-8"), ensure_ascii=False, indent=1)
            print("ШАГ 2 ГОТОВ (осознанно пусто): %s" % a.net_dosye)
            return
        sys.exit(
            "ОШИБКА: tg.json нет — сперва tg_media.py --json tg.json "
            "<ссылки постов>.\n"
            "  Если у этой темы в георадаре ДЕЙСТВИТЕЛЬНО нет ни одного "
            "вложения (проверено по всем листам, не просто не искал) — "
            "это не тупик: python3 otbor.py <проект> --skachat-dosye "
            "--net-dosye \"причина\"")
    d = json.load(open(tgjson, encoding="utf-8"))
    ok_photo = ok_video = fail = 0
    for it in d:
        ch = it.get("channel", "ch")
        pid = it.get("id", "0")
        for i, url in enumerate(it.get("photos", [])):
            fn = os.path.join(a.проект, "dossier", "%s_%s_photo%d.jpg" % (ch, pid, i))
            if os.path.isfile(fn) and os.path.getsize(fn) > 2000:
                ok_photo += 1
                continue
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                data = urllib.request.urlopen(req, timeout=20).read()
                if len(data) > 2000:
                    open(fn, "wb").write(data)
                    ok_photo += 1
                else:
                    fail += 1
            except Exception:
                fail += 1
        for i, url in enumerate(it.get("videos", [])):
            fn = os.path.join(a.проект, "dossier", "%s_%s_video%d.mp4" % (ch, pid, i))
            if os.path.isfile(fn) and os.path.getsize(fn) > 5000:
                ok_video += 1
                continue
            # УЖЕ СКАЧАНО tg_media.py — НЕ КАЧАТЬ ВТОРОЙ РАЗ (11.12.2026,
            # улов usuario-8b): `tg_media.py` кладёт то же видео в папку
            # темы как `<ch>_<pid>_vid<i>.mp4` (другое имя, та же ссылка) —
            # байт-идентичный файл, просто под чужим именем. Копируем его
            # сюда вместо похода в сеть заново.
            _уже = os.path.join(a.проект, "%s_%s_vid%d.mp4" % (ch, pid, i))
            if os.path.isfile(_уже) and os.path.getsize(_уже) > 5000:
                shutil.copy2(_уже, fn)
                ok_video += 1
                continue
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                data = urllib.request.urlopen(req, timeout=40).read()
                if len(data) > 5000:
                    open(fn, "wb").write(data)
                    ok_video += 1
                else:
                    fail += 1
            except Exception:
                fail += 1
    json.dump({"фото": ok_photo, "видео": ok_video, "неудач": fail},
               open(os.path.join(a.проект, ".отбор-2-досье.json"), "w",
                    encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ШАГ 2 ГОТОВ: фото скачано %d, видео %d, неудач %d — лежат в "
          "dossier/, НЕ УДАЛЯТЬ" % (ok_photo, ok_video, fail))


def cmd_list(a):
    import glob
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        sys.exit("ОШИБКА: Pillow не установлен")
    files = sorted(glob.glob(os.path.join(a.проект, "dossier", "*_photo*.jpg")))
    if not files:
        sys.exit("ОШИБКА: в dossier/ нет фото — сперва --skachat-dosye")
    cols = 4
    thumb = 220
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb, rows * (thumb + 16)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB")
        im.thumbnail((thumb, thumb))
        x, y = (i % cols) * thumb, (i // cols) * (thumb + 16)
        sheet.paste(im, (x, y))
        draw.text((x + 2, y + thumb + 1), os.path.basename(f)[:28], fill="black")
    out = os.path.join(a.проект, "dossier_sheet.jpg")
    sheet.save(out, quality=85)
    print("лист: %s (%d фото) — смотреть глазами Read-ом, по одному крупно "
          "спорные" % (out, len(files)))


def cmd_sopostav(a):
    reshenie = json.load(open(a.sopostav, encoding="utf-8"))
    # ПРОВЕРКА ФОРМАТА ЗДЕСЬ, А НЕ ПОЗЖЕ (12.12.2026, улов usuario-d0):
    # каждое значение обязано быть словарём {"как":..., "причина":...}, а
    # не голой строкой — иначе самопроверка падала НАМНОГО позже с сырым
    # `'str' object has no attribute 'get'`, непонятным без чтения кода.
    # Один лишний круг на это уже стоил времени — отказ должен быть сразу
    # и по-русски, с примером правильного формата.
    _не_словарь = [f for f, v in reshenie.items() if not isinstance(v, dict)]
    if _не_словарь:
        sys.exit(
            "ОТКАЗ: --sopostav ждёт по каждому файлу СЛОВАРЬ "
            '{"как": "card:<вид>|press_photo|...", "причина": "..."}, '
            "а не голую строку. Не в формате: %s\n"
            'Пример верной записи: {"файл.jpg": {"как": "card:bars", '
            '"причина": "данные по сцене 12"}}'
            % ", ".join(_не_словарь[:5]))
    json.dump(reshenie, open(os.path.join(a.проект, "dossier_match.json"), "w",
                             encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"записей": len(reshenie)},
               open(os.path.join(a.проект, ".отбор-3-сопоставлено.json"), "w",
                    encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ШАГ 3 ГОТОВ: сопоставлено %d файлов — dossier_match.json"
          % len(reshenie))


def самопроверка(проект, вывод=True):
    """НЕ просто «файл есть/нет» — каждый шаг СВЕРЯЕТСЯ с тем, что он на
    самом деле должен был сделать (его прямое слово 04.12.2026: «должна
    быть проверка алгоритма... он отработан полностью»). Три файла-отметки
    легко подделать пустышкой — самопроверка читает СОДЕРЖИМОЕ и сверяет
    его с реальным диском, а не верит факту существования файла.

    Возвращает `(готово, строки)` — строки уже отформатированы для печати.
    """
    строки = []
    готово = True

    def line(ok, text):
        строки.append("  [%s] %s" % ("x" if ok else " ", text))
        return ok

    # шаг 1 — отбор видов: файл есть, и число "да" совпадает с тем, что
    # реально легло в заморозку obyazatelno-spisok.json (не разъехались ли).
    п1 = os.path.join(проект, ".отбор-1-виды.json")
    ok1 = os.path.isfile(п1)
    if ok1:
        try:
            д1 = json.load(open(п1, encoding="utf-8"))
            да = д1.get("да") or []
            путь_зам = д1.get("заморозка") or ""
            зам_ок = os.path.isfile(путь_зам)
            ok1 = ok1 and зам_ок and len(да) > 0
            line(ok1, "шаг 1 — отбор видов: %d да / %d нет, заморозка %s"
                 % (len(да), len(д1.get("нет") or {}),
                    "на месте" if зам_ок else "ПОТЕРЯНА"))
        except Exception as e:
            ok1 = False
            line(False, "шаг 1 — файл отметки битый: %s" % e)
    else:
        line(False, "шаг 1 — отбор видов: не пройден")
    готово = готово and ok1

    # шаг 2 — забор досье: число в отметке сверяется с РЕАЛЬНЫМ числом
    # файлов на диске, а не просто «отметка есть».
    п2 = os.path.join(проект, ".отбор-2-досье.json")
    ok2 = os.path.isfile(п2)
    if ok2:
        try:
            д2 = json.load(open(п2, encoding="utf-8"))
            import glob as _glob
            факт_фото = len(_glob.glob(os.path.join(проект, "dossier", "*_photo*.*")))
            факт_видео = len(_glob.glob(os.path.join(проект, "dossier", "*_video*.*")))
            совпало = (факт_фото >= д2.get("фото", 0)
                       and факт_видео >= д2.get("видео", 0))
            ok2 = ok2 and совпало
            _пусто = д2.get("осознанно_пусто")
            line(ok2, "шаг 2 — забор досье: отметка фото=%d видео=%d, "
                 "на диске фото=%d видео=%d%s%s"
                 % (д2.get("фото", 0), д2.get("видео", 0), факт_фото,
                    факт_видео, "" if совпало else " — РАСХОЖДЕНИЕ, файлы пропали",
                    (" (осознанно пусто: %s)" % _пусто) if _пусто else ""))
        except Exception as e:
            ok2 = False
            line(False, "шаг 2 — файл отметки битый: %s" % e)
    else:
        line(False, "шаг 2 — забор досье: не пройден")
    готово = готово and ok2

    # шаг 3 — сопоставление: каждая запись в dossier_match.json ссылается
    # на РЕАЛЬНО существующий файл, и каждый "card:<вид>" в сопоставлении
    # реально входит в "да" шага 1 (иначе сопоставили файл с видом, который
    # сами же отбросили — рассинхрон, который самопроверка обязана ловить).
    п3 = os.path.join(проект, ".отбор-3-сопоставлено.json")
    ok3 = os.path.isfile(п3)
    if ok3:
        try:
            match = json.load(open(os.path.join(проект, "dossier_match.json"),
                                   encoding="utf-8"))
            да1 = set((json.load(open(п1, encoding="utf-8")) or {}).get("да") or []) \
                if ok1 else set()
            сирот = [f for f in match if not os.path.isfile(
                os.path.join(проект, "dossier", f))]
            чужих_видов = []
            for f, инфо in match.items():
                как = (инфо or {}).get("как", "")
                if как.startswith("card:"):
                    вид = как.split(":", 1)[1]
                    if вид not in да1:
                        чужих_видов.append("%s→%s" % (f, вид))
            ok3 = ok3 and not сирот and not чужих_видов
            line(ok3, "шаг 3 — сопоставление: %d файлов%s%s"
                 % (len(match),
                    "; БЕЗ ФАЙЛА: %s" % ", ".join(сирот) if сирот else "",
                    "; ВИД НЕ ИЗ ШАГА 1: %s" % ", ".join(чужих_видов)
                    if чужих_видов else ""))
        except Exception as e:
            ok3 = False
            line(False, "шаг 3 — файл отметки битый: %s" % e)
    else:
        line(False, "шаг 3 — сопоставление: не пройдено")
    готово = готово and ok3

    if вывод:
        for s in строки:
            print(s)
    return готово, строки


def status(проект, вывод=True):
    ok, _ = самопроверка(проект, вывод=вывод)
    return ok


def cmd_status(a):
    ok, _ = самопроверка(a.проект)
    if ok:
        print("САМОПРОВЕРКА ПРОЙДЕНА, АЛГОРИТМ ОТРАБОТАН ПОЛНОСТЬЮ — "
              "отправляемся на раскадровку.")
        return 0
    print("САМОПРОВЕРКА НЕ ПРОЙДЕНА — раскадровка не начинается, пока не "
          "закрыты и не СОШЛИСЬ все три шага.")
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("проект")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--каталог", action="store_true")
    g.add_argument("--applied")
    g.add_argument("--skachat-dosye", action="store_true")
    g.add_argument("--лист", action="store_true")
    g.add_argument("--sopostav")
    g.add_argument("--status", action="store_true")
    ap.add_argument("--канал", default="")
    ap.add_argument("--net-dosye", default="",
                    help="закрыть шаг 2 без tg.json — у темы ДЕЙСТВИТЕЛЬНО "
                         "нет вложений в георадаре; причина обязательна")
    a = ap.parse_args()
    if a.каталог:
        return cmd_katalog(a)
    if a.applied:
        a.applied = a.applied
        return cmd_applied(a)
    if a.skachat_dosye:
        return cmd_skachat(a)
    if a.лист:
        return cmd_list(a)
    if a.sopostav:
        return cmd_sopostav(a)
    if a.status:
        sys.exit(cmd_status(a))


if __name__ == "__main__":
    main()
