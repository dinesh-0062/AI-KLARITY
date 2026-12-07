import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from uuid import uuid4

from app.api.v1 import analytics, auth, coding, interviews, market, profile, resumes, roadmaps
from app.core.config import settings
from app.db.session import SessionLocal
from app.services.audio_retention import purge_expired_audio


@asynccontextmanager
async def lifespan(_app):
    async def retention_worker():
        while True:
            try:
                await asyncio.to_thread(purge_expired_audio)
            except Exception:
                # Do not include request or audio data in retention logs.
                pass
            await asyncio.sleep(3600)

    task = asyncio.create_task(retention_worker())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

app = FastAPI(title="AI-KLARITY API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", "")[:128] or str(uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.get("/health", tags=["health"])
async def health():
    return JSONResponse({"status": "ok", "ai_mode": settings.AI_MODE})


@app.get("/ready", tags=["health"])
async def ready():
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database is unavailable.")
    return {"status": "ready", "checks": {"api": "ok", "database": "ok"}}


app.include_router(auth.router, prefix="/api/v1")
app.include_router(resumes.router, prefix="/api/v1")
app.include_router(market.router, prefix="/api/v1")
app.include_router(profile.router, prefix="/api/v1")
app.include_router(roadmaps.router, prefix="/api/v1")
app.include_router(interviews.router, prefix="/api/v1")
app.include_router(coding.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
