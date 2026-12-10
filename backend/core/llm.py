from threading import Lock

from langchain_openai import ChatOpenAI

from backend.core.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL


_model: ChatOpenAI | None = None
_model_lock = Lock()


def get_chat_model() -> ChatOpenAI:
    """首次调用时创建聊天模型实例，此后在当前进程内复用。"""
    global _model

    with _model_lock:
        if _model is None:
            if not LLM_API_KEY:
                raise RuntimeError("请设置 LLM_API_KEY 环境变量")
            _model = ChatOpenAI(
                model=LLM_MODEL,
                api_key=LLM_API_KEY,
                base_url=LLM_BASE_URL,
                timeout=75.0,
                max_retries=0,
            )
        return _model
