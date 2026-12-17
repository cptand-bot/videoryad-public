# -*- coding: utf-8 -*-
"""СВЕРКА ДЕСЯТИ ЦЕЛЕЙ С БОЕВЫМ КОДОМ (10.11).

    python3 ~/.claude/skills/news-video/cloud/scripts/sverka_celey.py        # шесть публичных труб
    python3 ~/.claude/skills/news-video/cloud/scripts/sverka_celey.py priv   # четыре приватных резерва

Зачем: `sync_assembler.sh` печатает «synced» и тогда, когда правка НЕ уехала
(гонка пуша, срезанный таймаут, сравнение с локальным клоном вместо
`origin/main` — живой случай 10.11 на `olga-pub`). Проверять надо не вывод
скрипта, а САМ РЕПОЗИТОРИЙ. Здесь считается git-blob-sha каждого боевого файла
локально и сверяется с деревом цели через `gh api git/trees?recursive=1` — один
запрос на цель, картинок и клонов не нужно.

Что печатает: «совпадает полностью» либо списки «нет в репо» / «расходится» /
«лишних». Лишние workflow чужих проектов (коза, ёлка, полнолуние, pxfx,
netcheck) — норма, боевой сборки они не касаются.

Лежит в `cloud/scripts/` НАРОЧНО: эта папка исключена из раскатки и из
`battle_manifest.txt`, поэтому инструмент не едет в облако и не ломает
предохранитель.
"""
import hashlib, json, os, subprocess, sys

SKILL = os.path.expanduser("~/.claude/skills/news-video")
VA = os.path.join(SKILL, "cloud", "va.sh")

def blob(path):
    d = open(path, "rb").read()
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(d))
    h.update(d)
    return h.hexdigest()

def skip(rel):
    parts = rel.split("/")
    if "__pycache__" in parts or "scripts" in parts[1:2]: return True
    if parts[0] == "template" and len(parts) > 1 and parts[1] == "upakovka_lib": return True
    # template/cards/ — РАБОЧАЯ ОЧЕРЕДЬ РИСОВКИ (queue/photo/*.jpg, *.json,
    # .scenes.lock), не код (17.11): quote_card.py/card_put.py кладут сюда
    # задания прямо в общую папку скилла, а не в папку проекта — sverka её
    # сравнивала как боевой код и отказывала fetch «9 файлов нет в репо» на
    # живом ролике (улов usuario-47). Содержимое меняется на каждом ролике,
    # в облако никогда не едет (его там и нет, манифест его не содержит).
    if parts[0] == "template" and len(parts) > 1 and parts[1] == "cards": return True
    base = parts[-1]
    if base in (".env", ".env.local"): return True
    if ".bak" in base: return True
    # review.py пишет своё состояние (.review_port, .phases.jsonl,
    # .dashboard_touch, review.html) ОТНОСИТЕЛЬНО cwd, и позванный из
    # каталога скилла заливает тем же мусором template/ (17.11, улов
    # usuario-0f на трубе shest — "нет в репо: 4"). Не код, меняется на
    # каждом открытии дашборда, в манифест не входит.
    if parts[0] == "template" and len(parts) == 2 and base in (
        ".review_port", ".phases.jsonl", ".dashboard_touch", "review.html"): return True
    return False

# СВЕРКА ПО МАНИФЕСТУ, А НЕ ПО ОТДЕЛЬНОМУ СПИСКУ ИСКЛЮЧЕНИЙ (22.11.2026).
# Четыре живые ложные тревоги за один день (upakovka_klon.py — файл-
# заметка, НАРОЧНО не в battle_manifest.txt, но лежит в template/): skip()
# выше — отдельный от манифеста список, и каждый новый локальный файл,
# про который забыли добавить сюда строку, рождает «труба отстала от
# боевого кода», хотя раскатка (sync_assembler.sh) его и не должна было
# везти. Тот же класс бага уже ловился 17.11 (.review_port и т.п.) —
# залатали точечно, повторилось снова. Чиним у корня: `local_map()`
# считает «должно быть в облаке» ТОЛЬКО то, что есть в battle_manifest.txt
# (ровно то же множество, что реально пушит sync_assembler.sh), а не
# «всё в template/cloud минус то, что я вспомнил исключить».
def _manifest_set():
    p = os.path.join(SKILL, "cloud", "battle_manifest.txt")
    out = set()
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        out.add(line)
    return out

_ALLOWED = _manifest_set()

def local_map(public):
    out = {}
    for top in ("template", "cloud"):
        for root, dirs, files in os.walk(os.path.join(SKILL, top)):
            for f in files:
                p = os.path.join(root, f)
                rel = os.path.relpath(p, SKILL)
                if skip(rel): continue
                if rel not in _ALLOWED: continue
                if public and rel.startswith("cloud/"):
                    if f.endswith(".sh") or f == "README-CLOUD.md": continue
                out["assembler/" + rel] = blob(p)
    for f in sorted(os.listdir(os.path.join(SKILL, "cloud", "workflows"))):
        if f.endswith(".yml"):
            out[".github/workflows/" + f] = blob(os.path.join(SKILL, "cloud", "workflows", f))
    if not public:
        for f in ("SKILL.md", "СБОРКА-НОВОСТНОГО-РОЛИКА.md"):
            p = os.path.join(SKILL, f)
            if os.path.isfile(p): out["assembler/" + f] = blob(p)
    return out

def remote_map(target, repo):
    r = subprocess.run(["bash", VA, target, "gh", "api",
                        "repos/%s/git/trees/main?recursive=1" % repo],
                       capture_output=True, text=True, timeout=240)
    if r.returncode != 0:
        return None, (r.stderr or "")[-200:]
    try:
        tree = json.loads(r.stdout)["tree"]
    except Exception as e:
        return None, "ответ не разобрался: %s" % e
    out = {}
    for n in tree:
        if n["type"] != "blob": continue
        p = n["path"]
        if p.startswith("assembler/") or p.startswith(".github/workflows/"):
            if skip(p[len("assembler/"):]) if p.startswith("assembler/") else False: continue
            out[p] = n["sha"]
    return out, None

TARGETS = [("cptand-pub","cptand-bot/videoryad-public",1),
           ("andiv-pub","andiv1969cher-droid/videoryad-public",1),
           ("olga-pub","19olga78gr-rgb/videoryad-public",1),
           ("rezerv","andrey6908-lgtm/videoryad-public",1),
           ("pyat","romanovandrey1969g-cloud/videoryad-public",1),
           ("shest","aaa0562425887-ops/videoryad-public",1)]
PRIV = [("cptand","cptand-bot/videoryad-cloud",0),
        ("andiv","andiv1969cher-droid/videoryad-cloud",0),
        ("olga","19olga78gr-rgb/videoryad-cloud",0),
        ("andrey4","andrey6908-lgtm/videoryad-cloud",0)]
if len(sys.argv) > 1 and sys.argv[1] == "priv":
    TARGETS = PRIV

# ОДНА ЦЕЛЬ ПЕРЕД РАБОТОЙ (13.11). Его слово: «нельзя подумать заранее?».
# Сверка существовала с 10.11, но звать её было некому — вкладка узнавала о
# неуехавшей правке посреди ролика. Теперь `faza.sh` зовёт её на СВОЮ цель
# перед фетчем, поэтому нужен выбор одной цели и честный код возврата:
#   0 — цель совпадает с боевым кодом, 1 — расходится, 2 — проверить не вышло.
ОДНА = None
if len(sys.argv) > 2 and sys.argv[1] == "--cel":
    ОДНА = sys.argv[2]
    TARGETS = [t for t in (TARGETS + PRIV) if t[0] == ОДНА]
    if not TARGETS:
        print("нет такой цели: %s" % ОДНА, file=sys.stderr)
        sys.exit(2)

РАСХОД = []
ОШИБКИ = []
for t, repo, pub in TARGETS:
    loc = local_map(bool(pub))
    rem, err = remote_map(t, repo)
    if rem is None:
        print("%-11s ОШИБКА: %s" % (t, err.replace("\n"," ")[:150]))
        ОШИБКИ.append(t); continue
    miss = sorted(k for k in loc if k not in rem)
    extra = sorted(k for k in rem if k not in loc)
    diff = sorted(k for k in loc if k in rem and loc[k] != rem[k])
    if not miss and not extra and not diff:
        print("%-11s ✅ совпадает полностью (%d файлов)" % (t, len(loc)))
    elif not miss and not diff:
        # ЧУЖИЕ WORKFLOW — НЕ РАСХОЖДЕНИЕ, И ЗНАЧОК ДОЛЖЕН ЭТО ГОВОРИТЬ (15.11).
        # Раньше печаталось ❌ «лишних: 11», и каждое утро смена читала чистую
        # раскатку как разъехавшийся код и шла проверять заново.
        print("%-11s ✅ боевой код совпадает (%d файлов) · чужих workflow: %d" % (t, len(loc), len(extra)))
        for k in extra[:8]: print("              чужой: %s" % k)
    else:
        print("%-11s ❌ нет в репо: %d · расходится: %d · лишних: %d" % (t, len(miss), len(diff), len(extra)))
        for k in miss[:12]: print("              нет:  %s" % k)
        for k in diff[:12]: print("              стар: %s" % k)
        for k in extra[:8]: print("              лишн: %s" % k)
    # «лишние» — это workflow чужих проектов, боевой сборки они не касаются;
    # расхождением считаем только отсутствующий или устаревший боевой файл.
    if miss or diff:
        РАСХОД.append(t)

if ОШИБКИ:
    sys.exit(2)
sys.exit(1 if РАСХОД else 0)
