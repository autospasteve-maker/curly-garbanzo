#!/bin/bash
# draft.sh <python> <workdir> <last frame>: quick low-res render of every 6th frame
PY=$1; W=$2; LAST=$3; C=300; mkdir -p $W/lo $W/dlog; export PY W LAST C DRAFT=1 LP_NUM_THREADS=2 OMP_NUM_THREADS=1
one(){ e=$(($1+C-6)); [ $e -gt $LAST ] && e=$LAST; $PY render.py $W $W/lo $1-$e:6 2 2 50 > $W/dlog/$1 2>&1; }
export -f one; seq 0 $C $LAST | xargs -P 3 -I{} bash -c 'one {}'
