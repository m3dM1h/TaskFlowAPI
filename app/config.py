"""
Configuration de l'application.

Toutes les valeurs viennent de variables d'environnement (fichier .env.vulnerable
ou .env.secure selon le mode). Le champ APP_MODE est le "interrupteur" qui
décide si l'on démarre la version vulnérable ou la version durcie.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # "vulnerable" ou "secure"
    APP_MODE: str = "vulnerable"

    # Connexion PostgreSQL
    DATABASE_URL: str = "postgresql+psycopg2://taskflow:taskflow@db:5432/taskflow"

    # Secret de signature des JWT
    JWT_SECRET: str = "secret"
    JWT_ALGORITHM: str = "HS256"
    # Durée de vie du token en minutes (ignorée en mode vulnérable)
    JWT_EXPIRE_MINUTES: int = 30

    @property
    def is_vulnerable(self) -> bool:
        return self.APP_MODE.lower() == "vulnerable"


settings = Settings()
