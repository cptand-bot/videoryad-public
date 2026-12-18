#!/usr/bin/env bash
# ПЕРВАЯ МИНУТА = ВСТУПЛЕНИЕ ПО ОБРАЗЦУ, ДВИЖКОМ (с 15.12.2026 вечера, его слово: карточками первую минуту не собирать).
# Этот скрипт — единый вход; внутри зовётся template/dvizhok.sh. Старый путь (карточки конвейера) — pervaya_minuta_kartochki.sh,
# только по его прямому слову.
#
#   bash template/pervaya_minuta.sh <проект> <труба> [сек=60.6]            # шаг 1: podgotovka → анкета-заготовка, стоп: заполни анкету
#   bash template/pervaya_minuta.sh <проект> <труба> [сек] --proba         # шаг 2: гейт + пробные кадры листом (смотреть глазами)
#   bash template/pervaya_minuta.sh <проект> <труба> [сек] --osmotreno     # шаг 3: гейт + рендер вступления в облаке + файл на D: + оповещение
# <труба> принимается для совместимости: движок считает на shest (dvizhok/), труба конвейера не занимается.
set -u
SK="$(cd "$(dirname "$0")/.." && pwd)"; T="$SK/template"
PROJ="${1:?полный проект}"; PIPE="${2:?труба}"; SEC="${3:-60.6}"; MODE="${4:-}"
case "$SEC" in --proba|--osmotreno) MODE="$SEC"; SEC=60.6;; esac
PROJ="$(cd "$PROJ" && pwd)"
# ТРУБА ЭКСПОРТИРУЕТСЯ ЗДЕСЬ, А НЕ СНАРУЖИ (18.12.2026, тот же вечер, тот же
# класс дыры, что и П-0927/0928): скрипт берёт `$PIPE` аргументом, но сам
# НИКОГДА не делал `export VIDEORYAD_ACCOUNT` — вызовы `dvizhok.sh` внутри
# молча полагались на то, что снаружи уже экспортировано ТО ЖЕ САМОЕ
# значение. Если снаружи ничего не экспортировано или экспортировано другое
# — `dvizhok.sh` либо падает по `:?`, либо (хуже) рендерит не в ту трубу
# согласованно на всех шагах, и гейт сверки с `proekt.json` внутри
# `dvizhok.sh` этого НЕ ловит (там же `podgotovka`, там же и совпадёт).
export VIDEORYAD_ACCOUNT="$PIPE"
export VIDEORYAD_PERVAYA_MINUTA="$SEC"
GOLOVA=""; [ -f "$PROJ-pm/$(basename "$PROJ")-pm.scenes.json" ] && GOLOVA="--golova $PROJ-pm/$(basename "$PROJ")-pm.scenes.json"
case "$MODE" in
  "")
    bash "$T/dvizhok.sh" "$PROJ" podgotovka $GOLOVA --granica "$SEC" || exit 1
    echo "ШАГ 1 ГОТОВ. Заполни анкету вступления (ДВИЖОК-ИНСТРУКЦИЯ.md §2), затем:"
    echo "  bash $T/pervaya_minuta.sh $PROJ $PIPE $SEC --proba";;
  --proba)
    bash "$T/dvizhok.sh" "$PROJ" proba || exit 1
    echo "Лист посмотрен и чист → bash $T/pervaya_minuta.sh $PROJ $PIPE $SEC --osmotreno";;
  --osmotreno)
    # ТРУБА — ИЗ АРГУМЕНТА $PIPE, НЕ "shest" (18.12.2026, живой случай
    # usuario-58: на andiv-pub эта строка молча читала чужую dvizhok-папку
    # трубы shest — вкладка поймала и обошла весь скрипт руками, из-за чего
    # ушло отдельно и оповещение "файл на диске" ниже). "shest" был ЕДИНСТВЕННОЙ
    # трубой движка до раскатки 16.12 (см. dvizhok.sh — он сам уже берёт
    # VIDEORYAD_ACCOUNT динамически), эта обёртка тогда не обновилась следом.
    DV="$HOME/projects/videoryad-cloud-$PIPE/dvizhok"
    SC="$(python3 - "$DV/timing.json" "$SEC" <<'PY'
import json,sys
t=json.load(open(sys.argv[1]))['scenes']; g=float(sys.argv[2])
print(",".join(s['id'] for s in t if float(s['voice_start'])<g-0.05))
PY
)"
    bash "$T/dvizhok.sh" "$PROJ" render "$SC" || exit 1
    OUT="$PROJ-dvizhok"; F="$(ls -t "$OUT"/dvizhok-film-*.mp4 2>/dev/null | head -1)"
    DST="$(cat "$PROJ/.source_dir" 2>/dev/null)"; [ -d "$DST" ] || { echo "ОТКАЗ: папка темы на D: не найдена (.source_dir)"; exit 1; }
    TEMA="$(basename "$DST" | sed 's/^[0-9]*-//')"
    # dd+сверка хэша+оповещение — ОДНИМ ОБЩИМ СКРИПТОМ, не своим dd (18.12.2026,
    # см. cloud/dd_na_d.sh: та же причина, что и труба выше — свой dd здесь
    # означало отдельный, легко забываемый путь мимо оповещения).
    bash "$SK/cloud/dd_na_d.sh" "$F" "$DST/ПЕРВАЯ-МИНУТА-$TEMA.mp4" \
        "файл на диске" "ПЕРВАЯ МИНУТА (движок по образцу) — $TEMA: $DST/ПЕРВАЯ-МИНУТА-$TEMA.mp4" || exit 1
    echo "ФАЙЛ: $DST/ПЕРВАЯ-МИНУТА-$TEMA.mp4 ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F" | cut -c1-5) с) · листы: $OUT/list_*.jpg"
    echo "ДАЛЬШЕ: ничего. Стой и жди его просмотра.";;
  *) echo "режимы: (пусто) | --proba | --osmotreno"; exit 1;;
esac
