#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДЕСЯТЬ ПЕРЕХОДОВ ТРЕТЬЕЙ ВОЛНЫ (27.12.2026, ночная сотня, его слово «беру все, раскатывай»). Семья Д прототипов.
Вход тот же, что у fx_trans5/6/7: кадр ПРОШЛОЙ сцены → кадр СВОЕЙ за 1,2–1,6 с, дальше плавный зум своей сцены.
  shtorka_karta   — контур Украины раскрывается как шторка и открывает новый кадр (с золотой кромкой).
  vspyshka        — белая вспышка, из неё выходит новый кадр (без текста — слова ставит движок/карточка).
  razrez_diagonal — старый кадр режется по диагонали, половины разъезжаются, под ними новый.
  sboy_pomekhi    — срыв кадра полосами и цветовой сдвиг, новый кадр.
  list_perevorot  — кадр переворачивается как страница, на обороте новый.
  fokus_ramka     — старый кадр темнеет, рамка-фокус стягивается в точку и из неё раскрывается новый.
  strelka_ukazatel— стрелка вылетает к точке кадра, из острия раскрывается новый.
  shtorka_vertik  — вертикальные ламели поворачиваются, за ними новый кадр.
  volna           — новый кадр накрывает волной с мягкой кромкой слева направо.
  krug_iz_tochki  — из точки удара растёт круг с новым кадром.
Только pillow; общие помощники — из fx_trans7 (кадры, зум, пул).
    python3 fx_trans8.py <кадр прошлой сцены|-> <кадр своей сцены> <out.mp4> --kind shtorka_karta|… --seconds 11.5 [--trans 1.4]
"""
import argparse, json, math, os, random, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fx_trans7 import W, H, FPS, _cover, _zoom_frame, _smootherstep, _dark, _workers, _chan_norm, ALLOWED_CHANNELS
from PIL import Image, ImageDraw, ImageFilter, ImageChops

KINDS = ("shtorka_karta", "vspyshka", "razrez_diagonal", "sboy_pomekhi", "list_perevorot", "fokus_ramka", "strelka_ukazatel", "shtorka_vertik", "volna", "krug_iz_tochki")
TRANS_SEC = {"shtorka_karta": 1.5, "vspyshka": 1.2, "razrez_diagonal": 1.3, "sboy_pomekhi": 1.0, "list_perevorot": 1.4, "fokus_ramka": 1.5, "strelka_ukazatel": 1.4, "shtorka_vertik": 1.4, "volna": 1.3, "krug_iz_tochki": 1.3}
CHANNEL = "МАТРИЦА ВЛАСТИ"; GOLD = (232, 180, 40); INK = (236, 236, 232)
_ST = {}
def _ease(x): return 1 - (1 - max(0.0, min(1.0, x))) ** 3
def _rgba(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def _ukraine_mask(scale):
    g = _ST.get("geo")
    if not g: return None
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    for ring in g:
        pts = [((x - W / 2) * scale + W / 2, (y - H / 2) * scale + H / 2) for x, y in ring]
        if len(pts) > 2: d.polygon(pts, fill=255)
    return m

def f_shtorka_karta(p, st):
    A, B = st["A"], st["B"]; m = _ukraine_mask(0.3 + 4.0 * _ease(p))
    if m is None: return Image.composite(B, A, Image.new("L", (W, H), int(255 * p)))
    out = Image.composite(B, A, m)
    if 0 < p < 1:
        edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(3)); gl = Image.new("RGBA", (W, H), GOLD + (255,)); gl.putalpha(edge); out = Image.alpha_composite(out.convert("RGBA"), gl).convert("RGB")
    return out
def f_vspyshka(p, st):
    A, B = st["A"], st["B"]; base = A if p < 0.45 else B; k = 1 - abs(p - 0.45) / 0.45 if abs(p - 0.45) < 0.45 else 0.0
    return Image.blend(base, Image.new("RGB", (W, H), (255, 255, 255)), max(0.0, min(1.0, k)) ** 1.5)
def f_razrez_diagonal(p, st):
    A, B = st["A"], st["B"]; k = _ease(p); out = B.copy(); top = Image.new("L", (W, H), 0); ImageDraw.Draw(top).polygon([(0, 0), (W, 0), (W, H * 0.25), (0, H * 0.75)], fill=255); bot = ImageChops.invert(top)
    sh = int(W * k * 1.2); out.paste(A, (-sh, int(-sh * 0.5)), top); out.paste(A, (sh, int(sh * 0.5)), bot)
    if k < 1: ImageDraw.Draw(out).line([(0 - sh, H * 0.75 - sh * 0.5), (W - sh, H * 0.25 - sh * 0.5)], fill=INK, width=6)
    return out
def f_sboy_pomekhi(p, st):
    A, B = st["A"], st["B"]; src = A if p < 0.5 else B; k = 1 - abs(p - 0.5) * 2; rnd = random.Random(int(p * 60)); out = src.copy()
    for _ in range(int(16 * k)): y = rnd.randint(0, H - 40); h = rnd.randint(6, 40); dx = rnd.randint(-90, 90); out.paste(src.crop((0, y, W, y + h)), (dx, y))
    r, g, b = out.split(); out = Image.merge("RGB", (r.transform(r.size, Image.AFFINE, (1, 0, 8 * k, 0, 1, 0)), g, b.transform(b.size, Image.AFFINE, (1, 0, -8 * k, 0, 1, 0))))
    return out
def f_list_perevorot(p, st):
    A, B = st["A"], st["B"]; k = _ease(p)
    if k <= 0: return A
    if k >= 1: return B
    ang = k * math.pi; sx = abs(math.cos(ang)); src = A if k < 0.5 else B; w = max(2, int(W * sx)); im = src.resize((w, H)); out = Image.new("RGB", (W, H), (14, 15, 18)); x0 = (W - w) // 2; out.paste(im, (x0, 0))
    sh = Image.new("RGBA", (w, H), (0, 0, 0, int(140 * (1 - sx)))); out = out.convert("RGBA"); out.alpha_composite(sh, (x0, 0)); return out.convert("RGB")
def f_fokus_ramka(p, st):
    A, B = st["A"], st["B"]; cx, cy = W * 0.5, H * 0.45
    if p < 0.5:
        k = _ease(p / 0.5); bw, bh = W * (1 - 0.9 * k), H * (1 - 0.9 * k); mask = Image.new("L", (W, H), int(190 * k)); ImageDraw.Draw(mask).rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], fill=0); dark = Image.new("RGBA", (W, H), (0, 0, 0, 255)); dark.putalpha(mask); out = Image.alpha_composite(A.convert("RGBA"), dark); d = ImageDraw.Draw(out); L = 46
        for sx in (-1, 1):
            for sy in (-1, 1): x, y = cx + sx * bw / 2, cy + sy * bh / 2; d.line([(x, y), (x - sx * L, y)], fill=GOLD, width=6); d.line([(x, y), (x, y - sy * L)], fill=GOLD, width=6)
        return out.convert("RGB")
    k = _ease((p - 0.5) / 0.5); bw, bh = W * 0.1 + W * 0.95 * k, H * 0.1 + H * 0.95 * k; m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], fill=255)
    dark = Image.blend(A, Image.new("RGB", (W, H), (0, 0, 0)), 0.75); return Image.composite(B, dark, m)
def f_strelka_ukazatel(p, st):
    A, B = st["A"], st["B"]; tx, ty = W * 0.56, H * 0.42; sx, sy = W * 0.90, H * 0.80
    if p < 0.5:
        k = _ease(p / 0.5); out = A.copy(); d = ImageDraw.Draw(out); ex, ey = sx + (tx - sx) * k, sy + (ty - sy) * k; d.line([(sx, sy), (ex, ey)], fill=GOLD, width=10)
        if k >= 1: ang = math.atan2(ty - sy, tx - sx); d.polygon([(tx, ty), (tx - 36 * math.cos(ang - 0.5), ty - 36 * math.sin(ang - 0.5)), (tx - 36 * math.cos(ang + 0.5), ty - 36 * math.sin(ang + 0.5))], fill=GOLD)
        return out
    k = _ease((p - 0.5) / 0.5); R = int(math.hypot(W, H) * k) + 1; m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).ellipse([tx - R, ty - R, tx + R, ty + R], fill=255); return Image.composite(B, A, m)
def f_shtorka_vertik(p, st):
    A, B = st["A"], st["B"]; out = B.copy(); n = 12; lw = W / n; k = _ease(p)
    for i in range(n):
        kk = max(0.0, min(1.0, k * 1.4 - i * 0.04)); w = int(lw * (1 - kk)); x0 = int(i * lw + (lw - w) / 2)
        if w > 1: strip = A.crop((int(i * lw), 0, int((i + 1) * lw), H)).resize((w, H)); out.paste(strip, (x0, 0))
    return out
def f_volna(p, st):
    A, B = st["A"], st["B"]; k = _ease(p); m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); x = -300 + (W + 600) * k; pts = [(x + 120 * math.sin(y / 90.0 + k * 6), y) for y in range(0, H + 1, 20)]
    d.polygon([(0, 0)] + pts + [(0, H)], fill=255); m = m.filter(ImageFilter.GaussianBlur(14)); return Image.composite(B, A, m)
def f_krug_iz_tochki(p, st):
    A, B = st["A"], st["B"]; cx, cy = W * 0.5, H * 0.5; k = _ease(p); R = int(math.hypot(W, H) * 0.6 * k) + 1; m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).ellipse([cx - R, cy - R, cx + R, cy + R], fill=255); out = Image.composite(B, A, m)
    if 0 < k < 1: d = ImageDraw.Draw(out); d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=GOLD, width=6)
    return out

FN = {"shtorka_karta": f_shtorka_karta, "vspyshka": f_vspyshka, "razrez_diagonal": f_razrez_diagonal, "sboy_pomekhi": f_sboy_pomekhi, "list_perevorot": f_list_perevorot,
      "fokus_ramka": f_fokus_ramka, "strelka_ukazatel": f_strelka_ukazatel, "shtorka_vertik": f_shtorka_vertik, "volna": f_volna, "krug_iz_tochki": f_krug_iz_tochki}

def _init(state): _ST.update(state)
def _one(arg):
    i, total, tf, kind, zoom, out_dir = arg
    if i < tf: im = FN[kind](i / float(max(1, tf - 1)), _ST)
    else: q = (i - tf) / float(max(1, total - tf - 1)); im = _zoom_frame(_ST["base"], W, H, 1.0 + zoom * _smootherstep(q))
    im.convert("RGB").save(os.path.join(out_dir, "f_%05d.jpg" % i), quality=95); return i
def prepare(kind, A, B):
    if A is None: A = _dark(B, 0.35, 6)
    st = {"A": A, "B": B}
    if kind == "shtorka_karta":
        geo = []
        for p in (os.path.join(HERE, "..", "fullcycle", "geo", "countries.geojson"), os.path.join(HERE, "geo", "countries.geojson"), os.path.join(HERE, "..", "..", "dvizhok", "geo", "ne50.geojson")):
            if os.path.exists(p):
                try:
                    g = json.load(open(p, encoding="utf-8")); lon0, lon1, lat0, lat1 = 20.0, 42.0, 43.0, 53.5; k = math.cos(math.radians(48.0)); s = min(W / ((lon1 - lon0) * k), H / (lat1 - lat0)); cx, cy = 31.0, 48.25
                    for f in g["features"]:
                        if f["properties"].get("ADMIN") != "Ukraine": continue
                        gg = f["geometry"]; rings = [gg["coordinates"][0]] if gg["type"] == "Polygon" else [r[0] for r in gg["coordinates"]]
                        for r in rings: geo.append([(W / 2 + (x - cx) * k * s, H / 2 - (y - cy) * s) for x, y in r])
                except Exception: geo = []
                break
        st["geo"] = geo
    return st
def render_frames(prev_img, img, out_dir, kind, seconds, trans, zoom=0.10):
    os.makedirs(out_dir, exist_ok=True); B = _cover(Image.open(img).convert("RGB"), W, H); A = _cover(Image.open(prev_img).convert("RGB"), W, H) if prev_img else None
    st = prepare(kind, A, B); st["base"] = _cover(Image.open(img).convert("RGB"), W, H, headroom=1.12); total = int(round(seconds * FPS)); tf = min(total - 2, int(round(trans * FPS)))
    args = [(i, total, tf, kind, zoom, out_dir) for i in range(total)]; nw = min(_workers(), 8)
    if nw > 1 and total > 30:
        import multiprocessing as mp
        try:
            with mp.get_context("fork").Pool(nw, _init, (st,)) as pool:
                for _ in pool.imap_unordered(_one, args, chunksize=6): pass
            return total, tf
        except Exception as e: print("пул не поднялся (%s) — считаю в одном процессе" % e, file=sys.stderr)
    _init(st)
    for a in args: _one(a)
    return total, tf
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("prev"); ap.add_argument("img"); ap.add_argument("out"); ap.add_argument("--kind", default="volna", choices=KINDS); ap.add_argument("--seconds", type=float, default=11.5); ap.add_argument("--trans", type=float, default=0.0); ap.add_argument("--zoom", type=float, default=0.10); ap.add_argument("--channel", default=CHANNEL); ap.add_argument("--ffmpeg", default="ffmpeg")
    a = ap.parse_args()
    if _chan_norm(a.channel) not in (_chan_norm(c) for c in ALLOWED_CHANNELS): print("!! эти приёмы — только на %s. Канал «%s» — не ставлю." % (" / ".join(ALLOWED_CHANNELS), a.channel), file=sys.stderr); return 2
    prev = "" if a.prev in ("-", "") or not os.path.isfile(a.prev) else a.prev
    if not os.path.isfile(a.img): sys.exit("нет файла: %s" % a.img)
    trans = a.trans or TRANS_SEC[a.kind]
    if a.seconds < trans + 1.0: trans = max(0.4, a.seconds - 1.0)
    tmp = tempfile.mkdtemp(prefix="fx8_")
    try:
        total, tf = render_frames(prev, a.img, tmp, a.kind, a.seconds, trans, a.zoom)
        cmd = [a.ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "f_%05d.jpg"), "-an", "-t", "%.3f" % a.seconds, "-c:v", "libx264", "-preset", "veryfast", "-crf", os.environ.get("VIDEORYAD_CRF", "16"), "-pix_fmt", "yuv420p", a.out]
        r = subprocess.run(cmd, capture_output=True, text=True); ok = r.returncode == 0 and os.path.isfile(a.out) and os.path.getsize(a.out) > 0
        print(("готово: %s (приём «%s» %.1f с из %.1f с сцены)" % (a.out, a.kind, tf / float(FPS), a.seconds)) if ok else ("FAIL\n" + r.stderr[-700:])); return 0 if ok else 1
    finally: shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__":
    sys.exit(main() or 0)
