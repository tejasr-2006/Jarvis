from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .auth import router

STATIC_DIR = Path(__file__).resolve().parent / "static"

def install_auth(app: FastAPI):
    """Install JARVIS auth API and its login UI into an existing FastAPI app."""
    app.include_router(router)
    app.mount("/auth-assets", StaticFiles(directory=str(STATIC_DIR)), name="jarvis-auth-assets")

    @app.get("/login", include_in_schema=False)
    async def jarvis_login_page():
        return FileResponse(STATIC_DIR / "index.html")
