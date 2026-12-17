# Выбор аккаунта для ЭТОЙ вкладки. Файл предназначен для `source`, не для
# запуска: он экспортирует переменные в твою текущую оболочку.
#
#     source ~/.claude/skills/news-video/cloud/use_account.sh andrey4
#
# После этого работают ОБА пути сразу:
#   • скрипты сборщика  — run.sh / ship.sh / get.sh (читают VIDEORYAD_ACCOUNT)
#   • прямые вызовы gh  — gh run list / gh release view (читают GH_CONFIG_DIR)
#
# ЗАЧЕМ ОТДЕЛЬНЫЙ ФАЙЛ (2026-10-11, поймано соседней вкладкой сразу после
# внедрения параллельного режима): сам бинарь `gh` про VIDEORYAD_ACCOUNT НИЧЕГО
# не знает — эту переменную читает только наш config.sh внутри скриптов
# сборщика. Поэтому `VIDEORYAD_ACCOUNT=cptand gh api user` молча уходит в ОБЩИЙ
# ~/.config/gh/hosts.yml и возвращает чужой, случайно активный сейчас аккаунт.
# Выглядит это особенно подло: команда не падает, а отвечает — просто про
# другой аккаунт. Экспортировать нужно ИМЕННО ОБЕ переменные, что этот файл и
# делает одной строкой.

_va_name="${1:-}"
case "$_va_name" in
  cptand|andiv|olga|andrey4|rezerv|cptand-pub|andiv-pub|olga-pub) ;;
  *)
    echo "usage: source use_account.sh <cptand|andiv|olga|andrey4|rezerv|cptand-pub|andiv-pub|olga-pub>" >&2
    unset _va_name
    return 1 2>/dev/null || exit 1
    ;;
esac

# вход в gh у публичной цели — тот же, что у её базового аккаунта (каталоги
# ~/.config/gh-<базовый>), а адрес репозитория берётся по полному имени цели.
# До 2026-10-17 здесь стояло полное имя, и `source use_account.sh olga-pub`
# падал «нет каталога ~/.config/gh-olga-pub» — в va.sh это уже было учтено.
case "$_va_name" in
  cptand-pub) _va_base="cptand" ;;
  andiv-pub)  _va_base="andiv"  ;;
  olga-pub)   _va_base="olga"   ;;
  *)          _va_base="$_va_name" ;;
esac

if [ ! -d "$HOME/.config/gh-$_va_base" ]; then
  echo "нет каталога ~/.config/gh-$_va_base — см. CLAUDE.md, раздел про ротацию" >&2
  unset _va_name _va_base
  return 1 2>/dev/null || exit 1
fi

export VIDEORYAD_ACCOUNT="$_va_name"
export GH_CONFIG_DIR="$HOME/.config/gh-$_va_base"

# GH_REPO — чтобы `gh run list --workflow ...` работал без `-R` из любого
# каталога (как в va.sh, 2026-10-17). Явный `-R` в скриптах её перебивает.
_va_cfg="$HOME/.config/videoryad-cloud.$_va_name.sh"
if [ -f "$_va_cfg" ]; then
  _va_url="$( . "$_va_cfg" >/dev/null 2>&1; printf '%s' "${CLOUD_REPO_URL:-}" )"
  _va_slug="${_va_url#*github.com/}"; _va_slug="${_va_slug%.git}"
  case "$_va_slug" in
    */*) export GH_REPO="$_va_slug"; export CLOUD_REPO="$_va_slug" ;;
  esac
fi
unset _va_name _va_base _va_cfg _va_url _va_slug

echo "аккаунт этой вкладки: $VIDEORYAD_ACCOUNT ($(gh api user --jq .login 2>/dev/null || echo '?'))"
