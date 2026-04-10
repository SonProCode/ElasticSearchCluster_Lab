#!/usr/bin/env python3
import json
import os
import random
import time
import urllib.request
from datetime import datetime, timezone

ES_URL = os.getenv("ES_URL", "http://es01:9200").rstrip("/")
INDEX_NAME = os.getenv("INDEX_NAME", "app-logs-v1")
LOG_FILE = os.getenv("LOG_FILE", "/logs/app.log")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "25"))
FLUSH_INTERVAL = float(os.getenv("FLUSH_INTERVAL", "1"))

LEVELS = ["DEBUG", "INFO", "WARN", "ERROR"]
SERVICES = ["gateway", "auth", "checkout", "search", "worker"]
PATHS = ["/api/login", "/api/search", "/api/orders", "/api/cart", "/api/health"]
MESSAGES = {
    "DEBUG": ["cache warmup", "trace enabled", "request inspected"],
    "INFO": ["request processed", "job completed", "session created"],
    "WARN": ["retrying upstream", "slow response detected", "partial timeout"],
    "ERROR": ["upstream failed", "database timeout", "request aborted"],
}

def iso_now():
    return datetime.now(timezone.utc).isoformat()

def rand_ip():
    return ".".join(str(random.randint(1, 254)) for _ in range(4))

def rand_trace():
    return "".join(random.choice("0123456789abcdef") for _ in range(16))

def make_event():
    level = random.choices(LEVELS, weights=[1, 6, 2, 1], k=1)[0]
    service = random.choice(SERVICES)
    path = random.choice(PATHS)
    status = random.choices([200, 201, 204, 400, 401, 404, 429, 500], weights=[35, 5, 5, 8, 5, 12, 5, 25], k=1)[0]
    return {
        "@timestamp": iso_now(),
        "service": service,
        "level": level,
        "message": random.choice(MESSAGES[level]),
        "client_ip": rand_ip(),
        "status_code": status,
        "response_time_ms": random.randint(5, 1200),
        "request_path": path,
        "trace_id": rand_trace(),
    }

def wait_for_es():
    while True:
        try:
            with urllib.request.urlopen(f"{ES_URL}/_cluster/health", timeout=3) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(2)

def index_exists():
    try:
        req = urllib.request.Request(f"{ES_URL}/{INDEX_NAME}", method="HEAD")
        with urllib.request.urlopen(req, timeout=3) as resp:
            return resp.status == 200
    except Exception:
        return False

def ensure_file_dir():
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

def bulk_index(events):
    lines = []
    for event in events:
        lines.append('{"index":{}}')
        lines.append(json.dumps(event, ensure_ascii=False))
    payload = "\n".join(lines) + "\n"
    req = urllib.request.Request(
        f"{ES_URL}/{INDEX_NAME}/_bulk",
        data=payload.encode("utf-8"),
        headers={"Content-Type": "application/x-ndjson"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status >= 300:
            raise RuntimeError(resp.read().decode("utf-8", errors="ignore"))

def main():
    wait_for_es()
    ensure_file_dir()
    batch = []
    while True:
        if not index_exists():
            time.sleep(2)
            continue

        event = make_event()
        batch.append(event)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

        if len(batch) >= BATCH_SIZE:
            try:
                bulk_index(batch)
                batch.clear()
            except Exception as e:
                print(f"[log-generator] bulk index failed: {e}", flush=True)
                time.sleep(2)

        time.sleep(FLUSH_INTERVAL)

if __name__ == "__main__":
    main()
