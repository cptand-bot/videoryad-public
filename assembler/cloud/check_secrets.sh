#!/usr/bin/env bash
# ЗАЩИТА ОТ УТЕЧКИ УЧЁТНЫХ ДАННЫХ ПЕРЕД ОТПРАВКОЙ (16.12.2026, повод: ключ
# GeoRadar ...f7fa9 уехал в публичный olga-pub мимо sync_assembler.sh — его
# добавил туда ручной/движковый коммит, а не штатная раскатка). Эта защита
# не зависит от того, КАКОЙ скрипт (sync_assembler.sh, dvizhok.sh, ручной
# git push) делает отправку — её вызывает git-хук pre-push (см. install_hook.sh
# в этой же папке), который стоит в каждом клоне и смотрит на КАЖДЫЙ пуш.
#
# Использование: check_secrets.sh <repo-dir> <old-sha> <new-sha>
#   <old-sha> может быть 40 нулей (новая ветка) или пустым (нет remote-ветки).
# Ничего секретного не печатает — только имена подозрительных файлов.
# exit 0 = чисто. exit 1 = похоже на учётные данные, отправку надо отменить.
#
# ВАЖНО (16.12.2026, найдено на муляже самим пользователем): нельзя смотреть
# только на разницу МЕЖДУ КОНЕЧНЫМИ деревьями old..new — если секрет добавлен
# одним коммитом и убран следующим В ТОМ ЖЕ ПУШЕ, итоговое дерево чистое, а
# секрет остаётся НАВСЕГДА в истории (ровно так ключ GeoRadar и утёк). Поэтому
# проверяем КАЖДЫЙ коммит диапазона отдельно (его собственный diff), а не
# дерево в конце.
set -euo pipefail
REPO="${1:?repo-dir}"; OLD="${2:-}"; NEW="${3:?new-sha}"
cd "$REPO"

ZERO="0000000000000000000000000000000000000000"

# Имя указывает на секрет само по себе (папка secrets/, ключи, credentials,
# service account, приватные ключи SSH/TLS) — список НАМЕРЕННО с запасом,
# ложное срабатывание дешевле утечки.
NAME_RE='(^|/)secrets?(/|$)|(^|/)\.env(\..*)?$|-?key\.json$|credentials[^/]*\.json$|service.?account[^/]*\.json$|\.pem$|\.p12$|(^|/)id_rsa'

# Диапазон коммитов, которые реально уезжают этим пушем. Пустой/нулевой OLD —
# это ПЕРВЫЙ push ветки: remote ничего про неё не знает, значит проверять
# нужно ВСЮ историю, достижимую из NEW (а не только итоговое дерево) — тем же
# путём, которым в реальном инциденте ключ уехал именно на первом пуше новой
# раскатки.
if [ -z "$OLD" ] || [ "$OLD" = "$ZERO" ]; then
  COMMITS="$(git rev-list "$NEW" 2>/dev/null || true)"
else
  COMMITS="$(git rev-list "$OLD".."$NEW" 2>/dev/null || true)"
fi

bad_names=()
bad_content=()
declare -A seen_names seen_content

while IFS= read -r c; do
  [ -z "$c" ] && continue
  # -r разворачивает по файлам, --no-commit-id убирает строку с хэшем.
  # Для merge-коммитов это покажет комбинированный diff — нам достаточно.
  while IFS= read -r f; do
    [ -z "$f" ] && continue
    if printf '%s' "$f" | grep -EqI "$NAME_RE"; then
      key="$c:$f"
      if [ -z "${seen_names[$f]:-}" ]; then bad_names+=("$f (коммит ${c:0:9})"); seen_names[$f]=1; fi
      continue
    fi
    # Содержимое — только если файл в ЭТОМ коммите существовал (не был
    # удалён им), маленький и текстовый.
    size="$(git cat-file -s "$c:$f" 2>/dev/null || echo 0)"
    if [ "$size" -gt 0 ] && [ "$size" -lt 200000 ]; then
      if git show "$c:$f" 2>/dev/null | grep -EqI 'BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|"private_key"[[:space:]]*:|"type"[[:space:]]*:[[:space:]]*"service_account"'; then
        if [ -z "${seen_content[$f]:-}" ]; then bad_content+=("$f (коммит ${c:0:9})"); seen_content[$f]=1; fi
      fi
    fi
  done < <(git diff-tree --no-commit-id --name-only -r "$c" 2>/dev/null)
done <<<"$COMMITS"

if [ "${#bad_names[@]}" -gt 0 ] || [ "${#bad_content[@]}" -gt 0 ]; then
  {
    echo "!! ОТПРАВКА ОТМЕНЕНА: похоже на учётные данные, НИЧЕГО НЕ УШЛО."
    [ "${#bad_names[@]}" -gt 0 ] && { echo "   по имени файла:"; printf '     %s\n' "${bad_names[@]}"; }
    [ "${#bad_content[@]}" -gt 0 ] && { echo "   по содержимому:"; printf '     %s\n' "${bad_content[@]}"; }
    echo "   Проверено по каждому коммиту диапазона отдельно — если секрет был добавлен и убран тем же пушем, это тоже ловится."
    echo "   Если это ложное срабатывание — скажи явно, какой файл пропустить, не обходи проверку молча."
  } >&2
  exit 1
fi
exit 0
