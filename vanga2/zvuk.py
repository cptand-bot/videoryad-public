#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Звуковой слой фильма «Ванга 2»: одна тема с вариациями по актам и звук на движении
графики. Кладётся ПОВЕРХ собранного файла (видео копируется, пересводится
только звук).

    python3 zvuk.py <film.mp4> <out.mp4>

Музыка — ЕГО четыре трека из D:\\YouTube\\МЕДИОТЕКА (zvuk/music/*.mp3), ~20% громкости
(−14 дБ), раскладка по актам в AKTY. Звуки — банк ~/.claude/audio-gen/sfx, −20 дБ.
Отрезок фильма: KINO_SCENES="01,02,03,04" (как у sborka.py).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core as C  # noqa: E402

FF = C.ffmpeg()
MUS = os.path.join(HERE, "zvuk", "music")
SFX = os.path.join(HERE, "zvuk", "sfx")

# «Верица»: один трек на хук — «Missing Persons» (Jeremy Blake, его медиатека), тихо
AKTY = [("01", "incoming"), ("07", "tishina"), ("08", "missing"), ("11", "topass"), ("12", "final"),
        ("13", "incoming"), ("14", "missing"), ("19", "tishina"), ("20", "topass")]
MUSIC_DB = -22.0
MEAN = {"missing": -12.4, "final": -12.9, "topass": -13.9, "incoming": -17.2}
SFX_DB = -20.0

# события звука: сцена → [(секунда сцены ИЛИ первые слова диктора, звук)] — слова ищутся в golos.srt (C.cue)
EVENTS = {
    "01": [(0.15, "rise"), (0.95, "thud"), ("Болгария", "swoosh"), ("Город Петрич", "pop"), ("Слепая женщина", "shutter"),
           ("Шесть лет", "impact"), ("И шестьдесят", "impact")],
    "02": [(0.1, "click"), ("Старые вожди", "swoosh"), ("уйдут", "thud"), ("Придут новые", "thud")],
    "03": [(0.1, "typewriter"), (0.6, "typewriter"), (1.1, "typewriter"), (1.5, "impact"), ("Март восемьдесят", "shutter"), ("В Кремль входит", "swoosh")],
    "04": [(0.3, "tick"), ("Второй срок", "click"), ("повторила трижды", "click"), ("Через шестьдесят", "swoosh"), ("вернётся старая", "swoosh")],
    "05": [(0.1, "typewriter"), (0.6, "typewriter"), (1.2, "typewriter"), (1.6, "impact"), (2.0, "rise")],
    "06": [(0.0, "clock"), (1.0, "tick"), ("Почему её сроки", "click"), ("В начале шестьдесят", "shutter"), ("Прага", "impact")],
    "07": [(0.2, "rise"), (2.2, "typewriter")],
    "08": [(0.05, "impact"), (1.6, "shutter")],
    "09": [(0.3, "swoosh"), (1.0, "thud"), ("А эту фразу", "click"), ("напечатали", "scribble"), ("Ещё Сирия", "impact")],
    "10": [(0.1, "glitch"), ("Восьмого декабря", "shutter"), ("Дамаск пал", "impact")],
    "11": [("Сегодня соберём", "click"), ("Россия и человек", "impact"), ("Украина", "impact"), ("Америка", "impact"), ("Европа", "impact"),
           ("А в конце отделим", "swoosh"), ("Первых мало", "click"), ("И одно из них", "rise")],
    "12": [(2.0, "thud"), (2.7, "thud"), (3.4, "thud"), (4.2, "reveal")],
    "13": [(0.05, "impact"), (1.6, "tick"), (1.85, "tick"), (2.1, "tick"), (2.35, "tick"), (2.6, "tick"), ("Начнём с того", "click")],
    "14": [("Прага", "click"), ("Помните Прагу", "impact"), ("В ночь на", "shutter")],
    "15": [("Никарагуа", "pop"), ("Высокому гостю", "shutter"), ("Гражданская война", "swoosh")],
    "16": [("Ливан", "pop"), ("почернеет небо", "thud"), ("Шестого июня", "shutter"), ("Бейрут в дыму", "impact")],
    "17": [("Индия", "pop"), ("Об Индире", "swoosh"), ("Вижу платье", "typewriter"), ("Оранжево", "typewriter"), ("Оно её погубит", "typewriter")],
    "18": [("Тридцать первое октября", "shutter"), ("идёт через сад", "click"), ("шафрановое сари", "rise"), ("Её расстреливают", "impact")],
    "19": [(0.1, "rise"), ("железными птицами", "thud"), ("Одиннадцатое сентября", "shutter"), ("Башни-близнецы", "thud"), ("Самолёты", "thud")],
    "20": [("Но всё это", "click"), ("А об одной стране", "rise")],
}


def main():
    src, out = sys.argv[1], sys.argv[2]
    tm = json.load(open(os.path.join(HERE, "timing.json"), encoding="utf-8"))
    scenes = {s["id"]: s for s in tm["scenes"]}
    order = [s["id"] for s in tm["scenes"]]
    only = [x.strip() for x in os.environ.get("KINO_SCENES", "").split(",") if x.strip()]
    if only:
        order = [s for s in order if s in only]
        t_shift = scenes[order[0]]["film_start"]           # отрезок начинается с нуля
        total = scenes[order[-1]]["film_end"] - t_shift
    else:
        t_shift = 0.0
        total = tm["scenes"][-1]["film_end"]
    inputs = ["-i", src]
    filters = []
    mixes = ["[0:a]"]
    n = 1
    # музыка по актам: каждый отрезок — свой вход, подрезан и с фейдами
    bounds = []
    for i, (sid, mood) in enumerate(AKTY):
        t0 = scenes[sid]["film_start"] - t_shift
        t1 = (scenes[AKTY[i + 1][0]]["film_start"] - t_shift) if i + 1 < len(AKTY) else total
        t0, t1 = max(0.0, t0), min(total, t1)
        if t1 - t0 > 1.0:
            bounds.append((t0, t1, mood))
    for t0, t1, mood in bounds:
        path = os.path.join(MUS, mood + ".mp3")
        if not os.path.exists(path):
            continue
        dur = t1 - t0
        gain = MUSIC_DB + (-17.0 - MEAN.get(mood, -17.0))
        inputs += ["-stream_loop", "-1", "-i", path]
        filters.append("[%d:a]atrim=0:%.2f,asetpts=PTS-STARTPTS,afade=t=in:d=1.5,afade=t=out:st=%.2f:d=3.0,"
                       "volume=%.1fdB,adelay=%d|%d,aresample=48000[m%d]"
                       % (n, dur, max(0, dur - 3.0), gain, int(t0 * 1000), int(t0 * 1000), n))
        mixes.append("[m%d]" % n)
        n += 1
    # звуки на движении
    for sid in order:
        for when, snd in EVENTS.get(sid, []):
            path = os.path.join(SFX, snd + ".mp3")
            if not os.path.exists(path):
                continue
            rel = when if isinstance(when, (int, float)) else C.cue(sid, when, None)
            if rel is None:
                continue
            t = scenes[sid]["film_start"] - t_shift + rel
            inputs += ["-i", path]
            filters.append("[%d:a]volume=%.1fdB,adelay=%d|%d,aresample=48000[s%d]" % (n, SFX_DB, int(t * 1000), int(t * 1000), n))
            mixes.append("[s%d]" % n)
            n += 1
    fc = ";".join(filters + ["%samix=inputs=%d:normalize=0:duration=first[aout]" % ("".join(mixes), len(mixes))])
    cmd = [FF, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"] + inputs + \
          ["-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("звук положен:", out, "· входов", n)


if __name__ == "__main__":
    main()
