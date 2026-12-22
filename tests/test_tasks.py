"""
Tests fonctionnels du CRUD des tâches (comportement NORMAL, dans les deux modes).

Le comportement propre à la faille BOLA (accès à la tâche d'un AUTRE utilisateur)
est testé séparément dans test_security.py : ici on vérifie seulement qu'un
utilisateur peut gérer SES PROPRES tâches correctement.
"""
from helpers import register_and_login


def test_create_and_get_task(any_client):
    token = register_and_login(any_client, "task_user1")
    headers = {"Authorization": f"Bearer {token}"}

    r = any_client.post("/tasks", json={"title": "Faire les courses"}, headers=headers)
    assert r.status_code == 201
    task_id = r.json()["id"]

    r = any_client.get(f"/tasks/{task_id}", headers=headers)
    assert r.status_code == 200
    assert r.json()["title"] == "Faire les courses"


def test_list_tasks_only_shows_my_own(any_client):
    token_owner = register_and_login(any_client, "task_owner")
    token_other = register_and_login(any_client, "task_other")
    any_client.post("/tasks", json={"title": "tâche de owner"}, headers={"Authorization": f"Bearer {token_owner}"})

    r = any_client.get("/tasks", headers={"Authorization": f"Bearer {token_other}"})
    assert r.status_code == 200
    assert r.json() == []  # task_other n'a créé aucune tâche, il ne doit en voir aucune


def test_update_and_delete_my_own_task(any_client):
    token = register_and_login(any_client, "task_update")
    headers = {"Authorization": f"Bearer {token}"}
    task_id = any_client.post("/tasks", json={"title": "v1"}, headers=headers).json()["id"]

    r = any_client.put(f"/tasks/{task_id}", json={"done": True}, headers=headers)
    assert r.status_code == 200
    assert r.json()["done"] is True

    r = any_client.delete(f"/tasks/{task_id}", headers=headers)
    assert r.status_code == 204

    r = any_client.get(f"/tasks/{task_id}", headers=headers)
    assert r.status_code == 404  # bien supprimée


def test_get_nonexistent_task_returns_404(any_client):
    token = register_and_login(any_client, "task_404")
    r = any_client.get("/tasks/999999", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 404
