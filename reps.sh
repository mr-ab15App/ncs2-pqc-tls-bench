#!/bin/bash
cd "$(dirname "$0")"
for R in 1 2 3 4 5; do
  for P in "P0 0 0 1000" "P1 2 100 200" "P2 50 10 100" "P3 200 1 50"; do set -- $P
    while read L C G; do ./run.sh ${L}_$1 $C $G $2 $3 $4 > /dev/null; done < configs.txt
  done
  mkdir -p results/reps/r$R && mv results/cli_* results/srv_* results/reps/r$R/
  echo "rep $R done $(date +%T)" >> results/reps.log
done
