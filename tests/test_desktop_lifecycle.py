import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import app.desktop as desktop_module
from app.desktop import (
    DESKTOP_DEPS_AVAILABLE,
    JarvisDesktop,
    _backend_responds,
    main,
)


def test_desktop_deps_flag():
    assert isinstance(DESKTOP_DEPS_AVAILABLE, bool)


@pytest.fixture(autouse=True)
def mock_web_engine(monkeypatch):
    if DESKTOP_DEPS_AVAILABLE:
        from PySide6.QtWidgets import QWidget

        class MockWebEngineView(QWidget):
            def setUrl(self, *args, **kwargs):
                pass

        monkeypatch.setattr(desktop_module, "QWebEngineView", MockWebEngineView)


def test_backend_responds_success(monkeypatch):
    monkeypatch.setattr(desktop_module, "_get_json", lambda path, timeout=1.0: {"status": "healthy"})
    assert _backend_responds() is True


def test_backend_responds_failure(monkeypatch):
    def raise_err(path, timeout=1.0):
        raise ConnectionRefusedError("Backend not running")

    monkeypatch.setattr(desktop_module, "_get_json", raise_err)
    assert _backend_responds() is False


@pytest.mark.skipif(not DESKTOP_DEPS_AVAILABLE, reason="PySide6 is not installed")
def test_jarvis_desktop_init_initializes_wake_listener(qapp):
    """Ensure self.wake_listener is initialized to None and does not raise AttributeError."""
    window = JarvisDesktop(backend_process=None, prompt_key_on_startup=False)
    assert hasattr(window, "wake_listener")
    assert window.wake_listener is None
    assert window.api_key == ""
    assert isinstance(window.notified_ids, set)

    # Calling stop_wake_listening when wake_listener is None must not crash
    window.stop_wake_listening()
    assert window.wake_listener is None


@pytest.mark.skipif(not DESKTOP_DEPS_AVAILABLE, reason="PySide6 is not installed")
def test_jarvis_desktop_voice_failed_cleans_up(qapp):
    """Ensure voice_failed calls stop_wake_listening cleanly without AttributeError."""
    window = JarvisDesktop(backend_process=None, prompt_key_on_startup=False)
    with patch.object(desktop_module.QMessageBox, "warning") as mock_warn:
        # Simulate a voice failure event
        window.voice_failed("Simulated microphone error")
        assert window.wake_listener is None
        assert mock_warn.called


@pytest.mark.skipif(not DESKTOP_DEPS_AVAILABLE, reason="PySide6 is not installed")
def test_jarvis_desktop_close_event_without_wake_listener(qapp):
    """Ensure closing window when wake listening was never started does not crash."""
    from PySide6.QtGui import QCloseEvent

    window = JarvisDesktop(backend_process=None, prompt_key_on_startup=False)
    event = QCloseEvent()
    window.closeEvent(event)
    assert event.isAccepted()


@pytest.mark.skipif(not DESKTOP_DEPS_AVAILABLE, reason="PySide6 is not installed")
def test_jarvis_desktop_enable_wake_listening_missing_dependencies(qapp, monkeypatch):
    """Ensure missing sounddevice/vosk produces graceful user alert and does not crash."""
    window = JarvisDesktop(backend_process=None, prompt_key_on_startup=False)

    # Mock import failure for sounddevice
    original_import = __import__

    def mock_import(name, *args, **kwargs):
        if name in ("sounddevice", "vosk"):
            raise ImportError(f"No module named '{name}'", name=name)
        return original_import(name, *args, **kwargs)

    with patch("builtins.__import__", side_effect=mock_import):
        with patch.object(desktop_module.QMessageBox, "warning") as mock_warn:
            window.enable_wake_listening()
            assert mock_warn.called
            assert window.wake_listener is None


def test_main_handles_missing_desktop_dependencies(monkeypatch, capsys):
    monkeypatch.setattr(desktop_module, "DESKTOP_DEPS_AVAILABLE", False)
    result = main()
    assert result == 1
    captured = capsys.readouterr()
    assert "PySide6 and PySide6-WebEngine are required" in captured.err
