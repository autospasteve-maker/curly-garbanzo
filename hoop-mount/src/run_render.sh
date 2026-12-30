#!/bin/bash
# Resumable full render: finished frames are cached by content, so rerunning skips them.
# run_render.sh <python> <workdir> <last frame> [parallel jobs]
PY=$1; W=$2; LAST=$3; P=${4:-4}; C=60; mkdir -p $W/done
export LP_NUM_THREADS=$(( $(nproc) / P )) OMP_NUM_THREADS=1 PY W LAST C
one(){ s=$1; e=$((s+C-1)); [ $e -gt $LAST ] && e=$LAST; [ -e $W/done/$s ] && exit 0
  $PY render.py $W $W/hq $s-$e 16 5 100 > $W/done/log$s 2>&1 && touch $W/done/$s; }
export -f one
seq 0 $C $LAST | xargs -P $P -I{} bash -c 'one {}'
echo "chunks done: $(ls $W/done | grep -vc log) of $(seq 0 $C $LAST | wc -l)"
