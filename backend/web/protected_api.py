"""使用此路由注册需要登录的接口。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from backend.users.models import User
from backend.users.router import AUTH_HEADERS, require_page_user

protected_router = APIRouter(prefix="/api", dependencies=[Depends(require_page_user)])
CurrentUser = Annotated[User, Depends(require_page_user)]


@protected_router.get("/account/summary")
def get_account_summary(user: CurrentUser, response: Response) -> dict[str, int]:
    response.headers.update(AUTH_HEADERS)
    return {"user_id": user.id}
