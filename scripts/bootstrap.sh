#!/usr/bin/env bash
set -euo pipefail

ES=${ES:-http://localhost:9200}

echo "Waiting for Elasticsearch..."
until curl -s "$ES/_cluster/health" >/dev/null; do
  sleep 2
done

echo "Creating v1 index..."
bash "$(dirname "$0")/create-v1.sh"

echo "You can now start the log-generator service or use Kibana Discover on index pattern app-logs-*."
