#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДАШБОРД ПЕРВОЙ МИНУТЫ — СВОЙ НА КАЖДУЮ ТЕМУ (16.12.2026, его слово).

    python3 minuta_dash.py <dvizhok-папка темы> [--port 8830]

Его слово: «странно смотрится, что дашборд первой минуты один на всех —
у каждой темы должен быть СВОЙ дашборд первой минуты и свой на остальную
часть, а не один на всех». Поэтому — как `review.py`: один проект, один
процесс, свой порт (первый свободный от запрошенного, как у review.py).
Поднимай сразу после `dvizhok.sh <проект> podgotovka`, на каждую тему
отдельно.

Только смотреть — без кнопок (его же слово: «я буду по сценам говорить,
сцена номер один, прямо вкладке»). На плитке — номер реплики, его и
называть вкладке напрямую.

Источник — живой `<dvizhok>/anketa.json` и `<dvizhok>/proekt.json` ОДНОЙ
переданной темы. Ничего не рендерит и не правит анкету.
"""
import argparse
import html
import http.server
import json
import os
import socketserver
import subprocess
import sys

CACHE = "/tmp/minuta-dash-cache"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import palitra
    CH_COLOR = {ch: palitra.KANALY[ch]["dash"] for ch in palitra.KANALY}
except Exception:
    CH_COLOR = {}


def читать(путь, умолч):
    try:
        return json.load(open(путь, encoding="utf-8"))
    except Exception:
        return умолч


_PERS_CACHE = {}


def персона_фото(dv, kto):
    """Та же логика, что scenes.persona_file()/persony() у самого движка:
    фамилия → первый файл (видео приоритетнее фото) в archiv/foto/persony/<Фамилия>/.
    Своя копия, чтобы не тащить весь dvizhok-модуль в лёгкий дашборд."""
    if not kto:
        return None
    base = os.path.join(dv, "archiv", "foto", "persony")
    if base not in _PERS_CACHE:
        pers = {}
        if os.path.isdir(base):
            for d in sorted(os.listdir(base)):
                try:
                    fs = sorted(os.listdir(os.path.join(base, d)))
                except OSError:
                    continue
                vid = [f for f in fs if f.lower().endswith((".mp4", ".mov"))]
                pic = [f for f in fs if f.lower().endswith((".jpg", ".jpeg", ".png"))]
                pers[d] = (os.path.join("foto", "persony", d, (vid or pic)[0])
                           if (vid or pic) else None)
        _PERS_CACHE[base] = pers
    key = kto.upper().replace("Ё", "Е").split()[-1]
    for d, f in _PERS_CACHE[base].items():
        dd = d.upper().replace("Ё", "Е").replace("-БЫВШИЙ", "")
        if f and (key in dd or dd in key):
            return f
    return None


def миниатюра(dv, relpath):
    """Кэшированный jpg-превью файла archiv/<relpath>. Видео — кадр на 0.3 с,
    фото — просто пережатое. Файла нет/битый — None (плитка без картинки)."""
    src = os.path.join(dv, "archiv", relpath)
    if not os.path.isfile(src):
        return None
    key = os.path.join(dv, relpath).replace("/", "_").replace(" ", "_")
    os.makedirs(CACHE, exist_ok=True)
    out = os.path.join(CACHE, key + ".jpg")
    if os.path.isfile(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        return out
    ext = os.path.splitext(src)[1].lower()
    try:
        if ext in (".mp4", ".mov", ".webm", ".mkv", ".avi"):
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "0.3", "-i", src, "-frames:v", "1",
                 "-vf", "scale=320:-1", out],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=20)
        else:
            from PIL import Image
            im = Image.open(src).convert("RGB")
            im.thumbnail((320, 320 * 9 // 16 + 160))
            im.save(out, quality=82)
    except Exception:
        return None
    return out if os.path.isfile(out) else None


CSS = """
body{background:#111;color:#eee;font-family:system-ui,sans-serif;margin:0;padding:16px}
h1{font-size:18px;margin:0 0 4px}
.sub{color:#999;font-size:12px;margin-bottom:16px}
.ryad{display:flex;flex-wrap:wrap;gap:8px}
.plitka{width:200px;border:2px solid #333;border-radius:6px;background:#1a1a1a;padding:6px;font-size:12px}
.plitka img{width:100%;height:112px;object-fit:cover;border-radius:4px;display:block;background:#000}
.plitka .nomer{display:inline-block;background:#e0b33a;color:#111;font-weight:700;border-radius:3px;padding:1px 6px;font-size:12px;margin:4px 4px 4px 0}
.plitka .tip{display:inline-block;background:#333;color:#ccc;border-radius:3px;padding:1px 5px;font-size:10px;margin:4px 0}
.plitka .txt{color:#ccc;max-height:48px;overflow:hidden}
.plitka .kto{color:#fff;font-weight:600}
.pusto{color:#777;font-size:11px;padding:30px 0}
.klip{width:360px;border:2px solid #333;border-radius:6px;background:#1a1a1a;padding:10px;font-size:13px}
.klip video{width:100%;border-radius:4px;background:#000;display:block}
.klip .nomer{display:inline-block;background:#e0b33a;color:#111;font-weight:700;border-radius:3px;padding:1px 8px;font-size:13px;margin:8px 0 4px}
.klip .txt{color:#ccc;margin-top:4px}
.filmstrip{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 2px}
.filmstrip .kadrik{position:relative;flex:0 0 auto;width:160px}
.filmstrip .kadrik img{width:160px;height:100px;object-fit:cover;border-radius:4px;display:block;background:#000;border:1px solid #333}
.filmstrip .kadrik .n{position:absolute;top:3px;left:3px;background:#000c;color:#e0b33a;font-weight:700;font-size:12px;border-radius:3px;padding:1px 6px;white-space:nowrap}
.filmstrip .kadrik .tip{display:block;color:#999;font-size:11px;text-align:center;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.net{color:#e05a3a;font-size:12px;padding:40px 0;max-width:600px}
"""


def page(dv):
    ank = читать(os.path.join(dv, "anketa.json"), {}) or {}
    proekt = читать(os.path.join(dv, "proekt.json"), {}) or {}
    channel = proekt.get("channel") or "—"
    name = proekt.get("name") or os.path.basename(os.path.dirname(dv))
    acc, bg = CH_COLOR.get(channel, ("#555", "#2a2a2a"))
    P = ['<!doctype html><meta charset="utf-8">',
         '<title>Первая минута — %s</title>' % html.escape(name),
         '<style>%s</style>' % CSS,
         '<h1 style="color:%s">ПЕРВАЯ МИНУТА — %s</h1>' % (html.escape(acc), html.escape(name))]
    od = output_dir(name)
    if od:
        clips_html = clips_page(dv, proekt, od)
        if clips_html:
            P.append('<div class="sub">%s · готовые куски вступления, обновляется при перезагрузке страницы · '
                      'жмёшь ▶ на реплике — проигрывается ровно этот кусок, как в ролике</div>'
                      % html.escape(channel))
            P.append('<div class="ryad">%s</div>' % clips_html)
            return "".join(P)
    P.append('<div class="net">готовых кусков ролика ещё нет (жду рендер %s) — '
             'это не анкета и не превью, здесь будет видео, как только облако его досчитает</div>'
             % html.escape(name))
    return "".join(P)


def page_anketa(dv):
    """Старый вид — только анкета текстом, без видео. Оставлен для
    отладки (python3 minuta_dash.py ... и зайти на /anketa), основной
    просмотр теперь — page() с реальными кусками."""
    ank = читать(os.path.join(dv, "anketa.json"), {}) or {}
    proekt = читать(os.path.join(dv, "proekt.json"), {}) or {}
    channel = proekt.get("channel") or "—"
    name = proekt.get("name") or os.path.basename(os.path.dirname(dv))
    acc, bg = CH_COLOR.get(channel, ("#555", "#2a2a2a"))
    P = ['<!doctype html><meta charset="utf-8">',
         '<title>Первая минута — %s (анкета)</title>' % html.escape(name),
         '<style>%s</style>' % CSS,
         '<h1 style="color:%s">ПЕРВАЯ МИНУТА — %s (анкета)</h1>' % (html.escape(acc), html.escape(name)),
         '<div class="sub">%s · обновляется при перезагрузке страницы · '
         'ничего здесь не блокирует работу над остальной частью видео · '
         'номер на плитке = номер реплики, говоришь его вкладке напрямую</div>'
         % html.escape(channel)]
    repliki = ank.get("repliki") or []
    # ТОЛЬКО ПЕРВАЯ МИНУТА, БЕЗ ТЕЛА (16.12.2026, живой случай — анкета
    # движка держит все реплики (1-70), включая реплики ТЕЛА за granica
    # (пустые — для них анкету никто не обязан заполнять, тело идёт
    # обычным конвейером). Без фильтра дашборд показывал кучу пустых
    # плиток из тела вперемешку со вступлением. `render` и так берёт
    # только сцены до granica — дашборд обязан показывать ровно то же.
    _gran = proekt.get("granica")
    if isinstance(_gran, (int, float)):
        _starts = {int(r["id"]): float(r.get("start_sec", 0))
                   for r in (proekt.get("repliki") or []) if "id" in r}
        repliki = [r for r in repliki
                   if _starts.get(int(r.get("replika", -1)), 0) < _gran]
    P.append('<div class="ryad">')
    плиток = 0
    for rep in repliki:
        rid = rep.get("replika")
        сущ = rep.get("sushchestvitelnye") or []
        for s in сущ:
            плиток += 1
            # 16.12 ИСПРАВЛЕНИЕ ОШИБКИ ТОГО ЖЕ ДНЯ: откат на rep["material"]
            # был НЕВЕРЕН — усуario-a2 проверила код рендера (scenes.py
            # plan_po_tipu/plan_po_materialu): material НИКОГДА не читается
            # рендером, это мёртвое поле. Откат на него показывал картинки,
            # которых в готовом видео нет и не будет — пользователь поймал
            # как «повтор одной фотографии», а это была ложная тревога от
            # моего же первого фикса. Настоящий рендер для person без
            # явного file идёт в базу archiv/foto/persony/<Фамилия> — здесь
            # повторяем ту же логику, чтобы плитка показывала ПРАВДУ.
            fl = s.get("file")
            if not fl and s.get("tip") == "person":
                fl = персона_фото(dv, s.get("kto"))
            img_html = '<img src="/img?f=%s" loading="lazy">' % html.escape(fl, quote=True) if fl else ""
            kto = s.get("kto") or s.get("nazvanie") or s.get("tekst") or s.get("slovo") or ""
            P.append(
                '<div class="plitka">%s'
                '<div><span class="nomer">реплика %s</span>'
                '<span class="tip">%s</span></div><div class="kto">%s</div>'
                '<div class="txt">%s</div></div>' % (
                    img_html, html.escape(str(rid)),
                    html.escape(s.get("tip") or "?"), html.escape(str(kto)),
                    html.escape(rep.get("text") or "")))
    if плиток == 0:
        P.append('<div class="pusto">анкета ещё пустая — заполни dvizhok/anketa.json</div>')
    P.append('</div>')
    return "".join(P)


def миниатюра_plan(od, sid):
    """Кадр на 0.3 с из уже отрендеренного plan_NN.mp4 — постер перед кнопкой
    play, тем же кэшем, что миниатюра() у материала."""
    src = os.path.join(od, "plan_%s.mp4" % sid)
    if not os.path.isfile(src):
        return None
    os.makedirs(CACHE, exist_ok=True)
    out = os.path.join(CACHE, ("plan_" + sid + "_" + od.replace("/", "_")) + ".jpg")
    if os.path.isfile(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        return out
    try:
        subprocess.run(["ffmpeg", "-y", "-ss", "0.3", "-i", src, "-frames:v", "1",
                        "-vf", "scale=320:-1", out],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except Exception:
        return None
    return out if os.path.isfile(out) else None


def миниатюра_plan_kadr(od, sid, t):
    """Кадр из уже отрендеренного plan_NN.mp4 НА КОНКРЕТНОЙ СЕКУНДЕ t —
    постер для одного «кадра» внутри реплики (18.12.2026, его прямое слово:
    «нужно, чтобы я мог сказать — реплика 1, кадр 2, поменять» — без этого
    на плитке видно только ПЕРВУЮ секунду всей реплики, а она может
    держать 2-4 разных плана подряд)."""
    src = os.path.join(od, "plan_%s.mp4" % sid)
    if not os.path.isfile(src):
        return None
    os.makedirs(CACHE, exist_ok=True)
    key = "plan_%s_%s_%.2f" % (sid, od.replace("/", "_"), max(0.0, t))
    out = os.path.join(CACHE, key + ".jpg")
    if os.path.isfile(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        return out
    try:
        subprocess.run(["ffmpeg", "-y", "-ss", "%.2f" % max(0.0, t), "-i", src, "-frames:v", "1",
                        "-vf", "scale=320:-1", out],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except Exception:
        return None
    return out if os.path.isfile(out) else None


_SCENES_MOD = None


def planы_repliki_bezopasno(dv, r):
    """[(t0_в_реплике, tip)] реплики — тем же кодом, что рендер (`scenes.plany_repliki`),
    но БЕЗ самого рендера: функции плана не вызываются, нужны только метки времени
    и тип для подписи кадра. Падение/нет scenes.py в папке — пустой список, плитка
    тогда просто без филмстрипа (не валим дашборд целиком)."""
    global _SCENES_MOD
    try:
        if _SCENES_MOD is None:
            import importlib
            sys.path.insert(0, dv)
            _SCENES_MOD = importlib.import_module("scenes")
        S = _SCENES_MOD
        anketa = читать(os.path.join(dv, "anketa.json"), {}) or {}
        S.ANKETA = {int(rr["replika"]): rr for rr in anketa.get("repliki") or []}
        tipy_by_slovo = {}
        a = S.ANKETA.get(int(r["id"]))
        for s in (a or {}).get("sushchestvitelnye", []):
            tipy_by_slovo[id(s)] = s.get("tip", "?")
        out = []
        ss = S.tipy(a)
        n_ok = [s for s in ss if s.get("tip") != "number"]
        pl = S.plany_repliki(r)
        # plany_repliki не отдаёт тип напрямую — сопоставляем по порядку by
        # номер плана by номер нужного (после авто-разреза планов может стать
        # больше узлов анкеты: лишним подписываем "скачок").
        for i, (t0, fn, snd) in enumerate(pl):
            tip = n_ok[i].get("tip") if i < len(n_ok) else "скачок"
            out.append((t0, tip))
        return out
    except Exception:
        return []


def output_dir(name):
    """Папка `<проект>-dvizhok` с готовыми plan_NN.mp4 — СОСЕД папки проекта
    в ~/projects, не внутри клона трубы (там только код и archiv/media.tgz)."""
    if not name:
        return None
    cand = os.path.expanduser(os.path.join("~/projects", name + "-dvizhok"))
    return cand if os.path.isdir(cand) else None


def clips_page(dv, proekt, od):
    """НАСТОЯЩИЙ ПРОСМОТР — кнопка на реплику проигрывает ровно тот кусок,
    который реально войдёт в ролик (17.12.2026, его прямое слово: анкета
    текстом не годится, нужно видео, которое можно нажать и прокрутить).
    Источник — уже отрендеренные `plan_NN.mp4` в `<проект>-dvizhok/`, по сиду
    из `timing.json` (один сид может держать 2-3 реплики подряд — тогда на
    них один плеер и у каждой кнопки свой сдвиг по времени внутри него)."""
    name = proekt.get("name") or ""
    gran = proekt.get("granica")
    rep_full = {r["id"]: r for r in proekt.get("repliki") or []}
    starts = {r["id"]: (float(r["start_sec"]), float(r["duration_sec"]), r.get("text", ""))
              for r in proekt.get("repliki") or []}
    timing = читать(os.path.join(dv, "timing.json"), {}) or {}
    groups = []  # (sid, [replika_id,...])
    for s in timing.get("scenes") or []:
        reps = s.get("repliki") or []
        if reps and gran is not None and all(starts.get(r, (0,))[0] < gran for r in reps):
            groups.append((s["id"], reps))
    groups.sort(key=lambda g: g[0])
    P = []
    for sid, reps in groups:
        clip = os.path.join(od, "plan_%s.mp4" % sid)
        if not os.path.isfile(clip):
            continue
        g0 = starts[reps[0]][0]
        # ВЕРХНЮЮ АФИШУ (постер на 0.3с всего ролика сида) СНЯЛИ (18.12.2026,
        # его прямое слово «зачем ещё эти картинки сверху» — дублировала
        # филмстрип ниже, только мельче и без номера). Плеер остаётся один.
        P.append('<div class="klip">'
                  '<video controls preload="metadata" '
                  'id="v%s" src="/clip?sid=%s"></video>'
                  % (html.escape(sid), html.escape(sid)))
        for rid in reps:
            t0, dur, text = starts[rid]
            P.append(
                '<div class="nomer" style="cursor:pointer" '
                'onclick="var v=document.getElementById(\'v%s\');v.currentTime=%.2f;v.play();">'
                '▶ реплика %s</div>'
                % (html.escape(sid), t0 - g0, html.escape(str(rid))))
            # ФИЛМСТРИП ВСЕХ ПЛАНОВ РЕПЛИКИ, НУМЕРОВАННЫЙ (18.12.2026, его
            # прямое слово: «реплика 1, кадр 2» — должен быть виден каждый
            # кусок реплики отдельно, не только первая секунда всей склейки).
            r_full = rep_full.get(rid)
            kadry = planы_repliki_bezopasno(dv, r_full) if r_full else []
            if kadry:
                row = ['<div class="filmstrip">']
                n_kadry = len(kadry)
                for i, (t_in_rep, tip) in enumerate(kadry):
                    t_next = kadry[i + 1][0] if i + 1 < n_kadry else dur
                    # КАДР БЕРЁМ НЕ В САМЫЙ МОМЕНТ СМЕНЫ, А НЕМНОГО ПОЗЖЕ
                    # (18.12.2026, его слово «в тумане, не вижу, что там») —
                    # на самом стыке ещё идёт выезд/затухание предыдущего
                    # плана, кадр читается смазанным. Берём +0.5с (или
                    # середину, если планы чаще) — там анимация уже осела.
                    t_show = t_in_rep + min(0.5, max(0.15, (t_next - t_in_rep) / 2))
                    t_abs_show = t0 - g0 + t_show
                    t_abs_play = t0 - g0 + t_in_rep
                    # ДЛИТЕЛЬНОСТЬ ПОД НОМЕРОМ (18.12.2026, его слово: «сделай
                    # под ID 1,2,3,4 сколько продолжительность, время») —
                    # сколько реально держится ИМЕННО этот план, не вся
                    # реплика целиком.
                    dlit = max(0.0, t_next - t_in_rep)
                    row.append(
                        '<div class="kadrik" style="cursor:pointer" '
                        'onclick="var v=document.getElementById(\'v%s\');v.currentTime=%.2f;v.play();">'
                        '<img src="/planframe?sid=%s&t=%.2f" loading="lazy">'
                        '<span class="n">%d · %.1fс</span><span class="tip">%s</span></div>'
                        % (html.escape(sid), t_abs_play, html.escape(sid), t_abs_show, i + 1, dlit, html.escape(tip)))
                row.append('</div>')
                P.append("".join(row))
            P.append('<div class="txt">%s</div>' % html.escape(text))
        P.append('</div>')
    return "".join(P)


def make_handler(dv):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            # «/index.html» — тот же вид, что «/»: только чтобы notify.sh
            # (ветка упаковки, ждёт имя файла страницы с хотя бы одним
            # <img>) мог проверить и дать живую ссылку пользователю.
            if self.path == "/" or self.path.startswith("/?") \
                    or self.path == "/index.html" or self.path.startswith("/index.html?"):
                body = page(dv).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/anketa"):
                body = page_anketa(dv).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/clip"):
                import urllib.parse as up
                qs = up.parse_qs(up.urlparse(self.path).query)
                sid = (qs.get("sid") or [""])[0]
                proekt = читать(os.path.join(dv, "proekt.json"), {}) or {}
                od = output_dir(proekt.get("name") or "")
                path = os.path.join(od, "plan_%s.mp4" % sid) if od and sid else None
                if not path or not os.path.isfile(path):
                    self.send_response(404)
                    self.end_headers()
                    return
                data = open(path, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if self.path.startswith("/img"):
                import urllib.parse as up
                qs = up.parse_qs(up.urlparse(self.path).query)
                plan = (qs.get("plan") or [""])[0]
                if plan:
                    proekt = читать(os.path.join(dv, "proekt.json"), {}) or {}
                    od = output_dir(proekt.get("name") or "")
                    thumb = миниатюра_plan(od, plan) if od else None
                else:
                    relpath = (qs.get("f") or [""])[0]
                    thumb = миниатюра(dv, relpath)
                if not thumb:
                    self.send_response(404)
                    self.end_headers()
                    return
                data = open(thumb, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if self.path.startswith("/planframe"):
                # ОДИН КАДР ВНУТРИ РЕПЛИКИ, ПО НОМЕРУ (18.12.2026, его слово:
                # «реплика 1, кадр 2» — должен быть виден филмстрип всех
                # планов реплики, не только первая секунда).
                import urllib.parse as up
                qs = up.parse_qs(up.urlparse(self.path).query)
                sid = (qs.get("sid") or [""])[0]
                try:
                    t = float((qs.get("t") or ["0"])[0])
                except ValueError:
                    t = 0.0
                proekt = читать(os.path.join(dv, "proekt.json"), {}) or {}
                od = output_dir(proekt.get("name") or "")
                thumb = миниатюра_plan_kadr(od, sid, t) if od and sid else None
                if not thumb:
                    self.send_response(404)
                    self.end_headers()
                    return
                data = open(thumb, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_response(404)
            self.end_headers()
    return Handler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dvizhok", help="папка dvizhok темы (там anketa.json)")
    ap.add_argument("--port", type=int, default=8830)
    a = ap.parse_args()
    dv = os.path.abspath(a.dvizhok)
    if not os.path.isfile(os.path.join(dv, "anketa.json")):
        sys.exit("нет anketa.json в %s — сначала dvizhok.sh <проект> podgotovka" % dv)
    srv = None
    for cand in range(a.port, a.port + 60):
        try:
            srv = socketserver.ThreadingTCPServer(("0.0.0.0", cand), make_handler(dv))
            port = cand
            break
        except OSError:
            continue
    if srv is None:
        sys.exit("не нашёл свободный порт в диапазоне %d..%d" % (a.port, a.port + 59))
    srv.allow_reuse_address = True
    proekt_name = (читать(os.path.join(dv, "proekt.json"), {}) or {}).get("name") or dv
    print("дашборд первой минуты (%s): http://localhost:%d/" % (proekt_name, port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
