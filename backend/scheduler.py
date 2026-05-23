from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from .database import SessionLocal
from .models import Parent, MessageLog
from .zivit_agent import generate_reminder, generate_ideas
from .email_sender import send_email
from datetime import datetime

scheduler = BackgroundScheduler(timezone="Asia/Jerusalem")

def _send_to_all(msg_type: str):
    db = SessionLocal()
    try:
        parents = db.query(Parent).filter(Parent.active == True).all()
        for parent in parents:
            try:
                if msg_type == "reminder":
                    result = generate_reminder(parent)
                else:
                    result = generate_ideas(parent)

                success = send_email(parent.email, result["subject"], result["body"])
                log = MessageLog(
                    parent_id=parent.id,
                    type=msg_type,
                    subject=result["subject"],
                    content=result["body"],
                    sent_at=datetime.utcnow(),
                    status="sent" if success else "failed",
                )
                db.add(log)
                db.commit()
                print(f"[zivit] {msg_type} → {parent.name} ({parent.email}): {'ok' if success else 'FAILED'}")
            except Exception as e:
                print(f"[zivit] Error for {parent.name}: {e}")
    finally:
        db.close()

def send_reminder_to_all():
    _send_to_all("reminder")

def send_ideas_to_all():
    _send_to_all("ideas")

def start_scheduler():
    # תזכורות: ב׳ + ה׳ בשעה 09:00 (day_of_week=1,4 = Mon,Thu)
    scheduler.add_job(send_reminder_to_all, CronTrigger(day_of_week="1,4", hour=9, minute=0))
    # רעיונות: ראשון בשעה 09:00 (day_of_week=6 = Sun)
    scheduler.add_job(send_ideas_to_all, CronTrigger(day_of_week="6", hour=9, minute=0))
    scheduler.start()
    print("[zivit] Scheduler started — reminders Mon+Thu 09:00, ideas Sun 09:00")
