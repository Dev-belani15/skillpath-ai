"""Embarko entry point. Keep the public demo server API-free and HTTPS-only."""
import os

import uvicorn

if __name__ == "__main__":
    os.environ.setdefault("SKILLPATH_SECURE_COOKIE", "1")
    os.environ.setdefault("SKILLPATH_LOCAL_LLM", "0")
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), proxy_headers=True)
