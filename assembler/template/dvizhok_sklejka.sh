#!/usr/bin/env bash
# СКЛЕЙКА ДВИЖКА: вступление (dvizhok) + хвост тела — ОДНИМ ОБЛАЧНЫМ ПРОГОНОМ,
# БЕЗ единой локальной команды ffmpeg (16.12.2026, его прямое слово "чини всё" +
# железобетонное правило "ресурсы ПК не трогать ВООБЩЕ"). Склейка и обрезка
# хвоста — тяжёлая операция на больших mp4, технически возможна на GitHub, значит
# ей там и место. Workflow уже был проверен живьём (usuario-34, olga-pub, 16.12).
#
#   bash template/dvizhok_sklejka.sh <труба> <body.mp4> <intro.mp4> <granica> [<имя итогового файла без .mp4>]
#
# <труба>   — та же труба, что держит тему (export VIDEORYAD_ACCOUNT не нужен,
#             труба передаётся сюда явным первым аргументом).
# <body.mp4> — готовый файл ОБЫЧНОГО конвейера (с первыми granica секундами
#             внутри — они и будут обрезаны).
# <intro.mp4> — утверждённый файл движка (вступление, 0..granica).
# <granica> — секунда, с которой у ТЕЛА начинается хвост (та же, что в proekt.json).
#
# Итог: <dirname body.mp4>/<имя>.mp4 — готовый ролик (вступление + хвост тела),
# и рядом файл-метка .dvizhok_sklejka_gotovo (json: что из чего, когда) — её
# смотрит гейт faza.sh sdacha, чтобы не путать полуфабрикат тела с готовым роликом.
set -u
ACC="${1:?труба}"; BODY="${2:?body.mp4}"; INTRO="${3:?intro.mp4}"; GRANICA="${4:?granica}"; OUTNAME="${5:-ГОТОВЫЙ-РОЛИК}"
SK="$(cd "$(dirname "$0")/.." && pwd)"
VA="$SK/cloud/va.sh"
[ -f "$BODY" ] || { echo "ОТКАЗ: нет файла тела: $BODY"; exit 1; }
[ -f "$INTRO" ] || { echo "ОТКАЗ: нет файла вступления: $INTRO"; exit 1; }
export VIDEORYAD_ACCOUNT="$ACC"
. "$SK/cloud/config.sh"
REPO="$(echo "$CLOUD_REPO_URL" | sed -E 's#^https://github.com/([^/]+/[^/.]+)(\.git)?$#\1#')"
STAMP="$(date -u +%s)"
INTRO_TAG="sklejka-in-intro-$STAMP"; BODY_TAG="sklejka-in-body-$STAMP"; OUT_TAG="sklejka-out-$STAMP"
DEST_DIR="$(dirname "$(cd "$(dirname "$BODY")" && pwd)/$(basename "$BODY")")"

# ЗАГРУЗКА ПОД ЛАТИНСКИМ ИМЕНЕМ, НЕ ПОД ИСХОДНЫМ (17.12.2026, живой случай
# usuario-86): тело конвейера обычно называется с кириллическим суффиксом
# («…-ВИДЕОРЯД.mp4»), и GitHub при загрузке ассета релиза молча ВЫРЕЗАЕТ
# кириллицу из имени (get.sh это уже знает и восстанавливает при СКАЧИВАНИИ
# — здесь же, при ЗАГРУЗКЕ, имя для workflow бралось basename() ДО того,
# как GitHub его исказил, и `gh release download -p "<то самое имя>"` внутри
# sklejka.yml не находил ассет вовсе — «no assets match the file pattern»,
# падение на любом теле с кириллицей в имени, то есть на КАЖДОЙ теме).
# Тег (ASCII по построению) — надёжное имя и для файла: жёсткая ссылка не
# тратит место на больших mp4, копия — запасной путь, если тома разные.
_INTRO_ASC="$DEST_DIR/$INTRO_TAG.mp4"; _BODY_ASC="$DEST_DIR/$BODY_TAG.mp4"
ln "$INTRO" "$_INTRO_ASC" 2>/dev/null || cp "$INTRO" "$_INTRO_ASC"
ln "$BODY" "$_BODY_ASC" 2>/dev/null || cp "$BODY" "$_BODY_ASC"
trap 'rm -f "$_INTRO_ASC" "$_BODY_ASC"' EXIT

echo "загружаю вступление и тело как временные релизы ($REPO)…"
bash "$VA" "$ACC" gh release create "$INTRO_TAG" "$_INTRO_ASC" -R "$REPO" -t "$INTRO_TAG" -n "временный вход склейки: вступление" || exit 1
bash "$VA" "$ACC" gh release create "$BODY_TAG" "$_BODY_ASC" -R "$REPO" -t "$BODY_TAG" -n "временный вход склейки: тело" || exit 1

echo "запускаю sklejka.yml (granica=$GRANICA)…"
bash "$VA" "$ACC" gh workflow run sklejka.yml -R "$REPO" \
  -f intro_tag="$INTRO_TAG" -f intro_asset="$(basename "$_INTRO_ASC")" \
  -f body_tag="$BODY_TAG" -f body_asset="$(basename "$_BODY_ASC")" \
  -f granica="$GRANICA" -f out_tag="$OUT_TAG" || exit 1
sleep 15
RUN="$(bash "$VA" "$ACC" gh run list -R "$REPO" --workflow sklejka.yml -L 1 --json databaseId -q '.[0].databaseId')"
echo "прогон $RUN — жду (опрос раз в 20с, обычно 2-5 мин)…"
while true; do
  S="$(bash "$VA" "$ACC" gh run view "$RUN" -R "$REPO" --json status,conclusion -q '"\(.status) \(.conclusion // "")"' 2>/dev/null)"
  case "$S" in completed*) break;; esac; sleep 20
done
echo "прогон $RUN: $S"
case "$S" in
  *success) ;;
  *) echo "ОТКАЗ: склейка не удалась — gh run view $RUN -R $REPO --log-failed"; exit 1;;
esac

OUT_MP4="$DEST_DIR/$OUTNAME.mp4"
bash "$VA" "$ACC" gh release download "$OUT_TAG" -R "$REPO" -p "final-$OUT_TAG.mp4" -D "$DEST_DIR" --clobber || exit 1
mv -f "$DEST_DIR/final-$OUT_TAG.mp4" "$OUT_MP4"
DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT_MP4" 2>/dev/null | cut -c1-6)"
echo "ГОТОВО: $OUT_MP4 ($DUR с)"

echo "убираю временные релизы с публичного хранилища…"
bash "$VA" "$ACC" gh release delete "$INTRO_TAG" -R "$REPO" --yes --cleanup-tag 2>&1 | tail -1
bash "$VA" "$ACC" gh release delete "$BODY_TAG" -R "$REPO" --yes --cleanup-tag 2>&1 | tail -1
bash "$VA" "$ACC" gh release delete "$OUT_TAG" -R "$REPO" --yes --cleanup-tag 2>&1 | tail -1

python3 - "$DEST_DIR" "$BODY" "$INTRO" "$GRANICA" "$OUT_MP4" "$DUR" <<'PY'
import json, os, sys, time
dest, body, intro, granica, out_mp4, dur = sys.argv[1:7]
marker = os.path.join(dest, ".dvizhok_sklejka_gotovo")
json.dump({
    "body": os.path.abspath(body), "intro": os.path.abspath(intro),
    "granica": granica, "out": os.path.abspath(out_mp4), "duration_sec": dur,
    "ts": time.strftime("%Y-%m-%d %H:%M"),
}, open(marker, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("метка записана:", marker)
PY
