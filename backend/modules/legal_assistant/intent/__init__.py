"""法律助手意图识别。

接入 LangGraph 时，在 graph.py 中用 IntentState 建图，并注册节点和条件边：

    graph = StateGraph(IntentState)
    graph.add_node("intent", intent_node)
    graph.add_edge(START, "intent")
    graph.add_conditional_edges("intent", route_intent)

编译前还需注册 route_intent 返回的目标节点。
"""

from .prompt_intent import IntentResult, classify_intent
from .routing import IntentState, intent_node, route_intent

__all__ = [
    "IntentResult",
    "IntentState",
    "classify_intent",
    "intent_node",
    "route_intent",
]
