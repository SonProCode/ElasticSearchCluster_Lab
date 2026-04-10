#!/usr/bin/env bash
set -euo pipefail

ES=${ES:-http://localhost:9200}

curl -sS -X PUT "$ES/app-logs-v2" -H 'Content-Type: application/json' -d '{
  "settings": {
    "number_of_shards": 2,
    "number_of_replicas": 2
  },
  "mappings": {
    "properties": {
      "@timestamp": { "type": "date" },
      "service": { "type": "keyword" },
      "level": { "type": "keyword" },
      "message": {
        "type": "text",
        "fields": {
          "keyword": { "type": "keyword", "ignore_above": 256 }
        }
      },
      "client_ip": { "type": "ip" },
      "status_code": { "type": "integer" },
      "response_time_ms": { "type": "integer" },
      "request_path": { "type": "keyword" },
      "trace_id": { "type": "keyword" },
      "user_agent": { "type": "keyword" }
    }
  }
}'

echo
echo "Reindexing from app-logs-v1 to app-logs-v2..."
curl -sS -X POST "$ES/_reindex" -H 'Content-Type: application/json' -d '{
  "source": { "index": "app-logs-v1" },
  "dest": { "index": "app-logs-v2" }
}'

echo
echo "Done. app-logs-v2 contains the same data but with a corrected mapping for client_ip."
