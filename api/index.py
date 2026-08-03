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
  .clock-wrap { text-align: center; padding: 2rem 1rem; }
  h1 {
    letter-spacing: 0.05em;
    text-transform: uppercase;
    font-size: 0.9rem;
    line-height: 1.6;
    color: var(--green);
    text-shadow: 0 0 6px var(--green);
    margin-bottom: 2.5rem;
  }
  .clock {
    position: relative;
    width: min(80vw, 420px);
    height: min(80vw, 420px);
    margin: 0 auto;
    border-radius: 50%;
    background: var(--black);
    border: 6px solid var(--blue);
    box-shadow: 8px 8px 0 var(--blue);
  }
  .label {
    position: absolute;
    width: 96px;
    margin-left: -48px;
    margin-top: -0.8em;
    text-align: center;
    font-size: 0.5rem;
    line-height: 1.4;
    color: var(--green);
    opacity: 0.45;
    transition: opacity 0.4s, text-shadow 0.4s;
  }
  .label.active {
    opacity: 1;
    text-shadow: 0 0 8px var(--green);
  }
  .hand {
    position: absolute;
    top: 50%;
    left: 50%;
    width: 6px;
    height: 28%;
    background: var(--green);
    box-shadow: 0 0 6px var(--green);
    transform-origin: 50% 100%;
    transform: translate(-50%, -100%) rotate(var(--angle, 0deg));
    transition: transform 1.6s cubic-bezier(0.68, -0.4, 0.32, 1.4);
  }
  .avatar {
    position: absolute;
    top: -24px;
    left: 50%;
    transform: translateX(-50%) rotate(calc(-1 * var(--angle, 0deg)));
    transition: transform 1.6s cubic-bezier(0.68, -0.4, 0.32, 1.4);
    width: 48px;
    height: 48px;
    border: 4px solid var(--blue);
    background-color: var(--black);
    background-size: cover;
    background-position: center;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.6rem;
    color: var(--green);
    box-shadow: 3px 3px 0 var(--blue);
  }
  .hub {
    position: absolute;
    top: 50%;
    left: 50%;
    width: 14px;
    height: 14px;
    margin: -7px;
    background: var(--blue);
    box-shadow: 0 0 8px var(--blue);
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
  <div class="clock-wrap">
    <h1>Where's Robbie?</h1>
    <div class="clock" id="clock">
      <div class="hand" id="hand">
        <div class="avatar" id="avatar">RP</div>
      </div>
      <div class="hub"></div>
    </div>
    <div class="status" id="status">Loading&hellip;</div>
  </div>

<script>
  const LOCATIONS = ["Elsewhere", "Home", "Work", "Church", "Coffee shop", "School"];
  const STEP = 360 / LOCATIONS.length;
  const clock = document.getElementById("clock");
  const hand = document.getElementById("hand");
  const avatar = document.getElementById("avatar");
  const statusEl = document.getElementById("status");

  LOCATIONS.forEach((name, i) => {
    const angle = i * STEP;
    const radius = clock.clientWidth ? clock.clientWidth * 0.42 : 160;
    const rad = (angle - 90) * (Math.PI / 180);
    const label = document.createElement("div");
    label.className = "label";
    label.dataset.value = i;
    label.textContent = name;
    label.style.left = `calc(50% + ${Math.cos(rad) * radius}px)`;
    label.style.top = `calc(50% + ${Math.sin(rad) * radius}px)`;
    clock.appendChild(label);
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

  function setActive(value) {
    hand.style.setProperty("--angle", `${value * STEP}deg`);
    document.querySelectorAll(".label").forEach((l) => {
      l.classList.toggle("active", Number(l.dataset.value) === value);
    });
  }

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
