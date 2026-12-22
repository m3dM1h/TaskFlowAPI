"""
Tests de sécurité : vérifient explicitement la DIFFÉRENCE de comportement entre le
mode vulnérable et le mode secure, pour chacune des 3 failles du projet.

Contrairement à test_auth.py / test_tasks.py, ici on utilise directement
vulnerable_client ou secure_client (jamais any_client), car on veut justement
constater une différence entre les deux.
"""
import jwt

from helpers import register_and_login

# ---------------------------------------------------------------------------
# A1 - BOLA (Broken Object Level Authorization)
# ---------------------------------------------------------------------------


def test_bola_vulnerable_mode_leaks_another_users_task(vulnerable_client):
    token_alice = register_and_login(vulnerable_client, "bola_alice")
    token_bob = register_and_login(vulnerable_client, "bola_bob")
    task_id = vulnerable_client.post(
        "/tasks", json={"title": "secret d'alice"}, headers={"Authorization": f"Bearer {token_alice}"}
    ).json()["id"]

    r = vulnerable_client.get(f"/tasks/{task_id}", headers={"Authorization": f"Bearer {token_bob}"})
    assert r.status_code == 200  # FAILLE : bob peut lire la tâche d'alice


def test_bola_is_fixed_in_secure_mode(secure_client):
    token_alice = register_and_login(secure_client, "bola_alice2")
    token_bob = register_and_login(secure_client, "bola_bob2")
    task_id = secure_client.post(
        "/tasks", json={"title": "secret d'alice"}, headers={"Authorization": f"Bearer {token_alice}"}
    ).json()["id"]

    r = secure_client.get(f"/tasks/{task_id}", headers={"Authorization": f"Bearer {token_bob}"})
    assert r.status_code == 404  # CORRIGÉ : bob n'a plus accès


# ---------------------------------------------------------------------------
# A2 - Broken Authentication (JWT sans expiration / secret faible)
# ---------------------------------------------------------------------------


def test_vulnerable_mode_token_never_expires(vulnerable_client):
    token = register_and_login(vulnerable_client, "auth_vuln")
    payload = jwt.decode(token, options={"verify_signature": False})
    assert "exp" not in payload  # FAILLE : pas d'expiration


def test_secure_mode_token_has_expiration(secure_client):
    token = register_and_login(secure_client, "auth_sec")
    payload = jwt.decode(token, options={"verify_signature": False})
    assert "exp" in payload  # CORRIGÉ : expiration présente


def test_vulnerable_mode_accepts_a_forged_token(vulnerable_client):
    register_and_login(vulnerable_client, "someone")  # garantit qu'un compte id=1 existe
    # Le secret "secret" est celui de .env.vulnerable : un attaquant n'a même pas besoin
    # de le deviner, il est visible dans le dépôt (et de toute façon trivial à deviner).
    forged = jwt.encode({"sub": "1"}, "secret", algorithm="HS256")
    r = vulnerable_client.get("/me", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 200  # FAILLE : token forgé accepté


def test_secure_mode_rejects_a_forged_token(secure_client):
    register_and_login(secure_client, "someone")  # garantit qu'un compte id=1 existe
    forged = jwt.encode({"sub": "1"}, "secret", algorithm="HS256")  # mauvais secret (deviné)
    r = secure_client.get("/me", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401  # CORRIGÉ : signature invalide avec le vrai secret


def test_secure_mode_refuses_to_start_with_a_weak_secret():
    """
    check_secret_strength() est appelée au démarrage (lifespan). On la teste ici
    directement plutôt que de démarrer un serveur complet avec un secret faible.
    """
    import pytest

    from app.auth import check_secret_strength
    from app.config import settings

    previous_mode, previous_secret = settings.APP_MODE, settings.JWT_SECRET
    settings.APP_MODE, settings.JWT_SECRET = "secure", "secret"
    try:
        with pytest.raises(RuntimeError):
            check_secret_strength()
    finally:
        settings.APP_MODE, settings.JWT_SECRET = previous_mode, previous_secret


# ---------------------------------------------------------------------------
# A3 - Security Misconfiguration (Swagger exposé + stack trace)
# ---------------------------------------------------------------------------


def test_docs_are_exposed_in_vulnerable_mode(vulnerable_client):
    assert vulnerable_client.get("/docs").status_code == 200
    assert vulnerable_client.get("/openapi.json").status_code == 200


def test_docs_are_disabled_in_secure_mode(secure_client):
    assert secure_client.get("/docs").status_code == 404
    assert secure_client.get("/openapi.json").status_code == 404


def test_stack_trace_leaked_in_vulnerable_mode(vulnerable_client):
    token = register_and_login(vulnerable_client, "misconf_vuln")
    r = vulnerable_client.post(
        "/tasks",
        json={"title": "x", "description": "bad\u0000byte"},  # provoque une erreur PostgreSQL
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 500
    assert "traceback" in r.json()  # FAILLE : la stack trace est renvoyée au client


def test_stack_trace_hidden_in_secure_mode(secure_client):
    token = register_and_login(secure_client, "misconf_sec")
    r = secure_client.post(
        "/tasks",
        json={"title": "x", "description": "bad\u0000byte"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 500
    body = r.json()
    assert "traceback" not in body and "message" not in body  # CORRIGÉ : message générique
    assert "incident_id" in body
