"""年度手账受保护工作台页面与模板资源接口。"""

import io
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse

from backend.core.config import ROOT
from backend.modules.yearly_scrapbook.access import (
    SCRAPBOOK_PATH,
    is_scrapbook_username,
)
from backend.users.models import User
from backend.users.router import AUTH_HEADERS, require_page_user, require_user

SCRAPBOOK_DIR = (ROOT / "frontend" / "yearly-scrapbook-2026").resolve()
TRANSPARENT_PNG_DIR = SCRAPBOOK_DIR / "透明相框PNG模板"
ALLOWED_FILE_SUFFIXES = {".png", ".pptx", ".html"}
SCRAPBOOK_HEADERS = {
    **AUTH_HEADERS,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Content-Security-Policy": "frame-ancestors 'self'",
}


def can_access_yearly_scrapbook(user: User) -> bool:
    return is_scrapbook_username(user.username)


def require_yearly_scrapbook_user(request: Request) -> User:
    user = require_user(request)
    if not can_access_yearly_scrapbook(user):
        raise HTTPException(
            status_code=403, detail="无权访问该模块", headers=SCRAPBOOK_HEADERS
        )
    return user


def require_yearly_scrapbook_page_user(request: Request) -> User:
    try:
        user = require_page_user(request)
    except HTTPException as exc:
        if exc.status_code != 303 or exc.headers is None:
            raise
        headers = {
            **exc.headers,
            "Location": f"{exc.headers['Location']}?next={SCRAPBOOK_PATH}",
        }
        raise HTTPException(status_code=303, headers=headers) from exc

    if not can_access_yearly_scrapbook(user):
        raise HTTPException(
            status_code=403, detail="无权访问该模块", headers=SCRAPBOOK_HEADERS
        )
    return user


router = APIRouter(
    prefix="/api/yearly-scrapbook",
    tags=["yearly-scrapbook"],
    include_in_schema=False,
    dependencies=[Depends(require_yearly_scrapbook_user)],
)


def _resolve_scrapbook_file(relative_path: str) -> Path:
    if "\\" in relative_path or "\x00" in relative_path:
        raise HTTPException(404, "资源不存在", headers=SCRAPBOOK_HEADERS)
    parts = PurePosixPath(relative_path).parts
    if not parts or any(
        part in ("", ".", "..") or part.startswith(".") for part in parts
    ):
        raise HTTPException(404, "资源不存在", headers=SCRAPBOOK_HEADERS)

    candidate = SCRAPBOOK_DIR.joinpath(*parts)
    if candidate.is_symlink():
        raise HTTPException(404, "资源不存在", headers=SCRAPBOOK_HEADERS)
    resolved = candidate.resolve()
    if (
        not resolved.is_relative_to(SCRAPBOOK_DIR)
        or not resolved.is_file()
        or resolved.suffix.lower() not in ALLOWED_FILE_SUFFIXES
    ):
        raise HTTPException(404, "资源不存在", headers=SCRAPBOOK_HEADERS)
    return resolved


@router.api_route("/workbench", methods=["GET", "HEAD"])
def get_scrapbook_workbench() -> FileResponse:
    workbench = SCRAPBOOK_DIR / "index.html"
    if not workbench.is_file():
        raise HTTPException(503, "手账工作台文件缺失", headers=SCRAPBOOK_HEADERS)
    return FileResponse(
        workbench,
        media_type="text/html; charset=utf-8",
        headers=SCRAPBOOK_HEADERS,
    )


@router.get("/downloads/transparent-pngs.zip")
def download_transparent_png_zip() -> Response:
    if not TRANSPARENT_PNG_DIR.is_dir():
        raise HTTPException(404, "透明相框模板目录不存在", headers=SCRAPBOOK_HEADERS)
    png_files = sorted(
        path
        for path in TRANSPARENT_PNG_DIR.glob("*.png")
        if path.is_file() and not path.is_symlink()
    )
    if not png_files:
        raise HTTPException(404, "未找到透明相框模板文件", headers=SCRAPBOOK_HEADERS)

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_STORED) as archive:
        for png_file in png_files:
            archive.write(png_file, arcname=f"透明相框PNG模板/{png_file.name}")

    encoded_name = quote("2026年度手账_12个月透明相框PNG模板.zip")
    headers = {
        **SCRAPBOOK_HEADERS,
        "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_name}",
    }
    return Response(
        content=buffer.getvalue(),
        media_type="application/zip",
        headers=headers,
    )


@router.api_route("/files/{file_path:path}", methods=["GET", "HEAD"])
def get_scrapbook_file(
    file_path: str,
    download: bool = Query(default=False),
) -> FileResponse:
    target = _resolve_scrapbook_file(file_path)
    if download:
        return FileResponse(target, filename=target.name, headers=SCRAPBOOK_HEADERS)
    return FileResponse(target, headers=SCRAPBOOK_HEADERS)
