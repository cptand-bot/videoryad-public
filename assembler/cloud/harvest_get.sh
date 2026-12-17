#!/usr/bin/env bash
# ЗАБРАТЬ УЛОВ НОЧНОГО СБОРА.
#
#   bash cloud/va.sh rezerv bash cloud/harvest_get.sh <id прогона> [--frames]
#
# По умолчанию тянет ТОЛЬКО контактные листы и отчёты — это килобайты, их
# утром смотрит Codex. Полные кадры (сотни МБ) тянутся ключом `--frames`,
# когда отбор уже сделан и известно, что раскладывать.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/config.sh"
repo="${CLOUD_REPO_URL##*github.com[:/]}"; repo="${repo%.git}"

run="${1:?usage: harvest_get.sh <id прогона> [--frames]}"
shift || true
want_frames=0; video=0
for a in "$@"; do
  [ "$a" = "--frames" ] && want_frames=1
  [ "$a" = "--video" ] && video=1
done
# у клипов свои артефакты и свой workflow; остальное — тот же порядок
pre_sheets="base-sheets-*"; pre_frames="base-frames-*"
if [ "$video" = 1 ]; then pre_sheets="video-sheets-*"; pre_frames="video-frames-*"; fi

if [ -z "${VIDEORYAD_ACCOUNT:-}" ]; then
  echo "harvest_get.sh: НЕ задан VIDEORYAD_ACCOUNT — зови через va.sh" >&2
  exit 1
fi

# ГОТОВНОСТЬ — ЭТО ФАЙЛ, А НЕ СТАТУС (память `reference_cloud_readiness_is_file`):
# статус бывает in_progress при готовых артефактах и completed без них.
st="$(gh run view "$run" -R "$repo" --json status,conclusion --jq '.status+"/"+(.conclusion//"-")' 2>/dev/null || echo "?")"
echo "прогон $run: $st"

dest="$HOME/projects/base-harvest/$run"
mkdir -p "$dest"
echo "забираю листы и отчёты → $dest"
gh run download "$run" -R "$repo" -p "$pre_sheets" -D "$dest/_sheets" 2>/dev/null || {
  echo "!! листов нет. Либо прогон ещё идёт, либо ни один шард ничего не добыл:" >&2
  echo "   gh run view $run -R $repo --log-failed | tail -40" >&2
  exit 1
}

# собираем всё в плоские папки: артефакты приезжают каждый своей подпапкой
mkdir -p "$dest/sheets" "$dest/reports"
find "$dest/_sheets" -name '*.jpg' -exec cp {} "$dest/sheets/" \; 2>/dev/null || true
find "$dest/_sheets" -name 'report*.json' -exec cp {} "$dest/reports/" \; 2>/dev/null || true
rm -rf "$dest/_sheets"

if [ "$want_frames" = 1 ]; then
  echo "забираю полные кадры (это долго — сотни МБ)"
  gh run download "$run" -R "$repo" -p "$pre_frames" -D "$dest/_frames" || true
  mkdir -p "$dest/frames"
  # артефакты шардов не пересекаются по объектам, поэтому просто сливаем
  for d in "$dest"/_frames/*/; do [ -d "$d" ] && cp -rn "$d". "$dest/frames/" 2>/dev/null || true; done
  rm -rf "$dest/_frames"
fi

# КАРТЫ ЛИСТОВ — ЗАПАСНОЙ ПУТЬ. Сборщик кладёт `<лист>.map.json` рядом с
# листом; если улов пришёл со старой машины (или карта потерялась), строим её
# из отчёта: порядок файлов в `files` — это и есть порядок плиток.
python3 - "$dest" <<'PYMAP'
import glob, json, os, sys
dest = sys.argv[1]
built = 0
for rp in sorted(glob.glob(os.path.join(dest, "reports", "report*.json"))):
    rep = json.load(open(rp, encoding="utf-8"))
    for o in rep.get("objects", []):
        files = o.get("files") or []
        for i, sh in enumerate(o.get("sheets") or []):
            name = os.path.basename(sh)
            mp = os.path.join(dest, "sheets", name[:-4] + ".map.json")
            if os.path.exists(mp) or not os.path.exists(os.path.join(dest, "sheets", name)):
                continue
            json.dump({"sheet": name, "layer": o.get("layer"), "dir": o.get("dir"),
                       "q": o.get("q"), "tiles": files[i * 12:(i + 1) * 12]},
                      open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            built += 1
if built:
    print("карты листов достроены из отчётов: %d" % built)
PYMAP

python3 - "$dest" <<'PY'
import glob, json, os, sys
dest = sys.argv[1]
reps = sorted(glob.glob(os.path.join(dest, "reports", "report*.json")))
if not reps:
    print("отчётов нет — сбор ничего не записал"); raise SystemExit(1)
tot_k = tot_d = 0
rej_all, rows, no_ocr = {}, [], []
for p in reps:
    r = json.load(open(p, encoding="utf-8"))
    if not r.get("ocr"):
        no_ocr.append(r.get("shard"))
    for o in r.get("objects", []):
        tot_k += o.get("kept", 0); tot_d += o.get("downloaded", 0)
        for k, v in (o.get("rejects") or {}).items():
            rej_all[k] = rej_all.get(k, 0) + v
        rows.append(o)
rows.sort(key=lambda o: o.get("kept", 0))
print("\n=== УЛОВ: %d кадров, скачано %d, объектов %d ===" % (tot_k, tot_d, len(rows)))
print("листов: %d" % len(glob.glob(os.path.join(dest, "sheets", "*.jpg"))))
if no_ocr:
    print("!! БЕЗ OCR шли шарды %s — клейма в этих кадрах НЕ отсеяны" % no_ocr)
print("\nпо объектам (худшие сверху):")
for o in rows:
    print("  %3d/%-3d  %-26s %s" % (o.get("kept", 0), o.get("downloaded", 0),
                                    o.get("dir", "?"), o.get("q", "")[:46]))
print("\nпочему отбивали (все шарды):")
for k, v in sorted(rej_all.items(), key=lambda kv: -kv[1]):
    print("  %-22s %d" % (k, v))
thin = [o for o in rows if o.get("kept", 0) < 6]
if thin:
    print("\nТОЩИЕ ОБЪЕКТЫ (меньше 6 кадров) — запрос надо переписать или объект снять:")
    for o in thin:
        print("  %s — %s" % (o.get("dir"), o.get("q")))
PY
echo
echo "листы:  $dest/sheets"
echo "дальше: отдать листы Codex'у пачками по 8"
echo "  bash ~/.claude/skills/news-video/template/codex_ask.sh --json $dest/picks.json \\"
echo "       ~/.claude/skills/news-video/base/ЗАДАНИЕ-ОТБОР$([ -n "$(ls "$dest/sheets"/ПЕРСОНЫ__*.jpg 2>/dev/null)" ] && echo -ПЕРСОНЫ).txt $dest/sheets/*.jpg"
