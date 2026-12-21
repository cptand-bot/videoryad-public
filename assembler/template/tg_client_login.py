#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОДНОРАЗОВЫЙ ВХОД В TELEGRAM ЧЕРЕЗ НАСТОЯЩИЙ КЛИЕНТ (21.12.2026).

Зачем: `tg_media.py` читает ПУБЛИЧНУЮ веб-страницу t.me/<канал>/<id> — для
крупных видео Telegram намеренно не вставляет файл в эту страницу (не вопрос
прав доступа, это ограничение именно веб-превью). Настоящий клиент (этот же
протокол, что у приложения в телефоне) видит пост целиком, включая видео
файл, для ЛЮБОГО публичного канала.

Делается ОДИН РАЗ, в ДВА ШАГА (код Telegram шлёт асинхронно, а каждый вызов
этого скрипта — отдельный процесс, поэтому shag 1 и shag 2 разнесены, а не
один interactive input()):

    python3 tg_client_login.py send  <api_id> <api_hash> <телефон>
        -> отправит код в Telegram, напечатает "код отправлен"
    python3 tg_client_login.py code  <api_id> <api_hash> <телефон> <код>
        -> войдёт и сохранит сессию

После шага 2 создаётся файл сессии (`tg_client.session` рядом с этим
скриптом) — дальше `tg_client_fetch.py` пользуется им без повторного входа.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SESSION = os.path.join(HERE, "tg_client")
HASH_FILE = os.path.join(HERE, ".tg_login_hash.json")


def main():
    args = sys.argv[1:]
    if len(args) < 4:
        sys.exit(__doc__)
    step = args[0]
    api_id, api_hash, phone = int(args[1]), args[2], args[3]

    from telethon.sync import TelegramClient

    client = TelegramClient(SESSION, api_id, api_hash)
    client.connect()

    if step == "send":
        sent = client.send_code_request(phone)
        json.dump({"phone": phone, "phone_code_hash": sent.phone_code_hash}, open(HASH_FILE, "w"))
        print("код отправлен в Telegram на %s — введи его следующим шагом" % phone)
        client.disconnect()
        return

    if step == "code":
        if len(args) < 5:
            sys.exit("нужен код: tg_client_login.py code <api_id> <api_hash> <телефон> <код>")
        code = args[4]
        if not os.path.exists(HASH_FILE):
            sys.exit("нет сохранённого запроса кода — сначала шаг 'send'")
        saved = json.load(open(HASH_FILE))
        try:
            client.sign_in(phone=saved["phone"], code=code, phone_code_hash=saved["phone_code_hash"])
        except Exception as e:
            # 2FA (облачный пароль) — отдельный частый случай, даём понятное сообщение
            if "SessionPasswordNeeded" in type(e).__name__:
                sys.exit("на аккаунте включена двухфакторка (облачный пароль) — "
                         "скажи, попрошу пароль отдельным шагом")
            raise
        me = client.get_me()
        print("Вошли как: %s (%s) — сессия сохранена: %s.session" % (me.first_name or "", me.phone or me.username, SESSION))
        os.remove(HASH_FILE)
        client.disconnect()
        return

    if step == "password":
        password = args[4]
        client.sign_in(password=password)
        me = client.get_me()
        print("Вошли как: %s (%s) — сессия сохранена: %s.session" % (me.first_name or "", me.phone or me.username, SESSION))
        if os.path.exists(HASH_FILE):
            os.remove(HASH_FILE)
        client.disconnect()
        return

    sys.exit(__doc__)


if __name__ == "__main__":
    main()
