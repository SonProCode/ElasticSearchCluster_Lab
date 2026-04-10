#!/usr/bin/env bash
set -euo pipefail

ES=${ES:-http://localhost:9200}

curl -sS -X PUT "$ES/app-logs-v1" -H 'Content-Type: application/json' -d '{
  "settings": {
    "number_of_shards": 2,
    "number_of_replicas": 2
  },
  "mappings": {
    "properties": {
      "@timestamp": { "type": "date" },
      "service": { "type": "keyword" },
      "level": { "type": "keyword" },
      "message": { "type": "text" },
      "client_ip": { "type": "keyword" },
      "status_code": { "type": "integer" },
      "response_time_ms": { "type": "integer" },
      "request_path": { "type": "keyword" }
    }
  }
}'

echo
echo "[1/2] Adding a new field without changing existing types..."
curl -sS -X PUT "$ES/app-logs-v1/_mapping" -H 'Content-Type: application/json' -d '{
  "properties": {
    "trace_id": { "type": "keyword" }
  }
}'

echo
echo "[2/2] Done. Index app-logs-v1 is ready."
