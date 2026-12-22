"""将意图识别结果写入 LangGraph 状态，并选择下一个节点。"""

from ..state import IntentResult, LegalAssistantState
from .prompt_intent import classify_intent

# 保留原有的导入名称，所有节点共用同一个状态定义。
IntentState = LegalAssistantState


def intent_node(state: LegalAssistantState) -> dict[str, IntentResult]:
    """仅更新识别结果，保留原始对话历史。"""
    return {"intent_result": classify_intent(state["messages"])}


def route_intent(state: LegalAssistantState) -> str:
    """供 add_conditional_edges 调用，返回下一个节点的名称。"""
    # TODO 1. 读取 state["intent_result"]，优先判断是否需要追问。
    # TODO 2. 按意图分流，例如 small_talk → generate_reply。
    # TODO 3. 为未识别的意图指定兜底节点。
    raise NotImplementedError("待实现意图路由")
