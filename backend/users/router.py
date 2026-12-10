from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from redis import Redis
from sqlalchemy.orm import Session

from backend.core.config import APP_ORIGIN, SESSION_COOKIE_SECURE, SESSION_TTL_SECONDS
from backend.users import service, sessions
from backend.users.models import User
from backend.users.schemas import LoginIn, UserOut

COOKIE_NAME = "xw_session"
AUTH_HEADERS = {"Cache-Control": "no-store"}
router = APIRouter(prefix="/api", tags=["users"])


class AuthStoreUnconfigured(HTTPException):
    def __init__(self, detail: str):
        super().__init__(status_code=503, detail=detail, headers=AUTH_HEADERS)


def open_user_db(request: Request) -> Session:
    factory = request.app.state.session_factory
    if factory is None:
        raise AuthStoreUnconfigured("用户数据库未配置")
    return factory()


def get_db(request: Request) -> Iterator[Session]:
    with open_user_db(request) as db:
        yield db


def get_redis(request: Request) -> Redis:
    redis = request.app.state.redis
    if redis is None:
        raise AuthStoreUnconfigured("登录会话服务未配置")
    return redis


def require_same_origin(request: Request) -> None:
    expected = APP_ORIGIN or str(request.base_url).rstrip("/")
    if request.headers.get("origin") != expected:
        raise HTTPException(
            status_code=403, detail="请求来源不匹配", headers=AUTH_HEADERS
        )


def get_current_user(request: Request) -> User | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    user_id = sessions.get_session_user_id(get_redis(request), token)
    if user_id is None:
        return None
    with open_user_db(request) as db:
        return db.get(User, user_id)


def require_user(request: Request) -> User:
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="请先登录", headers=AUTH_HEADERS)
    return user


def require_page_user(request: Request) -> User:
    user = get_current_user(request)
    if user is None:
        root_path = request.scope.get("root_path", "").rstrip("/")
        raise HTTPException(
            status_code=303, headers={**AUTH_HEADERS, "Location": f"{root_path}/login"}
        )
    return user


Db = Annotated[Session, Depends(get_db)]
SessionRedis = Annotated[Redis, Depends(get_redis)]


@router.post(
    "/auth/login", response_model=UserOut, dependencies=[Depends(require_same_origin)]
)
def login(data: LoginIn, response: Response, db: Db, redis: SessionRedis) -> User:
    user = service.authenticate(db, data)
    if user is None:
        raise HTTPException(
            status_code=401, detail="用户名或密码错误", headers=AUTH_HEADERS
        )

    token = sessions.create_session(redis, user.id)
    response.headers.update(AUTH_HEADERS)
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=SESSION_COOKIE_SECURE,
        samesite="lax",
    )
    return user


@router.post(
    "/auth/logout", status_code=204, dependencies=[Depends(require_same_origin)]
)
def logout(request: Request) -> Response:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        sessions.delete_session(get_redis(request), token)
    response = Response(status_code=204, headers=AUTH_HEADERS)
    response.delete_cookie(
        COOKIE_NAME,
        secure=SESSION_COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/users/me", response_model=UserOut)
def get_me(response: Response, user: Annotated[User, Depends(require_user)]) -> User:
    response.headers.update(AUTH_HEADERS)
    return user
