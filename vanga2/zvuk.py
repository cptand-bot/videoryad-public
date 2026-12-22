#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Звуковой слой фильма «Верица»: одна тема с вариациями по актам и звук на движении
графики. Кладётся ПОВЕРХ собранного файла (видео копируется, пересводится
только звук).

    python3 zvuk.py <film.mp4> <out.mp4>

Музыка — ЕГО четыре трека из D:\\YouTube\\МЕДИОТЕКА (zvuk/music/*.mp3), ~20% громкости
(−14 дБ), раскладка по актам в AKTY. Звуки — банк ~/.claude/audio-gen/sfx, −20 дБ.
Отрезок фильма: KINO_SCENES="01,02,03,04" (как у sborka.py).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core as C  # noqa: E402

FF = C.ffmpeg()
MUS = os.path.join(HERE, "zvuk", "music")
SFX = os.path.join(HERE, "zvuk", "sfx")

# «Верица»: один трек на хук — «Missing Persons» (Jeremy Blake, его медиатека), тихо
AKTY = [("01", "incoming"), ("09", "tishina"), ("10", "final"), ("12", "missing"), ("14", "tishina"), ("17", "topass"), ("19", "tishina"), ("20", "missing"), ("22", "tishina"), ("23", "missing"), ("25", "tishina"), ("26", "topass"), ("30", "incoming"), ("33", "tishina"), ("35", "missing"), ("38", "tishina"), ("39", "missing"), ("41", "incoming"), ("44", "missing"), ("49", "tishina"), ("50", "missing"), ("53", "topass"), ("57", "final"), ("59", "incoming"), ("61", "tishina"), ("62", "missing"), ("65", "tishina"), ("66", "missing"), ("68", "tishina"), ("69", "missing"), ("71", "topass"), ("72", "tishina"), ("73", "missing"), ("82", "topass"), ("85", "tishina"), ("92", "incoming"), ("97", "tishina"), ("98", "missing"), ("104", "final"), ("105", "topass"), ("109", "tishina"), ("110", "incoming"), ("114", "missing"), ("117", "topass"), ("119", "tishina"), ("120", "missing"), ("122", "topass"), ("128", "tishina"), ("129", "topass"), ("130", "missing"), ("133", "tishina"), ("136", "incoming"), ("143", "missing"), ("146", "tishina"), ("147", "missing"), ("151", "tishina"), ("152", "final"), ("154", "tishina"), ("155", "final")]   # хук — «Inception»-тема тихо; В0 — музыка уходит; финал хука и титр — «Eyes of Glory»
MUSIC_DB = -22.0   # как у Киссинджера после п.62 («музыка еле слышно»)
MEAN = {"missing": -12.4, "final": -12.9, "topass": -13.9, "incoming": -17.2}
SFX_DB = -20.0

# события звука: сцена → [(секунда сцены, звук)] — секунды сцены, с учётом вставки
EVENTS = {
    "01": [(0.15, "rise"), (1.05, "thud")],
    "02": [(1.65, "swoosh"), (4.2, "swoosh"), (4.95, "swoosh"), (5.7, "swoosh"), (6.45, "swoosh"), (7.35, "click"), (10.4, "scribble")],
    "03": [(1.7, "thud"), (3.95, "tick"), (4.2, "tick"), (4.45, "tick"), (4.85, "impact"), (5.85, "click"), (6.75, "whoosh"), (7.0, "pop")],
    "04": [(0.1, "rise"), (4.3, "click"), (6.15, "thud"), (8.45, "thud"), (10.3, "thud")],
    "05": [(1.15, "click"), (2.3, "click"), (3.6, "thud"), (5.6, "typewriter"), (7.1, "typewriter"), (7.45, "rise")],
    "06": [(1.15, "click"), (2.15, "thud"), (3.45, "typewriter"), (5.0, "typewriter"), (5.05, "glitch2"), (6.2, "typewriter")],
    "07": [(0.0, "impact"), (0.05, "glitch"), (1.7, "whoosh"), (5.05, "sparkle"), (5.9, "tick"), (6.3, "tick"), (6.7, "tick"), (7.1, "tick"), (8.0, "click")],
    "08": [(1.15, "typewriter"), (3.0, "thud"), (3.5, "click"), (5.4, "tick"), (5.7, "tick"), (6.0, "tick"), (6.4, "impact"), (6.85, "rise"), (9.2, "thud"), (10.5, "shutter"), (10.6, "thud"), (13.4, "click")],
    "09": [(0.05, "click"), (2.35, "typewriter"), (4.35, "typewriter"), (6.0, "typewriter"), (9.0, "thud")],
    "10": [(0.1, "shutter"), (3.8, "thud"), (5.3, "thud"), (6.25, "impact"), (7.9, "thud"), (8.1, "thud"), (8.35, "thud"), (8.55, "thud"), (11.85, "tick"), (12.0, "tick"), (12.15, "tick"), (12.3, "tick"), (12.85, "tick"), (13.0, "tick"), (13.15, "tick"), (13.3, "tick"), (13.8, "whoosh"), (15.05, "typewriter")],
    "11": [(2.0, "impact"), (2.5, "swoosh"), (3.1, "reveal")],
    "12": [(0.05, "impact"), (0.5, "swoosh"), (1.6, "whoosh"), (3.9, "pop"), (4.5, "tick"), (4.85, "tick"), (5.2, "tick"), (8.0, "thud"), (12.3, "shutter"), (13.7, "scribble"), (14.7, "scribble")],
    "13": [(0.1, "click"), (1.8, "thud"), (4.6, "click"), (6.4, "shutter")],
    "14": [(0.05, "click"), (2.35, "typewriter"), (4.0, "typewriter")],
    "15": [(0.05, "thud"), (1.3, "click"), (3.65, "typewriter"), (5.5, "typewriter")],
    "16": [(0.05, "thud"), (1.3, "click"), (3.65, "typewriter"), (6.0, "typewriter"), (9.9, "typewriter")],
    "17": [(0.3, "tick"), (0.7, "tick"), (1.1, "tick"), (1.45, "impact"), (2.2, "whoosh")],
    "18": [(0.1, "shutter"), (1.5, "thud"), (3.55, "shutter"), (5.9, "shutter"), (7.9, "thud")],
    "19": [(0.05, "click"), (2.35, "typewriter"), (4.8, "typewriter"), (7.4, "typewriter")],
    "20": [(0.2, "rise"), (0.7, "click"), (1.2, "click"), (1.6, "click"), (2.2, "tick"), (3.6, "pop")],
    "21": [(0.2, "rise"), (1.5, "tick"), (4.2, "shutter"), (4.3, "impact"), (5.9, "click")],
    "22": [(0.05, "click"), (3.35, "typewriter"), (4.0, "click"), (6.5, "typewriter")],
    "23": [(0.1, "click"), (1.4, "sparkle"), (3.4, "click"), (4.4, "shutter")],
    "24": [(0.2, "click"), (3.0, "tick"), (7.5, "thud"), (10.4, "reveal"), (11.6, "click"), (15.2, "sparkle"), (17.0, "whoosh"), (19.9, "tick"), (20.2, "tick"), (20.5, "tick"), (21.0, "impact")],
    "25": [(0.1, "click"), (1.5, "click"), (3.85, "typewriter"), (5.3, "typewriter")],
    "26": [(0.1, "thud"), (1.0, "scribble"), (5.6, "shutter"), (7.1, "impact")],
    "27": [(2.2, "rise"), (5.4, "thud"), (10.4, "shutter"), (10.5, "thud"), (13.0, "typewriter"), (15.5, "typewriter"), (16.6, "glitch2")],
    "28": [(1.2, "click"), (2.6, "thud"), (4.3, "scribble"), (6.9, "impact"), (7.1, "thud"), (8.4, "shutter"), (10.1, "reveal")],
    "29": [(0.1, "shutter"), (2.3, "thud"), (3.2, "tick"), (3.5, "tick"), (3.8, "tick"), (4.6, "shutter"), (7.0, "impact")],
    "30": [(0.05, "impact"), (0.5, "swoosh"), (1.6, "shutter"), (6.5, "thud"), (7.6, "thud"), (10.1, "thud"), (11.1, "thud"), (11.9, "thud"), (13.0, "scribble"), (13.2, "scribble"), (13.4, "scribble")],
    "31": [(0.2, "click"), (1.9, "swoosh"), (3.5, "swoosh"), (5.1, "swoosh"), (7.0, "reveal"), (8.4, "click"), (10.2, "click"), (13.1, "click"), (13.9, "click"), (15.1, "click"), (17.0, "click")],
    "32": [(0.2, "click"), (4.2, "thud"), (4.8, "thud"), (5.5, "thud"), (7.7, "shutter"), (9.7, "shutter"), (11.6, "thud")],
    "33": [(0.1, "scribble"), (1.0, "click"), (3.0, "click"), (5.35, "typewriter"), (8.6, "typewriter")],
    "34": [(0.05, "click"), (2.35, "typewriter"), (6.8, "typewriter"), (10.0, "click"), (12.05, "typewriter")],
    "35": [(0.1, "shutter"), (1.5, "thud"), (2.6, "shutter"), (4.6, "shutter"), (5.6, "click"), (6.7, "thud"), (10.0, "cash"), (10.3, "impact")],
    "36": [(0.2, "click"), (1.8, "tick"), (3.4, "thud"), (5.1, "impact"), (6.2, "door"), (7.5, "click")],
    "37": [(0.3, "click"), (2.8, "reveal"), (3.9, "click")],
    "38": [(0.05, "click"), (2.35, "typewriter"), (3.75, "typewriter"), (5.0, "typewriter")],
    "39": [(0.2, "click"), (1.3, "thud"), (2.8, "rise"), (3.6, "click"), (4.0, "impact")],
    "40": [(1.5, "click"), (2.3, "thud"), (3.7, "swoosh"), (6.3, "swoosh"), (8.2, "sparkle"), (9.9, "impact")],
    "41": [(0.05, "impact"), (0.50, "swoosh"), (1.50, "shutter"), (1.70, "click"), (7.60, "click"), (9.40, "typewriter"), (11.40, "typewriter"), (12.79, "impact")],
    "42": [(0.10, "click"), (1.65, "typewriter"), (5.07, "thud")],
    "43": [(0.05, "thud"), (2.75, "shutter"), (4.85, "swoosh"), (7.55, "click")],
    "44": [(0.30, "rise"), (0.60, "click"), (3.68, "click"), (5.80, "reveal"), (6.10, "thud"), (7.38, "click")],
    "45": [(0.20, "click"), (3.67, "typewriter"), (5.51, "shutter"), (5.66, "swoosh"), (6.86, "click"), (7.36, "tick"), (7.66, "tick"), (7.96, "tick"), (11.29, "impact")],
    "46": [(0.05, "shutter"), (0.25, "click"), (5.12, "whoosh"), (5.42, "rise"), (7.12, "shutter"), (8.72, "click"), (11.42, "typewriter"), (14.58, "typewriter")],
    "47": [(1.65, "tick"), (1.95, "tick"), (2.25, "tick"), (2.55, "tick"), (2.85, "impact"), (3.14, "click"), (7.47, "rise"), (8.77, "impact")],
    "48": [(0.10, "shutter"), (0.25, "click"), (0.45, "thud"), (1.85, "swoosh"), (5.55, "whoosh"), (5.85, "rise"), (8.14, "thud"), (9.31, "click")],
    "49": [(1.15, "click"), (4.17, "reveal")],
    "50": [(0.40, "tick"), (0.90, "tick"), (1.40, "tick"), (2.75, "impact"), (4.37, "click"), (5.43, "shutter"), (5.58, "thud")],
    "51": [(0.10, "shutter"), (0.25, "click"), (2.05, "rise"), (2.95, "impact"), (3.63, "click"), (7.80, "typewriter"), (9.60, "typewriter")],
    "52": [(0.10, "shutter"), (1.65, "click"), (7.27, "thud")],
    "53": [(0.05, "impact"), (0.50, "swoosh"), (1.50, "shutter"), (8.80, "thud"), (11.09, "click")],
    "54": [(1.42, "click")],
    "55": [(1.15, "swoosh"), (1.75, "click"), (7.81, "swoosh"), (9.36, "swoosh"), (12.18, "swoosh"), (15.77, "swoosh"), (16.37, "click")],
    "56": [(1.65, "click"), (2.82, "typewriter"), (5.32, "typewriter"), (7.12, "click")],
    "57": [(0.10, "rise"), (1.38, "tick"), (3.41, "impact"), (3.81, "click")],
    "58": [(2.15, "thud"), (3.56, "typewriter"), (6.64, "click"), (9.97, "impact")],
    "59": [(0.05, "impact"), (0.50, "swoosh"), (2.50, "shutter"), (3.17, "thud"), (11.50, "click"), (14.16, "typewriter"), (16.54, "click")],
    "60": [(0.20, "click"), (3.35, "click"), (4.55, "thud")],
    "61": [(0.10, "shutter"), (0.40, "click"), (14.30, "shutter"), (14.50, "click")],
    "62": [(0.00, "typewriter"), (0.10, "click"), (1.44, "typewriter"), (3.21, "typewriter"), (7.18, "typewriter"), (7.98, "impact")],
    "63": [(0.10, "thud"), (2.00, "shutter"), (3.30, "swoosh"), (6.58, "shutter"), (6.88, "click")],
    "64": [(0.20, "click"), (1.50, "thud"), (6.71, "impact"), (7.01, "tick"), (7.21, "tick"), (7.41, "tick")],
    "65": [(0.10, "shutter"), (0.40, "click")],
    "66": [(0.00, "thud"), (0.20, "click"), (1.63, "click"), (2.97, "click"), (3.49, "click"), (4.90, "thud"), (6.16, "thud"), (7.35, "click"), (13.36, "swoosh")],
    "67": [(2.21, "click"), (2.71, "rise"), (4.35, "impact"), (6.50, "impact"), (6.80, "thud")],
    "68": [(0.10, "shutter"), (0.40, "click")],
    "69": [(0.10, "click"), (1.56, "typewriter"), (3.19, "thud"), (4.43, "click"), (5.76, "click")],
    "70": [(0.10, "shutter"), (0.30, "click"), (4.22, "typewriter"), (6.44, "typewriter"), (7.84, "typewriter"), (9.79, "typewriter")],
    "71": [(0.10, "shutter"), (2.00, "thud"), (2.91, "swoosh"), (7.11, "click")],
    "72": [(0.05, "impact"), (0.50, "swoosh"), (2.50, "click"), (2.58, "typewriter"), (4.25, "typewriter"), (5.47, "typewriter")],
    "73": [(1.50, "click"), (2.99, "click"), (7.13, "typewriter"), (8.43, "typewriter"), (9.13, "click")],
    "74": [(0.10, "click"), (4.30, "click"), (9.34, "click"), (9.86, "typewriter"), (11.16, "typewriter")],
    "75": [(1.50, "thud"), (2.72, "click"), (5.58, "swoosh"), (5.98, "tick")],
    "76": [(0.10, "click"), (2.27, "tick"), (3.20, "tick"), (3.92, "tick"), (4.74, "tick"), (5.77, "tick"), (6.80, "tick"), (7.94, "tick")],
    "77": [(1.00, "impact"), (1.37, "glitch"), (3.94, "swoosh")],
    "78": [(0.20, "click"), (4.95, "tick"), (5.59, "tick"), (6.32, "tick"), (7.05, "tick"), (7.86, "tick"), (8.77, "tick"), (9.68, "tick")],
    "79": [(1.00, "impact"), (6.07, "click"), (6.67, "click"), (7.13, "click")],
    "80": [(0.20, "click"), (7.75, "tick"), (9.16, "tick"), (10.56, "tick"), (11.66, "tick"), (13.38, "tick"), (14.08, "tick"), (15.10, "tick")],
    "81": [(1.13, "impact"), (2.70, "click"), (6.59, "click")],
    "82": [(0.20, "rise"), (1.00, "impact"), (1.30, "sparkle"), (2.60, "click"), (7.09, "thud")],
    "83": [(2.55, "click"), (5.67, "glitch2"), (6.92, "click"), (7.63, "click")],
    "84": [(1.46, "glitch"), (2.71, "thud")],
    "85": [(0.30, "typewriter"), (1.40, "typewriter"), (1.71, "click"), (2.50, "click"), (2.95, "click")],
    "86": [(0.10, "click"), (2.75, "typewriter"), (5.81, "typewriter"), (7.01, "thud")],
    "87": [(0.20, "click"), (4.34, "impact"), (7.19, "click"), (7.90, "click"), (8.83, "click"), (10.75, "tick"), (12.17, "tick"), (12.81, "tick")],
    "88": [(0.20, "thud"), (2.92, "typewriter"), (4.12, "typewriter"), (6.36, "click")],
    "89": [(0.00, "click"), (3.89, "typewriter"), (4.28, "typewriter"), (6.24, "shutter"), (6.94, "shutter"), (7.64, "shutter"), (8.44, "impact")],
    "90": [(0.30, "rise"), (2.00, "click"), (4.69, "typewriter"), (5.89, "typewriter"), (8.42, "thud"), (10.13, "click"), (12.03, "glitch2")],
    "91": [(0.20, "rise"), (2.50, "thud")],
    "92": [(0.05, "impact"), (0.10, "glitch"), (0.60, "rise"), (2.50, "click"), (4.46, "click")],
    "93": [(0.00, "thud"), (0.64, "shutter"), (1.14, "click"), (3.12, "click")],
    "94": [(0.00, "swoosh"), (0.10, "click"), (0.90, "swoosh"), (4.78, "swoosh")],
    "95": [(0.20, "click"), (2.52, "click"), (7.38, "click"), (11.22, "thud"), (13.26, "tick"), (14.03, "tick"), (14.88, "tick"), (15.56, "tick")],
    "96": [(0.20, "rise"), (0.30, "click"), (2.36, "thud"), (5.08, "click"), (7.51, "tick"), (8.32, "tick")],
    "97": [(0.10, "shutter"), (0.40, "click")],
    "98": [(3.70, "click"), (5.66, "typewriter"), (6.26, "typewriter"), (8.66, "click")],
    "99": [(0.23, "thud"), (2.28, "swoosh"), (2.48, "impact")],
    "100": [(0.00, "thud"), (0.10, "click"), (3.32, "click")],
    "101": [(0.00, "thud"), (6.41, "click")],
    "102": [(0.00, "thud"), (2.87, "click")],
    "103": [(0.00, "thud"), (2.48, "click")],
    "104": [(0.05, "impact"), (0.10, "glitch"), (2.00, "click"), (9.04, "thud"), (9.96, "swoosh"), (11.17, "swoosh")],
    "105": [(0.10, "shutter"), (3.00, "thud"), (4.09, "whoosh"), (4.39, "click"), (7.31, "impact"), (7.91, "swoosh"), (10.17, "click"), (11.45, "click")],
    "106": [(0.10, "shutter"), (0.30, "click"), (2.64, "click"), (4.25, "click"), (5.17, "thud"), (8.68, "click"), (9.92, "rise"), (11.22, "impact")],
    "107": [(0.05, "thud"), (4.61, "shutter"), (5.11, "thud")],
    "108": [(0.10, "click"), (1.32, "tick"), (2.38, "tick"), (3.57, "click"), (6.88, "tick")],
    "109": [(0.30, "rise"), (4.70, "click"), (5.00, "typewriter"), (6.10, "typewriter")],
    "110": [(2.50, "impact"), (3.00, "swoosh"), (5.00, "thud")],
    "111": [(0.10, "click"), (1.22, "thud"), (2.51, "rise"), (2.71, "tick"), (3.18, "click"), (3.73, "tick"), (5.20, "impact")],
    "112": [(0.10, "click"), (3.59, "impact"), (5.44, "click"), (8.26, "thud"), (11.56, "click"), (14.98, "click"), (21.37, "impact")],
    "113": [(0.10, "click"), (1.54, "shutter"), (6.17, "shutter"), (12.13, "rise"), (12.73, "click"), (18.86, "thud"), (21.17, "click")],
    "114": [(1.20, "click"), (3.02, "shutter"), (5.97, "shutter"), (13.14, "impact")],
    "115": [(0.20, "click"), (3.89, "thud"), (5.92, "thud"), (9.48, "thud")],
    "116": [(1.25, "glitch"), (3.53, "click"), (4.70, "impact")],
    "117": [(0.10, "shutter"), (0.30, "click"), (2.61, "click"), (6.99, "thud"), (7.71, "thud"), (8.72, "click"), (9.52, "click"), (15.51, "click"), (19.13, "swoosh")],
    "118": [(1.50, "thud"), (3.50, "click"), (5.06, "swoosh")],
    "119": [(0.10, "shutter"), (0.40, "click"), (9.00, "shutter")],
    "120": [(0.00, "rise"), (0.20, "click"), (1.20, "impact"), (2.95, "click"), (5.90, "click"), (6.50, "typewriter"), (7.60, "typewriter"), (11.46, "thud")],
    "121": [(1.94, "impact"), (4.74, "click"), (5.62, "thud"), (9.00, "typewriter"), (10.00, "click")],
    "122": [(0.40, "click"), (0.70, "rise"), (1.00, "thud")],
    "123": [(0.10, "click"), (3.12, "impact"), (4.71, "click"), (8.92, "click")],
    "124": [(0.10, "click"), (3.79, "impact"), (7.03, "click")],
    "125": [(0.10, "click"), (0.50, "click"), (3.85, "impact"), (7.38, "click")],
    "126": [(0.10, "click"), (3.12, "click"), (4.84, "impact"), (8.62, "rise"), (9.42, "tick")],
    "127": [(0.10, "click"), (1.29, "impact")],
    "128": [(0.10, "shutter"), (0.30, "click"), (6.28, "click"), (10.42, "thud"), (12.46, "thud")],
    "129": [(1.03, "click"), (2.07, "click"), (4.80, "impact")],
    "130": [(0.30, "rise"), (0.87, "click"), (0.90, "glitch2"), (2.57, "click"), (7.34, "click")],
    "131": [(2.31, "click"), (6.46, "thud"), (11.74, "glitch"), (12.24, "click")],
    "132": [(0.10, "click"), (2.71, "thud"), (4.56, "shutter"), (4.86, "click"), (8.05, "click"), (13.71, "click"), (16.35, "impact")],
    "133": [(0.30, "rise"), (2.17, "click"), (5.08, "click")],
    "134": [(1.00, "typewriter"), (2.70, "typewriter")],
    "135": [(1.50, "thud"), (2.69, "thud"), (3.49, "click"), (7.93, "click"), (13.65, "impact")],
    "136": [(0.05, "impact"), (0.50, "swoosh"), (5.00, "thud"), (7.73, "rise"), (8.53, "tick"), (9.21, "rise"), (10.41, "impact")],
    "137": [(0.00, "rise"), (0.10, "click"), (1.20, "tick"), (1.92, "rise"), (3.12, "tick"), (4.71, "rise"), (5.71, "tick")],
    "138": [(1.50, "rise"), (2.50, "impact"), (3.08, "click"), (5.23, "click"), (6.53, "click"), (10.12, "thud")],
    "139": [(1.66, "click"), (3.25, "shutter"), (6.95, "shutter"), (9.39, "shutter")],
    "140": [(0.00, "impact"), (0.47, "impact"), (0.93, "impact"), (1.40, "click")],
    "141": [(0.10, "click"), (1.57, "shutter"), (6.43, "impact"), (6.82, "thud")],
    "142": [(0.10, "click"), (1.77, "shutter"), (9.31, "click"), (10.01, "shutter"), (12.57, "click"), (13.84, "thud"), (15.70, "click")],
    "143": [(0.30, "click"), (0.70, "scribble"), (1.20, "cash"), (4.31, "typewriter")],
    "144": [(0.00, "thud"), (2.98, "click"), (7.03, "thud"), (11.54, "cash"), (12.53, "scribble"), (13.37, "impact"), (14.44, "thud"), (15.51, "click")],
    "145": [(0.30, "click"), (3.34, "rise"), (5.14, "cash"), (8.22, "thud")],
    "146": [(0.10, "shutter"), (1.65, "click"), (2.54, "shutter"), (2.74, "click"), (4.13, "click")],
    "147": [(0.20, "click"), (2.33, "click"), (4.36, "thud"), (4.93, "thud"), (6.24, "impact")],
    "148": [(0.10, "click"), (3.60, "click"), (7.32, "thud"), (8.06, "swoosh"), (9.95, "cash"), (10.56, "impact")],
    "149": [(0.04, "click"), (2.52, "thud"), (3.88, "impact"), (5.31, "click")],
    "150": [(0.00, "thud"), (0.64, "click"), (3.09, "shutter"), (6.91, "impact")],
    "151": [(0.05, "impact"), (0.10, "glitch"), (0.60, "rise")],
    "152": [(2.69, "click"), (7.21, "click"), (8.21, "tick"), (9.50, "swoosh"), (11.17, "tick"), (11.71, "swoosh"), (12.92, "tick"), (14.78, "thud")],
    "153": [(2.42, "click"), (6.97, "click"), (7.53, "typewriter")],
    "154": [(4.00, "click"), (6.57, "thud"), (7.50, "thud"), (8.35, "click")],
    "155": [(2.00, "rise")],
}


def main():
    src, out = sys.argv[1], sys.argv[2]
    tm = json.load(open(os.path.join(HERE, "timing.json"), encoding="utf-8"))
    scenes = {s["id"]: s for s in tm["scenes"]}
    order = [s["id"] for s in tm["scenes"]]
    only = [x.strip() for x in os.environ.get("KINO_SCENES", "").split(",") if x.strip()]
    if only:
        order = [s for s in order if s in only]
        t_shift = scenes[order[0]]["film_start"]           # отрезок начинается с нуля
        total = scenes[order[-1]]["film_end"] - t_shift
    else:
        t_shift = 0.0
        total = tm["scenes"][-1]["film_end"]
    inputs = ["-i", src]
    filters = []
    mixes = ["[0:a]"]
    n = 1
    # музыка по актам: каждый отрезок — свой вход, подрезан и с фейдами
    bounds = []
    for i, (sid, mood) in enumerate(AKTY):
        t0 = scenes[sid]["film_start"] - t_shift
        t1 = (scenes[AKTY[i + 1][0]]["film_start"] - t_shift) if i + 1 < len(AKTY) else total
        t0, t1 = max(0.0, t0), min(total, t1)
        if t1 - t0 > 1.0:
            bounds.append((t0, t1, mood))
    for t0, t1, mood in bounds:
        path = os.path.join(MUS, mood + ".mp3")
        if not os.path.exists(path):
            continue
        dur = t1 - t0
        gain = MUSIC_DB + (-17.0 - MEAN.get(mood, -17.0))
        inputs += ["-stream_loop", "-1", "-i", path]
        filters.append("[%d:a]atrim=0:%.2f,asetpts=PTS-STARTPTS,afade=t=in:d=1.5,afade=t=out:st=%.2f:d=3.0,"
                       "volume=%.1fdB,adelay=%d|%d,aresample=48000[m%d]"
                       % (n, dur, max(0, dur - 3.0), gain, int(t0 * 1000), int(t0 * 1000), n))
        mixes.append("[m%d]" % n)
        n += 1
    # звуки на движении
    for sid in order:
        for when, snd in EVENTS.get(sid, []):
            path = os.path.join(SFX, snd + ".mp3")
            if not os.path.exists(path):
                continue
            rel = when if isinstance(when, (int, float)) else C.cue(sid, when, None)
            if rel is None:
                continue
            t = scenes[sid]["film_start"] - t_shift + rel
            inputs += ["-i", path]
            filters.append("[%d:a]volume=%.1fdB,adelay=%d|%d,aresample=48000[s%d]" % (n, SFX_DB, int(t * 1000), int(t * 1000), n))
            mixes.append("[s%d]" % n)
            n += 1
    fc = ";".join(filters + ["%samix=inputs=%d:normalize=0:duration=first[aout]" % ("".join(mixes), len(mixes))])
    cmd = [FF, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"] + inputs + \
          ["-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("звук положен:", out, "· входов", n)


if __name__ == "__main__":
    main()
