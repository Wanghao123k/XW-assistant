"""处理超出法律助手服务范围的请求"""

from langchain_core.messages import AIMessage
from langgraph.graph import MessagesState

from ..state import LegalAssistantState


def out_of_scope(state: LegalAssistantState) -> MessagesState:
    """引导用户提出法律相关问题"""

    reply = (
        "这方面我不太擅长。如果你有法律上的疑问，"
        "可以直接跟我说说遇到了什么事，我们一起看看该怎么处理。"
    )

    return {"messages": [AIMessage(content=reply)]}
