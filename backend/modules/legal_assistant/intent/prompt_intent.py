"""定义意图识别的提示词、输出结构和模型调用入口。"""

from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field

if __name__ == "__main__" and not __package__:
    # 直接运行本文件时，让 Python 能找到项目根目录下的 backend。
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from backend.core.llm import get_chat_model


class IntentResult(BaseModel):
    """结合对话历史，识别用户最后一条消息的主要意图。"""

    intent: str = Field(
        description=(
            "选择一个主要意图。small_talk 表示问候或询问助手能力，"
            "legal_consultation 表示咨询法律知识或纠纷处理办法，"
            "law_search 表示查找法条原文或法律依据，"
            "out_of_scope 表示与法律助手无关的请求，unknown 表示意图仍不明确。"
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


INTENT_PROMPT = """
只识别用户最后一条消息的意图，不回答用户的问题。
问候后有具体请求时，按具体请求分类。切换话题时，忽略无关的历史信息。
只使用对话中已确认的事实。缺少必要信息时，保留已识别的意图并标记需要追问。
例如，用户说“帮我查第十条”且上文未提及法律名称时，
意图为 law_search，追问“你想查哪部法律的第十条？”
"""


def classify_intent(messages: list[AnyMessage]) -> IntentResult:
    """分析当前对话，返回识别结果。"""
    chat_model = get_chat_model()
    options = {}
    if chat_model.model_name.startswith("deepseek-"):
        # DeepSeek 在思考模式下不支持指定工具，仅对本次意图识别关闭思考。
        options["extra_body"] = {"thinking": {"type": "disabled"}}

    structured_model = chat_model.with_structured_output(
        IntentResult, method="function_calling", **options
    )
    result = structured_model.invoke([SystemMessage(content=INTENT_PROMPT), *messages])
    if not isinstance(result, IntentResult):
        raise ValueError("模型未返回结构化的意图识别结果")
    return result


if __name__ == "__main__":
    # 修改这里的问题，直接测试意图识别。
    question = "什么是民法典？"
    result = classify_intent([HumanMessage(content=question)])

    print("用户问题：", question)
    print("识别结果：", result.model_dump_json(indent=2))
