#!/usr/bin/env bash
# Push the current assembler (this skill) into the cloud repo under assembler/,
# so the GitHub runner builds with the same code we run locally.
# Run this once at setup, and again whenever the engine changes
# (same moment you'd update СБОРКА-НОВОСТНОГО-РОЛИКА.md).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
skill="$(cd "$here/.." && pwd)"
source "$here/config.sh"

# ---- ПРЕДОХРАНИТЕЛЬ: В ОБЛАКО УЕЗЖАЕТ ТОЛЬКО БОЕВОЙ КОД (2026-10-23) ----
# Второй сборщик (арсенал, `fullcycle/`) делается отдельной вкладкой, и в
# боевую сборку попадать не должен. Единственная дорога туда — файл, положенный
# в `template/` или `cloud/`: эти две папки раскатываются на все восемь целей.
# Поэтому сверяем их состав с `cloud/battle_manifest.txt` ДО клонирования и
# пуша. Незнакомый файл — раскатка останавливается и файл называется.
# Исключения ниже ПОВТОРЯЮТ исключения rsync чуть ниже: что rsync не везёт,
# того и предохранитель не считает.
_manifest="$here/battle_manifest.txt"

# ДЫМОВАЯ ПРОБА ДВЕРЕЙ ПЕРЕД РАСКАТКОЙ (15.11.2026). Повод: правка чистки
# кавычек прошла проверку синтаксисом, уехала на шесть труб и повесила
# `card_put` вечным циклом — двадцать минут простоя на всех вкладках и два
# убитых прогона облака. Синтаксис не ловит ни вечный цикл, ни отказ двери;
# ловит только ЗАПУСК. Проба идёт один раз, занимает секунды и отменяет
# раскатку, если дверь не ответила.
# Снять на один запуск: VIDEORYAD_BEZ_PROBY=1 (только когда дверей правка
# не касается и время дороже).
if [ "${VIDEORYAD_BEZ_PROBY:-}" != "1" ] && [ -x "$here/../template/smoke_dveri.sh" ]; then
  if ! bash "$here/../template/smoke_dveri.sh"; then
    echo "РАСКАТКА ОТМЕНЕНА: двери не прошли дымовую пробу (см. выше)." >&2
    exit 3
  fi
fi

if [ -f "$_manifest" ]; then
  # ЛЮБОЙ ФАЙЛ-ТОЧКА — ИСКЛЮЧЁН ПО КЛАССУ, НЕ ПО ИМЕНИ (22.11.2026).
  # Было: именной список (.review_port, .phases.jsonl, .dashboard_touch,
  # .env...) — и каждый НОВЫЙ служебный файл-точка (живой случай —
  # `.posledniy_prosmotr` от просмотра дашборда) останавливал раскатку НА
  # ВСЕХ ДЕСЯТИ ЦЕЛЯХ молча, пока кто-то не находил и не вписывал имя
  # руками. Код и скрипты никогда не называются с точки — можно резать по
  # форме имени, а не перечислять случаи по одному.
  _actual="$(cd "$skill" && find template cloud -type f \
      ! -path '*/__pycache__/*' ! -path 'template/scripts/*' ! -path 'cloud/scripts/*' \
      ! -path 'template/upakovka_lib/*' ! -path 'template/cards/*' \
      ! -name '.*' ! -path 'template/review.html' \
      ! -name '*.bak' ! -name '*.bak-*' ! -name '*.bak[0-9]*' \
      | LC_ALL=C sort)"
  _allowed="$(grep -v '^[[:space:]]*#' "$_manifest" | sed '/^[[:space:]]*$/d' | LC_ALL=C sort)"
  _strangers="$(comm -23 <(printf '%s\n' "$_actual") <(printf '%s\n' "$_allowed"))"
  if [ -n "$_strangers" ]; then
    {
      echo "!! РАСКАТКА ОСТАНОВЛЕНА: в боевых папках лежат файлы, которых нет в манифесте."
      echo "   Ни один из них в облако не уехал. Файлы:"
      printf '     %s\n' $_strangers
      echo
      echo "   Это код второго сборщика (арсенал)? Его место — fullcycle/, перенеси туда:"
      echo "     git mv / mv <файл> ~/.claude/skills/news-video/fullcycle/"
      echo "   Это НАСТОЯЩИЙ боевой инструмент конвейера? Впиши путь в манифест:"
      echo "     $_manifest"
    } >&2
    exit 1
  fi
  # Пропавший боевой файл — не повод останавливать раскатку (диспетчер мог
  # удалить его осознанно), но сказать об этом надо: иначе манифест тихо
  # расходится с кодом и перестаёт что-либо значить.
  _gone="$(comm -13 <(printf '%s\n' "$_actual") <(printf '%s\n' "$_allowed"))"
  if [ -n "$_gone" ]; then
    echo "  манифест: этих файлов в боевых папках больше нет — вычеркни их из battle_manifest.txt:" >&2
    printf '     %s\n' $_gone >&2
  fi
fi

# КЛОН — ТОЛЬКО ПОВЕРХНОСТНЫЙ (2026-10-27). Полный клон приватной цели весит
# 6,1 ГБ (в истории лежат очереди и релизы прошлых роликов): три недостающие
# приватные цели = 18 ГБ на диске пользователя и клон, не успевающий за
# таймаут в 180 с. Раскатке история не нужна — нужен один коммит сверху.
# Симптом, по которому это поймано: `Cloning into ...` и выход 124, после чего
# цель молча остаётся со СТАРЫМ кодом (класс «успех ≠ сделанная работа»).
# ЗАМОК НА ЭТУ ЦЕЛЬ (20.11, п.128). Два живых случая за один день: раскатка
# координатора столкнулась сама с собой (andiv-pub, «incorrect old value
# provided») и с `ship.sh` вкладки (pyat, сломанный rebase, конфликты на её
# queue-файлах). Замок только здесь — `ship.sh` его пока не берёт (там
# активная сдача прямо сейчас, трогать вслепую рискованно), но от
# столкновения ДВУХ `sync_assembler.sh` на одну цель защищает полностью, а
# не делает хуже в паре с `ship.sh`: тот просто продолжит работать как
# раньше, без изменений с его стороны.
exec 9>"$CLOUD_REPO_DIR.lock" 2>/dev/null || { mkdir -p "$(dirname "$CLOUD_REPO_DIR")"; exec 9>"$CLOUD_REPO_DIR.lock"; }
if ! flock -w 120 9; then
  echo "!! sync_assembler: цель $CLOUD_REPO_DIR занята другой раскаткой дольше 120 с — пробую ещё раз позже" >&2
  exit 1
fi

[ -d "$CLOUD_REPO_DIR/.git" ] || git clone --depth 1 --single-branch \
  "$CLOUD_REPO_URL" "$CLOUD_REPO_DIR"
cd "$CLOUD_REPO_DIR"

# ЗАЩИТА ОТ УЧЁТНЫХ ДАННЫХ В ПУШЕ (16.12.2026) — ставим/обновляем pre-push
# хук в этом клоне ДО любой отправки; дальше хук стоит сам, даже если пуш
# идёт не из этого скрипта. См. check_secrets.sh / install_hook.sh.
bash "$here/install_hook.sh" "$CLOUD_REPO_DIR"

# РАСКАТКА ОБЯЗАНА СТОЯТЬ НА БОЕВОЙ ВЕТКЕ, А НЕ НА ТОЙ, ЧТО ОСТАВИЛ КТО-ТО
# ЕЩЁ (20.11). Клон `shest` общий с проектом kino-dok (тот же локальный
# каталог), и его вкладка держит там свою рабочую ветку (`otrezok2`,
# `otrezok2b`) — без явного переключения `git commit`/`push` уезжает НА
# НЕЁ, а не в `main`, и раскатка честно рапортует «synced», пока боевой
# код на GitHub (куда смотрит workflow) остаётся старым. Поймано ТРИЖДЫ за
# одну смену 20.11, каждый раз чинилось руками (`git stash` → `checkout
# main` → `reset --hard origin/main` → повтор → вернуть чужую ветку).
# Теперь это делает сам скрипт, и возвращает всё как было по ЛЮБОМУ выходу.
_main=""
_prev_branch="$(git branch --show-current 2>/dev/null || true)"
_stashed=0
_restore_done=0
_restore_sync_branch() {
  [ "$_restore_done" = 1 ] && return
  _restore_done=1
  if [ -n "$_prev_branch" ] && [ "$_prev_branch" != "${_main:-}" ]; then
    git checkout --quiet "$_prev_branch" 2>/dev/null || true
  fi
  if [ "$_stashed" = 1 ]; then
    git stash pop --quiet 2>/dev/null \
      || echo "  !! автостэш чужих изменений в $CLOUD_REPO_DIR не вернулся чисто — проверь 'git stash list'" >&2
  fi
}
trap _restore_sync_branch EXIT
if [ -n "$(git status --porcelain 2>/dev/null)" ]; then
  git stash push -u --quiet -m "sync_assembler auto-stash $(date -u '+%FT%TZ')" \
    && _stashed=1
fi
git fetch --quiet origin || true
# `|| true` ОБЯЗАТЕЛЕН (20.11, поймано на `pyat`): `symbolic-ref --quiet`
# возвращает ненулевой код, когда у клона не настроен `origin/HEAD` (не у
# всех клонов он есть) — под `pipefail` это рвёт ПОДСТАНОВКУ целиком под
# `set -e`, и скрипт падал ДО строки с запасным «main» ниже, откатывая
# правку обратно в trap и отчитываясь пустым «Already up to date.».
_main="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's:^origin/::')" || true
_main="${_main:-main}"
git checkout --quiet "$_main" 2>/dev/null || git checkout --quiet -b "$_main" "origin/$_main"
git reset --quiet --hard "origin/$_main" 2>/dev/null || true
git pull --quiet --ff-only || true

mkdir -p assembler
# ВАЖНО: .env НИКОГДА не уезжает в репозиторий (проверено 2026-10-14 — он
# лежал в assembler/template/.env всех четырёх репозиториев, то есть ключ
# Pexels остался в истории git навсегда). Ключи раннер получает из GitHub
# Secrets; .yml собирает из них .env прямо в джобе. Резервные копии *.bak*
# тоже не нужны — это мои локальные черновики.
# `template/upakovka_lib/` В ОБЛАКО НЕ ЕДЕТ (2026-11-09). Что уезжало: его
# личный выбор превью (`vybor.jsonl` — канал, тема, выбранный вариант, надписи
# сверху и снизу и все отвергнутые), авторский банк кликбейтных формулировок
# (`bank.txt`), журнал и словарь. Всё это лежало в ПУБЛИЧНЫХ репозиториях
# открытым текстом.
# Почему запрещено: закрытие 14.10 — в публичном репозитории нет ключей,
# озвучки, рабочих заметок и текста сценария. Ниже этот же rsync вычищает
# SKILL.md и СБОРКА-*.md ровно по той причине, а накопители упаковки
# проскакивали мимо.
# Почему это ничего не ломает: облако упаковку не зовёт ВООБЩЕ — ни один
# скрипт в `cloud/`, ни один workflow (единственное совпадение по грепу,
# `cloud_pipeline.py:151`, оказалось словом «vybory» в комментарии к старому
# проекту). Папка уезжала в публичный доступ без всякой пользы для сборки.
# `--delete-excluded` выше означает, что этот exclude не только перестаёт
# везти новое, но и СНИМАЕТ уже уехавшее с учёта в клоне — чистка прошлых
# файлов едет тем же коммитом.
# Такое же исключение стоит в ПРЕДОХРАНИТЕЛЕ выше: иначе каждый новый
# накопитель (так наступили на `sostoyanie.json`) валит раскатку целиком.
rsync -a --delete --delete-excluded \
  --exclude '__pycache__' --exclude '.git' --exclude 'scripts/' \
  --exclude '.env' --exclude '.env.local' \
  --exclude 'upakovka_lib/' \
  --exclude 'secrets/' --exclude '*-key.json' --exclude 'credentials*.json' \
  --exclude '*service*account*.json' --exclude '*.pem' --exclude '*.p12' \
  --exclude '*.bak' --exclude '*.bak-*' --exclude '*.bak[0-9]*' \
  "$skill/template"  "$skill/cloud"  assembler/
# SKILL.md и СБОРКА-*.md — это рабочие заметки пользователя: цитаты, пути на
# D:, названия каналов, стратегия. В ПУБЛИЧНЫЙ репозиторий они не едут
# (2026-10-14). Облаку они и не нужны: сцены классифицируются локально, а
# шаг Claude в workflow включается только при секрете CLAUDE_CODE_OAUTH_TOKEN,
# которого на публичном аккаунте нет и не будет.
if [ "${VIDEORYAD_PUBLIC:-0}" = 1 ]; then
  rm -f assembler/SKILL.md "assembler/СБОРКА-НОВОСТНОГО-РОЛИКА.md"
  # Раннеру нужны ТОЛЬКО питоновские части (workflow запускает cloud_pipeline.py,
  # fetch_shard.py, merge_shards.py, shard_scenes.py и template/*.py). Машинные
  # скрипты — ship/get/va/switch_account/config/sync + README — описывают
  # ротацию аккаунтов с логинами; в публичном репозитории им делать нечего.
  rm -f assembler/cloud/*.sh assembler/cloud/README-CLOUD.md
else
  cp "$skill/SKILL.md" "$skill/СБОРКА-НОВОСТНОГО-РОЛИКА.md" assembler/ 2>/dev/null || true
fi

# first run also installs the workflow
mkdir -p .github/workflows
# ВСЕ workflow из cloud/workflows/, а не только videoryad-cloud.yml (2026-10-23).
# Повод: `cards-render.yml` 22.10 положили руками в один репозиторий из восьми,
# в источнике правды его не было — и на трёх боевых публичных целях облачного
# рендера карточек не существовало, вкладки считали их НА МАШИНЕ ПОЛЬЗОВАТЕЛЯ.
cp "$here"/workflows/*.yml .github/workflows/
mkdir -p queue output && touch queue/.keep output/.keep
cat > .gitignore <<'IGN'
# ключи — только в GitHub Secrets, в репозитории их быть не должно
.env
.env.local
# учётные данные любого вида — вторым слоем защиты поверх rsync-excludes
# и pre-push хука (16.12.2026, повод: ключ GeoRadar в olga-pub)
secrets/
*-key.json
credentials*.json
*service*account*.json
*.pem
*.p12
id_rsa*
# озвучка пользователя по умолчанию в облако не отправляется (ship.sh,
# 2026-10-12), НО с 03.11 она нужна в сборке: пользователь попросил отдавать
# готовый файл уже с голосом (голос 100%, щелчки всплывашек 30%). Поэтому
# исключение ровно на одно имя — `narration.*`, которое кладёт сам ship.sh.
# Без этой строки файл копировался в очередь, НЕ попадал в коммит, и облако
# честно печатало «озвучки в папке нет» (наступил 03.11, стоило двух сборок).
*.mp3
*.wav
*.m4a
!narration.mp3
!narration.wav
!narration.m4a
!**/narration.mp3
!**/narration.wav
!**/narration.m4a
# НО звуки всплывашек — тоже mp3, и они облаку НУЖНЫ (2026-10-14: без этого
# исключения ds-merc-yarost-1510 приехал НЕМЫМ — в логе sfx было «звук 'pop'
# не найден», 33 щелчка не запеклись, пришлось доделывать локально)
!sfx/
!sfx/*.mp3
!**/sfx/*.mp3
!**/sfx/*.wav
# ИСХОДНЫЙ `.srt` НАРУЖУ НЕ ЕДЕТ ВООБЩЕ (2026-11-09).
# Раннеру он НЕ НУЖЕН — проверено по коду: во всём облаке единственное
# обращение к нему это `output_stem()` в `cloud_pipeline.py` (имя готового
# файла), и то ТОЛЬКО когда озвучки нет; озвучка с 03.11 едет всегда, значит
# имя берётся из неё, а ветка с `.srt` не исполняется ни разу. Субтитры
# раннер вжигает из `captions.ass`, длительность берёт из `scenes.json`.
# Что он при этом утаскивал: ИМЯ ФАЙЛА — рабочее название ролика, канал и
# дату («Киев Орешник - бесплатный проезд 5 минут.srt»), и оставался в
# ИСТОРИИ публичного git навсегда. Тело уже было заглушкой (вычистка в
# ship.sh), имя — нет. 11 таких имён нашлось в истории одной цели.
*.srt
# дашборд — рабочая заметка, в репозиторий не коммитится ни с машины, ни с
# раннера (его собирает `step_dashboard` и отдаёт только ассетом релиза).
# Строки стоят предохранителем: имя из релиза GitHub приезжает искалеченным
# (`<стем>.scenes-.html`), и такой файл, оставшись в папке забора, под
# фильтр `*-дашборд*` в ship.sh уже НЕ попадает.
*дашборд*.html
*.scenes-*.html
# локальные черновики-бэкапы
*.bak
*.bak-*
__pycache__/
IGN
# --delete-excluded выше сам убирает из рабочей копии всё исключённое
# (.env, *.bak*, __pycache__), поэтому git add -A снимает это и с учёта.

# ДОБАВЛЯЕМ ТОЛЬКО СВОЁ. Раньше тут стоял голый `git add -A`, и он подбирал
# остатки очереди, валявшиеся в локальной рабочей копии после прошлой сборки
# (ship.sh кладёт туда sfx/кадры; «Clear the queue slot» чистит их в облаке,
# но локальный клон об этом не знает). 2026-10-14 из-за этого в ПУБЛИЧНЫЙ
# репозиторий заехали 4 файла звуков из чужой очереди — безобидные, но по той
# же дорожке могли заехать кадры и scenes.json уже сданного ролика.
git add -A assembler .github .gitignore queue/.keep output/.keep
git rm -r --cached --quiet --ignore-unmatch 'queue/*/' >/dev/null 2>&1 || true
# «ALREADY UP TO DATE» ВРЁТ, КОГДА КОММИТ ЕСТЬ, А ПУШ НЕ УЕХАЛ (11.11,
# НА-РАСКАТКУ п.6; поймано на `olga-pub` 10.11 — клон висел `ahead 3`).
# Поэтому сверяемся не с рабочей копией, а с `origin/main`: нечего
# коммитить ≠ нечего отправлять.
git fetch --quiet origin || true
_ahead="$(git rev-list --count '@{u}..HEAD' 2>/dev/null || echo 0)"
# ЧТО ИМЕННО ЕДЕТ — ЗАПОМИНАЕМ ДО КОММИТА (12.11, его слово про журнал
# правок). После коммита staged-список пуст, а после пуша `HEAD~1` может
# оказаться чужим коммитом рабочей вкладки: список надо снять здесь.
_IZM="$(git diff --cached --name-only -- assembler | sed 's|^assembler/||' | paste -sd, -)"
if git diff --cached --quiet; then
  if [ "${_ahead:-0}" -gt 0 ]; then
    echo "  правка уже закоммичена, но НЕ отправлена ($_ahead коммит(ов) впереди origin) — отправляю"
    _IZM="$(git diff --name-only '@{u}'..HEAD -- assembler | sed 's|^assembler/||' | paste -sd, -)"
  else
    echo "assembler already up to date"; exit 0
  fi
else
  git commit -q -m "sync assembler $(date -u '+%Y-%m-%d %H:%M')"
fi
# Повтор с rebase: в тот же репозиторий в этот момент может писать рабочая
# вкладка (ship.sh кладёт очередь). Пути разные, rebase мирит их молча —
# важно только не бросать попытку после первого отказа (2026-10-17).
for _try in 1 2 3; do
  if git push --quiet; then break; fi
  echo "   пуш отбит (в репозиторий писал кто-то ещё) — подтягиваю и повторяю, попытка $_try" >&2
  git pull --rebase --quiet || true
  sleep 2
  [ "$_try" = 3 ] && { echo "!! sync_assembler: пуш отбит три раза, правка НЕ уехала в $CLOUD_REPO_URL" >&2; exit 1; }
done
# ЖИВЫЕ ДАШБОРДЫ ДЕРЖАТ КОД В ПАМЯТИ И ПРАВКУ НЕ ВИДЯТ (2026-10-18).
# Раскатка обновляет файлы на диске и в облаке, но уже запущенный
# `review.py --live` читал скрипт при старте — для него ничего не изменилось.
# Поэтому после каждой раскатки честно перечисляем живые дашборды и даём
# готовую команду. Сам не убиваю: за сервером может сидеть пользователь.
_live="$(ss -ltnp 2>/dev/null | grep -oE 'pid=[0-9]+' | sort -u | cut -d= -f2 \
         | while read -r _p; do
             if tr '\0' ' ' < "/proc/$_p/cmdline" 2>/dev/null | grep -q 'review.py'; then
               _port="$(ss -ltnp 2>/dev/null | grep -F "pid=$_p," | grep -oE ':[0-9]+ ' | tr -d ': ' | head -1)"
               echo "    pid $_p, порт ${_port:-?}, папка $(readlink -f /proc/$_p/cwd 2>/dev/null)"
             fi
           done)" || true
# `|| true` ОБЯЗАТЕЛЕН: при `set -euo pipefail` неудача внутри этой подстановки
# (ss без прав, пропавший /proc/<pid>, пустой grep) обрывала скрипт УЖЕ ПОСЛЕ
# успешного пуша — и раскатка отдавала код 1, ничего не напечатав. Диспетчер
# 01.11 из-за этого восемь раз «не увидел» уехавшую правку, хотя в каждом из
# восьми репозиториев файл уже лежал новый. Класс «успех выглядит отказом»,
# обратный к «успех ≠ сделанная работа»: проверять надо чтением файла в
# репозитории, а код выхода не должен врать.
if [ -n "${_live:-}" ]; then
  echo "  ВНИМАНИЕ: правка НЕ доехала до уже запущенных дашбордов —"
  echo "  они держат код в памяти с момента старта. Перезапусти их:"
  echo "$_live"
  echo "    kill <pid> && cd <папка> && python3 ~/.claude/skills/news-video/template/review.py --live <ролик>.scenes.json images <порт>"
fi
# ПОСЛЕ ПУША КЛОН ОБЯЗАН БЫТЬ ВРОВЕНЬ С origin (11.11). Иначе «synced»
# печатается на правке, которая осталась лежать в локальном клоне, и
# раскатка считается сделанной. Код выхода при этом честный — 1.
git fetch --quiet origin || true
_left="$(git rev-list --count '@{u}..HEAD' 2>/dev/null || echo 0)"
if [ "${_left:-0}" -gt 0 ]; then
  echo "!! sync_assembler: правка НЕ уехала — клон остался на $_left коммит(ов) впереди $CLOUD_REPO_URL" >&2
  echo "   Сверяй СОДЕРЖИМЫМ файла в репозитории, слову 'synced' тут верить нельзя." >&2
  exit 1
fi
# ЖУРНАЛ ПРАВОК ПИШЕТСЯ САМ (12.11, его прямое слово: «чтобы туда заносились
# наши правки, наши действия… я тебе скажу: туда иди, смотри там»). Десять
# целей одной правки ложатся в ОДНУ строку — `pravki.py` дописывает цель к
# открытой записи того же набора файлов. Журнал не должен ронять раскатку,
# поэтому `|| true`.
if [ -n "${_IZM:-}" ]; then
  python3 "$HOME/.claude/skills/news-video/template/pravki.py" raskatka \
    "${VIDEORYAD_ACCOUNT:-цель}" --fayly "$_IZM" >/dev/null 2>&1 || true
fi
echo "assembler synced to cloud repo"

# СБРОС КЭША СРАЗУ ПОСЛЕ ЗАВЕРШЕНИЯ — САМ СКРИПТ, НЕ ВНЕШНИЙ ТАЙМЕР (11.12.2026,
# его прямое слово: вкладка, которая вызвала кэш (эта тяжёлая операция),
# сама его и сбрасывает, когда закончила — не процеживать по таймеру раз в N
# минут отдельным сторожем. echo 3 > drop_caches то же самое, что делает
# pamyat_storozh.sh, но сразу, без ожидания планировщика.
echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ') cache_drop_by=sync_assembler.sh" >> "$HOME/.claude/skills/news-video/base/pamyat_storozh.log" 2>/dev/null || true
wsl.exe -u root -- sh -c "echo 3 > /proc/sys/vm/drop_caches" >/dev/null 2>&1 || true
