#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Склейка голоса ПЛАНЕТЫ по блокам в один файл + общий .srt со сдвигами.

    python3 golos_skleyka.py            # golos/planeta_b0..b9.mp3 → golos/golos.mp3, golos/golos.srt
Между блоками — пауза PAUSE с (тишина), чтобы границы сцен не резали слова. Реплики Ольги
(golos/olga_N.mp3) копируются в archiv/ для sborka.INSERT_AUDIO.
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core as C  # noqa: E402

G = os.path.join(HERE, "golos")
PAUSE = 0.8
FF = C.ffmpeg()


def dur(p):
    out = subprocess.run([FF, "-nostdin", "-i", p], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", out)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return ("%02d:%02d:%06.3f" % (h, m, s)).replace(".", ",")


def parse(p):
    raw = open(p, encoding="utf-8-sig").read()
    res = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        ln = block.strip().splitlines()
        if len(ln) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)", ln[1])
        if not m:
            continue
        g = [int(v) for v in m.groups()]
        t0 = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        t1 = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        res.append((t0, t1, " ".join(ln[2:])))
    return res


def main():
    blocks = [os.path.join(G, "planeta_b%d.mp3" % b) for b in range(10)]
    for p in blocks:
        if not os.path.exists(p):
            raise SystemExit("нет %s" % p)
    # тишина PAUSE с одним файлом
    sil = os.path.join(G, "_pause.mp3")
    subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-t", str(PAUSE), "-i", "anullsrc=r=44100:cl=mono", "-c:a", "libmp3lame", "-b:a", "128k", sil], check=True)
    # пересборка каждого блока в единый формат (44100 моно 128k) + склейка через concat
    parts, off, cues, offs = [], 0.0, [], []
    for b, p in enumerate(blocks):
        q = os.path.join(G, "_b%d.mp3" % b)
        subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-i", p, "-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "128k", q], check=True)
        d = dur(q)
        offs.append(off)
        for t0, t1, txt in parse(os.path.splitext(p)[0] + ".srt"):
            cues.append((t0 + off, t1 + off, txt))
        parts.append(q)
        off += d
        if b < 9:
            parts.append(sil)
            off += PAUSE
    lst = os.path.join(G, "_list.txt")
    open(lst, "w").write("".join("file '%s'\n" % x for x in parts))
    out = os.path.join(G, "golos.mp3")
    subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "libmp3lame", "-b:a", "128k", out], check=True)
    with open(os.path.join(G, "golos.srt"), "w", encoding="utf-8") as f:
        for i, (t0, t1, txt) in enumerate(cues, 1):
            f.write("%d\n%s --> %s\n%s\n\n" % (i, ts(t0), ts(t1), txt))
    shutil.copyfile(os.path.join(G, "golos.srt"), os.path.join(HERE, "voice.srt"))   # core.cue читает voice.srt в корне движка
    print("golos.mp3 %.1f с, реплик в srt: %d; сдвиги блоков: %s" % (dur(out), len(cues), " ".join("%.1f" % o for o in offs)))
    # Ольга → archiv
    arch = C.ARCHIV
    for n in range(1, 5):
        p = os.path.join(G, "olga_%d.mp3" % n)
        if os.path.exists(p):
            shutil.copyfile(p, os.path.join(arch, "olga_%d.mp3" % n))
            print("olga_%d.mp3 %.1f с → archiv" % (n, dur(p)))
    for x in parts + [lst]:
        if os.path.basename(x).startswith("_"):
            try:
                os.remove(x)
            except OSError:
                pass


if __name__ == "__main__":
    main()
