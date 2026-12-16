#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Минимальный дашборд: только SEO-описание на ролик, ничего больше
(16.12.2026, его прямое слово: «ничего больше не выводить, ни картинки,
ни заголовки, ни надписи на превью»). Берёт данные тем же способом, что
upakovka_dash.collect(), но рисует только канал/тему и текст описания
с кнопкой «копировать».

    python3 opisaniya_dash.py 17-12 --tolko "5 МИНУТ,ДИПЛОМАТИЯ СИЛЫ" --port 8815
"""
import argparse
import html
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import upakovka_dash as _u  # переиспользуем collect() — тот же разбор УПАКОВКА.json


def build_html(items):
    cards = []
    for it in items:
        ch = html.escape(it.get("канал", ""))
        tema = html.escape(it.get("тема", ""))
        desc = it.get("описание", "") or "(нет описания)"
        desc_esc = html.escape(desc)
        cards.append(f"""
<div class="card">
  <div class="h">{ch} · {tema}</div>
  <pre class="d">{desc_esc}</pre>
  <button onclick="navigator.clipboard.writeText(this.previousElementSibling.textContent);
    this.textContent='скопировано ✓'; setTimeout(()=>this.textContent='копировать описание',1500);">копировать описание</button>
</div>""")
    body = "\n".join(cards) if cards else "<p>за этот день по этим каналам ничего не нашлось</p>"
    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>описания</title>
<style>
body{{font-family:sans-serif;background:#111;color:#eee;padding:20px;max-width:900px;margin:0 auto}}
.card{{background:#1c1c1c;border-radius:10px;padding:16px;margin-bottom:18px}}
.h{{font-weight:bold;margin-bottom:10px;color:#9cf}}
.d{{white-space:pre-wrap;font-family:inherit;line-height:1.4;margin:0 0 12px}}
button{{background:#2a6;color:#fff;border:0;border-radius:6px;padding:8px 14px;cursor:pointer}}
button:hover{{background:#3b7}}
</style></head><body>
<h2>SEO-описания</h2>
{body}
</body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day")
    ap.add_argument("--tolko", default="")
    ap.add_argument("--port", type=int, default=8815)
    a = ap.parse_args()

    items = _u.collect(a.day)
    if a.tolko:
        nuzhnye = [s.strip() for s in a.tolko.split(",") if s.strip()]
        items = [it for it in items if any(n in (it.get("канал", "") + it.get("тема", "")) for n in nuzhnye)]
    page = build_html(items)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page.encode("utf-8"))

    print(f"описаний: {len(items)} — http://localhost:{a.port}/")
    HTTPServer(("0.0.0.0", a.port), H).serve_forever()


if __name__ == "__main__":
    main()
