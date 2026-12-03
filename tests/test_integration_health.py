from unittest.mock import AsyncMock, patch
import pytest
from app.integrations.email_manager import EmailManagerClient
from app.integrations.fitness_manager import FitnessManagerClient


def test_email_health_connected(client):
    with patch.object(EmailManagerClient, "health_check", new_callable=AsyncMock) as mock_health:
        mock_health.return_value = {"status": "ok", "service": "email_manager"}
        response = client.get("/integrations/email/health")
        assert response.status_code == 200
        body = response.json()
        assert body["service"] == "email_manager"
        assert body["status"] == "connected"
        assert body["response"]["status"] == "ok"


def test_email_health_unavailable(client):
    with patch.object(EmailManagerClient, "health_check", side_effect=RuntimeError("Cannot connect")):
        response = client.get("/integrations/email/health")
        assert response.status_code == 502
        assert "email_manager is unavailable" in response.json()["detail"]


def test_fitness_health_connected(client):
    with patch.object(FitnessManagerClient, "health_check", new_callable=AsyncMock) as mock_health:
        mock_health.return_value = {"status": "healthy", "service": "fitness_manager"}
        response = client.get("/integrations/fitness/health")
        assert response.status_code == 200
        body = response.json()
        assert body["service"] == "fitness_manager"
        assert body["status"] == "connected"


def test_fitness_health_unavailable(client):
    with patch.object(FitnessManagerClient, "health_check", side_effect=RuntimeError("Connection refused")):
        response = client.get("/integrations/fitness/health")
        assert response.status_code == 502
        assert "fitness_manager is unavailable" in response.json()["detail"]


def test_combined_integrations_health_all_connected(client):
    with patch.object(EmailManagerClient, "health_check", new_callable=AsyncMock) as mock_email, \
         patch.object(FitnessManagerClient, "health_check", new_callable=AsyncMock) as mock_fitness:
        mock_email.return_value = {"status": "ok"}
        mock_fitness.return_value = {"status": "ok"}

        response = client.get("/integrations/health")
        assert response.status_code == 200
        data = response.json()
        assert data["email_manager"]["status"] == "connected"
        assert data["fitness_manager"]["status"] == "connected"


def test_combined_integrations_health_partial_failure(client):
    with patch.object(EmailManagerClient, "health_check", new_callable=AsyncMock) as mock_email, \
         patch.object(FitnessManagerClient, "health_check", side_effect=Exception("Offline")):
        mock_email.return_value = {"status": "ok"}

        response = client.get("/integrations/health")
        assert response.status_code == 200
        data = response.json()
        assert data["email_manager"]["status"] == "connected"
        assert data["fitness_manager"]["status"] == "unavailable"


def test_dashboard_status_healthy(client):
    with patch.object(EmailManagerClient, "health_check", new_callable=AsyncMock) as mock_email, \
         patch.object(FitnessManagerClient, "health_check", new_callable=AsyncMock) as mock_fitness:
        mock_email.return_value = {"status": "ok"}
        mock_fitness.return_value = {"status": "ok"}

        response = client.get("/dashboard/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        services = {s["name"]: s["status"] for s in data["services"]}
        assert services["Email Manager"] == "connected"
        assert services["Fitness Manager"] == "connected"


def test_dashboard_status_degraded_when_service_down(client):
    with patch.object(EmailManagerClient, "health_check", side_effect=Exception("Down")), \
         patch.object(FitnessManagerClient, "health_check", new_callable=AsyncMock) as mock_fitness:
        mock_fitness.return_value = {"status": "ok"}

        response = client.get("/dashboard/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        services = {s["name"]: s["status"] for s in data["services"]}
        assert services["Email Manager"] == "unavailable"
        assert services["Fitness Manager"] == "connected"


def test_email_high_priority_success(client, auth_headers):
    mock_emails = [{"id": "1", "subject": "Urgent review", "from": "boss@work.com"}]
    with patch.object(EmailManagerClient, "get_high_priority_emails", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_emails
        response = client.get("/integrations/email/high-priority", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["emails"] == mock_emails


def test_email_high_priority_error_handling(client, auth_headers):
    with patch.object(EmailManagerClient, "get_high_priority_emails", side_effect=Exception("Timeout")):
        response = client.get("/integrations/email/high-priority", headers=auth_headers)
        assert response.status_code == 502
        assert "Could not retrieve high-priority emails" in response.json()["detail"]
