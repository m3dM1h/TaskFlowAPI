"""Petite fonction réutilisée par plusieurs fichiers de tests."""


def register_and_login(client, username: str, password: str = "pass1234") -> str:
    client.post("/register", json={"username": username, "email": f"{username}@test.com", "password": password})
    r = client.post("/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]
