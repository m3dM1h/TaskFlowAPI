"""
Connexion à PostgreSQL avec SQLAlchemy.

- engine : la connexion "physique" à la base.
- SessionLocal : fabrique de sessions (une session = une conversation avec la base).
- get_db : dépendance FastAPI qui ouvre une session par requête et la ferme ensuite.
"""
import time

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(retries: int = 10, delay: float = 2.0) -> None:
    """Crée les tables. Réessaie si PostgreSQL n'est pas encore prêt au démarrage."""
    from app import models  # noqa: F401  (importe les modèles pour les enregistrer)

    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay)
