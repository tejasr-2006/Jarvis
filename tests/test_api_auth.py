import pytest
from app.config import settings


PROTECTED_GET_ENDPOINTS = [
    "/ai/provider",
    "/tools",
    "/monitor/status",
    "/briefing",
    "/tasks",
    "/reminders",
    "/notifications",
    "/memory/facts",
    "/security/policy",
    "/security/threats",
    "/operations/audit",
    "/operations/health",
    "/integrations/email/high-priority",
    "/assistant/capabilities",
    "/dashboard/overview",
    "/knowledge/documents",
    "/smart-scheduling/proposals",
    "/computer/actions",
]

PUBLIC_GET_ENDPOINTS = [
    "/",
    "/health",
    "/dashboard/status",
    "/integrations/health",
    "/integrations/email/health",
    "/integrations/fitness/health",
    "/dashboard",
    "/app",
    "/workspace",
    "/voice",
    "/computer-console",
    "/mobile",
    "/knowledge-library",
]


def test_auth_locked_when_key_unconfigured(client, monkeypatch):
    """When JARVIS_API_KEY is not set or default, returns 503 Service Unavailable."""
    monkeypatch.setattr(settings, "JARVIS_API_KEY", "")
    response = client.get("/ai/provider")
    assert response.status_code == 503
    assert "JARVIS control API is locked" in response.json()["detail"]

    monkeypatch.setattr(settings, "JARVIS_API_KEY", "replace-with-a-long-random-secret")
    response2 = client.get("/ai/provider")
    assert response2.status_code == 503


@pytest.mark.parametrize("path", PROTECTED_GET_ENDPOINTS)
def test_protected_endpoints_reject_missing_auth(client, auth_key, path):
    """Protected endpoints must reject requests without X-JARVIS-API-Key."""
    response = client.get(path)
    assert response.status_code == 401
    assert "Invalid or missing JARVIS API key" in response.json()["detail"]


@pytest.mark.parametrize("path", PROTECTED_GET_ENDPOINTS)
def test_protected_endpoints_reject_invalid_key(client, auth_key, path):
    """Protected endpoints must reject mismatched API keys."""
    response = client.get(path, headers={"X-JARVIS-API-Key": "wrong-key-value"})
    assert response.status_code == 401


@pytest.mark.parametrize("path", PUBLIC_GET_ENDPOINTS)
def test_public_endpoints_accessible_without_auth(client, auth_key, path):
    """Public health checks, root, and static UI shells must remain accessible without auth."""
    from unittest.mock import AsyncMock, patch
    from app.integrations.email_manager import EmailManagerClient
    from app.integrations.fitness_manager import FitnessManagerClient

    with patch.object(EmailManagerClient, "health_check", new_callable=AsyncMock, return_value={"status": "ok"}), \
         patch.object(FitnessManagerClient, "health_check", new_callable=AsyncMock, return_value={"status": "ok"}):
        response = client.get(path)
        assert response.status_code == 200


def test_protected_post_command_auth(client, auth_key, auth_headers):
    # Missing key -> 401
    res1 = client.post("/command", json={"command": "test command"})
    assert res1.status_code == 401

    # Wrong key -> 401
    res2 = client.post("/command", json={"command": "test command"}, headers={"X-JARVIS-API-Key": "bad"})
    assert res2.status_code == 401


def test_ai_provider_authenticated_success(client, auth_headers):
    response = client.get("/ai/provider", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "provider" in data
    assert "model" in data
    assert "local_inference" in data
    # Ensure no secrets leak
    assert "key" not in str(data).lower()
