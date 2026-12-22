#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Границы абзацев озвучки по .srt: python3 proby/granicy.py golos/planeta56  → печатает секунду начала каждого абзаца
(первая реплика, чьё начало совпадает с первыми словами абзаца) и конец последней реплики. Тишины — silencedetect."""
import os, re, sys, subprocess
d = sys.argv[1]; name = os.path.basename(d.rstrip("/"))
txt = open(os.path.join(d, name + ".txt"), encoding="utf-8").read().strip().split("\n\n")
srt = open(os.path.join(d, name + ".srt"), encoding="utf-8").read()
blocks = re.findall(r"(\d+)\s+(\d\d):(\d\d):(\d\d)[,.](\d{3}) --> (\d\d):(\d\d):(\d\d)[,.](\d{3})\s+(.*?)(?=\n\s*\n|\Z)", srt, flags=re.S)
cues = []
for b in blocks:
    t0 = int(b[1])*3600+int(b[2])*60+int(b[3])+int(b[4])/1000; t1 = int(b[5])*3600+int(b[6])*60+int(b[7])+int(b[8])/1000
    cues.append((t0, t1, " ".join(b[9].split())))
norm = lambda s: re.sub(r"[^а-яёa-z0-9 ]", "", s.lower().replace("ё", "е"))
full = " ".join(norm(c[2]) for c in cues)
# позиция каждой реплики в общем нормализованном тексте
pos = []; acc = 0
for c in cues:
    pos.append(acc); acc += len(norm(c[2])) + 1
res = []; search_from = 0
for i, p in enumerate(txt):
    key = " ".join(norm(p).split()[:3])
    j = full.find(key, search_from)
    if j < 0:
        key2 = " ".join(norm(p).split()[:2]); j = full.find(key2, search_from)
    if j < 0:
        res.append((i, None, p[:40])); continue
    # реплика, внутри которой начинается абзац
    k = max(idx for idx, pp in enumerate(pos) if pp <= j)
    inside = j - pos[k]
    t0, t1, text = cues[k]
    frac = inside / max(1, len(norm(text)))
    start = t0 + frac * (t1 - t0)   # если абзац начинается внутри реплики — доля
    res.append((i, round(start, 3), p[:40], k, round(frac, 2)))
    search_from = j + len(key)
for r in res: print(r)
print("конец последней реплики", cues[-1][1])
sil = subprocess.run(["ffmpeg","-nostdin","-i",os.path.join(d,name+".mp3"),"-af","silencedetect=n=-38dB:d=0.3","-f","null","-"],capture_output=True,text=True).stderr
ss = re.findall(r"silence_start: ([\d.]+)", sil); se = re.findall(r"silence_end: ([\d.]+)", sil)
print("тишины:", [(round(float(a),2), round(float(b),2)) for a,b in zip(ss, se)])
