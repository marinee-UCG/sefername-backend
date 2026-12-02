import pytest

from tests.helpers import sign_in,sign_out

def test_register_creates_user(client):
    response=client.post("/auth/register",json={"email":"Sailor@Example.com","password":"secret123"})
    assert response.status_code == 201

    data=response.json()
    assert data["email"] == "sailor@example.com"
    assert "hashed_password" not in data  

def test_register_rejects_taken_email(client):
    client.post("/auth/register",json={"email":"sailor@example.com","password":"secret123"})
    response=client.post("/auth/register",json={"email":"SAILOR@example.com","password":"another123"})

    data=response.json()

    assert response.status_code == 409
    assert data["detail"] == "Email already in use"

def test_login_than_me(client):
    client.post("/auth/register",json={"email":"sailor@example.com","password":"secret123"})
    response=sign_in(client,"sailor@example.com","secret123")

    assert response.status_code == 200

    me=client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "sailor@example.com"

def test_login_fails_the_same_way(client):
    client.post("/auth/register",json={"email":"sailor@example.com","password":"secret123"})
    wrong_password=client.post("/auth/token",data={"username":"sailor@example.com","password":"wrong123"})
    unknown_email=client.post("/auth/token",data={"username":"wrong@example.com","password":"secret123"})

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401

    assert wrong_password.json() == unknown_email.json()

def test_me_requires_login(client):
    response=client.get("/auth/me")
    assert response.status_code == 401

@pytest.mark.parametrize(
    "email,password",
    [
        ("sailor@example.com","short"),
        ("not-an-email","secret123"),
        ("","secret123")
        ]
)
def test_register_rejects_bad_input(client,email,password):
    response=client.post("/auth/register",json={"email":email,"password":password})
    assert response.status_code == 422

def test_logout_ends_session(client):
    client.post("/auth/register",json={"email":"sailor@example.com","password":"secret1234"})
    sign_in(client,"sailor@example.com","secret1234")
    token=client.headers["Authorization"]
    logout=sign_out(client)
    assert logout.status_code == 204
    # The access token of the ended session stops working at once, not when it runs out
    me=client.get("/auth/me",headers={"Authorization":token})
    assert me.status_code == 401


def test_the_web_cookie_door_is_gone(client):
    client.post("/auth/register",json={"email":"sailor@example.com","password":"secret123"})
    for path in ["/auth/login","/auth/refresh","/auth/logout","/auth/google","/auth/apple"]:
        assert client.post(path,data={"username":"sailor@example.com","password":"secret123"}).status_code == 404


def test_an_access_token_in_a_cookie_is_not_accepted(client):
    client.post("/auth/register",json={"email":"sailor@example.com","password":"secret123"})
    token=client.post("/auth/token",data={"username":"sailor@example.com","password":"secret123"}).json()["access_token"]
    client.cookies.set("access_token",token)
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me",headers={"Authorization":f"Bearer {token}"}).status_code == 200


def test_swagger_is_off_unless_turned_on():
    from app.core.config import Settings
    assert Settings.model_fields["docs_enabled"].default is False


def test_a_phone_stays_signed_in_through_a_long_contract_offline(client,db_session):
    # Four months at sea without a connection must not end the session (2026-12-02): 180 days from the
    # sign-in, and again from every refresh
    from datetime import datetime,timedelta,timezone
    from sqlalchemy import select
    from app.models.refresh_token import RefreshToken

    client.post("/auth/register",json={"email":"longhaul@example.com","password":"secret123"})
    sign_in(client,"longhaul@example.com","secret123")
    soon=datetime.now(timezone.utc)+timedelta(days=179)
    assert db_session.scalar(select(RefreshToken.expires_at).order_by(RefreshToken.id.desc()).limit(1)) > soon

    refreshed=client.post("/auth/token/refresh",json={"refresh_token":client.refresh_token})
    assert refreshed.status_code == 200
    assert db_session.scalar(select(RefreshToken.expires_at).order_by(RefreshToken.id.desc()).limit(1)) > soon
