import pytest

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
    response=client.post("/auth/login",data={"username":"sailor@example.com","password":"secret123"})

    assert response.status_code == 204

    me=client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "sailor@example.com"

def test_login_fails_the_same_way(client):
    client.post("/auth/register",json={"email":"sailor@example.com","password":"secret123"})
    wrong_password=client.post("/auth/login",data={"username":"sailor@example.com","password":"wrong123"})
    unknown_email=client.post("/auth/login",data={"username":"wrong@example.com","password":"secret123"})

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
    client.post("/auth/login",data={"username":"sailor@example.com","password":"secret1234"})
    logout=client.post("/auth/logout")
    assert logout.status_code == 204
    me=client.get("/auth/me")
    assert me.status_code == 401