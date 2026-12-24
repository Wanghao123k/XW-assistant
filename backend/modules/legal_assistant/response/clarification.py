"""处理用户意图不明确或必要信息不足的情况"""

from langchain_core.messages import AIMessage
from langgraph.graph import MessagesState

from ..state import LegalAssistantState


def ask_clarification(state: LegalAssistantState) -> MessagesState:
    """根据意图识别结果向用户追问"""

    result = state["intent_result"]
    question = result.clarification_question or "请具体描述一下你想咨询的法律问题。"

    return {"messages": [AIMessage(content=question)]}
