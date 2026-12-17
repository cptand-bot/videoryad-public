#!/usr/bin/env bash
# ОЗВУЧКА ЧЕРЕЗ ОБЛАКО — ОДНОЙ КОМАНДОЙ (08.11.2026).
#
#   bash cloud/ozvuchka_cloud.sh "<текст.txt>" ["ИМЯ ШАБЛОНА"]
#
# ЗАЧЕМ. С его машины адреса сервиса озвучки заблокированы провайдером
# (проверено с трёх точек: WSL, Windows и облако; из облака сервис отвечает,
# блокируются ровно два адреса Cloudflare, соседние в том же диапазоне
# работают). Поэтому зовём сервис с раннера GitHub, а mp3 и srt кладём рядом
# с текстом — как будто озвучивали локально.
#
# НИЧЕГО НЕ НАКАПЛИВАЕТСЯ (его прямой вопрос 08.11: «чтобы мы там по дисковой
# квоте не уперлись»):
#   · текст НЕ коммитится — едет параметром запуска, сжатый gzip+base64;
#   · репозиторий НЕ клонируется — файлы задания кладутся один раз через API;
#   · mp3 и srt приезжают артефактом и УДАЛЯЮТСЯ сразу после скачивания;
#   · в репозитории остаются только два маленьких файла задания.
#
# ВНИМАНИЕ: имена переменных ТОЛЬКО ЛАТИНИЦЕЙ. Кириллическое имя bash считает
# командой, и скрипт падает строкой «ЗДЕСЬ=…: No such file or directory»
# (поймано живьём 08.11 на первом запуске).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ACC="${OZVUCHKA_ACCOUNT:-cptand}"
# РЕЗЕРВНАЯ ОЗВУЧКА ИДЁТ В ПУБЛИЧНЫЙ РЕПОЗИТОРИЙ (09.11). Раньше дефолт
# стоял на приватном `videoryad-cloud`, где минуты невосполнимы, при том
# что workflow `ozvuchka` раскатан и активен на всех шести ПУБЛИЧНЫХ целях,
# где минуты не считаются вообще. Вход в gh остаётся по базовому аккаунту —
# у публичной цели он тот же каталог `gh-cptand`.
REPO="${OZVUCHKA_REPO:-cptand-bot/videoryad-public}"
export GH_CONFIG_DIR="$HOME/.config/gh-$ACC"

TEXT="${1:-}"
[ -f "$TEXT" ] || { echo "нужен файл текста"; exit 2; }
TPL="${2:-}"
if [ -z "$TPL" ]; then
  TPL="$(python3 - "$TEXT" <<'PY'
import sys, os
sys.path.insert(0, os.path.expanduser("~/.claude/skills/news-video/template"))
import ozvuchka as oz
print(oz.TEMPLATES.get(oz.channel_of(sys.argv[1]), ""))
PY
)"
fi
[ -n "$TPL" ] || { echo "не понял шаблон голоса: канал из пути не определился"; exit 2; }

NAME="$(basename "${TEXT%.*}" | tr ' ' '_' | tr -cd 'A-Za-z0-9_А-Яа-яЁё-')"

# текст приводим к utf-8 и сжимаем: входной параметр ограничен размером,
# 11 КБ статьи после gzip+base64 укладываются в ~5 КБ
TMP="$(mktemp -d)"
if iconv -f UTF-8 -t UTF-8 "$TEXT" >/dev/null 2>&1; then cp "$TEXT" "$TMP/t.txt"
else iconv -f CP1251 -t UTF-8 "$TEXT" > "$TMP/t.txt"; fi
PAYLOAD="$(gzip -9 -c "$TMP/t.txt" | base64 -w0)"
echo "текст $(wc -c < "$TMP/t.txt") знаков → параметр $(printf '%s' "$PAYLOAD" | wc -c) байт · шаблон: $TPL"

gh workflow run ozvuchka.yml -R "$REPO" \
   -f payload="$PAYLOAD" -f template="$TPL" -f name="$NAME" >/dev/null
echo "запущено в облаке, жду…"

RUN=""; CONCL=""
for _ in $(seq 1 180); do
  sleep 10
  read -r RUN STATUS CONCL < <(gh run list -R "$REPO" --workflow ozvuchka.yml -L1 \
      --json databaseId,status,conclusion -q '.[] | "\(.databaseId) \(.status) \(.conclusion)"')
  [ "$STATUS" = "completed" ] && break
done
if [ "$CONCL" != "success" ]; then
  echo "!! озвучка в облаке не удалась ($CONCL):"
  gh run view "$RUN" -R "$REPO" --log-failed 2>/dev/null | tail -15
  exit 1
fi

DEST="$(dirname "$TEXT")"
gh run download "$RUN" -R "$REPO" -n ozvuchka -D "$TMP/out"
BASE="$(basename "${TEXT%.*}")"
for f in "$TMP"/out/*; do
  [ -f "$f" ] || continue
  cp "$f" "$DEST/$BASE.${f##*.}"
done

# АРТЕФАКТ УБИРАЕМ СРАЗУ: звук весит 10-15 МБ, у бесплатного аккаунта
# хранилище Actions невелико, а файл нам уже не нужен — он лёг на диск.
for aid in $(gh api "repos/$REPO/actions/runs/$RUN/artifacts" -q '.artifacts[].id' 2>/dev/null); do
  gh api -X DELETE "repos/$REPO/actions/artifacts/$aid" >/dev/null 2>&1 || true
done
rm -rf "$TMP"
ls -la "$DEST/$BASE".mp3 "$DEST/$BASE".srt 2>/dev/null
echo "готово: mp3 и srt рядом с текстом, в облаке ничего не осталось"
