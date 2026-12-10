from langgraph.graph import END, START, MessagesState, StateGraph

from backend.core.llm import get_chat_model


def generate_reply(state: MessagesState) -> MessagesState:
    reply = get_chat_model().invoke(state["messages"])
    return {"messages": [reply]}


chat_graph = (
    StateGraph(MessagesState)
    .add_node("generate_reply", generate_reply)
    .add_edge(START, "generate_reply")
    .add_edge("generate_reply", END)
    .compile()
)
