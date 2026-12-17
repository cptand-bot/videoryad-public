#!/usr/bin/env bash
# Send a видеоряд project to the free cloud assembler (first build OR a rebuild
# after you've corrected some scenes).
#
#   ship.sh <project-dir> [queue-name] [--fetch-only]
#   ship.sh <project-dir> <queue-name> --drop   # убрать свою очередь из цели,
#                                               # не создавая нового прогона
#   ship.sh <project-dir> <queue-name> --cancel-mine  # отменить ТОЛЬКО свой
#                                               # прогон, сверив headSha
#
# Modes (auto):
#   FULL AUTO  — project has only <srt> + <narration>: the cloud splits +
#                classifies + fetches + builds, search-only, no library.
#   FROM DASH  — project also has <name>.scenes.json + images/: the cloud
#                skips classification and builds YOUR dashboard as-is.
#   REBUILD    — same as FROM DASH but the cloud reuses last build's clips and
#                only re-renders scenes whose picture changed (keep the SAME
#                queue-name so the clip cache is reused).
#
#   --fetch-only — matrix fetches all web scenes + pop-up photos in parallel,
#                then STOPS before the build. The Release carries the fetched
#                project (images/ + overlays/ + manifest) but no video. Pull it
#                with get.sh, review the dashboard locally, and on «собирай»
#                re-run ship.sh WITHOUT --fetch-only for the actual build.
#                This is the review-gate-safe way to use the cloud (a plain
#                ship.sh runs straight through to a published video).
#
# Result comes back as a GitHub Release named <queue-name>:
#   get.sh <queue-name>            # video + dashboard + QA report + full project
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# ХВОСТ 2 от 10.11 (улов usuario-58): без VIDEORYAD_ACCOUNT config.sh читает
# ~/.config/videoryad-cloud.local.sh и МОЛЧА целится в приватный исчерпанный
# andrey6908-lgtm/videoryad-cloud. Дефолта не держим — падаем с подсказкой.
if [ -z "${VIDEORYAD_ACCOUNT:-}" ]; then
  echo "ship.sh: НЕ задан VIDEORYAD_ACCOUNT — зови через va.sh:" >&2
  echo "  bash ~/.claude/skills/news-video/cloud/va.sh <труба> bash ~/.claude/skills/news-video/cloud/ship.sh $*" >&2
  echo "  трубы (cloud/config.sh): cptand-pub | andiv-pub | olga-pub | rezerv | pyat | shest" >&2
  exit 2
fi
source "$here/config.sh"

fetch_only=0
drop=0
cancel_mine=0
args=()
for a in "$@"; do
  case "$a" in
    --fetch-only) fetch_only=1 ;;
    --drop) drop=1 ;;
    --cancel-mine) cancel_mine=1 ;;
    *) args+=("$a") ;;
  esac
done
set -- "${args[@]}"

# УБРАТЬ СВОЮ ОЧЕРЕДЬ ИЗ ЦЕЛИ, НЕ ПЛОДЯ ПРОГОНОВ (2026-10-22, улов `usuario-f1`).
# Отменённый прогон слот НЕ чистит: папка остаётся в чужом репозитории и ждёт,
# пока её подхватит следующий чей-нибудь push. Убирать её вручную через
# `git rm -r --cached queue/<имя>` + push — значит СОЗДАТЬ ещё один прогон
# (триггер `push: paths: ["queue/**"]`) и отменять уже его: уборка за собой
# стоила двух отмен. `[skip ci]` в заголовке коммита GitHub понимает и прогон
# не создаёт вовсе.
#   bash cloud/va.sh <цель> bash cloud/ship.sh <любой путь> <имя> --drop
repo="${CLOUD_REPO_URL##*github.com[:/]}"; repo="${repo%.git}"

# ОТМЕНИТЬ СВОЙ ПРОГОН, НЕ ЧУЖОЙ (2026-10-22). За день трижды вставал вопрос
# «кто отменил мою сборку», и каждый раз ответ был один: отменяли по
# ЗАГОЛОВКУ или по «последнему в списке», а заголовок прогона берётся из
# верхнего коммита пуша и бывает ЧУЖИМ. Цена ошибки на полной сборке — весь
# ролик. Поэтому отмена только по своему sha, и id руками вводить не нужно:
#   bash cloud/va.sh <цель> bash cloud/ship.sh <любой путь> <имя> --cancel-mine
if [ "$cancel_mine" = 1 ]; then
  [ -d "$CLOUD_REPO_DIR/.git" ] || { echo "нет клона $CLOUD_REPO_DIR"; exit 1; }
  cd "$CLOUD_REPO_DIR"
  _sha="$(git rev-parse HEAD 2>/dev/null || echo '')"
  [ -n "$_sha" ] || { echo "не определить свой sha"; exit 1; }
  echo "мой последний коммит в этой цели: ${_sha:0:8}"
  _mine="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 20            --json databaseId,headSha,status,displayTitle            --jq ".[] | select(.headSha==\"$_sha\") | select(.status!=\"completed\") | \"\(.databaseId)\t\(.status)\t\(.displayTitle)\"" 2>/dev/null)"
  if [ -z "$_mine" ]; then
    echo "незавершённых прогонов с ТВОИМ sha нет — отменять нечего."
    echo "Чужие по заголовку не трогаем: заголовок врёт, он от верхнего коммита пуша."
    exit 0
  fi
  echo "$_mine" | while IFS=$'\t' read -r _id _st _title; do
    echo "  отменяю $_id ($_st) «$_title»"
    gh run cancel "$_id" -R "$repo" >/dev/null 2>&1 \
      && echo "    отменён" || echo "    НЕ отменился (возможно, уже завершился)"
  done
  exit 0
fi

if [ "$drop" = 1 ]; then
  name_drop="${2:-$(basename "${1:?usage: ship.sh <dir> <queue-name> --drop}")}"
  # КЛОН ТОЛЬКО ПОВЕРХНОСТНЫЙ (28.10, как в sync_assembler.sh с 27.10):
  # в истории публичных целей лежат очереди прошлых роликов — полный клон
  # весит 2,5-6 ГБ на цель, а раздаче задания история не нужна вовсе.
  [ -d "$CLOUD_REPO_DIR/.git" ] || git clone --depth 1 --single-branch "$CLOUD_REPO_URL" "$CLOUD_REPO_DIR"
  cd "$CLOUD_REPO_DIR"
  git pull --quiet --ff-only || git pull --rebase --quiet || true
  if [ ! -d "queue/$name_drop" ] && ! git ls-files --error-unmatch "queue/$name_drop" >/dev/null 2>&1; then
    echo "в очереди $CLOUD_REPO_URL нет '$name_drop' — убирать нечего"
    exit 0
  fi
  git rm -r -q --cached "queue/$name_drop" >/dev/null 2>&1 || true
  rm -rf "queue/$name_drop"
  git commit -q -m "queue: убрана $name_drop [skip ci]" || {
    echo "нечего коммитить — очередь уже чистая"; exit 0; }
  for _t in 1 2 3; do
    git push --quiet && break
    echo "   пуш отбит — подтягиваю и повторяю ($_t)" >&2
    git pull --rebase --quiet || true
    sleep 2
    [ "$_t" = 3 ] && { echo "!! очередь '$name_drop' убрать не удалось" >&2; exit 1; }
  done
  echo "очередь '$name_drop' убрана из $CLOUD_REPO_URL, прогон НЕ создан ([skip ci])"
  echo "что осталось в очереди:"
  ls queue 2>/dev/null | grep -v '^\.keep$' | sed 's/^/    /' || echo "    (пусто)"
  exit 0
fi

src="${1:?usage: ship.sh <project-dir> [queue-name] [--fetch-only]}"
# ПУТЬ МОЖНО ДАВАТЬ КАК УГОДНО (2026-10-17, вкладка потеряла время): раньше
# `cd "$src"` падал голым `line 41: cd: <имя>: No such file or directory` —
# скрипт выглядел сломанным, хотя вкладка просто стояла ВНУТРИ папки ролика и
# передала её имя. Пробуем по очереди: как дано → ~/projects/<имя> → текущий
# каталог, если его имя совпадает с аргументом.
if [ ! -d "$src" ]; then
  if [ -d "$HOME/projects/$src" ]; then
    src="$HOME/projects/$src"
  elif [ "$(basename "$PWD")" = "${src%/}" ]; then
    src="$PWD"
  else
    echo "ship.sh: не нашёл папку проекта «$src»." >&2
    echo "  пробовал: $src | $HOME/projects/$src | текущий каталог $PWD" >&2
    exit 1
  fi
fi
src="$(cd "$src" && pwd)"
name="${2:-$(basename "$src")}"
name="${name%-cloud}"                       # a pulled project is <name>-cloud

# ПРОВЕРКА ДО ДОРОГОЙ РАБОТЫ, НЕ ПОСЛЕ (23.11, улов usuario-32): `$name`
# идёт и тегом GitHub-релиза (`gh release create "$name" ...`), и именем
# папки — кириллица/пробелы/спецзнаки дают `HTTP 422: tag_name is not
# well-formed` ТОЛЬКО на шаге сдачи, уже ПОСЛЕ полного облачного рендера
# (живой случай — сожгла ~27 минут). Гейт здесь, в начале, пока не потрачено
# ничего: `<nm-очереди>` обязан быть слагом (латиница/цифры/`-`/`_`/`.`).
if ! printf '%s' "$name" | grep -qE '^[A-Za-z0-9_.-]+$'; then
  echo "!! ОШИБКА: имя '$name' — не слаг (кириллица/пробелы/спецзнаки)." >&2
  echo "   Это уйдёт тегом GitHub-релиза и упадёт 'tag_name is not well-formed'" >&2
  echo "   ПОСЛЕ дорогого рендера, не сейчас. Передай латинский слаг, например" >&2
  echo "   имя папки проекта: $(basename "$src")" >&2
  exit 1
fi

if [ ! -d "$CLOUD_REPO_DIR/.git" ]; then
  echo "cloning cloud repo -> $CLOUD_REPO_DIR"
  git clone --depth 1 --single-branch "$CLOUD_REPO_URL" "$CLOUD_REPO_DIR"
fi
cd "$CLOUD_REPO_DIR"
git pull --quiet --ff-only || true

dest="queue/$name"
rm -rf "$dest"; mkdir -p "$dest"
shopt -s nullglob

# THE scene file = the *.scenes.json with the most scenes. An audit loop leaves
# scratch files (retry5.scenes.json, r2.scenes.json, fresh.scenes.json …) in the
# project dir; shipping them made the cloud pick a 2-scene retry file and build
# an 8-second stub (2026-09-08). Ship ONLY the real one + overlays_fetch.
# ПРИ РАВНОМ ЧИСЛЕ СЦЕН ПОБЕЖДАЛ АЛФАВИТНО ПЕРВЫЙ — И В ОБЛАКО УЕЗЖАЛ СЫРОЙ
# ФАЙЛ ВНЕШНЕГО АГЕНТА (24.10, улов `usuario-91`, блокер).
# Сравнение `-gt` строгое, а `codex.scenes.json` (штатный артефакт ключа
# `--json` в `codex_ask.sh`) имеет РОВНО столько же сцен, сколько принятый
# файл: приёмка сцен не добавляет и не убавляет. На `planeta-cru-2510`
# «codex» шёл по алфавиту раньше «planeta-…», ставил `best`, и принятый файл
# уже не был «больше» — в облако уехала раскадровка с минами, без пяти
# библиотечных сцен и без видео досье. Выглядело полным успехом: 77 сцен,
# релиз на месте, кадры есть. Прежний фильтр (`*overlays_fetch*`) этот случай
# не ловил, он рассчитан на scratch-файлы с МЕНЬШИМ числом сцен.
# Лечение: сначала ищем файл, названный ПО ИМЕНИ ОЧЕРЕДИ (ship его знает), и
# только если такого нет — прежний поиск по максимуму, но уже с чёрным
# списком служебных имён.
# СВЕЖИЙ scenes.json ИЗ ПАПКИ ПРОЕКТА — АВТОМАТОМ, ДО ВЫБОРА ФАЙЛА (11.12.2026,
# улов usuario-8b): на повторных кругах `--fetch-only` с `<проект>-cloud` как
# `$src` правки сцен делаются в ОСНОВНОЙ папке проекта, а сюда (в забор) не
# попадают сами — уезжала СТАРАЯ раскадровка, если не скопировать руками перед
# каждой отправкой. Если `$src` — забор (`-cloud`) и в папке проекта лежит
# СВЕЖЕЕ (mtime новее) `<name>.scenes.json` — подтягиваем его сюда сами.
if [[ "$src" == *-cloud ]]; then
  _proj_dir="${src%-cloud}"
  _proj_scenes="$_proj_dir/$name.scenes.json"
  _here_scenes="$src/$name.scenes.json"
  if [ -f "$_proj_scenes" ] && { [ ! -f "$_here_scenes" ] || [ "$_proj_scenes" -nt "$_here_scenes" ]; }; then
    cp "$_proj_scenes" "$_here_scenes"
    echo "scene file: подтянул свежий $name.scenes.json из папки проекта ($_proj_dir) в забор"
  fi
fi
scenes_src=""
best=-1
if [ -f "$src/$name.scenes.json" ]; then
  scenes_src="$src/$name.scenes.json"
  best=$(python3 -c "import json,sys;print(len(json.load(open(sys.argv[1])).get('scenes',[])))" "$scenes_src" 2>/dev/null || echo -1)
  echo "scene file: взят по имени очереди ($name.scenes.json)"
else
  for f in "$src"/*.scenes.json; do
    case "$(basename "$f")" in
      *overlays_fetch*|*-дашборд*|codex*|accept*|raw*|*_fetch*) continue;;
    esac
    n=$(python3 -c "import json,sys;print(len(json.load(open(sys.argv[1])).get('scenes',[])))" "$f" 2>/dev/null || echo -1)
    if [ "$n" -gt "$best" ]; then best="$n"; scenes_src="$f"; fi
  done
fi
[ -n "$scenes_src" ] || { echo "ship.sh: no <niche>.scenes.json in $src"; exit 1; }
echo "scene file: $(basename "$scenes_src")  ($best scenes)"

# inputs the cloud needs — NEVER ship regenerated output or scratch scene files
{ cp "$scenes_src" "$dest/"; }

# НОМЕР СЦЕНЫ — ЧИСЛО, А НЕ СТРОКА (14.11, блокер-класс `usuario-48`).
# Прогон 43588538714 упал в облаке на `setup → shard` с
# `ValueError: Unknown format code 'd' for object of type 'str'`: раннер
# форматирует номер как `%03d`, а в рукописном мини-проекте (всплывашки,
# добор фото для карточек) `id` оказался СТРОКОЙ. Файл от `accept_scenes`
# всегда даёт int, поэтому на обычных роликах это не всплывало — а
# мини-проекты ложились молча, уже в облаке. Правим на выходе: строка вида
# «12» становится числом, всё остальное остаётся как есть.
python3 - "$dest/$(basename "$scenes_src")" <<'PY_IDS' || true
import json, sys
p = sys.argv[1]
try:
    d = json.load(open(p, encoding="utf-8"))
except (OSError, ValueError):
    sys.exit(0)
sc = d.get("scenes", d) if isinstance(d, dict) else d
n = 0
for s in sc:
    if isinstance(s, dict) and isinstance(s.get("id"), str) and s["id"].strip().isdigit():
        s["id"] = int(s["id"].strip())
        n += 1
if n:
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("номера сцен приведены к числу: %d (строка «12» → 12) — иначе "
          "раннер падает на %%03d" % n)
PY_IDS
# fx.json + fx_flare.png — выключатель и картинка эффектов (виньетка, дыхание,
# блик). Как и captions.ass: нет файла в проекте — в облаке ничего не меняется.
#
# `.srt` ИЗ ЭТОГО СПИСКА УБРАН 2026-11-09. Облаку он не нужен ни для чего:
# единственное обращение к нему на раннере — `output_stem()` в
# `cloud_pipeline.py` (как назвать готовый mp4), и только при ОТСУТСТВУЮЩЕЙ
# озвучке; озвучка с 03.11 едет всегда, поэтому имя берётся из неё и ветка
# `.srt` не исполняется. Субтитры вжигаются из `captions.ass`, длительность —
# из `scenes.json`. А наружу он утаскивал рабочее НАЗВАНИЕ ролика прямо в
# имени файла и оставался в истории публичного репозитория навсегда.
# В папку забора настоящий `.srt` после `get.sh` кладёт `srt_keep.py` из
# рабочей папки / папки пользователя — вкладка его не теряет.
#
# СУБТИТРЫ МОГУТ ЕХАТЬ МИМО РЕПОЗИТОРИЯ (09.11, ключ `VIDEORYAD_CAPS_DISPATCH=1`,
# по умолчанию ВЫКЛЮЧЕНО — путь ждёт живой проверки на одной цели).
# `captions.ass` — весь текст сценария дословно, и коммитом в `queue/` он
# оставался в истории ПУБЛИЧНОГО репозитория навсегда. При включённом ключе
# файл в очередь не копируется, а уезжает входом `workflow_dispatch` (gzip+
# base64) — см. блок отправки после пуша и `cloud/caps_in.py`.
_caps_dispatch=0
if [ "${VIDEORYAD_CAPS_DISPATCH:-0}" = 1 ] && [ -f "$src/captions.ass" ]; then
  _caps_dispatch=1
fi
for f in "$src"/overlays.json \
         "$src"/overlays_fetch.scenes.json "$src"/needs_upload.json \
         "$src"/captions.ass "$src"/fx.json "$src"/fx_flare.png; do
  [ -e "$f" ] || continue
  case "$(basename "$f")" in *-дашборд*) continue;; esac
  if [ "$_caps_dispatch" = 1 ] && [ "$(basename "$f")" = "captions.ass" ]; then
    continue
  fi
  cp "$f" "$dest/"
done
# ОЗВУЧКА ОТПРАВЛЯЕТСЯ ТОЛЬКО НА ПРИВАТНУЮ ЦЕЛЬ И ТОЛЬКО ПО КЛЮЧУ (03.11,
# прямое слово пользователя: «пускай она будет в облаке, мы всё равно потом
# всё удаляем… чтобы звуки всплывашек были процентов мощности, а озвучка
# полной»). Включатель — `VIDEORYAD_SHIP_NARRATION=1`.
# ПОЧЕМУ НЕ НА ПУБЛИЧНУЮ: всё, что попадает в queue/, остаётся в ИСТОРИИ git
# НАВСЕГДА, даже после «Clear the queue slot» и удаления релиза. У публичного
# репозитория история открыта всему интернету — то есть голос пользователя
# стал бы общедоступным без возможности отозвать. На приватной цели история
# видна только ему. Поэтому на публичной цели ключ отбивается с объяснением,
# а не молча игнорируется.
# РЕШЕНИЕ ПОЛЬЗОВАТЕЛЯ 03.11, ПОСЛЕ ТОГО КАК Я НАЗВАЛ РИСК ПУБЛИЧНОЙ ИСТОРИИ:
# «Не бояться этого публичного, не публичного. Мне побыстрее надо. У меня
# видео выйдет завтра, через 3 часа оно умрёт и никому не нужно будет — ни
# видеоряд, ни голос. Мне нечего там бояться». Поэтому озвучка отправляется
# ПО УМОЛЧАНИЮ и на ЛЮБУЮ цель, включая публичные (они вдвое быстрее).
# Выключить на один прогон: VIDEORYAD_SHIP_NARRATION=0.
if [ "${VIDEORYAD_SHIP_NARRATION:-1}" = 1 ]; then
  if false; then
    :
  else
    # ГОЛОС ИЩЕМ И В ПАПКЕ ПОЛЬЗОВАТЕЛЯ НА `D:` (04.11, улов `usuario-af`:
    # первая полная сборка вышла БЕЗ ОЗВУЧКИ и молча). После `get.sh` работа
    # идёт в папке ЗАБОРА (`<проект>-cloud`), а mp3 туда никогда не попадал:
    # он лежит рядом с SRT на `D:`. Путь к той папке у нас есть — он записан
    # в `.source_dir`. Ищем по очереди: проект → забор без суффикса → папка
    # пользователя.
    _voice=""
    _vdirs="$src"
    _vsrcdir=""
    for _sd in "$src/.source_dir" "${src%-cloud}/.source_dir" \
               "$HOME/.cache/videoryad/$name.source_dir"; do
      [ -f "$_sd" ] || continue
      _vsrcdir="$(head -1 "$_sd" | tr -d '\r')"
      break
    done
    [ -d "${src%-cloud}" ] && [ "${src%-cloud}" != "$src" ] && _vdirs="$_vdirs ${src%-cloud}"
    [ -n "$_vsrcdir" ] && [ -d "$_vsrcdir" ] && _vdirs="$_vdirs $_vsrcdir"
    for _vd in $_vdirs; do
      for _c in "$_vd"/narration.mp3 "$_vd"/narration.wav "$_vd"/*.mp3 "$_vd"/*.wav; do
        [ -e "$_c" ] || continue
        case "$(basename "$_c")" in sfx*|*-дашборд*) continue;; esac
        _voice="$_c"; break
      done
      [ -n "$_voice" ] && { [ "$_vd" != "$src" ] && echo "озвучка найдена не в проекте, а в $_vd"; break; }
    done
    if [ -n "$_voice" ]; then
      # ОЗВУЧКА В ОЧЕРЕДЬ ИЛИ В ПРИВАТНОЕ ХРАНИЛИЩЕ (09.11).
      # Путь хранилища ВЫКЛЮЧЕН по умолчанию: `VIDEORYAD_NARRATION_STORE=1`
      # плюс адрес в `VIDEORYAD_STORE_REPO=<владелец>/<репо>`. Включённым он
      # кладёт звук ассетом релиза в ПРИВАТНЫЙ репозиторий, а в очередь — один
      # указатель `narration.ptr` (тег и имя ассета, без адреса: указатель
      # уезжает в публичный репозиторий и в `*-project.tgz`, так что имя
      # приватного репо туда писать нельзя — его раннер берёт из секрета).
      # Зачем: замерено живьём 09.11 — `narration.mp3` на 12,1 МБ скачивался
      # АНОНИМНО по SHA старого коммита уже после уборки очереди, а
      # force-push этого не лечит (оторванный блоб отдаётся и по API, и
      # через raw, и обычным `git fetch <sha>`).
      _nar_ext="${_voice##*.}"
      _nar_stored=0
      if [ "${VIDEORYAD_NARRATION_STORE:-0}" = 1 ]; then
        _store="${VIDEORYAD_STORE_REPO:-}"
        if [ -z "$_store" ]; then
          echo >&2
          echo "!! VIDEORYAD_NARRATION_STORE=1, а VIDEORYAD_STORE_REPO не задан." >&2
          echo "   Не угадываю адрес хранилища — иначе ролик уедет немым." >&2
          exit 1
        fi
        # Релиз в приватном хранилище + ассет. `--clobber` чтобы повторная
        # отправка того же ролика заменяла звук, а не падала.
        gh release create "$name" -R "$_store" --title "$name" \
           --notes "озвучка ролика $name (удалить после забора)" >/dev/null 2>&1 || true
        if gh release upload "$name" "$_voice#narration.$_nar_ext" \
             -R "$_store" --clobber >/dev/null 2>&1; then
          python3 - "$dest/narration.ptr" "$name" "narration.$_nar_ext" <<'PYPTR'
import json, sys
json.dump({"tag": sys.argv[2], "asset": sys.argv[3]},
          open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
PYPTR
          _nar_stored=1
          echo "озвучка уехала в ПРИВАТНОЕ хранилище (в публичный репозиторий не попала)"
          echo "  в очереди только указатель narration.ptr; забрать её раннер сможет,"
          echo "  если на цели лежат секреты NARRATION_STORE_TOKEN и NARRATION_STORE_REPO"
        else
          echo >&2
          echo "!! ЗАГРУЗКА ОЗВУЧКИ В ХРАНИЛИЩЕ НЕ УДАЛАСЬ — сборку держу." >&2
          echo "   Проверь, что $_store существует, приватен и доступен этому входу gh." >&2
          echo "   Собрать прежним путём: VIDEORYAD_NARRATION_STORE=0 ship.sh …" >&2
          exit 1
        fi
      fi
      [ "$_nar_stored" = 1 ] || cp "$_voice" "$dest/narration.$_nar_ext"
      # СТАНДАРТ СДАЧИ С 03.11 — ВИДЕОРЯД + ОЗВУЧКА + СУБТИТРЫ. Если
      # субтитров нет, это почти всегда забытый шаг, а не замысел: говорим
      # вслух, но не блокируем (он может попросить ролик без них).
      # СУБТИТРЫ — ТОЖЕ СТОП, А НЕ ПРЕДУПРЕЖДЕНИЕ (04.11, прямое слово
      # пользователя: «не делать сборку видео, пока не убедитесь, что всё
      # вошло туда»). Предупреждение в stderr тонуло в выводе, и ролик
      # уезжал неполным — а правок после ship.sh не бывает.
      # Осознанно без субтитров: VIDEORYAD_NO_CAPTIONS=1.
      # НА `--fetch-only` СУБТИТРОВ ЕЩЁ НЕТ ПО ПОРЯДКУ РАБОТ (04.11, улов
      # `usuario-75`): их делают ПОСЛЕ дашборда и его «собирай», а фетч идёт
      # до. Гейт держал фетч и заставлял делать субтитры раньше времени —
      # брифинг и гейт расходились. Держим только ПОЛНУЮ сборку.
      # УТВЕРЖДЕНО — ЗНАЧИТ ЗАМОРОЖЕНО (10.11, его Z-0019/Z-0020: «Если он
      # утверждён, значит он утверждён» и «пускай пофиксит, чтобы больше
      # никогда такого не повторялось»). Повод: вкладка после его «утверждаю»
      # заменила кадр сцены 50 и отправила пересборку — находка верная,
      # действие запрещённое. Правило держалось памятью вкладки и не
      # удержалось, поэтому держит код: полная сборка сверяет состав с тем,
      # что он утвердил, и отбивает пуш при любом расхождении.
      if [ "$fetch_only" != 1 ] && [ "${VIDEORYAD_RAZMOROZKA:-0}" != 1 ]; then
        if ! python3 "$here/../template/zamorozka.py" check "$src" --tikho; then
          echo >&2
          python3 "$here/../template/zamorozka.py" check "$src" >&2 || true
          echo "   Снять заморозку может ТОЛЬКО пользователь:" >&2
          echo "     python3 ~/.claude/skills/news-video/template/zamorozka.py snyat \"$src\" --slovo-polzovatelya" >&2
          exit 1
        fi
      fi

      # ДЕТИ И ДЕТСКИЕ ПЛОЩАДКИ — СТОП ПЕРЕД ПОЛНОЙ СБОРКОЙ (10.11, его
      # прямое слово: «ни дети, ни детские площадки в кадр не попадают…
      # мне пофиг, где она была — не должно быть на дашборде»). Гейт смотрит
      # вердикт `deti/verdict.json`, который кладёт `template/deti_gate.py`
      # после просмотра контактных листов. На `--fetch-only` не держим:
      # кадры там ещё добираются, проверка идёт перед дашбордом.
      if [ "$fetch_only" != 1 ] && [ "${VIDEORYAD_NO_DETI:-1}" != 1 ]; then
        if ! python3 "$here/../template/deti_gate.py" check "$src" >/dev/null 2>&1; then
          echo >&2
          echo "!! ПРОВЕРКА «ДЕТИ И ДЕТСКИЕ ПЛОЩАДКИ» НЕ ПРОЙДЕНА — СБОРКУ ДЕРЖУ." >&2
          python3 "$here/../template/deti_gate.py" check "$src" >&2 || true
          echo "   Сделать:" >&2
          echo "     python3 ~/.claude/skills/news-video/template/deti_gate.py listy \"$src\"" >&2
          echo "     (листы показать СУБАГЕНТУ, спросить номера сцен с детьми" >&2
          echo "      и площадками — пустые площадки тоже брак)" >&2
          echo "     python3 ~/.claude/skills/news-video/template/deti_gate.py verdikt \"$src\" --vse-chisto" >&2
          echo "   Обход VIDEORYAD_NO_DETI=1 — только по его прямому слову." >&2
          exit 1
        fi
      fi

      if [ "$fetch_only" != 1 ] && [ ! -f "$src/captions.ass" ] \
         && [ "${VIDEORYAD_NO_CAPTIONS:-0}" != 1 ]; then
        _capsrc=""
        for _d in "$src" "${src%-cloud}" "$_vsrcdir"; do
          [ -n "$_d" ] && [ -d "$_d" ] || continue
          for _f in "$_d"/*.srt; do [ -e "$_f" ] && { _capsrc="$_f"; break; }; done
          [ -n "$_capsrc" ] && break
        done
        echo >&2
        echo "!! СУБТИТРОВ НЕТ (captions.ass в папке ролика отсутствует) —" >&2
        echo "   ПОЛНУЮ СБОРКУ ДЕРЖУ. С 03.11 сдаём ГОТОВЫЙ файл:" >&2
        echo "   видеоряд + озвучка + субтитры." >&2
        if [ -n "$_capsrc" ]; then
          echo "   SRT нашёл здесь: $_capsrc" >&2
          echo "   Сделать:" >&2
          echo "     python3 ~/.claude/skills/news-video/template/captions_from_srt.py \\" >&2
          echo "       \"$_capsrc\" --channel \"<КАНАЛ>\"" >&2
        else
          echo "   SRT рядом тоже нет — забери папку пользователя ЦЕЛИКОМ:" >&2
          echo "     python3 ~/.claude/skills/news-video/template/take_folder.py \\" >&2
          echo "       \"<его папка на D:>\" \"$src\"" >&2
        fi
        echo "   Осознанно без субтитров: VIDEORYAD_NO_CAPTIONS=1 ship.sh …" >&2
        exit 1
      fi
      echo "озвучка отправлена: $(basename "$_voice") → narration.${_voice##*.}"
      echo "  (голос 100%, щелчки всплывашек 18% — микс в build_overlays.py)"
    elif [ "$fetch_only" = 1 ]; then
      echo "!! озвучки в папке нет — для fetch-only это норма" >&2
    else
      # ЖЁСТКИЙ СТОП, А НЕ ПРЕДУПРЕЖДЕНИЕ В stderr (04.11). Предупреждение
      # тонуло в выводе, джоб был зелёный, и ролик на 476 МБ приезжал НЕМЫМ
      # — а правок после ship.sh не бывает. Стандарт с 03.11: видеоряд +
      # озвучка + субтитры. Осознанная сборка без голоса:
      # VIDEORYAD_SHIP_NARRATION=0.
      echo >&2
      echo "!! ОЗВУЧКИ НЕТ НИГДЕ — ПОЛНУЮ СБОРКУ ДЕРЖУ." >&2
      echo "   Искал в: $_vdirs" >&2
      echo "   Положи narration.mp3 (или единственный mp3) в папку ролика," >&2
      echo "   либо укажи папку пользователя в .source_dir, либо собери" >&2
      echo "   осознанно немым: VIDEORYAD_SHIP_NARRATION=0 ship.sh …" >&2
      exit 1
    fi
  fi
fi

# ПОЧЕМУ ПО УМОЛЧАНИЮ ОЗВУЧКА НЕ ОТПРАВЛЯЕТСЯ (user, 2026-10-12: «Я озвучку здесь
# накладываю у себя», «если она тебе там не нужна, мне там точно она не
# нужна»). Облаку она не нужна ни для чего: длительность берётся из
# scenes.json, куда scenes_from_srt.py записывает её точно по SRT
# (gap-inclusive, конец последней сцены = конец последней реплики), см.
# narration_duration()/scenes_total_duration() в cloud_pipeline.py. Имя
# выходного файла при отсутствии аудио берётся из SRT.
#
# ПОЧЕМУ ЭТО ВАЖНО, А НЕ ПРОСТО ЭКОНОМИЯ: всё, что попадает в queue/,
# остаётся в ИСТОРИИ git навсегда, даже после «Clear the queue slot».
# Проверено 2026-10-12: в истории облачного репозитория лежат 144 файла
# mp3/wav — голос пользователя ко всем прошлым роликам, включая
# невыпущенные. Если репозиторий когда-нибудь сделают публичным ради
# безлимитных минут Actions, всё это станет общедоступным, и удаление
# релиза задним числом не поможет. Не возвращать этот блок.
# БАН-ЛИСТ — обезличенная копия (ТОЛЬКО md5, без локальных путей и причин).
# Зачем: ~/projects/media-library/.banned_md5.json живёт на машине
# пользователя, у облачного раннера медиатеки нет, и до 2026-10-15 бан на
# облачный фетч не действовал ВООБЩЕ. Поймано живьём: забаненный стоковый
# клип (замок/хранилище) вернулся матрицей в planeta-territorii-1610, хотя
# в бан-листе лежал. fetch_shard.py видит этот файл и выставляет
# VIDEORYAD_BANNED_FILE, который читает fetch_assets_news.py.
# Пути и причины не отправляются: в публичном репозитории они раскрывают
# названия чужих проектов, а для проверки нужен только хеш.
ban_src="$HOME/projects/media-library/.banned_md5.json"
if [ -f "$ban_src" ]; then
  python3 - "$ban_src" "$dest/.banned_md5.json" <<'PY' || true
import json, sys
src, dst = sys.argv[1], sys.argv[2]
try:
    data = json.load(open(src, encoding="utf-8"))
except (OSError, ValueError):
    raise SystemExit(0)
out = {}
for h, info in (data.items() if isinstance(data, dict) else []):
    entry = {}
    if isinstance(info, dict) and info.get("until"):
        entry["until"] = info["until"]      # срочный бан остаётся срочным
    out[h] = entry
json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"  бан-лист: {len(out)} md5 отправлено в очередь (без путей и причин)")
PY
fi

# ЛИСТ ОТПЕЧАТКОВ КАДРА — РЯДОМ С md5 (2026-11-13). Без него облачный фетч
# знает только точный файл, а поиск отдаёт ТОТ ЖЕ снимок пережатой копией:
# именно так забаненный кадр возвращался каждый день («я забанил, а оно
# лезет»). Формат обезличен так же: только хеш, срок и проект.
ban_ph_src="$HOME/projects/media-library/.banned_phash.json"
if [ -f "$ban_ph_src" ]; then
  python3 - "$ban_ph_src" "$dest/.banned_phash.json" <<'PH' || true
import json, sys
src, dst = sys.argv[1], sys.argv[2]
try:
    data = json.load(open(src, encoding="utf-8"))
except (OSError, ValueError):
    raise SystemExit(0)
out = {}
for h, info in (data.items() if isinstance(data, dict) else []):
    entry = {}
    if isinstance(info, dict):
        if info.get("until"):
            entry["until"] = info["until"]
        if info.get("project"):
            entry["project"] = info["project"]
    out[h] = entry
json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"  отпечатки кадров: {len(out)} отправлено в очередь")
PH
fi

# DOSSIER — ВЛОЖЕНИЯ ГЕОРАДАРА, ЕДУТ В ОЧЕРЕДЬ (01.12.2026, улов usuario-2e
# и usuario-25: fetch_direct_url уже умеет брать локальный путь из dossier/,
# но раннер GH Actions клонирует репозиторий, а не локальный диск — без
# этого копирования path в source_query там просто не существует, и даже
# починенный fetch_direct_url не находит файл). Аддитивно, прежнее
# поведение (images/overlays/insets) не меняется.
if [ -d "$src/dossier" ]; then
  mkdir -p "$dest/dossier"
  find "$src/dossier" -maxdepth 1 -type f -exec cp {} "$dest/dossier/" \;
  echo "  досье: $(ls "$dest/dossier" 2>/dev/null | wc -l) файлов"
fi

# dashboard-picked frames + overlay photos (FROM DASH / REBUILD)
if compgen -G "$src/images/scene_*" >/dev/null; then
  mkdir -p "$dest/images"; cp "$src/images"/scene_* "$dest/images/"
  [ -f "$src/images/.built.json" ] && cp "$src/images/.built.json" "$dest/images/"
  # GitHub рубит файлы >100 МБ и предупреждает на >50. Пиннутый целиком не-
  # индексированный длинный библиотечный клип копируется entire (60-160 МБ).
  # Обрезаем такие до длины сцены прямо в очереди (3-й раз, см. память
  # feedback_ship_to_github_asap). Только видео, только >45 МБ.
  ffm="$(command -v ffmpeg || echo ~/.local/bin/ffmpeg)"
  sc="$scenes_src"
  if [ -n "$sc" ] && [ -x "$ffm" ]; then
    for big in $(find "$dest/images" -name 'scene_*.mp4' -size +45M 2>/dev/null); do
      sid=$(basename "$big" | sed 's/scene_0*//;s/\.mp4//')
      dur=$(python3 -c "import json,sys;d=json.load(open('$sc'));print(next((s['duration_sec'] for s in d['scenes'] if s['id']==$sid),8))" 2>/dev/null || echo 8)
      t=$(python3 -c "print(max(3.0,$dur+1.0))" 2>/dev/null || echo 9)
      "$ffm" -y -ss 1 -i "$big" -t "$t" -an \
        -vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30" \
        -c:v libx264 -preset veryfast -crf 22 "$big.trim.mp4" -loglevel error \
        && mv "$big.trim.mp4" "$big" \
        && echo "  обрезал большой клип scene_$sid -> $(du -h "$big" | cut -f1)"
    done
  fi
fi
# ЭФФЕКТЫ ПЛАНЕТЫ СТАВЯТСЯ САМИ, ЕСЛИ ВКЛАДКА ИХ НЕ ПОСТАВИЛА (05.11, его
# прямое слово по сданному ролику «Дизелька солянка»: «я вижу только радар…
# мы разрабатываем, тратим токены на новые эффекты, чтобы потом их не
# применять в видео?»). Инструмент `fx_put.py --auto` был — и ровно поэтому
# не сработал: вкладка про него забыла, а забытый эффект виден только в
# готовом файле, когда правок уже не бывает. Теперь это шаг СБОРКИ, а не
# памятка: на ПЛАНЕТЕ переходы доставляются до нормы автоматически, первые
# три садятся в первую четверть ролика. Канал и потолки проверяет сам
# `fx_put.py` — на других каналах он откажет, и это не ошибка сборки.
# Выключатель на случай осознанного отказа: VIDEORYAD_NO_FX=1.
# ПОВТОРНЫЙ ВЫЗОВ ПОСЛЕ ЗАМОРОЗКИ ЛОМАЛ СДАЧУ (30.11.2026, его слово: «может
# быть, кнопки надо было раньше вставить, а не после того, как утвердил»).
# fx_put.py --auto писал scenes.json заново на КАЖДОЙ полной сборке, даже
# когда ставить было уже нечего — мтайм файла после его «утверждаю» обгонял
# `.posledniy_prosmotr`, и `zamorozka.py postavit` честно отбивал сдачу
# словами «кадры изменились после последнего показа дашборда», хотя состав
# не менялся ни на кадр. Эффекты/кнопки обязаны лечь ДО того, как дашборд
# показан и утверждён, — не после. Если заморозка уже стоит, тут ставить
# больше нечего и трогать файл нельзя.
if [ "$fetch_only" != 1 ] && [ -n "$scenes_src" ] && [ "${VIDEORYAD_NO_FX:-0}" != 1 ] && [ ! -f "$src/.utverzhdeno.json" ]; then
  _fx_tool="$HOME/.claude/skills/news-video/template/fx_put.py"
  if [ -f "$_fx_tool" ]; then
    _fx_out="$(python3 "$_fx_tool" "$scenes_src" --auto 2>&1)" || true
    case "$_fx_out" in
      *"ТОЛЬКО на ПЛАНЕТЕ"*) : ;;   # другой канал — молча, это норма
      *) printf '%s\n' "$_fx_out" | sed 's/^/  /' ;;
    esac
    # ФАЙЛ СЦЕН В ОЧЕРЕДЬ КОПИРУЕТСЯ ВЫШЕ (строка `cp "$scenes_src" "$dest/"`),
    # А ЭФФЕКТЫ СТАВЯТСЯ ЗДЕСЬ — ЗНАЧИТ КОПИЮ НАДО ОБНОВИТЬ (05.11, улов
    # `usuario-c5`, блокер). Без этого `ship.sh` честно печатал «эффектов в
    # ролике: 16», ставил их в ИСХОДНЫЙ scenes.json, а в облако уезжала копия
    # БЕЗ них: в сданном ролике из шестнадцати эффектов доехал один — врезка,
    # потому что у неё есть отдельный файл в `insets/`. Классический «успех,
    # за которым нет работы», и поймать его можно было только кадрами из
    # готового mp4.
    cp "$scenes_src" "$dest/" 2>/dev/null || true
    _fx_q="$(python3 - "$dest/$(basename "$scenes_src")" <<'PYQ'
import json, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    sys.exit(0)
n = sum(1 for s in d.get("scenes", []) if str(s.get("fx", "")).strip())
print(n)
PYQ
)"
    echo "  эффектов В ОЧЕРЕДИ (то, что реально уедет): ${_fx_q:-0}"
  fi
fi
# ВРЕЗКИ ЭФФЕКТА №3 (04.11). Сцена с ключом "fx": "inset" собирается на
# раннере через fx_inset.py, и видео-врезка обязана доехать вместе с кадрами.
# Папка отдельная (не images/), чтобы файл врезки не попал ни под один глоб
# `scene_NNN.*` — иначе его приняли бы за сам кадр сцены (проверки медиатеки,
# обрезка больших клипов, дедуп). Жмёт врезку `fx_put.py` при постановке.
if compgen -G "$src/insets/scene_*.mp4" >/dev/null; then
  mkdir -p "$dest/insets"; cp "$src/insets"/scene_*.mp4 "$dest/insets/"
  echo "  врезки эффекта: $(ls "$dest/insets" | wc -l) шт, $(du -sh "$dest/insets" | cut -f1)"
fi
# Ключ стоит, а файла нет — эффект молча не встанет (сцена соберётся обычным
# кадром). Это не стоп, но сказать надо ДО пуша: правок после ship.sh не бывает.
if [ -n "$scenes_src" ]; then
  _fx_nofile="$(python3 - "$scenes_src" "$src/insets" <<'PYFX'
import json, os, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    sys.exit(0)
miss = [str(s.get("id")) for s in d.get("scenes", [])
        if str(s.get("fx", "")).strip().lower() == "inset"
        and not os.path.isfile(os.path.join(sys.argv[2],
                                            "scene_%03d.mp4" % int(s.get("id", 0))))]
print(", ".join(miss))
PYFX
)"
  if [ -n "$_fx_nofile" ]; then
    echo "  ЭФФЕКТ-ВРЕЗКА БЕЗ ФАЙЛА (сцены $_fx_nofile): соберутся ОБЫЧНЫМ кадром."
    echo "  Поставить: python3 ~/.claude/skills/news-video/template/fx_put.py <scenes.json> <sid> <видео>"
  fi
fi
# ВЕЗЁМ ЛЮБОЕ ИМЯ ФАЙЛА ВСПЛЫВАШКИ, А НЕ ТОЛЬКО `scene_*` (11.11,
# НА-РАСКАТКУ п.3 + три независимые вкладки за одну смену). Инструменты
# кладут и `pop_<id>.jpg`; такой файл НЕ уезжал, облако роняло запись в
# `overlays.dropped.json` с формулировкой «не добыло фото», и вкладка шла
# искать проблему в облако. Лечение — не переименование, а приём любого
# имени: что названо в `overlays.json`, то и везём.
if [ -d "$src/overlays" ]; then
  mkdir -p "$dest/overlays"
  find "$src/overlays" -maxdepth 1 -type f \
       ! -name '*.ovthumb.*' ! -name '*.text.*' \
       \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.webp' \
          -o -iname '*.gif' -o -iname '*.mp4' -o -iname '*.mov' -o -iname '*.webm' \) \
       -exec cp {} "$dest/overlays/" \;
fi
# СВЕРКА СЛОЯ ВСПЛЫВАШЕК ЖИВЁТ ВНЕ `if compgen` (11.11, улов второй смены,
# ПРИОРИТЕТ 1). Раньше и копирование, и гейт сидели в ОДНОМ условии: нет
# файлов с именем `overlays/scene_*` — нет ни копирования, ни проверки, и
# ролик уезжал без слоя МОЛЧА. Теперь проверка идёт всегда, когда есть
# `overlays.json`, даже если в `overlays/` нет ни одного файла.
  # НИКОГДА не чинить расхождение overlays.json <-> overlays/*.* здесь
  # молча — раньше (до 2026-09-16) этот блок САМ дописывал "забытые" записи,
  # найдя файл-сироту на диске. Один раз файл-сирота оказался НЕ забытой
  # записью, а всплывашкой, которую пользователь сознательно убрал ✕ на
  # дашборде (drop_overlay чистил JSON, но не удалял фото) — ship.sh увидел
  # сироту и молча вернул её в шипуемый overlays.json, отменив решение
  # пользователя прямо в момент отправки. Баг всплыл только на этапе
  # сборки на GitHub — пользователь в ярости запретил ЛЮБЫЕ проверки/фиксы
  # после ship.sh: "тройную перепроверку делай перед тем как пошлёшь".
  # Теперь: расхождение = ЖЁСТКИЙ СТОП здесь, до пуша, а не тихий патч.
  # (Корень бага уже отдельно починен: drop_overlay в review.py теперь
  # удаляет и сам файл, так что при исправном review.py сирот быть не
  # должно вообще — эта проверка чисто defense-in-depth.)
  if [ -f "$dest/overlays.json" ]; then
    # В РЕЖИМЕ --fetch-only ЗАПИСЬ БЕЗ ФАЙЛА — ЭТО НОРМА, А НЕ СИРОТА
    # (2026-10-17). Скилл требует собрать overlays.json ДО дашборда, а фото
    # для фото-всплывашек добывает как раз облако — на момент отправки файлов
    # физически нет, и проверка валила ship с «записи без файла». Вкладка
    # обходила это, выкладывая 12 записей в скратчпад и возвращая после
    # get.sh. Проверка «файл без записи» остаётся в обоих режимах: она ловит
    # всплывашку, которую пользователь снял ✕, а файл остался.
    python3 - "$dest" "$fetch_only" <<'PY'
import json, glob, os, re, sys
dest = sys.argv[1]
fetch_only = (len(sys.argv) > 2 and sys.argv[2] == "1")
ovp = os.path.join(dest, "overlays.json")
ov = json.load(open(ovp, encoding="utf-8"))
# СВЕРКА ИДЁТ ПО ИМЕНИ ИЗ САМОЙ ЗАПИСИ (11.11). Раньше гейт искал на
# диске строго `scene_<номер>.<ext>` и честный `pop_<id>.jpg` считал
# «записью без файла» — отправка отменялась, съело три захода.
want = {}          # номер сцены -> имя файла, которое назвала запись
for _k, _v in ov.items():
    if not str(_k).isdigit() or not isinstance(_v, dict):
        continue
    _ph = _v.get("photo")
    if _ph:
        want[str(_k)] = os.path.basename(str(_ph))
have = set(want)
# Файла требуют ТОЛЬКО записи с непустым "photo". Чисто ТЕКСТОВАЯ всплывашка
# ({"text": {...}} без "photo") — штатная фича канала «5 МИНУТ», файл ей не
# нужен; до 2026-10-11 такая запись валила ship.sh как ложную сироту
# (5min-tramp-zelya-1210: 19 текстовых всплывашек -> STOP перед пушем).
on_disk = {}        # имя файла -> полный путь
for f in sorted(glob.glob(os.path.join(dest, "overlays", "*.*"))):
    bn = os.path.basename(f)
    # `.before_crop.` — прежний кадр, который `crop_brand --na-mesto`
    # оставляет рядом (11.11): это страховка вкладки, а не слой.
    if ".ovthumb." in bn or ".text." in bn or ".before_crop." in bn:
        continue            # (video-thumb + text-overlay render) — not real
                             # overlay assets, false orphan otherwise. .text.
                             # added 2026-10-10 (cross-session report) — only
                             # .ovthumb. was excluded here, same gap selfcheck.py's
                             # own dedup pass already closed for this exact reason.
    # Служебные файлы папки (`manifest.json` и прочее не-медиа) сиротами
    # НЕ считаются — иначе гейт валит ship на каждом заборе (11.11).
    if os.path.splitext(bn)[1].lower() not in (
            ".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp4", ".mov", ".webm"):
        continue
    on_disk[bn] = f
_used = set(want.values())
# СИРОТОЙ СЧИТАЕТСЯ ТОЛЬКО НАШ СОБСТВЕННЫЙ ФАЙЛ СЛОЯ — `scene_NNN.*` или
# `pop_NNN.*` (11.11). В `overlays/` рядом лежит СЫРЬЁ с родными именами
# источника (`OstashkoNews_228385.jpg` и подобные): на него запись не
# ссылается и ссылаться не должна, сиротой оно не является.
_ours = re.compile(r"^(?:scene|pop)_\d+\.", re.I)
orphan_names = sorted(bn for bn in on_disk
                      if bn not in _used and _ours.match(bn))   # файл без записи
orphan_entries = sorted((k for k, bn in want.items() if bn not in on_disk),
                        key=int)                                 # запись без файла
# номера сцен файлов-сирот — ими ищется план в overlays.dropped.json
orphan_files = []
for bn in orphan_names:
    m = re.search(r"_0*(\d+)\.", bn)
    orphan_files.append(m.group(1) if m else bn)

# ПЛОСКИЙ ФОРМАТ ТЕКСТОВОЙ ВСПЛЫВАШКИ — ОТДЕЛЬНОЕ СООБЩЕНИЕ (11.11,
# ПРИОРИТЕТ 1Г, улов `usuario-71`; у неё так ушли 33 записи за раз).
# Запись `{"words": …, "color": …, "pos": …}` БЕЗ обёртки `text` облако
# считает фото-всплывашкой, идёт искать файл, не находит и списывает её
# с причиной «не добыло фото (FAILED)» — вкладка после этого ищет
# проблему в облаке и в фетче, а она в ФОРМАТЕ ЗАПИСИ. Проверяем формат,
# а не только наличие файла. Рабочий формат — вложенный:
#   {"text": {"words": …, "color": …, "pos": …, "sound": …, "at": …, "scale": 1.0}}
_FLATKEYS = ("words", "color", "pos", "sound", "at", "scale", "style")
flat = []
for k, v in ov.items():
    if not str(k).isdigit() or not isinstance(v, dict):
        continue
    if v.get("text") or v.get("photo"):
        continue
    if any(f in v for f in _FLATKEYS):
        flat.append(str(k))
flat.sort(key=int)
if flat:
    print("STOP: ПЛОСКИЙ ФОРМАТ текстовой всплывашки — ship ОТМЕНЁН.")
    print(f"  сцены: {flat}")
    print("  Это НЕ про облако и НЕ про фетч: запись лежит плоско")
    print('   {"words": …, "color": …, "pos": …}, облако читает её как ФОТО-')
    print("  всплывашку, файла не находит и списывает с причиной «не добыло фото».")
    print("  ЛЕЧЕНИЕ — обернуть поля в \"text\":")
    print('   {"text": {"words": …, "color": …, "pos": …, "sound": …, "at": …, "scale": 1.0}}')
    print("  Почини в $src (НЕ в очереди) и перезапусти ship.sh.")
    sys.exit(1)

# СВЕЖИЙ `overlays.dropped.json` ГОВОРИТСЯ ВСЛУХ (11.11, ПРИОРИТЕТ 3).
# Файл сам называет СЦЕНЫ и ПРИЧИНУ потери слоя, и его раньше никто не
# читал. НО он показывает состояние НА МОМЕНТ ЗАПИСИ: устаревший файл
# один раз чуть не заставил вернуть надписи, которые вкладка сняла
# осознанно. Поэтому говорим только про файл СВЕЖЕЕ `overlays.json`.
_dropped_p = os.path.join(dest, "overlays.dropped.json")
if os.path.isfile(_dropped_p):
    try:
        _dmt = os.path.getmtime(_dropped_p)
        _omt = os.path.getmtime(ovp)
    except OSError:
        _dmt = _omt = 0
    if _dmt >= _omt:
        try:
            _dd = json.load(open(_dropped_p, encoding="utf-8"))
        except Exception:
            _dd = {}
        if _dd:
            _ks = sorted((str(k) for k in _dd), key=lambda x: int(x) if x.isdigit() else 0)
            print(f"ВНИМАНИЕ: overlays.dropped.json СВЕЖЕЕ overlays.json — "
                  f"потеряно записей: {len(_ks)} (сцены {', '.join(_ks[:15])}"
                  f"{'…' if len(_ks) > 15 else ''}).")
            print("  Это журнал потерь слоя: смотри причину в нём и решай, "
                  "возвращать ли записи.")
    else:
        print("overlays.dropped.json СТАРШЕ overlays.json — не читаю его: "
              "показывает состояние ДО твоей правки.")

# СЛОЙ ВСПЛЫВАШЕК ПРОВЕРЯЕТСЯ ПО БАН-ЛИСТУ (11.11, ПРИОРИТЕТ 4).
# `overlays/` не проходил ни бан, ни сита — забаненные кадры находились в
# нём случайно (четыре штуки у двух вкладок за смену).
_ban_p = os.path.join(os.path.expanduser("~"), "projects", "media-library",
                      ".banned_md5.json")
if os.path.isfile(_ban_p):
    import hashlib, datetime
    try:
        _ban = json.load(open(_ban_p, encoding="utf-8"))
    except Exception:
        _ban = {}
    _today = datetime.date.today().isoformat()
    _hits = []
    for f in sorted(glob.glob(os.path.join(dest, "overlays", "scene_*.*"))):
        bn = os.path.basename(f)
        if ".ovthumb." in bn or ".text." in bn:
            continue
        try:
            h = hashlib.md5(open(f, "rb").read()).hexdigest()
        except OSError:
            continue
        rec = _ban.get(h)
        if not rec:
            continue
        until = (rec or {}).get("until")
        if until and until < _today:
            continue          # срок бана вышел — кадр снова разрешён
        _hits.append((bn, (rec or {}).get("reason", "?"), until or "навсегда"))
    if _hits:
        print("STOP: В СЛОЕ ВСПЛЫВАШЕК ЗАБАНЕННЫЕ КАДРЫ — ship ОТМЕНЁН.")
        for bn, reason, until in _hits:
            print(f"  {bn} — бан «{reason}», до {until}")
        print("  -> замени кадр всплывашки (или сними её) и перезапусти ship.sh.")
        print("  Бан на слой распространяется так же, как на сцены.")
        sys.exit(1)
if fetch_only and orphan_entries:
    print(f"fetch-only: записей без файла {len(orphan_entries)} — это и есть задание "
          f"облаку ({', '.join(orphan_entries[:12])}{'…' if len(orphan_entries) > 12 else ''}), "
          f"не сирота. Проверю их при переносе из забора.")
    orphan_entries = []
if orphan_files or orphan_entries:
    print("STOP: overlays.json и overlays/*.* разошлись — ship ОТМЕНЁН.")
    if orphan_files:
        print(f"  файлы без записи в overlays.json (сироты): {orphan_names}")
        # СНАЧАЛА ИСКАТЬ ЗАПИСЬ, А НЕ УНОСИТЬ КАДР (07.11, улов вкладки
        # `usuario-65`). Самая частая причина сироты — не «всплывашку
        # сняли», а облако выбросило запись, когда фото не нашлось; на
        # следующем круге кадр пришёл, а возвращать его некуда. План
        # удалённой записи лежит в `overlays.dropped.json` рядом.
        _dropped = os.path.join(dest, "overlays.dropped.json")
        if os.path.isfile(_dropped):
            try:
                _d = json.load(open(_dropped, encoding="utf-8"))
            except Exception:
                _d = {}
            _back = [k for k in orphan_files if k in _d]
            if _back:
                print(f"  -> ПЛАН ЕСТЬ: записи {_back} лежат в overlays.dropped.json —")
                print("     верни их в overlays.json, это и есть лечение.")
        print("  -> либо это забытая запись (дописать в overlays.json руками")
        print("     или взять из overlays.dropped.json),")
        print("     либо всплывашку сняли, а файл остался.")
        # ПЕРВЫМ СОВЕТОМ — УНЕСТИ В `.trash/`, А НЕ УДАЛИТЬ (03.11, улов
        # `usuario-15`). Сообщение советило «удалить файл», а строкой ниже —
        # унести в `.trash/`; вкладка читает первое. Удалённый кадр уже
        # забанен рефетчем, вернуть его можно только облачным прогоном, то
        # есть совет «удалить» дороже совета «унести».
        print("     ЛЕЧЕНИЕ: унеси файл из overlays/ в .trash/ рядом с")
        print("     проектом (`mkdir -p .trash && mv overlays/scene_NNN.* .trash/`)")
        print("     — тогда кадр можно вернуть без облачного прогона. Удалять")
        print("     тоже можно, но это уже без возврата.")
        # ПЕРЕИМЕНОВАННЫЙ ФАЙЛ — ТОЖЕ СИРОТА (01.11, улов `usuario-a5`).
        # Снимая всплывашку, вкладка из осторожности переименовала
        # `scene_060.jpg` в `scene_060.jpg.snyato` вместо удаления. Гейт
        # считает сироту по НОМЕРУ СЦЕНЫ, чужое расширение его не скрывает —
        # и ship честно встал на уже утверждённом ролике. Гейт прав, но
        # сообщение этого не объясняло.
        print("     ВНИМАНИЕ: переименованный файл (scene_060.jpg.snyato и")
        print("     подобное) тоже считается сиротой — сирота ищется по НОМЕРУ")
        print("     СЦЕНЫ, а не по расширению. Снял всплывашку — УДАЛИ файл,")
        print("     не переименовывай. Нужна страховка — унеси его из")
        print("     overlays/ в .trash/ рядом с проектом.")
    if orphan_entries:
        print(f"  записи в overlays.json без файла: {orphan_entries}")
        print("  -> дофетчить фото или убрать запись.")
    print("  Почини в $src (НЕ в очереди), перезапусти ship.sh. Никогда не")
    print("  патчить расхождение здесь и уж тем более после push.")
    sys.exit(1)
PY
fi
# pop-up sounds — WITHOUT these the sfx step finds nothing and the видеоряд
# ships silent (chernaya-zima, 2026-09-06: had to bake sfx locally after)
#
# СВЕЖАЯ ПАПКА РОЛИКА СОБИРАЛАСЬ НЕМОЙ (2026-10-20, улов `usuario-40`, стоило
# лишней сборки). Условие выше брало звуки ТОЛЬКО из папки проекта, а каталог
# `sfx/` есть лишь у проектов, УНАСЛЕДОВАННЫХ копированием от прошлых роликов.
# Проект, собранный с нуля (`scenes_from_srt.py` + свои файлы), его не получает
# вовсе — раннер пишет «звук 'whoosh' не найден» по каждой всплывашке, затем
# «нет звуков для наложения — просто копирую видео», и готовый видеоряд
# приезжает с ОДНИМ потоком, без звуковой дорожки.
# Коварство: ни одна проверка этого не ловила. `selfcheck` смотрит поле `sound`
# в `overlays.json` (оно заполнено, exit 0), QA-отчёт про звук молчит, а в логе
# правда тонет среди двух десятков одинаковых строк. Поймали только `ffprobe`
# по чек-листу ПОСЛЕ `get.sh` — то есть ценой целой пересборки.
# Поэтому долив из скилла: звуки — часть движка, а не имущество папки ролика.
_sfx_from=""
if compgen -G "$src/sfx/*" >/dev/null; then
  _sfx_from="$src/sfx"
elif compgen -G "$HOME/.claude/skills/news-video/template/sfx/*" >/dev/null; then
  _sfx_from="$HOME/.claude/skills/news-video/template/sfx"
  echo "  звуков в папке ролика нет — беру штатные из скилла (иначе видеоряд приедет немым)"
fi
if [ -n "$_sfx_from" ]; then
  mkdir -p "$dest/sfx"; cp "$_sfx_from"/* "$dest/sfx/" 2>/dev/null || true
  echo "  sfx: $(ls "$dest/sfx" 2>/dev/null | wc -l) файлов в очереди"
else
  echo "  ВНИМАНИЕ: звуков нет ни в папке ролика, ни в скилле — видеоряд будет НЕМЫМ" >&2
fi
# Куда класть готовый видеоряд — помним ЛОКАЛЬНО, в очередь это не отправляем.
# В .source_dir лежит путь к папке пользователя на D: вместе с названием темы
# ролика; в публичном репозитории он уехал бы в релиз и в историю git навсегда.
# ОТМЕТКА ВРЕМЕНИ ОТПРАВКИ (05.11, улов `usuario-e4`). По ней `get.sh`
# понимает, что релиз с тем же именем СТАРШЕ последней отправки, то есть
# остался от прошлого прогона, и распаковывать его поверх рабочей папки
# нельзя: это откатывает целый круг правок, печатая при этом бодрое
# «кадры получены, потерь нет».
mkdir -p "$HOME/.cache/videoryad"
date -u +%Y-%m-%dT%H:%M:%SZ > "$HOME/.cache/videoryad/$name.shipped" 2>/dev/null || true
if [ -f "$src/.source_dir" ]; then
  mkdir -p "$HOME/.cache/videoryad"
  cp "$src/.source_dir" "$HOME/.cache/videoryad/$name.source_dir"
fi
rm -f "$dest/.source_dir"

# ТЕКСТ СЦЕНАРИЯ И .srt ЕДУТ В ОБЛАКО КАК ЕСТЬ — ВЫЧИСТКА ОТМЕНЕНА
# пользователем 2026-10-15 («чересчур все запаниковали… поубирали то, что
# самим нужно»). Вычистка 14.10 стоила больше, чем защищала: дашборд из
# облачной копии приезжал с пустыми карточками, по ним нельзя было понять,
# про что сцена. Ключи по-прежнему живут в GitHub Secrets и в очередь не
# едут — это отдельная история и её НЕ трогаем.

# ОБЯЗАТЕЛЬНЫЕ ЭЛЕМЕНТЫ — ЖЁСТКИЙ СТОП ПЕРЕД ПОЛНОЙ СБОРКОЙ (06.11, его
# прямое слово: «сделать эти элементы обязательными при сборке»). Список один
# на оба гейта и лежит в `template/obyazatelno.py`: дашборд спрашивает его
# `selfcheck.py`, полную сборку — эта проверка. Правок после ship.sh не
# бывает, поэтому здесь именно стоп, а не предупреждение в stderr: на
# озвучке 04.11 ровно такое предупреждение утонуло в выводе.
# Осознанно без них: VIDEORYAD_NO_MUST=1 ship.sh …
if [ "$fetch_only" != 1 ] && [ -n "$scenes_src" ] && [ "${VIDEORYAD_NO_MUST:-0}" != 1 ] \
   && [ ! -f "$src/.utverzhdeno.json" ]; then
  if ! python3 "$HOME/.claude/skills/news-video/template/obyazatelno.py" \
         "$scenes_src" --gate video; then
    echo >&2
    echo "!! ОБЯЗАТЕЛЬНЫХ ЭЛЕМЕНТОВ НЕТ — ПОЛНУЮ СБОРКУ ДЕРЖУ." >&2
    echo "   Поставь их (команды напечатаны выше) и повтори ship.sh." >&2
    echo "   Осознанно без них: VIDEORYAD_NO_MUST=1 ship.sh …" >&2
    echo "   (большое число в списке — это НЕ катастрофа: по правилу 25.11" >&2
    echo "   список — меню, не чек-лист, пропуск позиции без материала в" >&2
    echo "   тексте — норма; тревога только если и общая плотность низкая)" >&2
    exit 1
  fi
fi

# ВИЗУАЛЬНАЯ СВЕРКА НАЙДЕННЫХ КАДРОВ — ЖЁСТКИЙ СТОП (10.12.2026, его прямое
# слово после живого случая: сцена с запросом «Путин и Елизавета II, Лондон
# 2003» вернула мертвецов Гражданской войны США из Техаса, другая — чужой
# превью-баннер с чужим заголовком, третья — чёрную заглушку, и все три
# дошли до дашборда, потому что `accept_scenes.py`/`query_lint.py` проверяют
# ТЕКСТ запроса, а не содержимое кадра. Алгоритм «лист + субагент смотрит»
# был в SKILL.md с 23.10, но держался на памяти вкладки — вкладка его не
# вызвала. Его слово: «Это надо писать в код, чтобы ты без неё не мог
# двигаться, пока не посмотришь». Подробности и механика —
# `template/kadry_sverka.py`. Осознанно без неё: VIDEORYAD_BEZ_SVERKI_KADROV=1
if [ "$fetch_only" != 1 ] && [ -n "$scenes_src" ] && [ "${VIDEORYAD_BEZ_SVERKI_KADROV:-0}" != 1 ]; then
  if ! python3 "$HOME/.claude/skills/news-video/template/kadry_sverka.py" \
         "$src" --status "$scenes_src"; then
    echo >&2
    echo "!! ВИЗУАЛЬНАЯ СВЕРКА НЕ ПРОЙДЕНА — ПОЛНУЮ СБОРКУ ДЕРЖУ." >&2
    echo "   Команды напечатаны выше. Осознанно без неё:" >&2
    echo "   VIDEORYAD_BEZ_SVERKI_KADROV=1 ship.sh …" >&2
    exit 1
  fi
fi

# НА НАШИХ ЭЛЕМЕНТАХ СЛОЁВ НЕ БЫВАЕТ — ЖЁСТКИЙ СТОП ПЕРЕД ПОЛНОЙ СБОРКОЙ
# (09.11, его прямое слово, дважды за полчаса, второй раз с требованием
# «зашей в память и в скиллы, зашей жёстким правилом»: «На наших элементах не
# должны быть ни надписей, ни всплывашек. Наши элементы, которые мы делаем
# при помощи наших карточек из арсенала… там уже всё есть, там полный цикл
# законченный всего, там не надо ничего больше иллюстрировать»).
#
# Дашборд это держит `selfcheck.py`, но правок после ship.sh не бывает, а
# слой на карточку умеет приехать ПОЗЖЕ дашборда: пользователь добавляет
# всплывашку голосом, вкладка двигает карточку на занятую сцену, `review.py`
# пишет свою запись. Поэтому тот же отказ стоит и здесь — не предупреждением
# в stderr (на озвучке 04.11 ровно такое утонуло в выводе), а стопом.
#
# ЗАПРЕЩЕНО: наложение ПОВЕРХ рисованного кадра — надпись, надпись из-под
# маски, фото-всплывашка, переход `fx`, блик с пылинками, видео-врезка.
# НЕ ТРОГАЕМ: текст ВНУТРИ элемента (реплика цитаты-сплита, числа в
# `pie`/`bars`/`slider`/`map`, тезисы в `pull`/`wall`/`poster`, строки в
# `dossier`) — это содержание карточки, а не слой. Правило и текст отказа —
# один на оба гейта, в `template/cards_queue.py`.
# Осознанно со слоями: VIDEORYAD_CARD_LAYERS_OK=1 ship.sh … — только по его
# прямому слову.
if [ "$fetch_only" != 1 ] && [ -n "$scenes_src" ] \
   && [ "${VIDEORYAD_CARD_LAYERS_OK:-0}" != 1 ]; then
  if ! (cd "$src" && python3 \
        "$HOME/.claude/skills/news-video/template/cards_queue.py" \
        --gate "$scenes_src" "$src"); then
    echo >&2
    echo "!! СЛОИ НА НАШИХ ЭЛЕМЕНТАХ — ПОЛНУЮ СБОРКУ ДЕРЖУ." >&2
    echo "   Карточка — законченный кадр, поверх неё не идёт ничего." >&2
    echo "   Сними слой и повтори ship.sh. Осознанно со слоями:" >&2
    echo "   VIDEORYAD_CARD_LAYERS_OK=1 ship.sh …" >&2
    exit 1
  fi
fi

# catch video-lead drift BEFORE it ships, not after the cloud's QA report —
# a scene approved on the dashboard as video can silently end up a photo on
# disk (source_query asked for video, the fetcher fell back to a photo and
# nobody re-ran the checker). Warn loudly here; not fatal (frozen-dashboard
# rule — don't block a ship over it once the user approved), just visible.
_lead_warn=""
if [ "$fetch_only" != 1 ] && [ -n "$scenes_src" ] && [ -d "$dest/images" ]; then
  _lead_out="$(python3 "$HOME/.claude/skills/news-video/template/check_lead.py" \
               "$scenes_src" "$dest/images" 2>&1 || true)"
  printf '%s\n' "$_lead_out" | sed 's/^/  [видео-лид] /'
  # ЗАПОМИНАЕМ ДЛЯ ФИНАЛА (23.10). Предупреждение печаталось в середине длинного
  # вывода и терялось: вкладка прошла мимо «ВИДЕО-ЛИД НЕ ВЫПОЛНЕН» и получила
  # от пользователя ровно ту претензию, о которой оно предупреждало —
  # «ни видео, ни графиков, ни карт, чистые цитаты».
  printf '%s' "$_lead_out" | grep -qiE 'НЕ ВЫПОЛНЕН|мало видео|видео: 0' && _lead_warn=1
fi

# БИБЛИОТЕЧНАЯ СЦЕНА БЕЗ ФАЙЛА = ГОТОВАЯ ЗАГЛУШКА В ВИДЕОРЯДЕ (2026-10-20,
# улов `usuario-40`: 6 заглушек из 8 в первой порции правок).
# Медиатеки в облаке НЕТ и быть не может — `local_library` фетчится только на
# машине. Если такая сцена уезжает без файла, раннер её не закрывает ничем:
# получается серый кадр, который видно уже на готовом дашборде, то есть целый
# круг правок на ровном месте. Ошибка не в вкладке, а в порядке действий:
# локальный фетч библиотеки ДОЛЖЕН пройти до отправки.
# Для `--fetch-only` это не ошибка (библиотеку добирают после), поэтому там
# только предупреждение. Для полной сборки — ЖЁСТКИЙ СТОП до пуша: правок
# после ship.sh не бывает.
if [ -n "$scenes_src" ] && [ -d "$dest/images" ]; then
  _lib_missing="$(python3 - "$scenes_src" "$dest/images" <<'PYLIB'
import glob, json, os, sys
scenes, images = sys.argv[1], sys.argv[2]
try:
    data = json.load(open(scenes, encoding="utf-8"))
except Exception:
    sys.exit(0)
miss = []
# `direct_url` СЮДА ЖЕ (02.11, улов `usuario-0d`). Адрес вложения телеграма
# живёт НЕДОЛГО: разбор поста в 12:20, облачный фетч в 12:35 — и две сцены
# из четырёх вернулись ЗАГЛУШКАМИ, токен успел умереть за ~40 минут (мы
# думали, час-полтора). Для раннера это то же самое, что медиатека: закрыть
# сцену ему нечем, промах `direct_url` поиском НЕ подменяется. Значит файл
# обязан лежать локально ДО отправки — тогда облако его просто везёт.
# ПРИСУТСТВУЮЩИЙ ФАЙЛ МОЖЕТ БЫТЬ ЗАГЛУШКОЙ, А НЕ КАДРОМ (улов usuario-39,
# 07.12): `local_library` без отдельного `fetch_parallel.py` ДО основного
# фетча возвращает генерическую заглушку «нет кадра» (33 КБ, яркость 28) —
# она ЕСТЬ на диске (size > 0), прежняя проверка её пропускала как «файл
# найден», и 11 сцен уехали с одним и тем же чёрным кадром. Ловим ТЕМ ЖЕ
# измерителем яркости, что `cards_keep.py` (своего не пишем).
import importlib.util
def _brightness():
    for p in (os.path.normpath(os.path.join(os.path.dirname(
                  os.path.abspath(scenes)), "..", "cloud", "fetch_report.py")),
              os.path.expanduser(
                  "~/.claude/skills/news-video/cloud/fetch_report.py")):
        if not os.path.exists(p):
            continue
        try:
            spec = importlib.util.spec_from_file_location("_fr_ship", p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod._brightness
        except Exception:
            continue
    return lambda _f: None
_bright = _brightness()
_STUB_MAX, _DARK = 40 * 1024, 32

def _is_stub(p):
    if not p.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        return False
    try:
        if os.path.getsize(p) > _STUB_MAX:
            return False
    except OSError:
        return False
    b = _bright(p)
    return b is not None and b < _DARK

for sc in data.get("scenes", []):
    if str(sc.get("source")) not in ("local_library", "direct_url"):
        continue
    sid = sc.get("id")
    hits = [p for p in glob.glob(os.path.join(images, "scene_%03d.*" % sid))
            if os.path.getsize(p) > 0
            and not p.endswith((".json", ".text.png", ".lock"))
            and not _is_stub(p)]
    if not hits:
        miss.append("%s (%s)" % (sid, str(sc.get("source_query"))[:60]))
print("; ".join(miss))
PYLIB
)"
  if [ -n "$_lib_missing" ]; then
    echo
    echo "  СЦЕНЫ БЕЗ ФАЙЛА (медиатека / вложения досье): $_lib_missing"
    echo "  Медиатеки в облаке нет, а адрес вложения телеграма живёт ~40"
    echo "  минут — такие сцены вернутся ЗАГЛУШКАМИ."
    echo "  Добери их локально и повтори:"
    echo "    python3 ~/.claude/skills/news-video/template/fetch_parallel.py \\"
    echo "       <ролик>.scenes.json images .env 5"
    if [ "$fetch_only" = 1 ]; then
      echo "  (fetch-only: это предупреждение, отправку не держу — но до ПОЛНОЙ"
      echo "   сборки закрой их, иначе придёт круг правок на ровном месте)"
    else
      echo "  ПОЛНАЯ СБОРКА ОСТАНОВЛЕНА до пуша: правок после ship.sh не бывает."
      exit 1
    fi
  fi
fi

# ЭФФЕКТЫ НА ПЛАНЕТЕ ОБЯЗАТЕЛЬНЫ (04.11, его прямое слово: «поставь их на
# ролики, это на канал ПЛАНЕТА, только на неё пока что, и не больше 3 на
# ролик»). Забытый эффект виден только в готовом файле, а правок после
# ship.sh не бывает — поэтому полная сборка ПЛАНЕТЫ без эффектов стоит здесь.
# Обход на случай, когда подходящих сцен в ролике физически нет:
# VIDEORYAD_NO_FX=1.
if [ -n "$scenes_src" ] && [ "$fetch_only" != 1 ] && [ "${VIDEORYAD_NO_FX:-0}" != 1 ]; then
  # ОДНА ОБЩАЯ ПРОВЕРКА С `faza.sh final` (08.12.2026, НА-РАСКАТКУ.md п.258,
  # три повтора одной ошибки — эффекты ставили ПОСЛЕ утверждения дашборда).
  # Раньше счёт жил встроенным питоном только тут; `faza.sh final` зовёт
  # ТОТ ЖЕ `fx_check.py` ДО дашборда, замечанием, не отказом — здесь он же,
  # но жёстко, перед самой сдачей.
  if ! python3 "$here/../template/fx_check.py" "$scenes_src"; then
    echo
    # ЯВНАЯ СТРОКА «ОШИБКА:» (14.12.2026, улов usuario-81): раньше здесь
    # был голый `exit 1` без текста — скрипт не кричал «ОШИБКА», выглядел
    # как тихое завершение, и при просмотре вывода через `| tail`/`| wc -l`
    # пуш казался успешным, хотя сборка не отправилась.
    echo "ОШИБКА: fx_check.py отказал — эффекты канала обязательны, пуш НЕ отправлен (обход: VIDEORYAD_NO_FX=1, если подходящих сцен физически нет)."
    exit 1
  fi
fi

if [ "${VIDEORYAD_PUBLIC:-0}" = 1 ]; then
  # СНАЧАЛА СОХРАНИТЬ ТЕКСТ ЛОКАЛЬНО, ПОТОМ ВЫЧИЩАТЬ (добавлено 2026-10-16).
  # get.sh ждёт этот кэш и возвращает из него текст в папку забора, иначе
  # дашборд показывает карточки с одним поисковым запросом и без фразы
  # озвучки — «невозможно понять, про что сцена» (пользователь, 2026-10-15).
  # Половины конструкции не было: вычистка работала, сохранение — нет, и
  # текст терялся безвозвратно (поймано живьём на planeta-pravye-1710,
  # 139 сцен). Кэш локальный, в облако не уезжает.
  python3 - "$dest" "$HOME/.cache/videoryad/$name.texts.json" <<'PYKEEP'
import json, glob, os, sys
d, out = sys.argv[1], sys.argv[2]
keep = {}
for f in glob.glob(os.path.join(d, "*.scenes.json")):
    j = json.load(open(f, encoding="utf-8"))
    m = {str(s.get("id")): s["text"] for s in j.get("scenes", []) if s.get("text")}
    if m:
        keep[os.path.basename(f)] = m
if keep:
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(keep, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n = sum(len(v) for v in keep.values())
    print(f"  текст озвучки сохранён локально ({n} сцен) — get.sh вернёт его в забор")
else:
    print("  ВНИМАНИЕ: в сценах нет текста, сохранять нечего — проверь scenes.json")
PYKEEP
  python3 - "$dest" <<'PYSAN'
import json, glob, os, sys
d = sys.argv[1]
n_sc = n_srt = 0
for f in glob.glob(os.path.join(d, "*.scenes.json")):
    j = json.load(open(f, encoding="utf-8"))
    for s in j.get("scenes", []):
        if s.get("text"):
            s["text"] = ""; n_sc += 1
    json.dump(j, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for f in glob.glob(os.path.join(d, "*.srt")):
    open(f, "w", encoding="utf-8").write("1\n00:00:00,000 --> 00:00:01,000\n-\n")
    n_srt += 1
print(f"  публичный режим: текст вычищен из {n_sc} сцен, .srt заменён заглушкой ({n_srt})")
PYSAN
fi

# review-gate mode: matrix fetches, then stops before the build
if [ "$fetch_only" = 1 ]; then
  echo "fetch-only: облако наберёт кадры на матрице и остановится ДО сборки" > "$dest/.fetch-only"
fi

# ---- ЦЕЛЬ ЗАНЯТА — НЕ ОТПРАВЛЯЕМ (2026-10-23) ----------------------------
# Группа `concurrency: videoryad-cloud` одна на репозиторий, и GitHub держит в
# ней только ОДИН ожидающий прогон: новый pending ВЫТЕСНЯЕТ предыдущий, отменяя
# его. Поэтому отправка на занятую цель не «встаёт в очередь», как все думали, а
# УБИВАЕТ ЧУЖУЮ РАБОТУ. Живая картина 23.10 на cptand-pub: четыре прогона подряд
# `cancelled`, три из них — задания разных вкладок, одно потеряло час. Снаружи
# это выглядит как «мою сборку кто-то отменил» и ищется в раскатке кода, хотя
# раскатка ни при чём (её коммиты не трогают `queue/**` и прогонов не рождают).
# Поэтому проверяем ДО пуша и честно отказываем: цель занята — бери свободную.
_busy_run="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 5 \
             --json status,displayTitle,createdAt \
             --jq '[.[] | select(.status!="completed")] | .[0] | select(.) |
                   "\(.createdAt[11:19]) \(.status) \(.displayTitle)"' 2>/dev/null || true)"
if [ -n "$_busy_run" ] && [ "${SHIP_FORCE_BUSY:-0}" != 1 ]; then
  {
    echo "!! ОТПРАВКА ОТМЕНЕНА: на цели уже есть незавершённый прогон —"
    echo "     $_busy_run"
    echo "   Отправить сейчас значит ОТМЕНИТЬ его: группа concurrency одна на"
    echo "   репозиторий, и новое задание вытесняет стоящее в очереди."
    echo "   Возьми свободную цель (это быстрее, чем ждать):"
    echo "     bash ~/.claude/skills/news-video/cloud/va.sh <цель> gh run list \\"
    echo "       -R <owner>/videoryad-public -L 3 --json status \\"
    echo "       -q '[.[]|select(.status!=\"completed\")]|length'"
    echo "   Если прогон выше — ТВОЙ СОБСТВЕННЫЙ хвост и терять там нечего,"
    echo "   сними его и повтори, либо повтори с SHIP_FORCE_BUSY=1."
  } >&2
  exit 3
fi

# СЛИТЬ ФЕТЧ И СБОРКУ — НЕ ОТСЫЛАТЬ ПОВТОРНО НЕТРОНУТЫЕ КАДРЫ (20.11, его
# прямое слово: «то, что я не правил, вообще не трогать и не отсылать
# обратно, а то, что исправил — его отослать»). Сверяем ПО ОТПЕЧАТКУ
# (md5), а не по имени/времени — отпечаток не даёт подменить файл
# устаревшей копией. Манифест `.fetch_md5.json` кладёт `get.sh
# --wait-fetch` в момент забора; живёт он в РАБОЧЕЙ папке ролика ($src),
# фаза `fetch` переносит его туда вместе с кадрами.
# Обход на один прогон (сомнения в свежести): VIDEORYAD_NO_REUSE_FETCH=1.
# АВТО-ОТКАЗ, ЕСЛИ ВОССТАНАВЛИВАТЬ НЕОТКУДА (21.11, улов `usuario-a1`):
# слияние ждёт, что облако возьмёт нетронутые файлы из ПРЕЖНЕГО релиза
# этого же имени — а `get.sh` удаляет релиз сразу после скачивания
# (комментарий выше, 03.11). Если релиза сейчас нет, восстанавливать
# нечего — слияние молча даст "release not found" на пустом месте; это та
# же проверка, что раньше требовала руками ставить VIDEORYAD_NO_REUSE_FETCH=1.
_no_reuse="${VIDEORYAD_NO_REUSE_FETCH:-0}"
if [ "$_no_reuse" != 1 ] && [ -f "$src/.fetch_md5.json" ] \
   && ! gh release view "$name" -R "$repo" >/dev/null 2>&1; then
    echo "[ОК]    релиз «$name» сейчас не существует — восстанавливать нетронутые файлы неоткуда, слияние пропускаю (как VIDEORYAD_NO_REUSE_FETCH=1 само)"
    _no_reuse=1
fi
if [ "$fetch_only" != 1 ] && [ -f "$src/.fetch_md5.json" ] \
   && [ "$_no_reuse" != 1 ]; then
  python3 - "$src" "$dest" <<'PYREUSE'
import hashlib, json, os, sys
src, dest = sys.argv[1], sys.argv[2]
try:
    manifest = json.load(open(os.path.join(src, ".fetch_md5.json"), encoding="utf-8"))
except (OSError, ValueError):
    manifest = {}
reuse = {}
for rel, want in manifest.items():
    dst_path = os.path.join(dest, rel)
    if not os.path.isfile(dst_path):
        continue   # уже не скопирован — нечего и прунить
    try:
        cur = hashlib.md5(open(dst_path, "rb").read()).hexdigest()
    except OSError:
        continue
    if cur != want:
        continue   # изменился (или это не тот файл) — едет как обычно
    os.remove(dst_path)
    reuse[rel] = want
if reuse:
    out = os.path.join(dest, ".reuse_from_fetch.json")
    json.dump({"files": reuse}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"  слияние фетча и сборки: {len(reuse)} нетронутых кадров НЕ еду"
          f"т повторно (возьмёт облако из своего прежнего релиза этого же"
          f" имени, по отпечатку)")
else:
    print("  слияние фетча и сборки: отпечатки есть, но все файлы либо новые,"
          " либо изменились — отправляю как обычно")
PYREUSE
fi

# ГОНКА ДВУХ ПРОГОНОВ ПОД ОДНИМ ИМЕНЕМ ОЧЕРЕДИ — ЖЁСТКИЙ СТОП, А НЕ
# ПРЕДУПРЕЖДЕНИЕ (2026-12-14, живой случай ds-yaponiya-militarizaciya-
# raznoe-1512: первый --fetch-only упал на всех шардах из-за бага стейджинга,
# вкладка, не дождавшись, пока GitHub-сторона того прогона до конца
# разберётся с релизом этого же имени, тут же отправила фетч второй раз.
# Раньше здесь был только текстовый совет «не отправляй второй раз вслепую»
# (04.11) — он не остановил ничего, потому что решение «ждать или нет»
# оставалось на вкладке. Итог живого случая: сцена с поисковым источником
# получила кадр из промежутка гонки — не из того прогона, который вкладка
# считала своим. Теперь это проверяется и ОТБИВАЕТСЯ кодом, до пуша.
_race_rows="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 15 \
             --json databaseId,status,displayTitle,createdAt 2>/dev/null || true)"
if [ -n "$_race_rows" ]; then
  _race_hit="$(_RACE_ROWS_JSON="$_race_rows" python3 - "$name" "$fetch_only" <<'PYRACE'
import json, os, sys
name, fetch_only = sys.argv[1], sys.argv[2]
rows = json.loads(os.environ["_RACE_ROWS_JSON"])
active = {"queued", "in_progress", "requested", "waiting", "pending"}
prefix = f"queue: {name}"
for r in rows:
    title = r.get("displayTitle", "")
    if title != prefix and not title.startswith(prefix + " ") and not title.startswith(prefix + "("):
        continue
    if r.get("status") in active:
        print(f"{r.get('databaseId')}\t{r.get('status')}\t{title}")
        break
PYRACE
)"
  if [ -n "$_race_hit" ]; then
    IFS=$'\t' read -r _race_id _race_st _race_title <<< "$_race_hit"
    echo >&2
    echo "ОТКАЗ: ДЛЯ ОЧЕРЕДИ «$name» УЖЕ ЕСТЬ ЖИВОЙ ПРОГОН — id $_race_id," >&2
    echo "  статус $_race_st, «$_race_title». Новый пуш под тем же именем" >&2
    echo "  столкнётся с ним за один и тот же релиз — гонка может подменить" >&2
    echo "  кадр не тем, что реально фетчил твой запрос (живой случай 14.12:" >&2
    echo "  так подменилась сцена поиска после двух подряд fetch-only)." >&2
    echo "  Подожди, пока он завершится (cleanup тоже), и повтори:" >&2
    echo "    bash cloud/va.sh <цель> gh run watch $_race_id -R $repo" >&2
    echo "  Он правда мёртв, а не просто завис — тогда снять отменой ПО ID:" >&2
    echo "    bash cloud/va.sh <цель> gh run cancel $_race_id -R $repo" >&2
    exit 1
  fi
fi

git add -A "$dest"
if [ "$fetch_only" = 1 ]; then _fo=" (fetch-only)"; else _fo=""; fi
# При отправке субтитров входом запуска коммит очереди помечаем `[skip ci]`:
# иначе пуш поднимет прогон САМ, без полезной нагрузки, и ролик соберётся
# без субтитров (а правок после ship.sh не бывает). Прогон в этом случае
# поднимает блок отправки ниже — ОДИН, и сразу с субтитрами.
if [ "$_caps_dispatch" = 1 ]; then
  git commit -q --allow-empty -m "queue: $name$_fo [skip ci]"
else
  git commit -q --allow-empty -m "queue: $name$_fo"
fi

# ПУШ С ПОВТОРОМ И ЧЕСТНЫМ КОДОМ ВОЗВРАТА (2026-10-17, живой конфликт):
# диспетчер катил `sync_assembler.sh` в тот же репозиторий, и пуш очереди
# отбился — `! [remote rejected] main -> main (cannot lock ref …)`. Беда не в
# самом отказе (правки лежат в РАЗНЫХ путях: assembler/ против queue/, rebase
# их мирит молча), а в том, что у ship.sh нет `set -e`: скрипт спокойно
# допечатывал «бан-лист отправлен», «текст озвучки сохранён» и блок
# видео-лида и выходил с кодом 0. Вкладка решила, что ролик уехал, и ждала
# прогон, которого не было — пять минут заливки 121 кадра впустую.
# ПЕРЕПРОВЕРКА ПРЯМО ПЕРЕД ПУШЕМ (2026-10-23, замечание `usuario-fa`).
# Проверка в начале ship.sh ловит занятость на момент СТАРТА, а отправка ролика
# идёт минутами: за это время соседняя вкладка успевает запушить своё, и наш
# пуш вытеснит её ожидающий прогон — ровно та потеря, от которой предохранитель
# и ставился. Живой случай: обе вкладки увидели «ноль незавершённых», отправили
# почти одновременно, получили гонку `cannot lock ref`, и одна встала в очередь
# за другой. Поэтому спрашиваем ещё раз, когда всё готово и остался только пуш.
if [ "${SHIP_FORCE_BUSY:-0}" != 1 ]; then
  _busy_now="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 5 \
               --json status,displayTitle,createdAt \
               --jq '[.[] | select(.status!="completed")] | .[0] | select(.) |
                     "\(.createdAt[11:19]) \(.status) \(.displayTitle)"' 2>/dev/null || true)"
  if [ -n "$_busy_now" ]; then
    {
      echo "!! ПУШ ОТМЕНЁН: пока шла отправка, цель заняли —"
      echo "     $_busy_now"
      echo "   Пуш сейчас ВЫТЕСНИЛ БЫ этот прогон (в группе concurrency живёт"
      echo "   только один ожидающий). Очередь в репозитории не тронута:"
      echo "   возьми свободную цель и повтори ship.sh, либо дождись и повтори"
      echo "   здесь, либо SHIP_FORCE_BUSY=1, если тот прогон твой собственный."
    } >&2
    exit 3
  fi
fi

# КЛОН МОГ ОСТАТЬСЯ СЛОМАННЫМ ОТ ПРОШЛОГО РОЛИКА (06.11, улов `usuario-b9`
# и раньше `usuario-84`). Два живых случая за смену: незавершённый rebase
# (`.git/rebase-merge` — «there is already a rebase-merge directory», три
# попытки подряд в пустоту) и detached HEAD («You are not currently on a
# branch»). Сам по себе каталог rebase не исчезает, и цель выглядит занятой
# соседом, хотя сломана у НАС. Чиним ДО пуша, одной проверкой.
if [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; then
  echo "   клон был в незавершённом rebase — отменяю и равняюсь по origin" >&2
  git rebase --abort >/dev/null 2>&1 || true
  git am --abort >/dev/null 2>&1 || true
  git fetch origin main --quiet || true
  git reset --hard origin/main --quiet || true
fi
if ! git symbolic-ref -q HEAD >/dev/null; then
  echo "   клон был в detached HEAD — возвращаю на main" >&2
  git fetch origin main --quiet || true
  git checkout -B main origin/main --quiet || true
fi

# ЗАМОРОЗКУ СТАВИМ НА ПЕРВОЙ ПОЛНОЙ СБОРКЕ (10.11). Полная сборка идёт
# только после его «собирай» — это и есть момент утверждения состава.
# Его вопрос 18.11 («не мог ли кадр просочиться без моей проверки») —
# `postavit` теперь сверяет mtime кадров с последним реальным открытием
# дашборда (`.posledniy_prosmotr`) и ОТКАЗЫВАЕТ, если что-то легло в
# проект ПОСЛЕ того, как он в последний раз смотрел страницу. Раньше
# вывод и отказ глушились `>/dev/null 2>&1 || true` — отказ был невидим.
if [ "$fetch_only" != 1 ]; then
  if ! python3 "$here/../template/zamorozka.py" postavit "$src"; then
    echo "!! СБОРКА ОСТАНОВЛЕНА: кадры изменились после последнего показа дашборда." >&2
    echo "   Перезагрузи дашборд, получи его утверждение заново." >&2
    echo "   Обход только его словом: VIDEORYAD_POSTAVIT_BEZ_PROVERKI=1" >&2
    exit 1
  fi
fi
# ОТПРАВКА БОЛЬШОЙ ОЧЕРЕДИ НЕ ДОЛЖНА ВАЛИТЬСЯ ПО 408 (10.11). Живой случай:
# очередь 154 МБ при канале ~170 КБ/с, `git push` отбивался
# «RPC failed; HTTP 408 … send-pack: unexpected disconnect», ролик стоял час, а
# сообщение выше врало про чужой пуш. Настройки ставим В КЛОН, а не в команду:
# тогда их подхватывает и повтор внутри скрипта, и любой ручной пуш вкладки.
git config http.postBuffer 524288000 2>/dev/null || true
git config core.compression 0        2>/dev/null || true
git config http.version HTTP/1.1     2>/dev/null || true
git config http.lowSpeedLimit 1000   2>/dev/null || true
git config http.lowSpeedTime 300     2>/dev/null || true
_push_ok=0
for _try in 1 2 3; do
  if git push --quiet 2>/tmp/.ship_push_err; then _push_ok=1; break; fi
  # РАЗНЫЕ ПРИЧИНЫ — РАЗНЫЕ СЛОВА: обрыв большой отправки это не гонка, и
  # проверять занятость цели в этом случае незачем.
  if grep -qE "HTTP 408|RPC failed|unexpected disconnect|Operation timed out" \
       /tmp/.ship_push_err 2>/dev/null; then
    echo "   отправка оборвалась на полпути (большая очередь, медленный канал) — повторяю, попытка $_try" >&2
    sed -n '1,3p' /tmp/.ship_push_err >&2
    sleep 5
    continue
  fi
  echo "   пуш отбит (в тот же репозиторий писал кто-то ещё) — подтягиваю и повторяю, попытка $_try" >&2
  sed -n '1,3p' /tmp/.ship_push_err >&2
  # ПОСЛЕ ГОНКИ ПРОВЕРЯЕМ СНОВА: отказ пуша чаще всего и значит, что кто-то
  # только что занял цель своим заданием.
  if [ "${SHIP_FORCE_BUSY:-0}" != 1 ]; then
    _b2="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 3 \
           --json status --jq '[.[] | select(.status!="completed")] | length' 2>/dev/null || echo 0)"
    if [ "${_b2:-0}" != "0" ]; then
      echo "!! ОСТАНОВ: гонка пуша была не случайной — цель занята чужим прогоном." >&2
      echo "   Повторять не буду, иначе вытесню его. Возьми свободную цель." >&2
      exit 3
    fi
  fi
  git pull --rebase --quiet || true
  # REBASE МОГ ЗАСТРЯТЬ ПРЯМО ЗДЕСЬ, НЕ ТОЛЬКО В ПРОШЛОМ ЗАПУСКЕ (23.11,
  # НА-РАСКАТКУ п.159, andiv-pub, usuario-80 — конфликт на
  # `queue/.banned_md5.json` при конкурентном пуше воркера workflow).
  # Проверка на незавершённый rebase стоит ТОЛЬКО перед первым пушем
  # (строка выше, до цикла) — если rebase застрял ВНУТРИ этого же цикла,
  # все оставшиеся попытки `git push` идут в сломанное дерево и честно
  # отбиваются, а `_push_ok` остаётся 0 без внятной причины. Тот же
  # рецепт здесь же, сразу после провалившегося pull --rebase.
  if [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; then
    # ТОЛЬКО --abort, БЕЗ reset --hard (в отличие от проверки ДО коммита
    # выше) — здесь, внутри цикла push, локальный коммит с этой очередью
    # УЖЕ СДЕЛАН (git add/commit отработали раньше по скрипту). `reset
    # --hard origin/main` снёс бы именно его — abort просто возвращает на
    # состояние ДО начала rebase, коммит остаётся на месте, следующая
    # попытка пушит и пробует rebase заново.
    echo "   git pull --rebase застрял на конфликте — отменяю (коммит этой очереди не трогаю), попытка $_try" >&2
    git rebase --abort >/dev/null 2>&1 || true
  fi
  sleep 2
done
# ПОСЛЕДНИЙ РУБЕЖ: ПЕРЕКЛОН + ПАТЧ, ТОЛЬКО ЕСЛИ ЛОЖИТСЯ ЧИСТО (27.11.2026,
# улов usuario-c1 / andiv-pub — 3 попытки отбиты, локальный клон разошёлся
# с origin на несколько чужих "queue:"-коммитов, живого конфликта по
# содержимому не было, починка руками — снести клон и переклонировать.
# Автоматизируем РОВНО этот безопасный случай, не больше: наш неотправленный
# коммит (он тут всегда ровно один — "queue:"/"built:", делается раньше по
# скрипту) превращаем в патч, сносим клон, клонируем заново, пробуем
# применить патч НА ЧИСТО. Патч не лёг без конфликта — значит, спор за
# СОДЕРЖИМОЕ файла, не за бухгалтерию гита, и угадывать, чья правка главнее,
# нельзя: откатываемся на прежнее поведение (честный отказ, зовёт человека).
if [ "$_push_ok" != 1 ]; then
  echo "   3 попытки отбиты — пробую переклонировать и применить наш коммит патчем" >&2
  _patch="/tmp/.ship_recover_$$.patch"
  _dir="$(pwd)"
  if git format-patch -1 HEAD --stdout > "$_patch" 2>/dev/null \
     && cd .. \
     && rm -rf "$_dir" \
     && git clone --quiet "$CLOUD_REPO_URL" "$(basename "$_dir")" \
     && cd "$(basename "$_dir")" \
     && git config http.postBuffer 524288000 2>/dev/null \
     && git am --quiet < "$_patch" >/dev/null 2>&1 \
     && git push --quiet 2>/tmp/.ship_push_err; then
    _push_ok=1
    rm -f "$_patch"
    echo "   починка сработала — переклонировал и отправил тем же коммитом" >&2
  else
    git am --abort >/dev/null 2>&1 || true
    echo "   патч не лёг чисто — это спор за содержимое файла, не гита, чинить руками" >&2
    rm -f "$_patch"
  fi
fi
if [ "$_push_ok" != 1 ]; then
  echo >&2
  echo "!! ОТПРАВКА НЕ СОСТОЯЛАСЬ: пуш в $CLOUD_REPO_URL отбит три раза." >&2
  echo "   Прогона в облаке НЕ БУДЕТ. Повтори ship.sh через минуту." >&2
  exit 1
fi

repo="${CLOUD_REPO_URL##*github.com[:/]}"; repo="${repo%.git}"

# ── СУБТИТРЫ УХОДЯТ ВХОДОМ ЗАПУСКА, ОЧЕРЕДЬ УЖЕ В РЕПОЗИТОРИИ ──────────────
# (09.11; включается только `VIDEORYAD_CAPS_DISPATCH=1`.) Коммит очереди
# помечен `[skip ci]`, поэтому прогон тут ровно один — этот.
# Замер наших файлов: сырой 28-45 КБ → gzip+base64 10,6-16,6 КБ при пределе
# входов `workflow_dispatch` 65 535 символов. Если вдруг не уложились —
# НЕ отправляем молча: лучше честно встать, чем собрать ролик без субтитров.
if [ "$_caps_dispatch" = 1 ]; then
  _caps_pl="$(gzip -9 -c "$src/captions.ass" | base64 -w0)"
  _caps_len=${#_caps_pl}
  echo "субтитры едут входом запуска: $_caps_len символов из 65535 (файл $(stat -c%s "$src/captions.ass") байт)"
  if [ "$_caps_len" -ge 60000 ]; then
    echo >&2
    echo "!! СУБТИТРЫ НЕ ВЛЕЗАЮТ ВО ВХОД ЗАПУСКА ($_caps_len из 65535)." >&2
    echo "   Прогон НЕ поднимаю: он собрал бы ролик без субтитров." >&2
    echo "   Собери этот ролик старым путём: VIDEORYAD_CAPS_DISPATCH=0 ship.sh …" >&2
    exit 1
  fi
  if gh workflow run videoryad-cloud.yml -R "$repo" \
       -f caps="$_caps_pl" -f caps_for="$name" >/dev/null 2>&1; then
    echo "  прогон поднят с субтитрами на борту (в репозиторий они не попали)"
    _caps_dispatched=1
  else
    echo >&2
    echo '!! ПРОГОН НЕ ПОДНЯЛСЯ, а очередь уже в репозитории с [skip ci].' >&2
    echo "   Субтитров в облаке нет. Подними вручную ИЛИ пересобери старым путём:" >&2
    echo "     VIDEORYAD_CAPS_DISPATCH=0 bash ship.sh <проект> $name" >&2
    exit 1
  fi
fi

# ОТМЕТКА ОТПРАВКИ — ПО ЦЕЛИ И ПОСЛЕ ПУША (09.11, улов `usuario-e6`, ролик
# ушёл 1 ч 13 мин при потолке 51 минута). По этой отметке `get.sh` отличает
# ТВОЙ релиз от остатка прошлого прогона того же имени. Две беды прежней
# отметки: она была ОДНА на имя ролика (а одно имя уезжает в разные трубы —
# 09.11 `5min-ukraina-forma-1011` ушёл и в `shest`, и в `pyat`, и общая цифра
# врала обеим целям), и ставилась ДО пуша, то есть до нескольких минут
# заливки кадров — всё это время чужой релиз выглядел «новее отправки».
# Теперь: отметка ставится здесь, когда пуш уже состоялся, и отдельным
# файлом на каждую цель. Заодно запоминаем sha коммита — им вкладка сверяет
# прогон (`gh run list --json headSha`), когда надо убедиться, что ждёт свой.
_mk="$HOME/.cache/videoryad"; mkdir -p "$_mk" 2>/dev/null || true
_mslug="$(printf '%s' "$repo" | tr '/' '_')"
_mnow="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf '%s' "$_mnow" > "$_mk/$name@$_mslug.shipped" 2>/dev/null || true
printf '%s' "$_mnow" > "$_mk/$name.shipped" 2>/dev/null || true
printf '%s' "$repo" > "$_mk/$name.shiptarget" 2>/dev/null || true
git rev-parse HEAD > "$_mk/$name@$_mslug.shipsha" 2>/dev/null || true
echo
echo "отправка отмечена: $_mnow, цель $repo"
echo "  по этой отметке get.sh отбивает релиз, созданный РАНЬШЕ отправки —"
echo "  то есть остаток прошлой или СНЯТОЙ сборки того же имени."
echo
if [ "$fetch_only" = 1 ]; then
  echo "queued: $name  [FETCH-ONLY — сборки не будет, только кадры]"
else
  echo "queued: $name  [FULL BUILD -> видео]"
fi
# ПРОГОН ПОЯВИЛСЯ ИЛИ НЕТ — ГОВОРИМ ВСЛУХ (04.11, улов `usuario-af`).
# После пуша вкладка видела «queued: …» и считала, что сборка пошла, а
# прогона не было: он мог встать в очередь за ещё живым предыдущим
# (`concurrency` по репозиторию) или не подняться вовсе. Отличить это от
# успеха по выводу было нельзя. Ждём до 40 секунд и печатаем, что реально
# видно на стороне GitHub, вместе с id — по нему потом смотреть статус.
# ПРОГОН ДОЛЖЕН БЫТЬ НОВЕЕ НАШЕЙ ОТПРАВКИ (05.11, улов `usuario-c5`).
# `--fetch-only` через полминуты после `--cancel-mine` НЕ поднимал прогон, а
# `ship.sh` показывал ОТМЕНЯЕМЫЙ прогон как свой: строка «прогон поднят» шла
# по статусу последней строки списка, без оглядки на время. Дальше отменяемый
# прогон успевал опубликовать релиз с ПОЛНЫМ комплектом ассетов — и снаружи
# всё выглядело готовым, хотя ни правок, ни врезки в нём не было. Поэтому
# сверяем время создания прогона с отметкой отправки: старше — не наш.
_ship_t="$(cat "$HOME/.cache/videoryad/$name.shipped" 2>/dev/null || true)"
_rid=""; _rst=""; _rct=""
for _i in 1 2 3 4 5 6 7 8 9 10; do
  _row="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 1 \
          --json databaseId,status,createdAt \
          --jq '.[0] | "\(.databaseId) \(.status) \(.createdAt)"' 2>/dev/null || true)"
  _rid="${_row%% *}"; _rct="${_row##* }"; _rst="$(printf '%s' "$_row" | cut -d' ' -f2)"
  _fresh=1
  if [ -n "$_ship_t" ] && [ -n "$_rct" ] && [[ "$_rct" < "$_ship_t" ]]; then
    _fresh=0
  fi
  case "$_rst" in queued|in_progress|requested|waiting|pending)
    if [ "$_fresh" = 1 ]; then
      echo "прогон поднят: id $_rid, статус $_rst (создан $_rct)"; break
    fi
    echo "  последний прогон ($_rid, $_rct) СТАРШЕ твоей отправки — жду свой" ;;
  esac
  sleep 5
done
if [ "${_fresh:-1}" = 0 ]; then _rst="старый"; fi
case "$_rst" in
  queued|in_progress|requested|waiting|pending) ;;
  *)
    echo
    echo "!! ПРОГОНА ПОКА НЕ ВИДНО (последний: id ${_rid:-нет}, статус ${_rst:-нет})." >&2
    echo "   Это НЕ значит, что отправка прошла: проверь" >&2
    echo "     bash cloud/va.sh <цель> gh run list -R $repo --workflow videoryad-cloud.yml -L 3" >&2
    echo "   Частая причина — предыдущий прогон той же цели ещё жив, и новый" >&2
    echo "   стоит в очереди по concurrency. Не отправляй второй раз вслепую." >&2
    ;;
esac
# ЗАМЕР ПО ФАЗАМ СНИМАЕТСЯ САМ (2026-10-21). Инструмент, о котором надо
# помнить, забывают: первая же вкладка без инструктажа собрала ролик без
# единой отметки, и сравнить его стало не с чем. Отметку ставит конвейер.
# Пишем в ОСНОВНУЮ папку ролика (не в `-cloud`): get.sh чистит забор.
_ph_dir="${src%-cloud}"; [ -d "$_ph_dir" ] || _ph_dir="$src"
# ИМЯ ОЧЕРЕДИ ≠ ИМЯ ПАПКИ (2026-10-21, поймано на planeta-isterika-2210:
# очередь звалась `isterika-2210`, папка — `planeta-isterika-2210`, и get.sh
# не нашёл основную папку, положив отметку в забор, который сам же чистит).
# Поэтому ship.sh запоминает папку замера под именем очереди, а get.sh её читает.
mkdir -p ~/.cache/videoryad 2>/dev/null || true
printf '%s' "$_ph_dir" > ~/.cache/videoryad/"$name".phasedir 2>/dev/null || true
if [ "$fetch_only" = 1 ]; then
  python3 "$here/../template/phase.py" "$_ph_dir" --auto фетч_ушёл 2>/dev/null || true
else
  python3 "$here/../template/phase.py" "$_ph_dir" --auto утверждён 2>/dev/null || true
  python3 "$here/../template/phase.py" "$_ph_dir" --auto сборка_ушла 2>/dev/null || true
  # РЕЕСТР ЗАНЯТЫХ ТЕМ: СДАЧУ ОТМЕЧАЕТ КОНВЕЙЕР, А НЕ ПАМЯТЬ ВКЛАДКИ (09.11).
  # Руками эту отметку забудут ровно так же, как забывали оповещение, и тогда
  # тема навсегда останется «в работе» — реестр начнёт отбивать живую работу
  # вместо того, чтобы её разводить. Ставится ТОЛЬКО на полной сборке:
  # `--fetch-only` — это круг правок, а не сдача, и после него тема
  # законно остаётся занятой.
  # Канал/тему/день берём из `.source_dir` папки ролика (путей к его папке на
  # D: `ship.sh` не знает), исполнителя — из `VIDEORYAD_WHO`, как везде.
  # ПАДЕНИЕ ОТМЕТКИ НЕ ЛОМАЕТ ОТПРАВКУ: под `set -e` всё закрыто `|| true`,
  # сборка уже ушла в облако и держать её из-за журнала нельзя.
  if [ -f "$_ph_dir/.source_dir" ]; then
    # С 11.11 `zanyato --sdat` ТРЕБУЕТ готовый mp4 в папке темы (раньше
    # отметка «сдано» ставилась без файла, и координатор получал ложную
    # картину дня). На этом шаге файла ещё нет — он только уехал в облако,
    # поэтому отказ здесь ОЖИДАЕМ и ничего не значит: тему закроет
    # `faza.sh sdacha` после доставки и сверки хэша.
    _zan_out="$(python3 "$here/../template/zanyato.py" --sdat --iz-proekta "$_ph_dir" 2>&1)" \
      && _zan_rc=0 || _zan_rc=$?
    printf '%s\n' "$_zan_out" | sed 's/^/  реестр тем: /'
    if [ "${_zan_rc:-0}" != 0 ]; then
      echo "  реестр тем: отказ ОЖИДАЕМ — на этом шаге ролик только уехал в облако,"
      echo "    готового mp4 на D: ещё нет. Тему закроет faza.sh sdacha после доставки."
    fi
  else
    echo "  реестр тем: в $_ph_dir нет .source_dir — тема не отмечена сданной," >&2
    echo "    сними занятость сама: template/zanyato.py --sdat --iz-puti \"<его папка>\"" >&2
  fi
fi
if [ -n "$_lead_warn" ]; then
  echo ""
  echo "  ╔══════════════════════════════════════════════════════════════╗"
  echo "  ║  ВИДЕО-ЛИД НЕ ВЫПОЛНЕН — ролик уехал почти без движения.     ║"
  echo "  ║  Подробности выше, строки [видео-лид].                       ║"
  echo "  ║  Это не блокер, но пользователь это ЗАМЕТИТ и скажет.        ║"
  echo "  ╚══════════════════════════════════════════════════════════════╝"
fi
echo "watch:   gh run list -R $repo --workflow videoryad-cloud.yml"
echo "collect: $here/get.sh $name"
echo
echo "ГОТОВНОСТЬ ПОЛНОЙ СБОРКИ = ПОЯВЛЕНИЕ *.mp4 В АССЕТАХ РЕЛИЗА."
echo "  НЕ статус прогона: cleanup стоит в очереди за чужими прогонами, и"
echo "  статус держится in_progress ЧАСАМИ при готовом файле (22.10: релиз в"
echo "  14:08, статус до 15:12 — час простоя на готовом ролике)."
echo "  И НЕ сам релиз: после --fetch-only релиз с этим именем УЖЕ ЕСТЬ, в нём"
echo "  project.tgz и QA-отчёт, видео нет. Монитор на 'gh release list | grep'"
echo "  рапортует «готово» при двенадцати работающих джобах (22.10, полчаса)."
# ПОСЛЕ `--fetch-only` ПОДСКАЗКА БЫЛА ВРЕДНОЙ (04.11, улов `usuario-02`,
# 8 минут простоя): `--wait` ждёт ПОЯВЛЕНИЯ mp4, а при fetch-only видео нет
# по определению — релиз с кадрами лежал готовый через минуту, а процесс
# висел. Подсказываем ключ по режиму.
if [ "$fetch_only" = 1 ]; then
  echo "  ЭТО FETCH-ONLY: видео НЕ БУДЕТ, ждать mp4 нельзя. Забирай так:"
  echo "    $here/get.sh $name            # уже готово — заберёт сразу"
  echo "    $here/get.sh $name --wait-fetch   # если прогон ещё идёт"
else
  echo "  Жди так — вернётся ровно когда появится видео:"
  echo "    $here/get.sh $name --wait"
fi
echo "  Проверить вручную:"
echo "    gh release view $name -R $repo --json assets \\"
echo "      --jq '[.assets[]|select(.name|endswith(\".mp4\"))]|length'"

# ПРОГОН ИЩЕМ ПО SHA, А НЕ ПО ЗАГОЛОВКУ (2026-10-17, живой случай).
# Заголовок прогона берётся из сообщения ГОЛОВНОГО коммита пуша. Если в тот
# же момент в репозиторий писал кто-то ещё (диспетчер катит assembler), то
# очередь уезжает внутри ЕГО коммита, и прогон называется «sync assembler …»
# — вкладка искала «queue: tri-bukvy-1810», не находила и двадцать минут
# считала, что сборки нет, пока она шла. Поэтому ship.sh сам находит прогон
# и печатает его номер: это единственный надёжный признак отправки.
_sha="$(git rev-parse HEAD 2>/dev/null || echo '')"
echo
# ИСКАТЬ ПО SHA БОЛЬШЕ НЕЛЬЗЯ (2026-10-23, разбор `usuario-a7`). Прогон берёт
# задание НЕ по своему коммиту, а по тому, что лежит в `queue/` на момент
# старта. Когда две вкладки пушат с интервалом в минуту, в очереди лежат ОБА
# задания — и связь рвётся в обе стороны: прогон с ТВОИМ sha собирает ЧУЖОЙ
# ролик, а твой ролик собирает прогон с ЧУЖИМ sha. Живой случай: 39971806405
# нёс sha одной вкладки и собирал ролик другой. Совет «ищи по своему sha»
# после этого не просто бесполезен — он ведёт к отмене ЧУЖОЙ работы.
echo "твой коммит: ${_sha:0:8}  (имена и sha прогонов НЕНАДЁЖНЫ, см. ниже)"
echo "ЖДИ РЕЛИЗ ПО ИМЕНИ, А НЕ ПРОГОН: единственный верный признак готовности —"
echo "появление mp4 в релизе «$name». Имена прогонов и их sha могут принадлежать"
echo "чужому ролику, если на цели уже лежала чужая очередь:"
if [ "$fetch_only" = 1 ]; then
  echo "    bash $here/get.sh $name --wait-fetch   (fetch-only: mp4 не будет)"
else
  echo "    bash $here/get.sh $name --wait"
fi
echo "НИЧЕГО НЕ ОТМЕНЯЙ ПО SHA — по нему можно снять чужую сборку."
if command -v gh >/dev/null 2>&1 && [ -n "$_sha" ]; then
  printf "ищу прогон"
  _run=""
  for _i in $(seq 1 12); do
    _run="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 10 \
            --json databaseId,headSha,status,displayTitle \
            --jq ".[] | select(.headSha==\"$_sha\") | \"\(.databaseId) \(.status) \(.displayTitle)\"" \
            2>/dev/null | head -1)"
    [ -n "$_run" ] && break
    printf "."; sleep 5
  done
  echo
  if [ -n "$_run" ]; then
    echo "ПРОГОН ЕСТЬ: $_run"
    echo "  твой sha: $_sha — ИЩИ И ОТМЕНЯЙ ТОЛЬКО ПО НЕМУ ИЛИ ПО id ВЫШЕ."
    # ЗАГОЛОВОК ПРОГОНА БЫВАЕТ ЧУЖИМ (2026-10-22, разбор отмен на olga-pub).
    # GitHub берёт displayTitle из ВЕРХНЕГО коммита пуша, а при одновременной
    # работе двух вкладок твой коммит уезжает поверх чужого — и прогон с ТВОИМ
    # sha показывается под ЧУЖИМ именем очереди. В тот день это стоило часа
    # разбирательств: вкладка отменила прогон, подписанный чужим именем,
    # будучи уверенной, что гасит своё, и обе вкладки искали несуществующий
    # баг «кто-то отменяет чужие прогоны».
    case "$_run" in
      *"queue: $name"*) ;;
      *) echo "  ВНИМАНИЕ: заголовок прогона НЕ твой ('queue: $name' в нём нет)."
         echo "  Это нормально: твой коммит уехал поверх чужого, прогон всё"
         echo "  равно ТВОЙ — он найден по твоему sha. Не отменяй его как чужой"
         echo "  и не отменяй чужой, решив, что он твой: сверяй sha/id." ;;
    esac
  else
    echo "прогона с твоим sha за минуту не появилось."
    echo "  Это НЕ обязательно провал: если в тот же момент пушил кто-то ещё,"
    echo "  твоя очередь уехала внутри его коммита. Проверь так:"
    echo "    gh run list -R $repo --workflow videoryad-cloud.yml -L 3"
    echo "    gh run view <самый свежий id> --json jobs --jq '[.jobs[].name]'"
    echo "  Джобы clips/overlays с fetch: skipped = это твоя полная сборка."
    # GITHUB МОЖЕТ ПРОГЛОТИТЬ САМО СОБЫТИЕ ПУША (2026-10-20, улов `usuario-40`).
    # Живой случай: коммит `1f8ff97a` лёг в main публичного репозитория
    # cptand-bot, файлы под `queue/**`, триггер `push: paths: ["queue/**"]` на
    # месте, Actions включены, BUSY нет — и прогона НЕ создалось вовсе. Проверка
    # показала, что у этого репозитория в тот день в публичном потоке событий
    # GitHub НЕТ НИ ОДНОГО пуша, хотя коммиты на месте: событие потерял сам
    # GitHub. На соседней цели (`rezerv`) точно такой же пуш поднял прогон за
    # 10 секунд, то есть это не наш код и не конфигурация.
    # Коварство в том, что вкладка молча ждёт сборку, которой нет: ошибки не
    # печатается, очередь в репозитории лежит, статус пустой. Поэтому ship.sh
    # сам поднимает прогон вручную — но ТОЛЬКО если за время пуша не появилось
    # НИ ОДНОГО нового прогона (иначе это тот самый случай «моя очередь уехала
    # в чужом коммите», и второй прогон был бы дублем).
    # `force` НЕ передаём: семантика BUSY должна сохраниться — при живом BUSY
    # прогон так же отложится, как отложился бы пуш.
    _pushed_at="$(git log -1 --format=%cI 2>/dev/null || echo '')"
    _latest_at="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 1                   --json createdAt --jq '.[0].createdAt' 2>/dev/null || echo '')"
    _need_dispatch=1
    if [ -n "$_pushed_at" ] && [ -n "$_latest_at" ]; then
      _need_dispatch="$(python3 - "$_pushed_at" "$_latest_at" <<'EOF' 2>/dev/null || echo 1
import sys, datetime
def t(x):
    return datetime.datetime.fromisoformat(x.replace("Z", "+00:00"))
print(0 if t(sys.argv[2]) >= t(sys.argv[1]) else 1)
EOF
)"
    fi
    _pushed_z="$(date -u -d "$_pushed_at" +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo '')"
    # ПРОГОН УЖЕ ПОДНЯТ НАМИ, С СУБТИТРАМИ НА БОРТУ (09.11): при
    # `VIDEORYAD_CAPS_DISPATCH=1` коммит очереди помечен `[skip ci]`, то есть
    # «новых прогонов после пуша нет» — это ЗАМЫСЕЛ, а не проглоченное
    # событие. Поднять второй прогон здесь нельзя: он пойдёт БЕЗ полезной
    # нагрузки и вытеснит наш из группы concurrency.
    if [ "${_caps_dispatched:-0}" = 1 ]; then
      _need_dispatch=0
    fi
    if [ "$_need_dispatch" = 1 ]; then
      echo
      echo "  НОВЫХ ПРОГОНОВ ПОСЛЕ ТВОЕГО ПУША НЕТ ВООБЩЕ — GitHub проглотил"
      echo "  событие пуша (бывает, см. комментарий в ship.sh). Поднимаю вручную:"
      if gh workflow run videoryad-cloud.yml -R "$repo" >/dev/null 2>&1; then
        printf "  ищу поднятый прогон"
        _dr=""
        for _j in $(seq 1 12); do
          # ВАЖНО: берём только прогон, СОЗДАННЫЙ ПОСЛЕ пуша. Иначе сюда
          # попадёт чей-то старый `workflow_dispatch` (вкладка могла поднимать
          # прогон руками полчаса назад), и ship.sh отрапортует про сборку,
          # которая к этой очереди отношения не имеет.
          _dr="$(gh run list -R "$repo" --workflow videoryad-cloud.yml -L 10 \
                 --json databaseId,event,status,createdAt \
                 --jq "[.[] | select(.event==\"workflow_dispatch\" and .createdAt >= \"$_pushed_z\")] | .[0] | \"\(.databaseId) \(.status)\"" \
                 2>/dev/null)"
          case "$_dr" in ""|null*|" "*) _dr="" ;; esac
          [ -n "$_dr" ] && break
          printf "."; sleep 5
        done
        echo
        if [ -n "$_dr" ]; then
          echo "  ПРОГОН ПОДНЯТ ВРУЧНУЮ: $_dr"
          echo "  (сборка та же — очередь уже в репозитории; при живом BUSY он"
          echo "   так же отложится, force не передавался)"
        else
          echo "  команда ушла, но прогон пока не виден — проверь руками:"
          echo "    gh run list -R $repo --workflow videoryad-cloud.yml -L 3"
        fi
      else
        echo "  не удалось поднять вручную. Сделай сам:"
        echo "    gh workflow run videoryad-cloud.yml -R $repo"
      fi
    fi
  fi
fi

# СБРОС КЭША СРАЗУ ПОСЛЕ ЗАВЕРШЕНИЯ — САМ СКРИПТ, НЕ ВНЕШНИЙ ТАЙМЕР (11.12.2026,
# его прямое слово: вкладка, которая вызвала кэш (эта тяжёлая операция),
# сама его и сбрасывает, когда закончила — не процеживать по таймеру раз в N
# минут отдельным сторожем. echo 3 > drop_caches то же самое, что делает
# pamyat_storozh.sh, но сразу, без ожидания планировщика.
echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ') cache_drop_by=ship.sh" >> "$HOME/.claude/skills/news-video/base/pamyat_storozh.log" 2>/dev/null || true
wsl.exe -u root -- sh -c "echo 3 > /proc/sys/vm/drop_caches" >/dev/null 2>&1 || true
