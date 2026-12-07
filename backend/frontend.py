from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
DIST_DIR = FRONTEND_DIR / "dist"
HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}

router = APIRouter(include_in_schema=False)


@router.get("/")
def chat_page() -> FileResponse:
    index = DIST_DIR / "index.html"
    if not index.is_file():
        index = FRONTEND_DIR / "index.html"
    return FileResponse(index, headers=HEADERS)


@router.get("/login")
@router.get("/login.html")
def login_page() -> FileResponse:
    login = DIST_DIR / "login.html"
    if not login.is_file():
        raise HTTPException(503, "登录页尚未构建，请先执行前端构建。", headers=HEADERS)
    return FileResponse(login, headers=HEADERS)


def mount_frontend(app: FastAPI) -> None:
    app.include_router(router)
    assets = DIST_DIR / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="frontend-assets")
