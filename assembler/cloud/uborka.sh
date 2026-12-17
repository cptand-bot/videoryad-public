#!/usr/bin/env bash
# УБОРКА ПОСЛЕ СМЕНЫ — ОДНОЙ КОМАНДОЙ, БЕЗ УЧАСТИЯ МОДЕЛИ.
#
#   bash cloud/uborka.sh            # показать, что будет снято
#   bash cloud/uborka.sh --snyat    # снять
#
# ЗАЧЕМ (14.11.2026, его слово «если можно убрать из модели — убираем»).
# За смену накапливается три вида мусора, и каждый вид вкладка разбирала
# диалогом с моделью:
#   1. РЕЛИЗЫ публичных труб. По замыслу `get.sh` удаляет релиз сразу, но
#      мини-прогоны (портреты, всплывашки, карточки) забираются другими
#      путями — 14.11 на шести трубах лежал 61 релиз с ГОТОВЫМИ файлами,
#      открытыми всему интернету.
#   2. ЗАМКИ ТРУБ от сданных роликов. Снимает реестр (П-0210), но замок
#      брошенного вручную прогона висит до четырёх часов.
#   3. СТАРЫЕ ПАПКИ забора `*-cloud` — они занимают диск, а не нужны после
#      сдачи (показываем размер, сносим только по ключу).
# Решения тут нет: всё перечисленное либо мусор, либо нет.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
skill="$(cd "$here/.." && pwd)"
snyat=0; [ "${1:-}" = "--snyat" ] && snyat=1
celi="cptand-pub andiv-pub olga-pub rezerv pyat shest"

echo "── РЕЛИЗЫ ПУБЛИЧНЫХ ТРУБ"
vsego=0
# shest НЕ ТРОГАЕМ ВООБЩЕ (07.12.2026, его улов: снёс релиз nostradamus-3d
# — 3D-фоны сцен 01-07, ~40 минут счёта, других проектов ПРОРОЧЕСТВ
# нострадамус/мессинг/ванга прямо на shest. Там живут не только сиюминутные
# релизы нашей сборки, а ПОСТОЯННЫЙ кэш чужого проекта между прогонами —
# «живая труба сейчас» этого не ловит, если в момент уборки на ней ничего
# не считается, а кэш просто лежит и ждёт следующей правки. Прямая просьба
# usuario-5d: без вопроса ей — не трогать. Остальные пять труб — только
# наши, там только отработанные релизы нашей же сборки.
for t in $celi; do
    if [ "$t" = "shest" ]; then
        printf '  %-12s не трогаю (чужие постоянные релизы — фильмы ПРОРОЧЕСТВ)\n' "$t"
        continue
    fi
    _busy="$(bash "$here/va.sh" "$t" gh run list -L 10 \
             --json status,workflowName \
             --jq '[.[] | select(.status!="completed")] | length' 2>/dev/null || echo 0)"
    if [ "${_busy:-0}" -gt 0 ]; then
        printf '  %-12s живая (%s незавершённых прогонов) — релизы не трогаю\n' "$t" "$_busy"
        continue
    fi
    spisok="$(bash "$here/va.sh" "$t" gh release list -L 50 2>/dev/null | awk -F'\t' '{print $1}' | sed '/^$/d')"
    n="$(printf '%s\n' "$spisok" | sed '/^$/d' | wc -l)"
    vsego=$((vsego + n))
    printf '  %-12s %s\n' "$t" "$n"
    [ "$snyat" = 1 ] && [ "$n" -gt 0 ] && printf '%s\n' "$spisok" | while read -r r; do
        [ -n "$r" ] && bash "$here/va.sh" "$t" gh release delete "$r" --yes --cleanup-tag >/dev/null 2>&1
    done
done
echo "  всего релизов: $vsego"

echo "── ЗАМКИ ТРУБ"
locks="$skill/base/truby"
for d in "$locks"/*/; do
    [ -d "$d" ] || continue
    name="$(basename "$d")"
    kto="$(cat "$d/kto" 2>/dev/null)"
    age=$(( ( $(date +%s) - $(stat -c %Y "$d/kto" 2>/dev/null || date +%s) ) / 60 ))
    gotov=""
    [ -n "$kto" ] && ls "$kto"/*ГОТОВО*.mp4 >/dev/null 2>&1 && gotov=" · ролик СДАН"
    printf '  %-12s %4d мин%s  %s\n' "$name" "$age" "$gotov" "$(basename "${kto:-—}")"
    if [ "$snyat" = 1 ] && { [ "$age" -gt 240 ] || [ -n "$gotov" ]; }; then
        rm -rf "$d" && echo "      снят"
    fi
done

echo "── ПАПКИ ЗАБОРА СТАРШЕ СУТОК"
find "$HOME/projects" -maxdepth 1 -name "*-cloud" -type d -mtime +1 2>/dev/null |
while read -r p; do
    printf '  %-52s %s\n' "$(basename "$p")" "$(du -sh "$p" 2>/dev/null | cut -f1)"
    [ "$snyat" = 1 ] && rm -rf "$p" && echo "      снята"
done

[ "$snyat" = 1 ] || echo "
ничего не снято — повтори с ключом --snyat"
