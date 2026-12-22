#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Озвучка через сервис VoiceGen с подменой адреса: два «родных» IPv4 сервиса провайдер режет, IPv6 из WSL нет,
а любой соседний адрес Cloudflare маршрутизирует по имени домена (SNI). Ключ и адрес — из template/.env.
    python3 ozvuchka_obhod.py <текст.txt> <ШАБЛОН>   → рядом <имя>.mp3 и <имя>.srt"""
import os, socket, sys, time
sys.path.insert(0, os.path.expanduser("~/.claude/skills/news-video/template"))
import ozvuchka as oz

HOST = "api.qw1voicegencore.pro"
IP = os.environ.get("VOICEGEN_IP", "188.114.98.5")
_orig = socket.getaddrinfo
def _gai(host, port, family=0, type=0, proto=0, flags=0):
    if host == HOST or (isinstance(host, str) and (host.endswith("qw1voicegencore.pro") or host.endswith("cloudflarestorage.com"))):
        # только IPv4 и только наш адрес — иначе urllib тянется к IPv6, которого в WSL нет
        print("      → %s через %s" % (host, IP), flush=True)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (IP, port))]
    # все прочие хосты (переадресации на хранилище файлов) — только IPv4: IPv6 из WSL недостижим
    res = _orig(host, port, socket.AF_INET, type, proto, flags)
    print("      → %s = %s" % (host, res[0][4][0]), flush=True)
    return res
socket.getaddrinfo = _gai

src, tpl = sys.argv[1], sys.argv[2]
env = oz.load_env()
text = oz.read_text(src)
t0 = time.time()
audio, subs = oz.synth(text, tpl, env)
base = os.path.splitext(src)[0]
open(base + ".mp3", "wb").write(audio)
open(base + ".srt", "w", encoding="utf-8").write(subs)
print("готово за %d с: %s.mp3 (%d байт), .srt" % (time.time() - t0, os.path.basename(base), len(audio)))
