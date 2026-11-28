"""Offline smoke test for the optional semantic-search scripts.

Uses the real text splitter, FAISS index and RetrievalQA chain. Only the
embedding model and the LLM are replaced with fakes, so no network, model
download or Ollama server is needed. Skipped when the optional packages
(see requirements.txt, "semantic search / vector store") are not installed.
"""
import importlib
import sys
from pathlib import Path

import pytest

pytest.importorskip("faiss")
pytest.importorskip("pdfplumber")
pytest.importorskip("langchain_community")
pytest.importorskip("langchain_classic")
pytest.importorskip("langchain_text_splitters")

from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.fake import FakeListLLM

DISASTER_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture()
def scripts(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(DISASTER_DIR))
    for name in ("build_knowledge_base", "query_agent"):
        sys.modules.pop(name, None)
    build = importlib.import_module("build_knowledge_base")
    query = importlib.import_module("query_agent")
    monkeypatch.setattr(build, "HuggingFaceEmbeddings", lambda **k: DeterministicFakeEmbedding(size=32))
    monkeypatch.setattr(query, "HuggingFaceEmbeddings", lambda **k: DeterministicFakeEmbedding(size=32))
    monkeypatch.setattr(query, "Ollama", lambda **k: FakeListLLM(responses=["one gallon per person per day"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "knowledge_base" / "sub").mkdir(parents=True)
    (tmp_path / "knowledge_base" / "sub" / "water.md").write_text("Store one gallon of water per person per day. " * 40)
    return build, query


def test_build_then_query(scripts, capsys):
    build, query = scripts
    build.build_vector_store()
    assert Path("vector_store").is_dir()
    chain = query.create_qa_chain()
    query.run_single_query_mode(chain, "How much water?")
    out = capsys.readouterr().out
    assert "one gallon per person per day" in out
    assert "knowledge_base/sub/water.md" in out
