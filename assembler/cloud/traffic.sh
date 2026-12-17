#!/usr/bin/env bash
# Кто заходил в публичные репозитории видеоряда — за последние 14 дней.
#
#   bash ~/.claude/skills/news-video/cloud/traffic.sh
#
# GitHub показывает ОБЕЗЛИЧЕННЫЕ счётчики просмотров и клонирований (кто
# именно — не показывает), и ИМЕНА только там, где человек сделал осознанное
# действие своим аккаунтом: форк, звезда, подписка. Статистика скользящая,
# старше 14 дней затирается — смотреть хотя бы раз в две недели.
#
# Свои действия тоже считаются: наш git push/pull может попасть в клонирования,
# а скачивание готового видеоряда через get.sh — в загрузки релиза.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
echo "Публичные репозитории видеоряда — активность за 14 дней"
echo "======================================================="
for pair in "rezerv andrey6908-lgtm" "cptand-pub cptand-bot" \
            "andiv-pub andiv1969cher-droid" "olga-pub 19olga78gr-rgb"; do
  set -- $pair; acc=$1; own=$2; repo="$own/videoryad-public"
  echo
  echo "$repo  (цель: $acc)"
  bash "$here/va.sh" "$acc" bash -c "
    gh api repos/$repo/traffic/views  --jq '\"  просмотров: \(.count) (уникальных посетителей \(.uniques))\"' 2>/dev/null || echo '  просмотры: нет доступа'
    gh api repos/$repo/traffic/clones --jq '\"  клонирований: \(.count) (уникальных \(.uniques))\"' 2>/dev/null || echo '  клонирования: нет доступа'
    gh api repos/$repo --jq '\"  форков: \(.forks_count) | звёзд: \(.stargazers_count) | подписчиков: \(.subscribers_count)\"' 2>/dev/null
    n=\$(gh api repos/$repo/forks --jq '[.[].owner.login]|join(\", \")' 2>/dev/null)
    [ -n \"\$n\" ] && echo \"  КТО СФОРКАЛ: \$n\"
    w=\$(gh api repos/$repo/subscribers --jq '[.[].login]|join(\", \")' 2>/dev/null)
    [ -n \"\$w\" ] && echo \"  КТО ПОДПИСАН: \$w\"
    r=\$(gh api repos/$repo/releases --jq '[.[]|.assets[]|select(.download_count>1)|\"\(.name):\(.download_count)\"]|join(\", \")' 2>/dev/null)
    [ -n \"\$r\" ] && echo \"  СКАЧИВАЛИ БОЛЬШЕ ОДНОГО РАЗА: \$r  (одно скачивание — наше, через get.sh)\"
  " 2>/dev/null
done
echo
echo "Всё по нулям = никто, кроме нас, репозитории не трогал."
