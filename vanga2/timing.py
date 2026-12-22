#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тайминг сцен фильма «Ванга 2» → timing.json.

Сцена = (id, первые слова реплики ПЛАНЕТЫ или None, вставка в секундах, хвост-пауза
после сцены или None). Вставка — паузы [ПАУЗА N с] и врезки (Ванга/свидетели/Ольга)
В НАЧАЛО сцены: диктор молчит, картинка идёт. Сцена с None — без голоса диктора
(врезка/титр), её длина = вставка.

Начало реплики берётся из golos/golos.srt (razbivka.find_start). Пока озвучки нет —
оценка по тексту golos/planeta_vse.txt: 0,064 с/знак + 0,7 с между абзацами, чтобы
считать пробные кадры до голоса.

    python3 timing.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRT = os.path.join(HERE, "golos", "golos.srt")
TXT = os.path.join(HERE, "golos", "planeta_vse.txt")

# (id, первые слова ПЛАНЕТЫ | None, вставка с, хвост с)
SCENES = [
    # ── блок 0 «ХУК» (первая минута: смена картинки каждые 1–2 с)
    ("01", "Лето семьдесят девятого года", 1.0, None),            # [тишина 1 с: 1979] карта → толпа → лицо → 6 / 60
    ("02", "Через шесть лет говорит она", 1.0, None),              # [пауза 1 с, лицо] трибуна → Брежнев/Андропов/Черненко
    ("03", "Проходит шесть лет", 1.6, None),                       # [1979 + 6 = 1985] Горбачёв
    ("04", "Второй срок она по словам гостя", 1.5, None),          # [пауза 1,5] Ванга → три штриха → лавра → поле
    ("05", "Этот срок ещё не вышел", 1.8, None),                   # [1979 + 60 = 2039] дышит
    ("06", "Почему её сроки считают до сих пор", 2.0, None),       # [пауза 2 с, тик] Ванга смеётся → ПРАГА
    ("07", None, 9.0, None),                                       # [ВАНГА Г2 30:50, оригинал 2 с + ОЛЬГА «Голос сказал мне…»]
    ("08", "В августе в Прагу вошли танки", 0.0, None),            # танки, два фото
    ("09", "А эту фразу под её именем напечатали", 1.6, None),     # [пауза 1 с + газета] строка подчёркнута
    ("10", "Восьмого декабря две тысячи двадцать четвёртого", 1.0, None),  # [пауза 1 с, Дамаск]
    ("11", "Сегодня соберём всё", 1.5, None),                      # [пауза 1,5] монтаж по слову → 2039
    ("12", None, 7.0, None),                                       # [пауза 2 с + ТИТР 5 с] — конец хука
    # ── блок 1 «ЧТО УЖЕ СЛУЧИЛОСЬ»
    ("13", "Начнём с того что уже позади", 2.5, None),             # [ТИТР 1,5 + карта точек 1 с]
    ("14", "Прага Её племянница вспоминает", 0.0, None),           # Ванга 2 с → танки
    ("15", "Никарагуа Семьдесят восьмой год", 0.0, None),          # карта → сандинисты → шкала
    ("16", "Ливан Конец восемьдесят первого", 0.0, None),          # Бейрут
    ("17", "Индия Об Индире Ганди", 0.0, None),                    # портрет, шафран
    ("18", "Тридцать первое октября восемьдесят четвёртого", 0.0, None),  # сад → чёрный
    ("19", "И самое известное", 1.0, None),                        # [пауза 1] МКС
    ("20", "Но всё это чужие страны", 1.5, 1.0),                   # [пауза 1,5] карта: Россия разгорается — конец куска 0-1
]
# первые слова реплики, с которой начинается СЛЕДУЮЩИЙ (ещё не размеченный) блок — граница последней сцены
LAST_END_PHRASE = "Гостя из Москвы звали"
# вырезанные отрезки голоса (оговорки) — секунды озвучки
CUTS = []
# паузы внутри сцены: id → [(секунда озвучки, длина)]
MID = {}


def _norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^а-яa-z0-9 ]+", " ", s)


def _estimate_starts():
    """без .srt: начало каждой реплики по тексту, 0,064 с/знак + 0,7 с между абзацами"""
    paras = [p.strip() for p in open(TXT, encoding="utf-8").read().split("\n\n") if p.strip()]
    starts, t = [], 0.3
    for p in paras:
        starts.append((p, t))
        t += len(p) * 0.064 + 0.7
    return starts, t


def main():
    import sys
    sys.path.insert(0, HERE)
    import razbivka
    use_srt = os.path.exists(SRT)
    if use_srt:
        cues = razbivka.parse_srt(SRT)
        total = cues[-1][1]
    else:
        est, total = _estimate_starts()
        print("ВНИМАНИЕ: golos.srt нет — тайминг оценочный по тексту (%.0f с голоса)" % total)
    starts = []
    after = 0.0
    for sid, phrase, ins, tail in SCENES:
        if phrase is None:
            starts.append((sid, None, ins, tail))
            continue
        if use_srt:
            t, _ = razbivka.find_start(cues, phrase, after)
            if t is None:
                t, _ = razbivka.find_start(cues, " ".join(phrase.split()[:3]), after)
            if t is None:
                raise SystemExit("не нашёл начало сцены %s: «%s»" % (sid, phrase))
        else:
            want = _norm(phrase).split()[:3]
            t = None
            for p, tp in est:
                if _norm(p).split()[:3] == want and tp >= after:
                    t = tp
                    break
            if t is None:
                raise SystemExit("в тексте нет реплики сцены %s: «%s»" % (sid, phrase))
        starts.append((sid, t, ins, tail))
        after = t + 0.5
    # конец последней размеченной сцены — начало следующего блока сценария, а не конец всего голоса
    if LAST_END_PHRASE:
        if use_srt:
            te, _ = razbivka.find_start(cues, LAST_END_PHRASE, after)
        else:
            want = _norm(LAST_END_PHRASE).split()[:3]
            te = next((tp for p, tp in est if _norm(p).split()[:3] == want and tp >= after), None)
        if te is not None:
            total = te
    # сцены без голоса получают voice_start = voice_end = конец голоса предыдущей
    out, film = [], 0.0
    for i, (sid, v0, ins, tail) in enumerate(starts):
        nxt = next((s[1] for s in starts[i + 1:] if s[1] is not None), total)
        if v0 is None:
            v0 = v1 = (out[-1]["voice_end"] if out else nxt)
        else:
            v1 = nxt
        mid = MID.get(sid, [])
        dur = ins + (v1 - v0) + sum(m for _, m in mid) + (tail or 0.0)
        out.append({"id": sid, "voice_start": round(v0, 3), "voice_end": round(v1, 3), "insert": ins, "mid": mid,
                    "tail": tail or 0.0, "dur": round(dur, 3), "film_start": round(film, 3), "film_end": round(film + dur, 3)})
        film += dur
    json.dump({"voice_end": total, "cuts": CUTS, "estimated": not use_srt, "scenes": out},
              open(os.path.join(HERE, "timing.json"), "w"), ensure_ascii=False, indent=1)
    for s in out:
        print("%-4s voice %7.2f-%7.2f  ins %4.1f  dur %6.2f  film %7.2f" % (
            s["id"], s["voice_start"], s["voice_end"], s["insert"], s["dur"], s["film_start"]))
    print("итого %.2f с" % film)


if __name__ == "__main__":
    main()
