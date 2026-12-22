"""组装并编译法律助手的对话图。"""

from langgraph.graph import END, START, StateGraph

from .response.generate import generate_reply
from .state import LegalAssistantState

chat_graph = (
    StateGraph(LegalAssistantState)
    .add_node("generate_reply", generate_reply)
    .add_edge(START, "generate_reply")
    .add_edge("generate_reply", END)
    .compile()
)
