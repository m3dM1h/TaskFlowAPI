"""
Authentification : hachage des mots de passe + JWT.

Un JWT (JSON Web Token) est une chaîne en 3 parties : header.payload.signature
  - payload : les infos ("claims"), ex. {"sub": "3", "exp": 1767000000}
  - signature : HMAC-SHA256(header.payload, JWT_SECRET)
Le serveur ne stocke rien : il vérifie juste que la signature est valide avec son secret.
Donc : qui connaît le secret peut fabriquer n'importe quel token valide.

Différences entre les deux modes (APP_MODE) :
  vulnerable : secret faible (venant de .env), AUCUN claim "exp" -> token valable à vie
  secure     : secret fort exigé, claim "exp" obligatoire et vérifié
"""
from datetime import datetime, timedelta, timezone

import jwt  # bibliothèque PyJWT
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

# bcrypt : hachage lent et salé, adapté aux mots de passe (utilisé dans les 2 modes)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def check_secret_strength() -> None:
    """En mode secure, refuse de démarrer avec un secret trop faible."""
    if not settings.is_vulnerable and len(settings.JWT_SECRET) < 32:
        raise RuntimeError(
            "JWT_SECRET trop court : 32 caractères minimum en mode secure "
            "(générez-en un avec : python -c \"import secrets; print(secrets.token_hex(32))\")"
        )


def create_access_token(user_id: int) -> str:
    payload = {"sub": str(user_id)}
    if not settings.is_vulnerable:
        # CORRECTION A2 : le token expire
        payload["exp"] = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    # VULNÉRABLE : pas de "exp" -> le token ne expire jamais
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    # On impose l'algorithme attendu (évite les attaques par changement d'algorithme, ex. "none")
    options = {} if settings.is_vulnerable else {"require": ["exp", "sub"]}
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM], options=options)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Dépendance FastAPI : lit le header 'Authorization: Bearer <token>' et renvoie l'utilisateur."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized
    return user
