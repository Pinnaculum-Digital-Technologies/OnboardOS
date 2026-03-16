import httpx
import pytest
from fastapi import FastAPI

from app.middleware.errors import install_error_middleware


@pytest.mark.anyio
async def test_error_middleware_returns_consistent_detail() -> None:
    app = FastAPI()
    install_error_middleware(app)

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("unexpected")

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/boom")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
