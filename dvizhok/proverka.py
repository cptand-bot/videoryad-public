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
                err(rid, "в теле нет ни анкеты, ни материала конвейера", "дай тип и материал (person+file из dossier/kadry, place, verdict…) или добери кадр конвейером")
            continue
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

    # ── 2. счётная проверка вступления
    intro = [r for r in repl if float(r["start_sec"]) < gran]
    sec = sum(float(r["duration_sec"]) for r in intro)
    plans, sounds, udary, foto_poisk, bez_podpisi = 0, 0, 0, [], []
    live_first = False
    for i, r in enumerate(intro):
        rid = int(r["id"])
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
            live_first = bool(tips) and tips[0] in ("person", "persony")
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
    need_plans = 0.55 * sec
    need_udar = sec / 6.0
    need_snd = 1.5 * sec
    print("ВСТУПЛЕНИЕ: %.1f с · реплик %d · планов %d (нужно ≥ %.0f) · слов-ударов/штампов %d (нужно ≥ %.0f) · звуковых событий %d (нужно ≥ %.0f)"
          % (sec, len(intro), plans, need_plans, udary, need_udar, sounds, need_snd))
    if plans < need_plans:
        err("вступление", "мало планов: %d из %.0f" % (plans, need_plans), "добавь существительных (1–3 на реплику): каждое — свой план")
    if udary < need_udar:
        err("вступление", "мало слов-ударов: %d из %.0f" % (udary, need_udar), "udar на каждой второй реплике: slam_white/slam_red/shtamp, 1–3 слова из текста")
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
    print("ИТОГ: ошибок %d · предупреждений %d · %s" % (len(ERR), len(WARN), "РЕНДЕР РАЗРЕШЁН" if not ERR else "РЕНДЕР ЗАКРЫТ — чини анкету"))
    sys.exit(1 if ERR else 0)


if __name__ == "__main__":
    main()
