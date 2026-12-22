# TaskFlowAPI

Mohammed Miliyahe (GDNC2, ENSA Fès)
Module : Développement d'applications sécurisées avec Python, Pr. Mohammed Airaj

Pour ce projet, j'ai choisi le sujet 1, « API Security Essentials ». J'ai fait une petite API de gestion de tâches (FastAPI + PostgreSQL) où chaque utilisateur gère ses propres tâches. J'y ai mis volontairement 3 failles, je les exploite avec des scripts Python, puis je les corrige.

Je n'ai pas fait deux versions du code : c'est la variable `APP_MODE` (`vulnerable` ou `secure`) qui change le comportement. Comme ça, on compare vraiment avant et après sur la même application.

## Les 3 failles

1. **BOLA** : en mode vulnérable, je peux lire, modifier ou supprimer la tâche d'un autre utilisateur juste en changeant l'id. Correction : je vérifie aussi le propriétaire, sinon l'API répond 404.
2. **Authentification cassée** : le secret JWT est `secret` et les tokens n'expirent jamais. Correction : un secret aléatoire d'au moins 32 caractères et une expiration de 30 minutes.
3. **Mauvaise configuration** : `/docs` est accessible et les erreurs 500 affichent toute la stack trace. Correction : documentation désactivée et message d'erreur générique (le détail reste dans les logs).

## Organisation

- `app/` : le code de l'API
- `exploits/` : un script d'attaque par faille
- `tests/` : les tests pytest

## Lancer le projet

Il faut Docker. L'API tourne ensuite sur http://localhost:8000.

Version vulnérable :

    docker compose up --build

Version sécurisée (j'arrête d'abord l'autre et je génère le fichier `.env.secure`) :

    docker compose down -v
    python make_secure_env.py
    ENV_FILE=.env.secure docker compose up --build

Sous Windows (PowerShell), la dernière ligne devient :

    $env:ENV_FILE=".env.secure"; docker compose up --build

Pour revenir ensuite à la version vulnérable dans le même terminal, il faut faire `Remove-Item Env:ENV_FILE`.

## Tester les attaques

Pendant que l'API tourne, dans un autre terminal :

    pip install requests pyjwt
    python exploits/exploit_bola.py
    python exploits/exploit_auth.py
    python exploits/exploit_misconfiguration.py

En mode vulnérable les attaques réussissent, en mode sécurisé elles doivent échouer.

## Lancer les tests

Les tests utilisent une base PostgreSQL séparée sur le port 5432. On peut la créer avec Docker :

    docker run --name taskflow-test -e POSTGRES_USER=taskflow -e POSTGRES_PASSWORD=taskflow -e POSTGRES_DB=taskflow_test -p 5432:5432 -d postgres:16-alpine
    pip install -r requirements.txt
    pytest tests/ -v
