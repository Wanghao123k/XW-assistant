from backend.chat.graph import chat_graph
from backend.chat.schemas import ChatRequest


def run_agent(request: ChatRequest) -> str:
    result = chat_graph.invoke(
        {"messages": [message.model_dump() for message in request.messages]}
    )
    reply = result["messages"][-1].text
    if not reply.strip():
        raise RuntimeError("模型未返回文本回复")
    return reply
