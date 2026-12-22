"""
Tests du registre / de la connexion / du profil.

Ces tests valident le fonctionnement NORMAL de l'authentification, et passent donc
dans les deux modes (any_client). Les comportements liés aux 3 failles sont testés
séparément dans test_security.py.
"""
from helpers import register_and_login


def test_register_then_login_returns_token(any_client):
    token = register_and_login(any_client, "user_auth1")
    assert token


def test_duplicate_username_is_rejected(any_client):
    any_client.post("/register", json={"username": "dup", "email": "dup@test.com", "password": "pass1234"})
    r = any_client.post("/register", json={"username": "dup", "email": "dup2@test.com", "password": "pass1234"})
    assert r.status_code == 400


def test_wrong_password_is_rejected(any_client):
    any_client.post("/register", json={"username": "wp", "email": "wp@test.com", "password": "pass1234"})
    r = any_client.post("/login", json={"username": "wp", "password": "WRONG-PASSWORD"})
    assert r.status_code == 401


def test_profile_requires_a_token(any_client):
    r = any_client.get("/me")
    assert r.status_code in (401, 403)  # HTTPBearer renvoie 403 si l'en-tête Authorization est absent


def test_profile_returns_current_user_without_password(any_client):
    token = register_and_login(any_client, "user_profile")
    r = any_client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    body = r.json()
    assert body["username"] == "user_profile"
    assert "hashed_password" not in body
    assert "password" not in body
