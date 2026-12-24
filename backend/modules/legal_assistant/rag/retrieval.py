"""法律知识库的在线检索节点。"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING
from unicodedata import numeric

from langchain_core.documents import Document

from ..state import LegalAssistantState
from .config import DEFAULT_CONFIG
from .data_preparation import ARTICLE_PATTERN, NUMBER

if TYPE_CHECKING:
    from .index_construction import IndexConstructionModule

logger = logging.getLogger(__name__)


def _article_key(label: str) -> tuple[int, ...]:
    """统一中文和阿拉伯数字条号，例如“第十条之一”和“第10条之1”均为 (10, 1)。"""
    parts = []
    for number in re.findall(NUMBER, label):
        total = digits = 0
        for char in number.replace("两", "二"):
            value = int(numeric(char))
            if value < 10:
                digits = digits * 10 + value
            else:
                total += (digits or 1) * value
                digits = 0
        parts.append(total + digits)
    return tuple(parts)


class LegalRetriever:
    """按法律名称和条号查原文，没有指定条号时按语义检索。"""

    def __init__(self, index: IndexConstructionModule):
        self.index = index
        self.articles: dict[str, dict[tuple[int, ...], Document]] = {}
        store = index.vectorstore
        for doc in store.get_by_ids(list(store.index_to_docstore_id.values())):
            law = doc.metadata.get("law_name")
            article = doc.metadata.get("article")
            if law and article:
                self.articles.setdefault(law, {})[_article_key(article)] = doc

    def search(self, query: str, k: int) -> list[Document]:
        labels = ARTICLE_PATTERN.findall(query)
        if not labels or not self.articles:
            return self.index.similarity_search(query, k=k)

        # 指定条号时不以其他法律或相似条款代替缺失的原文。
        keys = dict.fromkeys(_article_key(label) for label in labels)
        matches = []
        for law, articles in self.articles.items():
            if law.removeprefix("中华人民共和国") in query:
                matches.extend(articles[key] for key in keys if key in articles)
        return matches[:k]


_retriever: LegalRetriever | None = None
_retriever_lock = Lock()


def _get_retriever() -> LegalRetriever | None:
    """首次检索时加载本地索引和嵌入模型，后续请求在进程内复用。"""
    global _retriever

    with _retriever_lock:
        if _retriever is not None:
            return _retriever

        # 精简部署不包含知识库和向量检索依赖。
        folder = Path(DEFAULT_CONFIG.index_save_path)
        if not all((folder / name).is_file() for name in ("index.faiss", "index.pkl")):
            logger.warning("未找到完整的法律知识库索引：%s", folder)
            return None

        try:
            from .index_construction import IndexConstructionModule

            index = IndexConstructionModule(
                index_save_path=DEFAULT_CONFIG.index_save_path, local_files_only=True
            )
            if index.load_index() is not None:
                _retriever = LegalRetriever(index)
        except (ImportError, OSError):
            logger.exception("无法加载法律知识库，请检查检索依赖、嵌入模型和本地索引")
        return _retriever


def retrieve_documents(state: LegalAssistantState) -> dict[str, list[Document]]:
    """检索与当前问题相关的法条，只更新图状态中的 documents。"""

    result = state["intent_result"]

    # 优先使用结合上下文改写后的问题
    query = (result.rewritten_query or "").strip() or state["messages"][-1].text.strip()
    if not query:
        return {"documents": []}

    retriever = _get_retriever()
    if retriever is None:
        return {"documents": []}
    return {"documents": retriever.search(query, k=DEFAULT_CONFIG.top_k)}
