#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СЛОЙ ПОВЕРХ ЖИВОГО КАДРА (конвейер МАТРИЦА ВЛАСТИ / ДС, с 22.12.2026).
Клип на весь кадр 1920×1080 + элементы студии Ольга по правилам pravila.py:
карта с кольцом (место), крупное число (число), цитата (прямая речь), нижняя треть (персона).

  python3 sloy.py proba <id> out.mp4            # одна проба из proby.json
  python3 sloy.py clip <clip.mp4> <dur> "<текст>" out.mp4
  python3 sloy.py sheet <папка с mp4> sheet.jpg   # контактный лист готовых клипов (кадры по секундам)
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "olga"))
import core as C                      # noqa: E402
import studio as S                    # noqa: E402
from core import W, H, FPS, clamp, seg  # noqa: E402
import pravila                        # noqa: E402

SAFE_X = S.SAFE_X
MAP_BOX = (W - SAFE_X - 560, 110, 560, 315)
NUM_BOX = (W - SAFE_X - 520, 110, 520, 250)
TRET_Y = H - 300          # без бегущей строки; субтитры конвейера ниже 930 — не пересекаются
T_IN = 0.5                # элемент появляется через полсекунды
T_OUT = 0.45              # уходит за 0.45 с до конца сцены


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def citata_h(text):
    lines = C.wrap(text, "serif_i", 38, 880 - 90)
    return 90 + len(lines) * 50 + 24 + 100, len(lines)


class Sloy:
    """элементы сцены → слой на момент t (секунды от начала сцены)"""

    def __init__(self, elements, dur):
        self.el = elements; self.dur = dur; self.cache = {}

    def _fade(self, t):
        return seg(self.dur - t, 0, T_OUT)

    def layer(self, name, e, t):
        k = t - float(e.get("t_in", T_IN))   # t_in: сцена с переходом (fx) — элемент выходит после него
        if k <= 0:
            return None
        if name == "karta":
            return S.map_panel(MAP_BOX, k, e["country"], e["lon"], e["lat"], e["span"],
                               point=(e["lon"], e["lat"]), label=e["label"], title="карта")
        if name == "chislo":
            kk = clamp(k / 0.8)
            key = ("chislo", round(kk, 3) if kk < 1.2 else "static")
            if key in self.cache:
                return self.cache[key]
            if e["kind"] == "год":
                shown = str(int(e["val"])); fmt = "{:.0f}"
            else:
                fmt = None
            x, y, w, h = NUM_BOX
            im = C.over(C.layer1(), S.panel(NUM_BOX, kk, title=None),
                        S.big_number(e["val"], e["unit"], clamp(k / 1.2), x + w / 2, y + h / 2 + 10, px=150,
                                     label="год" if e["kind"] == "год" else None, fmt=fmt))
            if kk >= 1 and k >= 1.2:
                self.cache[key] = im
            return im
        if name == "citata":
            kk = clamp(k / 1.6)
            key = ("citata", "static") if kk >= 1 else None
            if key in self.cache:
                return self.cache[key]
            h, _ = citata_h(e["text"])
            im = S.quote_card((SAFE_X, 110, 880, h), e["who"], e["role"], e["text"], kk)
            if key:
                self.cache[key] = im
            return im
        if name == "tret":
            kk = clamp(k / 0.6)
            key = ("tret", "static") if kk >= 1 else None
            if key in self.cache:
                return self.cache[key]
            im = S.lower_third(kk, e["title"], e["sub"], y=TRET_Y)
            if key:
                self.cache[key] = im
            return im
        return None

    def frame(self, base, t):
        layers = [self.layer(e["vid"], e, t) for e in self.el]
        fo = self._fade(t)
        if fo < 1:
            layers = [C.alpha(L, fo) if L is not None else None for L in layers]
        return C.over(base, *layers)


def render(clip, dur, text, out, elements=None, lico=None):
    el = elements if elements is not None else pravila.sobrat(text, dur, lico)
    print("элементы:", json.dumps(el, ensure_ascii=False))
    sl = Sloy(el, dur)
    n = int(round(dur * FPS))
    vf = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,fps=%d" % (W, H, W, H, FPS)
    loop = ["-stream_loop", "-1"] if elements is None else []   # готовый клип сцены не зацикливаем
    src = subprocess.Popen([ffmpeg(), "-v", "error"] + loop + ["-i", clip, "-t", "%.3f" % (dur + 0.5), "-vf", vf,
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 7)
    dst = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                            "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out],
                           stdin=subprocess.PIPE)
    sz = W * H * 3
    last = None
    for i in range(n):
        buf = src.stdout.read(sz)
        if len(buf) < sz:
            if last is None:
                break
            buf = last
        last = buf
        base = Image.frombytes("RGB", (W, H), buf).convert("RGBA")
        fr = sl.frame(base, i / FPS)
        dst.stdin.write(fr.convert("RGB").tobytes())
    src.kill(); dst.stdin.close(); dst.wait()
    print("готово:", out, "%.1f с" % (n / FPS))


def sheet(folder, out, step=2.0, cols=5):
    files = sorted(f for f in os.listdir(folder) if f.endswith(".mp4"))
    tiles = []
    for f in files:
        p = os.path.join(folder, f)
        d = float(subprocess.run([ffmpeg().replace("ffmpeg", "ffprobe") if os.path.exists(ffmpeg().replace("ffmpeg", "ffprobe")) else "ffprobe",
                                  "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                 capture_output=True, text=True).stdout.strip() or "0")
        ts = [min(d - 0.1, 0.3 + j * step) for j in range(cols)]
        row = []
        for t in ts:
            png = subprocess.run([ffmpeg(), "-v", "error", "-ss", "%.2f" % t, "-i", p, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                                 capture_output=True).stdout
            import io
            try:
                im = Image.open(io.BytesIO(png)).convert("RGB").resize((384, 216))
            except Exception:
                im = Image.new("RGB", (384, 216), (40, 0, 0))
            dd = ImageDraw.Draw(im); dd.text((6, 4), "%s  %.1f с" % (f.replace(".mp4", ""), t), fill=(255, 255, 0))
            row.append(im)
        tiles.append(row)
    if not tiles:
        return
    sh = Image.new("RGB", (cols * 388, len(tiles) * 220), (12, 12, 12))
    for r, row in enumerate(tiles):
        for c, im in enumerate(row):
            sh.paste(im, (c * 388, r * 220))
    sh.save(out, quality=88)
    print("лист:", out, sh.size)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "proba":
        pr = {p["id"]: p for p in json.load(open(os.path.join(HERE, "proby.json"), encoding="utf-8"))}
        p = pr[a[1]]
        render(os.path.join(HERE, p["clip"]), p["dur"], p["text"], a[2], lico=p.get("lico"))
    elif a and a[0] == "clip":
        render(a[1], float(a[2]), a[3], a[4])
    elif a and a[0] == "sheet":
        sheet(a[1], a[2])
    else:
        print(__doc__)
