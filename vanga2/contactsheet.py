#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Контактные листы кадров каждые 5 секунд, с таймкодом на каждом кадре.
Видео НЕ сохраняется и никуда не публикуется — только сетка JPEG-листов.

    python3 contactsheet.py video.mp4 out_prefix [step_seconds] [cols] [rows]
"""
import os
import subprocess
import sys
import tempfile


def main():
    src = sys.argv[1]
    out_prefix = sys.argv[2]
    step = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
    cols = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    rows = int(sys.argv[5]) if len(sys.argv) > 5 else 8

    from PIL import Image, ImageDraw
    import imageio_ffmpeg

    ff = imageio_ffmpeg.get_ffmpeg_exe()

    tdir = tempfile.mkdtemp()
    pattern = os.path.join(tdir, "f_%06d.jpg")
    subprocess.run([
        ff, "-nostdin", "-loglevel", "error", "-i", src,
        "-vf", f"fps=1/{step},scale=320:-2",
        "-q:v", "4", pattern,
    ], check=True)

    files = sorted(os.listdir(tdir))
    per_sheet = cols * rows
    n_sheets = (len(files) + per_sheet - 1) // per_sheet
    print(f"кадров: {len(files)}, листов: {n_sheets}")

    thumb_w, thumb_h = 320, 180
    sheet_w = thumb_w * cols
    sheet_h = thumb_h * rows

    for s in range(n_sheets):
        sheet = Image.new("RGB", (sheet_w, sheet_h), (20, 20, 20))
        draw = ImageDraw.Draw(sheet)
        chunk = files[s * per_sheet:(s + 1) * per_sheet]
        for i, fn in enumerate(chunk):
            idx = s * per_sheet + i
            t = idx * step
            mm = int(t // 60)
            ss = t % 60
            label = f"{mm:02d}:{ss:05.2f}"
            img = Image.open(os.path.join(tdir, fn)).convert("RGB")
            img = img.resize((thumb_w, thumb_h - 16))
            x = (i % cols) * thumb_w
            y = (i // cols) * thumb_h
            sheet.paste(img, (x, y))
            draw.rectangle([x, y + thumb_h - 16, x + thumb_w, y + thumb_h], fill=(0, 0, 0))
            draw.text((x + 4, y + thumb_h - 15), label, fill=(255, 255, 0))
        out_path = f"{out_prefix}_{s:03d}.jpg"
        sheet.save(out_path, quality=78)
        print("лист:", out_path)

    for fn in files:
        os.remove(os.path.join(tdir, fn))
    os.rmdir(tdir)


if __name__ == "__main__":
    main()
