"""组装并编译法律助手的对话图。"""

from langgraph.graph import END, START, StateGraph

from .intent.routing import INTENT_ROUTES, intent_node, route_intent
from .rag.retrieval import retrieve_documents
from .response.clarification import ask_clarification
from .response.fallback import out_of_scope
from .response.generate import generate_reply
from .state import LegalAssistantState

chat_graph = (
    StateGraph(LegalAssistantState)
    .add_node("intent", intent_node)
    .add_node("retrieve_documents", retrieve_documents)
    .add_node("ask_clarification", ask_clarification)
    .add_node("out_of_scope", out_of_scope)
    .add_node("generate_reply", generate_reply)
    .add_edge(START, "intent")
    .add_conditional_edges("intent", route_intent, INTENT_ROUTES)
    .add_edge("retrieve_documents", "generate_reply")
    .add_edge("ask_clarification", END)
    .add_edge("out_of_scope", END)
    .add_edge("generate_reply", END)
    .compile()
)
