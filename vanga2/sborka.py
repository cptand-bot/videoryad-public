#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка фильма «Верица» из клипов сцен: видео подряд, голос диктора с паузами под
вставки оригинальной речи, звук оригинала в этих паузах, субтитры.

    python3 sborka.py <папка клипов> <озвучка.mp3> <озвучка.srt> <out.mp4> [--akty]

Считается локально, но это склейка: видео клипов без перекодирования не
обойтись (разные файлы → один поток), поэтому один проход x264 на 15 минут —
около 5-8 минут на его машине. Всё остальное — копирование дорожек.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core as C          # noqa: E402

FF = C.ffmpeg()
SIL = []

# откуда брать звук оригинала для вставок: (файл в большом архиве, секунда)
# «Верица»: (файл врезки в archiv, секунда, целевая средняя громкость дБ — «без слов» значит тихо)
INSERT_AUDIO = {
    # «Ванга 2». Секунды start — внутри куска архива (реальные начала кусков — archiv/CUTS.tsv):
    # v2_g2_3050 начало 1848.16 · c_cf_1845 начало 1124.8 · m_mv_0415 начало 254.45 · k_ko_0540 начало 337.49 · k_ko_0020 начало 18.29 ·
    # c_cf_3700 начало 2219.7 · c_cf_5825 начало 3504.0
    # 07: Ванга «помнете Прага» (Горещо 2, с 30:53,5) — оригинал 2,2 с, дальше тихо; Ольга поверх
    "07": {"layers": [{"file": "v2_g2_3050.mp4", "start": 13.84, "at": 0.0, "dur": 3.3, "target": -30.0, "fade_in": 0.3, "fade_out": 0.2},
                      {"file": "v2_g2_3050.mp4", "start": 17.14, "at": 3.3, "dur": 2.4, "target": -18.0, "fade_in": 0.1, "fade_out": 0.3},
                      {"file": "v2_g2_3050.mp4", "start": 19.54, "at": 5.7, "dur": 5.3, "target": -31.0, "fade_in": 0.2, "fade_out": 0.6},
                      {"file": "olga_1.mp3", "start": 0.0, "at": 5.9, "dur": 4.9, "target": -17.0, "fade_in": 0.05, "fade_out": 0.2}]},
    # 14: тот же кусок без слов, тихо
    "14": {"layers": [{"file": "v2_g2_3050.mp4", "start": 7.84, "at": 0.0, "dur": 2.0, "target": -30.0, "fade_in": 0.3, "fade_out": 0.5}]},
    # 38: Огнян Стоянов своим голосом, 20:05–20:24,5 («Ванга перебивает нас… Вы почему начали делить Россию?»)
    "38": {"layers": [{"file": "c_cf_1845.mp4", "start": 80.2, "at": 0.0, "dur": 19.5, "target": -18.0, "fade_in": 0.15, "fade_out": 0.5}]},
    # 47: Сергей Медведев своим голосом (~04:22–04:40: «…свои часы я не дам… полетели в Болгарию… прилетели в Софию ночью»)
    "47": {"layers": [{"file": "m_mv_0415.mp4", "start": 7.55, "at": 0.0, "dur": 18.0, "target": -18.0, "fade_in": 0.15, "fade_out": 0.5}]},
    # 57: Ванга с Косторным, без слов, тихо
    "57": {"layers": [{"file": "k_ko_0020.mp4", "start": 11.7, "at": 2.0, "dur": 5.0, "target": -30.0, "fade_in": 0.3, "fade_out": 0.5}]},
    # 58: Косторной 05:56–06:09,5 («Ельцин будет избран… будет править долго и до самой смерти»)
    "58": {"layers": [{"file": "k_ko_0540.mp4", "start": 18.5, "at": 0.0, "dur": 13.5, "target": -18.0, "fade_in": 0.15, "fade_out": 0.5}]},
    # 111: Ванга 37:10–37:30 — оригинал 2,2 с, дальше тихо; Ольга «Чтобы быть счастливым…»
    "111": {"layers": [{"file": "c_cf_3700.mp4", "start": 10.3, "at": 0.0, "dur": 2.2, "target": -18.0, "fade_in": 0.2, "fade_out": 0.4},
                       {"file": "c_cf_3700.mp4", "start": 12.5, "at": 2.2, "dur": 19.8, "target": -31.0, "fade_in": 0.3, "fade_out": 0.8},
                       {"file": "olga_2.mp3", "start": 0.0, "at": 2.4, "dur": 9.0, "target": -17.0, "fade_in": 0.05, "fade_out": 0.2}]},
    # 130: финал 58:28–58:43: вопрос за кадром (58:30,5–58:32,5 оригинал), тихо, её ответ 58:35–58:38 в оригинале, тишина
    # кадр с 58:30 (6,0 с куска) в t=0: вопрос 58:30,3–58:32,5 громко, дальше тихо, её ответ 58:35–58:38 громко (t 5,0–8,2), потом тишина
    "130": {"layers": [{"file": "c_cf_5825.mp4", "start": 6.0, "at": 0.0, "dur": 2.5, "target": -18.0, "fade_in": 0.2, "fade_out": 0.3},
                       {"file": "c_cf_5825.mp4", "start": 8.5, "at": 2.5, "dur": 2.5, "target": -31.0, "fade_in": 0.2, "fade_out": 0.2},
                       {"file": "olga_3.mp3", "start": 0.0, "at": 2.7, "dur": 2.6, "target": -17.0, "fade_in": 0.05, "fade_out": 0.2},
                       {"file": "c_cf_5825.mp4", "start": 11.0, "at": 5.0, "dur": 3.3, "target": -18.0, "fade_in": 0.1, "fade_out": 0.4},
                       {"file": "olga_4.mp3", "start": 0.0, "at": 8.7, "dur": 2.2, "target": -17.0, "fade_in": 0.05, "fade_out": 0.2}]},
}


def _mean_db(src, start, dur):
    meas = subprocess.run([FF, "-nostdin", "-ss", "%.3f" % start, "-t", "%.3f" % dur, "-i", src,
                           "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: ([-\d.]+) dB", meas)
    return float(m.group(1)) if m else None


def insert_mix(sc, spec, out):
    """вставка из нескольких слоёв звука поверх тишины длиной sc["insert"]"""
    L = sc["insert"]
    inputs = ["-f", "lavfi", "-t", "%.3f" % L, "-i", "anullsrc=r=48000:cl=stereo"]
    filters, mixes, n = [], ["[0:a]"], 1
    for ly in spec["layers"]:
        src = C.apath(ly["file"])
        if not os.path.exists(src):
            print("вставка %s: нет файла %s" % (sc["id"], ly["file"]))
            continue
        at = float(ly.get("at", 0.0))
        d = float(ly.get("dur", L - at))
        mean = _mean_db(src, ly["start"], d)
        gain = max(-10.0, min(16.0, ly["target"] - mean)) if mean is not None else 0.0
        af = ["atrim=0:%.3f" % d, "asetpts=PTS-STARTPTS"]
        if ly.get("fade_in", 0) > 0:
            af.append("afade=t=in:d=%.2f" % ly["fade_in"])
        if ly.get("fade_out", 0) > 0:
            af.append("afade=t=out:st=%.2f:d=%.2f" % (d - ly["fade_out"], ly["fade_out"]))
        for t0, t1, db in ly.get("duck", []):
            g = 10 ** (db / 20.0)
            af.append("volume='if(lt(t,%.2f),1,if(lt(t,%.2f),1-(1-%.4f)*(t-%.2f)/%.2f,%.4f))':eval=frame" % (t0, t1, g, t0, t1 - t0, g))
        af.append("volume=%.1fdB" % gain)
        af.append("adelay=%d|%d" % (int(at * 1000), int(at * 1000)))
        af.append("aresample=48000")
        inputs += ["-ss", "%.3f" % ly["start"], "-i", src]
        filters.append("[%d:a]%s[l%d]" % (n, ",".join(af), n))
        mixes.append("[l%d]" % n)
        n += 1
    fc = ";".join(filters + ["%samix=inputs=%d:normalize=0:duration=first[aout]" % ("".join(mixes), len(mixes))])
    run([FF, "-nostdin", "-v", "error", "-y"] + inputs + ["-filter_complex", fc, "-map", "[aout]", "-ac", "2", "-ar", "48000", out])


def run(cmd):
    subprocess.run(cmd, check=True)


def voice_piece(mp3, a, b, out, cuts):
    """кусок голоса a→b (b=None — до конца) без вырезанных отрезков cuts; пишет out, возвращает True если что-то есть"""
    spans, cur = [], a
    for c0, c1 in sorted(cuts):
        if b is not None and c0 >= b:
            break
        if c1 <= cur:
            continue
        if c0 > cur:
            spans.append((cur, c0))
        cur = max(cur, c1)
    if b is None or b - cur > 0.02:
        spans.append((cur, b))
    spans = [(x, y) for x, y in spans if y is None or y - x > 0.02]
    if not spans:
        return False
    parts = []
    for i, (x, y) in enumerate(spans):
        seg = out[:-4] + "_%d.wav" % i
        cmd = [FF, "-nostdin", "-v", "error", "-y", "-ss", "%.3f" % x]
        if y is not None:
            cmd += ["-to", "%.3f" % y]
        run(cmd + ["-i", mp3, "-ac", "2", "-ar", "48000", seg])
        parts.append(seg)
    if len(parts) == 1:
        os.replace(parts[0], out)
    else:
        lst = out[:-4] + "_list.txt"
        open(lst, "w", encoding="utf-8").write("".join("file '%s'\n" % p for p in parts))
        run([FF, "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    return True


def srt_shift(srt_in, scenes, out_ass):
    """субтитры озвучки → .ass со сдвигом на вставки; строка — внизу, спокойная"""
    import razbivka
    cues = razbivka.parse_srt(srt_in)
    # сдвиг для момента t голоса: сумма вставок сцен, начавшихся до t
    def shift(t):
        s = 0.0
        for sc in scenes:
            if sc["voice_start"] <= t + 1e-3:
                s += sc["insert"]
        return s

    def ts(t):
        h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
        return "%d:%02d:%05.2f" % (h, m, s)
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,44,&H00F0EEEA,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,1,2,120,120,54,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, Effect, Text
"""
    lines = []
    for t0, t1, txt in cues:
        d = shift(t0)
        lines.append("Dialogue: 0,%s,%s,Default,,0,0,0,,%s" % (ts(t0 + d), ts(t1 + d), txt.replace("\n", " ")))
    open(out_ass, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")


AIR_AT = 80.6   # «воздух» комнаты для пауз внутри сцены: естественная тишина озвучки 80,27-82,55 с (после «…военными.»)
FADE = 0.06     # сглаживание реза голоса на паузе, с


def mid_pauses(sc, mp3, cursor, parts, tmp, cuts):
    """паузы внутри сцены (финал п.1-2): голос до точки с фейдом, вместо нулевой тишины — воздух комнаты, следующий голос с фейдом.
    Его слово 25.11 ~20:50: «паузы видны, как будто их обрезали» — поэтому не цифровой ноль и не рез впритык."""
    for k, (v, m) in enumerate(sc.get("mid", [])):
        seg = os.path.join(tmp, "v_%s_m%d.wav" % (sc["id"], k))
        if v - cursor > 0.02 and voice_piece(mp3, cursor, v, seg, cuts):
            seg2 = seg[:-4] + "_f.wav"   # фейд хвоста без ffprobe (на раннере его нет): переворот → фейд входа → переворот
            run([FF, "-nostdin", "-v", "error", "-y", "-i", seg, "-af", "areverse,afade=t=in:d=%.3f,areverse" % FADE, seg2])
            parts.append(seg2)
        air = os.path.join(tmp, "s_%s_m%d.wav" % (sc["id"], k))
        run([FF, "-nostdin", "-v", "error", "-y", "-ss", "%.3f" % AIR_AT, "-t", "%.3f" % m, "-i", mp3, "-ac", "2", "-ar", "48000",
             "-af", "afade=t=in:d=0.08,afade=t=out:st=%.3f:d=0.08" % (m - 0.08), air])
        parts.append(air)
        head = os.path.join(tmp, "h_%s_m%d.wav" % (sc["id"], k))
        run([FF, "-nostdin", "-v", "error", "-y", "-ss", "%.3f" % v, "-t", "%.3f" % FADE, "-i", mp3, "-ac", "2", "-ar", "48000",
             "-af", "afade=t=in:d=%.3f" % FADE, head])
        parts.append(head)
        cursor = v + FADE
    return cursor


def silences(mp3, n_db=-36, d=0.12):
    """тишины в голосе: [(start, end)] — чтобы резать перед вставкой ПОСЛЕ конца слова, а не внутри него"""
    err = subprocess.run([FF, "-nostdin", "-i", mp3, "-af", "silencedetect=n=%ddB:d=%.2f" % (n_db, d), "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(ss, se))


WORDS = None


def _norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^а-яa-z0-9 ]+", " ", s).split()


def load_words():
    """слова с временами из облачной расшифровки голоса (transcribe2.py, word_timestamps) — golos/words.json"""
    global WORDS
    p = os.path.join(HERE, "golos", "words.json")
    WORDS = []
    if os.path.exists(p):
        for seg in json.load(open(p, encoding="utf-8")):
            for w in seg.get("words", []):
                ww = _norm(w["w"])
                if ww:
                    WORDS.append((w["t0"], w["t1"], ww[0]))
    print("слов whisper:", len(WORDS))


def precise_start(phrase, approx, win=2.5):
    """точное начало фразы: первое совпадение 2–3 первых слов фразы среди слов whisper в окне approx±win"""
    if not WORDS or not phrase:
        return None
    want = _norm(phrase)
    for n in (3, 2, 1):
        w = want[:n]
        if len(w) < n:
            continue
        best = None
        for i in range(len(WORDS) - n + 1):
            t0 = WORDS[i][0]
            if t0 < approx - win or t0 > approx + win:
                continue
            if [x[2] for x in WORDS[i:i + n]] == w:
                if best is None or abs(t0 - approx) < abs(best - approx):
                    best = t0
        if best is not None:
            return best
    return None


def snap_cut(t, sil, back=1.0, fwd=0.6):
    """точка среза: конец тишины, ближайшей к t (в окне t-back … t+fwd), минус 0,1 с — следующее слово не задето;
    если тишины нет — t как есть"""
    best = None
    for a, b in sil:
        if a > t + fwd or b < t - back:
            continue
        # тишина должна начинаться до t+fwd и заканчиваться не раньше t-back
        cand = max(a + 0.05, min(b - 0.1, t)) if a <= t <= b else (b - 0.1 if b < t else a + 0.05)
        # предпочитаем тишину, в которую t попадает; иначе ближайшую
        dist = 0.0 if a <= t <= b else min(abs(a - t), abs(b - t))
        if best is None or dist < best[0]:
            best = (dist, cand)
    return t if best is None else best[1]


def main():
    clips, mp3, srt, out = sys.argv[1:5]
    tm = json.load(open(os.path.join(HERE, "timing.json"), encoding="utf-8"))
    scenes = tm["scenes"]
    cuts = [tuple(c) for c in tm.get("cuts", [])]   # вырезанные отрезки озвучки (оговорка блока 4)
    # отрезок фильма: KINO_SCENES="01,02,03,04" — собрать только эти сцены (первая минута на утверждение)
    only = [x.strip() for x in os.environ.get("KINO_SCENES", "").split(",") if x.strip()]
    if only:
        scenes = [sc for sc in scenes if sc["id"] in only]
        print("отрезок:", ", ".join(sc["id"] for sc in scenes))
    tmp = os.path.join(HERE, "sborka_tmp")
    os.makedirs(tmp, exist_ok=True)
    global SIL
    SIL = silences(mp3)
    print("тишин в голосе:", len(SIL))
    load_words()
    # 1. список клипов по порядку; проверяем, что все есть
    lst = os.path.join(tmp, "list.txt")
    missing = []
    with open(lst, "w", encoding="utf-8") as f:
        for sc in scenes:
            p = os.path.join(clips, "vanga2_%s.mp4" % sc["id"])
            if not os.path.exists(p):
                p = os.path.join(clips, "vanga_%s.mp4" % sc["id"])
            if not os.path.exists(p):
                p = os.path.join(clips, "%s.mp4" % sc["id"])
            if not os.path.exists(p):
                missing.append(sc["id"])
                continue
            f.write("file '%s'\n" % os.path.abspath(p).replace("'", "'\\''"))
    if missing:
        raise SystemExit("нет клипов сцен: %s" % ", ".join(missing))
    # 2. звуковая дорожка: диктор режется на куски, между ними — оригинал
    parts = []
    cursor = scenes[0]["voice_start"] if only else 0.0   # позиция в голосе диктора
    for sc in scenes:
        mid = sc.get("mid", [])
        if sc["insert"] <= 0 and not mid:
            continue
        if sc["insert"] <= 0:
            cursor = mid_pauses(sc, mp3, cursor, parts, tmp, cuts)   # только паузы внутри сцены (сцена 14)
            continue
        # голос до начала этой сцены — срез по тишине ПОСЛЕ последнего слова (его замечание 22.12: «Прага» обрывалась);
        # разницу поглощает длина вставки, видео не сдвигается
        ps = precise_start(sc.get("phrase"), sc["voice_start"])
        if ps is None:
            # сцена без реплики (врезка/титр): точка среза та же, что у следующей озвученной сцены с той же voice_start
            for sc2 in scenes:
                if sc2.get("phrase") and abs(sc2["voice_start"] - sc["voice_start"]) < 0.02:
                    ps = precise_start(sc2["phrase"], sc2["voice_start"])
                    if ps is not None:
                        break
        vs = (ps - 0.08) if ps is not None else snap_cut(sc["voice_start"], SIL)
        delta = vs - sc["voice_start"]
        ins_len = max(0.3, sc["insert"] - delta)
        if abs(delta) > 0.02:
            print("сцена %s: срез перед вставкой %.2f → %.2f (вставка %.2f → %.2f)" % (sc["id"], sc["voice_start"], vs, sc["insert"], ins_len))
        sc = dict(sc, insert=ins_len)
        seg = os.path.join(tmp, "v_%s.wav" % sc["id"])
        if vs - cursor > 0.02:      # пауза в самом начале отрезка — голоса до неё нет
            if voice_piece(mp3, cursor, vs, seg, cuts):
                parts.append(seg)
        cursor = vs
        # оригинал на длину вставки
        spec = INSERT_AUDIO.get(sc["id"], (None, 0.0, -20.0))
        ins = os.path.join(tmp, "i_%s.wav" % sc["id"])
        if isinstance(spec, dict):
            insert_mix(sc, spec, ins)
            parts.append(ins)
            cursor = mid_pauses(sc, mp3, cursor, parts, tmp, cuts)
            continue
        name, start, target = spec
        src = C.apath(name) if name else None
        if src and os.path.exists(src):
            # уровень оригинала подтягиваем к голосу диктора (−20 дБ средней)
            meas = subprocess.run([FF, "-nostdin", "-ss", "%.3f" % start, "-t", "%.3f" % sc["insert"], "-i", src,
                                   "-vn", "-af", "volumedetect", "-f", "null", "-"],
                                  capture_output=True, text=True).stderr
            m = re.search(r"mean_volume: ([-\d.]+) dB", meas)
            gain = (target - float(m.group(1))) if m else 0.0
            gain = max(-10.0, min(16.0, gain))
            run([FF, "-nostdin", "-v", "error", "-y", "-ss", "%.3f" % start, "-t", "%.3f" % sc["insert"],
                 "-i", src, "-vn", "-ac", "2", "-ar", "48000",
                 "-af", "afade=t=in:d=0.6,afade=t=out:st=%.2f:d=0.8,volume=%.1fdB" % (sc["insert"] - 0.8, gain), ins])
        else:
            run([FF, "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                 "-t", "%.3f" % sc["insert"], ins])
        parts.append(ins)
        cursor = mid_pauses(sc, mp3, cursor, parts, tmp, cuts)   # паузы внутри сцены со вставкой в начале (сцена 12)
    tail = os.path.join(tmp, "v_tail.wav")
    if voice_piece(mp3, cursor, None, tail, cuts):
        parts.append(tail)
    alist = os.path.join(tmp, "alist.txt")
    open(alist, "w", encoding="utf-8").write("".join("file '%s'\n" % p for p in parts))
    audio = os.path.join(tmp, "audio.wav")
    run([FF, "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", alist, "-c", "copy", audio])
    # 3. субтитры — СНЯТЫ его решением 19.11 (журнал п.43); вернуть: KINO_SUBS=1
    vf = []
    if os.environ.get("KINO_SUBS"):
        ass = os.path.join(tmp, "captions.ass")
        srt_shift(srt, scenes, ass)
        vf = ["-vf", "ass='%s'" % ass.replace("\\", "/").replace(":", "\\:")]
    if os.environ.get("KINO_NO_VIDEO"):
        print("проба: звук собран в", tmp)
        return
    # 4. склейка видео + звук
    # клипы одного кодека (shard.py: libx264 crf19 yuv420p 30 к/с) — сшиваем БЕЗ пережатия (урок первого фильма: 62 мин на 27 мин)
    vcodec = ["-c:v", "copy"] if not vf else ["-c:v", "libx264", "-preset", "medium", "-crf", "22", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p"]
    run([FF, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "concat", "-safe", "0", "-i", lst, "-i", audio] + vf + vcodec + [
         "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    print("готово:", out, os.path.getsize(out) // (1024 * 1024), "МБ")


if __name__ == "__main__":
    main()
