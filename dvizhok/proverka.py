#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ГЕЙТ ДВИЖКА: проверка анкеты и счётная проверка плотности ДО рендера (и в облаке перед сборкой).

    python3 proverka.py            # проект = папка этого файла (proekt.json + anketa.json)
    python3 proverka.py --telo     # проверять и тело ролика строже (без анкеты — только предупреждения)

Печатает по-русски, по реплике: ОШИБКА (рендер не пойдёт) / ВНИМАНИЕ (пойдёт, но слабее образца) и КАК ПОЧИНИТЬ.
Код выхода 1 — есть ошибки. Обход гейта нет: чинится анкета, не код (его слово 15.12.2026).

Пороги вступления — из ПЕРВАЯ-МИНУТА-РАЗБОР-ОБРАЗЦА.md §10.5:
  планов ≥ 0,55 × секунд · слов-ударов/штампов ≥ 1 на 6 с · звуковых событий ≥ 1,5/с · фото с поиска во весь кадр = 0 ·
  у каждого видео/фото подпись · первая реплика — живой человек · последняя — петля (шкала/вопрос) · типы только из меню.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))

TIPY = {"person", "persony", "place", "doc", "media", "number", "time", "question", "spisok", "verdict", "object"}
UDAR_VID = {"slam_white", "slam_red", "shtamp", "plate"}
ERR, WARN = [], []

# ПРИОРИТЕТНЫЙ СПИСОК КАРТОЧЕК ДЛЯ ПЕРВЫХ 30-40с (17.12.2026, его слово,
# см. ДВИЖОК-ИНСТРУКЦИЯ.md §14). Его прямое слово: это не обязаловка на
# каждую реплику, но и не «пропустили и пошли дальше» — должна быть хотя бы
# ПОПЫТКА, когда реплик достаточно, чтобы было из чего выбирать. Имена
# видов — внутренние (не P/D/N/A коды), сверены с card_put.py VIEWS и
# каталогом effects-library 17.12.2026; "shard" — отдельная подстрока для
# P6/P7 (эффекты из kino-verica/shard.py, не door card:<вид>).
PRIORITET_VIDY = {
    "karta_region_krupno", "zona_svechenie", "map_dist",
    "shtamp_kaskad", "dossier", "split", "tv_v_komnate", "stena_ulik",
    "film_frame", "reshetka_schetchik", "perematka", "kollazh", "oskolki",
    "pritsel", "search_ruler", "silhouette", "portret_quote", "piramida",
    "video_card", "dossier_empty", "coin_layer", "chain_cards", "card_in",
    "city_polaroid", "badge", "pustaya_shkala", "nochnoy_dom",
    "shkala_vremeni", "dok_title", "tezisy_kartinka", "dok_word",
    "dok_wall", "dok_mosaic",
}
PRIORITET_PODSTROKI = ("shard",)


def _slova_podskazka(S, r):
    """слова ЭТОЙ реплики → секунда по voice.srt, и готовый набор под лимит ≤4с — считается на
    месте, без рендера (19.12.2026, его слово: вместо перебора слов кругами проб в облако —
    посчитать текст заранее, бесплатно и мгновенно). Заменяет ручной перебор кандидатов тем же
    S.slovo_t, которым рендерит сам движок — не гадание, а точный ответ с первого раза."""
    dur = float(r["duration_sec"])
    seen, cand = set(), []
    for w in re.findall(r"[А-Яа-яЁё]{4,}", r.get("text", "")):
        wl = w.lower()
        if wl in seen:
            continue
        seen.add(wl)
        t = S.slovo_t(r, w)
        if t is not None:
            cand.append((round(t, 1), w))
    if not cand:
        return "  слова этой реплики не нашлись в voice.srt ни одно — проверь, тот ли voice.srt/golos лежит в dvizhok/"
    cand.sort()
    lines = ["  слова этой реплики по месту в voice.srt (секунда внутри реплики):"]
    lines += ["    %.1fс — %s" % (t, w) for t, w in cand]
    pick, last = [], 0.0
    for t, w in cand:
        if 1.0 <= t - last <= 4.0:
            pick.append((t, w))
            last = t
    if dur - last > 4.0:
        lines.append("  ВНИМАНИЕ: даже лучший набор оставляет хвост %.1fс без слова-привязки — "
                      "нужно слово ближе к концу реплики, которого нет в списке выше" % (dur - last))
    if pick:
        # НЕ ПУТАТЬ С ПОРЯДКОМ В АНКЕТЕ (19.12.2026, его слово — поймано независимо usuario-ae и
        # usuario-ac на прошлой версии подсказки): plany_repliki() ставит t0=0.0 ПЕРВОМУ по счёту
        # sushchestvitelnoe ПРИНУДИТЕЛЬНО, вне зависимости от времени его слова (`if i>0: t0=slovo_t`).
        # Список ниже — это слова для 2-го и далее sushchestvitelnoe анкеты, в указанном порядке.
        # 1-м sushchestvitelnoe может быть ЛЮБОЕ ДРУГОЕ существительное этой реплики (хоть из текста,
        # хоть материал/карточка) — его реальное время роли не играет, рендер всё равно обнулит его.
        lines.append("  1-е sushchestvitelnoe анкеты — любое ДРУГОЕ существительное этой реплики (его время "
                      "не важно: plany_repliki всегда ставит ему t0=0.0 принудительно). Начиная со 2-го — "
                      "строго в этом порядке и с этими словами (под лимит ≤4с): " +
                      ", ".join("%s(%.1fс)" % (w, t) for t, w in pick))
    else:
        lines.append("  готового набора под лимит ≤4с нет — слов с нужным разбросом по времени в этой реплике не нашлось")
    return "\n".join(lines)


def err(r, msg, fix):
    ERR.append("ОШИБКА · реплика %s: %s\n      → %s" % (r, msg, fix))


def warn(r, msg, fix):
    WARN.append("ВНИМАНИЕ · реплика %s: %s\n      → %s" % (r, msg, fix))


def main():
    telo = "--telo" in sys.argv
    import scenes as S
    import core as C
    import karta as K
    proekt = S.PROEKT
    gran = S.GRANICA
    repl = proekt["repliki"]
    anketa = S.ANKETA
    srt_words = " ".join(t for _, _, t in C._load_timing()[1]).lower() if C._load_timing()[1] else ""

    # ── 1. анкета: типы и обязательные поля
    for r in repl:
        rid = int(r["id"])
        a = anketa.get(rid)
        intro = float(r["start_sec"]) < gran
        if not a or not a.get("sushchestvitelnye"):
            if intro:
                err(rid, "вступление без анкеты («%s…»)" % r.get("text", "")[:40],
                    "заполни sushchestvitelnye: 1–3 существительных с типом из меню (person/place/doc/media/number/time/question/spisok/verdict/object)")
            elif not S.est(r.get("file")):
                # МИНА 17.12.2026 (usuario-47): этот ОДИН незащищённый ОШИБКА
                # ошибочно требовал материал ТЕЛА даже при проверке/рендере
                # ТОЛЬКО вступления — §7-9 задуман так, что тело и вступление
                # идут параллельно (фетч тела может идти ещё долго), а гейт
                # держал ровно это распараллеливание за горло. Остальные
                # проверки тела (ниже, "тело: мягкие проверки") уже были
                # верно спрятаны за --telo — эта строка выбивалась одна.
                msg = ("в теле нет ни анкеты, ни материала конвейера",
                       "дай тип и материал (person+file из dossier/kadry, place, verdict…) или добери кадр конвейером")
                if telo:
                    err(rid, *msg)
                else:
                    warn(rid, *msg)
            continue
        # ── ПЛОТНОСТЬ ВНУТРИ ОДНОЙ РЕПЛИКИ (17.12.2026, его прямое слово,
        # зло: «8 секунд одна карточка держаться не должна, 2-3 секунды
        # максимум, потом переход» — живой случай: по одному
        # sushchestvitelnoe на 9-10-секундную реплику давало статичный кадр
        # с переменным планом (зумы/панорама ОДНОЙ картинки), которые
        # глобальный счётчик «планов» засчитывал как разные планы, хотя
        # содержание не менялось — «это даже хуже дашборда тела»).
        # Считаем нужное число РАЗНЫХ sushchestvitelnye от длительности
        # ЭТОЙ реплики, не от суммы по всему вступлению: держать один план
        # дольше ~3.5с внутри вступления запрещено, повторный глобальный
        # счётчик (§ниже) это не ловил, если одна реплика длинная, а
        # другие короткие.
        if intro:
            need_sush = min(3, max(2, round(float(r["duration_sec"]) / 3.5)))
            have = len(a["sushchestvitelnye"])
            if have < need_sush:
                err(rid, "мало планов внутри реплики: %d из %d (длина %.1fс, план не дольше ~3.5с)"
                    % (have, need_sush, float(r["duration_sec"])),
                    "добавь ещё sushchestvitelnye (другой тип/слово из ЭТОЙ же реплики) — держать один кадр дольше 3.5с во вступлении нельзя")
            # ── ФАКТИЧЕСКАЯ ПЛОТНОСТЬ, НЕ ДЕКЛАРИРОВАННАЯ (18.12.2026, живой
            # случай pyat/5min-3: анкета реплики 1 честно перечисляла 3
            # sushchestvitelnye — проверка выше была зелёной — а слово-привязка
            # «России» молча не находилось (устаревший voice.srt этой трубы от
            # прошлой темы) и план фактически держал ОДНУ карточку статично 7 с.
            # Считаем по-настоящему: тем же plany_repliki, которым рендерит
            # сам движок (scenes.build), а не по числу записей в анкете.
            try:
                plan = S.plany_repliki(r)
                t0s = [p[0] for p in plan] + [float(r["duration_sec"])]
                gap = max(b - a_ for a_, b in zip(t0s, t0s[1:])) if len(t0s) > 1 else float(r["duration_sec"])
                if gap > 4.0:
                    err(rid, "фактический план держит один кадр %.1fс подряд (не по декларации — по месту слов-привязок в voice.srt)"
                        % gap,
                        "слово-привязка одного из sushchestvitelnye не найдено ВНУТРИ этой реплики (чужой/устаревший voice.srt "
                        "или опечатка слова) — план уехал/слился; проверь slovo ТОЧНО по voice.srt и что voice.srt/golos "
                        "действительно от ЭТОЙ темы, не чужой из общей папки dvizhok/\n" + _slova_podskazka(S, r))
            except Exception as e:
                warn(rid, "не удалось промерить фактическую плотность (%s)" % e, "сообщи координатору — возможно, сломан материал/анкета реплики")
        for s in a["sushchestvitelnye"]:
            tip = s.get("tip")
            if tip not in TIPY:
                err(rid, "неизвестный тип «%s»" % tip, "типы только: " + ", ".join(sorted(TIPY)))
                continue
            if tip == "person" and not (s.get("kto") or s.get("file")):
                err(rid, "person без kto", "kto: «Имя Фамилия» (как в тексте) и, если есть, file из dossier/ или kadry/")
            if tip == "person" and s.get("kto") and not s.get("file"):
                d_, v = S.persona_file(s["kto"])
                if not v:
                    err(rid, "персона «%s» не найдена в archiv/foto/persony и file не задан" % s["kto"],
                        "укажи file (видео/фото этого человека из dossier/ или kadry/) или замени тип на verdict/place")
            if tip == "persony":
                found = [k for k in s.get("kto", []) if S.persona_file(k)[1] and S.persona_file(k)[1].get("foto")]
                if len(found) < 2:
                    err(rid, "persony: найдено фото только у %d из %s" % (len(found), s.get("kto")), "нужны ≥2 фамилии из archiv/foto/persony (или добавь папки в базу)")
            if tip == "place":
                strany = s.get("strany") or ([s["strana"]] if s.get("strana") else [])
                goroda = s.get("goroda") or ([s["gorod"]] if s.get("gorod") else [])
                if not strany and not goroda:
                    err(rid, "place без strany/goroda", "strany: [«Украина», …] и/или goroda: [«Киев», …]")
                for st in strany:
                    if st not in S.STRANA_EN and st not in S.STRANA_EN.values():
                        err(rid, "страна «%s» не в словаре" % st, "русские названия из STRANA_EN в scenes.py (Россия, Украина, США, Китай, Германия…)")
                for g in goroda:
                    if g not in K.CITIES:
                        warn(rid, "город «%s» без координат — точки не будет" % g, "возьми город из списка K.CITIES в scenes.py или убери")
            if tip == "doc" and not (s.get("nazvanie") and s.get("stroki")):
                err(rid, "doc без nazvanie/stroki", "nazvanie: «МИРНОЕ СОГЛАШЕНИЕ», stroki: [«США», «Россия», «Украина»], pustaya: «Украина» (строка с курсором)")
            if tip == "media" and not S.est(s.get("file") or r.get("file")):
                err(rid, "media: файла публикации нет", "file: dossier/<скрин издания>.jpg (должен существовать в archiv/)")
            if tip == "number" and not s.get("tekst"):
                err(rid, "number без tekst", "tekst: «23 ТРЛН $», pod: «экономика Запада», slovo: слово диктора, на котором показать")
            if tip == "time" and s.get("vid", "sekundomer") not in ("sekundomer", "flip", "shkala"):
                err(rid, "time: vid «%s»" % s.get("vid"), "vid: sekundomer | flip (values[]) | shkala (marks[], plate, pod)")
            if tip == "spisok" and not s.get("punkty"):
                err(rid, "spisok без punkty", "punkty: [«ПУНКТ», …] 2–5 коротких строк из текста реплики")
            if tip == "verdict" and not s.get("tekst"):
                err(rid, "verdict без tekst", "tekst: 1–3 слова вердикта из реплики («ОТСТРАНЁН»)")
            if tip == "object" and not (S.est(s.get("file") or r.get("file")) or s.get("chto")):
                err(rid, "object без file/chto", "file: кадр объекта из kadry/ или dossier/, chto: «здание суда», gde: «Киев»")
            # 27.12 ЕГО ПРАВИЛО (вечер): «на первой реплике и вообще с самого начала должно быть фото или
            # видеоматериалы, а не надписи». В реплике 1 карточки (kartochki/*) и голые текстовые планы — ошибка.
            if str(rid) == "1":
                _f1 = str(s.get("file") or "")
                # Exemption for case when no dossier material (net_personazha_pervym flag)
                if a.get("net_personazha_pervym") and tip in ("place", "object", "doc", "media"):
                    pass  # Allow these types in first replica when no person material
                elif _f1.startswith("kartochki/"):
                    err(rid, "реплика 1: план-карточка «%s» — в начале ролика только фото/видео (его слово 27.12)" % _f1,
                        "замени на kadry/* или dossier/* или foto/persony/*; карточки — со второй реплики")
                elif tip in ("spisok", "verdict", "doc", "question", "time", "number") and not _f1:
                    err(rid, "реплика 1: голый текстовый план «%s» — в начале ролика только фото/видео (его слово 27.12)" % tip,
                        "дай плану file с фото/видео или перенеси этот тип в реплику 2+")
            for key in ("file",):
                if s.get(key) and not S.est(s[key]):
                    err(rid, "файл «%s» не найден в archiv/" % s[key], "путь относительно archiv/: kadry/r_012.jpg, dossier/x.mp4, foto/persony/ПУТИН/…")
            sl = s.get("slovo")
            if sl and srt_words and sl.lower().split()[0] not in srt_words:
                warn(rid, "слово-привязка «%s» не найдено в субтитрах — план встанет по доле реплики" % sl, "возьми слово ТОЧНО как в тексте реплики")
        u = a.get("udar")
        if u:
            if u.get("vid", "slam_white") not in UDAR_VID:
                err(rid, "udar.vid «%s»" % u.get("vid"), "vid: slam_white | slam_red | shtamp | plate")
            if not u.get("tekst"):
                err(rid, "udar без tekst", "tekst: 1–3 слова («ПОДПИСЬ НЕДЕЙСТВИТЕЛЬНА»)")
            elif len(u["tekst"].split()) > 4:
                warn(rid, "слово-удар длинное («%s»)" % u["tekst"], "1–3 слова: удар, а не фраза")
            if u.get("vid") == "shtamp" and not any(s.get("tip") in ("doc", "media") for s in a["sushchestvitelnye"]):
                err(rid, "штамп без документа/публикации в той же реплике", "добавь тип doc или media, либо смени vid на slam_red")
            # ── 26.12.2026, его слово по «Сибиге» 0:20–0:23 («надписи перекрывают надписи, каша»): УДАР НЕ ПОВЕРХ ТЕКСТА
            if u.get("tekst"):
                _ut = " ".join(str(u["tekst"]).split()).upper()
                _sl = list(a["sushchestvitelnye"])
                for s in _sl:
                    for key in ("tekst", "title", "nazvanie"):
                        if s.get(key) and " ".join(str(s[key]).split()).upper() == _ut:
                            err(rid, "удар «%s» повторяет текст плана %s той же реплики — два слоя одним словом в одном месте («Сибига» 0:20)" % (u["tekst"], s.get("tip")),
                                "смени текст удара на другое слово из реплики или убери удар/план с этим текстом")
                _txt = (r.get("text") or "").lower()
                def _pos(w):
                    if not w: return None
                    i = _txt.find(str(w).lower().split()[0]); return i if i >= 0 else None
                _up = _pos(u.get("slovo")); _akt = None
                for s in _sl:
                    _p = _pos(s.get("slovo"))
                    if _p is not None and (_up is None or _p <= _up): _akt = s
                if _akt is None and _sl: _akt = _sl[-1]
                _tt = (_akt or {}).get("tip"); _tf = str((_akt or {}).get("file") or "")
                try:
                    _ix = json.load(open(os.path.join(HERE, "archiv", "kartochki", "index.json"), encoding="utf-8"))
                except Exception:
                    _ix = {}
                _is_text = _tt in ("verdict", "spisok", "question", "doc", "number", "time", "media") or (_tt == "object" and _tf.startswith("kartochki/"))
                if _is_text:
                    err(rid, "удар «%s» ляжет поверх текстового плана (%s%s) — надпись на надпись («Сибига» 0:22)" % (u["tekst"], _tt, (" " + os.path.basename(_tf)) if _tf else ""),
                        "slovo удара — на слове живого кадра/карты/персон этой реплики (person/persony/place/object из kadry|dossier), или убери удар")
            # ── 26.12.2026, «Сибига» 0:16–0:18: бегущие подписи карточек уходят за край — такие карточки объектами во вступление не брать
            try:
                _ix2 = json.load(open(os.path.join(HERE, "archiv", "kartochki", "index.json"), encoding="utf-8"))
            except Exception:
                _ix2 = {}
            for s in a["sushchestvitelnye"]:
                _f = str(s.get("file") or "")
                if s.get("tip") == "object" and _f.startswith("kartochki/") and _ix2.get(os.path.basename(_f), "") in ("kto_est_kto", "tv_v_komnate", "lenta_foto"):
                    err(rid, "object «%s» — карточка %s с бегущей подписью: во вступлении текст уходит за край кадра" % (os.path.basename(_f), _ix2.get(os.path.basename(_f))),
                        "возьми другую карточку из archiv/kartochki (index.json) или живой кадр kadry/dossier")

    # ── 1.5. ОДИН ФАЙЛ — ОДИН РАЗ НА РОЛИК (16.12.2026, его прямое слово
    # «у нас есть правило не более одного кадра/видео на видеоряд, значит оно
    # должно применяться и здесь»). Живой случай: реплики 1 и 4 одной и той
    # же анкеты сослались на один и тот же archiv/kadry/r_001.jpg — то же
    # фото Путина дважды в первой минуте, и ни одна проверка выше этого не
    # ловила (она смотрит ОДНУ реплику за раз, а не анкету целиком). В
    # основном конвейере это держат autodedup.py/povtor_kadrov.py — у
    # движка своего эквивалента не было вовсе.
    _файл_у_реплики = {}
    for r in repl:
        rid = int(r["id"])
        a = anketa.get(rid)
        if not a:
            continue
        # ПРОВЕРЕНО 16.12 (usuario-a2, по коду рендера scenes.py
        # plan_po_tipu/plan_po_materialu): `material` НИКОГДА не читается
        # рендером — мёртвое поле, добавлять его сюда было ошибкой (давало
        # ложные срабатывания). Сравниваем только то, что реально рендерится
        # — `sushchestvitelnye[].file`.
        for s in a.get("sushchestvitelnye") or []:
            f = s.get("file")
            if f:
                _файл_у_реплики.setdefault(f, []).append(rid)
    for f, rids in _файл_у_реплики.items():
        if len(rids) > 1:
            err(", ".join(str(x) for x in rids),
                "один и тот же файл «%s» стоит на нескольких репликах разом" % f,
                "оставь файл ТОЛЬКО на одной реплике, остальным дай другой кадр того же человека "
                "(archiv/foto/persony/<Фамилия>/ или archiv/dossier/) либо смени тип на verdict/place")

    # ── 1.5-тер. ОДИН ВИД КАРТОЧКИ — ОДИН РАЗ НА ВСТУПЛЕНИЕ (17.12.2026,
    # его прямое слово, зло, по живому браку usuario-d8: «verdict» стоял на
    # КАЖДОЙ реплике вступления (8 раз на 5 реплик) — сам движок менял
    # только текст на одном и том же плоском шаблоне и засчитывал смену
    # слов за динамику. «Если карточка взята один раз — она больше не
    # применяется в эти 30 секунд». Касается ПЛОСКИХ видов без своего
    # материала (меняется только текст, картинка всегда одна и та же):
    # verdict/spisok/question/number/time. person/place/doc/media/object НЕ
    # в списке — они якорятся на РЕАЛЬНОМ материале (другое фото/документ/
    # публикация/страна), поэтому повтор ТИПА с другим содержимым — это не
    # повтор карточки, а другой человек/документ/место. §16 (object+
    # throwaway scenes.json+card_put.py) — штатный выход, когда плоский тип
    # кончился, а реплик во вступлении ещё много.
    _ПЛОСКИЕ_ВИДЫ = {"verdict", "spisok", "question", "number", "time"}
    _тип_у_реплики = {}
    for r in repl:
        rid = int(r["id"])
        if not (float(r["start_sec"]) < gran):
            continue
        a = anketa.get(rid)
        if not a:
            continue
        for s in a.get("sushchestvitelnye") or []:
            tip = s.get("tip")
            if tip in _ПЛОСКИЕ_ВИДЫ:
                _тип_у_реплики.setdefault(tip, []).append(rid)
    for tip, rids in _тип_у_реплики.items():
        if len(rids) > 1:
            err(", ".join(str(x) for x in rids),
                "один и тот же вид карточки «%s» использован %d раз(а) во вступлении" % (tip, len(rids)),
                "вид «%s» — один раз на вступление, не больше: на остальных репликах возьми другой "
                "плоский вид (из оставшихся %s) или приём §16 (object+card_put.py по общему "
                "каталогу 119 видов) — смена ТЕКСТА на том же шаблоне не считается другим планом"
                % (tip, sorted(_ПЛОСКИЕ_ВИДЫ - {tip})))

    # ── 1.5-кватер. ГОЛЫЙ ТЕКСТ БЕЗ МАТЕРИАЛА — ТОЖЕ ОДИН РАЗ, НЕ БОЛЬШЕ
    # (19.12.2026, его прямое слово, зло, со скриншотом: «одна карточка — не
    # более одного раза, касается и вступления тоже»). Прошлая проверка выше
    # ловит повтор ПЛОСКИХ видов, но person/place/doc/media/object БЕЗ
    # настоящего file (`plan_po_tipu` падает на голый `plan_slovo`) не ловила
    # вообще — визуально это ровно та же «одна и та же карточка», просто с
    # другим типом в анкете. Живой случай: несколько `object` без фото/карты
    # подряд — голый текст на тёмном фоне, один и тот же приём многократно.
    # persony и place сюда НЕ входят (22.12.2026, его добро, мина mv-2312-1): у них файла не бывает по устройству —
    # persony берёт портреты из archiv/foto/persony по фамилиям (своя проверка «≥2 фото» выше), place рисует карту.
    _МАТЕРИАЛЬНЫЕ_ВИДЫ = {"person", "doc", "media", "object"}
    _голый_текст = []
    for r in repl:
        rid = int(r["id"])
        if not (float(r["start_sec"]) < gran):
            continue
        a = anketa.get(rid)
        if not a:
            continue
        for s in a.get("sushchestvitelnye") or []:
            if s.get("tip") in _МАТЕРИАЛЬНЫЕ_ВИДЫ and not S.est(s.get("file")):
                _голый_текст.append(rid)
    if len(_голый_текст) > 1:
        err(", ".join(str(x) for x in _голый_текст),
            "голый текстовый план (без фото/карты/материала) использован %d раз(а) во вступлении" % len(_голый_текст),
            "не более ОДНОГО голого текстового плана на всё вступление (его слово 19.12) — дай "
            "настоящий file (фото/видео) остальным, или приём §16 (object+card_put.py, общий "
            "каталог 119 видов) вместо голого текста")

    # ── 1.5-бис. ОДНО И ТО ЖЕ СОДЕРЖИМОЕ ПОД РАЗНЫМИ ИМЕНАМИ (16.12.2026,
    # живой случай usuario-8a: фетч вернул одну и ту же картинку несколько
    # раз под разными именами r_NNN.jpg — проверка 1.5 выше сравнивает ИМЕНА
    # и такое не ловит вовсе. Сверяем по md5 содержимого файла.
    import hashlib as _hl
    _md5_у_файла = {}
    for f, rids in _файл_у_реплики.items():
        _путь = S.apath(f)
        try:
            _md5 = _hl.md5(open(_путь, "rb").read()).hexdigest()
        except OSError:
            continue
        _md5_у_файла.setdefault(_md5, []).append((f, rids))
    for _md5, _группа in _md5_у_файла.items():
        if len(_группа) > 1:
            _все_rids = sorted({r for _, rids in _группа for r in rids}, key=int) \
                if all(isinstance(r, str) and r.isdigit() for _, rids in _группа for r in rids) \
                else [r for _, rids in _группа for r in rids]
            err(", ".join(str(x) for x in _все_rids),
                "РАЗНЫЕ файлы (%s) — ОДНО И ТО ЖЕ содержимое (байт-в-байт, md5 %s)"
                % (", ".join(f for f, _ in _группа), _md5[:8]),
                "фетч вернул одну картинку несколько раз под разными именами — "
                "оставь её только на одной реплике, остальным закажи другой кадр заново")

    # ── 2. счётная проверка вступления
    intro = [r for r in repl if float(r["start_sec"]) < gran]
    sec = sum(float(r["duration_sec"]) for r in intro)
    plans, sounds, udary, foto_poisk, bez_podpisi = 0, 0, 0, [], []
    live_first = False
    prioritet_hits = 0
    for i, r in enumerate(intro):
        rid = int(r["id"])
        _sq = ((r.get("source") or "") + " " + (r.get("source_query") or "")).lower()
        if any(v in _sq for v in PRIORITET_VIDY) or any(p in _sq for p in PRIORITET_PODSTROKI):
            prioritet_hits += 1
        else:
            # карточка §14, поставленная ФАЙЛОМ плана из archiv/kartochki (22.12.2026, его добро, мина ds-2312-1/-2):
            # вид файла — из archiv/kartochki/index.json, который пишет конвейер при заготовке (tema.sh minuta podgotovka)
            try:
                _idx = json.load(open(os.path.join(HERE, "archiv", "kartochki", "index.json"), encoding="utf-8"))
            except Exception:
                _idx = {}
            _a = anketa.get(rid) or {}
            _files = [_a.get("material") or ""] + [(s.get("file") or "") for s in (_a.get("sushchestvitelnye") or [])]
            if any(_idx.get(os.path.basename(f), "") in PRIORITET_VIDY for f in _files if f.startswith("kartochki/")):
                prioritet_hits += 1
        pl = S.plany_repliki(r)
        plans += len(pl)
        for _, _, snd in pl:
            sounds += len(snd)
        sounds += len(S.sloi_repliki(r))
        a = anketa.get(rid) or {}
        if (a.get("udar") or {}).get("tekst"):
            udary += 1
        for s in a.get("sushchestvitelnye", []):
            if s.get("tip") == "verdict":
                udary += 1
            if s.get("tip") == "doc" and s.get("shtamp"):
                udary += 1
        tips = [s.get("tip") for s in a.get("sushchestvitelnye", [])]
        if i == 0:
            live_first = bool(tips) and (tips[0] in ("person", "persony") or (a.get("net_personazha_pervym") and tips[0] in ("place", "object", "doc", "media")))
        if not tips:
            f = r.get("file") or ""
            if f.lower().endswith((".jpg", ".jpeg", ".png")) and not (r.get("source") or "").startswith("card:"):
                foto_poisk.append(rid)
        for s in a.get("sushchestvitelnye", []):
            if s.get("tip") in ("person", "object") and s.get("file") and not (s.get("kto") or s.get("chto")):
                bez_podpisi.append(rid)
    last = anketa.get(int(intro[-1]["id"])) if intro else None
    last_tips = [s.get("tip") for s in (last or {}).get("sushchestvitelnye", [])]
    last_ok = bool(last_tips) and (last_tips[-1] == "question" or (last_tips[-1] == "time" and
                                                                  (last or {}).get("sushchestvitelnye", [])[-1].get("vid") == "shkala"))
    # ПОТОЛОК ПО ЧИСЛУ РЕПЛИК (17.12.2026, живой случай: текст без коротких
    # фраз, реплики по 9-10с — в окне 30-40с их физически 4, а не ~15, как
    # в образце с короткими репликами). Формула от секунд калибрована под
    # короткие реплики образца и может потребовать больше планов/ударов,
    # чем физически влезает при ≤3 существительных и 1 ударе на реплику
    # (§2) — порог не может быть выше этого физического потолка.
    need_plans = min(0.55 * sec, 3.0 * len(intro))
    need_udar = min(sec / 6.0, 1.0 * len(intro))
    need_snd = 1.5 * sec
    print("ВСТУПЛЕНИЕ: %.1f с · реплик %d · планов %d (нужно ≥ %.0f) · слов-ударов/штампов %d (нужно ≥ %.0f) · звуковых событий %d (нужно ≥ %.0f) · карточек §14 %d"
          % (sec, len(intro), plans, need_plans, udary, need_udar, sounds, need_snd, prioritet_hits))
    if plans < need_plans:
        err("вступление", "мало планов: %d из %.0f" % (plans, need_plans), "добавь существительных (1–3 на реплику): каждое — свой план")
    if udary < need_udar:
        err("вступление", "мало слов-ударов: %d из %.0f" % (udary, need_udar), "udar на каждой второй реплике: slam_white/slam_red/shtamp, 1–3 слова из текста")
    # ПРИОРИТЕТНЫЙ СПИСОК §14 — НЕ ОБЯЗАЛОВКА, НО И НЕ «ПРОПУСТИЛИ И ПОШЛИ
    # ДАЛЬШЕ» (17.12.2026, его прямое слово). Порог ≥1 при ≥2 репликах —
    # минимум, не цель; таблица §2 по смыслу текста решает первой, список
    # лишь предпочитается среди подходящих вариантов.
    if len(intro) >= 2 and prioritet_hits == 0:
        err("вступление", "ни одной карточки из приоритетного списка §14 (0 из %d реплик)" % len(intro),
            "перед тем как ставить обычный план/фото, проверь, не подходит ли один из видов §14 "
            "ДВИЖОК-ИНСТРУКЦИЯ.md к ЭТОЙ реплике по смыслу (card:<вид> в source_query конвейерной сцены "
            "или замена file на рендер card_put.py) — хотя бы на одной реплике из нескольких")
    if sounds < need_snd:
        warn("вступление", "звуковых событий %d из %.0f" % (sounds, need_snd), "больше планов с сериями: place (клики), doc (царапанье), spisok (печать), persony (хлопки)")
    if foto_poisk:
        err("вступление", "фото с поиска во весь кадр в репликах %s" % foto_poisk, "во вступлении фото запрещено (его слово 15.12): дай тип (person с видео, place, doc, verdict…)")
    if bez_podpisi:
        err("вступление", "живой кадр без подписи в репликах %s" % bez_podpisi, "kto/chto обязательны: подпись «кто · что · источник»")
    if not live_first:
        err("вступление", "первая реплика не начинается с живого человека", "реплика 1: tip person (kto + file видео) или persony")
    if not last_ok:
        err("вступление", "последняя реплика без открытой петли", "последняя реплика: time vid=shkala (marks [«СЕЙЧАС», …, «?»]) или question (досье/стена с «?»)")

    # ── 3. тело: мягкие проверки
    body = [r for r in repl if float(r["start_sec"]) >= gran]
    dlinnye = [int(r["id"]) for r in body if not anketa.get(int(r["id"]), {}).get("sushchestvitelnye")
               and float(r["duration_sec"]) > 9.0 and (r.get("source") or "").startswith("card:")]
    if dlinnye:
        warn("тело", "карточки конвейера длиннее 9 с без анкеты: %s" % dlinnye[:15] + ("…" if len(dlinnye) > 15 else ""),
             "по образцу план живёт 2–5 с: дай этим репликам 2 существительных (person/place/number…) — карточка станет одним из планов")
    if telo:
        for r in body:
            if not anketa.get(int(r["id"]), {}).get("sushchestvitelnye") and not S.est(r.get("file")):
                err(int(r["id"]), "в теле нет материала", "анкета или кадр")

    # ── 4. реальные кадры: баны md5/phash, вердикт осмотра (дети/площадки, клейма, чужие плашки) — material.py
    try:
        import material
        m_err, m_note = material.check()
        for e in m_err:
            ERR.append("ОШИБКА · материал: " + e)
        for n_ in m_note:
            WARN.append("ВНИМАНИЕ · материал: " + n_)
    except Exception as ex:  # noqa: BLE001
        ERR.append("ОШИБКА · материал: проверка не запустилась (%s)" % ex)
    for w in WARN:
        print(w)
    for e in ERR:
        print(e)
    # ── 26.12.2026, его слово 15:40 и 20:00 («первая карточка вступления всегда одинаковая — persony»): первый план канала — не чаще раза на 3 ролика
    try:
        _jp = os.path.expanduser("~/.cache/konveyer/vstup_pervyy.json")
        _kanal = os.environ.get("KONVEYER_KANAL") or str(proekt.get("channel") or "?")
        _slug = str(proekt.get("name") or os.path.basename(os.path.dirname(HERE)))
        try: _jr = json.load(open(_jp, encoding="utf-8"))
        except Exception: _jr = {}
        _lst = [x for x in _jr.get(_kanal, []) if x.get("slug") != _slug]
        _first = None
        for r in sorted(repl, key=lambda x: float(x.get("start_sec", 0))):
            if float(r["start_sec"]) < gran and anketa.get(int(r["id"])) and anketa[int(r["id"])].get("sushchestvitelnye"):
                _first = anketa[int(r["id"])]["sushchestvitelnye"][0].get("tip"); break
        _prev = [x.get("tip") for x in _lst[-2:]]
        if _first == "persony" and "persony" in _prev:
            err("вступление", "первый план — persony (портреты + силуэт «?»), как и в предыдущих роликах канала %s — шаблон, его запрет 26.12" % _prev,
                "первым планом — place (карта), object (карточка из archiv/kartochki или кадр досье), doc/media, живое видео; persony — не первым")
        if not ERR:
            _lst.append({"slug": _slug, "tip": _first, "t": __import__("time").strftime("%Y-%m-%d %H:%M")})
            _jr[_kanal] = _lst[-12:]
            os.makedirs(os.path.dirname(_jp), exist_ok=True); json.dump(_jr, open(_jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as _e:
        warn("вступление", "журнал первого плана не отработал: %s" % _e, "")
    print("ИТОГ: ошибок %d · предупреждений %d · %s" % (len(ERR), len(WARN), "РЕНДЕР РАЗРЕШЁН" if not ERR else "РЕНДЕР ЗАКРЫТ — чини анкету"))
    sys.exit(1 if ERR else 0)


if __name__ == "__main__":
    main()
