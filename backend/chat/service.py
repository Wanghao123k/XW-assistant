from backend.chat.schemas import ChatRequest

PLACEHOLDER_REPLY = "啊吧啊吧"


def run_agent(request: ChatRequest) -> str:
    # 保留占位回复，后续在这里接入模型。
    return PLACEHOLDER_REPLY
