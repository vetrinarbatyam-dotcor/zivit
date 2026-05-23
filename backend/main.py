import os
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from .database import engine, get_db, Base
from .models import Parent, MessageLog
from .scheduler import start_scheduler, send_reminder_to_all, send_ideas_to_all
import threading

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Zivit Agent")

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")

@app.on_event("startup")
def startup():
    threading.Thread(target=start_scheduler, daemon=True).start()

# ── Schemas ──────────────────────────────────────────────
class ParentCreate(BaseModel):
    name: str
    email: str
    child_name: str
    child_age: int
    context: Optional[str] = ""

class ParentUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    child_name: Optional[str] = None
    child_age: Optional[int] = None
    context: Optional[str] = None
    active: Optional[bool] = None

# ── Health ────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}

# ── Parents ───────────────────────────────────────────────
@app.get("/api/parents")
def list_parents(db: Session = Depends(get_db)):
    parents = db.query(Parent).order_by(Parent.id).all()
    return [_parent_dict(p) for p in parents]

@app.post("/api/parents", status_code=201)
def create_parent(data: ParentCreate, db: Session = Depends(get_db)):
    p = Parent(**data.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return _parent_dict(p)

@app.put("/api/parents/{pid}")
def update_parent(pid: int, data: ParentUpdate, db: Session = Depends(get_db)):
    p = db.query(Parent).filter(Parent.id == pid).first()
    if not p:
        raise HTTPException(404, "Parent not found")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return _parent_dict(p)

@app.delete("/api/parents/{pid}", status_code=204)
def delete_parent(pid: int, db: Session = Depends(get_db)):
    p = db.query(Parent).filter(Parent.id == pid).first()
    if not p:
        raise HTTPException(404, "Parent not found")
    db.delete(p)
    db.commit()

@app.get("/api/parents/{pid}/messages")
def get_messages(pid: int, db: Session = Depends(get_db)):
    logs = db.query(MessageLog).filter(MessageLog.parent_id == pid).order_by(MessageLog.sent_at.desc()).all()
    return [_log_dict(l) for l in logs]

# ── Manual triggers ───────────────────────────────────────
@app.post("/api/parents/{pid}/send-reminder")
def trigger_reminder(pid: int, db: Session = Depends(get_db)):
    p = db.query(Parent).filter(Parent.id == pid).first()
    if not p:
        raise HTTPException(404, "Parent not found")
    from .zivit_agent import generate_reminder
    from .email_sender import send_email
    result = generate_reminder(p)
    success = send_email(p.email, result["subject"], result["body"])
    log = MessageLog(parent_id=pid, type="reminder", subject=result["subject"],
                     content=result["body"], status="sent" if success else "failed")
    db.add(log)
    db.commit()
    return {"sent": success, "subject": result["subject"]}

@app.post("/api/parents/{pid}/send-ideas")
def trigger_ideas(pid: int, db: Session = Depends(get_db)):
    p = db.query(Parent).filter(Parent.id == pid).first()
    if not p:
        raise HTTPException(404, "Parent not found")
    from .zivit_agent import generate_ideas
    from .email_sender import send_email
    result = generate_ideas(p)
    success = send_email(p.email, result["subject"], result["body"])
    log = MessageLog(parent_id=pid, type="ideas", subject=result["subject"],
                     content=result["body"], status="sent" if success else "failed")
    db.add(log)
    db.commit()
    return {"sent": success, "subject": result["subject"]}

# ── Frontend ──────────────────────────────────────────────
@app.get("/")
def serve_dashboard():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

def _parent_dict(p):
    return {"id": p.id, "name": p.name, "email": p.email,
            "child_name": p.child_name, "child_age": p.child_age,
            "context": p.context, "active": p.active,
            "created_at": p.created_at.isoformat() if p.created_at else None}

def _log_dict(l):
    return {"id": l.id, "parent_id": l.parent_id, "type": l.type,
            "subject": l.subject, "content": l.content,
            "sent_at": l.sent_at.isoformat() if l.sent_at else None,
            "status": l.status}
