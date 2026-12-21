#!/usr/bin/env bash
# ОЧИСТКА ТРУБЫ МЕЖДУ ТЕМАМИ (21.12.2026).
#
# ЗАЧЕМ: dvizhok/anketa.json, proekt.json, timing.json, voice.srt,
# captions.ass КОММИТЯТСЯ в репозиторий трубы НАМЕРЕННО — GitHub Actions
# (dvizhok.yml, sparse-checkout: dvizhok) читает их прямо из checkout'а,
# не из релиза. Это значит, что их НЕЛЬЗЯ просто занести в .gitignore —
# тогда облачный рендер первой минуты перестанет видеть анкету/сценарий
# для ЖИВЫХ тем. Но когда труба освобождается и уходит другому каналу,
# эти файлы остаются закоммиченными навсегда и мешают следующей теме
# (гейт dvizhok.sh honestly находит «следы чужой темы» — живой случай
# andiv-pub 21.12, дважды подряд).
#
# ЧТО ДЕЛАЕТ: убирает ИЗ ГИТА (git rm, не трогает рабочий каталог, если он
# там же) per-run файлы движка ТОЛЬКО если ты явно подтвердил, что старая
# тема на этой трубе завершена. НЕ запускается автоматически (не вшито в
# faza.sh sdacha) — решение "труба свободна, можно чистить" принимает
# человек/координатор, не код.
#
# Использование:
#   bash template/truba_ochistka.sh <труба>              — показать, что найдено
#   bash template/truba_ochistka.sh <труба> --sdelat      — реально снести+закоммитить
#
# После --sdelat напечатает команду push с нужным аккаунтом — пуш делает
# вызывающий сам (здесь не автоматизирован, чтобы не трогать gh-авторизацию
# за кого-то).
set -euo pipefail
TRUBA="${1:-}"
DO="${2:-}"
[ -n "$TRUBA" ] || { echo "usage: $0 <труба> [--sdelat]" >&2; exit 1; }

DIR="$HOME/projects/videoryad-cloud-$TRUBA"
[ -d "$DIR/.git" ] || { echo "ОШИБКА: нет репозитория $DIR" >&2; exit 1; }

cd "$DIR"

# Не трогаем трубу, если в ней прямо сейчас что-то незакоммиченное своё —
# похоже на живую работу, не наш случай.
if [ -n "$(git status --short -- dvizhok 2>/dev/null)" ]; then
    echo "СТОП: в dvizhok/ есть незакоммиченные изменения — похоже, труба живая."
    git status --short -- dvizhok
    exit 1
fi

_FILES=(dvizhok/anketa.json dvizhok/proekt.json dvizhok/timing.json \
        dvizhok/voice.srt dvizhok/captions.ass)
_TRACKED=()
for f in "${_FILES[@]}"; do
    git ls-files --error-unmatch "$f" >/dev/null 2>&1 && _TRACKED+=("$f")
done
git ls-files dvizhok/golos 2>/dev/null | grep -q . && _TRACKED+=(dvizhok/golos)

if [ "${#_TRACKED[@]}" -eq 0 ]; then
    echo "ОК: закоммиченных per-run файлов движка нет, труба $TRUBA чистая."
    exit 0
fi

echo "На трубе $TRUBA закоммичены эти per-run файлы движка:"
printf '  %s\n' "${_TRACKED[@]}"
if [ -f dvizhok/proekt.json ]; then
    python3 -c "import json; print('  тема (proekt.json name):', json.load(open('dvizhok/proekt.json')).get('name'))" 2>/dev/null || true
fi
echo
echo "Подтверди ЛИЧНО/координатором, что эта тема уже сдана, прежде чем сносить."

if [ "$DO" != "--sdelat" ]; then
    echo "(ничего не сделано — повтори с --sdelat, когда подтвердишь)"
    exit 0
fi

git rm -r --cached -q -- "${_TRACKED[@]}"
git commit -q -m "truba_ochistka: труба $TRUBA освобождена от старой темы"
echo "Закоммичено локально. Запушить (выбери правильный аккаунт трубы):"
echo "  cd $DIR && source ~/.claude/skills/news-video/cloud/use_account.sh <базовый_аккаунт> && git push"
