#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОБЛАЧНЫЙ ШАГ: наложить слой на готовые клипы сцен этого шарда (после build_clips, до всплывашек и субтитров).
  python3 sloy/sloy_apply.py <папка проекта> <shard> <shards>
Берёт сцены, у которых в scenes.json есть поле "sloy" (его расставил konveyer/sloy_put.py), и клип clips/clip_NNN.mp4
лежит у этой машины (sid % shards == shard). Клип перерисовывается на месте; отметка .sloy.NNN.json рядом.
Ничего не решает: что рисовать — решено до облака, по правилам и по сверке лиц.
"""
import glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sloy  # noqa: E402


def scenes_file(proj):
    cs = [x for x in glob.glob(os.path.join(proj, "*.scenes.json")) if "overlays_fetch" not in os.path.basename(x)]
    cs.sort(key=lambda q: (-len(json.load(open(q, encoding="utf-8")).get("scenes", [])), len(os.path.basename(q))))
    return cs[0] if cs else None


def dur_of(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True).stdout.strip()
        return float(out)
    except Exception:
        return 0.0


def main():
    proj = sys.argv[1].rstrip("/"); shard = int(sys.argv[2]); shards = int(sys.argv[3])
    sf = scenes_file(proj)
    if not sf:
        print("слой: scenes.json не найден"); return 0
    d = json.load(open(sf, encoding="utf-8"))
    scenes = d["scenes"] if isinstance(d, dict) else d
    clips = os.path.join(proj, "clips")
    n_ok = n_skip = 0
    for s in scenes:
        sid = int(s.get("id", 0)); el = s.get("sloy") or []
        if not el or sid % shards != shard:
            continue
        clip = os.path.join(clips, "clip_%03d.mp4" % sid)
        mark = os.path.join(clips, ".sloy.%03d.json" % sid)
        if not os.path.exists(clip):
            n_skip += 1; continue
        if os.path.exists(mark) and json.load(open(mark)).get("el") == el:
            print("сцена %d: слой уже наложен" % sid); continue
        dur = dur_of(clip) or float(s.get("duration_sec") or 0)
        tmp = clip + ".sloy.mp4"
        try:
            sloy.render(clip, dur, s.get("text", ""), tmp, elements=el)
            # звук клипа (если был) — вернуть: render пишет без звука
            has_a = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type",
                                    "-of", "csv=p=0", clip], capture_output=True, text=True).stdout.strip()
            if has_a:
                tmp2 = clip + ".sloy2.mp4"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", clip, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                                "-c:a", "copy", "-shortest", tmp2], check=True)
                os.replace(tmp2, tmp)
            os.replace(tmp, clip)
            json.dump({"el": el}, open(mark, "w", encoding="utf-8"), ensure_ascii=False)
            n_ok += 1
            print("сцена %d: слой наложен (%s)" % (sid, ", ".join(e["vid"] for e in el)))
        except Exception as e:   # слой не должен ронять сборку: клип остаётся как был
            print("::warning::сцена %d: слой не наложился: %s" % (sid, e))
            for t in (tmp, clip + ".sloy2.mp4"):
                if os.path.exists(t):
                    os.remove(t)
    print("слой: наложено %d, без клипа %d (шард %d/%d)" % (n_ok, n_skip, shard, shards))
    return 0


if __name__ == "__main__":
    sys.exit(main())
