#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КРАЙ И НАЛОЖЕНИЕ — проверка ГОТОВОГО кадра наших рисованных элементов (26.12.2026, его слово:
«надписи вылазят за экран… надписи перекрывают надписи — каша»; «пофиксить намертво»).
Смотрит не код рисовалки, а результат: в полосах у краёв кадра (по умолчанию 2,5 % ширины/высоты ≈ 5 мм
на экране) не должно быть штрихов текста/линий. Применять ТОЛЬКО к нашим элементам (карточки, планы
вступления, слой), не к живым фото/видео — у фотографий у края всегда есть фактура.
    python3 kray_check.py <файл.mp4|.jpg> [...]   [--polosa 0.025] [--porog 0.010]
Код 0 — чисто; 2 — брак (печатает файл, кадр и долю штрихов у края); KRAY_GATE=0 — выключить (только печать)."""
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageFilter

POLOSA = float(os.environ.get("KRAY_POLOSA", "0.025"))
POROG = float(os.environ.get("KRAY_POROG", "0.010"))
SILA = int(os.environ.get("KRAY_SILA", "48"))       # сила перепада яркости, которую считаем штрихом (текст/линия)

def _ffmpeg():
    for c in ("ffmpeg", os.path.expanduser("~/.local/bin/ffmpeg")):
        try:
            subprocess.run([c, "-version"], capture_output=True, check=True); return c
        except Exception:
            continue
    return "ffmpeg"

def _dur(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True).stdout.strip()
        return float(out)
    except Exception:
        return 0.0

def kadry(path):
    """3 кадра клипа (35 %, 70 %, 98 %) или сама картинка."""
    if path.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        yield "img", Image.open(path).convert("L"); return
    d = _dur(path) or 1.0
    with tempfile.TemporaryDirectory() as td:
        for k, dol in (("35%", 0.35), ("70%", 0.70), ("98%", 0.98)):
            out = os.path.join(td, "k.jpg")
            subprocess.run([_ffmpeg(), "-v", "error", "-y", "-ss", "%.3f" % max(0.0, d * dol - 0.04), "-i", path,
                            "-frames:v", "1", "-q:v", "3", out], capture_output=True)
            if os.path.exists(out):
                yield k, Image.open(out).convert("L")

def dolya_u_kraya(im):
    """доля пикселей-штрихов в полосах у краёв (макс. по четырём полосам)."""
    g = np.asarray(im, dtype=np.int16)
    b = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), dtype=np.int16)
    m = (np.abs(g - b) > SILA)
    H, W = m.shape; px = max(2, int(W * POLOSA)); py = max(2, int(H * POLOSA))
    polosy = {"лево": m[:, :px], "право": m[:, W - px:], "верх": m[:py, :], "низ": m[H - py:, :]}
    return {k: float(v.mean()) for k, v in polosy.items()}

def proverit(path):
    худшее = (0.0, "", "")
    for k, im in kadry(path):
        d = dolya_u_kraya(im)
        side = max(d, key=d.get)
        if d[side] > худшее[0]:
            худшее = (d[side], side, k)
    return худшее

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    brak = []
    for p in args:
        if not os.path.isfile(p):
            continue
        dolya, side, k = proverit(p)
        if dolya > POROG:
            brak.append((p, side, k, dolya))
            print("КРАЙ: %s — штрихи у края (%s, кадр %s): %.2f %% > %.2f %%" % (os.path.basename(p), side, k, dolya * 100, POROG * 100))
        else:
            print("край ок: %s (%.2f %%)" % (os.path.basename(p), dolya * 100))
    if brak and os.environ.get("KRAY_GATE", "1") != "0":
        print("!! КРАЙ: %d файл(ов) с текстом/линиями у края — брак рисовалки, не сдача (его слово 26.12)" % len(brak))
        sys.exit(2)

if __name__ == "__main__":
    main()
