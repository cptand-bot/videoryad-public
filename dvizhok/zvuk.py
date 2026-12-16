#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Звуковой слой движка: события на движении графики (zvuk_events.py — строятся из планов) и музыка,
если канал её допускает (ПЛАНЕТА — один тревожный трек −20 дБ; 5 МИНУТ и остальные новостные — без музыки,
его запрет «музыка в новостях»). Кладётся ПОВЕРХ собранного файла: видео копируется, пересводится только звук.

    python3 zvuk.py <film.mp4> <out.mp4>
Отрезок: KINO_SCENES="01,02" (как у sborka.py).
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
PROEKT = json.load(open(os.path.join(HERE, "proekt.json"), encoding="utf-8"))
CHANNEL = PROEKT.get("channel", "5 МИНУТ")
MUSIC_OK = CHANNEL.strip().upper().startswith("ПЛАНЕТА") or os.environ.get("KINO_MUSIC") == "1"
MUSIC_DB = -20.0
MEAN = {"incoming": -17.2}
SFX_DB = -20.0

EVENTS = {}
try:
    from zvuk_events import EVENTS as _EV  # noqa: E402
    EVENTS.update(_EV)
except Exception as e:  # noqa: BLE001
    print("zvuk_events не собрались:", e)


def main():
    src, out = sys.argv[1], sys.argv[2]
    tm = json.load(open(os.path.join(HERE, "timing.json"), encoding="utf-8"))
    scenes = {s["id"]: s for s in tm["scenes"]}
    order = [s["id"] for s in tm["scenes"]]
    only = [x.strip() for x in os.environ.get("KINO_SCENES", "").split(",") if x.strip()]
    if only:
        order = [s for s in order if s in only]
    t_shift = scenes[order[0]]["film_start"]
    total = scenes[order[-1]]["film_end"] - t_shift
    inputs = ["-i", src]
    filters = []
    mixes = ["[0:a]"]
    n = 1
    if MUSIC_OK:
        path = os.path.join(MUS, "incoming.mp3")
        if os.path.exists(path):
            gain = MUSIC_DB + (-17.0 - MEAN["incoming"])
            inputs += ["-stream_loop", "-1", "-i", path]
            filters.append("[%d:a]atrim=0:%.2f,asetpts=PTS-STARTPTS,afade=t=in:d=1.5,afade=t=out:st=%.2f:d=3.0,"
                           "volume=%.1fdB,aresample=48000[m%d]" % (n, total, max(0, total - 3.0), gain, n))
            mixes.append("[m%d]" % n)
            n += 1
    # ПОТОЛОК НА ВСЁ ВСТУПЛЕНИЕ, А НЕ ТОЛЬКО НА ОКНО (16.12.2026, его прямое
    # слово: «максимум 3-5 на все 30 секунд... не нужно каждое действие
    # снабжать звуком, это раздражает»). zvuk_events.py уже режет кашу
    # одновременных/частых звуков ВНУТРИ окна (_МАКС_В_ОКНЕ), но ничего не
    # мешало накопить 8-10 событий за минуту разными окнами подряд. Здесь —
    # жёсткий общий потолок: если кандидатов больше MAX_ZVUK_VSEGO, берём
    # их равномерно по всей длительности (не только первые — иначе звук
    # кучкуется в начале), остальные молча отбрасываем.
    MAX_ZVUK_VSEGO = int(os.environ.get("KINO_MAX_ZVUK", "5"))
    candidates = []
    for sid in order:
        for when, snd in EVENTS.get(sid, []):
            path = os.path.join(SFX, snd + ".mp3")
            if not os.path.exists(path):
                continue
            t = scenes[sid]["film_start"] - t_shift + float(when)
            if t < 0 or t > total:
                continue
            candidates.append((t, path))
    if len(candidates) > MAX_ZVUK_VSEGO:
        step = len(candidates) / MAX_ZVUK_VSEGO
        idx = sorted({int(i * step) for i in range(MAX_ZVUK_VSEGO)})
        candidates = [candidates[i] for i in idx]
    cnt = 0
    for t, path in candidates:
        inputs += ["-i", path]
        filters.append("[%d:a]volume=%.1fdB,adelay=%d|%d,aresample=48000[s%d]" % (n, SFX_DB, int(t * 1000), int(t * 1000), n))
        mixes.append("[s%d]" % n)
        n += 1
        cnt += 1
        if n > 900:      # предел входов ffmpeg; остальное — следующим проходом
            break
    if n == 1:
        subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-i", src, "-c", "copy", out], check=True)
        print("звук: событий нет, файл скопирован")
        return
    fc = ";".join(filters + ["%samix=inputs=%d:normalize=0:duration=first[aout]" % ("".join(mixes), len(mixes))])
    cmd = [FF, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"] + inputs + \
          ["-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("звук положен:", out, "· событий", cnt, "· музыка", "да" if MUSIC_OK else "нет (канал %s)" % CHANNEL)


if __name__ == "__main__":
    main()
