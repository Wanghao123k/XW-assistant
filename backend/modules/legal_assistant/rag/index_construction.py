from pathlib import Path
from typing import List

from huggingface_hub import snapshot_download
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from .config import DEFAULT_CONFIG


class IndexConstructionModule:
    """索引构建模块 - 负责向量化和索引构建"""

    def __init__(
        self,
        model_name: str = DEFAULT_CONFIG.embedding_model,
        index_save_path: str = DEFAULT_CONFIG.index_save_path,
        model_cache_path: str = DEFAULT_CONFIG.model_cache_path,
        *,
        local_files_only: bool = False,
    ):
        self.model_name = model_name
        self.index_save_path = index_save_path
        self.model_cache_path = model_cache_path
        self.local_files_only = local_files_only
        self.embeddings = None
        self.vectorstore = None
        self.setup_embeddings()

    def setup_embeddings(self):
        """初始化嵌入模型"""
        model = self.model_name
        if self.local_files_only and not Path(model).is_dir():
            # 使用本地目录，避免加载分词器时向远端查询可选配置。
            model = snapshot_download(
                model, cache_dir=self.model_cache_path, local_files_only=True
            )
        self.embeddings = HuggingFaceEmbeddings(
            model_name=model,
            model_kwargs={"device": "cpu", "local_files_only": self.local_files_only},
            encode_kwargs={"normalize_embeddings": True},
            cache_folder=self.model_cache_path,
        )

    def build_vector_index(self, chunks: List[Document]) -> FAISS:
        """构建向量索引"""
        if not chunks:
            raise ValueError("文档块列表不能为空")

        # 提取文本内容
        texts = [chunk.page_content for chunk in chunks]
        meta_datas = [chunk.metadata for chunk in chunks]

        self.vectorstore = FAISS.from_texts(
            texts=texts,
            metadatas=meta_datas,
            embedding=self.embeddings,
        )
        return self.vectorstore

    def save_index(self):
        """保存向量索引到配置的路径"""
        if not self.vectorstore:
            raise ValueError("请先构建向量索引")

        self.vectorstore.save_local(self.index_save_path)

    def load_index(self):
        """从配置的路径加载向量索引"""
        if not self.embeddings:
            self.setup_embeddings()

        if not Path(self.index_save_path).exists():
            return None

        self.vectorstore = FAISS.load_local(
            self.index_save_path,
            self.embeddings,
            # 仅加载本项目离线构建的可信索引，文档元数据使用 pickle 保存。
            allow_dangerous_deserialization=True,
        )
        return self.vectorstore

    def similarity_search(self, query: str, k: int = 5) -> List[Document]:
        """
        相似度搜索

        Args:
            query: 查询文本
            k: 返回结果数量

        Returns:
            相似文档列表
        """
        if not self.vectorstore:
            raise ValueError("请先构建或加载索引")

        return self.vectorstore.similarity_search(query, k=k)


def build_index() -> None:
    """离线读取法律 PDF 并保存索引，避免在聊天请求中下载模型和向量化全文。"""
    from .data_preparation import DataPreparationModule

    preparation = DataPreparationModule()
    if not preparation.load_pdfs():
        raise ValueError(f"未能从 {preparation.data_path} 读取法律 PDF")
    chunks = preparation.chunk_pdf_documents()
    index = IndexConstructionModule()
    index.build_vector_index(chunks)
    index.save_index()
    print(f"已将 {len(chunks)} 条法条写入 {index.index_save_path}")


if __name__ == "__main__":
    build_index()
