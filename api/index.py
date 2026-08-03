import os
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from upstash_redis import Redis

app = FastAPI()

BASE_DIR = Path(__file__).parent
INDEX_HTML = (BASE_DIR / "templates" / "index.html").read_text()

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
