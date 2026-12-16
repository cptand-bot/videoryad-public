# -*- coding: utf-8 -*-
"""Звуковые события движка строятся САМИ из планов сцен (scenes.PLANY), руками не пишутся.
Сцена → [(секунда сцены, имя звука из zvuk/sfx)]. Правила — ПЕРВАЯ-МИНУТА-РАЗБОР-ОБРАЗЦА.md §4:
impact на каждой смене плана, серии под серии в картинке (click/tick/scribble/pop/typewriter/cash),
rise перед раскрытием, thud под вердикт, ding под обещание."""
import scenes as _S

EVENTS = {}
for _sid, _lst in _S.PLANY.items():
    seen = set()
    out = []
    for t, name in sorted(_lst):
        key = (round(t, 2), name)
        if key in seen:
            continue
        seen.add(key)
        out.append((round(max(0.0, t), 3), name))
    EVENTS[_sid] = out
