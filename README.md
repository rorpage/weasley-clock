# Weasley Clock

A FastAPI app that tracks a current location, inspired by the Weasley family clock from Harry Potter. An NFC tag at each location (home, work, etc.) triggers a phone automation that POSTs a value to this API, updating the clock. The current location is stored in Upstash Redis and deployed to Vercel.

`GET /` serves a clock face page that polls `/value` every 10 seconds and animates a hand between locations.

## Endpoints

Reading the current location is public. Writing a new location requires an `x-api-token` header matching the `API_TOKEN` environment variable — this is what the NFC/phone automation sends, so the token never has to be exposed to the browser page.

| Method | Path     | Auth required | Description                              |
|--------|----------|---------------|-------------------------------------------|
| GET    | `/`      | No            | Clock face HTML page                       |
| GET    | `/value` | No            | Returns the cached integer                |
| POST   | `/value` | Yes           | Stores an integer, returns saved value    |

### GET /value

Returns the integer currently stored in Redis. No auth required, so the clock page can poll it directly from the browser.

```
curl https://your-app.vercel.app/value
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

## Clock face page

`GET /` renders a static HTML page with a brass clock face. It fetches `/value` every 10 seconds and, when the value changes, animates the hand around to the new location.

The hand's tip shows a Gravatar photo by default (falling back to initials if that fails to load). To override it with a different photo, drop an image at `api/static/face.jpg` — it's served at `/static/face.jpg` and takes priority over the Gravatar image.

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
3. Deploy — Vercel's zero-config FastAPI support detects the `app` in `api/index.py` and routes all traffic to it directly (no rewrites needed).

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
