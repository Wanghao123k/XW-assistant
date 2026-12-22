"""定义意图识别的提示词和模型调用入口。"""

from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage

if __name__ == "__main__" and not __package__:
    # 直接运行本文件时，让 Python 能找到项目根目录下的 backend。
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from backend.core.llm import get_chat_model
from backend.modules.legal_assistant.state import IntentResult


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
