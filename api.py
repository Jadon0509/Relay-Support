"""FastAPI adapter with bearer capabilities and transactional state updates."""
import hmac
import json
import os
import secrets
import sqlite3
import urllib.request
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import relay

app = FastAPI(title="Relay Support")
DB = Path(os.getenv("RELAY_DB", "relay.db"))


class Chat(BaseModel):
    text: str = Field(min_length=1, max_length=600)


class Decision(BaseModel):
    code: str
    action: str


def llm(prompt):
    payload = {"model": os.environ["RELAY_MODEL"], "stream": False, "prompt": prompt,
               "options": {"temperature": 0, "num_predict": 100}}
    url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    req = urllib.request.Request(url + "/api/generate", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)["response"]


def connect():
    conn = sqlite3.connect(DB, timeout=5)
    conn.execute("CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, rev INTEGER, body TEXT)")
    return conn


def update(auth, transform=None):
    if not auth.startswith("Bearer "):
        raise HTTPException(401, "Start a new session")
    key = auth[7:]
    with closing(connect()) as db, db:
        row = db.execute("SELECT rev, body FROM sessions WHERE id=?", (key,)).fetchone()
        if not row:
            raise HTTPException(401, "Unknown session")
        rev, body = row
        state = json.loads(body)
        if transform:
            try:
                transform(state)
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
            write = db.execute("UPDATE sessions SET rev=rev+1,body=? WHERE id=? AND rev=?",
                               (json.dumps(state), key, rev))
            if not write.rowcount:
                raise HTTPException(409, "Conversation changed. Refresh before retrying.")
        return state


@app.get("/health")
def health():
    return {"ready": True}


@app.post("/session")
def start():
    key = secrets.token_urlsafe(32)
    with closing(connect()) as db, db:
        db.execute("INSERT INTO sessions VALUES (?,0,?)", (key, json.dumps(relay.new())))
    return {"token": key}


@app.get("/state")
def state(authorization: str = Header("")):
    return update(authorization)


@app.post("/chat")
def chat(body: Chat, authorization: str = Header("")):
    generate = llm if os.getenv("RELAY_MODEL") else None
    return update(authorization, lambda s: relay.chat(s, body.text, generate))


@app.post("/review")
def review(body: Decision, authorization: str = Header(""), x_reviewer: str = Header("")):
    secret = os.getenv("RELAY_REVIEWER")
    if not secret or not hmac.compare_digest(secret.encode(), x_reviewer.encode()):
        raise HTTPException(403, "Reviewer key required")
    return update(authorization, lambda s: relay.decide(s, body.code, body.action))


if Path("public").is_dir():
    app.mount("/", StaticFiles(directory="public", html=True))
