#!/bin/bash
# Monitor backup until completion (max 60 minutes)

COOKIES="D:/LAN2/cookies.txt"
API_URL="http://127.0.0.1:8000/api/backup/status"
MAX_ITERATIONS=120  # 120 * 30 seconds = 60 minutes
SLEEP_SECONDS=30

echo "Starting backup monitoring at $(date)"
echo "Will check every ${SLEEP_SECONDS} seconds for up to ${MAX_ITERATIONS} iterations (60 minutes)"
echo ""

for ((i=1; i<=MAX_ITERATIONS; i++)); do
    echo "Check #${i} at $(date)"

    # Get status
    response=$(curl -s -X GET "$API_URL" -H "Content-Type: application/json" -b "$COOKIES")

    # Parse status
    status=$(echo "$response" | python -c "import json,sys; data=json.load(sys.stdin); print(data.get('current_job', {}).get('status', 'unknown'))")
    progress=$(echo "$response" | python -c "import json,sys; data=json.load(sys.stdin); print(data.get('current_job', {}).get('progress_percent', 0))")

    echo "Status: $status | Progress: ${progress}%"

    # Check if completed or failed
    if [ "$status" = "completed" ]; then
        echo ""
        echo "Backup COMPLETED at $(date)"
        echo "Full response:"
        echo "$response" | python -m json.tool
        exit 0
    fi

    if [ "$status" = "failed" ]; then
        echo ""
        echo "Backup FAILED at $(date)"
        echo "Full response:"
        echo "$response" | python -m json.tool
        exit 1
    fi

    # Sleep before next check (unless it's the last iteration)
    if [ $i -lt $MAX_ITERATIONS ]; then
        sleep $SLEEP_SECONDS
    fi
done

echo ""
echo "TIMEOUT: Backup did not complete within 60 minutes"
exit 2
