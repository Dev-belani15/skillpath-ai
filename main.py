"""SkillPath V4 conversational career discovery; default fully API-free."""
from pathlib import Path
from typing import Annotated
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints, StrictBool
import logging
import os
import time
from collections import deque
from threading import Lock

app=FastAPI(title="SkillPath – Contextual Career Guide",version="4.0.0")
logger=logging.getLogger(__name__)
# Strict global limit: activation should not turn an anonymous demo into an
# unlimited paid proxy. This intentionally applies even behind shared proxies.
_provider_calls=deque()
_provider_lock=Lock()
def provider_budget():
    now=time.monotonic()
    with _provider_lock:
        while _provider_calls and now-_provider_calls[0]>3600:
            _provider_calls.popleft()
        if len(_provider_calls)>=30 or sum(now-t<60 for t in _provider_calls)>=5:
            return False
        _provider_calls.append(now)
        return True
Reply=Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=400)]
class Conversation(BaseModel):
    history:list[Reply]=Field(default_factory=list,max_length=20)
class Followup(Conversation):
    consent:StrictBool=False
class Interpret(Conversation):
    text:Reply
    consent:StrictBool=False

@app.middleware("http")
async def privacy_and_limits(request:Request,call_next):
    if request.url.path.startswith("/api/"):
        try:
            if int(request.headers.get("content-length","0"))>50_000:
                return JSONResponse({"detail":"The conversation is too large."},413,headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer"})
        except ValueError:
            return JSONResponse({"detail":"Invalid request length."},400,headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer"})
    res=await call_next(request)
    if request.url.path.startswith("/api/"):
        res.headers["Cache-Control"]="no-store"
    res.headers["X-Content-Type-Options"]="nosniff"
    res.headers["Referrer-Policy"]="no-referrer"
    return res

@app.get("/api/health")
def health():
    from provider import configured
    from knowledge import DOMAINS
    tracks=[t for d in DOMAINS.values() for t in d["tracks"].values()]
    return {"status":"ok","provider_configured":configured(),"version":"4.0","domains":len(DOMAINS),"specialties":len(tracks),"projects":sum(len(t["projects"]) for t in tracks),"milestones":sum(len(t["milestones"]) for t in tracks),"engine":"contextual knowledge catalog + deterministic dialogue","trained_career_model":False}

@app.post("/api/conversation")
def conversation(body:Conversation):
    from dialogue import next_turn
    from roadmap import build_roadmap
    try:
        result=next_turn(body.history)
        if result.get("done"):
            result={**result,"roadmap":build_roadmap(result["context"])}
        return result
    except (ValueError,KeyError) as e:
        logger.warning("Rejected invalid conversation state (%s)",type(e).__name__)
        raise HTTPException(status_code=422,detail="This conversation state is not valid. Go back one reply or start again.") from None

@app.post("/api/interpret")
def interpret(body:Interpret):
    from dialogue import next_turn
    from provider import configured,interpret_choice
    if not body.consent:
        raise HTTPException(403,"Optional external interpretation requires your permission for this response.")
    if not configured():
        return {"choice":None,"source":"unavailable"}
    result=next_turn(body.history)
    if result.get("done") or not result.get("suggestions"):
        return {"choice":None,"source":"fallback"}
    if not provider_budget():
        return {"choice":None,"source":"fallback","message":"The optional request limit has been reached; continue without the external model."}
    return interpret_choice(body.text,result["question"],result["suggestions"])

@app.post("/api/followup")
def followup(body:Followup):
    from dialogue import next_turn
    from provider import configured,generate_followup
    if not body.consent:
        raise HTTPException(403,"Optional external follow-ups require your permission for this response.")
    fallback={"question":None,"source":"fallback"}
    if not configured():
        return {"question":None,"source":"unavailable"}
    if not body.history:
        return fallback
    result=next_turn(body.history)
    if result.get("done") or not result.get("suggestions") or not provider_budget():
        return fallback
    return generate_followup(body.history[-1],result["question"],result["suggestions"],{**result["context"],"phase":result["phase"]})

app.mount("/",StaticFiles(directory=Path(__file__).parent/"web",html=True),name="web")
if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="0.0.0.0" if "PORT" in os.environ else "127.0.0.1",port=int(os.environ.get("PORT","8000")))
