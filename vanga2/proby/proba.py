#!/usr/bin/env python3
# пробы кадров: python3 proby/proba.py <лист.jpg> [сцена:t1,t2,...] ... — рендер одним процессом, лист плиткой
import os, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("KINO_ARCHIV", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "archiv"))
from PIL import Image, ImageDraw, ImageFont
import core as C
import scenes
out = sys.argv[1]
specs = sys.argv[2:]
tiles = []
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
for sp in specs:
    sid, ts = sp.split(":")
    dur = C.dur_of(sid)
    for t in ts.split(","):
        t = float(t)
        t0 = time.time()
        try:
            im = scenes.SCENES[sid](min(t, dur - 1e-3), dur).convert("RGB")
        except Exception:
            traceback.print_exc()
            im = Image.new("RGB", (C.W, C.H), (90, 0, 0))
        print("%s %.1f  %.2fs" % (sid, t, time.time() - t0), flush=True)
        tiles.append((sid, t, im.resize((480, 270), Image.LANCZOS)))
cols = 4
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * 480, rows * 270), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for i, (sid, t, im) in enumerate(tiles):
    x, y = (i % cols) * 480, (i // cols) * 270
    sheet.paste(im, (x, y))
    d.text((x + 6, y + 4), "%s @ %.1f" % (sid, t), fill=(255, 230, 80), font=font)
sheet.save(out, quality=85)
print("лист", out, sheet.size)
