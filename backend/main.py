"""FastAPI 入口。在项目根目录运行 uv run python -m backend.main。"""

import logging
import os
from contextlib import ExitStack, asynccontextmanager

import uvicorn
from fastapi import Depends, FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)
from fastapi.responses import HTMLResponse, JSONResponse
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from backend.core.config import DATABASE_URL, LLM_API_KEY, REDIS_URL
from backend.core.db import create_db_engine
from backend.core.llm import get_chat_model
from backend.modules.legal_assistant.router import router as legal_assistant_router
from backend.modules.yearly_scrapbook.router import router as yearly_scrapbook_router
from backend.users.router import AUTH_HEADERS, require_page_user, require_user
from backend.users.router import router as users_router
from backend.web.frontend import mount_frontend
from backend.web.protected_api import protected_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    with ExitStack() as resources:
        app.state.session_factory = None
        app.state.redis = None
        if DATABASE_URL:
            engine = create_db_engine()
            resources.callback(engine.dispose)
            app.state.session_factory = sessionmaker(
                bind=engine, expire_on_commit=False
            )
        if REDIS_URL:
            app.state.redis = resources.enter_context(
                Redis.from_url(
                    REDIS_URL,
                    decode_responses=True,
                    protocol=2,
                    socket_timeout=2,
                    socket_connect_timeout=2,
                )
            )
        if LLM_API_KEY:
            get_chat_model()
        yield


app = FastAPI(
    title="法律助手小王",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.include_router(users_router)
app.include_router(legal_assistant_router)
app.include_router(yearly_scrapbook_router)
app.include_router(protected_router)
mount_frontend(app)


@app.get("/healthz", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/openapi.json", include_in_schema=False, dependencies=[Depends(require_user)])
def openapi_schema() -> JSONResponse:
    return JSONResponse(app.openapi(), headers=AUTH_HEADERS)


@app.get("/docs", include_in_schema=False, dependencies=[Depends(require_page_user)])
def swagger_ui(request: Request) -> HTMLResponse:
    root_path = request.scope.get("root_path", "").rstrip("/")
    response = get_swagger_ui_html(
        openapi_url=f"{root_path}/openapi.json",
        title=f"{app.title} - Swagger UI",
        oauth2_redirect_url=f"{root_path}/docs/oauth2-redirect",
    )
    response.headers.update(AUTH_HEADERS)
    return response


@app.get(
    "/docs/oauth2-redirect",
    include_in_schema=False,
    dependencies=[Depends(require_page_user)],
)
def swagger_ui_redirect() -> HTMLResponse:
    response = get_swagger_ui_oauth2_redirect_html()
    response.headers.update(AUTH_HEADERS)
    return response


@app.get("/redoc", include_in_schema=False, dependencies=[Depends(require_page_user)])
def redoc(request: Request) -> HTMLResponse:
    root_path = request.scope.get("root_path", "").rstrip("/")
    response = get_redoc_html(
        openapi_url=f"{root_path}/openapi.json", title=f"{app.title} - ReDoc"
    )
    response.headers.update(AUTH_HEADERS)
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    if request.url.path == "/api/auth/login":
        return JSONResponse(
            status_code=422,
            content={"detail": "用户名或密码格式无效"},
            headers={"Cache-Control": "no-store"},
        )
    return await request_validation_exception_handler(request, exc)


@app.exception_handler(RedisError)
@app.exception_handler(OperationalError)
async def auth_store_unavailable(request: Request, exc: Exception) -> JSONResponse:
    logger.warning("登录服务依赖不可用（%s）", type(exc).__name__)
    return JSONResponse(
        status_code=503,
        content={"detail": "登录服务暂不可用"},
        headers={"Cache-Control": "no-store"},
    )


if __name__ == "__main__":
    uvicorn.run(
        app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000"))
    )
