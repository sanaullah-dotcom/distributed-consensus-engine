#!/bin/bash

echo "===================================="
echo "Distributed Consensus Chaos Testing"
echo "===================================="

sleep 10

echo ""
echo "[1] Crash Leader"
docker stop node5

sleep 10

echo ""
echo "[2] Restart Leader"
docker start node5

sleep 10

echo ""
echo "[3] Network Delay"

docker exec node3 tc qdisc add dev eth0 root netem delay 500ms

sleep 15

docker exec node3 tc qdisc del dev eth0 root netem

echo ""
echo "[4] Packet Loss"

docker exec node2 tc qdisc add dev eth0 root netem loss 30%

sleep 15

docker exec node2 tc qdisc del dev eth0 root netem

echo ""
echo "[5] Temporary Partition"

docker network disconnect bridge node4

sleep 20

docker network connect bridge node4

echo ""
echo "Chaos test complete."