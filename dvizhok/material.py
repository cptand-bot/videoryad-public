#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОВЕРКИ РЕАЛЬНЫХ КАДРОВ ДВИЖКА (его слово 15.12.2026: бан md5+phash, дети/площадки, клейма глазами, бренд-кроп).

    python3 material.py prepare                 # 1) бренд-кроп по анкете (crop: "bottom:16") → файл __cut, анкета переписана
                                                # 2) кадры из видео (3 на клип), md5 + phash против бан-листов конвейера → .proverka/ban.json
                                                # 3) листы на осмотр: .proverka/material_sheet.jpg (весь кадр) и material_niz.jpg (нижняя полоса —
                                                #    бегущие строки, логотипы) — показать субагенту listy и посмотреть самому
    python3 material.py verdikt --vse-chisto    # вердикт по листу (дети/площадки, клейма, чужие плашки): чисто
    python3 material.py verdikt --bad "dossier/x.mp4,kadry/r_004.jpg"   # названные файлы — брак (ошибка гейта, пока в анкете)
    python3 material.py check                   # гейт: 0 — бан пуст и вердикт свежий, 1 — нет (зовёт proverka.py)

Что проверяется: все файлы, на которые ссылаются анкета и реплики ВСТУПЛЕНИЯ (kadry/, dossier/, foto/persony/). Кадры тела
из kadry/ уже прошли гейты конвейера (selfcheck/deti) в проекте news-video. Бан и вердикт — ПОФАЙЛЬНО, по отпечатку
содержимого (md5), не по составу всего списка (19.12.2026): правка анкеты, которая добавляет/меняет ОДИН файл, требует
новой проверки только ЭТОГО файла — старые бан-находки и вердикт по не тронутым файлам остаются в силе.
"""
import glob
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ARCHIV = os.environ.get("KINO_ARCHIV", os.path.join(HERE, "archiv"))
PR = os.path.join(HERE, ".proverka")
FRAMES = os.path.join(PR, "frames")
SK_T = os.path.expanduser("~/.claude/skills/news-video/template")
MD5_LIST = os.path.expanduser("~/projects/media-library/.banned_md5.json")
os.makedirs(FRAMES, exist_ok=True)


def ffmpeg():
    for c in ("ffmpeg", os.path.expanduser("~/.local/bin/ffmpeg")):
        try:
            subprocess.run([c, "-version"], capture_output=True, check=True)
            return c
        except Exception:
            continue
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def apath(rel):
    return os.path.join(ARCHIV, rel)


def spisok_failov():
    """[(относительный файл, откуда)] — анкета (все реплики) + kadry реплик вступления"""
    proekt = json.load(open(os.path.join(HERE, "proekt.json"), encoding="utf-8"))
    gran = float(proekt.get("granica", 60.0))
    ank = {}
    if os.path.exists(os.path.join(HERE, "anketa.json")):
        for a in json.load(open(os.path.join(HERE, "anketa.json"), encoding="utf-8")).get("repliki", []):
            ank[int(a["replika"])] = a
    out = {}
    import scenes as S
    for r in proekt["repliki"]:
        rid = int(r["id"])
        a = ank.get(rid) or {}
        ss = a.get("sushchestvitelnye") or []
        if float(r["start_sec"]) < gran and r.get("file") and not ss:
            out.setdefault(r["file"], "реплика %d (материал)" % rid)
        for s in ss:
            for key in ("file",):
                if s.get(key):
                    out.setdefault(s[key], "реплика %d (%s)" % (rid, s.get("tip")))
            for f in s.get("files") or []:
                out.setdefault(f, "реплика %d (%s)" % (rid, s.get("tip")))
            if s.get("tip") == "person" and not s.get("file") and s.get("kto"):
                d_, v = S.persona_file(s["kto"])
                if v:
                    for k in ("video", "foto"):
                        if v.get(k):
                            out.setdefault(v[k], "реплика %d (person %s)" % (rid, s["kto"]))
            if s.get("tip") == "persony":
                for kto in s.get("kto", []):
                    d_, v = S.persona_file(kto)
                    if v and v.get("foto"):
                        out.setdefault(v["foto"], "реплика %d (persony %s)" % (rid, kto))
    return [(f, w) for f, w in out.items() if os.path.exists(apath(f))]


def krop_po_ankete():
    """анкета: {"file": "dossier/x.mp4", "crop": "bottom:16"} → dossier/x__cut.mp4, ключ crop снимается"""
    ap = os.path.join(HERE, "anketa.json")
    if not os.path.exists(ap):
        return
    a = json.load(open(ap, encoding="utf-8"))
    ff = ffmpeg()
    changed = 0
    for e in a.get("repliki", []):
        for s in e.get("sushchestvitelnye") or []:
            cr = s.get("crop")
            if not cr or not s.get("file") or not os.path.exists(apath(s["file"])):
                continue
            side, _, pct_s = cr.partition(":")
            pct_n = float(pct_s or 16)
            pct = pct_n / 100.0
            src = apath(s["file"])
            base, ext = os.path.splitext(s["file"])
            # ИМЯ КЭША ЗАВИСИТ ОТ ПАРАМЕТРОВ КРОПА, НЕ ТОЛЬКО ОТ ИСХОДНИКА
            # (17.12.2026, живой случай usuario-d8): раньше `dst_rel` был
            # всегда `base + "__cut" + ext` вне зависимости от side/pct —
            # смена side (top→bottom) или pct (20→35) на том же исходнике
            # находила уже существующий __cut-файл от ПРЕЖНИХ параметров и
            # тихо отдавала его как есть, не пересчитывая. Теперь side/pct
            # — часть имени, разные параметры = разные файлы, старый
            # просто не найдётся и посчитается заново.
            dst_rel = base + "__cut_%s%g" % (side or "bottom", pct_n) + ext
            dst = apath(dst_rel)
            if not os.path.exists(dst):
                vf = {"bottom": "crop=iw:ih*(1-%.3f):0:0" % pct, "top": "crop=iw:ih*(1-%.3f):0:ih*%.3f" % (pct, pct),
                      "left": "crop=iw*(1-%.3f):ih:iw*%.3f:0" % (pct, pct), "right": "crop=iw*(1-%.3f):ih:0:0" % pct}.get(side, "crop=iw:ih*(1-%.3f):0:0" % pct)
                if ext.lower() in (".mp4", ".mov", ".webm"):
                    subprocess.run([ff, "-v", "error", "-y", "-i", src, "-vf", vf + ",scale=trunc(iw/2)*2:trunc(ih/2)*2", "-an",
                                    "-c:v", "libx264", "-crf", "18", "-preset", "fast", dst], check=True)
                else:
                    from PIL import Image
                    im = Image.open(src)
                    w, h = im.size
                    box = {"bottom": (0, 0, w, int(h * (1 - pct))), "top": (0, int(h * pct), w, h),
                           "left": (int(w * pct), 0, w, h), "right": (0, 0, int(w * (1 - pct)), h)}.get(side, (0, 0, w, int(h * (1 - pct))))
                    im.crop(box).save(dst, quality=94)
            s["file"] = dst_rel
            s.pop("crop", None)
            changed += 1
    if changed:
        json.dump(a, open(ap, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("бренд-кроп: %d файлов срезано по анкете, ссылки переписаны на __cut" % changed)


def kadry_iz(rel):
    """кадры файла для phash/листа: видео → 3 кадра (10/50/90 %), картинка → она сама"""
    src = apath(rel)
    if not rel.lower().endswith((".mp4", ".mov", ".webm", ".m4v")):
        return [src]
    tag = hashlib.md5(rel.encode()).hexdigest()[:10]
    outs = sorted(glob.glob(os.path.join(FRAMES, tag + "_*.jpg")))
    if len(outs) == 3:
        return outs
    ff = ffmpeg()
    try:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                 capture_output=True, text=True).stdout.strip() or 3)
    except Exception:
        d = 3.0
    outs = []
    for i, k in enumerate((0.1, 0.5, 0.9)):
        o = os.path.join(FRAMES, "%s_%d.jpg" % (tag, i))
        subprocess.run([ff, "-v", "error", "-y", "-ss", "%.2f" % (d * k), "-i", src, "-frames:v", "1", "-vf", "scale=960:-2", o],
                       capture_output=True)
        if os.path.exists(o):
            outs.append(o)
    return outs


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def banned_md5():
    if not os.path.exists(MD5_LIST):
        return {}
    d = json.load(open(MD5_LIST, encoding="utf-8"))
    today = time.strftime("%Y-%m-%d")
    return {k: v for k, v in d.items() if not (isinstance(v, dict) and v.get("until") and v["until"] < today)}


def proverit_bany(files):
    """md5 + phash против бан-листов конвейера → список находок"""
    nahodki = []
    bl = banned_md5()
    PH = None
    if os.path.exists(os.path.join(SK_T, "phash_ban.py")):
        sys.path.insert(0, SK_T)
        try:
            import phash_ban as PH
        except Exception as e:
            print("phash_ban недоступен:", e)
            PH = None
    banned_ph = PH.load_banned_phash("dvizhok") if PH else set()
    for rel, who in files:
        p = apath(rel)
        m = md5_of(p)
        if m in bl:
            nahodki.append((rel, who, "БАН md5: %s" % (bl[m].get("reason") if isinstance(bl[m], dict) else "")))
            continue
        if PH and banned_ph:
            for fr in kadry_iz(rel):
                try:
                    da, best, dist = PH.phash_banned(fr, banned_ph, "dvizhok")
                except Exception:
                    da = False
                if da:
                    nahodki.append((rel, who, "БАН по отпечатку (расстояние %s)" % dist))
                    break
    return nahodki, len(bl), len(banned_ph)


def listy(files):
    from PIL import Image, ImageDraw
    tiles, strips = [], []
    for rel, who in files:
        for fr in kadry_iz(rel):
            try:
                im = Image.open(fr).convert("RGB")
            except Exception:
                continue
            tiles.append((im, "%s · %s" % (os.path.basename(rel)[:28], who[:26])))
    W, H = 400, 225
    cols = 4
    rows = max(1, (len(tiles) + cols - 1) // cols)
    sh = Image.new("RGB", (cols * W, rows * (H + 22)), (18, 18, 18))
    niz = Image.new("RGB", (cols * W, rows * (int(H * 0.25) + 22)), (18, 18, 18))
    d = ImageDraw.Draw(sh)
    dn = ImageDraw.Draw(niz)
    try:
        from PIL import ImageFont
        fnt = ImageFont.truetype(os.path.join(HERE, "fonts", "Arimo-Bold.ttf"), 15)
    except Exception:
        fnt = None
    for i, (im, lab) in enumerate(tiles):
        x, y = (i % cols) * W, (i // cols) * (H + 22)
        t = im.resize((W, H))
        sh.paste(t, (x, y + 22))
        d.text((x + 4, y + 3), lab, fill=(255, 230, 0), font=fnt)
        yn = (i // cols) * (int(H * 0.25) + 22)
        niz.paste(t.crop((0, int(H * 0.75), W, H)), (x, yn + 22))
        dn.text((x + 4, yn + 3), lab, fill=(255, 230, 0), font=fnt)
    sh.save(os.path.join(PR, "material_sheet.jpg"), quality=86)
    niz.save(os.path.join(PR, "material_niz.jpg"), quality=86)
    return len(tiles)


def _otpechatki(files):
    """{относительный файл: md5 содержимого} — ПО СОДЕРЖИМОМУ, не по составу списка целиком
    (19.12.2026, его слово, зло: «правка одной сцены/карточки не должна заставлять
    пересматривать всё с нуля» — живой случай: раньше один общий sostav_hash от СПИСКА ИМЁН
    менялся при добавлении ХОТЬ ОДНОГО нового файла и сбрасывал бан/вердикт для ВСЕХ файлов
    разом, включая давно и честно просмотренные без единой правки. Тот же класс бага и то
    же лекарство, что в kadry_sverka.py этим же вечером — отпечаток по содержимому, храним
    ПОФАЙЛЬНО, новая/изменённая правка затрагивает только свои файлы, не весь комплект)."""
    return {f: md5_of(apath(f)) for f, _ in files}


def _nuzhno_proverit(files, zapis):
    """файлы из текущего списка, которых нет в уже записанных отпечатках или чьё содержимое
    разошлось — то, что РЕАЛЬНО требует новой проверки; остальное уже учтено, второй раз не
    трогаем."""
    old = (zapis or {}).get("отпечатки") or {}
    cur = _otpechatki(files)
    return {f: h for f, h in cur.items() if old.get(f) != h}


def cmd_prepare():
    krop_po_ankete()
    files = spisok_failov()
    bp = os.path.join(PR, "ban.json")
    stary = json.load(open(bp, encoding="utf-8")) if os.path.exists(bp) else {}
    novye = _nuzhno_proverit(files, stary)
    if novye:
        nah_novye, n_md5, n_ph = proverit_bany([(f, w) for f, w in files if f in novye])
    else:
        nah_novye, n_md5, n_ph = [], 0, 0
    n = listy(files)
    # сливаем: старые находки по файлам, которые остались в текущем списке и не менялись,
    # + свежие находки только по новым/изменившимся
    cur_files = {f for f, _ in files}
    nah_stary = [rec for rec in (stary.get("ban") or []) if rec[0] in cur_files and rec[0] not in novye]
    nah = nah_stary + nah_novye
    json.dump({"отпечатки": _otpechatki(files), "files": [f for f, _ in files], "ban": nah,
               "ts": time.strftime("%Y-%m-%d %H:%M")},
              open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("материал: файлов %d (новых/изменившихся %d) · кадров на листе %d · бан-лист md5 %d · отпечатков %d"
          % (len(files), len(novye), n, n_md5, n_ph))
    for rel, who, why in nah:
        print("ОШИБКА · %s (%s): %s" % (rel, who, why))
    print("ЛИСТЫ: %s (весь кадр: дети/площадки, клейма, чужая графика) и %s (нижняя полоса: бегущие строки, логотипы)"
          % (os.path.join(PR, "material_sheet.jpg"), os.path.join(PR, "material_niz.jpg")))
    print("ДАЛЬШЕ: субагент listy смотрит оба листа → python3 material.py verdikt --vse-chisto | --bad \"файл,файл\"")
    return 1 if nah else 0


def cmd_verdikt(args):
    files = spisok_failov()
    bad = []
    if "--bad" in args:
        bad = [x.strip() for x in args[args.index("--bad") + 1].split(",") if x.strip()]
    elif "--vse-chisto" not in args:
        print("нужно --vse-chisto или --bad \"файл,файл\"")
        return 1
    vp = os.path.join(PR, "verdikt.json")
    stary = json.load(open(vp, encoding="utf-8")) if os.path.exists(vp) else {}
    cur_files = {f for f, _ in files}
    # старый брак остаётся в силе для файлов, которые всё ещё в списке и не менялись;
    # для новых/изменившихся — то, что сказали СЕЙЧАС (bad из аргументов)
    novye = _nuzhno_proverit(files, stary)
    bad_stary = [b for b in (stary.get("bad") or []) if b in cur_files and b not in novye]
    bad_all = sorted(set(bad_stary) | set(bad))
    json.dump({"отпечатки": _otpechatki(files), "bad": bad_all, "ts": time.strftime("%Y-%m-%d %H:%M")},
              open(vp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("вердикт записан: %s" % ("чисто" if not bad_all else "брак: " + ", ".join(bad_all)))
    return 0


def check():
    """→ (ошибки[], заметки[]) для proverka.py"""
    err, note = [], []
    files = spisok_failov()
    bp = os.path.join(PR, "ban.json")
    vp = os.path.join(PR, "verdikt.json")
    ban_zapis = json.load(open(bp, encoding="utf-8")) if os.path.exists(bp) else {}
    if _nuzhno_proverit(files, ban_zapis):
        err.append("материал не проверен на баны (есть новые/изменившиеся файлы) → python3 material.py prepare")
    else:
        for rel, who, why in ban_zapis.get("ban", []):
            err.append("%s (%s): %s → замени файл в анкете" % (rel, who, why))
    ver_zapis = json.load(open(vp, encoding="utf-8")) if os.path.exists(vp) else {}
    if _nuzhno_proverit(files, ver_zapis):
        err.append("лист материала не осмотрен (дети/площадки, клейма, чужие плашки) → листы в .proverka/, затем material.py verdikt")
    else:
        for b in ver_zapis.get("bad", []):
            if any(b == f for f, _ in files):
                err.append("файл %s помечен браком на осмотре, но ещё стоит в анкете → замени" % b)
    return err, note


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "prepare"
    if cmd == "prepare":
        sys.exit(cmd_prepare())
    if cmd == "verdikt":
        sys.exit(cmd_verdikt(sys.argv[2:]))
    if cmd == "check":
        e, n = check()
        print("\n".join(e) or "материал: чисто")
        sys.exit(1 if e else 0)
