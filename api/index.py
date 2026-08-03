import os
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from upstash_redis import Redis

app = FastAPI()

BASE_DIR = Path(__file__).parent

# Inlined (rather than read from a template file) so the page can never be
# broken by a deployment that doesn't bundle non-.py files alongside this one.
INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Where's Robbie?</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap" rel="stylesheet">
<style>
  :root {
    --blue: #45b1e8;
    --green: #39ff14;
    --black: #000000;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    min-height: 100%;
    background: var(--black);
    font-family: 'Press Start 2P', monospace;
    color: var(--green);
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .page { text-align: center; padding: 2rem 1rem; }
  h1 {
    letter-spacing: 0.05em;
    text-transform: uppercase;
    font-size: 0.9rem;
    line-height: 1.6;
    color: var(--green);
    margin-bottom: 2.5rem;
  }
  .board {
    display: flex;
    align-items: stretch;
    justify-content: center;
    gap: 22px;
  }
  .meter {
    position: relative;
    width: 56px;
    flex-shrink: 0;
  }
  .avatar {
    position: absolute;
    left: 50%;
    top: 0;
    width: 48px;
    height: 48px;
    border: 6px solid var(--blue);
    background-color: var(--black);
    background-size: cover;
    background-position: center;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.6rem;
    color: var(--green);
    transform: translate(-50%, -50%);
    transition: top 1.2s cubic-bezier(0.68, -0.4, 0.32, 1.4);
  }
  .avatar::after {
    content: "";
    position: absolute;
    top: 50%;
    right: -12px;
    transform: translateY(-50%);
    border-style: solid;
    border-width: 8px 0 8px 12px;
    border-color: transparent transparent transparent var(--blue);
  }
  .grid {
    position: relative;
    display: flex;
    flex-direction: column;
    border: 6px solid var(--blue);
    min-width: 160px;
  }
  .cell {
    display: flex;
    align-items: center;
    padding: 12px 16px;
    border-bottom: 3px solid var(--blue);
    font-size: 0.55rem;
    color: var(--green);
    opacity: 0.4;
    text-align: left;
    transition: opacity 0.4s, background 0.4s, color 0.4s;
  }
  .cell:last-child { border-bottom: none; }
  .cell.active {
    opacity: 1;
    background: var(--green);
    color: var(--black);
  }
  .status {
    margin-top: 2.5rem;
    font-size: 0.55rem;
    line-height: 1.6;
    color: var(--green);
    opacity: 0.75;
  }
</style>
</head>
<body>
  <div class="page">
    <h1>Where's Robbie?</h1>
    <div class="board">
      <div class="meter">
        <div class="avatar" id="avatar">RP</div>
      </div>
      <div class="grid" id="grid"></div>
    </div>
    <div class="status" id="status">Loading&hellip;</div>
  </div>

<script>
  const LOCATIONS = ["Elsewhere", "Home", "Work", "Church", "Coffee shop", "School"];
  const grid = document.getElementById("grid");
  const avatar = document.getElementById("avatar");
  const statusEl = document.getElementById("status");

  const rows = LOCATIONS.map((name, i) => {
    const row = document.createElement("div");
    row.className = "cell";
    row.dataset.value = i;
    row.textContent = name;
    grid.appendChild(row);
    return row;
  });

  // Photo priority: a local override at /static/face.jpg (see README), then
  // Gravatar, then the initials placeholder if neither loads.
  const GRAVATAR_URL = "https://www.gravatar.com/avatar/e79c8805cf236f3f4638f5c6e7725093?s=200&d=404";

  function useImage(url) {
    const img = new Image();
    img.onload = () => {
      avatar.textContent = "";
      avatar.style.backgroundImage = `url(${url})`;
    };
    img.onerror = () => {
      if (url !== GRAVATAR_URL) useImage(GRAVATAR_URL);
    };
    img.src = url;
  }
  useImage("/static/face.jpg");

  let lastValue = null;
  let highlightTimer = null;
  const MOVE_MS = 1200; // matches the avatar's `transition: top` duration

  function setActive(value) {
    rows.forEach((r) => r.classList.remove("active"));
    clearTimeout(highlightTimer);
    const row = rows[value];
    if (!row) return;
    avatar.style.top = `${row.offsetTop + row.offsetHeight / 2}px`;
    highlightTimer = setTimeout(() => row.classList.add("active"), MOVE_MS);
  }
  setActive(0);

  async function poll() {
    try {
      const res = await fetch("/value");
      if (res.status === 404) {
        statusEl.textContent = "No location reported yet";
        return;
      }
      if (!res.ok) throw new Error(`status ${res.status}`);
      const data = await res.json();
      if (data.value !== lastValue) {
        lastValue = data.value;
        setActive(data.value);
      }
      statusEl.textContent = `${data.location} · updated ${new Date().toLocaleTimeString()}`;
    } catch (err) {
      statusEl.textContent = "Unable to reach the clock";
    }
  }

  poll();
  setInterval(poll, 10000);
</script>
</body>
</html>
"""

app.mount("/static", StaticFiles(directory=BASE_DIR / "static", check_dir=False), name="static")

redis = Redis(
    url=os.environ["UPSTASH_REDIS_REST_URL"],
    token=os.environ["UPSTASH_REDIS_REST_TOKEN"],
)

REDIS_KEY = "location"

LOCATIONS = {
    0: "Elsewhere",
    1: "Home",
    2: "Work",
    3: "Church",
    4: "Coffee shop",
    5: "School",
}


def verify_token(_: str = Header(alias="x-api-token")):
    if _ != os.environ["API_TOKEN"]:
        raise HTTPException(status_code=401, detail="Invalid API token")


class ValueBody(BaseModel):
    value: int


@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_HTML


@app.get("/value")
def get_value():
    result = redis.get(REDIS_KEY)
    if result is None:
        raise HTTPException(status_code=404, detail="No value cached")
    value = int(result)
    return {"value": value, "location": LOCATIONS.get(value, "Elsewhere")}


@app.post("/value")
def set_value(body: ValueBody, _: str = Depends(verify_token)):
    redis.set(REDIS_KEY, body.value)
    return {"value": body.value}
