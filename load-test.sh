#!/bin/bash

API_URL="http://localhost:8080/api/data"

echo "Starting load test..."

# Heavy traffic for FREE tier
(
for i in {1..500}; do
curl -s -o /dev/null -w "FREE -> %{http_code}\n" \
-H "X-Tenant-Tier: free" \
$API_URL &
done
wait
) &

# Moderate traffic for PRO tier
(
for i in {1..50}; do
curl -s -o /dev/null -w "PRO -> %{http_code}\n" \
-H "X-Tenant-Tier: pro" \
$API_URL
sleep 0.2
done
) &

# Moderate traffic for ENTERPRISE tier
(
for i in {1..50}; do
curl -s -o /dev/null -w "ENTERPRISE -> %{http_code}\n" \
-H "X-Tenant-Tier: enterprise" \
$API_URL
sleep 0.2
done
) &

wait

echo "Load test finished."