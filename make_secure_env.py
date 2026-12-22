"""Génère .env.secure avec un secret JWT et un mot de passe de base aléatoires (module secrets)."""
import secrets
from pathlib import Path

target = Path(".env.secure")
if target.exists():
    raise SystemExit(".env.secure existe déjà : supprimez-le d'abord si vous voulez le régénérer.")

jwt_secret = secrets.token_hex(32)       # 64 caractères hexadécimaux = 256 bits
db_password = secrets.token_urlsafe(24)  # urlsafe : pas de caractère à échapper dans l'URL

target.write_text(
    "APP_MODE=secure\n"
    f"JWT_SECRET={jwt_secret}\n"
    "JWT_ALGORITHM=HS256\n"
    "JWT_EXPIRE_MINUTES=30\n"
    "POSTGRES_USER=taskflow\n"
    f"POSTGRES_PASSWORD={db_password}\n"
    "POSTGRES_DB=taskflow\n"
    f"DATABASE_URL=postgresql+psycopg2://taskflow:{db_password}@db:5432/taskflow\n"
)
print(".env.secure créé (ne jamais le versionner).")
