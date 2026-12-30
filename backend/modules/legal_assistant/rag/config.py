"""法律助手的知识库配置，相对路径统一从仓库根目录解析。"""

from dataclasses import dataclass
from pathlib import Path

from backend.core.config import ROOT


@dataclass
class RAGConfig:
    data_path: str = "data/legal_assistant/raw"
    index_save_path: str = "data/legal_assistant/vector_index"
    embedding_model: str = "BAAI/bge-base-zh-v1.5"
    llm_model: str = "deepseek-v4-pro"
    top_k: int = 3
    temperature: float = 0.1
    max_tokens: int = 2048
    model_cache_path: str = "data/legal_assistant/models"

    def __post_init__(self) -> None:
        self.data_path = self.to_absolute_path(self.data_path)
        self.index_save_path = self.to_absolute_path(self.index_save_path)
        self.model_cache_path = self.to_absolute_path(self.model_cache_path)

    @staticmethod
    def to_absolute_path(path: str) -> str:
        return str((ROOT / path).resolve())


DEFAULT_CONFIG = RAGConfig()
