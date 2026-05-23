import subprocess
import json

SYSTEM_PROMPT = (
    "אתה זיווית — פסיכולוגית ומומחית קשרים בין הורים לילדים בוגרים. "
    "אתה כותבת מיילים בעברית, בסגנון חמים, אישי ומכבד. "
    "אל תהיי מטיפה. אל תגידי מה 'צריך' לעשות. תהיי תומכת ועדינה. "
    "השתמשי תמיד בשם ההורה ובשם הילד/ה."
)

def _call_claude(prompt: str, max_tokens: int = 600) -> str:
    full_prompt = f"{SYSTEM_PROMPT}\n\n{prompt}"
    result = subprocess.run(
        ["claude", "-p", full_prompt, "--model", "claude-opus-4-7"],
        capture_output=True, text=True, timeout=60
    )
    if result.returncode != 0:
        raise RuntimeError(f"claude CLI error: {result.stderr}")
    return result.stdout.strip()

def generate_reminder(parent) -> dict:
    prompt = (
        f"שם ההורה: {parent.name}\n"
        f"שם הילד/ה: {parent.child_name}, גיל: {parent.child_age}\n"
        f"הקשר ורקע: {parent.context or 'לא צוין'}\n\n"
        f"כתבי מייל תזכורת קצר (4-6 משפטים) שמעודד את {parent.name} "
        f"ליצור קשר עם {parent.child_name} השבוע.\n"
        "החזירי בפורמט:\n"
        "נושא: [שורת נושא קצרה ומזמינה]\n"
        "---\n"
        "[גוף המייל]"
    )
    return _parse_response(_call_claude(prompt))

def generate_ideas(parent) -> dict:
    prompt = (
        f"שם ההורה: {parent.name}\n"
        f"שם הילד/ה: {parent.child_name}, גיל: {parent.child_age}\n"
        f"הקשר ורקע: {parent.context or 'לא צוין'}\n\n"
        f"כתבי מייל עם 2-3 רעיונות מעשיים לפעילויות או דרכי קשר "
        f"שיחזקו את הקשר עם {parent.child_name} השבוע.\n"
        "כל רעיון: כותרת + 2-3 משפטים.\n"
        "החזירי בפורמט:\n"
        "נושא: [שורת נושא קצרה ומזמינה]\n"
        "---\n"
        "[גוף המייל]"
    )
    return _parse_response(_call_claude(prompt))

def _parse_response(text: str) -> dict:
    if "---" in text:
        parts = text.split("---", 1)
        subject = parts[0].replace("נושא:", "").strip()
        body = parts[1].strip()
    else:
        subject = "הודעה מזיווית"
        body = text.strip()
    return {"subject": subject, "body": body}
