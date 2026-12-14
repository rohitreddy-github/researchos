from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update

from app.core.security import create_access_token, create_refresh_token
from app.models.token import RefreshToken
from app.models.user import User
from app.services import auth_service


def test_register_rejects_duplicates_whatever_the_case(client):
    body = {"email": "ADA@example.com", "password": "another password"}
    response = client.request("POST", "/auth/register", json=body)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


@pytest.mark.parametrize(
    "body",
    [
        {"email": "not-an-email", "password": "long enough password"},
        {"email": "x@example.com", "password": "short"},
        {"email": "x@example.com", "password": "ü" * 40},  # more than 72 bytes
    ],
)
def test_register_validates_input(client, body):
    response = client.request("POST", "/auth/register", json=body)
    assert response.status_code == 422
    assert response.json()["error"]["details"]


def test_login_is_case_insensitive_and_checks_the_password(client):
    client.email = "Ada@Example.com"
    client.login()
    wrong = {"username": client.email, "password": "wrong"}
    assert client.request("POST", "/auth/login", data=wrong).status_code == 401
    unknown = {"username": "nobody@example.com", "password": "wrong"}
    assert client.request("POST", "/auth/login", data=unknown).status_code == 401


def test_bad_tokens_are_answered_with_401(client):
    # The browser refreshes its session on 401, so nothing else may be returned here.
    expired = create_access_token(client.id, timedelta(seconds=-1))
    for token in ("garbage", expired, create_refresh_token(client.id)):
        client.http.headers["Authorization"] = f"Bearer {token}"
        assert client.request("GET", "/users/me").status_code == 401
    del client.http.headers["Authorization"]
    assert client.request("GET", "/users/me").status_code == 401


def test_refresh_returns_a_new_working_pair(client):
    old = client.tokens
    new = client.post("/auth/refresh", {"refresh_token": old["refresh_token"]})
    assert new["refresh_token"] != old["refresh_token"]
    client.http.headers["Authorization"] = f"Bearer {new['access_token']}"
    assert client.get("/users/me")["email"] == "ada@example.com"
    # An access token is not accepted in place of a refresh token.
    client.post("/auth/refresh", {"refresh_token": new["access_token"]}, expect=401)


def test_two_tabs_may_refresh_at_the_same_time(client):
    body = {"refresh_token": client.tokens["refresh_token"]}
    client.post("/auth/refresh", body)
    client.post("/auth/refresh", body)


def test_reusing_an_old_refresh_token_ends_every_session(client, db):
    stolen = client.tokens["refresh_token"]
    current = client.post("/auth/refresh", {"refresh_token": stolen})
    db.execute(
        update(RefreshToken).values(rotated_at=datetime.now(UTC) - timedelta(hours=1))
    )
    db.execute(
        update(RefreshToken).where(RefreshToken.revoked.is_(False)).values(rotated_at=None)
    )
    db.commit()
    client.post("/auth/refresh", {"refresh_token": stolen}, expect=401)
    client.post("/auth/refresh", {"refresh_token": current["refresh_token"]}, expect=401)


def test_tokens_are_not_stored_in_plain_text(client, db):
    stored = db.query(RefreshToken).one().token
    assert stored != client.tokens["refresh_token"]
    assert len(stored) == 64


def test_logout_and_logout_everywhere(client):
    client.post("/auth/logout", {"refresh_token": client.tokens["refresh_token"]})
    client.post("/auth/refresh", {"refresh_token": client.tokens["refresh_token"]}, 401)
    client.login()
    client.post("/auth/logout-all")
    client.post("/auth/refresh", {"refresh_token": client.tokens["refresh_token"]}, 401)


def test_profile_and_preferences(client, other_client):
    me = client.request("PATCH", "/users/me", 200, json={"full_name": " Ada L. "}).json()
    assert me["full_name"] == "Ada L."
    taken = {"email": other_client.email, "current_password": client.password}
    assert client.request("PATCH", "/users/me", json=taken).status_code == 409
    no_password = {"email": "new@example.com"}
    assert client.request("PATCH", "/users/me", json=no_password).status_code == 400
    # The original API crashed on an explicit null.
    assert client.request("PATCH", "/users/me", json={"email": None}).status_code == 200

    client.request("PUT", "/users/me/preferences", 200, json={"theme": "dark"})
    assert client.get("/users/me")["preferences"]["theme"] == "dark"


def test_change_password(client):
    body = {"current_password": "wrong", "new_password": "a brand new password"}
    client.post("/users/me/password", body, expect=400)
    client.post("/users/me/password", body | {"current_password": client.password})
    client.post("/auth/refresh", {"refresh_token": client.tokens["refresh_token"]}, 401)
    client.password = "a brand new password"
    client.login()


def test_delete_account(client, library, object_storage, db):
    assert len(object_storage.objects) == len(library)
    body = {"confirm": "DELETE", "password": "wrong"}
    assert client.request("DELETE", "/users/me", json=body).status_code == 400
    client.request("DELETE", "/users/me", 204, json=body | {"password": client.password})
    assert db.query(User).count() == 0
    assert object_storage.objects == {}


def test_google_sign_in(client, monkeypatch):
    client.post("/auth/google", {"credential": "x"}, expect=503)  # not configured

    claims = {"sub": "g-1", "email": "new@example.com", "name": "New", "picture": None}
    monkeypatch.setattr(auth_service, "_verify_google_token", lambda _: claims)
    tokens = client.post("/auth/google", {"credential": "x"})
    assert tokens["access_token"]
    client.post("/auth/google", {"credential": "x"})  # the same account again

    # An existing password account is never taken over through its email address.
    claims["sub"], claims["email"] = "g-2", client.email
    client.post("/auth/google", {"credential": "x"}, expect=409)
    assert client.post("/users/me/google", {"credential": "x"})["google_connected"]
    client.post("/auth/google", {"credential": "x"})


def test_admin_area(client, other_client, db):
    assert client.request("GET", "/admin/metrics").status_code == 403
    db.query(User).filter(User.email == client.email).update({"role": "admin"})
    db.commit()
    metrics = client.get("/admin/metrics")
    assert metrics["users"]["total"] == 2
    assert metrics["health"]["database"] == "ok"
    assert metrics["health"]["redis"].startswith("error")

    users = client.get("/admin/users", q="grace")
    assert [u["email"] for u in users["items"]] == ["grace@example.com"]
    path = f"/admin/users/{other_client.id}"
    client.request("PATCH", path, 200, json={"is_active": False})
    assert other_client.request("GET", "/users/me").status_code == 401
    login = {"username": other_client.email, "password": other_client.password}
    assert other_client.request("POST", "/auth/login", data=login).status_code == 403
    own = client.request("PATCH", f"/admin/users/{client.id}", json={"role": "user"})
    assert own.status_code == 409


def test_sign_in_providers(client, monkeypatch):
    from app.core.config import settings

    assert client.get("/auth/providers") == {"google_client_id": None}
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "id.apps.googleusercontent.com")
    found = client.get("/auth/providers")["google_client_id"]
    assert found == "id.apps.googleusercontent.com"
