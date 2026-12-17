#!/usr/bin/env bash
# dash.sh — живые дашборды: чей, на каком порту, сколько ест, жив ли по HTTP.
#
#   dash.sh                 список
#   dash.sh --kill <pid>    погасить один (с проверкой, что это review.py)
#
# ЗАЧЕМ ОТДЕЛЬНЫЙ ИНСТРУМЕНТ (2026-10-22, улов `usuario-92`, две находки):
#
# 1. `pgrep -f "review.py --live planeta.scenes.json"` НЕ РАЗЛИЧАЕТ ВКЛАДКИ.
#    Файл сцен у двух роликов ПЛАНЕТЫ назывался одинаково, и pgrep вернул два
#    pid — один чужой. Вкладка едва не погасила чужой дашборд, освобождая
#    память. Различать можно ТОЛЬКО по рабочему каталогу процесса
#    (`/proc/<pid>/cwd`), что здесь и делается.
#
# 2. ДАШБОРД УБИВАЕТСЯ СИСТЕМОЙ ПРИ НЕХВАТКЕ ПАМЯТИ, И ССЫЛКА УМИРАЕТ МОЛЧА.
#    Один `review.py` на 89 сцен держит 600-780 МБ; при четырёх параллельных
#    вкладках на 8 ГБ это штатная ситуация, а не случайность: у `usuario-92`
#    дашборд упал через минуту ПОСЛЕ того, как адрес был отдан пользователю.
#    Поэтому здесь же печатается память каждого и остаток свободной, а живость
#    проверяется по HTTP, а не по наличию процесса (мёртвая оболочка процесса
#    остаётся, и `ps` врёт — это ловили ещё 11.10).
set -uo pipefail

_kill=""
[ "${1:-}" = "--kill" ] && _kill="${2:-}"

if [ -n "$_kill" ]; then
  if ! tr '\0' ' ' < "/proc/$_kill/cmdline" 2>/dev/null | grep -q 'review\.py'; then
    echo "pid $_kill — это НЕ review.py. Ничего не делаю." >&2
    exit 1
  fi
  _cwd="$(readlink -f "/proc/$_kill/cwd" 2>/dev/null)"
  kill "$_kill" 2>/dev/null && echo "погашен pid $_kill ($_cwd)" \
    || echo "не удалось погасить pid $_kill" >&2
  exit 0
fi

_total_mb=0
_found=0
for p in $(ss -ltnp 2>/dev/null | grep -oE 'pid=[0-9]+' | sort -u | cut -d= -f2); do
  tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null | grep -q 'review\.py' || continue
  _found=1
  port="$(ss -ltnp 2>/dev/null | grep -F "pid=$p," | grep -oE ':[0-9]+ ' | tr -d ': ' | head -1)"
  rss_kb="$(awk '/VmRSS/{print $2}' "/proc/$p/status" 2>/dev/null || echo 0)"
  mb=$(( rss_kb / 1024 ))
  _total_mb=$(( _total_mb + mb ))
  cwd="$(readlink -f "/proc/$p/cwd" 2>/dev/null)"
  title="$(curl -s --max-time 2 "http://localhost:${port}/review.html" 2>/dev/null \
           | grep -o '<title>[^<]*</title>' | sed 's/<[^>]*>//g')"
  if [ -n "$title" ]; then
    echo "  pid $p  порт $port  ${mb} МБ  ЖИВ   $title"
  else
    echo "  pid $p  порт $port  ${mb} МБ  НЕ ОТВЕЧАЕТ (оболочка процесса жива, сервер мёртв)"
  fi
  echo "        папка: $cwd"
done
[ "$_found" = 1 ] || echo "  живых дашбордов нет"

echo
free -m | awk 'NR==2{printf "  память: занято %d МБ, свободно %d, доступно %d (дашборды держат '"$_total_mb"' МБ)\n", $3, $4, $7}'
echo "  один дашборд на 80-90 сцен = 600-780 МБ. Четыре вкладки на 8 ГБ — впритык:"
echo "  гаси дашборд СДАННОГО ролика сразу:  $0 --kill <pid>"
