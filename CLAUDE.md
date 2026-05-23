# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Model
Use **claude-opus-4-7** for all AI tasks in this project.

## Project: Zivit — Parent-Child Relationship Agent
AI psychologist agent that helps parents strengthen their bond with adult children (20+).
Sends personalized Hebrew emails:
- 2×/week reminder to contact their adult child (Mon + Thu, 09:00)
- 1×/week activity ideas to strengthen the bond (Sun, 09:00)

## Stack
- Python FastAPI backend (backend/main.py)
- SQLite database (zivit.db, created automatically)
- APScheduler for cron jobs (backend/scheduler.py)
- Anthropic SDK — claude-opus-4-7 (backend/zivit_agent.py)
- Gmail SMTP for email delivery (backend/email_sender.py)
- Vanilla JS + Tailwind CDN dashboard (frontend/index.html)
- systemd service: zivit.service | port 3065

## Server
Contabo: /home/claude-user/zivit | port 3065
nginx: zivit.167.86.69.208.nip.io

## Zivit's Voice
- Warm, empathetic, professional Hebrew
- Never preachy or lecturing
- Always personalized to parent name, child name, and context
- Subject lines should be short and inviting

## Env vars (.env)
ANTHROPIC_API_KEY, GMAIL_SENDER, GMAIL_APP_PASSWORD, PORT=3065
