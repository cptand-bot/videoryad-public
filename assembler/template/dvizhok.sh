#!/usr/bin/env bash
# ДВИЖОК ВИДЕОРЯДА ПО ОБРАЗЦУ — одной командой для любой модели (15.12.2026, его слово: «чтобы Sonnet запускал
# на любой теме и получал вменяемый видеоряд целиком — динамика, удержание, саунд-дизайн»).
#
#   bash template/dvizhok.sh <проект news-video> podgotovka [--golova <scenes.json первой минуты>] [--granica 60.6]
#       → заготовка dvizhok/anketa.json: модель заполняет её по ПЕРВАЯ-МИНУТА-РАЗБОР-ОБРАЗЦА.md §10 (минимум — вступление)
#   bash template/dvizhok.sh <проект> material                       → бренд-кроп по анкете, баны md5/phash, листы материала на осмотр
#   bash template/dvizhok.sh <проект> deti --vse-chisto | --bad "файл,файл"  → вердикт осмотра листов (дети/площадки, клейма, плашки)
#   bash template/dvizhok.sh <проект> proverka                       → гейт анкеты, плотности и материала — без рендера
#   bash template/dvizhok.sh <проект> proba  [сцена t сцена t …]     → гейт + пробные кадры листом (локально, по одному кадру)
#   bash template/dvizhok.sh <проект> render [otrezok|all]           → пуш кода, релиз медиа, прогон в облаке НА СВОЕЙ ТРУБЕ, ожидание,
#                                                                      забор фильма и листа проверки в <проект>-dvizhok/ — рендерить
#                                                                      можно сколько угодно раз, это НЕ сдача (см. odobreno/sdat ниже)
#   bash template/dvizhok.sh <проект> odobreno                       → ставит метку «утверждено» ТОЛЬКО в ответ на буквальное «утверждаю»
#   bash template/dvizhok.sh <проект> sdat <папка темы на D:>        → dd+md5 на D:, ОТКАЗЫВАЕТ без метки odobreno или если анкета
#                                                                      изменилась после неё — это и есть настоящая сдача вступления
# Движок живёт в клоне ТОЙ трубы, что уже закреплена за темой — ~/projects/videoryad-cloud-<труба>/dvizhok/
# (16.12.2026: раньше труба была жёстко вшита как `shest` одна на всех — шесть тем с первой минутой разом
# упёрлись бы в одну трубу вместо шести параллельных. Теперь труба берётся из VIDEORYAD_ACCOUNT, как у всего
# остального конвейера: export VIDEORYAD_ACCOUNT=<труба темы> перед вызовом dvizhok.sh).
set -u
PROJ="$(cd "${1:?проект}" && pwd)"; CMD="${2:?podgotovka|proba|render}"; shift 2
SK="$(cd "$(dirname "$0")/.." && pwd)"
ACC="${VIDEORYAD_ACCOUNT:?нужен VIDEORYAD_ACCOUNT=<труба темы> — dvizhok работает на СВОЕЙ трубе, не на общей}"
export VIDEORYAD_ACCOUNT="$ACC"
. "$SK/cloud/config.sh"
CLONE="$CLOUD_REPO_DIR"; DV="$CLONE/dvizhok"
REPO="$(echo "$CLOUD_REPO_URL" | sed -E 's#^https://github.com/([^/]+/[^/.]+)(\.git)?$#\1#')"
VA="$SK/cloud/va.sh"; NAME="$(basename "$PROJ")"; OUT="$PROJ-dvizhok"; mkdir -p "$OUT"

# ТРУБА СВЕРЯЕТСЯ С PROEKT.JSON, НЕ ПРИНИМАЕТСЯ НА СЛОВО (18.12.2026, живой
# случай usuario-58: делегировала `render` агенту mehanika без явного
# `export VIDEORYAD_ACCOUNT=<труба>` в самой команде — агент сам подставил
# ПОСТОРОННИЙ аккаунт, рендер ушёл в ЧУЖОЙ репозиторий молча (`ACC` было
# НЕПУСТЫМ, просто неверным — проверка `:?` выше такое не ловит), и отчёт
# «ошибок 0» выглядел убедительно; поймала только сверкой run id руками.
# `dvizhok/proekt.json` пишет САМА `podgotovka` для ЭТОГО проекта — если
# труба, которую ты сейчас назвал в VIDEORYAD_ACCOUNT, уже занята ЧУЖИМ
# proekt.json, это и есть точный признак подмены, без всякого gh run list.
if [ "$CMD" != "podgotovka" ] && [ -f "$DV/proekt.json" ]; then
    _CHEY="$(python3 -c "import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
print(d.get('name',''))" "$DV/proekt.json" 2>/dev/null)"
    _GOL_SVOY="${NAME%-cloud}"; _GOL_CHUZHOY="${_CHEY%-cloud}"
    if [ -n "$_CHEY" ] && [ "$_GOL_CHUZHOY" != "$_GOL_SVOY" ]; then
        echo "ОТКАЗ: труба '$ACC' сейчас числится за ДРУГИМ проектом ('$_CHEY' в $DV/proekt.json)," >&2
        echo "       а ты просишь '$NAME'. Это не твоя труба — проверь VIDEORYAD_ACCOUNT," >&2
        echo "       не полагайся на то, что агент/контекст подставит верный сам." >&2
        exit 1
    fi
fi

case "$CMD" in
  podgotovka)
    python3 "$DV/podgotovka.py" "$PROJ" "$@" || exit 1
    echo "ДАЛЬШЕ: заполни $DV/anketa.json (вступление обязательно, тело — по желанию); подними СВОЙ дашборд: python3 $SK/template/minuta_dash.py $DV --port 8830 (первый свободный от 8830, у каждой темы свой). Затем: dvizhok.sh $PROJ proba";;
  proverka)
    cd "$DV" && python3 proverka.py "$@";;
  material)
    cd "$DV" && python3 material.py prepare "$@";;
  deti)
    cd "$DV" && python3 material.py verdikt "$@";;
  proba)
    export KINO_ARCHIV="$DV/archiv"; rm -f "$OUT"/proba_*.jpg
    ( cd "$DV" && python3 material.py prepare ) || echo "!! в материале есть забаненные файлы — замени их в анкете (см. строки ОШИБКА)"
    ( cd "$DV" && python3 proverka.py ) || { echo "ГЕЙТ ЗАКРЫТ: чини anketa.json по строкам ОШИБКА выше; лист материала → dvizhok.sh $PROJ deti --vse-chisto | --bad \"файл,файл\"; потом снова proba"; exit 1; }
    PAIRS=("$@"); [ ${#PAIRS[@]} -eq 0 ] && PAIRS=(01 1.0 01 5.0 02 2.0 02 6.0 03 3.0 04 3.0 05 2.0 06 2.0)
    for ((i=0; i<${#PAIRS[@]}; i+=2)); do
      python3 "$DV/shard.py" "${PAIRS[i]}" "$OUT/proba_${PAIRS[i]}_${PAIRS[i+1]}.jpg" --frame "${PAIRS[i+1]}" 2>&1 | grep -i 'error\|Trace' | tail -2
    done
    python3 - "$OUT" <<'PY'
import sys, glob, os
from PIL import Image, ImageDraw
out = sys.argv[1]; fs = sorted(glob.glob(os.path.join(out, "proba_*.jpg")))
W, H, cols = 480, 270, 3; rows = (len(fs) + cols - 1) // cols
sh = Image.new("RGB", (cols * W, max(1, rows) * (H + 24)), (20, 20, 20)); d = ImageDraw.Draw(sh)
for i, f in enumerate(fs):
    im = Image.open(f).resize((W, H)); x = (i % cols) * W; y = (i // cols) * (H + 24)
    sh.paste(im, (x, y + 24)); d.text((x + 6, y + 4), os.path.basename(f), fill=(255, 230, 0))
sh.save(os.path.join(out, "proba_list.jpg"), quality=85); print("лист:", os.path.join(out, "proba_list.jpg"))
PY
    echo "СМОТРИ лист глазами (не субагентом): палитра одна, подписи есть, слово-удар на месте, чужих плашек нет";;
  render)
    OTR="${1:-all}"
    ( cd "$DV" && python3 proverka.py ) || { echo "ГЕЙТ ЗАКРЫТ: рендер не отправляю — чини anketa.json по строкам ОШИБКА"; exit 1; }
    # СУБТИТРЫ ВСТУПЛЕНИЯ — ТОЙ ЖЕ ПЛАШКОЙ, ЧТО И ТЕЛО (16.12.2026, его слово:
    # «субтитры должны строиться точно так же, как тело, плашка та же, чтобы
    # не отличалось»). Воркфлоу уже умеет жечь captions.ass канала (KINO_ASS),
    # если он лежит в dvizhok/media.tgz — но `podgotovka.py` копирует его ОДИН
    # раз, в момент заполнения анкеты, когда финальный captions.ass тела мог
    # ещё не существовать (обычный порядок дня: анкету заполняют раньше, чем
    # готовы субтитры). Обновляем перед КАЖДЫМ render, если у проекта есть
    # более свежий файл — точечно внутри уже собранного media.tgz, без
    # пересборки архива целиком (archiv/ тяжёлый, трогать его незачем).
    _PROJ_ASS="$PROJ/captions.ass"
    if [ -f "$_PROJ_ASS" ] && { [ ! -f "$DV/captions.ass" ] || [ "$_PROJ_ASS" -nt "$DV/captions.ass" ]; }; then
        cp -f "$_PROJ_ASS" "$DV/captions.ass"
        echo "[ОК]    субтитры вступления обновлены из $_PROJ_ASS (та же плашка, что у тела)"
        if [ -f "$DV/media.tgz" ]; then
            python3 - "$DV/media.tgz" "$DV/captions.ass" <<'PY'
import sys, tarfile, os, shutil
tgz, ass = sys.argv[1], sys.argv[2]
tmp = tgz + ".tmp"
with tarfile.open(tgz, "r:gz") as src, tarfile.open(tmp, "w:gz") as dst:
    for m in src.getmembers():
        if m.name in ("captions.ass", "./captions.ass"):
            continue
        dst.addfile(m, src.extractfile(m))
    dst.add(ass, arcname="captions.ass")
shutil.move(tmp, tgz)
print("media.tgz: captions.ass обновлён на месте")
PY
        fi
    fi
    cd "$CLONE" || exit 1
    git pull -q --rebase origin main 2>/dev/null || true
    SCENES="$(python3 -c "import json;print(json.dumps([s['id'] for s in json.load(open('$DV/timing.json'))['scenes']]))")"
    if [ "$OTR" != all ]; then
      SCENES="$(python3 -c "import json;print(json.dumps('$OTR'.split(',')))")"
    fi
    # ЖЁСТКИЙ ЗАПРЕТ: НИ ОДИН sid ЗА ГРАНИЦЕЙ ВСТУПЛЕНИЯ (17.12.2026, живой
    # случай — вкладка передала «01,...,24» вместо «01,...,04», движок
    # отрендерил всё тело своим стилем впустую, минуты облака на ветер).
    # Сверяем КАЖДЫЙ запрошенный sid с proekt.json/timing.json: если хоть
    # одна реплика внутри sid стартует НЕ РАНЬШЕ granica — отказ, без
    # исключений. Это и есть то, что раньше запрещало только «render all»
    # буквально; теперь запрещён и «render 01,...,24» по смыслу.
    python3 - "$DV" "$SCENES" <<'PY' || exit 1
import json, os, sys
dv, scenes_json = sys.argv[1], sys.argv[2]
req = json.loads(scenes_json)
proekt = json.load(open(os.path.join(dv, "proekt.json"), encoding="utf-8"))
gran = proekt["granica"]
starts = {r["id"]: r["start_sec"] for r in proekt["repliki"]}
timing = json.load(open(os.path.join(dv, "timing.json"), encoding="utf-8"))
by_sid = {s["id"]: s["repliki"] for s in timing["scenes"]}
bad = []
for sid in req:
    reps = by_sid.get(sid, [])
    if any(starts.get(r, 0) >= gran for r in reps):
        bad.append(sid)
if bad:
    ok = sorted(sid for sid, reps in by_sid.items()
                if reps and all(starts.get(r, 0) < gran for r in reps))
    sys.exit(
        "ОТКАЗ: sid %s — ЗА границей вступления (granica=%.1fс), это уже тело "
        "ролика, движком его рендерить нельзя (его слово: только вступление). "
        "Разрешённые sid для render: %s" % (", ".join(bad), gran, ", ".join(ok)))
PY
    # media.tgz и archiv/ — НЕ в git (найдено 16.12, usuario-8a): media.tgz и так уходит
    # отдельным релиз-ассетом (gh release upload ниже), а archiv/ — тяжёлый фетч-кэш
    # (десятки-сотни МБ видео). `git add -A dvizhok` раньше ловил оба — пуш падал
    # о лимит GitHub 100 МБ на файл, если media.tgz разросся.
    grep -qxF "dvizhok/media.tgz" .gitignore 2>/dev/null || echo "dvizhok/media.tgz" >> .gitignore
    grep -qxF "dvizhok/archiv/" .gitignore 2>/dev/null || echo "dvizhok/archiv/" >> .gitignore
    # УЧЁТНЫЕ ДАННЫЕ — ВТОРЫМ СЛОЕМ (16.12.2026, повод: ключ GeoRadar уехал
    # в olga-pub именно мимо штатной раскатки). secrets/ сюда сам dvizhok
    # ничего не кладёт, но правило держим на случай ручной правки anketa.
    for _pat in 'secrets/' '*-key.json' 'credentials*.json' '*service*account*.json' '*.pem' '*.p12' 'id_rsa*'; do
      grep -qxF "$_pat" .gitignore 2>/dev/null || echo "$_pat" >> .gitignore
    done
    git rm -r --cached --ignore-unmatch dvizhok/media.tgz dvizhok/archiv >/dev/null 2>&1
    git add -A dvizhok .github/workflows/dvizhok.yml .gitignore 2>/dev/null; git add -f dvizhok/voice.srt dvizhok/.proverka/ban.json dvizhok/.proverka/verdikt.json 2>/dev/null
    git -c user.name=dvizhok -c user.email=dvizhok@bot commit -q -m "dvizhok: $NAME" 2>/dev/null || true
    # ЗАЩИТА ОТ УЧЁТНЫХ ДАННЫХ В ПУШЕ — ставим/обновляем pre-push хук в этом
    # клоне ДО отправки (общий механизм с sync_assembler.sh, не дублируется).
    bash "$SK/cloud/install_hook.sh" "$CLONE"
    bash "$VA" "$ACC" git push -q origin HEAD:main || { echo "ОТКАЗ: пуш не прошёл (возможно, хук нашёл учётные данные — смотри вывод выше)"; exit 1; }
    TAG="dvizhok-media-$NAME"
    # 25.12 (ds-2612-1, media.tgz 382 МБ): «http2: request body larger than specified content length» — сбой gh на больших
    # загрузках; повторяем до 3 раз, со второй попытки без http2 (GODEBUG=http2client=0).
    _up_ok=0
    for _try in 1 2 3; do
      [ "$_try" -ge 2 ] && export GODEBUG=http2client=0
      if ! bash "$VA" "$ACC" gh release view "$TAG" -R "$REPO" >/dev/null 2>&1; then
        bash "$VA" "$ACC" gh release create "$TAG" "$DV/media.tgz" -R "$REPO" -t "$TAG" -n "медиа движка: $NAME" && { _up_ok=1; break; }
      else
        bash "$VA" "$ACC" gh release upload "$TAG" "$DV/media.tgz" -R "$REPO" --clobber && { _up_ok=1; break; }
      fi
      echo "медиа в релиз: попытка $_try не прошла — повторяю"; sleep 10
    done
    unset GODEBUG
    [ "$_up_ok" = 1 ] || { echo "ОТКАЗ: media.tgz не загрузился в релиз за 3 попытки"; exit 1; }
    OTRF=""; [ "$OTR" != all ] && OTRF="$OTR"
    bash "$VA" "$ACC" gh workflow run dvizhok.yml -R "$REPO" -f scenes="$SCENES" -f otrezok="$OTRF" -f media="$TAG" -f sborka=self -f ass=1 -f workers=4 || exit 1
    sleep 25
    RUN="$(bash "$VA" "$ACC" gh run list -R "$REPO" --workflow dvizhok.yml -L 1 --json databaseId -q '.[0].databaseId')"
    echo "ПРОГОН: $RUN · сцен $(echo "$SCENES" | tr -cd ',' | wc -c | awk '{print $1+1}') · жду (опрос раз в минуту) — ЭТОТ ШАГ ЗАПУСКАЙ В ФОНЕ (run_in_background), не жди здесь: тело ролика идёт своим ходом параллельно"
    while true; do
      S="$(bash "$VA" "$ACC" gh run view "$RUN" -R "$REPO" --json status,conclusion -q '"\(.status) \(.conclusion // "")"' 2>/dev/null)"
      case "$S" in completed*) break;; esac; sleep 60
    done
    echo "ПРОГОН $RUN: $S"
    # упавший прогон — ОТКАЗ, а не старый фильм (22.12.2026, mv-2312-1: падение прогона → «ФИЛЬМ: …» показал файл от 13:18, вкладка чуть не склеила старое)
    case "$S" in *success*) ;; *) echo "ОТКАЗ: прогон $RUN завершился «$S» — нового вступления НЕТ; причину смотри в логе прогона (через mehanika)"; exit 1;; esac
    bash "$VA" "$ACC" gh release download "dvizhok-$RUN" -R "$REPO" -D "$OUT" --clobber 2>&1 | tail -1
    F="$OUT/dvizhok-film-$RUN.mp4"   # именно ЭТОГО прогона, не «самый свежий в папке»
    [ -f "$F" ] || F="$(ls -t "$OUT"/dvizhok-film-*"$RUN"*.mp4 2>/dev/null | head -1)"
    [ -f "$F" ] || { echo "ОТКАЗ: фильма в релизе dvizhok-$RUN нет — смотри задания прогона: gh run view $RUN --log-failed"; exit 1; }
    echo "ФИЛЬМ: $F ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F" | cut -c1-6) с) · листы проверки: $OUT/list_*.jpg"
    echo "ДАЛЬШЕ: посмотреть листы и файл глазами рядом с образцом; на D: класть только после просмотра";;
  odobreno)
    # УТВЕРЖДЕНИЕ ДАШБОРДА — ОТДЕЛЬНАЯ МЕТКА, НЕ ЗАПРЕТ НА RENDER
    # (17.12.2026, предложение usuario-d8 после живого случая нарушения
    # порядка «дашборд→утверждение→сборка»: рендер ради обновления
    # картинки на дашборде — нормальная повторяемая операция, запрещать
    # ЕЁ не нужно и вредно (дашборд тогда нечем наполнить, см. живой
    # случай — /anketa без видео оказался неприемлем пользователю).
    # Запрещать нужно СДАЧУ на D: без его буквального слова. Ставь эту
    # метку ТОЛЬКО в ответ на буквальное «утверждаю» в переписке с ним —
    # не сама по себе, не «на всякий случай».
    AH="$(md5sum "$DV/anketa.json" | cut -d' ' -f1)"
    printf '{"anketa_md5": "%s", "when": "%s"}' "$AH" "$(date -u +%FT%TZ)" > "$DV/.minuta_odobrena"
    echo "ОТМЕЧЕНО: вступление утверждено (anketa.json зафиксирован md5 $AH). Дальше: dvizhok.sh $PROJ sdat <папка темы на D:>";;
  sdat)
    # СДАЧА НА D: — ОТКАЗЫВАЕТ БЕЗ МЕТКИ ОДОБРЕНИЯ (та же схема, что
    # obyazatelno-spisok.json «утверждено=заморожено» у тела, перенесена
    # на движок). Метка сверяется по md5 АНКЕТЫ, не просто по факту
    # существования файла — если анкету поправили ПОСЛЕ «утверждаю»
    # (например, он попросил ещё правку), старое одобрение сгорает само,
    # без отдельной команды на снятие.
    DPATH="${1:?дай папку темы на D:, например \"/mnt/d/YouTube/.../1-Тема\"}"
    [ -f "$DV/.minuta_odobrena" ] || { echo "ОТКАЗ: нет утверждения — сначала буквальное «утверждаю» от него, потом: dvizhok.sh $PROJ odobreno"; exit 1; }
    AH_NOW="$(md5sum "$DV/anketa.json" | cut -d' ' -f1)"
    AH_SAVED="$(python3 -c "import json;print(json.load(open('$DV/.minuta_odobrena'))['anketa_md5'])" 2>/dev/null)"
    [ "$AH_NOW" = "$AH_SAVED" ] || { echo "ОТКАЗ: анкета изменилась ПОСЛЕ утверждения (md5 не совпал) — нужно новое «утверждаю» и dvizhok.sh $PROJ odobreno заново"; exit 1; }
    F="$(ls -t "$OUT"/dvizhok-film-*.mp4 2>/dev/null | head -1)"
    [ -f "$F" ] || { echo "ОТКАЗ: готового файла нет — сначала render"; exit 1; }
    mkdir -p "$DPATH"
    OUTF="$DPATH/$(basename "$PROJ")_ВСТУПЛЕНИЕ.mp4"
    # dd+сверка хэша+оповещение — ЧЕРЕЗ ОБЩИЙ cloud/dd_na_d.sh (18.12.2026,
    # его же находка: свой dd+notify.sh здесь был ВТОРЫМ отдельным местом,
    # которое она искала и не нашла сама; `2>/dev/null || true` у старого
    # notify.sh-вызова вдобавок глушил любой его отказ молча).
    bash "$SK/cloud/dd_na_d.sh" "$F" "$OUTF" \
        "Видеоряд доставлен" "$(basename "$PROJ"): вступление на D: $OUTF" || exit 1;;
  archiv)
    # ТОЧЕЧНОЕ ДОБАВЛЕНИЕ В АРХИВ, БЕЗ ПОЛНОГО podgotovka ЗАНОВО (19.12.2026,
    # его слово — живой случай usuario-ae: карточка §14/восстановленный файл
    # стоили полного цикла podgotovka, хотя proekt.json/anketa.json уже готовы).
    python3 "$DV/archiv_dobavit.py" "$DV" "$@";;
  *) echo "podgotovka | material | deti | proverka | proba | render | odobreno | sdat | archiv <файл> [--kak kadry|kartochki|dossier|persony/<Фамилия>]"; exit 1;;
esac
