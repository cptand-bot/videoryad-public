#!/usr/bin/env bash
# ДВИЖОК ВИДЕОРЯДА ПО ОБРАЗЦУ — одной командой для любой модели (15.12.2026, его слово: «чтобы Sonnet запускал
# на любой теме и получал вменяемый видеоряд целиком — динамика, удержание, саунд-дизайн»).
#
#   bash template/dvizhok.sh <проект news-video> podgotovka [--golova <scenes.json первой минуты>] [--granica 60.6]
#       → заготовка dvizhok/anketa.json: модель заполняет её по ПЕРВАЯ-МИНУТА-РАЗБОР-ОБРАЗЦА.md §10 (минимум — вступление)
#   bash template/dvizhok.sh <проект> proverka                       → гейт анкеты и плотности (планы, удары, звук, петля) — без рендера
#   bash template/dvizhok.sh <проект> proba  [сцена t сцена t …]     → гейт + пробные кадры листом (локально, по одному кадру)
#   bash template/dvizhok.sh <проект> render [otrezok|all]           → пуш кода, релиз медиа, прогон в облаке (shest), ожидание,
#                                                                      забор фильма и листа проверки в <проект>-dvizhok/
# Движок живёт в клоне трубы shest: ~/projects/videoryad-cloud-shest/dvizhok/ (модули образца planeta/ + scenes.py по анкете).
set -u
PROJ="$(cd "${1:?проект}" && pwd)"; CMD="${2:?podgotovka|proba|render}"; shift 2
SK="$(cd "$(dirname "$0")/.." && pwd)"
CLONE="$HOME/projects/videoryad-cloud-shest"; DV="$CLONE/dvizhok"; REPO="aaa0562425887-ops/videoryad-public"
VA="$SK/cloud/va.sh"; NAME="$(basename "$PROJ")"; OUT="$PROJ-dvizhok"; mkdir -p "$OUT"
case "$CMD" in
  podgotovka)
    python3 "$DV/podgotovka.py" "$PROJ" "$@" || exit 1
    echo "ДАЛЬШЕ: заполни $DV/anketa.json (вступление обязательно, тело — по желанию), затем: dvizhok.sh $PROJ proba";;
  proverka)
    cd "$DV" && python3 proverka.py "$@";;
  proba)
    export KINO_ARCHIV="$DV/archiv"; rm -f "$OUT"/proba_*.jpg
    ( cd "$DV" && python3 proverka.py ) || { echo "ГЕЙТ ЗАКРЫТ: чини anketa.json по строкам ОШИБКА выше, потом снова proba"; exit 1; }
    PAIRS=("$@"); [ ${#PAIRS[@]} -eq 0 ] && PAIRS=(01 1.0 01 5.0 02 2.0 02 6.0 03 3.0 04 3.0 05 2.0 06 2.0)
    for ((i=0; i<${#PAIRS[@]}; i+=2)); do
      python3 "$DV/shard.py" "${PAIRS[i]}" "$OUT/proba_${PAIRS[i]}_${PAIRS[i+1]}.jpg" --frame "${PAIRS[i+1]}" 2>&1 | grep -i 'error\|Trace' | tail -2
    done
    python3 - "$OUT" <<'PY'
import sys, glob, os
from PIL import Image, ImageDraw
out = sys.argv[1]; fs = sorted(glob.glob(os.path.join(out, "proba_*.jpg")))
W, H, cols = 480, 270, 3; rows = (len(fs) + cols - 1) // cols
sh = Image.new("RGB", (cols * W, max(1, rows) * (H + 24)), (20, 20, 20)); d = ImageDraw.Draw(sh)
for i, f in enumerate(fs):
    im = Image.open(f).resize((W, H)); x = (i % cols) * W; y = (i // cols) * (H + 24)
    sh.paste(im, (x, y + 24)); d.text((x + 6, y + 4), os.path.basename(f), fill=(255, 230, 0))
sh.save(os.path.join(out, "proba_list.jpg"), quality=85); print("лист:", os.path.join(out, "proba_list.jpg"))
PY
    echo "СМОТРИ лист глазами (не субагентом): палитра одна, подписи есть, слово-удар на месте, чужих плашек нет";;
  render)
    OTR="${1:-all}"
    ( cd "$DV" && python3 proverka.py ) || { echo "ГЕЙТ ЗАКРЫТ: рендер не отправляю — чини anketa.json по строкам ОШИБКА"; exit 1; }
    cd "$CLONE" || exit 1
    git pull -q --rebase origin main 2>/dev/null || true
    SCENES="$(python3 -c "import json;print(json.dumps([s['id'] for s in json.load(open('$DV/timing.json'))['scenes']]))")"
    if [ "$OTR" != all ]; then
      SCENES="$(python3 -c "import json;print(json.dumps('$OTR'.split(',')))")"
    fi
    git add -A dvizhok .github/workflows/dvizhok.yml 2>/dev/null; git add -f dvizhok/voice.srt 2>/dev/null
    git -c user.name=dvizhok -c user.email=dvizhok@bot commit -q -m "dvizhok: $NAME" 2>/dev/null || true
    bash "$VA" shest git push -q origin HEAD:main || { echo "ОТКАЗ: пуш не прошёл"; exit 1; }
    TAG="dvizhok-media-$NAME"
    if ! bash "$VA" shest gh release view "$TAG" -R "$REPO" >/dev/null 2>&1; then
      bash "$VA" shest gh release create "$TAG" "$DV/media.tgz" -R "$REPO" -t "$TAG" -n "медиа движка: $NAME" || exit 1
    else
      bash "$VA" shest gh release upload "$TAG" "$DV/media.tgz" -R "$REPO" --clobber || exit 1
    fi
    OTRF=""; [ "$OTR" != all ] && OTRF="$OTR"
    bash "$VA" shest gh workflow run dvizhok.yml -R "$REPO" -f scenes="$SCENES" -f otrezok="$OTRF" -f media="$TAG" -f sborka=self -f ass=1 -f workers=4 || exit 1
    sleep 25
    RUN="$(bash "$VA" shest gh run list -R "$REPO" --workflow dvizhok.yml -L 1 --json databaseId -q '.[0].databaseId')"
    echo "ПРОГОН: $RUN · сцен $(echo "$SCENES" | tr -cd ',' | wc -c | awk '{print $1+1}') · жду (опрос раз в минуту)"
    while true; do
      S="$(bash "$VA" shest gh run view "$RUN" -R "$REPO" --json status,conclusion -q '"\(.status) \(.conclusion // "")"' 2>/dev/null)"
      case "$S" in completed*) break;; esac; sleep 60
    done
    echo "ПРОГОН $RUN: $S"
    bash "$VA" shest gh release download "dvizhok-$RUN" -R "$REPO" -D "$OUT" --clobber 2>&1 | tail -1
    F="$(ls -t "$OUT"/dvizhok-film-*.mp4 2>/dev/null | head -1)"
    [ -f "$F" ] || { echo "ОТКАЗ: фильма в релизе dvizhok-$RUN нет — смотри задания прогона: gh run view $RUN --log-failed"; exit 1; }
    echo "ФИЛЬМ: $F ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F" | cut -c1-6) с) · листы проверки: $OUT/list_*.jpg"
    echo "ДАЛЬШЕ: посмотреть листы и файл глазами рядом с образцом; на D: класть только после просмотра";;
  *) echo "podgotovka | proverka | proba | render"; exit 1;;
esac
