#!/usr/bin/env bash
# Ставит/обновляет git pre-push хук в клоне ТРУБЫ: вызывается из
# sync_assembler.sh и dvizhok.sh перед каждой раскаткой (идёмпотентно —
# перезаписывает хук, если версия устарела), а дальше хук сам стоит на
# страже ЛЮБОГО пуша из этого клона — в том числе ручного, в том числе из
# скрипта, который про него не знает. Хуки в git не коммитятся и не
# синхронизируются сами — отсюда и перестановка при каждой раскатке.
set -euo pipefail
CLONE="${1:?repo-dir}"
CHECK="$HOME/.claude/skills/news-video/cloud/check_secrets.sh"
HOOK="$CLONE/.git/hooks/pre-push"
VERSION="v1-20261216"

if [ -f "$HOOK" ] && grep -q "$VERSION" "$HOOK" 2>/dev/null; then
  exit 0
fi

mkdir -p "$(dirname "$HOOK")"
cat > "$HOOK" <<HOOKEOF
#!/usr/bin/env bash
# $VERSION — проверка учётных данных перед пушем, см. check_secrets.sh
while read -r local_ref local_sha remote_ref remote_sha; do
  [ "\$local_sha" = "0000000000000000000000000000000000000000" ] && continue
  bash "$CHECK" "\$(pwd)" "\$remote_sha" "\$local_sha" || exit 1
done
exit 0
HOOKEOF
chmod +x "$HOOK"
