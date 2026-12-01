#!/bin/sh
# M5 targeted subset (NOT a complete cycle): the 70 stride-20 states where the archived node-contact
# model (evening_20261129) gave gap < 0.5 mm or did not converge.  Stride-40 states run first in each shard
# so an interrupted run still covers the subset evenly.  Checkpointed: rerun resumes.
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
FIRST="580 620 660 700 740 780 820 860 900 940 980 1020 1060 1100 1140 1180 1220 1460 1500 1540 1580 1620 1660 1700 1740 1780 1820 1860 1900 1940 1980 2020 2060 2100 2140"
SECOND="600 640 680 720 760 800 840 880 920 960 1000 1040 1080 1120 1160 1200 1240 1480 1520 1560 1600 1640 1680 1720 1760 1800 1840 1880 1920 1960 2000 2040 2080 2120 2820"
ALL="$FIRST $SECOND"
for i in 0 1 2 3; do
  S=$(echo $ALL | tr ' ' '\n' | awk -v i=$i 'NR%4==i' | tr '\n' ' ')
  nohup nice -n 19 timeout ${BUDGET:-3000} python3.13 edge_contact.py --module M5 --steps $S --out results/yaw_subset_shard${i}of4.jsonl > results/yaw_subset_shard${i}.log 2>&1 &
done
wait
