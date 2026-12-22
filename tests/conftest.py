"""
Configuration pytest partagée à tous les fichiers de tests.

On utilise une base PostgreSQL DÉDIÉE aux tests (taskflow_test) pour ne jamais
toucher aux données de développement. Les variables d'environnement doivent être
fixées AVANT le premier `import app...`, car app/database.py crée la connexion
(l'engine SQLAlchemy) dès l'import du module.

`settings` (app/config.py) est un objet Pydantic ordinaire : on peut donc modifier
settings.APP_MODE / settings.JWT_SECRET directement en mémoire, puis appeler
create_app() pour obtenir une application FastAPI construite avec ces valeurs.
C'est ce qui permet de tester le mode vulnérable ET le mode secure dans le même
run de pytest, sans relancer deux process séparés.
"""
import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg2://taskflow:taskflow@localhost:5432/taskflow_test")
os.environ.setdefault("APP_MODE", "vulnerable")
os.environ.setdefault("JWT_SECRET", "secret")

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import Base, engine
from app.main import create_app

STRONG_SECRET = "a" * 32  # respecte l'exigence de longueur minimale du mode secure


@pytest.fixture(autouse=True)
def clean_database():
    """Table vide avant CHAQUE test : les tests ne doivent jamais dépendre les uns des autres."""
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.exec_driver_sql("TRUNCATE tasks, users RESTART IDENTITY CASCADE")
    yield


def _build_client(mode: str, jwt_secret: str) -> TestClient:
    settings.APP_MODE = mode
    settings.JWT_SECRET = jwt_secret
    # raise_server_exceptions=False : par défaut TestClient relève les exceptions non
    # gérées pour faciliter le débogage, ce qui empêche d'observer la vraie réponse
    # HTTP 500 renvoyée par notre gestionnaire d'erreurs. On veut ici tester la RÉPONSE
    # HTTP telle qu'un vrai client la recevrait, pas déboguer l'exception elle-même.
    return TestClient(create_app(), raise_server_exceptions=False)


@pytest.fixture
def vulnerable_client():
    with _build_client("vulnerable", "secret") as client:
        yield client


@pytest.fixture
def secure_client():
    with _build_client("secure", STRONG_SECRET) as client:
        yield client


@pytest.fixture(params=["vulnerable_client", "secure_client"])
def any_client(request):
    """Pour les tests qui doivent être valables dans LES DEUX modes (CRUD normal)."""
    return request.getfixturevalue(request.param)
