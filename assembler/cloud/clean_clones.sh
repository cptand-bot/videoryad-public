#!/usr/bin/env bash
# ЧИСТКА РАЗДУТЫХ ЛОКАЛЬНЫХ КЛОНОВ — ПО РАСПИСАНИЮ (20.11.2026).
#
# Его слово: «Почему оно там копилось? Разве нельзя делать чистку раз в
# какое-то определённое время?» Повод: клоны `ship.sh`/`get.sh` создаются
# ОДИН раз и дальше просто копят историю `git pull`'ами годами — даже
# притом, что сами клоны всегда делаются `--depth 1`, повторные `pull`
# подтягивают НОВЫЕ коммиты поверх старых, и раздутие идёт месяцами молча.
# Живой случай 20.11: `videoryad-cloud-pyat` дорос до 2,9-3,0 ГБ,
# `videoryad-cloud-cptand-pub` до 4,5 ГБ, шесть клонов карточек («-cards»)
# — до 1,3-3,0 ГБ каждый.
#
# Лечение — снос и чистый реклон `--depth 1`: он видит только ТЕКУЩЕЕ
# состояние репозитория, без истории, и сразу занимает мегабайты, а не
# гигабайты. Ничего не теряется: рабочие файлы ролика (`queue/`) живут
# там считанные минуты между `ship.sh`/`get.sh`, а не хранятся в клоне
# постоянно.
#
# БЕЗОПАСНОСТЬ — ГЛАВНОЕ: трогать клон, которым прямо сейчас пользуется
# живая отправка/забор, нельзя ни в коем случае (порвёт `git push`/`git
# pull` на полпути). Поэтому для каждой трубы ДВОЙНАЯ проверка перед
# снятием: (1) замок трубы `base/truby/<труба>` не взят; (2) ни один
# процесс `ship.sh`/`get.sh`/`cards_cloud.py` не держит этот путь (по
# `lsof`/аргументам командной строки). Труба занята — просто пропускаем
# её на этом прогоне, следующий заход (через неделю) попробует снова.
#
# Порог — 200 МБ: рабочий, только что пересозданный клон весит единицы-
# десятки мегабайт (андрей4/privé — до ~100 МБ из-за собственной истории
# очереди), раздутый старый — сотни МБ и гигабайты.
set -uo pipefail
SK="$HOME/.claude/skills/news-video"
LOG="$HOME/.cache/videoryad/clean_clones.log"
mkdir -p "$(dirname "$LOG")"
THRESH_KB=$((200 * 1024))

log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }

truba_zanyata() {
    local t="$1"
    [ -f "$SK/base/truby/$t" ] && return 0
    pgrep -af "ship\.sh|get\.sh|cards_cloud\.py|sync_assembler\.sh" 2>/dev/null \
        | grep -q "videoryad-cloud-$t\b" && return 0
    return 1
}

clean_one() {
    # ПОЙМАНО ЖИВЬЁМ (20.11): `local a=1 b=$a` под `set -u` падает «a:
    # unbound variable» — bash заводит имена ВСЕХ переменных команды ДО
    # того, как начинает их заполнять, так что вторая часть той же
    # команды ещё не видит первую. Отдельные строки это снимают.
    local name="$1" url="$2"
    local dir="$HOME/projects/videoryad-cloud-$name"
    [ -d "$dir/.git" ] || return 0
    local size_kb
    size_kb=$(du -sk "$dir/.git" 2>/dev/null | cut -f1)
    [ -n "$size_kb" ] || return 0
    if [ "$size_kb" -lt "$THRESH_KB" ]; then
        return 0   # уже компактный, трогать незачем
    fi
    if truba_zanyata "$name"; then
        log "  $name: $((size_kb/1024)) МБ, но ТРУБА ЗАНЯТА — пропускаю, попробую через неделю"
        return 0
    fi
    log "  $name: $((size_kb/1024)) МБ -> переклонирую (--depth 1)"
    local tmp="$dir.cleaning-$$"
    mv "$dir" "$tmp"
    if git clone --depth 1 --single-branch "$url" "$dir" >>"$LOG" 2>&1; then
        local new_kb; new_kb=$(du -sk "$dir/.git" 2>/dev/null | cut -f1)
        log "    готово: $((new_kb/1024)) МБ"
        rm -rf "$tmp"
        bash "$SK/cloud/va.sh" "$name" bash "$SK/cloud/sync_assembler.sh" >>"$LOG" 2>&1 \
            && log "    assembler досинкнут на $name"
    else
        log "    ОШИБКА клонирования $name — возвращаю старый клон"
        rm -rf "$dir"
        mv "$tmp" "$dir"
    fi
}

clean_cards_one() {
    local name="$1"
    local dir="$HOME/projects/videoryad-cloud-$name-cards"
    [ -d "$dir/.git" ] || return 0
    local size_kb; size_kb=$(du -sk "$dir/.git" 2>/dev/null | cut -f1)
    [ -n "$size_kb" ] || return 0
    [ "$size_kb" -lt "$THRESH_KB" ] && return 0
    if truba_zanyata "$name"; then
        log "  $name-cards: $((size_kb/1024)) МБ, но труба занята — пропускаю"
        return 0
    fi
    # у cards_cloud.py своя дверь ensure_clone() — сносим, она пересоздаст
    # САМА при следующей рисовке, --depth 1, секунды.
    log "  $name-cards: $((size_kb/1024)) МБ -> удаляю, пересоздастся сама"
    rm -rf "$dir"
}

log "=== чистка клонов начата ==="
[ -f "$SK/base/truby/_clean_lock" ] && { log "предыдущая чистка ещё идёт — выхожу"; exit 0; }

clean_one andiv-pub  "https://github.com/andiv1969cher-droid/videoryad-public.git"
clean_one cptand-pub "https://github.com/cptand-bot/videoryad-public.git"
clean_one olga-pub   "https://github.com/19olga78gr-rgb/videoryad-public.git"
clean_one rezerv     "https://github.com/andrey6908-lgtm/videoryad-public.git"
clean_one pyat       "https://github.com/romanovandrey1969g-cloud/videoryad-public.git"
clean_one shest      "https://github.com/aaa0562425887-ops/videoryad-public.git"
clean_one cptand     "https://github.com/cptand-bot/videoryad-cloud.git"
clean_one andiv      "https://github.com/andiv1969cher-droid/videoryad-cloud.git"
clean_one olga       "https://github.com/19olga78gr-rgb/videoryad-cloud.git"
clean_one andrey4    "https://github.com/andrey6908-lgtm/videoryad-cloud.git"

for t in andiv-pub cptand-pub olga-pub rezerv pyat shest; do
    clean_cards_one "$t"
done

log "=== чистка клонов закончена ==="
