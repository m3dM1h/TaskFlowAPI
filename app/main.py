"""
Point d'entrée de TaskFlowAPI.

L'application est construite par create_app() plutôt que directement au niveau du
module. Cela permet aux tests (tests/conftest.py) de construire deux applications
distinctes - une pour le mode vulnérable, une pour le mode secure - dans le même
processus, en changeant juste `settings` avant d'appeler create_app(). En usage
normal (uvicorn app.main:app), rien ne change : `app` est créée une seule fois.
"""
import logging
import traceback
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.auth import check_secret_strength
from app.config import settings
from app.database import init_db
from app.routes import tasks, users

logger = logging.getLogger("taskflow")


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_secret_strength()  # bloque le démarrage si secret faible en mode secure
    init_db()                # crée les tables si besoin
    yield


def create_app() -> FastAPI:
    # Swagger (/docs), ReDoc (/redoc) et le schéma (/openapi.json) :
    #   vulnerable -> activés (faille A3)
    #   secure     -> désactivés (None)
    docs_enabled = settings.is_vulnerable
    app = FastAPI(
        title="TaskFlowAPI",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    app.include_router(users.router)
    app.include_router(tasks.router)

    # FAILLE A3 (2e partie) - gestion des erreurs non prévues (exceptions -> HTTP 500)
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        if settings.is_vulnerable:
            # VULNÉRABLE : on renvoie au client la stack trace complète, le type d'erreur
            # et son message (qui peut contenir la requête SQL, des chemins de fichiers...).
            return JSONResponse(
                status_code=500,
                content={
                    "error": type(exc).__name__,
                    "message": str(exc),
                    "path": str(request.url),
                    "traceback": traceback.format_exc().splitlines(),
                },
            )
        # CORRECTION : détails complets uniquement dans les logs serveur,
        # le client reçoit un message générique + un identifiant de corrélation.
        incident_id = uuid.uuid4().hex[:8]
        logger.error("Unhandled error [%s] on %s %s", incident_id, request.method, request.url.path, exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "incident_id": incident_id},
        )

    @app.get("/health", tags=["meta"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()
