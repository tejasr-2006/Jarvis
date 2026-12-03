from fastapi import FastAPI, Depends

from jarvis_auth import install_auth, get_current_user

app = FastAPI(title="JARVIS - Authentication Demo")
install_auth(app)

@app.get("/")
def root():
    return {"app": "JARVIS", "message": "Authentication module is running", "login": "/login"}

@app.get("/api/private")
def private_example(user=Depends(get_current_user)):
    return {"message": f"Welcome to JARVIS, {user['full_name']}", "user": user}
