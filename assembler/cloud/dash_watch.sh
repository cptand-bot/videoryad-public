#!/usr/bin/env bash
# ПОВТОРНОЕ ОПОВЕЩЕНИЕ, ЕСЛИ ДАШБОРД 15 МИНУТ НЕ ТРОГАЛИ (2026-10-18).
#
# Прямая просьба пользователя: «присылает оповещение на рабочий стол, на
# телефон. И если в течение 15 минут я не правлю и не прикасаюсь к этому
# дашборду, и не отправляю его на сборку видеоряда — нужно прислать повторное
# оповещение». Только для дашбордов: готовый видеоряд и «сделано» не повторяем.
#
#   bash dash_watch.sh <url дашборда> "<текст>" [минуты=15] [повторов=4]
#
# Запускается САМ из notify.sh, когда оповещение про дашборд ушло успешно, —
# вкладкам ничего делать не надо.
#
# ЧТО СЧИТАЕТСЯ «ПРИКОСНУЛСЯ» (намеренно только действия руками):
#   .dashboard_touch   — любой POST дашборда (утвердил, заменил, забанил,
#                        загрузил своё, превью, причина отказа);
#   overlays.json, layout_journal.jsonl, needs_upload.json — правки;
#   ~/.cache/videoryad/<ролик>.texts.json|.source_dir — прошёл ship.sh,
#                        то есть ролик уехал на сборку.
# Открытие страницы и автоопрос состояния (GET раз в 2,5 с) НЕ считаются:
# иначе след был бы всегда свежим и напоминание не пришло бы никогда.
#
# Останавливается сам: порт перестал отвечать (дашборд закрыли), пользователь
# что-то тронул, или кончились повторы.
set -uo pipefail
url="${1:?нужен адрес дашборда}"
text="${2:-дашборд ждёт правок}"
mins="${3:-15}"
maxrep="${4:-4}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
log="$HOME/.cache/videoryad/dash_reminders.log"
mkdir -p "$(dirname "$log")"

port="$(printf '%s' "$url" | sed -nE 's#.*://[^:/]+:([0-9]+).*#\1#p')"
[ -n "$port" ] || { echo "dash_watch: в адресе нет порта: $url" >&2; exit 1; }

# Папка ролика = рабочий каталог процесса review.py, слушающего этот порт.
# Так надёжнее любого аргумента: вкладка могла позвать notify.sh откуда угодно,
# а ps/ss про чужую вкладку врут только про ЖИВОСТЬ, не про cwd.
pid="$(ss -ltnp 2>/dev/null | grep -F ":$port " | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2)"
proj=""
[ -n "${pid:-}" ] && proj="$(readlink -f "/proc/$pid/cwd" 2>/dev/null || true)"
if [ -z "$proj" ] || [ ! -d "$proj" ]; then
  echo "dash_watch: не нашёл папку ролика по порту $port — выхожу" >&2
  exit 1
fi
name="$(basename "$proj")"; name="${name%-cloud}"
echo "dash_watch: слежу за $proj (порт $port), напоминание через ${mins} мин, повторов до $maxrep"

newest_touch() {
  local n=0 t p
  for p in "$proj/.dashboard_touch" "$proj/overlays.json" \
           "$proj/layout_journal.jsonl" "$proj/needs_upload.json" \
           "$HOME/.cache/videoryad/$name.texts.json" \
           "$HOME/.cache/videoryad/$name.source_dir"; do
    [ -e "$p" ] || continue
    t="$(stat -c %Y "$p" 2>/dev/null || echo 0)"
    [ "$t" -gt "$n" ] && n="$t"
  done
  echo "$n"
}

start="$(date +%s)"
base="$(newest_touch)"      # что уже было на момент сдачи дашборда
rep=0
while [ "$rep" -lt "$maxrep" ]; do
  sleep 60
  # дашборд закрыли — напоминать больше не о чем
  if ! curl -s --max-time 5 -o /dev/null "$url"; then
    echo "dash_watch: $url не отвечает — дашборд закрыт, выхожу"
    exit 0
  fi
  now="$(newest_touch)"
  if [ "$now" -gt "$base" ]; then
    echo "dash_watch: пользователь тронул дашборд — напоминания сняты"
    exit 0
  fi
  if [ $(( $(date +%s) - start )) -ge $(( mins * 60 )) ]; then
    rep=$(( rep + 1 ))
    waited=$(( mins * rep ))
    DASH_WATCH=1 bash "$here/notify.sh" "Дашборд ждёт $waited мин" \
         "$text — не тронут $waited мин, ждёт правок или «собирай»" "$url" \
      || true
    # строка для вкладки-диспетчера: по ней она пошлёт оповещение на ТЕЛЕФОН
    printf '%s\t%s\t%s\t%s мин\n' "$(date +%H:%M)" "$name" "$url" "$waited" >> "$log"
    start="$(date +%s)"
  fi
done
echo "dash_watch: $maxrep напоминаний отправлено, больше не повторяю"
