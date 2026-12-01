from app.db.database import SessionLocal
from app.models.user import User
from tests.conftest import auth_headers


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_login_me_and_password_hashing(client):
    r = client.post("/api/auth/register", json={
        "name": "Ayşe Yılmaz", "email": "ayse@example.com", "password": "sifre123"
    })
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert r.json()["access_token"]

    db = SessionLocal()
    user = db.query(User).filter(User.email == "ayse@example.com").first()
    assert user is not None
    assert user.password_hash != "sifre123"
    assert user.password_hash.startswith("$2")
    db.close()

    r = client.post("/api/auth/login", json={"email": "ayse@example.com", "password": "wrong"})
    assert r.status_code == 401

    r = client.post("/api/auth/login", json={"email": "ayse@example.com", "password": "sifre123"})
    assert r.status_code == 200

    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "ayse@example.com"
    assert "password" not in me.json()


def test_protected_routes_require_jwt(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/favorites").status_code == 401
    assert client.get("/api/my-events").status_code == 401
    assert client.get("/api/profile").status_code == 401

    headers = auth_headers(client)
    assert client.get("/api/profile", headers=headers).status_code == 200


def test_logout_endpoint(client):
    r = client.post("/api/auth/logout")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_validation_errors_do_not_echo_password(client):
    r = client.post("/api/auth/register", json={
        "name": "A", "email": "not-an-email", "password": "super-secret-password"
    })
    assert r.status_code == 422
    assert "super-secret-password" not in r.text
    assert r.json()["detail"] == "Geçersiz istek verisi."
