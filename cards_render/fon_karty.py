#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПОДЛОЖКА КАРТОЧКИ — ЗАТЕМНЁННОЕ ТЕМАТИЧЕСКОЕ ФОТО ВМЕСТО ГОЛОЙ ЗАЛИВКИ (его слово 27.12.2026):
«вся графика должна проходить на фоне тематических изображений, а не просто цвет… фото затемнённое,
еле узнаваемое, но чтобы было понятно: Зеленский, Верховная Рада, Путин, карта Украины» — и новые виды,
и старые, «чтобы не на сыром голом экране крутились».

ДВЕ ПОЛОВИНЫ:
  1) НА МАШИНЕ (card_put.py): vybrat_istochnik() — откуда брать фото под ЭТУ сцену:
       а) персона из БАЗА/ПЕРСОНЫ, чья фамилия звучит в тексте сцены;
       б) иначе ближайший ЖИВОЙ кадр ролика (images/scene_NNN.jpg соседней не-карточной сцены) — он по теме;
       в) иначе ничего — карточка идёт на палитре, как раньше.
     podgotovit() — кроп под 1920×1080, затемнение до ~22 %, размытие, виньетка → cards/photo/fon_NNN.jpg;
     путь ложится в kwargs["fon"], cards_cloud везёт файл в облако как любое фото карточки.
  2) В ОБЛАКЕ (render_cards.py): vklyuchit() подменяет PIL.Image.new — когда вид создаёт ТЁМНЫЙ полнокадровый
     холст (заливка палитры), вместо него подставляется подложка; прозрачные слои и светлая «бумага» не трогаются.
     ustanovit(path) перед каждой карточкой, sbrosit() после. Выключить: FON_KARTY=0.
"""
import os, re, subprocess, tempfile
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw, ImageStat

W, H = 1920, 1080
BAZA_PERSONY = "/mnt/i/media-library/БАЗА/ПЕРСОНЫ"
TEMNOTA = float(os.environ.get("FON_TEMNOTA", "0.22"))   # доля яркости, которая остаётся
RAZMYTIE = float(os.environ.get("FON_RAZMYTIE", "7"))
_FON = None
_orig_new = Image.new
_vkl = False


def _norm(s):
    return (s or "").lower().replace("ё", "е")


def _kadr_iz_video(path):
    t = tempfile.mktemp(suffix=".jpg")
    subprocess.run(["ffmpeg", "-v", "quiet", "-ss", "1", "-i", path, "-frames:v", "1", "-y", t], check=False)
    return t if os.path.exists(t) else None


def podgotovit(src, dst):
    """Фото → подложка 1920×1080: кроп-заполнение, затемнение, размытие, виньетка. Возвращает dst или None."""
    try:
        p = src
        if src.lower().endswith((".mp4", ".mov", ".webm")):
            p = _kadr_iz_video(src)
            if not p:
                return None
        im = Image.open(p).convert("RGB")
        iw, ih = im.size
        if iw < 400 or ih < 300:
            return None
        k = max(W / iw, H / ih)
        im = im.resize((max(W, int(iw * k) + 1), max(H, int(ih * k) + 1)), Image.LANCZOS)
        x0 = (im.width - W) // 2; y0 = (im.height - H) // 2
        im = im.crop((x0, y0, x0 + W, y0 + H))
        im = im.filter(ImageFilter.GaussianBlur(RAZMYTIE))
        # ЯРКОСТЬ ПОДЛОЖКИ — ПО ЦЕЛИ, А НЕ ПО ОДНОМУ МНОЖИТЕЛЮ НА ВСЕХ (29.12.2026, два
        # живых случая разом: сц.81 (mv-2912-2) — яркий кадр с брендингом мероприятия
        # ПЕРЕЖИЛ ×0,22, логотип остался читаем; сц.10 (mv-2912-2) — и так тёмный ночной
        # кадр после того же ×0,22 ушёл в сплошной почти-чёрный, «подложка смазана,
        # читаемости нет». Один множитель не годится на оба случая — берём ЦЕЛЕВУЮ
        # среднюю яркость результата (от неё и зависит, виден лого или нет), множитель
        # считаем под конкретное фото, в обе стороны от TEMNOTA.
        try:
            _serost = ImageStat.Stat(im.convert("L")).mean[0]
        except Exception:
            _serost = 255.0 * TEMNOTA
        _cel = float(os.environ.get("FON_YARKOST_CEL", "32"))      # целевая средняя яркость 0..255
        _k = _cel / max(_serost, 1.0)
        _k = max(0.08, min(_k, 1.0))        # не светлее оригинала, не темнее почти-чёрного
        im = ImageEnhance.Brightness(im).enhance(_k)
        im = ImageEnhance.Color(im).enhance(0.55)
        # виньетка — края ещё темнее, чтобы текст у краёв читался
        mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
        d.ellipse([-W * 0.25, -H * 0.35, W * 1.25, H * 1.35], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(220))
        temn = Image.new("RGB", (W, H), (6, 7, 9))
        im = Image.composite(im, temn, mask)
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        im.save(dst, "JPEG", quality=88)
        return dst
    except Exception:
        return None


def _persony():
    try:
        return [d for d in os.listdir(BAZA_PERSONY) if os.path.isdir(os.path.join(BAZA_PERSONY, d))]
    except OSError:
        return []


def _luchshee_foto(papka):
    try:
        fs = [os.path.join(papka, f) for f in os.listdir(papka) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
        fs.sort(key=lambda f: os.path.getsize(f), reverse=True)
        return fs[0] if fs else None
    except OSError:
        return None


def vybrat_istochnik(scenes_path, sid, text):
    """Путь к фото/видео под подложку сцены sid, либо None."""
    t = _norm(text)
    # а) персона из базы: основа имени папки (первые 5 букв первого слова) встречается в тексте
    for d in _persony():
        osnova = _norm(d.split("-")[0])[:5]
        if len(osnova) >= 4 and re.search(r"\b" + re.escape(osnova), t):
            f = _luchshee_foto(os.path.join(BAZA_PERSONY, d))
            if f:
                return f
    # б) ближайший живой кадр ролика
    try:
        import json
        d = json.load(open(scenes_path, encoding="utf-8"))
        sc = d.get("scenes") if isinstance(d, dict) else d
        root = os.path.dirname(os.path.abspath(scenes_path))
        zhivye = sorted(
            (abs(int(s.get("id", 0)) - int(sid)), int(s.get("id", 0)))
            for s in sc
            if not str(s.get("source", "")).startswith("card") and int(s.get("id", 0)) != int(sid))
        for _, n in zhivye[:8]:
            for ext in (".jpg", ".png", ".mp4"):
                p = os.path.join(root, "images", "scene_%03d%s" % (n, ext))
                if os.path.exists(p) and os.path.getsize(p) > 60_000:
                    return p
    except Exception:
        pass
    return None


# ───────────── облако: подмена холста ─────────────
def _tyomny(color):
    if color is None:
        return True            # Image.new без цвета — чёрный
    if isinstance(color, str):
        return color.lower() in ("black", "#000", "#000000")
    if isinstance(color, (int, float)):
        return color < 60
    try:
        if len(color) >= 4 and color[3] < 200:
            return False       # прозрачный/полупрозрачный слой — не трогаем
        r, g, b = color[0], color[1], color[2]
        return (0.299 * r + 0.587 * g + 0.114 * b) < 60
    except Exception:
        return False


def _new(mode, size, color=0):
    if _FON is not None and tuple(size) == (W, H) and mode in ("RGB", "RGBA") and _tyomny(color):
        return _FON.convert(mode)
    return _orig_new(mode, size, color) if color is not None else _orig_new(mode, size)


def vklyuchit():
    global _vkl
    if _vkl or os.environ.get("FON_KARTY", "1") == "0":
        return False
    Image.new = _new; _vkl = True
    return True


def ustanovit(path):
    """Подложка для следующей карточки (путь к готовому fon_NNN.jpg). None — сброс."""
    global _FON
    _FON = None
    if path and os.path.isfile(path):
        try:
            im = Image.open(path).convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            _FON = im
        except Exception:
            _FON = None
    return _FON is not None


def sbrosit():
    global _FON
    _FON = None
