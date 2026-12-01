import jwt

from app.core.config import get_settings


def test_register_login_and_me(client):
    creds = {"email": "Ada@Example.com", "password": "correct-horse"}
    assert client.post("/api/auth/register", json=creds).status_code == 201

    token = client.post("/api/auth/login", json=creds).json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert me.status_code == 200
    assert me.json()["email"] == "ada@example.com"


def test_duplicate_email_is_rejected_case_insensitively(client):
    client.post("/api/auth/register", json={"email": "a@b.co", "password": "password1"})
    res = client.post("/api/auth/register", json={"email": "A@B.co", "password": "password2"})
    assert res.status_code == 409


def test_wrong_password_and_unknown_user_get_the_same_error(client):
    client.post("/api/auth/register", json={"email": "a@b.co", "password": "password1"})
    wrong = client.post("/api/auth/login", json={"email": "a@b.co", "password": "password2"})
    unknown = client.post("/api/auth/login", json={"email": "x@b.co", "password": "password1"})

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_short_passwords_are_rejected(client):
    res = client.post("/api/auth/register", json={"email": "a@b.co", "password": "short"})
    assert res.status_code == 422


def test_protected_routes_require_a_valid_token(client):
    assert client.get("/api/conversations").status_code == 401
    bad = {"Authorization": "Bearer not-a-jwt"}
    assert client.get("/api/conversations", headers=bad).status_code == 401


def test_tokens_signed_with_another_secret_are_rejected(client, auth_headers):
    auth_headers()
    forged = jwt.encode(
        {"sub": "x", "type": "access"}, "attacker-secret-that-is-long-enough!!", algorithm="HS256"
    )
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert res.status_code == 401
    assert get_settings().jwt_secret != "attacker-secret-that-is-long-enough!!"
