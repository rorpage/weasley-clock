import os
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("UPSTASH_REDIS_REST_URL", "https://fake.upstash.io")
os.environ.setdefault("UPSTASH_REDIS_REST_TOKEN", "fake-token")
os.environ.setdefault("API_TOKEN", "test-token")

with patch("upstash_redis.Redis", return_value=MagicMock()):
    from api.index import app, redis

client = TestClient(app)
AUTH = {"x-api-token": "test-token"}


def test_get_value_returns_cached_integer():
    redis.get.return_value = "1"
    response = client.get("/value")
    assert response.status_code == 200
    assert response.json() == {"value": 1, "location": "Home"}


def test_get_value_unknown_falls_back_to_elsewhere():
    redis.get.return_value = "42"
    response = client.get("/value")
    assert response.status_code == 200
    assert response.json() == {"value": 42, "location": "Elsewhere"}


def test_get_value_not_found():
    redis.get.return_value = None
    response = client.get("/value")
    assert response.status_code == 404


def test_get_value_does_not_require_a_token():
    redis.get.return_value = "1"
    response = client.get("/value", headers={})
    assert response.status_code == 200


def test_post_value_stores_and_returns_value():
    response = client.post("/value", json={"value": 99}, headers=AUTH)
    assert response.status_code == 200
    assert response.json() == {"value": 99}
    redis.set.assert_called_with("location", 99)


def test_post_value_rejects_non_integer():
    response = client.post("/value", json={"value": "not-an-int"}, headers=AUTH)
    assert response.status_code == 422


def test_post_missing_token_returns_422():
    response = client.post("/value", json={"value": 1})
    assert response.status_code == 422  # missing header


def test_post_invalid_token_returns_401():
    response = client.post("/value", json={"value": 1}, headers={"x-api-token": "wrong"})
    assert response.status_code == 401


def test_index_page_renders():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Where's Robbie?" in response.text
