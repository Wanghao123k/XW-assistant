"""将意图识别结果写入 LangGraph 状态，并选择下一个节点。"""

from ..state import IntentResult, LegalAssistantState
from .prompt_intent import classify_intent
from typing import Final

# 保留原有的导入名称，所有节点共用同一个状态定义。
IntentState = LegalAssistantState

# 意图与执行节点的映射关系
INTENT_ROUTES: Final[dict[str, str]] = {
    "small_talk": "generate_reply",  # 日常闲聊
    "legal_consultation": "retrieve_documents",  # 法律咨询
    "law_search": "retrieve_documents",  # 法条查询
    "out_of_scope": "out_of_scope",  # 超出范围
    "unknown": "ask_clarification",  # 未知意图
    "clarify": "ask_clarification",  # 信息不足
}


def intent_node(state: LegalAssistantState) -> dict[str, IntentResult]:
    """仅更新识别结果，保留原始对话历史。"""
    return {"intent_result": classify_intent(state["messages"])}


def route_intent(state: LegalAssistantState) -> str:
    """供 add_conditional_edges 调用，返回下一个节点的名称。"""
    result = state["intent_result"]

    # 优先处理需要追问的情况
    if result.need_clarification:
        return "clarify"

    # 未定义的意图统一兜底
    if result.intent not in INTENT_ROUTES:
        return "unknown"

    return result.intent
