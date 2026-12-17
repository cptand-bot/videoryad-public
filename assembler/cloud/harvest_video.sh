#!/usr/bin/env bash
# ОТПРАВИТЬ ЗАДАНИЕ НА СБОР КЛИПОВ С ОФИЦИАЛЬНЫХ КАНАЛОВ ВЕДОМСТВ.
# В задание попадают только объекты с `need_video` — остальные фильтрует
# сам workflow.
#
#   bash cloud/va.sh rezerv bash cloud/harvest_video.sh [--layer ВЛАСТЬ-РОССИЯ]
#                                                 [--limit 20] [--want 25]
#
# Обязательно через `va.sh` — иначе задание уедет в репозиторий аккаунта по
# умолчанию (та же мина, что у sync_assembler.sh, память
# `reference_sync_assembler_one_repo`).
#
# Что делает: строит задание локально (мгновенно, это чистый json), кладёт его
# в репозиторий облака в `harvest/<стамп>/plan.json` и пушит. Триггер
# `paths: harvest/**` поднимает workflow `base-video.yml`, дальше всё
# считает облако: машина пользователя не участвует (его слово 23.10).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
skill="$(cd "$here/.." && pwd)"
source "$here/config.sh"
repo="${CLOUD_REPO_URL##*github.com[:/]}"; repo="${repo%.git}"

if [ -z "${VIDEORYAD_ACCOUNT:-}" ]; then
  echo "harvest.sh: НЕ задан VIDEORYAD_ACCOUNT — зови через va.sh:" >&2
  echo "  bash $here/va.sh rezerv bash $here/harvest.sh $*" >&2
  exit 1
fi

# план строим локально: это доли секунды и чистая арифметика по словарю
plan_tmp="$(mktemp -d)/plan.json"
python3 "$skill/base/harvest_plan.py" --out "$plan_tmp" "$@"

[ -d "$CLOUD_REPO_DIR/.git" ] || git clone --depth 1 --single-branch "$CLOUD_REPO_URL" "$CLOUD_REPO_DIR"
cd "$CLOUD_REPO_DIR"
git pull --quiet --ff-only || true

# СБОРЩИК ДОЛЖЕН БЫТЬ В ОБЛАКЕ. Проверяем НАЛИЧИЕМ ФАЙЛА В КЛОНЕ, а не
# верой в то, что раскатка когда-то прошла: без `base_harvest.py` джоб
# упадёт на первой же машине, уже заняв цель (класс «успех ≠ работа», 24.10).
if [ ! -f assembler/cloud/base_video.py ] || [ ! -f .github/workflows/base-video.yml ]; then
  echo "harvest.sh: в цели $repo нет сборщика базы — сначала раскатай код:" >&2
  echo "  bash $here/va.sh $VIDEORYAD_ACCOUNT bash $here/sync_assembler.sh" >&2
  exit 1
fi

stamp="$(date -u '+%Y%m%d-%H%M')"
dest="harvest-video/$stamp"
mkdir -p "$dest"
cp "$plan_tmp" "$dest/plan.json"
# СПРАВОЧНИК КАНАЛОВ ЕДЕТ ВМЕСТЕ С ЗАДАНИЕМ: папки `base/` в облаке нет
cp "$skill/base/channels.json" "$dest/channels.json"
n="$(python3 -c "import json,sys; print(len(json.load(open(sys.argv[1],encoding='utf-8'))['items']))" "$dest/plan.json")"

git add -A harvest-video
git commit -q -m "задание на сбор КЛИПОВ: $stamp ($n объектов)"
for _try in 1 2 3; do
  if git push --quiet; then break; fi
  echo "   пуш отбит (в репозиторий писал кто-то ещё) — подтягиваю и повторяю, попытка $_try" >&2
  git pull --rebase --quiet || true
  sleep 2
  [ "$_try" = 3 ] && { echo "!! harvest.sh: пуш отбит три раза, задание НЕ уехало" >&2; exit 1; }
done
sha="$(git rev-parse HEAD)"
echo
echo "задание отправлено: $dest ($n объектов) → $repo"

# ПРОГОН ПОЯВИЛСЯ ИЛИ НЕТ — ПРОВЕРЯЕМ, А НЕ НАДЕЕМСЯ. Пуш, на который не
# поднялся workflow, выглядит точно так же, как успешная отправка.
echo -n "ищу прогон по этому коммиту"
run=""
for _i in $(seq 1 20); do
  run="$(gh run list -R "$repo" --workflow base-video.yml -L 10 \
          --json databaseId,headSha,status \
          --jq ".[] | select(.headSha==\"$sha\") | .databaseId" 2>/dev/null | head -1 || true)"
  [ -n "$run" ] && break
  echo -n "."; sleep 6
done
echo
if [ -z "$run" ]; then
  echo "!! прогон не поднялся за 2 минуты. Запусти вручную:" >&2
  echo "   gh workflow run base-video.yml -R $repo" >&2
  exit 1
fi
echo "прогон: $run"
echo "смотреть:  bash $here/va.sh $VIDEORYAD_ACCOUNT gh run view $run -R $repo"
echo "забрать:   bash $here/va.sh $VIDEORYAD_ACCOUNT bash $here/harvest_get.sh $run --video"
