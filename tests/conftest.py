from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import app
from app.config import settings


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_key(monkeypatch):
    key = "test-phase1-secret-key-12345"
    monkeypatch.setattr(settings, "JARVIS_API_KEY", key)
    return key


@pytest.fixture
def auth_headers(auth_key):
    return {"X-JARVIS-API-Key": auth_key}


@pytest.fixture(scope="session")
def qapp():
    from app.desktop import DESKTOP_DEPS_AVAILABLE
    if not DESKTOP_DEPS_AVAILABLE:
        yield None
        return
    import os
    # Offscreen platform for headless CI / environments
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    instance = QApplication.instance()
    if instance is None:
        instance = QApplication(["-platform", "offscreen"])
    yield instance
