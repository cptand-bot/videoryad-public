#!/usr/bin/env bash
# ПРЕДПОЛЁТНАЯ ПРОВЕРКА ПОСЛЕ ЛЮБОЙ ПРАВКИ КОДА (24.10).
#
# Повод: за один день три правки уехали в бой непроверенными — обрезанная
# отступом функция в `refetch.py` (молча не качал ничего), правка, которая не
# доехала до облака (я синхронизировал раньше, чем дописал), и битый кэш
# ffmpeg, проживший сутки. Ни одна из них не ловилась глазами, все три
# ловятся за двадцать секунд.
#
#     bash cloud/preflight.sh            # только локально
#     bash cloud/preflight.sh --cloud    # + сверить, что код доехал до целей
#
# Проверяет:
#   1. синтаксис всех python-скриптов (py_compile) и bash-скриптов (bash -n);
#   2. ЦЕЛОСТНОСТЬ ФУНКЦИЙ по AST — что `main` и другие длинные функции не
#      обрезаны случайной вставкой на нулевом отступе (эта мина стоила дня);
#   3. валидность YAML обоих workflow;
#   4. что каждый файл из `battle_manifest.txt` существует;
#   5. с `--cloud`: что содержимое ключевых файлов в репозиториях целей
#      СОВПАДАЕТ с локальным — не по ответу «synced», а по байтам.
set -uo pipefail
SK="$HOME/.claude/skills/news-video"
cd "$SK" || exit 1
bad=0

echo "— синтаксис python"
for f in template/*.py cloud/*.py fullcycle/*.py; do
  [ -f "$f" ] || continue
  case "$f" in *.bak*) continue;; esac
  python3 -m py_compile "$f" 2>/dev/null || { echo "  СЛОМАН: $f"; bad=1; }
done

echo "— синтаксис bash"
for f in cloud/*.sh template/*.sh; do
  [ -f "$f" ] || continue
  case "$f" in *.bak*) continue;; esac
  bash -n "$f" 2>/dev/null || { echo "  СЛОМАН: $f"; bad=1; }
done

echo "— целостность длинных функций (AST)"
python3 - <<'PY' || bad=1
import ast, glob, sys
ok = True
for p in glob.glob("template/*.py") + glob.glob("cloud/*.py"):
    if ".bak" in p:
        continue
    try:
        tree = ast.parse(open(p, encoding="utf-8").read())
    except SyntaxError as e:
        print("  НЕ РАЗБИРАЕТСЯ: %s (%s)" % (p, e)); ok = False; continue
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name in ("main", "lint", "run_live"):
            end = max(x.lineno for x in ast.walk(n) if hasattr(x, "lineno"))
            if end - n.lineno < 5:
                print("  ПОДОЗРИТЕЛЬНО КОРОТКАЯ %s() в %s: строки %d-%d"
                      % (n.name, p, n.lineno, end)); ok = False
sys.exit(0 if ok else 1)
PY

echo "— YAML workflow"
python3 - <<'PY' || bad=1
import glob, sys
try:
    import yaml
except ImportError:
    print("  (pyyaml нет, пропускаю)"); sys.exit(0)
ok = True
for p in glob.glob("cloud/workflows/*.yml"):
    try:
        d = yaml.safe_load(open(p, encoding="utf-8"))
        print("  %s: джобов %d" % (p.split("/")[-1], len(d.get("jobs", {}))))
    except Exception as e:
        print("  СЛОМАН: %s (%s)" % (p, e)); ok = False
sys.exit(0 if ok else 1)
PY

echo "— файлы боевого манифеста на месте"
miss=0
while read -r f; do
  [ -z "$f" ] && continue
  case "$f" in \#*) continue;; esac
  [ -e "$f" ] || { echo "  НЕТ ФАЙЛА: $f"; miss=1; bad=1; }
done < cloud/battle_manifest.txt
[ "$miss" = 0 ] && echo "  все на месте"

if [ "${1:-}" = "--cloud" ]; then
  echo "— совпадает ли код в облаке (по содержимому, не по ответу «synced»)"
  for a in cptand-pub andiv-pub olga-pub rezerv; do
    for f in assembler/template/fetch_assets_news.py assembler/cloud/merge_shards.py \
             .github/workflows/videoryad-cloud.yml; do
      loc="${f#assembler/}"; loc="${loc#.github/workflows/}"
      [ -f "$loc" ] || loc="cloud/workflows/$(basename "$f")"
      rem=$(bash "$SK/cloud/va.sh" "$a" gh api "repos/{owner}/{repo}/contents/$f" -q .content 2>/dev/null | base64 -d 2>/dev/null | md5sum | cut -c1-8)
      mine=$(md5sum "$loc" 2>/dev/null | cut -c1-8)
      if [ -z "$rem" ]; then echo "  $a $(basename $f): НЕ ПРОЧИТАТЬ"; bad=1
      elif [ "$rem" != "$mine" ]; then echo "  $a $(basename $f): РАЗОШЛИСЬ ($mine против $rem)"; bad=1
      fi
    done
  done
  [ "$bad" = 0 ] && echo "  всё совпадает"
fi

echo
[ "$bad" = 0 ] && echo "ПРЕДПОЛЁТНАЯ ПРОВЕРКА ПРОЙДЕНА" || echo "ЕСТЬ ПРОБЛЕМЫ — смотри строки выше"
exit $bad
