import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import BASE_DIR, Settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def docs_dir(tmp_path):
    target = tmp_path / "docs"
    shutil.copytree(BASE_DIR / "data" / "docs", target)
    return target


@pytest.fixture()
def settings(tmp_path, docs_dir):
    return Settings(docs_dir=docs_dir, db_path=tmp_path / "test.db", admin_token="secret-test-token", rate_limit_per_min=0)


@pytest.fixture()
def client(settings):
    return TestClient(create_app(settings))


@pytest.fixture(scope="session")
def retriever():
    """One retriever over the real corpus, shared by the retrieval tests (building it takes a moment)."""
    import tempfile

    from app import db, ingest
    from app.retrieval import Chunk, HybridRetriever

    conn = db.connect(Path(tempfile.mkdtemp()) / "r.db")
    ingest.rebuild_index_tables(conn, BASE_DIR / "data" / "docs")
    return HybridRetriever([Chunk(**r) for r in ingest.load_chunks(conn)])
