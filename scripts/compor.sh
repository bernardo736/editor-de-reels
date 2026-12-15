#!/bin/bash
# compor.sh <video_com_cor.mp4> <mascara.mov> <dir_tras|-> <dir_frente|-> <saida.mp4>
# Composicao simples por FFmpeg: video -> texto de tras -> pessoa (mascara) -> texto da frente.
# Sem desfoque nem cor extra no fundo (a cor ja vem no video): nao gera halo em volta da pessoa.
set -e
V="$1"; M="$2"; T="$3"; F="$4"; O="$5"
IN=(-i "$V" -i "$M"); FC="[1:v]format=gray,gblur=sigma=1.2[m];[0:v]split[bg][p];[p][m]alphamerge[pp];"
n=2; base="[bg]"
if [ "$T" != "-" ]; then IN+=(-framerate 30 -i "$T/frame_%06d.png"); FC+="${base}[$n:v]overlay=format=auto[t];[t][pp]overlay=format=auto[b];"; base="[b]"; n=$((n+1));
else FC+="[bg][pp]overlay=format=auto[b];"; base="[b]"; fi
if [ "$F" != "-" ]; then IN+=(-framerate 30 -i "$F/frame_%06d.png"); FC+="${base}[$n:v]overlay=format=auto[o]"; base="[o]";
else FC+="${base}null[o]"; base="[o]"; fi
ffmpeg -v error -y "${IN[@]}" -filter_complex "$FC" -map "$base" -map 0:a? -c:v h264_videotoolbox -b:v 20M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a copy -r 30 -shortest "$O"
