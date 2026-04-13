# CLAUDE.md

## Project

A "Weasley Clock" — tracks the user's current location (home, work, etc.) via NFC tag scans. Each NFC tag triggers a phone automation that POSTs a location value to this API. The current location integer is stored in Upstash Redis under the key `location`. Deployed to Vercel; all routes rewritten to `api/index.py` via `vercel.json`.

## Running locally

```bash
pip install -r requirements.txt
export UPSTASH_REDIS_REST_URL="https://..."
export UPSTASH_REDIS_REST_TOKEN="..."
export API_TOKEN="your-token"
python -m uvicorn api.index:app --reload
```

## Running tests

```bash
pip install pytest httpx
pytest tests/
```

## Testing notes

`upstash_redis.Redis` is patched at import time in `tests/test_api.py` because the module-level `Redis(...)` call in `api/index.py` executes on import and requires live credentials. The mock is applied before the import so no real connection is attempted.

## Required environment variables

| Variable | Purpose |
|---|---|
| `UPSTASH_REDIS_REST_URL` | Upstash Redis endpoint |
| `UPSTASH_REDIS_REST_TOKEN` | Upstash Redis auth token |
| `API_TOKEN` | Value expected in `x-api-token` request header |
