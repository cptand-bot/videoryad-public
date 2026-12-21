#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СКАЧАТЬ ПОЛНОЕ ВИДЕО/ФОТО ИЗ ПОСТА — ЧЕРЕЗ НАСТОЯЩИЙ КЛИЕНТ (21.12.2026).

Требует разового входа — см. `tg_client_login.py` (создаёт tg_client.session
рядом с этим файлом). Без сессии — отказ с подсказкой.

    python3 tg_client_fetch.py <папка> <ссылка на пост> [ещё ссылки ...]

Ссылка — обычный вид `https://t.me/<канал>/<id>`. Качает в <папка> файлом
`<канал>_<id>.<mp4|jpg>`. В отличие от `tg_media.py` видит ПОЛНОЕ видео,
даже когда веб-превью его не показывает (крупные ролики) — тот же протокол,
что у приложения в телефоне, ограничений веб-страницы тут нет.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SESSION = os.path.join(HERE, "tg_client")

# api_id/api_hash нужны и здесь (библиотека сверяет их с файлом сессии),
# берём из того же места, что и при входе — переменные окружения, чтобы
# не плодить второй набор "где хранить секрет".
API_ID = os.environ.get("TG_API_ID")
API_HASH = os.environ.get("TG_API_HASH")


def parse_link(url):
    m = re.search(r"t\.me/([A-Za-z0-9_]+)/(\d+)", url)
    if not m:
        return None, None
    return m.group(1), int(m.group(2))


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    if not os.path.exists(SESSION + ".session"):
        sys.exit("нет сессии (%s.session) — сначала tg_client_login.py <api_id> <api_hash>" % SESSION)
    if not API_ID or not API_HASH:
        sys.exit("нужны TG_API_ID и TG_API_HASH в окружении (те же, что при входе)")

    куда, ссылки = args[0], args[1:]
    os.makedirs(куда, exist_ok=True)

    from telethon.sync import TelegramClient
    with TelegramClient(SESSION, int(API_ID), API_HASH) as client:
        for url in ссылки:
            канал, post_id = parse_link(url)
            if not канал:
                print("— %s\n   ОШИБКА: не похоже на ссылку поста" % url)
                continue
            print("— %s" % url)
            try:
                msg = client.get_messages(канал, ids=post_id)
            except Exception as e:
                print("   ОШИБКА: %s" % e)
                continue
            if msg is None:
                print("   пост не найден (удалён или канал закрыт)")
                continue
            if not msg.media:
                print("   вложений нет")
                continue
            base = "%s_%d" % (канал, post_id)
            try:
                path = client.download_media(msg, file=os.path.join(куда, base))
            except Exception as e:
                print("   ОШИБКА скачивания: %s" % e)
                continue
            if path:
                size = os.path.getsize(path)
                print("   скачано: %s (%d байт)" % (os.path.basename(path), size))
            else:
                print("   медиа не скачалось (неизвестный тип)")


if __name__ == "__main__":
    main()
