#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка фильма «Эдгар Кейси 2027» из клипов сцен: видео подряд, голос диктора с паузами под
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

# ГРОМКОСТЬ ГОЛОСА ПО КАНАЛУ (его прямое слово 18.12.2026, проект ДИПЛОМАТИЯ
# СИЛЫ: «на канал Дипломатия Силы нужно не 100%, а на 120% громкость голоса»).
# Множитель на амплитуду (ffmpeg volume=1.2), не дБ — проще мерить на слух.
# 26.12: сведено из двух разных реализаций по трубам (cptand-pub/andiv-pub) в одну, на всех шести.
VOICE_GAIN = {"ДИПЛОМАТИЯ СИЛЫ": 1.2}


# откуда брать звук оригинала для вставок: (файл в большом архиве, секунда)
# «Эдгар Кейси 2027»: (файл врезки в archiv, секунда, целевая средняя громкость дБ — «без слов» значит тихо)
# «Эдгар Кейси 2027»: голос Кейси (A.R.E. 2008, фонограф 1934, чтение 442-2) — в хуке 3 с после 1 с тишины
INSERT_AUDIO = {}   # в этом фильме вставок чужой речи нет: голос ПЛАНЕТА сплошной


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


AIR_AT = 77.0   # «воздух» комнаты: естественная тишина озвучки 76,6-78,6 с (после «…дадим ответ.»)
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


# ПЛАШКА ПОД СУБТИТРАМИ — ТА ЖЕ, ЧТО У ОБЫЧНОГО КОНВЕЙЕРА (16.12.2026, его
# прямое слово: движок жёг captions.ass как есть — простой Style с тонкой
# обводкой (BorderStyle 1), а канал рисует текст на сплошной цветной плашке
# через второй стиль Plate + векторный прямоугольник (template/captions_shard.py
# _restyle()/_plate_line()). Копия здесь, а не импорт: движок считается в
# облаке на GitHub-раннере, где ~/.claude/skills/... не существует —
# template/ в этот репозиторий не едет, только assembler/ и dvizhok/.
_CAPTION_STYLE = ("Style: Caption,Roboto Condensed,52,&H00F2F2F2,&H000000FF,"
                  "&H00101014,&H00000000,1,0,0,0,100,100,0.8,0,1,0,0,2,"
                  "90,90,86,1")
_PLATE_STYLE = ("Style: Plate,Arial,20,&H28000000,&H000000FF,&H28000000,"
                "&H28000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1")
_PLATE_W, _PLATE_H = 1920, 118
_PLATE_X, _PLATE_Y = 0, 1080 - _PLATE_H - 34


def _ts(v):
    v = max(0.0, v)
    return "%d:%02d:%05.2f" % (int(v // 3600), int(v % 3600 // 60), v % 60)


def _plate_dialogue(dur):
    """Неподвижная плашка на всю длительность вывода — отдельная Dialogue-строка
    со своим стилем Plate, рисуется векторным прямоугольником (\\p1), как в
    captions_shard.py. dur с запасом — конец строки не обязан совпадать
    секунда в секунду с концом видео, лишнее libass просто не покажет."""
    w, h = _PLATE_W, _PLATE_H
    draw = f"m 0 0 l {w} 0 l {w} {h} l 0 {h}"
    return (f"Dialogue: 0,{_ts(0.0)},{_ts(dur)},Plate,,0,0,0,,"
            f"{{\\pos({_PLATE_X},{_PLATE_Y})\\p1}}{draw}{{\\p0}}\n")


def _restyle_s(lines, total_dur):
    """Подменяет Style Caption на канальный (цвет текста/плашки берём из
    исходного файла, как в captions_shard._colors_from), добавляет стиль
    Plate и одну сквозную Dialogue-плашку ПЕРЕД остальными репликами (её
    рисует ПЕРВОЙ, остальные ложатся поверх — порядок строк в [Events]
    и есть порядок отрисовки в ASS)."""
    _text, _plate, _font, _marginv = "", "", "", ""
    for ln in lines:
        if ln.startswith("Style: Caption,"):
            f = ln.split(",")
            if len(f) > 22:
                _text, _plate = f[3].strip(), f[6].strip()
                _font, _marginv = f[1].strip(), f[22].strip()
            break
    cap, plate = _CAPTION_STYLE, _PLATE_STYLE
    if _text and _plate:
        _c = cap.split(",")
        _c[3] = _text
        # шрифт и отступ снизу берём у настоящего канального стиля тоже
        # (16-17.12.2026, живой случай: копия держала «Roboto Condensed»/86,
        # канал реально жжёт Arial/75 — текст выше плашки и другим шрифтом)
        if _font:
            _c[1] = _font
        if _marginv:
            _c[22] = _marginv
        cap = ",".join(_c)
        _p = plate.split(","); _p[3] = _p[5] = _p[6] = _plate; plate = ",".join(_p)
    out, in_events, plate_done = [], False, False
    for ln in lines:
        if ln.strip().lower().startswith("[events]"):
            in_events = True
            out.append(ln)
            continue
        if ln.startswith("Style: Caption,"):
            out.append(cap + "\n")
            out.append(plate + "\n")
            continue
        if in_events and ln.startswith("Format:") and not plate_done:
            out.append(ln)
            out.append(_plate_dialogue(total_dur))
            plate_done = True
            continue
        out.append(ln)
    return out


def ass_shift(src, dst, shift):
    """готовый .ass канала → копия со сдвигом времени на -shift (отрезок), строки до отрезка отбрасываются"""
    import re as _re

    def ts2s(x):
        h, mnt, sec = x.split(":")
        return int(h) * 3600 + int(mnt) * 60 + float(sec)

    def s2ts(v):
        v = max(0.0, v)
        return "%d:%02d:%05.2f" % (int(v // 3600), int(v % 3600 // 60), v % 60)
    out = []
    for line in open(src, encoding="utf-8-sig"):
        if line.startswith("Dialogue:"):
            parts = line.split(",", 9)
            try:
                a, b = ts2s(parts[1]) - shift, ts2s(parts[2]) - shift
            except Exception:
                out.append(line)
                continue
            if b <= 0:
                continue
            parts[1], parts[2] = s2ts(a), s2ts(b)
            line = ",".join(parts)
        out.append(line)
    open(dst, "w", encoding="utf-8").write("".join(out))


def ass_pack(src, dst, scenes):
    """captions.ass (время под настоящую, непрерывную озвучку) → копия под
    ОТРЕЗОК (KINO_SCENES): картинка и голос там сшиты встык по voice_start..
    voice_end каждой сцены, БЕЗ пауз между сценами (см. правку аудио-дорожки
    выше, 16.12.2026, найдено на G20) — поэтому и субтитры нужно сжимать той
    же сшивкой, простого сдвига на константу мало: через пару абзацев с
    настоящей паузой между ними субтитры и голос начинают отставать от
    картинки, к концу отрезка теряются последние слова."""
    segs = sorted((float(s["voice_start"]), float(s["voice_end"])) for s in scenes)
    bounds, cum = [], 0.0
    for vs, ve in segs:
        bounds.append((vs, ve, cum))
        cum += ve - vs

    def pack(t):
        for vs, ve, p0 in bounds:
            if t < vs:
                return p0
            if t <= ve:
                return p0 + (t - vs)
        vs, ve, p0 = bounds[-1]
        return p0 + (ve - vs)

    def ts2s(x):
        h, mnt, sec = x.split(":")
        return int(h) * 3600 + int(mnt) * 60 + float(sec)

    def s2ts(v):
        v = max(0.0, v)
        return "%d:%02d:%05.2f" % (int(v // 3600), int(v % 3600 // 60), v % 60)
    out = []
    for line in open(src, encoding="utf-8-sig"):
        if line.startswith("Dialogue:"):
            parts = line.split(",", 9)
            try:
                a, b = pack(ts2s(parts[1])), pack(ts2s(parts[2]))
            except Exception:
                out.append(line)
                continue
            if b - a < 0.05:
                continue
            parts[1], parts[2] = s2ts(a), s2ts(b)
            line = ",".join(parts)
        out.append(line)
    open(dst, "w", encoding="utf-8").write("".join(out))
    return cum   # полная длина отрезка в "сшитом" времени — для плашки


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
    # 1. список клипов по порядку; проверяем, что все есть
    lst = os.path.join(tmp, "list.txt")
    missing = []
    with open(lst, "w", encoding="utf-8") as f:
        for sc in scenes:
            p = os.path.join(clips, "plan_%s.mp4" % sc["id"])
            if not os.path.exists(p):
                p = os.path.join(clips, "%s.mp4" % sc["id"])
            if not os.path.exists(p):
                missing.append(sc["id"])
                continue
            f.write("file '%s'\n" % os.path.abspath(p).replace("'", "'\\''"))
    if missing:
        raise SystemExit("нет клипов сцен: %s" % ", ".join(missing))
    # 2. звуковая дорожка: диктор режется на куски, между ними — оригинал
    #
    # ДВИЖОК БЕЗ ВСТАВОК (16.12.2026, найдено на G20 — темы без архивных
    # вставок вообще, insert=0/mid=None на всех сценах подряд): раньше для
    # такой сцены просто `continue` без сдвига cursor — в итоге голос вообще
    # не резался по сценам, а единым куском от cursor до конца mp3 уходил в
    # "хвост" ниже, тогда как КАРТИНКА уже склеена встык по каждой сцене СВОЕЙ
    # длиной (dur = voice_end-voice_start), БЕЗ пауз между сценами. На стыке
    # двух абзацев с настоящей паузой (0.1-0.3с) это копится и к концу отрезка
    # голос/субтитры начинают отставать от картинки — последние слова отрезало
    # по границе видео раньше, чем голос успевал их договорить. Чиним: для
    # обычной сцены (без вставки) берём ЕЁ СОБСТВЕННЫЙ голос voice_start→voice_end
    # (без паузы до следующей сцены) и двигаем cursor — тогда голос сложен
    # встык той же без-пауз сборкой, что и картинка.
    parts = []
    cursor = scenes[0]["voice_start"] if only else 0.0   # позиция в голосе диктора
    for sc in scenes:
        mid = sc.get("mid", [])
        if sc["insert"] <= 0 and not mid:
            seg = os.path.join(tmp, "v_%s.wav" % sc["id"])
            if voice_piece(mp3, sc["voice_start"], sc["voice_end"], seg, cuts):
                parts.append(seg)
            cursor = sc["voice_end"]
            continue
        if sc["insert"] <= 0:
            cursor = mid_pauses(sc, mp3, cursor, parts, tmp, cuts)   # только паузы внутри сцены (сцена 14)
            continue
        # голос до начала этой сцены
        seg = os.path.join(tmp, "v_%s.wav" % sc["id"])
        if sc["voice_start"] - cursor > 0.02:      # пауза в самом начале отрезка — голоса до неё нет
            if voice_piece(mp3, cursor, sc["voice_start"], seg, cuts):
                parts.append(seg)
        cursor = sc["voice_start"]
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
    if not only:
        # отрезок (KINO_SCENES) кончается последней запрошенной сценой —
        # хвост до конца mp3 тут не нужен, его всё равно обрежет -shortest
        # по видео, а тянуть и кодировать лишние полминуты-полчаса голоса
        # в облаке незачем (его слово про экономию)
        tail = os.path.join(tmp, "v_tail.wav")
        if voice_piece(mp3, cursor, None, tail, cuts):
            parts.append(tail)
    alist = os.path.join(tmp, "alist.txt")
    open(alist, "w", encoding="utf-8").write("".join("file '%s'\n" % p for p in parts))
    audio = os.path.join(tmp, "audio.wav")
    _channel = str(json.load(open(os.path.join(HERE, "proekt.json"), encoding="utf-8")).get("channel", ""))
    _gain = VOICE_GAIN.get(_channel.strip().upper().replace("Ё", "Е"), 1.0)
    if _gain != 1.0:
        run([FF, "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", alist,
             "-af", "volume=%.3f" % _gain, "-c:a", "pcm_s16le", audio])
    else:
        run([FF, "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", alist, "-c", "copy", audio])
    # 3. субтитры — СНЯТЫ его решением 19.11 (журнал п.43); вернуть: KINO_SUBS=1
    vf = []
    # ДВИЖОК: субтитры канала (captions.ass из проекта news-video, стиль по палитре канала) — KINO_ASS=<файл>;
    # отрезок (KINO_SCENES) — строки сдвигаются на начало отрезка
    if os.environ.get("KINO_ASS") and os.path.exists(os.environ["KINO_ASS"]):
        ass = os.path.join(tmp, "captions.ass")
        if only:
            _cum = ass_pack(os.environ["KINO_ASS"], ass, scenes)
            _total_dur = _cum + 5.0  # запас, лишнее libass не покажет
        else:
            ass_shift(os.environ["KINO_ASS"], ass, 0.0)
            _total_dur = scenes[-1]["voice_end"] + 5.0
        _lines = open(ass, encoding="utf-8").readlines()
        open(ass, "w", encoding="utf-8").writelines(_restyle_s(_lines, _total_dur))
        vf = ["-vf", "ass='%s'" % ass.replace("\\", "/").replace(":", "\\:")]
    elif os.environ.get("KINO_SUBS"):
        ass = os.path.join(tmp, "captions.ass")
        srt_shift(srt, scenes, ass)
        vf = ["-vf", "ass='%s'" % ass.replace("\\", "/").replace(":", "\\:")]
    if os.environ.get("KINO_NO_VIDEO"):
        print("проба: звук собран в", tmp)
        return
    # 4. склейка видео + звук
    # клипы сцен — один кодек (libx264 из shard.py), поэтому видео СШИВАЕТСЯ без пережатия (урок Ванги 30.11: склейка 27 мин шла 62 мин);
    # пережатие только если вернули субтитры (KINO_SUBS) — тогда фильтр требует кодирования
    # ПЕРЕЖАТИЕ ПО УМОЛЧАНИЮ (его слово 30.11: 8,45 ГБ на 19 минут — «чтобы диск не разорвало»); сшивка без пережатия — только KINO_COPY=1
    if vf or not os.environ.get("KINO_COPY"):
        vf = vf or []
        run([FF, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "concat", "-safe", "0", "-i", lst, "-i", audio] + vf + [
             "-c:v", "libx264", "-preset", "medium", "-crf", os.environ.get("KINO_CRF", "23"),
             "-maxrate", os.environ.get("KINO_MAXRATE", "6M"), "-bufsize", os.environ.get("KINO_BUFSIZE", "12M"),
             "-pix_fmt", "yuv420p", "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    else:
        # -fflags +genpts (28.12.2026, живой случай «тело Залужного»: один повтор dts на
        # стыке сцен concat-демукса без пережатия) — тот же приём, что в sklejka.yml для
        # шва вступление+тело: пересчитывает PTS/DTS входа, а не берёт их как есть из
        # метаданных отдельных клипов сцен.
        run([FF, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-fflags", "+genpts",
             "-f", "concat", "-safe", "0", "-i", lst, "-i", audio,
             "-c:v", "copy", "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    print("готово:", out, os.path.getsize(out) // (1024 * 1024), "МБ")


if __name__ == "__main__":
    main()
