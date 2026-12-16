#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДВИЖОК: подготовка проекта news-video к рендеру по образцу (локально, без счёта — только файлы).

    python3 podgotovka.py <проект news-video> [--golova <scenes.json первой минуты>] [--granica 60.6]
                          [--do <сек>] [--persony <папка БАЗА/ПЕРСОНЫ>] [--out <папка dvizhok>]

Делает в папке движка (по умолчанию — рядом с этим файлом):
  proekt.json   — реплики (id, start_sec, duration_sec, text, source, source_query, file, podpis, sid), канал, граница
  timing.json   — сцены рендера = группы реплик (вступление ≤ 12 с, тело ≤ 22 с), границы по голосу
  voice.srt     — субтитры голоса (для cue по словам); golos/golos.mp3 — голос; golos/01.txt — абзацы сцен
  captions.ass  — субтитры канала (как есть, жжём в сборке)
  anketa.json   — ЗАГОТОВКА (если файла нет): каждая реплика с пустыми полями для дешёвой модели
  archiv/       — медиа: kadry/ (кадры и клипы сцен конвейера), dossier/, foto/persony/ (базa персон)
  media.tgz     — архив archiv+golos+captions для облака (релиз)
Печатает: сколько реплик, сцен, какие реплики без материала (их обязана закрыть анкета).
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))


def arg(name, default=None):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def load_scenes(path):
    d = json.load(open(path, encoding="utf-8"))
    return d["scenes"] if isinstance(d, dict) else d


def media_of(proj, sc):
    for e in ("mp4", "jpg", "jpeg", "png", "mov", "webm"):
        p = os.path.join(proj, "images", "scene_%03d.%s" % (int(sc["id"]), e))
        if os.path.exists(p) and os.path.getsize(p) > 0:
            return p
    return None


def parse_srt(path):
    txt = open(path, encoding="utf-8-sig").read()
    out = []
    for b in re.split(r"\n\s*\n", txt.strip()):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", b)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        bb = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        lines = b.strip().split("\n")
        text = " ".join(l.strip() for l in lines[2:]) if len(lines) > 2 else ""
        out.append((a, bb, text))
    return out


def write_srt(cues, path, do=None):
    with open(path, "w", encoding="utf-8") as f:
        n = 1
        for a, b, t in cues:
            if do is not None and a >= do:
                break
            def ts(v):
                return "%02d:%02d:%02d,%03d" % (int(v // 3600), int(v % 3600 // 60), int(v % 60), int(round((v % 1) * 1000)))
            f.write("%d\n%s --> %s\n%s\n\n" % (n, ts(a), ts(min(b, do) if do else b), t))
            n += 1


def main():
    proj = os.path.abspath(sys.argv[1])
    out = os.path.abspath(arg("--out", HERE))
    golova = arg("--golova")
    granica = float(arg("--granica", "60.6"))
    do = arg("--do")
    do = float(do) if do else None
    persony_dir = arg("--persony", "/home/andrey/projects/media-library-2/БАЗА/ПЕРСОНЫ")
    name = os.path.basename(proj)
    main_scenes_path = [p for p in glob.glob(os.path.join(proj, "*.scenes.json")) if ".autofix." not in p and "pervaya" not in p][0]
    main_scenes = load_scenes(main_scenes_path)
    channel = open(os.path.join(proj, ".channel"), encoding="utf-8").read().strip() if os.path.exists(os.path.join(proj, ".channel")) else "5 МИНУТ"
    srt = sorted(glob.glob(os.path.join(proj, "*.srt")))[0]
    mp3 = os.path.join(proj, "narration.mp3")
    assert os.path.exists(mp3), "нет narration.mp3"
    # ── реплики: голова (первая минута) + хвост
    repl = []
    src_scenes = []
    if golova:
        for sc in load_scenes(golova):
            if float(sc["start_sec"]) < granica:
                src_scenes.append((os.path.dirname(os.path.abspath(golova)), sc))
        for sc in main_scenes:
            if float(sc["start_sec"]) >= granica - 0.05:
                src_scenes.append((proj, sc))
    else:
        src_scenes = [(proj, sc) for sc in main_scenes]
    if do is not None:
        src_scenes = [(p, sc) for p, sc in src_scenes if float(sc["start_sec"]) < do]
    os.makedirs(os.path.join(out, "archiv", "kadry"), exist_ok=True)
    os.makedirs(os.path.join(out, "archiv", "dossier"), exist_ok=True)
    os.makedirs(os.path.join(out, "archiv", "foto", "persony"), exist_ok=True)
    os.makedirs(os.path.join(out, "golos"), exist_ok=True)
    bez = []
    for i, (p, sc) in enumerate(src_scenes, 1):
        f = media_of(p, sc)
        rel = None
        if f:
            rel = "kadry/r_%03d%s" % (i, os.path.splitext(f)[1].lower())
            dst = os.path.join(out, "archiv", rel)
            if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(f):
                shutil.copy2(f, dst)
        else:
            bez.append(i)
        dur = float(sc["duration_sec"])
        if do is not None:
            dur = min(dur, do - float(sc["start_sec"]))
        repl.append({"id": i, "start_sec": round(float(sc["start_sec"]), 3), "duration_sec": round(dur, 3),
                     "text": sc.get("text", ""), "source": sc.get("source", ""), "source_query": sc.get("source_query", ""),
                     "file": rel, "podpis": sc.get("podpis") or sc.get("caption")})
    # ── досье проекта и база персон
    for p in {p for p, _ in src_scenes}:
        dd = os.path.join(p, "dossier")
        if os.path.isdir(dd):
            for f in os.listdir(dd):
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".mp4")):
                    dst = os.path.join(out, "archiv", "dossier", f)
                    if not os.path.exists(dst):
                        shutil.copy2(os.path.join(dd, f), dst)
    if os.path.isdir(persony_dir):
        for d in sorted(os.listdir(persony_dir)):
            fs = sorted(glob.glob(os.path.join(persony_dir, d, "*")))
            pics = [f for f in fs if f.lower().endswith((".jpg", ".jpeg", ".png"))]
            vids = [f for f in fs if f.lower().endswith(".mp4")]
            pick = []
            if pics:
                pics.sort(key=lambda f: -os.path.getsize(f))
                pick.append(pics[0])
            if vids:
                pick.append(vids[0])
            if not pick:
                continue
            od = os.path.join(out, "archiv", "foto", "persony", d)
            os.makedirs(od, exist_ok=True)
            for f in pick:
                dst = os.path.join(od, os.path.basename(f))
                if not os.path.exists(dst):
                    shutil.copy2(f, dst)
    # ── сцены рендера: группы реплик
    scenes = []
    cur = []
    cur_len = 0.0

    def flush():
        if cur:
            scenes.append(list(cur))

    for r in repl:
        lim = 12.0 if r["start_sec"] < granica else 36.0
        if cur and (cur_len + r["duration_sec"] > lim or (cur[0]["start_sec"] < granica <= r["start_sec"])):
            flush()
            cur, cur_len = [], 0.0
        cur.append(r)
        cur_len += r["duration_sec"]
    flush()
    tm = {"scenes": []}
    paras = []
    for j, grp in enumerate(scenes):
        sid = "%02d" % (j + 1)
        vs = grp[0]["start_sec"]
        ve = round(grp[-1]["start_sec"] + grp[-1]["duration_sec"], 3)
        for r in grp:
            r["sid"] = sid
        tm["scenes"].append({"id": sid, "part": "01", "para": j, "insert": 0.0, "voice_start": vs, "voice_end": ve,
                             "film_start": vs, "film_end": ve, "dur": round(ve - vs, 3),
                             "first": grp[0]["text"][:30], "repliki": [r["id"] for r in grp]})
        paras.append(" ".join(r["text"] for r in grp))
    json.dump(tm, open(os.path.join(out, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "golos", "01.txt"), "w", encoding="utf-8").write("\n\n".join(paras) + "\n")
    cues = parse_srt(srt)
    write_srt(cues, os.path.join(out, "voice.srt"), do)
    # голос: целиком или до границы --do (режем без перекодирования)
    gm = os.path.join(out, "golos", "golos.mp3")
    if do is not None:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-t", "%.3f" % do, "-c", "copy", gm], check=True)
    else:
        shutil.copy2(mp3, gm)
    ass = os.path.join(proj, "captions.ass")
    if os.path.exists(ass):
        shutil.copy2(ass, os.path.join(out, "captions.ass"))
    proekt = {"name": name, "channel": channel, "granica": granica, "do": do, "repliki": repl}
    json.dump(proekt, open(os.path.join(out, "proekt.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ap = os.path.join(out, "anketa.json")
    if not os.path.exists(ap):
        json.dump({"_kak_zapolnyat": "см. news-video/ПЕРВАЯ-МИНУТА-РАЗБОР-ОБРАЗЦА.md §10: sushchestvitelnye — список "
                   "{slovo, tip: person|persony|place|doc|media|number|time|question|spisok|verdict|object, …}; "
                   "udar — {slovo, tekst, vid: slam_white|slam_red|shtamp|plate}; пусто — план из материала конвейера",
                   "repliki": [{"replika": r["id"], "start": r["start_sec"], "text": r["text"], "material": r["file"],
                                "sushchestvitelnye": [], "udar": None} for r in repl]},
                  open(ap, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("анкета-заготовка:", ap)
    # ── архив для облака
    tgz = os.path.join(out, "media.tgz")
    with tarfile.open(tgz, "w:gz") as tf:
        for sub in ("archiv", "golos", "captions.ass"):
            pth = os.path.join(out, sub)
            if os.path.exists(pth):
                tf.add(pth, arcname=sub)
    print("реплик: %d · сцен рендера: %d · вступление до %.1f с · канал %s" % (len(repl), len(scenes), granica, channel))
    print("без материала (анкета обязана закрыть):", bez or "нет")
    print("media.tgz: %.1f МБ" % (os.path.getsize(tgz) / 1048576))
    print("сцены:", json.dumps([s["id"] for s in tm["scenes"]]))


if __name__ == "__main__":
    main()
