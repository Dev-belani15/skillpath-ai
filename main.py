"""ASGI entry point for Embarko/Railpack and direct Python execution."""
import os

os.environ.setdefault("SKILLPATH_SECURE_COOKIE", "1")
os.environ.setdefault("SKILLPATH_LOCAL_LLM", "0")

from app.main import app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), proxy_headers=True)
