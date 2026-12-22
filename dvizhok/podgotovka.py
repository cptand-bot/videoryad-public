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
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def arg(name, default=None):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def read_text_any(path):
    """Прочитать текст в любой из наших кодировок (тексты озвучки — Windows-1251)."""
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "utf-8", "cp1251", "koi8-r"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("cp1251", "replace")


def find_original_text(proj):
    """Содержательный .txt в папке темы — источник абзацев оригинала.

    МИНА 17.12.2026, живой случай (usuario-86, тема СМЕРШ): папка темы к
    моменту podgotovka уже содержит служебные .txt (links.txt, ЗАДАНИЕ-*.txt)
    — взятый по алфавиту первый файл оказался `links.txt` (197 символов
    вместо реального текста ~10 КБ), granica съехала на конец первого же
    куска. Та же мина, что когда-то ловил сторож озвучки (см.
    `template/ozvuchka.py` SKIP_TXT и комментарий «берёт самый большой
    текст») — здесь фильтруем тем же списком служебных слов (`sluzhebnye.py`,
    путь относительно dvizhok/ — assembler/template/), а из оставшихся
    берём САМЫЙ БОЛЬШОЙ файл, не первый по алфавиту."""
    cand = [f for f in os.listdir(proj) if f.lower().endswith(".txt")]
    try:
        import importlib.util as _ilu
        _sp = _ilu.spec_from_file_location(
            "sluzhebnye", os.path.join(HERE, "..", "assembler", "template", "sluzhebnye.py"))
        _sl = _ilu.module_from_spec(_sp)
        _sp.loader.exec_module(_sl)
        cand = [f for f in cand if not _sl.sluzhebnoe(f)]
    except Exception:
        pass
    if not cand:
        return None
    cand.sort(key=lambda f: os.path.getsize(os.path.join(proj, f)), reverse=True)
    return os.path.join(proj, cand[0])


def abzac_kandidaty(text, scenes, lo=30.0, hi=40.0):
    """Концы ЦЕЛЫХ абзацев оригинала как кандидаты на granica — по накопленному
    числу слов (абзацы оригинала vs. сцены main_scenes по порядку start_sec).
    16.12.2026, его слово: граница вступления обязана совпадать с концом абзаца,
    а не с произвольной секундой — это должен держать код, а не догадка модели."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    # МИНА 17.12.2026 (usuario-47, тема СМЕРШ): тексты второго канала (после
    # razlozhit_rerayt) кладутся ОДИН АБЗАЦ — ОДНА СТРОКА, без пустой строки
    # между ними — split по "\n\s*\n" находит один "абзац" на весь текст
    # (1330 слов), и granica улетает к концу ролика (632.9 с вместо окна
    # 30-40с). Если после split остался один блок из нескольких строк —
    # абзацы на самом деле разделены ОДИНАРНЫМ переводом строки.
    if len(paras) <= 1 and "\n" in text.strip():
        paras = [p.strip() for p in text.strip().split("\n") if p.strip()]
    if not paras:
        return []
    cum_para = []
    acc = 0
    for p in paras:
        acc += len(p.split())
        cum_para.append(acc)
    scenes_sorted = sorted(scenes, key=lambda s: float(s["start_sec"]))
    bounds = []  # (слов накоплено по сценам, конец сцены)
    acc = 0
    for sc in scenes_sorted:
        acc += len((sc.get("text") or "").split())
        bounds.append((acc, float(sc["start_sec"]) + float(sc["duration_sec"])))
    cands = []
    for target in cum_para:
        for words, end in bounds:
            if words >= target:
                cands.append(round(end, 3))
                break
    return sorted(set(cands))


def pick_granica(cands, lo=30.0, hi=40.0):
    """Конец абзаца внутри окна [lo,hi]; если в окне пусто — ближайший конец
    абзаца СВЕРХУ (абзац никогда не режем), а не произвольно короче lo."""
    if not cands:
        return None
    okno = [c for c in cands if lo <= c <= hi]
    if okno:
        return max(okno)
    above = [c for c in cands if c > hi]
    if above:
        return min(above)
    return max(c for c in cands if c < lo)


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
    granica_arg = arg("--granica")
    do = arg("--do")
    do = float(do) if do else None
    persony_dir = arg("--persony", "/home/andrey/projects/media-library-2/БАЗА/ПЕРСОНЫ")
    name = os.path.basename(proj)
    # МИНА 17.12.2026 (живой случай usuario-d8, ЗЕ не уйду): `dvizhok/` общий
    # НА ТРУБУ, не на тему — anketa.json от ПРЕДЫДУЩЕЙ темы в этой же трубе
    # (G20/санкции/Макрон) молча пережил переход на новую тему, потому что
    # анкета пишется только если файла ещё нет. Проверяем ДО всего: если
    # `out/proekt.json` уже существует и его "name" — ДРУГОЙ проект, отказ.
    _stale = os.path.join(out, "proekt.json")
    if os.path.isfile(_stale):
        try:
            _stale_name = json.load(open(_stale, encoding="utf-8")).get("name")
        except Exception:
            _stale_name = None
        if _stale_name and _stale_name != name:
            sys.exit("ОШИБКА: dvizhok/%s — следы ЧУЖОЙ темы (proekt.json: name=%s), а готовим %s. "
                      "Труба общая, папка движка — нет: убери старые anketa.json/proekt.json/timing.json/"
                      "voice.srt/golos/archiv/captions.ass (например в _stale_backup/) и запусти podgotovka заново."
                      % (os.path.basename(out), _stale_name, name))
    # МИНА 17.12.2026 (живой случай usuario-86): glob возвращал `codex.scenes.json`
    # (сырой, до accept_scenes/правок) ПЕРВЫМ — порядок файловой системы, не
    # алфавит — вместо `<проект>.scenes.json` (итоговый). Теперь: сначала точное
    # имя по папке проекта, и только если его нет — glob с исключением и
    # `codex.`, и `.autofix.`/`pervaya`, беря САМЫЙ СВЕЖИЙ по mtime (не первый
    # по glob-порядку).
    _exact = os.path.join(proj, name + ".scenes.json")
    if os.path.isfile(_exact):
        main_scenes_path = _exact
    else:
        _cand = [p for p in glob.glob(os.path.join(proj, "*.scenes.json"))
                 if ".autofix." not in p and "pervaya" not in p
                 and not os.path.basename(p).startswith("codex.")]
        if not _cand:
            sys.exit("ОШИБКА: нет файла раскадровки (*.scenes.json) в %s — раскадровка у Кодекса ещё "
                      "не заказана/не принята (accept_scenes.py). Сначала раскадровка, потом podgotovka."
                      % proj)
        main_scenes_path = max(_cand, key=os.path.getmtime)
    main_scenes = load_scenes(main_scenes_path)
    channel = open(os.path.join(proj, ".channel"), encoding="utf-8").read().strip() if os.path.exists(os.path.join(proj, ".channel")) else "5 МИНУТ"
    # ── granica — ВСЕГДА конец ЦЕЛОГО абзаца оригинала, окно 30-40с (16.12.2026,
    # его слово). Держит код, не модель: явный --granica сверяется со списком
    # кандидатов (концы абзацев), без совпадения — отказ с подсказкой.
    txt_path = find_original_text(proj)
    cands = []
    if txt_path and not golova:
        try:
            cands = abzac_kandidaty(read_text_any(txt_path), main_scenes)
        except Exception as e:
            print("абзацы не разобраны (%s) — считаю без них" % e)
    if granica_arg is not None:
        granica = float(granica_arg)
        if cands and all(abs(granica - c) > 0.5 for c in cands):
            sys.exit("--granica %.1f не совпадает ни с одним концом абзаца оригинала. "
                      "Концы абзацев-кандидатов: %s — возьми один из них (ближайший к окну 30-40с) "
                      "или не передавай --granica вовсе, тогда код выберет сам."
                      % (granica, ", ".join("%.1f" % c for c in cands)))
    else:
        granica = pick_granica(cands)
        if granica is None:
            sys.exit("granica не определена автоматически — абзацы оригинала не найдены/не совпали со сценами. "
                      "Передай --granica <сек> вручную, на конце целого абзаца.")
        print("granica выбрана по концу абзаца: %.1f с" % granica)
    # ГРАНИЦА СНАПИТСЯ К СТАРТУ СЦЕНЫ (22.12.2026, его слово по ДС «Кушнер Мерц»: «на стыке повторение идёт»): granica 48.583 (конец абзаца)
    # против старта сцены 48.58 (округление в scenes.json) — сцена попадала и во вступление (<granica), и в хвост тела (рез по granica).
    # Берём ближайший старт сцены в пределах 0,1 с — тогда «start < granica» и рез тела дают один и тот же набор.
    try:
        _starts = [float(sc["start_sec"]) for sc in main_scenes]
        _near = min(_starts, key=lambda x: abs(x - granica))
        if abs(_near - granica) <= 0.1 and _near != granica:
            print("granica %.3f → %.3f (старт ближайшей сцены, чтобы стык не дублировал реплику)" % (granica, _near))
            granica = _near
    except Exception:
        pass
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
    _out_ass = os.path.join(out, "captions.ass")
    if os.path.exists(ass):
        shutil.copy2(ass, _out_ass)
    elif os.path.exists(_out_ass):
        # МИНА 17.12.2026 (живой случай usuario-d8, ЗЕ не уйду): у своего
        # проекта своей captions.ass ещё не было (генерируется позже), а
        # чужая от ПРЕДЫДУЩЕЙ темы трубы молча пережила смену — subtitles
        # ударов вступления были про вчерашнюю тему при верном анкетном
        # тексте. Копии-если-есть мало: убираем чужую, иначе рендер жжёт
        # не те субтитры поверх своих ударов.
        _bk = os.path.join(out, "_stale_backup")
        os.makedirs(_bk, exist_ok=True)
        shutil.move(_out_ass, os.path.join(_bk, "captions.ass.%d" % int(time.time())))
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
    # МЕТКА В ПАПКЕ ПРОЕКТА (17.12.2026, его прямое слово: «работаем ВСЕГДА
    # параллельно, не терять время» — живой случай: 3 из 4 вкладок начали
    # движок только ПОСЛЕ тела вместо параллельно). podgotovka.py пишет
    # вывод только в dvizhok/ (труба), а не в саму папку проекта — faza.sh
    # не мог дёшево проверить, запускался ли движок вообще. Эта метка —
    # именно в $PROJ, чтобы gate в faza.sh (fetch) мог её увидеть.
    try:
        with open(os.path.join(proj, ".pervaya_minuta_podgotovka"), "w", encoding="utf-8") as _f:
            json.dump({"granica": granica, "replik": len(repl)}, _f, ensure_ascii=False)
    except Exception:
        pass


if __name__ == "__main__":
    main()
