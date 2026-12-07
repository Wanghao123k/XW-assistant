from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from redis import Redis
from sqlalchemy.orm import Session

from backend.config import APP_ORIGIN, SESSION_COOKIE_SECURE, SESSION_TTL_SECONDS
from backend.users import service, sessions
from backend.users.models import User
from backend.users.schemas import LoginIn, UserOut

COOKIE_NAME = "xw_session"
router = APIRouter(prefix="/api", tags=["users"])


def get_db(request: Request) -> Iterator[Session]:
    factory = request.app.state.session_factory
    if factory is None:
        raise HTTPException(status_code=503, detail="用户数据库未配置")
    with factory() as db:
        yield db


def get_redis(request: Request) -> Redis:
    redis = request.app.state.redis
    if redis is None:
        raise HTTPException(status_code=503, detail="登录会话服务未配置")
    return redis


def require_same_origin(request: Request) -> None:
    expected = APP_ORIGIN or str(request.base_url).rstrip("/")
    if request.headers.get("origin") != expected:
        raise HTTPException(status_code=403, detail="请求来源不匹配")


Db = Annotated[Session, Depends(get_db)]
SessionRedis = Annotated[Redis, Depends(get_redis)]


@router.post(
    "/auth/login", response_model=UserOut, dependencies=[Depends(require_same_origin)]
)
def login(data: LoginIn, response: Response, db: Db, redis: SessionRedis) -> User:
    user = service.authenticate(db, data)
    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = sessions.create_session(redis, user.id)
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=SESSION_COOKIE_SECURE,
        samesite="lax",
    )
    return user


@router.get("/users/me", response_model=UserOut)
def get_me(
    response: Response,
    db: Db,
    redis: SessionRedis,
    token: Annotated[str | None, Cookie(alias=COOKIE_NAME)] = None,
) -> User:
    user_id = sessions.get_session_user_id(redis, token) if token else None
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(status_code=401, detail="请先登录")
    response.headers["Cache-Control"] = "no-store"
    return user
