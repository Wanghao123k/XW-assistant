"""法律助手检索和对话图的离线测试。"""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from backend.modules.legal_assistant.graph import chat_graph
from backend.modules.legal_assistant.intent import routing
from backend.modules.legal_assistant.rag import index_construction, retrieval
from backend.modules.legal_assistant.rag.config import DEFAULT_CONFIG
from backend.modules.legal_assistant.rag.data_preparation import DataPreparationModule
from backend.modules.legal_assistant.response import generate
from backend.modules.legal_assistant.state import IntentResult


class RetrievalTests(TestCase):
    def test_load_saved_index_once(self):
        preparation = DataPreparationModule()
        preparation.raw_documents = [
            Document(
                page_content="第一条 示例内容\n第五百七十七条 另一条内容\n第五百七十七条之一 补充内容",
                metadata={"source": "示例法.pdf"},
            )
        ]
        chunks = preparation.chunk_pdf_documents()
        with (
            TemporaryDirectory() as folder,
            patch.object(DEFAULT_CONFIG, "index_save_path", folder),
            patch.object(retrieval, "_retriever", None),
            patch.object(index_construction, "snapshot_download", return_value=folder),
            patch.object(
                index_construction,
                "HuggingFaceEmbeddings",
                return_value=DeterministicFakeEmbedding(size=16),
            ) as embeddings,
        ):
            index = index_construction.IndexConstructionModule(index_save_path=folder)
            index.build_vector_index(chunks)
            index.save_index()
            embeddings.reset_mock()

            for query, chunk in zip(
                ["示例法第一条", "《示例法》第577条", "示例法第 ５７７ 条之一"],
                chunks,
                strict=True,
            ):
                result = retrieval.retrieve_documents(
                    {
                        "intent_result": IntentResult(intent="law_search"),
                        "messages": [HumanMessage(content=query)],
                    }
                )
                (first,) = result["documents"]
                self.assertEqual(first.page_content, chunk.page_content)
                self.assertEqual(first.metadata["law_name"], "示例法")
                self.assertEqual(first.metadata["article"], chunk.metadata["article"])
            embeddings.assert_called_once()
            retriever = retrieval._get_retriever()
            self.assertEqual(retriever.search("其他法第一条", k=3), [])
            self.assertEqual(retriever.search("示例法第十条", k=3), [])
            self.assertEqual(len(retriever.search("示例内容", k=2)), 2)

    def test_missing_index_skips_model_loading(self):
        with (
            TemporaryDirectory() as folder,
            patch.object(DEFAULT_CONFIG, "index_save_path", folder),
            patch.object(retrieval, "_retriever", None),
            patch.object(index_construction, "HuggingFaceEmbeddings") as embeddings,
            self.assertLogs(retrieval.logger, level="WARNING"),
        ):
            Path(folder, "index.faiss").touch()
            result = retrieval.retrieve_documents(
                {
                    "intent_result": IntentResult(intent="law_search"),
                    "messages": [HumanMessage(content="查询法条")],
                }
            )
            self.assertEqual(result, {"documents": []})
            embeddings.assert_not_called()

    def test_missing_model_reports_unavailable_context(self):
        with (
            TemporaryDirectory() as folder,
            patch.object(DEFAULT_CONFIG, "index_save_path", folder),
            patch.object(retrieval, "_retriever", None),
            patch.object(
                index_construction, "snapshot_download", side_effect=FileNotFoundError
            ),
            patch.object(
                routing,
                "classify_intent",
                return_value=IntentResult(intent="law_search"),
            ),
            patch.object(generate, "get_chat_model") as get_model,
            self.assertLogs(retrieval.logger, level="ERROR"),
        ):
            Path(folder, "index.faiss").touch()
            Path(folder, "index.pkl").touch()
            invoke = get_model.return_value.invoke
            invoke.return_value = AIMessage(content="资料不足")
            result = chat_graph.invoke({"messages": [HumanMessage(content="查询法条")]})
            self.assertEqual(result["documents"], [])
            self.assertIn("未检索到", invoke.call_args.args[0][0].text)

    def test_only_legal_intents_retrieve_and_context_stays_out_of_history(self):
        with (
            patch.object(routing, "classify_intent") as classify,
            patch.object(retrieval, "_get_retriever") as get_retriever,
            patch.object(generate, "get_chat_model") as get_model,
        ):
            search = get_retriever.return_value.search
            search.return_value = [
                Document(
                    page_content="第一条 示例内容", metadata={"law_name": "示例法"}
                )
            ]
            invoke = get_model.return_value.invoke
            invoke.return_value = AIMessage(content="测试回复")

            for intent, rewritten, expected in [
                ("law_search", " 示例法第一条 ", "示例法第一条"),
                ("legal_consultation", "  ", "用户提问"),
            ]:
                classify.return_value = IntentResult(
                    intent=intent, rewritten_query=rewritten
                )
                result = chat_graph.invoke(
                    {"messages": [HumanMessage(content="用户提问")]}
                )
                search.assert_called_once_with(expected, k=DEFAULT_CONFIG.top_k)
                search.reset_mock()
                context, question = invoke.call_args.args[0]
                self.assertIsInstance(context, SystemMessage)
                self.assertIn("《示例法》第一条 示例内容", context.text)
                self.assertEqual(question.text, "用户提问")
                self.assertEqual(
                    [m.text for m in result["messages"]], ["用户提问", "测试回复"]
                )

            classify.return_value = IntentResult(intent="small_talk")
            chat_graph.invoke({"messages": [HumanMessage(content="你好")]})
            self.assertEqual(len(invoke.call_args.args[0]), 1)
            invoke.reset_mock()
            for intent in [
                IntentResult(intent="law_search", need_clarification=True),
                IntentResult(intent="unknown"),
                IntentResult(intent="out_of_scope"),
            ]:
                classify.return_value = intent
                chat_graph.invoke({"messages": [HumanMessage(content="用户提问")]})
            search.assert_not_called()
            invoke.assert_not_called()
