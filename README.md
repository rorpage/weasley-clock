# Weasley Clock

A FastAPI app that tracks a current location, inspired by the Weasley family clock from Harry Potter. An NFC tag at each location (home, work, etc.) triggers a phone automation that POSTs a value to this API, updating the clock. The current location is stored in Upstash Redis and deployed to Vercel.

## Endpoints

All requests require an `x-api-token` header matching the `API_TOKEN` environment variable.

| Method | Path     | Description                              |
|--------|----------|------------------------------------------|
| GET    | `/value` | Returns the cached integer               |
| POST   | `/value` | Stores an integer, returns saved value   |

### GET /value

Returns the integer currently stored in Redis.

```
curl https://your-app.vercel.app/value \
  -H "x-api-token: your-token"
```

**200 OK**
```json
{ "value": 42 }
```

**404 Not Found** — no value has been stored yet.

---

### POST /value

Stores an integer in Redis.

```
curl -X POST https://your-app.vercel.app/value \
  -H "x-api-token: your-token" \
  -H "Content-Type: application/json" \
  -d '{"value": 42}'
```

**200 OK**
```json
{ "value": 42 }
```

## Environment Variables

| Variable                  | Description                        |
|---------------------------|------------------------------------|
| `UPSTASH_REDIS_REST_URL`  | Upstash Redis REST endpoint URL    |
| `UPSTASH_REDIS_REST_TOKEN`| Upstash Redis REST token           |
| `API_TOKEN`               | Token required in `x-api-token` header |

## Deployment

### Vercel

1. Import the repository in Vercel.
2. Add the three environment variables above in **Project Settings > Environment Variables**.
3. Deploy — `vercel.json` routes all traffic to `api/index.py`.

### Local development

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

Then start the dev server (uvicorn will pick up `.env` automatically if you use a tool like `python-dotenv`, otherwise export the vars first):

```bash
export $(grep -v '^#' .env | xargs)
python -m uvicorn api.index:app --reload
```

## Running Tests

```bash
pytest tests/
```
