import smtplib
import os
import urllib.request
import urllib.parse
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_email(to_email: str, subject: str, body: str) -> bool:
    url = os.getenv("GMAIL_API_URL", "")
    token = os.getenv("GMAIL_API_TOKEN", "")

    if url and token:
        try:
            return _send_via_apps_script(url, token, to_email, subject, body)
        except Exception as e:
            print(f"[zivit] Apps Script failed, trying SMTP: {e}")

    return _send_via_smtp(to_email, subject, body)

def _send_via_apps_script(url: str, token: str, to_email: str, subject: str, body: str) -> bool:
    params = {
        "token": token,
        "action": "send",
        "to": to_email,
        "subject": subject,
        "body": body,
    }
    encoded = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(
        url, data=encoded,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        result = json.loads(resp.read().decode())
        if not result.get("success"):
            raise RuntimeError(f"Apps Script error: {result}")
        return True

def _send_via_smtp(to_email: str, subject: str, body: str) -> bool:
    sender = os.getenv("EMAIL_SENDER", "vetrinarbatyam@gmail.com")
    password = os.getenv("GMAIL_APP_PASSWORD", "")
    if not password:
        raise RuntimeError("No Gmail App Password")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"זיווית | סוכנת קשרים <{sender}>"
    msg["To"] = to_email
    html_body = body.replace("\n", "<br>")
    msg.attach(MIMEText(body, "plain", "utf-8"))
    msg.attach(MIMEText(f"<div dir='rtl'>{html_body}</div>", "html", "utf-8"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(sender, password)
            smtp.sendmail(sender, to_email, msg.as_string())
        return True
    except Exception as e:
        print(f"[zivit] SMTP error: {e}")
        return False
