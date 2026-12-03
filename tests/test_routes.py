from collections import Counter
from fastapi.routing import APIRoute, _IncludedRouter
from app.main import app


def test_no_duplicate_routes():
    """Verify no duplicate (method, path) route combinations exist on app."""
    routes = []
    for r in app.routes:
        if isinstance(r, APIRoute):
            for m in r.methods:
                if m != "HEAD":
                    routes.append((m, r.path))

    # Specifically check GET /dashboard
    dashboard_get_routes = [r for r in routes if r == ("GET", "/dashboard")]
    assert len(dashboard_get_routes) == 1, f"GET /dashboard must only be registered once, found: {len(dashboard_get_routes)}"

    counts = Counter(routes)
    duplicates = [route for route, count in counts.items() if count > 1]
    assert not duplicates, f"Duplicate routes found on app: {duplicates}"


def test_static_console_routes_serve_valid_html(client):
    """Test all top-level web consoles are served correctly."""
    endpoints = {
        "/app": "Personal AI",
        "/workspace": "Workspace",
        "/dashboard": "Dashboard",
        "/voice": "Voice Console",
        "/computer-console": "Computer Control",
        "/mobile": "JARVIS Mobile",
        "/knowledge-library": "Knowledge Library",
    }
    for path, expected_text in endpoints.items():
        response = client.get(path)
        assert response.status_code == 200, f"Route {path} failed with {response.status_code}"
        assert expected_text.lower() in response.text.lower(), f"Expected '{expected_text}' in {path} response"


def test_mobile_pwa_assets(client):
    manifest = client.get("/mobile/manifest.webmanifest")
    assert manifest.status_code == 200
    assert "application/manifest+json" in manifest.headers.get("content-type", "")

    icon = client.get("/mobile/icon.svg")
    assert icon.status_code == 200
    assert "image/svg+xml" in icon.headers.get("content-type", "")

    sw = client.get("/mobile/service-worker.js")
    assert sw.status_code == 200
    assert "javascript" in sw.headers.get("content-type", "")


def test_security_middleware_headers(client, auth_headers):
    response = client.get("/health")
    assert response.status_code == 200
    headers = response.headers
    assert "x-request-id" in headers
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["permissions-policy"] == "camera=(), microphone=(), geolocation=()"


def test_sensitive_paths_receive_no_store_header(client, auth_headers):
    # Sensitive routes should have Cache-Control: no-store
    response = client.get("/security/policy", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers.get("cache-control") == "no-store"

    response_ops = client.get("/operations/health", headers=auth_headers)
    assert response_ops.status_code == 200
    assert response_ops.headers.get("cache-control") == "no-store"
