#!/usr/bin/env bash
# ПЕРВАЯ МИНУТА — МЕХАНИКА ОДНОЙ КОМАНДОЙ (15.12.2026, его слово: «чтобы этим
# скиллом умели пользоваться и дешёвые модели»).
#
# Из ПОЛНОГО проекта вырезает отрезок до N секунд в отдельный проект <проект>-pm,
# собирает его в облаке ГОТОВЫМ ФАЙЛОМ (видео+озвучка+субтитры), кладёт на D: в
# папку темы и шлёт оповещение на рабочий стол. Дашборда у отрезка нет — его
# слово 15.12.2026 («ролик готовый, а не дашборд первой минуты»).
#
#   bash template/pervaya_minuta.sh <полный проект> <труба> [сек=60.6]            # шаг 1: отрезок + лист
#   bash template/pervaya_minuta.sh <полный проект> <труба> [сек] --osmotreno      # шаг 2: сборка и сдача
#
# Что ДО этого делает вкладка (любая модель), см. ПЕРВАЯ-МИНУТА-МЕХАНИКА.md:
#   1) сцены первой минуты в <проект>.scenes.json — ТОЛЬКО card:<вид> и видео
#      (фото с поиска приёмка отбивает при VIDEORYAD_PERVAYA_MINUTA);
#   2) карточки поставлены card_put.py (cards/queue/scene_NNN.json есть у каждой);
#   3) видео лежат файлами images/scene_NNN.mp4.
# Шаг 1 печатает путь контактного листа — его смотрит субагент listy. Шаг 2
# (--osmotreno) ставит отметки сверки/детей ОТ ИМЕНИ вкладки: без осмотра не звать.
set -u
SK="$(cd "$(dirname "$0")/.." && pwd)"
T="$SK/template"
PROJ="${1:?полный проект}"; PIPE="${2:?труба}"; SEC="${3:-60.6}"; MODE="${4:-}"
[ "$SEC" = "--osmotreno" ] && { MODE="--osmotreno"; SEC=60.6; }
PROJ="$(cd "$PROJ" && pwd)"; NAME="$(basename "$PROJ")"; PM="$PROJ-pm"; QN="$NAME-pm"
export VIDEORYAD_PERVAYA_MINUTA="$SEC"
[ -z "${MEDIA_LIBRARY_DIR:-}" ] && [ -f "$PROJ/.env" ] && export MEDIA_LIBRARY_DIR="$(grep -o 'MEDIA_LIBRARY_DIR=.*' "$PROJ/.env" | cut -d= -f2)"
SRC="$(ls "$PROJ"/*.scenes.json 2>/dev/null | grep -v '\.autofix\.' | head -1)"
[ -f "$SRC" ] || { echo "ОТКАЗ: в $PROJ нет <имя>.scenes.json"; exit 1; }
SRT="$(ls "$PROJ"/*.srt 2>/dev/null | head -1)"; NARR="$(ls "$PROJ"/narration.mp3 2>/dev/null | head -1)"
[ -f "$SRT" ] && [ -f "$NARR" ] || { echo "ОТКАЗ: нужны .srt и narration.mp3 в $PROJ"; exit 1; }
CH="$(cat "$PROJ/.channel" 2>/dev/null || echo "5 МИНУТ")"

if [ "$MODE" != "--osmotreno" ]; then
  rm -rf "$PM"; mkdir -p "$PM/images" "$PM/cards/queue" "$PM/thumbs"
  # МЕНЮ ПУСТЫМ, ЕСЛИ У ИСХОДНОГО ПРОЕКТА НЕТ СВОЕГО СКЕЛЕТА (15.12, находка
  # usuario-8a): у отрезка меню строится из menu-reshenie.skeleton.json
  # ИСХОДНОГО проекта, а он обычно есть только у остатка после своего же
  # прохода, не с нуля. Раньше тут стоял бутафорский subprocess, который
  # ничего не создавал — меню выходило `{}`, `obyazatelno.py` валил сборку
  # «ПРОХОД ПО МЕНЮ НЕ СДЕЛАН», а шаг 2 тем временем уходил в `get.sh --wait`
  # и висел вечно, потому что до него ship вообще не доезжал.
  [ -f "$PROJ/menu-reshenie.skeleton.json" ] \
    || python3 "$T/menu_sverka.py" "$PROJ" --skeleton > "$PROJ/menu-reshenie.skeleton.json" 2>/dev/null
  python3 - "$SRC" "$PM" "$QN" "$SEC" "$CH" <<'PY' || exit 1
import json,sys,os,shutil,glob
src,pm,qn,sec,ch=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),sys.argv[5]
d=json.load(open(src,encoding='utf-8')); sc=d['scenes'] if isinstance(d,dict) else d
head=[s for s in sc if float(s['start_sec'])<sec]
bad=[s['id'] for s in head if s['source'] in ('press_photo','web_search','pexels_photo','pexels_video')]
if bad: sys.exit("ОТКАЗ: в первой минуте фото с поиска — сцены %s. Только card:<вид> или видео (ПЕРВАЯ-МИНУТА-МЕХАНИКА.md)."%bad)
nocard=[s['id'] for s in head if s['source'].startswith('card:') and not os.path.exists(os.path.join(os.path.dirname(src),'cards','queue','scene_%03d.json'%s['id']))]
if nocard: sys.exit("ОТКАЗ: карточки без задания card_put: сцены %s"%nocard)
end=round(float(head[-1]['start_sec'])+float(head[-1]['duration_sec']),2)
out={'channel':ch,'scenes':head} if isinstance(d,dict) else head
json.dump(out,open(os.path.join(pm,qn+'.scenes.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
proj=os.path.dirname(src); n=0
for s in head:
    for f in glob.glob(os.path.join(proj,'images','scene_%03d.*'%s['id'])): shutil.copy(f,os.path.join(pm,'images')); n+=1
    q=os.path.join(proj,'cards','queue','scene_%03d.json'%s['id'])
    if os.path.exists(q): shutil.copy(q,os.path.join(pm,'cards','queue'))
if os.path.isdir(os.path.join(proj,'dossier')): shutil.copytree(os.path.join(proj,'dossier'),os.path.join(pm,'dossier'))
ov=os.path.join(proj,'overlays.json')
if os.path.exists(ov):
    o=json.load(open(ov,encoding='utf-8')); o2={k:v for k,v in o.items() if not k.isdigit() or int(k)<=len(head)}; o2['anchor']=o.get('anchor','top')
    json.dump(o2,open(os.path.join(pm,'overlays.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
for e in ('.channel','.env','.kto','.source_dir','links.txt'):
    if os.path.exists(os.path.join(proj,e)): shutil.copy(os.path.join(proj,e),pm)
open(os.path.join(pm,'.pm_end'),'w').write(str(end))
# меню: взял = виды отрезка, остальное — не взял с причиной
# (скелет у исходного проекта готовит сама bash-обвязка выше, до этого шага)
sk=os.path.join(proj,'menu-reshenie.skeleton.json')
vid={}
for s in head:
    if s['source'].startswith('card:'): vid.setdefault(s['source'],s['id'])
menu={}
if os.path.exists(sk):
    for k in json.load(open(sk,encoding='utf-8')):
        if k.startswith('card:'): menu[k]=("взял: сцена %d"%vid[k]) if k in vid else "не взял: отрезок первой минуты, под этот текст элемент не лёг"
json.dump(menu,open(os.path.join(pm,'menu-reshenie.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print("отрезок: сцен %d, конец %.2f с, файлов кадров %d, карточек %d"%(len(head),end,n,len(vid)))
PY
  END="$(cat "$PM/.pm_end")"
  ffmpeg -v error -y -i "$NARR" -t "$END" -c copy "$PM/narration.mp3" || exit 1
  python3 - "$SRT" "$PM/$(basename "$SRT")" "$END" <<'PY'
import sys,re
s,t,end=sys.argv[1],sys.argv[2],float(sys.argv[3]); txt=open(s,encoding='utf-8-sig').read(); out=[]
for b in txt.strip().split('\n\n'):
    m=re.search(r'(\d+):(\d+):(\d+),(\d+)',b)
    if m and int(m[1])*3600+int(m[2])*60+int(m[3])+int(m[4])/1000<end: out.append(b)
open(t,'w',encoding='utf-8').write('\n\n'.join(out)+'\n')
PY
  [ -s "$PM/menu-reshenie.json" ] || python3 "$T/menu_sverka.py" "$PM" --skeleton > "$PM/menu-reshenie.skeleton.json" 2>/dev/null
  python3 "$T/captions_from_srt.py" "$PM/$(basename "$SRT")" --channel "$CH" >/dev/null 2>&1
  python3 "$T/contact_sheet.py" "$PM/$QN.scenes.json" "$PM/images" "$PM/thumbs" 2>&1 | tail -1
  echo "--------------------------------------------------------------"
  echo "ШАГ 1 ГОТОВ: отрезок в $PM"
  echo "  Рисовка карточек (если клипов ещё нет в images/): bash $SK/cloud/va.sh $PIPE python3 $SK/fullcycle/cards_cloud.py $PM/$QN.scenes.json"
  echo "  Лист: $PM/thumbs/sheet_1.jpg — смотрит субагент listy (брак → поправь и повтори шаг 1)."
  echo "  Чисто → bash $T/pervaya_minuta.sh $PROJ $PIPE $SEC --osmotreno"
  exit 0
fi

# ---------------- шаг 2: сборка и сдача ----------------
[ -d "$PM" ] || { echo "ОТКАЗ: сначала шаг 1 (без --osmotreno)"; exit 1; }
cd "$PM" || exit 1
MISS="$(python3 - "$PM/$QN.scenes.json" <<'PY'
import json,sys,glob,os
d=json.load(open(sys.argv[1],encoding='utf-8')); sc=d['scenes'] if isinstance(d,dict) else d
print(" ".join(str(s['id']) for s in sc if not glob.glob(os.path.join(os.path.dirname(sys.argv[1]),'images','scene_%03d.*'%s['id']))))
PY
)"
if [ -n "$MISS" ]; then
  echo "кадров нет у сцен: $MISS — рисую карточки в облаке"
  bash "$SK/cloud/va.sh" "$PIPE" python3 "$SK/fullcycle/cards_cloud.py" "$PM/$QN.scenes.json" 2>&1 | tail -3
fi
python3 "$T/menu_sverka.py" "$PM" --check "$PM/$QN.scenes.json" 2>&1 | tail -1
python3 "$T/kadry_sverka.py" "$PM" --otметить "$PM/$QN.scenes.json" --kto "pervaya_minuta.sh/$(cat "$PROJ/.kto" 2>/dev/null || echo вкладка)" 2>&1 | tail -1
python3 "$T/deti_gate.py" verdikt "$PM" --vse-chisto 2>&1 | tail -1
VIDEORYAD_POSTAVIT_BEZ_PROVERKI=1 bash "$SK/cloud/va.sh" "$PIPE" bash "$SK/cloud/ship.sh" "$PM" "$QN" 2>&1 | grep -v 'не привязан к тексту\|^  сцена [0-9]* (' | tail -6
bash "$SK/cloud/va.sh" "$PIPE" bash "$SK/cloud/get.sh" "$QN" --wait 2>&1 | tail -3
OUT="$(ls -t "$PM-cloud"/*ВИДЕОРЯД*.mp4 2>/dev/null | head -1)"
[ -f "$OUT" ] || { echo "ОТКАЗ: готового файла нет в $PM-cloud — читай вывод ship/get выше"; exit 1; }
DST="$(cat "$PROJ/.source_dir" 2>/dev/null)"
[ -d "$DST" ] || { echo "ОТКАЗ: папка темы на D: не найдена (.source_dir)"; exit 1; }
TEMA="$(basename "$DST" | sed 's/^[0-9]*-//')"
cp "$OUT" "$DST/ПЕРВАЯ-МИНУТА-$TEMA.mp4" || exit 1
echo "ФАЙЛ: $DST/ПЕРВАЯ-МИНУТА-$TEMA.mp4 ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT" | cut -c1-5) с)"
bash "$SK/cloud/notify.sh" "файл на диске" "ПЕРВАЯ МИНУТА — $CH, $TEMA: $DST/ПЕРВАЯ-МИНУТА-$TEMA.mp4" 2>&1 | tail -1
echo "ДАЛЬШЕ: ничего. Стой и жди его просмотра (его слово 15.12.2026)."
