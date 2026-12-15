import json
import os
import urllib.request

port = os.getenv("PORT", "8090")
with urllib.request.urlopen(f"http://127.0.0.1:{port}/health/live", timeout=2) as response:
    if response.status != 200:
        raise SystemExit(1)
    json.loads(response.read().decode("utf-8"))
