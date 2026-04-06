# -*- coding: utf-8 -*-
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware

from api.routes.api_routes import api_router
from database.connection import init_db_pool, ping_db, close_db_pool


app = FastAPI(title="Auth & Users API")

# Initialisation du Limiter
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

# Middleware de limitation
app.add_middleware(SlowAPIMiddleware)

# Configuration CORS
# Autorise les frontends locaux les plus courants
allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://ton-front.exemple",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Inclusion du routeur API
app.include_router(api_router, prefix="/api")

print(datetime.now(timezone.utc))


@app.get("/")
def root():
    return {"message": "Serveur FastAPI lancé"}


@app.middleware("http")
async def secure_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    return response


@app.exception_handler(UnicodeDecodeError)
async def unicode_error_handler(request: Request, exc: UnicodeDecodeError):
    return JSONResponse(
        status_code=400,
        content={"detail": "Erreur d'encodage des données reçues."},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    try:
        msg = str(exc)
    except Exception:
        msg = "Erreur interne du serveur."

    low = msg.lower()
    if "utf-8" in low and "codec" in low and "decode" in low:
        msg = "Erreur d'encodage des données reçues."

    return JSONResponse(status_code=400, content={"detail": msg})


@app.on_event("startup")
def on_startup():
    try:
        init_db_pool()
        if ping_db():
            print("Serveur démarré — Connexion à PostgreSQL réussie")
        else:
            print("Ping DB a échoué")
    except Exception as e:
        print(f"Échec init pool / connexion DB : {e}")


@app.on_event("shutdown")
def on_shutdown():
    close_db_pool()