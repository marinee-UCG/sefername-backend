from app.core.config import settings
from app.core.rate_limit import MAX_FAILURES_PER_ADDRESS
from app.routers import auth
from app.services.social_auth import SocialAuthError

JUNK = {"id_token": "not-a-token", "nonce": "n" * 32}


def refuse(provider, id_token, nonce):
    raise SocialAuthError("forged")


def test_forged_tokens_are_limited_per_address(client, monkeypatch):
    monkeypatch.setattr(auth, "verify_id_token", refuse)
    for _ in range(MAX_FAILURES_PER_ADDRESS):
        assert client.post("/auth/token/google", json=JUNK).status_code == 401

    blocked = client.post("/auth/token/apple", json=JUNK)
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_a_provider_that_is_off_does_not_count(client, monkeypatch):
    monkeypatch.setattr(settings, "apple_client_ids", [])
    for _ in range(MAX_FAILURES_PER_ADDRESS + 1):
        assert client.post("/auth/token/apple", json=JUNK).status_code == 404
