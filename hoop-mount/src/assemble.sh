#!/bin/bash
# assemble.sh <python> <workdir> <last frame> <out.mp4>
PY=$1; W=$2; LAST=$3; OUT=$4; C=100; mkdir -p $W/seg; export PY W LAST C
one(){ s=$(printf %05d $1); e=$(($1+C-1)); [ $e -gt $LAST ] && e=$LAST; $PY assemble.py $W $W/hq $1 $e $W/seg/$s.mp4 2>&1 | grep -E "Error" && exit 1; true; }
export -f one; rm -f $W/seg/*.mp4; seq 0 $C $LAST | xargs -P $(nproc) -I{} bash -c 'one {}'
for f in $W/seg/*.mp4; do echo "file '$f'"; done > $W/seg/list.txt
ffmpeg -v error -y -f concat -safe 0 -i $W/seg/list.txt -i $W/narration.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-16:TP=-1.5 -ar 48000 -c:a aac -b:a 160k -movflags +faststart $OUT
