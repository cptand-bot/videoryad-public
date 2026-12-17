#!/usr/bin/env bash
# ОДНОРАЗОВАЯ ПРОВЕРКА СБОРКИ — ДЛЯ ОПРОСА ДЕШЁВЫМ АГЕНТОМ (11.12.2026, его
# прямое слово: «заведи каждые 5 минут, пускай они опрашивают дешёвыми
# агентами»). Повод: `get.sh --wait` сам умеет ловить упавший прогон за
# 20-40с (см. правку П-0810), но пользователь хочет ДОПОЛНИТЕЛЬНЫЙ, не
# зависящий от одного процесса контроль — зовётся отдельно, раз в пять
# минут, субагентом `mehanika` (дёшево, без рассуждений, одна проверка).
#
#   bash cloud/va.sh <труба> bash cloud/sborka_status.sh <имя_темы>
#
# Печатает ОДНО слово первой строкой — ИДЁТ / УПАЛ / ГОТОВО / НЕ_НАЙДЕН —
# дальше подробности. Код выхода: 0 = ИДЁТ или ГОТОВО, 1 = УПАЛ, 2 = НЕ_НАЙДЕН.
# Ничего не ждёт, ничего не чинит — одна проверка и выход, повторный вызов
# через 5 минут делает сам вызывающий (цикл `ScheduleWakeup`/`loop`, не здесь).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if [ -z "${VIDEORYAD_ACCOUNT:-}" ]; then
  echo "sborka_status.sh: НЕ задан VIDEORYAD_ACCOUNT — зови через va.sh:" >&2
  echo "  bash $here/va.sh <труба> bash $here/sborka_status.sh <имя_темы>" >&2
  exit 2
fi
source "$here/config.sh"
name="${1:?usage: sborka_status.sh <имя_темы_в_очереди>}"
repo="${CLOUD_REPO_URL##*github.com[:/]}"; repo="${repo%.git}"

# СЛЕД ВЫЗОВА — ОБЯЗАТЕЛЬНО, НЕ НА СЛОВО (11.12.2026, его злое слово:
# «все мои требования в пустоту» — ДВА раза подряд в этот же день
# «принято» оказалось неправдой, вживую спрашивал и обе признались, что не
# опрашивали). Инструмент сам пишет каждый свой вызов — координатор
# проверяет ЭТОТ файл, а не ответ вкладки, когда хочет знать, выполняется
# ли правило на самом деле.
_sled="$HOME/.claude/skills/news-video/base/sborka_status_sled.log"
mkdir -p "$(dirname "$_sled")" 2>/dev/null || true
printf '%s\t%s\t%s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "${VIDEORYAD_ACCOUNT:-?}" "$name" >> "$_sled" 2>/dev/null || true

_row="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 10 \
         --json databaseId,status,conclusion,displayTitle,createdAt \
         --jq "[.[] | select(.displayTitle == \"queue: $name\")] | .[0] // empty" \
         2>/dev/null || true)"

if [ -z "$_row" ]; then
  echo "НЕ_НАЙДЕН"
  echo "  прогона «queue: $name» не вижу вовсе — либо ещё не отправлен, либо задание уже убрали из очереди."
  exit 2
fi

_st="$(printf '%s' "$_row" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("status",""))')"
_co="$(printf '%s' "$_row" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("conclusion",""))')"
_id="$(printf '%s' "$_row" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("databaseId",""))')"
_at="$(printf '%s' "$_row" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("createdAt",""))')"

if [ "$_st" != "completed" ]; then
  echo "ИДЁТ"
  echo "  id $_id, статус $_st, создан $_at — ждать дальше, следующая проверка через 5 минут."
  exit 0
fi

if [ "$_co" = "success" ]; then
  echo "ГОТОВО"
  echo "  id $_id, завершён успешно, создан $_at — забирай через get.sh (--wait заберёт сразу, без ожидания)."
  exit 0
fi

echo "УПАЛ"
echo "  id $_id, conclusion=$_co, создан $_at."
echo "  лог:  gh run view $_id -R $repo --log-failed"
echo "  Чини причину и отправляй сборку заново."
exit 1
