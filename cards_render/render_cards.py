# -*- coding: utf-8 -*-
"""БОЕВЫЕ ВИДЕО-ВЕРСИИ ЦИТАТ: один вид — один клип, параметры как у сборщика.

Рисует принятые 22.10 виды в движении по НОРМЕ БОЕВОГО КОНВЕЙЕРА:
  fps 30  (сборщик клипов работает на 30; смешение частот в concat уже
           однажды растянуло готовый ролик на 20%),
  длительность задаётся сценой, хвост доезжает наездом (без заморозки),
  звуковые события пишутся рядом в .sfx.json.

Запускается и локально, и на раннере: пути к шрифтам берутся из
VIDEORYAD_FONTS, если переменная задана.

    python3 render_cards.py <папка-выхода> [вид ...]
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# 27.12 ОДНА ЗАЩИТА ТЕКСТА НА ВЕСЬ РЕНДЕР (его слово: «ни одна надпись не под субтитрами, ничего за экран»):
# подменяет PIL.ImageDraw.Draw до импорта модулей карточек — старые и новые виды получают её одинаково.
try:
    import bezopasny_tekst as _bt; _bt.vklyuchit()
except Exception as _e:
    print("bezopasny_tekst не включился: %s" % _e)
# 27.12 его слово: подложка карточки — затемнённое тематическое фото вместо голой заливки (fon_karty.py)
try:
    import fon_karty as _fk; _fk.vklyuchit()
except Exception as _e:
    print("fon_karty не включился: %s" % _e)
import style_cards as sc
import quote_paper as qp

# --- шрифты: на раннере своего скилла нет, пути подменяются -----------------
FONTS = os.environ.get("VIDEORYAD_FONTS")
if FONTS:
    sc.NV = FONTS
    sc.F_HEAD = os.path.join(FONTS, "RobotoCondensed-Bold.ttf")
    sc.F_ALT = os.path.join(FONTS, "Oswald-Bold.ttf")
    for cand in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"):
        if not os.path.exists(cand):
            raise SystemExit(f"нет моноширинного шрифта: {cand}")

import quote_variants as qv

if FONTS:
    qv.F_OSW = sc.F_ALT
    qv.F_SERIF = os.path.join(FONTS, "Tinos-Bold.ttf")
    # рукописный: Segoe Script остаётся на машине (лицензия Microsoft,
    # в публичный репозиторий не кладётся) — на раннере свободный Caveat
    hand = os.path.join(FONTS, "Caveat-Bold.ttf")
    if os.path.exists(hand):
        qv.F_HAND = hand

PHOTO = os.environ.get("VIDEORYAD_PORTRAIT") or os.path.expanduser(
    "~/projects/ds-full-1810/portraits/scene_101.jpg")
WM = os.environ.get("VIDEORYAD_WM", "АРСЕНАЛ")

TXT_A = "Коридор откроется только после того, как стороны согласуют режим проверок"
ACC_A = "режим проверок"
TXT_B = ("Садитесь и договаривайтесь сейчас. Потом будет сложнее, "
         "а потом может стать вообще невозможно")
ACC_B = "вообще невозможно"

# вид → (функция, аргументы, длительность, сколько секунд рисуем покадрово,
#        наезд в хвосте)
VIEWS = {
    "split": (qv.quote_split, dict(
        photo=PHOTO, text="Мы не станем обсуждать маршрут, пока не увидим гарантии на бумаге",
        accent="гарантии на бумаге", author="Имя Фамилия",
        role="должность на момент заявления", source="пресс-подход, 21 октября",
        watermark=WM), 7.0, 2.6, 0.045),
    "tape": (qv.quote_tape, dict(
        kick="поступило по каналу · 21 октября",
        text="Режим проверок вводится с первого числа и действует до особого распоряжения",
        accent="до особого распоряжения", author="текст коммюнике",
        source="коммюнике, пункт 4", watermark=WM), 7.0, 2.4, 0.04),
    "doc": (qv.quote_doc, dict(
        kick="из документа", title="протокол заседания, пункт 4",
        text=("Стороны подтверждают, что любое изменение маршрута требует письменного "
              "согласия всех участников и вступает в силу через тридцать дней"),
        mark="письменного согласия", stamp="копия", source="протокол, пункт 4",
        watermark=WM), 8.0, 3.4, 0.04),
    "strike": (qv.quote_strike, dict(
        kick="что обещали", text="Проверки начнутся через неделю и займут не больше месяца",
        struck="не больше месяца", fix="идёт четвёртый", author="то же ведомство, март",
        source="заявление ведомства, март 2026", watermark=WM), 7.5, 3.0, 0.045),
    "duel": (qv.quote_duel, dict(
        kick="одно событие · два объяснения", title="почему остановили коридор",
        top={"who": "первая сторона", "text": "Движение остановлено из-за технической проверки",
             "accent": "технической проверки", "source": "заявление, 20 октября",
             "speaker_idx": 0},
        bottom={"who": "вторая сторона", "text": "Никакой проверки нет, нам просто закрыли проезд",
                "accent": "закрыли проезд", "source": "заявление, 20 октября",
                "speaker_idx": 2},
        source="оба заявления — 20 октября", watermark=WM), 8.0, 3.2, 0.035),
    "pull": (qv.quote_pull, dict(
        kick="позиция на столе",
        text="Переговоры имеют смысл только тогда, когда обе стороны чем-то рискуют",
        accent="чем-то рискуют", author="Имя Фамилия",
        role="должность на момент заявления", source="интервью, 19 октября",
        watermark=WM), 7.0, 2.6, 0.05),
    "marker_serif": (qv.marker_glyph, dict(
        kick="заявление · 21 октября", text=TXT_A, accent=ACC_A, author="Имя Фамилия",
        role="должность на момент заявления", source="брифинг, 21 октября",
        watermark=WM), 7.0, 2.6, 0.045),
    "paper_typed": (qv.paper_typed, dict(
        kick="Женева · 21 октября 2026", title="что сказано вслух", text=TXT_B,
        accent=ACC_B, source="публичное заявление", watermark=WM), 7.0, 2.8, 0.04),
    "paper_hand": (qv.paper_hand, dict(
        kick="Женева · 21 октября 2026", title="что сказано вслух", text=TXT_B,
        accent=ACC_B, source="публичное заявление", watermark=WM), 7.0, 2.8, 0.04),
}


def render(view, outdir, fps=30):
    fn, kw, dur, anim, zoom = VIEWS[view]
    os.makedirs(outdir, exist_ok=True)
    mp4 = os.path.join(outdir, f"z_q_{view}.mp4")
    jpg = os.path.join(outdir, f"z_q_{view}.jpg")
    t0 = time.time()
    fn(out=jpg, **kw)                       # постер — он же проверка глазами
    sc.render_anim(fn, kw, dur, mp4, fps=fps, anim_seconds=anim,
                   tail_zoom=zoom, sfx_out=True)
    took = time.time() - t0
    size = os.path.getsize(mp4) / 1e6
    print(f"  {view}: {dur:.1f} с, нарисовано {anim:.1f} с, {took:.1f} с счёта, "
          f"{size:.1f} МБ", flush=True)
    return {"view": view, "dur": dur, "anim": anim, "seconds_spent": round(took, 1),
            "mb": round(size, 2)}


# ---------------------------------------------------------------------------
# РЕЖИМ ЗАДАНИЙ: рисуем карточки КОНКРЕТНОГО ролика, а не демо витрины.
# jobs.json кладёт `cards_cloud.py`, имена клипов — как ждёт сборщик.
# ---------------------------------------------------------------------------
# ===========================================================================
# ПОЛНЫЙ КОМПЛЕКТ АРСЕНАЛА В ОБЛАКЕ (2026-10-23)
# Задание может звать ЛЮБУЮ функцию арсенала, но только из этого реестра —
# имя из `jobs.json` не исполняется как код, а ищется в разрешённых модулях.
# Три режима:
#   frame  — функция рисует один кадр (out=..., t=...), оживляем render_anim;
#   clip   — функция сама пишет mp4 (первый позиционный аргумент — путь);
#   scroll — полотно из *_canvas, затем style_cards.scroll_clip по нему.
# ===========================================================================
# Элементы, которые НЕ рисуют своего кикера с пульсирующей точкой. Его слово
# 23.10: «где точка в левом углу? никаких пустых фотографий вообще». Поэтому
# поверх такого элемента слой атрибуции накладывается принудительно.
NO_DOT = {
    "cinematic.cinema_look", "cinematic.depth_of_field", "cinematic.battle_flashback",
    "cinematic.torn_burst", "cinematic.trailer_title", "cinematic.dossier",
    "cinematic.evidence_wall", "film.film_strip", "film.film_single",
    "film.film_contact", "film.film_newsreel", "photo_card.photo_card",
    "poster.poster", "quote_variants.quote_split", "quote_variants.paper_typed",
    "quote_variants.paper_hand", "style_cards.person", "style_cards.quote",
    "style_cards.quote_marker", "style_cards.reply_frame", "quote_paper.quote_paper",
    "torn_photo.torn_clip", "torn_split.photo_seam_clip", "torn_split.torn_split_clip",
}


def attrib_wrap(fn, kw, text, sub, watermark):
    """Элемент + слой атрибуции поверх: пульсирующая точка, ярлык, источник."""
    from PIL import Image

    def f(out=None, t=None):
        try:
            base = fn(out=None, t=t, **kw)
        except TypeError:                     # элемент не умеет в анимацию
            base = fn(out=None, **kw)
        ov = sc.kicker_overlay(None, text=text, sub=sub, watermark=watermark, t=t)
        im = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
        if out:
            im.save(out, quality=92)
            return out
        return im

    f.__name__ = getattr(fn, "__name__", "element")
    return f


def patch_fonts(mod, fonts_dir):
    """Шрифты на раннере лежат в одной папке, а модули арсенала помнят путь
    внутри скилла (`~/.claude/skills/.../template/fonts`), которого там нет.
    Поэтому у КАЖДОГО модуля любую строку-путь к .ttf приводим к этой папке.

    Повод (2026-10-23): четыре части прогона упали с `OSError: cannot open
    resource` на `torn_photo._f` — подмена была написана только для цитат.
    """
    import types
    for name in dir(mod):
        if name.startswith("__"):
            continue
        val = getattr(mod, name, None)
        if isinstance(val, str) and val.lower().endswith(".ttf"):
            cand = os.path.join(fonts_dir, os.path.basename(val))
            if os.path.exists(cand):
                setattr(mod, name, cand)
            elif not os.path.exists(val):
                # шрифта нет ни там, ни там (Segoe Script в публичный
                # репозиторий не кладётся) — берём рукописный свободный
                alt = os.path.join(fonts_dir, "Caveat-Bold.ttf")
                if os.path.exists(alt):
                    setattr(mod, name, alt)
        elif isinstance(val, str) and val.endswith("fonts"):
            setattr(mod, name, fonts_dir)


def _registry():
    import cinematic, devices, film, photo_card, poster, torn_photo, torn_split
    import transitions, quote_paper, quote_variants, vyrezka
    reg = {"style_cards": sc, "cinematic": cinematic, "film": film,
           "devices": devices, "torn_split": torn_split, "torn_photo": torn_photo,
           "photo_card": photo_card, "poster": poster, "transitions": transitions,
           "quote_paper": quote_paper, "quote_variants": quote_variants,
           # ГАЗЕТНАЯ ВЫРЕЗКА (06.11) — импорт жёсткий, а не мягкий: вид
           # утверждён в бой, и молчаливая пропажа кадра персоны хуже падения.
           "vyrezka": vyrezka}
    # БЕЛЫЙ ЗАЛ (11.11): сцена-павильон живёт в `template/`, рядом с палитрой,
    # и уезжает в облако той же посылкой (`cards_cloud.py`). Импорт мягкий:
    # не встал numpy или не доехал шрифт — падает один вид, а не весь шард.
    # ОСКОЛКИ и ПРИЦЕЛ (14.12.2026): импорт мягкий — падает один вид, не шард.
    for _m in ("oskolki", "pritsel", "novye_2612", "novye_2712"):   # novye_2612 — восемь видов 26.12.2026
        try:
            reg[_m] = __import__(_m)
        except Exception as exc:
            print(f"  вид «{_m}» недоступен: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
    try:
        reg["zal_scene"] = __import__("zal_scene")
    except Exception as exc:
        print(f"  вид «zal» недоступен: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # ВОСЕМЬ СЦЕН ЗАЛА (11.11): G02, G10, G11, G12, G15, G26, G17, G25 из
    # `template/zal_scenes2.py`. Импорт мягкий по той же причине, что у
    # `zal_scene`: падает один модуль, а не весь шард ролика.
    try:
        reg["zal_scenes2"] = __import__("zal_scenes2")
    except Exception as exc:
        print(f"  приёмы зала недоступны: {type(exc).__name__}: {exc}",
              flush=True)
    # ЧЕТЫРЕ ПРИЁМА, УТВЕРЖДЁННЫЕ 13.11 (пункты 70-73): отдельный файл
    # `template/zal_fable3.py`, он ЯВНО вписан в копирование `cards_cloud.py`.
    # Импорт мягкий по той же причине: падает один модуль, а не весь шард.
    try:
        reg["zal_fable3"] = __import__("zal_fable3")
    except Exception as exc:
        print(f"  приёмы зала G01/G48/G44/G18 недоступны: "
              f"{type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
    # ГРАФИКА И КАРТЫ — В РЕЕСТР (2026-10-26, улов `usuario-e8`).
    # До этого дня порядок выбора средств «видео → карты и графика → движение
    # → остаток текст» был НЕВЫПОЛНИМ на двух ступенях из четырёх: рисовальщик
    # знал только текстовые виды (цитаты, тезисы, расстановка сил, таймлайн),
    # а `charts.py` (11 видов) и `datamap.py` лежали в `fullcycle/` и в облако
    # не уезжали вовсе. Отсюда и провал 23.10 («галимая сраная презентация
    # PowerPoint»: 28 текстовых карточек из 62 сцен, карт и графиков ноль) —
    # у вкладки физически не было другого средства.
    # Импорт мягкий: модуль, который не встал (нет numpy, нет папки geo),
    # не должен ронять рисовку остальных карточек ролика.
    for name in ("charts", "datamap"):
        try:
            reg[name] = __import__(name)
        except Exception as exc:
            print(f"  вид «{name}» недоступен: {type(exc).__name__}: {exc}",
                  file=sys.stderr, flush=True)
    # КАРТА-БРИФИНГ УКРАИНА/ЧЁРНОЕ МОРЕ (24.11.2026, его слово «раскатай,
    # применим»). Живёт в `template/`, явно вписана в копирование
    # `cards_cloud.py` (сам движок + подложка 160 КБ + словарь мест).
    # Импорт мягкий: не встал numpy/PIL на раннере — падает один вид.
    try:
        reg["karta_brifing_news"] = __import__("karta_brifing_news")
    except Exception as exc:
        print(f"  вид «karta_brifing» недоступен: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # D9/D13 ИЗ KINO-DOK (24.11.2026, его слово «перетащить к себе»).
    # Перенесены один в один из `~/kino-kissinger/engine/hook.py`/`hook3.py`,
    # без привязки к фильму. Импорт мягкий по тому же принципу.
    try:
        reg["kino_dok_text"] = __import__("kino_dok_text")
    except Exception as exc:
        print(f"  виды «dok_word»/«dok_title» недоступны: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # D3/D6 ИЗ KINO-DOK (24.11.2026, его слово «желательные, не
    # обязательные»): два отдельных модуля, импорт мягкий по одному —
    # падение мозаики не должно ронять стену карточек и наоборот.
    try:
        reg["kino_dok_wall"] = __import__("kino_dok_wall")
    except Exception as exc:
        print(f"  вид «dok_wall» недоступен: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    try:
        reg["kino_dok_mosaic"] = __import__("kino_dok_mosaic")
    except Exception as exc:
        print(f"  вид «dok_mosaic» недоступен: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # D1 ИЗ KINO-DOK (03.12.2026, его вопрос — «привести в работоспособный
    # механизм» весь список кандидатов). Перенесён один в один из
    # `~/kino-kissinger/engine/hook2.py` (`tv`/`room`). Импорт мягкий.
    try:
        reg["kino_dok_tv"] = __import__("kino_dok_tv")
    except Exception as exc:
        print(f"  вид «tv_v_komnate» недоступен: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # D16 ИЗ KINO-DOK (03.12.2026, та же причина) — `~/kino-kissinger/
    # engine/hook3.py:timeline`. Импорт мягкий.
    try:
        reg["kino_dok_timeline"] = __import__("kino_dok_timeline")
    except Exception as exc:
        print(f"  вид «shkala_vremeni» недоступен: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # D21 (03.12.2026, та же причина) — `sceny_kodom.nochnoy_dom`, но как
    # ОБЫЧНАЯ карточка (без камеры, без режима "cli" остальных девяти
    # «длинных сцен» этого же файла — дом статичен, двигаться нечему).
    try:
        reg["sceny_kodom"] = __import__("sceny_kodom")
    except Exception as exc:
        print(f"  вид «nochnoy_dom» недоступен: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # ДВЕНАДЦАТЬ КАРТОЧЕК ИЗ «ВЕРИЦЫ» (27.11.2026, принято 26.11 — его слово,
    # план в effects-library/OPEN-ITEMS.md). Перенесены один в один, без
    # привязки к фильму, как и kino_dok_text выше. Импорт мягкий: падение
    # одного модуля не должно ронять весь шард ролика.
    try:
        reg["verica_cards"] = __import__("verica_cards")
    except Exception as exc:
        print(f"  карточки «Верицы» недоступны: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # ВОСЕМЬ КАРТОЧЕК ИЗ «ОЛЬГИ» (27.11.2026, план в
    # effects-library/OPEN-ITEMS.md, раздел O-список). Тот же мягкий импорт.
    try:
        reg["olga_cards"] = __import__("olga_cards")
    except Exception as exc:
        print(f"  карточки «Ольги» недоступны: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # ДВАДЦАТЬ КАРТОЧЕК ИЗ «ШАМАНОВ» (12.12.2026, его прямой отбор на
    # дашборде библиотеки эффектов — «забрать именно так, как сделал
    # Fable»). `shamany_cards` зовёт `shamany_core` как `C` — тот же объект
    # модуля нужен в реестре ОТДЕЛЬНО, иначе `patch_fonts` не найдёт и не
    # починит пути к PTSerif-шрифтам (та же мина, что у всех видов выше).
    # Импорт мягкий: падение одного модуля не должно ронять весь шард.
    try:
        reg["shamany_cards"] = __import__("shamany_cards")
        reg["shamany_core"] = __import__("shamany_core")
    except Exception as exc:
        print(f"  карточки «Шаманов» недоступны: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    # ВИДЕО-ОКНО (29.11.2026): маленькое видео из георадара (ниже порога
    # сцены 800 px) в своей рамке, рядом факты — та же техника, что у
    # карточек «Ольги» (`olga_core.py`), плюс класс чтения кадров видео.
    # Импорт мягкий по тому же принципу: падение одного вида не должно
    # ронять весь шард ролика.
    try:
        reg["video_okno"] = __import__("video_okno")
    except Exception as exc:
        print(f"  вид «video_okno» недоступен: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)
    return reg


# КОРОТКОЕ ИМЯ ВИДА ДЛЯ БОЕВЫХ ОБЁРТОК (06.11). Задание из `cards/queue/`
# может звать элемент полным именем `модуль.функция`, но это имя уезжает в
# `scenes.json` как `source: card:<вид>` и попадает на дашборд и в приёмку.
# Точка в источнике читается людьми как путь к файлу, поэтому у видов,
# открытых боевому сборщику, есть короткое имя.
ALIAS = {
    # восемь видов 26.12.2026 (novye_2612.py)
    "karta_rasstoyanie": "novye_2612.karta_rasstoyanie", "odna_doroga": "novye_2612.odna_doroga", "granica_es": "novye_2612.granica_es",
    "dolya": "novye_2612.dolya", "dve_mery": "novye_2612.dve_mery", "protiv": "novye_2612.protiv", "publikaciya": "novye_2612.publikaciya",
    "kto_podpishet": "novye_2612.kto_podpishet",
    # ночная сотня 27.12 (novye_2712.py)
    "front_sdvig": "novye_2712.front_sdvig", "radius_ohvata": "novye_2712.radius_ohvata", "marshrut_evakuacii": "novye_2712.marshrut_evakuacii", "dolya_strany": "novye_2712.dolya_strany", "dve_strany_cifry": "novye_2712.dve_strany_cifry", "tri_stolicy": "novye_2712.tri_stolicy", "udar_i_obekt": "novye_2712.udar_i_obekt", "spornaya_granica": "novye_2712.spornaya_granica", "flagi_na_stolicah": "novye_2712.flagi_na_stolicah", "strelka_nastupleniya": "novye_2712.strelka_nastupleniya", "tri_stolbika": "novye_2712.tri_stolbika", "kolco_doli": "novye_2712.kolco_doli", "schetchik_deneg": "novye_2712.schetchik_deneg", "termometr": "novye_2712.termometr", "bylo_stalo": "novye_2712.bylo_stalo", "lestnica_etapov": "novye_2712.lestnica_etapov", "obratny_otschet": "novye_2712.obratny_otschet", "stopka_kupyur": "novye_2712.stopka_kupyur", "masshtab_kletki": "novye_2712.masshtab_kletki", "sto_chelovek": "novye_2712.sto_chelovek", "punkt_dogovora": "novye_2712.punkt_dogovora", "mashinka": "novye_2712.mashinka", "gazeta_shapka": "novye_2712.gazeta_shapka", "nota_podpis": "novye_2712.nota_podpis", "shtamp_sekretno": "novye_2712.shtamp_sekretno", "messendzher_post": "novye_2712.messendzher_post", "obeshchali_sdelali": "novye_2712.obeshchali_sdelali", "protokol_golosovaniya": "novye_2712.protokol_golosovaniya", "kalendar_dedlayn": "novye_2712.kalendar_dedlayn", "citata_na_blanke": "novye_2712.citata_na_blanke", "siluet_rol_svyazi": "novye_2712.siluet_rol_svyazi", "dva_siluet_stol": "novye_2712.dva_siluet_stol", "organigramma": "novye_2712.organigramma", "rokirovka": "novye_2712.rokirovka", "tribuna_pustoy_zal": "novye_2712.tribuna_pustoy_zal", "golos_iz_trubki": "novye_2712.golos_iz_trubki", "pustoy_stul": "novye_2712.pustoy_stul", "beydzh": "novye_2712.beydzh", "kreslo_tablichka": "novye_2712.kreslo_tablichka", "gruppa_podsvetka": "novye_2712.gruppa_podsvetka", "vopros_tri_podzagolovka": "novye_2712.vopros_tri_podzagolovka", "pesochnye_chasy": "novye_2712.pesochnye_chasy", "tri_zuma": "novye_2712.tri_zuma", "dva_slova_razlom": "novye_2712.dva_slova_razlom", "pustaya_ramka": "novye_2712.pustaya_ramka", "tri_fakta_kaskad": "novye_2712.tri_fakta_kaskad", "otschet_do_sobytiya": "novye_2712.otschet_do_sobytiya", "zagolovok_izdaniya": "novye_2712.zagolovok_izdaniya", "karta_fon_vopros": "novye_2712.karta_fon_vopros", "siluety_i_vopros": "novye_2712.siluety_i_vopros", "kupol_pvo": "novye_2712.kupol_pvo", "traektoriya_rakety": "novye_2712.traektoriya_rakety", "roy_dronov": "novye_2712.roy_dronov", "zona_bezopasnosti": "novye_2712.zona_bezopasnosti", "okop_liniya": "novye_2712.okop_liniya", "korabl_siluet": "novye_2712.korabl_siluet", "aerodrom_tochki": "novye_2712.aerodrom_tochki", "poteri_shkala": "novye_2712.poteri_shkala", "brigada_sostav": "novye_2712.brigada_sostav", "front_glubina": "novye_2712.front_glubina", "kurs_valyut": "novye_2712.kurs_valyut", "barrel_cena": "novye_2712.barrel_cena", "truba_gaz": "novye_2712.truba_gaz", "zamok_sankcii": "novye_2712.zamok_sankcii", "torty_byudzhet": "novye_2712.torty_byudzhet", "vesy_import_eksport": "novye_2712.vesy_import_eksport", "monety_padayut": "novye_2712.monety_padayut", "birzha_svechi": "novye_2712.birzha_svechi", "schet_na_oplatu": "novye_2712.schet_na_oplatu", "dolg_schetchik": "novye_2712.dolg_schetchik", "srochno_plashka": "novye_2712.srochno_plashka", "svodka_dnya": "novye_2712.svodka_dnya", "chasy_mirovye": "novye_2712.chasy_mirovye", "pogoda_fronta": "novye_2712.pogoda_fronta", "tablo_vyletov": "novye_2712.tablo_vyletov", "bars_citat": "novye_2712.bars_citat", "schetchik_prosmotrov": "novye_2712.schetchik_prosmotrov", "dva_ekrana": "novye_2712.dva_ekrana", "infopanel_strany": "novye_2712.infopanel_strany", "timer_efira": "novye_2712.timer_efira", "marker_slovo": "novye_2712.marker_slovo", "zacherknuto_zameneno": "novye_2712.zacherknuto_zameneno", "slovar_karta": "novye_2712.slovar_karta", "chat_perevod": "novye_2712.chat_perevod", "slovo_vzryv": "novye_2712.slovo_vzryv", "podcherk_begushchiy": "novye_2712.podcherk_begushchiy", "kavychki_krupno": "novye_2712.kavychki_krupno", "schetchik_slov": "novye_2712.schetchik_slov", "kontrast_shrift": "novye_2712.kontrast_shrift", "lupa_po_tekstu": "novye_2712.lupa_po_tekstu",
    "perevod_termina": "novye_2612.perevod_termina", "hronika_lenta": "novye_2612.hronika_lenta", "schetchik_dney": "novye_2612.schetchik_dney",
    "karta_udar": "novye_2612.karta_udar", "tsitata_slova": "novye_2612.tsitata_slova", "vesy": "novye_2612.vesy", "dva_chisla": "novye_2612.dva_chisla",
    "marshrut_stolic": "novye_2612.marshrut_stolic", "dosye_shtamp": "novye_2612.dosye_shtamp", "tablo_golosov": "novye_2612.tablo_golosov",
    # A34 на полке библиотеки: слабое фото — маленьким, в своём окне.
    "photo": "photo_card.photo_card",
    # ГАЗЕТНАЯ ВЫРЕЗКА (06.11): источник сцены пишется `card:vyrezka` и
    # `card:vyrezka_kontur` — короткими именами, без точки.
    "vyrezka": "vyrezka.gazeta",
    "vyrezka_kontur": "vyrezka.figura",
    # КОЛЛАЖ ИЗ ВЫРЕЗАННЫХ ФИГУР (14.12.2026): `card:kollazh`, без точки.
    "kollazh": "vyrezka.figura_kollazh",
    "oskolki": "oskolki.oskolki", "pritsel": "pritsel.pritsel",
    # БЕЛЫЙ ЗАЛ (11.11): источник сцены пишется `card:zal`, без точки.
    "zal": "zal_scene.zal",
    # ВОСЕМЬ ПРИЁМОВ ЗАЛА (11.11): источник сцены — `card:zal_slova` и так
    # далее. Заводя сюда новый вид, не забудь ТРИ других места, иначе он
    # тихо не доедет: `card_put.VIEWS` (дверь), `_registry` выше (импорт)
    # и `cards_cloud.CODE`/явное копирование файла (посылка в облако).
    "zal_slova": "zal_scenes2.zal_slova",
    "zal_pol": "zal_scenes2.zal_pol",
    "zal_kub": "zal_scenes2.zal_kub",
    "zal_makety": "zal_scenes2.zal_makety",
    "zal_shkala": "zal_scenes2.zal_shkala",
    "zal_efir": "zal_scenes2.zal_efir",
    # ЕЩЁ ДВА ПРИЁМА ТОГО ЖЕ ЗАЛА (11.11, вечер): G17 — счётчик кадров,
    # G25 — разворот панели в полный экран и обратно. Живут в том же
    # `template/zal_scenes2.py`, поэтому в облако едут уже существующей
    # строкой `cards_cloud.py` — отдельного файла слать не надо.
    "zal_schetchik": "zal_scenes2.zal_schetchik",
    # G25 ЗАМЕНЁН НОВОЙ РЕАЛИЗАЦИЕЙ 13.11 по его прямому слову: «если это
    # обновлённая версия, то её менять. Старую удалять, а новую ставить».
    # Имя вида в бою прежнее (`card:zal_ekran`), дублей не заводим; старая
    # реализация осталась в `zal_scenes2.py` под именем `zal_ekran_opus_1111`
    # и никуда не подключена.
    "zal_ekran": "zal_fable3.zal_ekran",
    # ЧЕТЫРЕ ПРИЁМА, УТВЕРЖДЁННЫЕ ИМ 13.11 ВЕЧЕРОМ (разбор FABLE, пункты
    # 70-73 очереди). Живут в ОТДЕЛЬНОМ `template/zal_fable3.py`, поэтому он
    # вписан в `cards_cloud.py` явной строкой: без неё вид молча не доедет,
    # а прогон отчитается успехом (класс 24.10).
    "zal_g01": "zal_fable3.zal_g01",
    "zal_g48": "zal_fable3.zal_g48",
    "zal_g44": "zal_fable3.zal_g44",
    "zal_g18": "zal_fable3.zal_g18",
    # КАРТА-БРИФИНГ УКРАИНА (24.11.2026): источник сцены — `card:karta_brifing`.
    # Заводя новый вид, не забудь ТРИ других места — `card_put.VIEWS` (дверь),
    # `_registry` выше (импорт) и `cards_cloud.py`/явное копирование файлов.
    "karta_brifing": "karta_brifing_news.ua_theater",
    # D9/D13 ИЗ KINO-DOK (24.11.2026): источники сцены — `card:dok_word` и
    # `card:dok_title`, без точки.
    "dok_word": "kino_dok_text.dok_word",
    "dok_title": "kino_dok_text.dok_title",
    # D10 (03.12.2026, его вопрос «почему не положить») — та же причина.
    "tezisy_kartinka": "kino_dok_text.tezisy_kartinka",
    # D3/D6 ИЗ KINO-DOK (24.11.2026): источники сцены — `card:dok_mosaic` и
    # `card:dok_wall`, без точки.
    "dok_mosaic": "kino_dok_mosaic.dok_mosaic",
    "dok_wall": "kino_dok_wall.dok_wall",
    # D1/D16 ИЗ KINO-DOK (03.12.2026): источники сцены — `card:tv_v_komnate`
    # и `card:shkala_vremeni`, без точки.
    "tv_v_komnate": "kino_dok_tv.tv_v_komnate",
    "shkala_vremeni": "kino_dok_timeline.shkala_vremeni",
    "nochnoy_dom": "sceny_kodom.nochnoy_dom",
    # ДВЕНАДЦАТЬ КАРТОЧЕК ИЗ «ВЕРИЦЫ» (27.11.2026): источники сцены —
    # `card:kalendar`, `card:kartoteka` и так далее, без точки. Заводя новый
    # вид, не забудь ТРИ других места — `card_put.VIEWS` (дверь), `_registry`
    # выше (импорт) и `cards_cloud.CODE` (посылка файла в облако).
    "kalendar": "verica_cards.kalendar",
    "kartoteka": "verica_cards.kartoteka",
    # oscillo/schyot_palochek/liniya_zhizni ОТКЛОНЕНЫ его отбором 27.11.2026
    # (дашборд живых примеров) — сняты отсюда, код остался нетронутым в
    # `verica_cards.py`, вызывать просто больше нечем.
    "pismo": "verica_cards.pismo",
    "pereskaz": "verica_cards.pereskaz",
    "otschet_dney": "verica_cards.otschet_dney",
    "shtamp_lestnica": "verica_cards.shtamp_lestnica",
    "sortirovka": "verica_cards.sortirovka",
    "kompas": "verica_cards.kompas",
    "chertezh": "verica_cards.chertezh",
    # P16/P17 (03.12.2026, его вопрос «почему не положить») — та же причина.
    "pustaya_shkala": "verica_cards.pustaya_shkala",
    "shtamp_kaskad": "verica_cards.shtamp_kaskad",
    # P25/P26/P27/P29 из «Нострадамуса» (08.12.2026, его отбор на дашборде
    # библиотеки эффектов) — та же семья, что Верица выше.
    "dokument_podsvetka": "verica_cards.dokument_podsvetka",
    "kartochka_naklon": "verica_cards.kartochka_naklon",
    "stena_ulik": "verica_cards.stena_ulik",
    "poisk_naydeno": "verica_cards.poisk_naydeno",
    # P11/P12 из «Верицы» (08.12.2026, его повторный отбор на дашборде).
    "reshetka_schetchik": "verica_cards.reshetka_schetchik",
    "liniya_do_daty": "verica_cards.liniya_do_daty",
    # ВОСЕМЬ КАРТОЧЕК ИЗ «ОЛЬГИ» (27.11.2026): источники сцены — `card:otbivka`
    # и так далее, без точки. Тот же набор ТРЁХ мест, что выше у «Верицы».
    "otbivka": "olga_cards.otbivka",
    "zastavka": "olga_cards.zastavka",
    "stroki_faktov": "olga_cards.stroki_faktov",
    "krupnoe_chislo": "olga_cards.krupnoe_chislo",
    "schetchik_let": "olga_cards.schetchik_let",
    "cheklist": "olga_cards.cheklist",
    "karta_koltso": "olga_cards.karta_koltso",
    "polosy": "olga_cards.polosy",
    # O18/O24 (03.12.2026, его вопрос) — та же причина, тот же класс мины.
    "hronologiya": "olga_cards.hronologiya",
    "tezisy_nomer": "olga_cards.tezisy_nomer",
    # D17/D18 ИЗ KINO-DOK (03.12.2026, та же причина): живут в olga_cards.py
    # — та же карта, что у karta_koltso (`_map_base`/`_geo`/`_rings`).
    "karta_region_krupno": "olga_cards.karta_region_krupno",
    "zona_svechenie": "olga_cards.zona_svechenie",
    # ДВАДЦАТЬ КАРТОЧЕК ИЗ «ШАМАНОВ» (12.12.2026, его прямой отбор на
    # дашборде библиотеки эффектов): источники сцены — `card:badge` и так
    # далее, без точки. Тот же набор ТРЁХ мест, что у «Верицы»/«Ольги» —
    # `card_put.VIEWS` (дверь), `_registry` выше (импорт) и
    # `cards_cloud.py` (посылка файла в облако). СОЗНАТЕЛЬНО НЕ в
    # `card_put.VIEW_FN` — там это имя попало бы в чужую ветку сборки
    # kwargs (см. комментарий в `card_put.py` рядом с `VIEW_FN`).
    "badge": "shamany_cards.badge", "card_in": "shamany_cards.card_in",
    "chain_cards": "shamany_cards.chain_cards",
    "chrono_frame": "shamany_cards.chrono_frame",
    "city_polaroid": "shamany_cards.city_polaroid",
    "coin_layer": "shamany_cards.coin_layer",
    "dossier_empty": "shamany_cards.dossier_empty",
    "glitch": "shamany_cards.glitch",
    "note_typed": "shamany_cards.note_typed",
    "nine_cells": "shamany_cards.nine_cells",
    "video_card": "shamany_cards.video_card",
    "piramida": "shamany_cards.piramida",
    "portret_quote": "shamany_cards.portret_quote",
    "qa_scene": "shamany_cards.qa_scene",
    "search_ruler": "shamany_cards.search_ruler",
    "silhouette": "shamany_cards.silhouette",
    "stol_predmeta": "shamany_cards.stol_predmeta",
    "term_bar": "shamany_cards.term_bar",
    "timer_overlay": "shamany_cards.timer_overlay",
}


def resolve(view, reg):
    """«модуль.функция» → сама функция. Ничего, кроме реестра, не достать."""
    if "." not in view:
        return None
    mod, fn = view.split(".", 1)
    m = reg.get(mod)
    if m is None or fn.startswith("_"):
        return None
    return getattr(m, fn, None)


def render_jobs(jobs_path, outdir, fps=30, shard=None, postery=False):
    """shard = (i, n) — рисовать только i-ю часть из n (нумерация с 1).
    Полный комплект арсенала на 62 сцены одним потоком в таймаут не влезает,
    поэтому прогон идёт матрицей: n машин берут по куску заданий."""
    import quote_variants as qv
    FN = {"quote": None, "split": qv.quote_split, "tape": qv.quote_tape,
          "doc": qv.quote_doc, "strike": qv.quote_strike, "duel": qv.quote_duel,
          "pull": qv.quote_pull, "marker_serif": qv.marker_glyph,
          "paper_typed": qv.paper_typed, "paper_hand": qv.paper_hand,
          # КАРТОЧКИ РАЗБОРА — тоже в облако (2026-10-23). До этого дня у них
          # облачного пути НЕ БЫЛО вообще: `template/style_card.py` рисовал их
          # ТОЛЬКО на машине пользователя, а считать там нельзя ничего.
          "bullets": sc.bullets, "forces": sc.forces, "timeline": sc.timeline,
          # ОБЯЗАТЕЛЬНЫЙ СЛОЙ НА ФОТО (2026-10-23, его слово: «никаких
          # пустых фотографий вообще»). `attrib` — кадр с кикером и живой
          # красной точкой, `lower` — кадр с атрибуцией и репликой снизу.
          "attrib": sc.attrib_frame, "lower": sc.lower_third}
    import quote_paper as _qp
    FN["quote"] = _qp.quote_paper
    jobs = json.load(open(jobs_path, encoding="utf-8"))
    if shard:
        i, n = shard
        jobs = [j for k, j in enumerate(jobs) if k % n == (i - 1)]
        print(f"часть {i} из {n}: {len(jobs)} заданий", flush=True)
    os.makedirs(outdir, exist_ok=True)
    rep = []
    for job in jobs:
        view, sid = job["view"], int(job["scene"])
        # ПАЛИТРА КАНАЛА — ПЕРЕД КАЖДЫМ ЗАДАНИЕМ (2026-10-29). В одной посылке
        # едут карточки одного ролика, но ставить палитру один раз на прогон
        # нельзя: кэш холста живёт в модуле, и первый канал задал бы фон всем
        # следующим. `use_channel` сам сбрасывает кэш.
        sc.use_channel(job.get("channel") or job.get("kwargs", {}).get("watermark"))
        kw = dict(job.get("kwargs") or {})
        for seq in ("items", "rows", "events"):   # JSON отдаёт списки
            if isinstance(kw.get(seq), list):
                kw[seq] = tuple(kw[seq])
        # фото едет рядом с заданием: путь на машине пользователя раннеру не виден
        # пути к кадрам на машине пользователя раннеру не видны: все файлы
        # приехали рядом с заданием, поэтому любую строку-путь приводим к
        # локальному имени — на любой глубине структуры
        base_dir = os.path.dirname(jobs_path)

        # КОМБИНИРОВАННАЯ СТРОКА «путь=подпись»/«подпись=путь» (13.12.2026,
        # живой случай chain_cards сцены 67 — два пустых белых бланка вместо
        # фото). `--kadr`/`--item` кладут путь и подпись ОДНОЙ строкой через
        # «=» (порядок разный у разных видов): «cards/photo/card_067_1.jpg=
        # Транзит зерна через Беларусь» либо «текст=путь.jpg». Старая
        # проверка смотрела расширение в конце ВСЕЙ строки — для такой
        # строки конец это подпись, не путь, и путь внутри НЕ переписывался
        # на локальное имя. Карточка уезжала с относительным путём вида
        # «cards/photo/card_067_1.jpg», которого на раннере нет (файлы
        # лежат ПЛОСКО рядом с заданием) — `_page_card` не находил файл и
        # тихо рисовал пустой бланк с одной подписью. Та же правка, что в
        # `cards_cloud.py._files`/`_сверить` на машине пользователя.
        def _kadr_put(s):
            for часть in s.split("="):
                if часть.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov")):
                    return часть
            return None

        def _local(obj):
            if isinstance(obj, str):
                if obj.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov")):
                    return os.path.join(base_dir, os.path.basename(obj))
                _путь = _kadr_put(obj)
                if _путь is not None:
                    _новое_имя = os.path.join(base_dir, os.path.basename(_путь))
                    return obj.replace(_путь, _новое_имя)
                return obj
            if isinstance(obj, dict):
                return {k: _local(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [_local(v) for v in obj]
            if isinstance(obj, tuple):
                return tuple(_local(v) for v in obj)
            return obj

        kw = _local(kw)
        if job.get("cfg"):
            job["cfg"] = _local(job["cfg"])
        mp4 = os.path.join(outdir, f"scene_{sid:03d}.mp4")
        jpg = os.path.join(outdir, f"scene_{sid:03d}.jpg")
        t0 = time.time()
        # ОДНО УПАВШЕЕ ЗАДАНИЕ НЕ ВАЛИТ ЧАСТЬ (2026-10-23): раньше исключение
        # на одной сцене уносило все десять клипов своей машины.
        try:
            # `mode` берём ЗДЕСЬ (23.10, блокер `usuario-21`): переменная
            # использовалась в вызове, а определялась только ВНУТРИ
            # `_render_one` — NameError бил все виды подряд, 0 из 5 карточек.
            # Снаружи это выглядело как успешный прогон: джоб `success`,
            # артефакт 140 байт, «готово: 0 из 5».
            if not _render_one(FN, job, sid, view, kw, job.get("mode") or "frame",
                               mp4, jpg, jobs_path, fps, postery):
                continue
        except Exception as e:
            print(f"  сцена {sid} ({view}): УПАЛО — {type(e).__name__}: {e}",
                  file=sys.stderr, flush=True)
            continue
        took = time.time() - t0
        print(f"  сцена {sid} ({view}): {job['dur']} с, {took:.1f} с счёта",
              flush=True)
        rep.append({"scene": sid, "view": view, "dur": job["dur"],
                    "seconds_spent": round(took, 1)})
    json.dump(rep, open(os.path.join(outdir, "report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return rep


def _render_one(FN, job, sid, view, kw, mode, mp4, jpg, jobs_path, fps,
                postery=False):
    """postery=True — рисуем ТОЛЬКО постер-кадр, без видео.
    27.12: kw["fon"] — путь к подложке (fon_karty); снимаем из kwargs (виды его не знают) и ставим глобально.

    Нужно для правки макетов: проверка безопасной зоны (`template/safe_area.py`)
    смотрит кадр, а полный клип каждого вида — это 50 с счёта, которого на
    машине пользователя быть не должно. Кадр рисуется одним PIL-проходом за
    десятые доли секунды, поэтому весь комплект видов ролика проверяется
    локально за минуту и БЕЗ облака.
    """
    try:
        import fon_karty as _fk2
        _fk2.ustanovit(kw.pop("fon", None) if isinstance(kw, dict) else None)
    except Exception:
        pass
    if True:
        mode = job.get("mode") or "frame"
        reg = _registry()
        if FONTS:
            for _m in reg.values():
                patch_fonts(_m, FONTS)
        fn = FN.get(view) or resolve(ALIAS.get(view, view), reg)
        if fn is None and mode != "cli":   # у cli вида нет, есть свой скрипт
            print(f"  сцена {sid}: вид «{view}» не разрешён — пропуск", file=sys.stderr,
                  flush=True)
            return False
        if mode == "cli" and postery:
            print(f"  сцена {sid} ({view}): cli-вид, постера нет — пропуск",
                  flush=True)
            return False
        if mode == "cli":
            # КАРТОЧКИ ВТОРОГО СКИЛЛА (глава / факт / досье) — отдельные
            # скрипты со своим языком оформления. Едут в облако папкой `stv`.
            import subprocess as _sp
            stv = os.path.join(os.path.dirname(jobs_path), "stv")
            script = os.path.join(stv, job["script"])
            argv = ["python3", script]
            if job.get("cfg"):
                cfgp = os.path.join(os.path.dirname(jobs_path), f"cfg_{sid:03d}.json")
                json.dump(job["cfg"], open(cfgp, "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
                argv += [cfgp, mp4]
            else:
                argv += [str(x) for x in job.get("argv", [])] + [mp4, str(job["dur"])]
            r = _sp.run(argv, capture_output=True, text=True)
            if r.returncode != 0 or not os.path.exists(mp4):
                print(f"  сцена {sid}: {job['script']} упал — "
                      f"{(r.stderr or r.stdout or '').strip()[:200]}",
                      file=sys.stderr, flush=True)
                return False
        elif mode == "clip":
            if not postery:
                fn(mp4, seconds=float(job["dur"]), fps=fps, **kw)
            # ПОСТЕР ДЛЯ КЛИПОВЫХ ЭЛЕМЕНТОВ (2026-10-23): без него в ячейку
            # дашборда подставлялся исходный кадр сцены, и выглядело это как
            # «элемент пустой». Рисуем кадровой парой того же элемента.
            PAIR = {"devices.device_clip": "devices.device_scene",
                    "torn_split.torn_split_clip": "torn_split.torn_split",
                    "torn_split.photo_seam_clip": "torn_split.photo_seam",
                    "torn_photo.torn_clip": "torn_photo.torn_photo"}
            pf = resolve(PAIR.get(view, ""), reg)
            if pf is not None:
                try:
                    pf(out=jpg, **kw)
                except Exception as e:
                    print(f"  сцена {sid}: постер не нарисован ({type(e).__name__})",
                          file=sys.stderr, flush=True)
        elif mode == "scroll":
            cf = resolve(job["canvas"], reg)
            if cf is None:
                print(f"  сцена {sid}: полотно «{job.get('canvas')}» не разрешено",
                      file=sys.stderr, flush=True)
                return False
            page = cf(**kw)
            if postery:
                page.crop((0, 0, sc.W, min(sc.H, page.size[1]))).convert(
                    "RGB").save(jpg, quality=92)
            else:
                sc.scroll_clip(page, mp4, seconds=float(job["dur"]),
                               direction=job.get("direction", "up"), fps=fps)
        else:
            # ОТКАТ 23.10: накладывать свой кикер поверх утверждённого элемента
            # нельзя — «один в один с арсеналом, никаких самостоятельных
            # выкрутасов при сборке». Слой атрибуции ставится только там, где он
            # есть в самом элементе.
            at = None
            if at:
                wrapped = attrib_wrap(fn, kw, at.get("text", ""), at.get("sub", ""),
                                      at.get("watermark", "") or kw.get("watermark", ""))
                wrapped(out=jpg)
                sc.render_anim(wrapped, {}, float(job["dur"]), mp4, fps=fps,
                               anim_seconds=float(job.get("anim") or 2.6),
                               tail_zoom=float(job.get("tail_zoom") or 0.045),
                               sfx_out=True)
                return True
            fn(out=jpg, **kw)
            if not postery:
                sc.render_anim(fn, kw, float(job["dur"]), mp4, fps=fps,
                               anim_seconds=float(job.get("anim") or 2.6),
                               tail_zoom=float(job.get("tail_zoom") or 0.045),
                               sfx_out=True)
        return True


if __name__ == "__main__":
    argv = [a for a in sys.argv[1:]]
    shard = None
    for a in list(argv):
        if a.startswith("--shard"):
            val = a.split("=", 1)[1] if "=" in a else argv[argv.index(a) + 1]
            i, n = val.split("/")
            shard = (int(i), int(n))
            argv = [x for x in argv if x != a and x != val]
    postery = "--postery" in argv
    argv = [a for a in argv if a != "--postery"]
    out = argv[0] if argv else "cards_out"
    jobs = os.environ.get("VIDEORYAD_JOBS") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "jobs.json")
    if os.path.exists(jobs):                 # есть задания ролика — рисуем их
        rep = render_jobs(jobs, out, shard=shard, postery=postery)
        print("итого:", round(sum(r["seconds_spent"] for r in rep), 1), "с на",
              len(rep), "карточек")
        raise SystemExit(0)
    views = argv[1:] or list(VIEWS)
    rep = [render(v, out) for v in views]
    json.dump(rep, open(os.path.join(out, "report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("итого:", round(sum(r["seconds_spent"] for r in rep), 1), "с на",
          len(rep), "видов")
