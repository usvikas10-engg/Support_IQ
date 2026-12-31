"""SupportIQ API, SQLite persistence, and bundled React frontend."""
import os
import sqlite3
from contextlib import asynccontextmanager, closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from .ml import DEPARTMENTS, load_or_train, predict, suggested_reply

ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv("SUPPORTIQ_DB", ROOT / "data" / "supportiq.sqlite3"))
CATEGORIES = tuple(DEPARTMENTS)
PRIORITIES = ("High","Medium","Low")
SENTIMENTS = ("Negative","Neutral","Positive")
STATUSES = ("Open","In progress","Resolved")
Category = Literal["Billing","Technical","Account","Orders","Feedback","General"]
Priority = Literal["Low","Medium","High"]
Sentiment = Literal["Negative","Neutral","Positive"]
Status = Literal["Open","In progress","Resolved"]

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def connection():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db

def initialize_db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(connection()) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, description TEXT NOT NULL, customer TEXT NOT NULL,
            category TEXT NOT NULL, priority TEXT NOT NULL, sentiment TEXT NOT NULL,
            department TEXT NOT NULL, status TEXT NOT NULL,
            suggested_reply TEXT NOT NULL,
            category_confidence REAL NOT NULL, priority_confidence REAL NOT NULL,
            sentiment_confidence REAL NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, resolved_at TEXT,
            is_demo INTEGER NOT NULL DEFAULT 0
        )""")
        db.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT)")
        if not db.execute("SELECT 1 FROM metadata WHERE key='seeded'").fetchone():
            if os.getenv("SUPPORTIQ_SEED_DEMO", "1") != "0":
                seed(db)
            db.execute("INSERT INTO metadata VALUES ('seeded', 'true')")

DEMO = [
    ("Duplicate payment on monthly plan","My card was charged twice for the same monthly subscription. Please refund the duplicate payment as soon as possible.","Maya Patel","Billing","High","Negative","Open",0),
    ("Unable to access team dashboard","The application is completely down and our team cannot load the dashboard. Critical operations have stopped.","Alex Morgan","Technical","High","Negative","In progress",0),
    ("Request to update email address","I would like to change the email address linked to my profile.","Priya Sharma","Account","Medium","Neutral","Open",0),
    ("Order has not arrived","My package was marked delivered but never arrived. It contains expensive equipment.","Daniel Kim","Orders","High","Negative","Open",1),
    ("Suggestion for dark mode scheduling","Please consider adding a feature to schedule dark mode automatically in the evenings.","Sara James","Feedback","Low","Neutral","Open",1),
    ("Invoice download request","Where can I download the receipt for last month's payment?","Jordan Lee","Billing","Low","Neutral","Resolved",1),
    ("API integration assistance","I need guidance connecting the webhook to our internal system.","Arjun Rao","Technical","Medium","Neutral","In progress",2),
    ("Excellent delivery experience","My package arrived ahead of schedule and in perfect condition. Thank you!","Emma Wilson","Orders","Low","Positive","Resolved",2),
    ("Password reset link expired","The verification code expires before I can log in to my account.","Taylor Smith","Account","Medium","Negative","In progress",2),
    ("Product demo request","I would like to arrange a demonstration of your product for my team.","Aisha Khan","General","Medium","Neutral","Open",3),
    ("Delayed refund","I have been waiting a week for my refund and still have no update.","Noah Chen","Billing","Medium","Negative","In progress",3),
    ("Search filter not responding","The search results are blank even though matching records exist.","Sam Rivera","Technical","Medium","Negative","Resolved",3),
    ("Return policy inquiry","How long is the normal product return window?","Isabel Brown","Orders","Low","Neutral","Resolved",4),
    ("Team permissions issue","Our team members lost access to their workspaces after a permissions change.","Riya Desai","Account","High","Negative","Open",4),
    ("Great product update","I really enjoy the new interface and it is much easier to navigate.","Owen Davis","Feedback","Low","Positive","Resolved",4),
    ("Payment method change","Please help me update the payment method before my next renewal.","Anika Shah","Billing","Medium","Neutral","Resolved",5),
    ("Browser compatibility","Which web browsers and operating systems are supported?","Liam Stone","Technical","Low","Neutral","Resolved",5),
    ("Support hours","What are your customer support opening hours?","Fatima Ali","General","Low","Neutral","Resolved",5),
    ("Unexpected renewal charge","I was billed after cancelling my plan and the unexpected charge is causing problems.","Chris Bell","Billing","High","Negative","Resolved",6),
    ("Order exchange assistance","I ordered the wrong size and cannot find a way to exchange it.","Mina Park","Orders","Medium","Negative","Resolved",6),
    ("Positive onboarding feedback","The new account registration is easy, thank you!","Leo Martin","Account","Low","Positive","Resolved",6),
    ("Feature request for reports","It would be useful to have customizable report categories.","Nina Gupta","Feedback","Medium","Neutral","Open",6)
]

def seed(db):
    base = datetime.now(timezone.utc)
    # Seed oldest first so ids reflect chronological creation.
    for i, (title, desc, customer, cat, pri, sent, status, days) in enumerate(reversed(DEMO)):
        created = (base - timedelta(days=days, minutes=2 + (len(DEMO)-i)*3)).isoformat(timespec="seconds")
        resolved = min(base, datetime.fromisoformat(created)+timedelta(hours=2)).isoformat(timespec="seconds") if status == "Resolved" else None
        db.execute("""INSERT INTO tickets (title,description,customer,category,priority,sentiment,department,status,
        suggested_reply,category_confidence,priority_confidence,sentiment_confidence,created_at,updated_at,resolved_at,is_demo)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)""", (title,desc,customer,cat,pri,sent,DEPARTMENTS[cat],status,
        suggested_reply(cat,pri,sent),0,0,0,created,resolved or created,resolved))

@asynccontextmanager
async def lifespan(app):
    app.state.models, app.state.metrics = load_or_train()
    initialize_db()
    yield

app = FastAPI(title="SupportIQ API", version="2.0.0", lifespan=lifespan)

class TextInput(BaseModel):
    title: str = Field(default="", max_length=120)
    description: str = Field(min_length=5,max_length=4000)
    @field_validator("description")
    @classmethod
    def validate_description(cls, text):
        if len(text.strip()) < 5:
            raise ValueError("Enter at least 5 meaningful characters.")
        return text.strip()

class TicketInput(TextInput):
    title: str = Field(min_length=3,max_length=120)
    customer: str = Field(default="Anonymous",max_length=100)
    category: Category | None = None
    priority: Priority | None = None
    sentiment: Sentiment | None = None
    @field_validator("title")
    @classmethod
    def validate_title(cls, title):
        if len(title.strip()) < 3:
            raise ValueError("Enter at least 3 meaningful characters.")
        return title.strip()

class TicketPatch(BaseModel):
    status: Status | None = None
    category: Category | None = None
    priority: Priority | None = None
    sentiment: Sentiment | None = None

def serialize(row):
    data = dict(row)
    data["reference"] = f"SI-{1000+data['id']}"
    data["is_demo"] = bool(data["is_demo"])
    return data

def ticket_by_id(db, ticket_id):
    row = db.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Ticket not found")
    return row

@app.get("/api/health")
def health():
    return {"status":"ok", "model":"ready"}

@app.post("/api/predict")
def analyze(payload: TextInput):
    return predict(app.state.models, f"{payload.title}. {payload.description}")

@app.get("/api/model")
def model_info():
    return app.state.metrics

@app.get("/api/tickets")
def list_tickets():
    with closing(connection()) as db:
        return [serialize(r) for r in db.execute("SELECT * FROM tickets ORDER BY id DESC")]

@app.get("/api/tickets/{ticket_id}")
def get_ticket(ticket_id: int):
    with closing(connection()) as db:
        return serialize(ticket_by_id(db,ticket_id))

@app.post("/api/tickets",status_code=201)
def create_ticket(payload: TicketInput):
    result = predict(app.state.models, f"{payload.title}. {payload.description}")
    cat = payload.category or result["category"]
    pri = payload.priority or result["priority"]
    sent = payload.sentiment or result["sentiment"]
    created = now()
    # A manual override does not inherit confidence from a different ML label.
    conf = {k: result["confidence"][k] if v == result[k] else 0 for k,v in
            {"category":cat,"priority":pri,"sentiment":sent}.items()}
    with closing(connection()) as db, db:
        cursor = db.execute("""INSERT INTO tickets (title,description,customer,category,priority,sentiment,department,status,
        suggested_reply,category_confidence,priority_confidence,sentiment_confidence,created_at,updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (payload.title,payload.description,payload.customer.strip() or "Anonymous",cat,pri,sent,DEPARTMENTS[cat],"Open",
         suggested_reply(cat,pri,sent),conf["category"],conf["priority"],conf["sentiment"],created,created))
        return serialize(ticket_by_id(db,cursor.lastrowid))

@app.patch("/api/tickets/{ticket_id}")
def update_ticket(ticket_id: int,payload: TicketPatch):
    with closing(connection()) as db, db:
        before = dict(ticket_by_id(db,ticket_id))
        updates = payload.model_dump(exclude_none=True)
        values = before | updates
        updated = now()
        resolved = before["resolved_at"]
        if before["status"] != values["status"]:
            resolved = updated if values["status"] == "Resolved" else None
        conf = [before[f"{k}_confidence"] if before[k] == values[k] else 0 for k in ("category","priority","sentiment")]
        db.execute("""UPDATE tickets SET category=?,priority=?,sentiment=?,department=?,status=?,suggested_reply=?,
        category_confidence=?,priority_confidence=?,sentiment_confidence=?,updated_at=?,resolved_at=? WHERE id=?""",
        (values["category"],values["priority"],values["sentiment"],DEPARTMENTS[values["category"]],values["status"],
         suggested_reply(values["category"],values["priority"],values["sentiment"]),*conf,updated,resolved,ticket_id))
        return serialize(ticket_by_id(db,ticket_id))

@app.get("/api/dashboard")
def dashboard():
    with closing(connection()) as db:
        rows = [dict(r) for r in db.execute("SELECT * FROM tickets")]
    current_day = datetime.now(timezone.utc).date()
    trend = []
    for offset in range(6,-1,-1):
        day = current_day - timedelta(days=offset)
        key = day.isoformat()
        trend.append({"date":key, "label":day.strftime("%d %b"),
                      "received":sum(r["created_at"].startswith(key) for r in rows),
                      "resolved":sum(bool(r["resolved_at"] and r["resolved_at"].startswith(key)) for r in rows)})
    status = {s:sum(r["status"] == s for r in rows) for s in STATUSES}
    return {"total":len(rows),"status":status,
            "high_priority":sum(r["priority"]=="High" and r["status"]!="Resolved" for r in rows),
            "categories":[{"name":s,"value":sum(r["category"]==s for r in rows)} for s in CATEGORIES],
            "sentiment":[{"name":s,"value":sum(r["sentiment"]==s for r in rows)} for s in SENTIMENTS],
            "priority":[{"name":s,"value":sum(r["priority"]==s for r in rows)} for s in PRIORITIES],
            "trend":trend,"demo_count":sum(r["is_demo"] for r in rows)}

# Keep API routes before the static mount.
if (ROOT / "static" / "index.html").is_file():
    app.mount("/",StaticFiles(directory=ROOT / "static",html=True),name="frontend")
