"""SkillPath's same-origin learning API. No provider credentials or paid APIs."""
import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictInt
from ml.engine import initial_mastery, model_info, predict_correct, update_mastery

from . import tutor
from .storage import ROOT, initialize, transaction

COOKIE = "skillpath_session"
UNLOCK = 0.65

def now(): return datetime.now(UTC).isoformat(timespec="microseconds")
def uid(): return uuid4().hex
def digest(token): return hashlib.sha256(token.encode()).hexdigest()

@lru_cache(maxsize=1)
def load():
    raw = json.loads((ROOT/"data"/"curriculum.json").read_text(encoding="utf-8"))
    skills = {x["id"]: x for x in raw["skills"]}
    questions = {x["id"]: x for x in raw["questions"]}
    if not skills or not questions or len(skills) != len(raw["skills"]) or len(questions) != len(raw["questions"]):
        raise ValueError("Curriculum must have a nonempty set of unique skills and questions.")
    for s in skills.values():
        if not set(s["prerequisites"]) <= skills.keys() or not any(q["skill_id"] == s["id"] for q in questions.values()):
            raise ValueError("Invalid curriculum prerequisite or empty skill.")
    return skills, questions

@asynccontextmanager
async def lifespan(app):
    load()
    initialize()
    yield

app = FastAPI(title="SkillPath AI", version="1.0.0", lifespan=lifespan)

@app.middleware("http")
async def safeguards(request, call_next):
    if request.url.path.startswith("/api/") and request.method not in {"GET","HEAD","OPTIONS"}:
        origin = request.headers.get("origin")
        if request.headers.get("sec-fetch-site") == "cross-site" or (origin and urlsplit(origin).netloc.lower() != request.headers.get("host","").lower()):
            return JSONResponse({"detail":"Use this app from its own website."},403)
    res = await call_next(request)
    if request.url.path.startswith("/api/"): res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["Referrer-Policy"] = "no-referrer"
    return res

class SessionBody(BaseModel):
    name: str | None = Field(default=None, max_length=50)

class AnswerBody(BaseModel):
    question_id: str = Field(min_length=1,max_length=160)
    choice: StrictInt = Field(ge=0,le=100)
    issuance_id: str | None = Field(default=None, max_length=80)

class TutorBody(BaseModel):
    question_id: str = Field(min_length=1,max_length=160)
    mode: Literal["hint","explain"]
    message: str = Field(default="", max_length=500)

def learner(db,request,required=True):
    t = request.cookies.get(COOKIE,"")
    cutoff = (datetime.now(UTC) - timedelta(days=30)).isoformat(timespec="microseconds")
    row = db.execute("SELECT id,name FROM learners WHERE credential=? AND created>=?", (digest(t),cutoff)).fetchone() if 1 <= len(t) <= 128 else None
    if required and not row: raise HTTPException(401,"Start a practice session first.")
    return row

@app.post("/api/session")
def session(request:Request,response:Response, body:SessionBody|None=None):
    # Ignore optional free text to avoid storing real children's names.
    with transaction(True) as db:
        row = learner(db,request,False)
        if row: return {"learner_id":row["id"],"name":row["name"]}
        # Expired browser sessions cannot be reclaimed with a copied stale token.
        cutoff = (datetime.now(UTC) - timedelta(days=30)).isoformat(timespec="microseconds")
        db.execute("DELETE FROM learners WHERE created<?", (cutoff,))
        lid, token = uid(), secrets.token_urlsafe(32)
        name = "Learner " + lid[:4].upper()
        db.execute("INSERT INTO learners VALUES(?,?,?,?)",(lid,digest(token),name,now()))
        secure = os.environ.get("SKILLPATH_SECURE_COOKIE","auto").lower()
        response.set_cookie(COOKIE, token, max_age=60*60*24*30, httponly=True, samesite="lax",
                            secure=(request.url.scheme=="https" if secure=="auto" else secure in ("1","true","on")),path="/")
        return {"learner_id":lid,"name":name}

@app.delete("/api/session")
def erase(request:Request,response:Response):
    with transaction(True) as db:
        row = learner(db,request)
        db.execute("DELETE FROM learners WHERE id=?",(row["id"],))
    response.delete_cookie(COOKIE)
    return {"deleted":True}

def skill_states(db,lid):
    skills,_ = load()
    prog = {r["skill"]:r for r in db.execute("SELECT * FROM progress WHERE learner=?",(lid,))}
    rows = []
    for sid,s in skills.items():
        p = prog.get(sid)
        m = float(p["mastery"] if p else initial_mastery(sid))
        rows.append(dict(id=sid,title=s["title"],description=s["description"],prerequisites=s["prerequisites"],
                         mastery=m, predicted_correct=float(predict_correct(m,sid)), attempts=p["total"] if p else 0,
                         correct=p["correct"] if p else 0,last_practice=p["last_practice"] if p else None))
    by = {s["id"]:s for s in rows}
    for s in rows:
        s["ready"] = all(by[k]["attempts"]>=2 and by[k]["mastery"]>=UNLOCK for k in s["prerequisites"])
    return rows

def recommend(rows):
    ready = [s for s in rows if s["ready"]] or rows
    weak = [s for s in ready if s["attempts"] and s["mastery"]<UNLOCK]
    fresh = [s for s in ready if not s["attempts"]]
    def result(s,reason): return {"skill_id":s["id"],"title":s["title"],"reason":reason}
    if weak:
        s = min(weak,key=lambda s:(s["mastery"],s["last_practice"]))
        return result(s,"Your recent answers suggest another example here before moving on.")
    if fresh:
        s=fresh[0]
        return result(s,"Your prerequisite skills are ready. Try this next step." if s["prerequisites"] else "Start here to find your practice level; no earlier skill is required.")
    # A high initial or learned probability alone does not count as repeated evidence.
    short=[s for s in ready if s["attempts"]<2]
    if short: return result(short[0],"Try another question so one answer alone does not unlock a new skill.")
    due=[s for s in ready if (datetime.now(UTC)-datetime.fromisoformat(s["last_practice"])).days>=3]
    if due: return result(min(due,key=lambda s:s["last_practice"]),"Revisit this skill after a few days away.")
    s=min(ready,key=lambda s:(s["mastery"],s["last_practice"]))
    return result(s,"Of the skills available for review, this one has the most room to grow.")

@app.get("/api/health")
def health():
    try:
        with transaction() as db:
            db.execute("SELECT id FROM learners LIMIT 1").fetchone()
    except sqlite3.Error:
        raise HTTPException(503,"Learning storage is temporarily unavailable.")
    return {"status":"ok","model":model_info(),"tutor":tutor.status()}

@app.get("/api/model")
def model(): return model_info()

@app.get("/api/dashboard")
def dashboard(request:Request):
    with transaction() as db:
        u=learner(db,request); lid=u["id"]; rows=skill_states(db,lid)
        items=db.execute("SELECT skill,question,graded,result FROM tickets WHERE learner=? AND result IS NOT NULL ORDER BY graded DESC LIMIT 10",(lid,)).fetchall()
        recent=[{"skill_id":r["skill"],"question_id":r["question"],"created_at":r["graded"],"correct":json.loads(r["result"])["correct"]} for r in items]
        last_miss=db.execute("SELECT MAX(graded) FROM tickets WHERE learner=? AND result IS NOT NULL AND json_extract(result,'$.correct')=0",(lid,)).fetchone()[0] or ""
        streak=db.execute("SELECT COUNT(*) FROM tickets WHERE learner=? AND graded>?",(lid,last_miss)).fetchone()[0]
        return {"learner":dict(u),"skills":rows,"recommended":recommend(rows),"recent":recent,"model":model_info(),
                "stats":{"attempts":sum(s["attempts"] for s in rows),"correct":sum(s["correct"] for s in rows),"streak":streak}}

@app.get("/api/skills/{skill_id}")
def detail(skill_id:str,request:Request):
    with transaction() as db:
        u=learner(db,request); s=next((s for s in skill_states(db,u["id"]) if s["id"]==skill_id),None)
        if not s: raise HTTPException(404,"Unknown skill.")
        return {**s,"lesson":load()[0][skill_id]["lesson"]}

def choose_question(db,lid,s):
    _,questions=load(); options=[q for q in questions.values() if q["skill_id"]==s["id"]]
    history={r["question"]:r for r in db.execute("SELECT question,COUNT(*) AS n,MAX(graded) AS seen FROM tickets WHERE learner=? AND skill=? AND graded IS NOT NULL GROUP BY question",(lid,s["id"]))}
    last=max(history,key=lambda k:history[k]["seen"],default=None)
    tier=0 if s["attempts"]==0 or s["mastery"]<.45 else (1 if s["mastery"]<.78 else 2)
    levels={"foundation":0,"practice":1,"challenge":2}
    # Avoid immediate repeats, show new material first, then match difficulty.
    def rank(q):
        h=history.get(q["id"])
        return (q["id"]==last, h["n"] if h else 0, abs(levels.get(q["difficulty"],1)-tier),h["seen"] if h else "",q["id"])
    return min(options,key=rank)

@app.get("/api/next")
def next_question(request:Request,skill_id:str|None=None):
    with transaction(True) as db:
        u=learner(db,request); lid=u["id"]; skills,questions=load()
        rows=skill_states(db,lid); sid=skill_id or recommend(rows)["skill_id"]
        s=next((s for s in rows if s["id"]==sid),None)
        if not s: raise HTTPException(404,"Unknown skill.")
        ticket=db.execute("SELECT id,question FROM tickets WHERE learner=? AND skill=? AND result IS NULL",(lid,sid)).fetchone()
        if ticket: q=questions[ticket["question"]]; nonce=ticket["id"]
        else:
            q=choose_question(db,lid,s); nonce=uid()
            db.execute("INSERT INTO tickets(id,learner,question,skill,created) VALUES(?,?,?,?,?)",(nonce,lid,q["id"],sid,now()))
        return {k:q[k] for k in ("id","skill_id","prompt","choices","difficulty")} | {"issuance_id":nonce,"kind":q.get("kind","multiple_choice"),"lesson":skills[sid]["lesson"],"title":s["title"]}

@app.post("/api/answer")
def grade(body:AnswerBody,request:Request):
    with transaction(True) as db:
        u=learner(db,request); lid=u["id"]
        if body.issuance_id:
            t=db.execute("SELECT * FROM tickets WHERE learner=? AND question=? AND id=?",(lid,body.question_id,body.issuance_id)).fetchone()
        else:
            t=db.execute("SELECT * FROM tickets WHERE learner=? AND question=? ORDER BY created DESC LIMIT 1",(lid,body.question_id)).fetchone()
        if not t: raise HTTPException(409,"Request this question before submitting an answer.")
        if t["result"]:
            if body.choice!=t["choice"]: raise HTTPException(409,"This attempt has already been graded.")
            return json.loads(t["result"])
        q=load()[1].get(t["question"])
        if not q: raise HTTPException(409,"This question is no longer in the curriculum.")
        if not 0<=body.choice<len(q["choices"]): raise HTTPException(422,"Choice is outside the available answers.")
        sid=q["skill_id"]; prior=db.execute("SELECT mastery FROM progress WHERE learner=? AND skill=?",(lid,sid)).fetchone()
        before=float(prior["mastery"] if prior else initial_mastery(sid))
        correct=body.choice==q["correct_choice"]
        after=float(update_mastery(before,correct,sid)); stamp=now()
        db.execute("""INSERT INTO progress(learner,skill,mastery,total,correct,last_practice) VALUES(?,?,?,1,?,?)
                      ON CONFLICT(learner,skill) DO UPDATE SET mastery=excluded.mastery,total=progress.total+1,
                      correct=progress.correct+excluded.correct,last_practice=excluded.last_practice""",(lid,sid,after,int(correct),stamp))
        result={"correct":correct,"correct_choice":q["correct_choice"],"explanation":q["explanation"],"mastery_before":before,
                "mastery_after":after,"skill_id":sid,"next_recommendation":recommend(skill_states(db,lid))}
        db.execute("UPDATE tickets SET result=?,choice=?,graded=? WHERE id=?",(json.dumps(result),body.choice,stamp,t["id"]))
        return result

@app.post("/api/tutor")
def help_tutor(body:TutorBody,request:Request):
    with transaction() as db:
        u=learner(db,request)
        t=db.execute("SELECT result FROM tickets WHERE learner=? AND question=? ORDER BY created DESC LIMIT 1",(u["id"],body.question_id)).fetchone()
        if not t: raise HTTPException(409,"Open the question before asking for a hint.")
        if body.mode=="explain" and not t["result"]: raise HTTPException(409,"Submit an answer first, or request a hint.")
        q=load()[1].get(body.question_id)
        if not q: raise HTTPException(404,"Unknown question.")
    return tutor.reply(q,body.mode,body.message)

@app.api_route("/api/{path:path}",methods=["GET","POST","PUT","PATCH","DELETE"])
def missing_api(path:str): raise HTTPException(404,"Unknown API endpoint.")

# Serve only the web directory; the DB, environment, question bank and source are never static assets.
app.mount("/static", StaticFiles(directory=str(ROOT/"web"),check_dir=False),name="static")
app.mount("/", StaticFiles(directory=str(ROOT/"web"),html=True,check_dir=False),name="web")
