# CLAUDE.md

## Project

A "Weasley Clock" — tracks the user's current location (home, work, etc.) via NFC tag scans. Each NFC tag triggers a phone automation that POSTs a location value to this API. The current location integer is stored in Upstash Redis under the key `location`. Deployed to Vercel using its zero-config FastAPI support (Vercel auto-detects the `app` in `api/index.py` and routes all paths to it directly). `vercel.json` must NOT contain a catch-all rewrite to a fixed destination like `/api/index` — as of Vercel's "backend framework projects" routing change, requests are dispatched using the rewritten *destination* path rather than the original path, so a fixed-destination rewrite makes every request arrive at the same literal path and 404 against all real routes. `vercel.json` only needs `functions."api/index.py".includeFiles` to bundle `api/static/**`.

`GET /` serves a clock-face HTML page that polls `GET /value` every 10s and animates a hand between locations. The page markup is inlined as a string constant in `api/index.py` (not read from a template file) because Vercel's Python builder doesn't bundle non-`.py` files sitting next to the entrypoint unless told to — reading it from disk previously crashed the import and made every route 404. `GET /value` is intentionally unauthenticated (no `x-api-token` needed) so the browser page can poll it directly without embedding the secret client-side; only `POST /value` (used by the NFC automation) requires the token. The clock hand's avatar defaults to a hardcoded Gravatar image URL (`https://www.gravatar.com/avatar/<md5-hash>`) baked into the page — the hash is a one-way digest of an email, not the email itself, computed once out-of-band, so no email address appears anywhere in the repo. `api/static/face.jpg` (mounted at `/static`; `vercel.json` has `functions."api/index.py".includeFiles` set to `api/static/**` so it actually gets deployed) overrides the Gravatar image if present, falling back further to an initials placeholder if neither loads.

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
