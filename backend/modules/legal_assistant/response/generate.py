"""生成对话回复。"""

from langgraph.graph import MessagesState

from backend.core.llm import get_chat_model

from ..state import LegalAssistantState


def generate_reply(state: LegalAssistantState) -> MessagesState:
    reply = get_chat_model().invoke(state["messages"])
    return {"messages": [reply]}
