import pytest
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import app, get_cors_origins
from models.battle_models import StartBattleRequest
from services.battle_engine import BATTLE_SESSIONS


client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_sessions():
    BATTLE_SESSIONS.clear()
    yield
    BATTLE_SESSIONS.clear()


def test_start_battle_request_strips_and_normalizes_blank_player_name():
    assert StartBattleRequest().player_name == "Stickman"
    assert StartBattleRequest(player_name="").player_name == "Stickman"
    assert StartBattleRequest(player_name="   ").player_name == "Stickman"
    assert StartBattleRequest(player_name="  Anh Hùng  ").player_name == "Anh Hùng"
    assert StartBattleRequest(player_name=f"  {'a' * 20}  ").player_name == "a" * 20


@pytest.mark.parametrize("invalid_name", ["a" * 21, "x" * 100, None])
def test_start_battle_request_rejects_overlong_or_null_player_name(invalid_name):
    with pytest.raises(ValidationError):
        StartBattleRequest(player_name=invalid_name)


def test_start_battle_endpoint_normalizes_blank_name_and_rejects_overlong_name():
    blank_res = client.post(
        "/api/battle/start",
        json={"player_name": "   ", "character_type": "warrior"},
    )
    assert blank_res.status_code == 200
    assert blank_res.json()["player"]["name"].startswith("Stickman ")

    too_long_res = client.post(
        "/api/battle/start",
        json={"player_name": "a" * 21, "character_type": "warrior"},
    )
    assert too_long_res.status_code == 422


def test_get_cors_origins_parses_env_and_defaults_to_wildcard():
    assert get_cors_origins("") == ["*"]
    assert get_cors_origins("   ,  ") == ["*"]
    assert get_cors_origins("http://localhost:5500, http://127.0.0.1:5500 ") == [
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ]


def test_cors_middleware_disables_credentials_with_wildcard_origin():
    cors_middlewares = [
        middleware
        for middleware in app.user_middleware
        if middleware.cls is CORSMiddleware
    ]
    assert len(cors_middlewares) == 1
    cors_kwargs = cors_middlewares[0].kwargs
    assert cors_kwargs.get("allow_credentials") is False

    response = client.get(
        "/api/health",
        headers={"Origin": "https://untrusted.example"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "*"
    assert response.headers.get("access-control-allow-credentials") is None
