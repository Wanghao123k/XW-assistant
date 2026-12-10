import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from backend.modules.legal_assistant.schemas import ChatReply, ChatRequest
from backend.modules.legal_assistant.service import run_agent
from backend.users.router import require_same_origin, require_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])

MAX_BODY_BYTES = 2_000_000
BODY_SIZE_ERROR = "请求为空或过大，请缩短对话后重试。"
FORMAT_ERROR = "消息格式无效：请交替发送用户与助手消息，最后一条必须是非空用户问题。"
HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


async def read_chat_request(request: Request) -> ChatRequest:
    declared_length = request.headers.get("content-length")
    if declared_length is not None:
        try:
            length = int(declared_length)
        except ValueError as exc:
            raise HTTPException(422, FORMAT_ERROR, headers=HEADERS) from exc
        if not 0 < length <= MAX_BODY_BYTES:
            raise HTTPException(413, BODY_SIZE_ERROR, headers=HEADERS)

    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BODY_BYTES:
            raise HTTPException(413, BODY_SIZE_ERROR, headers=HEADERS)
        body.extend(chunk)
    if not body:
        raise HTTPException(413, BODY_SIZE_ERROR, headers=HEADERS)
    try:
        return ChatRequest.model_validate_json(body)
    except ValidationError as exc:
        raise HTTPException(422, FORMAT_ERROR, headers=HEADERS) from exc


@router.post(
    "/chat", dependencies=[Depends(require_user), Depends(require_same_origin)]
)
async def chat(request: Request, response: Response) -> ChatReply:
    chat_request = await read_chat_request(request)
    try:
        reply = await run_in_threadpool(run_agent, chat_request)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(
            500, "服务内部错误，请查看后端控制台后重试。", headers=HEADERS
        ) from exc
    response.headers.update(HEADERS)
    return ChatReply(reply=reply)
