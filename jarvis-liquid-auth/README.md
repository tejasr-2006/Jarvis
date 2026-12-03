# JARVIS Liquid Glass Authentication Module

A modular sign-in/sign-up UI and FastAPI authentication module designed to plug into your existing JARVIS backend. The interface uses plain HTML, CSS and JavaScript. Authentication uses SQLite, Argon2 password hashing and signed JWTs stored in HttpOnly cookies.

## 1. Requirements

- Python 3.10+
- Your existing JARVIS FastAPI environment

## 2. Install dependencies

From this project folder (or add these packages to your JARVIS environment):

```powershell
pip install -r requirements-auth.txt
```

## 3. Configure the secret

Generate a strong secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Set it in PowerShell for the current terminal:

```powershell
$env:JARVIS_AUTH_SECRET="PASTE_THE_GENERATED_SECRET_HERE"
$env:JARVIS_AUTH_COOKIE_SECURE="false"
$env:JARVIS_ALLOW_REGISTRATION="true"
```

For production behind HTTPS, set `JARVIS_AUTH_COOKIE_SECURE=true`.

Do not commit your secret or `.env` file to Git.

## 4. Run the standalone demo

```powershell
uvicorn app:app --reload --port 8000
```

Open:

- Login UI: http://127.0.0.1:8000/login
- API docs: http://127.0.0.1:8000/docs
- Health/demo root: http://127.0.0.1:8000/

Create an account from the UI, sign out, then sign back in. The database is created automatically at `data/jarvis_auth.db`.

## 5. Integrate into your existing JARVIS

Copy the `jarvis_auth` folder into the same Python project level as your existing `app` package. Keep your current JARVIS `app/main.py`; do not replace it with the demo `app.py`.

In your existing `app/main.py`, after creating your FastAPI instance, add:

```python
from jarvis_auth import install_auth

app = FastAPI(...)  # keep your existing app initialization
install_auth(app)
```

The module adds:

- `GET /login` — login/sign-up interface
- `POST /api/auth/register` — create account
- `POST /api/auth/login` — sign in
- `GET /api/auth/me` — current authenticated user
- `POST /api/auth/logout` — sign out
- `/auth-assets/...` — frontend CSS and JavaScript

If your JARVIS app already has a `/login` route or `/auth-assets` mount, choose different paths in `jarvis_auth/integration.py` to avoid route conflicts.

## 6. Protect JARVIS endpoints

Use the dependency on endpoints that should require a signed-in user:

```python
from fastapi import Depends
from jarvis_auth import get_current_user

@app.get("/api/tasks")
async def get_tasks(user=Depends(get_current_user)):
    # Use user["id"] to scope data to this account.
    return {"owner": user["email"], "tasks": []}
```

Add `Depends(get_current_user)` to the API routes you want to protect. Do not assume that displaying the login page protects your existing APIs automatically.

## 7. Environment settings

| Variable | Purpose | Default |
|---|---|---|
| `JARVIS_AUTH_SECRET` | JWT signing secret (required, 32+ chars) | none |
| `JARVIS_AUTH_DB` | SQLite database path | `data/jarvis_auth.db` |
| `JARVIS_AUTH_TOKEN_MINUTES` | Session lifetime | `720` |
| `JARVIS_AUTH_COOKIE_SECURE` | Secure cookie over HTTPS | `false` |
| `JARVIS_ALLOW_REGISTRATION` | Allow new registrations | `true` |

After creating your own account, set `JARVIS_ALLOW_REGISTRATION=false` and restart JARVIS if you do not want public sign-up.

## Security and integration notes

- Passwords are hashed with Argon2; plaintext passwords are never stored.
- The browser session cookie is HttpOnly and SameSite=Lax.
- For deployment, use HTTPS and set `JARVIS_AUTH_COOKIE_SECURE=true`.
- Add rate limiting, account recovery, audit logging and a CSRF strategy before exposing this to the public internet.
- This starter module authenticates users but does not yet implement roles, multi-user data isolation across every JARVIS feature, or password reset.
- The current frontend is served by the same FastAPI origin, avoiding a separate frontend CORS setup.
- The SQLite database stores authentication identities only. It does not modify your Email Manager or Fitness Manager databases.
