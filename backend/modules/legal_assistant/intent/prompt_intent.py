"""定义意图识别的提示词、输出结构和模型调用入口。"""

from langchain_core.messages import AnyMessage
from pydantic import BaseModel, Field


class IntentResult(BaseModel):
    """一次识别的结构化结果。分类确定后可将 intent 和 domain 改为枚举。"""

    intent: str  # 用户想做什么，例如 legal_consultation
    domain: str | None = None  # 涉及哪个法律领域，例如 labor
    is_follow_up: bool = False
    rewritten_query: str | None = None
    entities: dict[str, str] = Field(default_factory=dict)
    need_clarification: bool = False
    clarification_question: str | None = None


INTENT_PROMPT = """
你的任务是结合对话历史，识别用户最后一条消息的意图。

TODO 1. 列出候选意图、法律领域，以及容易混淆的分类边界。
TODO 2. 说明如何处理追问、话题切换和信息不足的情况。
TODO 3. 给出符合 IntentResult 的 JSON 输出示例。
"""


def classify_intent(messages: list[AnyMessage]) -> IntentResult:
    """分析当前对话，返回识别结果。"""
    # TODO 1. 用 INTENT_PROMPT 构造系统消息，后面接历史消息和本次问题。
    # TODO 2. 通过 backend.core.llm.get_chat_model() 调用模型。
    # TODO 3. 用 IntentResult 校验模型输出，处理超时和格式错误。
    raise NotImplementedError("待实现意图识别")
