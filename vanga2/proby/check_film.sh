#!/usr/bin/env bash
# check_film.sh <film.mp4> <лист.jpg> — длительность, громкость, чёрные места, лист 1 к/с (как у Верицы)
f="$1"; out="$2"
echo "== ffprobe"; ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of default=nw=1 "$f" | tr '\n' ' '; echo
echo "== loudnorm"; ffmpeg -nostdin -i "$f" -af loudnorm=print_format=summary -f null - 2>&1 | grep -E "Input Integrated|Input True Peak"
echo "== blackdetect >0.3s"; ffmpeg -nostdin -i "$f" -vf blackdetect=d=0.3:pix_th=0.08 -an -f null - 2>&1 | grep black_start | sed 's/.*black_start/black_start/'
echo "== лист"; ffmpeg -nostdin -v error -y -i "$f" -vf "fps=1,scale=384:-1,tile=10x12" -frames:v 1 "$out" && echo "$out"
