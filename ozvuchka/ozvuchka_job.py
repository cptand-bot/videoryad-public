#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Облачное задание озвучки: python3 ozvuchka_job.py <текст.txt> <шаблон> <папка-выхода>
Ключ и адрес сервиса — из окружения (VOICEGEN_API_KEY, VOICEGEN_API_URL — GitHub Secrets).
Сам транспорт — ozvuchka_lib.synth (копия template/ozvuchka.py из скилла news-video)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ozvuchka_lib as oz  # noqa: E402

src, tpl, out = sys.argv[1], sys.argv[2], sys.argv[3]
env = {k: os.environ.get(k, "") for k in ("VOICEGEN_API_KEY", "VOICEGEN_API_URL")}
text = open(src, encoding="utf-8").read()
audio, subs = oz.synth(text, tpl, env)
base = os.path.splitext(os.path.basename(src))[0]
os.makedirs(out, exist_ok=True)
open(os.path.join(out, base + ".mp3"), "wb").write(audio)
open(os.path.join(out, base + ".srt"), "w", encoding="utf-8").write(subs)
print("готово:", base, len(audio), "байт")
