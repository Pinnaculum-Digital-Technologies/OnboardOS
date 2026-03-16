from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import connected_services, hitl, onboarding, runtime, service_connections, templates, websocket
from app.core.config import settings
from app.core.state import run_store
from app.db.sqlite import database
from app.middleware import install_error_middleware
from app.services.broadcast import broadcast_sync, clear_loop, register_loop


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.initialize()
    register_loop(asyncio.get_running_loop())
    run_store.set_notifier(broadcast_sync)
    yield
    run_store.set_notifier(None)
    clear_loop()


app = FastAPI(
    title="OnboardOS API",
    version="0.1.0",
    description="AI-assisted employee onboarding orchestrator",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://127.0.0.1:3003"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
install_error_middleware(app)

app.include_router(onboarding.router, prefix="/api")
app.include_router(hitl.router, prefix="/api")
app.include_router(runtime.router, prefix="/api")
app.include_router(templates.router, prefix="/api")
app.include_router(connected_services.router, prefix="/api")
app.include_router(service_connections.router, prefix="/api")
app.include_router(websocket.router)


@app.get("/health", tags=["ops"])
def health() -> dict[str, str]:
    return {"status": "ok", "env": settings.APP_ENV}
