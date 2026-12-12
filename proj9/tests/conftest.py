import os
import tempfile

# Keep test logs out of the project's logs/ folder (must be set before the logger module loads).
os.environ.setdefault("LOG_DIR", tempfile.mkdtemp(prefix="equityintel_testlogs_"))

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_news_cache():
    from src.ingestion import news_service

    news_service.clear_cache()
    yield
    news_service.clear_cache()
