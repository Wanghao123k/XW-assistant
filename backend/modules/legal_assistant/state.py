"""法律助手各节点共享的 LangGraph 状态和结构化结果。"""

from typing import NotRequired

from langchain_core.documents import Document
from langgraph.graph import MessagesState
from pydantic import BaseModel, Field


class IntentResult(BaseModel):
    """结合对话历史，识别用户最后一条消息的主要意图。"""

    intent: str = Field(
        description=(
            "根据用户的主要诉求，只填写以下五个标签中的一个。\n"
            "small_talk 仅问候、致谢、闲聊或询问助手能做什么。\n"
            "legal_consultation 询问法律概念、条文含义、权利义务或纠纷处理办法，"
            "例如“民法典第十条是什么意思？”\n"
            "law_search 查找法条原文、条号或法律依据，"
            "例如“民法典第十条的原文是什么？”\n"
            "out_of_scope 提出了明确的请求，但与法律服务无关，例如“帮我写首诗”。\n"
            "unknown 结合上下文仍无法判断用户想做什么。\n"
            "意图明确但缺少必要信息时，保留该意图并将 need_clarification 设为 true。"
        ),
    )
    domain: str | None = Field(
        default=None,
        description=(
            "主要法律领域，例如劳动法用 labor，民法用 civil，刑法用 criminal。"
            "无法判断或不涉及法律时填 null。"
        ),
    )
    is_follow_up: bool = Field(
        default=False,
        description="用户是否在追问或补充上文。首次提问或换话题时为 false。",
    )
    rewritten_query: str | None = Field(
        default=None,
        description="结合上文改写成可独立理解的完整问题。无需改写时填 null。",
    )
    entities: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "从对话中提取与本次问题相关的事实，键和值均为字符串。"
            '例如 {"event": "拖欠工资", "duration": "两个月"}。没有时填空对象。'
        ),
    )
    need_clarification: bool = Field(
        default=False,
        description="助手是否需要追问。意图不明确或缺少必要信息时为 true。",
    )
    clarification_question: str | None = Field(
        default=None,
        description="针对最关键的缺失信息向用户提一个问题。无需追问时填 null。",
    )


class LegalAssistantState(MessagesState):
    """对话开始时只需传入 messages，其余字段由对应节点按需写入。"""

    intent_result: NotRequired[IntentResult]
    documents: NotRequired[list[Document]]
    reranked_documents: NotRequired[list[Document]]
    sources: NotRequired[list[str]]
