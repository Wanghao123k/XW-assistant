from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError

from backend.core.config import ROOT
from backend.modules.yearly_scrapbook.access import SCRAPBOOK_PATH
from backend.modules.yearly_scrapbook.router import (
    can_access_yearly_scrapbook,
    require_yearly_scrapbook_page_user,
)
from backend.users.router import (
    AuthStoreUnconfigured,
    get_current_user,
    require_page_user,
)

FRONTEND_DIR = ROOT / "frontend"
DIST_DIR = FRONTEND_DIR / "dist"
HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
VOCAL_COACH_PATH = "/vocal-coach"

router = APIRouter(include_in_schema=False)


def frontend_page(filename: str) -> FileResponse:
    page = DIST_DIR / filename
    if not page.is_file():
        raise HTTPException(503, "页面尚未构建，请先执行前端构建。", headers=HEADERS)
    return FileResponse(page, headers=HEADERS)


def require_vocal_coach_user(request: Request) -> None:
    try:
        require_page_user(request)
    except HTTPException as exc:
        if exc.status_code != 303 or exc.headers is None:
            raise
        headers = {
            **exc.headers,
            "Location": f"{exc.headers['Location']}?next={VOCAL_COACH_PATH}",
        }
        raise HTTPException(status_code=303, headers=headers) from exc


@router.api_route(
    "/", methods=["GET", "HEAD"], dependencies=[Depends(require_page_user)]
)
@router.api_route(
    "/index.html", methods=["GET", "HEAD"], dependencies=[Depends(require_page_user)]
)
@router.api_route(
    VOCAL_COACH_PATH,
    methods=["GET", "HEAD"],
    dependencies=[Depends(require_vocal_coach_user)],
)
@router.api_route(
    f"{VOCAL_COACH_PATH}/",
    methods=["GET", "HEAD"],
    dependencies=[Depends(require_vocal_coach_user)],
)
@router.api_route(
    SCRAPBOOK_PATH,
    methods=["GET", "HEAD"],
    dependencies=[Depends(require_yearly_scrapbook_page_user)],
)
@router.api_route(
    f"{SCRAPBOOK_PATH}/",
    methods=["GET", "HEAD"],
    dependencies=[Depends(require_yearly_scrapbook_page_user)],
)
def workspace_page() -> FileResponse:
    return frontend_page("index.html")


@router.api_route("/login", methods=["GET", "HEAD"])
@router.api_route("/login.html", methods=["GET", "HEAD"])
def login_page(request: Request) -> Response:
    try:
        user = get_current_user(request)
    except (AuthStoreUnconfigured, RedisError, OperationalError):
        user = None
    if user is not None:
        root_path = request.scope.get("root_path", "").rstrip("/")
        next_targets = request.query_params.getlist("next")
        next_target = next_targets[0] if len(next_targets) == 1 else ""
        if next_target == VOCAL_COACH_PATH:
            destination = VOCAL_COACH_PATH
        elif next_target == SCRAPBOOK_PATH and can_access_yearly_scrapbook(user):
            destination = SCRAPBOOK_PATH
        else:
            destination = "/"
        return RedirectResponse(
            f"{root_path}{destination}", status_code=303, headers=HEADERS
        )
    return frontend_page("login.html")


def mount_frontend(app: FastAPI) -> None:
    app.include_router(router)
    assets = DIST_DIR / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="frontend-assets")
