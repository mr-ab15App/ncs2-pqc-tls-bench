#!/bin/bash
# run.sh <label> <certdir> <groups> <rtt_ms> <rate_mbit> <n>
L=$1; C=certs/$2; G=$3; RTT=$4; R=$5; N=$6
mkdir -p results
./bench s 4433 $C/chain.pem $C/leaf.key $G $N > results/srv_$L.txt &
SP=$!; sleep 0.3
PORT=4433
if [ "$RTT" != "0" ] || [ "$R" != "0" ]; then python3 -I linkemu.py 5544 4433 $RTT $R > /dev/null & PP=$!; sleep 0.5; PORT=5544; fi
./bench c 127.0.0.1 $PORT $G $C/root.crt $N results/cli_$L.csv
wait $SP; [ -n "$PP" ] && kill $PP 2>/dev/null; wait 2>/dev/null
cat results/srv_$L.txt | tail -1
